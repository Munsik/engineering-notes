"""Check saved response bodies, including application errors returned over HTTP 200."""
import json
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit("Run without -O")
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("raw")
requests = []
for n in (1, 2):
    rows = [json.loads(line) for line in (root / f"run{n}.jsonl").read_text().splitlines()]
    d = {r["step"]: r for r in rows}
    assert len(rows) == len(d) == 25 and all(r["status"] == 200 for r in rows)
    requests.append([(r["method"], r["route"], r["body"]) for r in rows if not r["step"].endswith("-import")])

    def result(key):
        return d[key]["result"]

    assert result("version")["version"]["number"] == "9.6.0"
    assert result("license")["license"]["type"] == "basic"
    expected = {}
    for phase, typ in [("start", "keyword"), ("edit", "long"), ("restore", "keyword")]:
        assert result(phase)["acknowledged"]
        assert result(phase + "-labels") == result("start-labels")
        template, = result(phase + "-full")["index_templates"]
        assert template["index_template"]["template"]["mappings"]["properties"]["code"]["type"] == typ
        expected["review-" + phase] = typ
        actual = {key: obj["mappings"]["properties"]["code"]["type"]
                  for key, obj in result(phase + "-mapping").items()}
        assert actual == expected
    original, restored = (result(p + "-full")["index_templates"][0]["index_template"] for p in ("start", "restore"))
    assert {key for key in original.keys() | restored.keys()
            if original.get(key) != restored.get(key)} == {"modified_date_millis"}
    assert d["start"]["body"] == d["restore"]["body"] != d["edit"]["body"]
    assert d["deep"]["body"] == dict(d["default"]["body"], includeReferencesDeep=True)
    for label, count in [("default", 1), ("deep", 2)]:
        export = result(label)
        assert export[-1]["exportedCount"] == len(export) - 1 == count
        assert export[-1]["missingRefCount"] == 0
        assert sorted(r["type"] for r in export[:-1]) == ["dashboard", "index-pattern"][:count]
        assert [json.loads(line) for line in d[label + "-import"]["body"].splitlines()] == export
        outcome = result(label + "-import")
        if label == "default":
            assert not outcome["success"] and outcome["successCount"] == 0
            error, = outcome["errors"]
            assert error["error"] == {"type": "missing_references",
                                      "references": [{"type": "index-pattern", "id": "review-view"}]}
        else:
            assert outcome["success"] and outcome["successCount"] == 2
            assert sorted(r["type"] for r in outcome["successResults"]) == ["dashboard", "index-pattern"]
        print(n, actual, label, count, outcome["success"], outcome["successCount"])
assert requests[0] == requests[1]
