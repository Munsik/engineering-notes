"""Validate the two recorded runs offline, or pass a fresh run directory."""
import json
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable assertions")
here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
routes = [line[4:] for line in (here.parent / "daily-checks.console").read_text().splitlines()
          if line.startswith("GET ")]


def inspect(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    req = {r["step"]: r for r in rows}
    assert len(rows) == len(req) == 31
    assert list(req) == ["version", "license", "create", *[f"write{i}" for i in range(4)], "ready",
                         *[f"inspect{i}" for i in range(12)], "combined", "initial",
                         *[s + suffix for s in ("control", "tight", "reset") for suffix in ("_setting", "", "_stats")]]
    data = {k: v["result"] for k, v in req.items()}
    assert data["version"]["version"]["number"] == "9.6.0"
    assert data["license"]["license"]["type"] == "basic"
    assert data["ready"]["status"] == "green" and not data["ready"]["timed_out"]
    assert len(routes) == 12
    assert [req[f"inspect{i}"]["route"] for i in range(12)] == routes
    for k, r in req.items():
        expected = {"combined": 404, "tight": 429}.get(k, 201 if k.startswith("write") else 200)
        assert r["status"] == expected, (path, k, r["status"])
    for i in range(4):
        assert req[f"write{i}"]["body"] == {"team": "AB"[i % 2]}
    assert data["inspect0"]["indicators"]["disk"]["symptom"]
    assert "disk" in data["inspect1"]["indicators"]
    assert "shards_capacity" in data["inspect2"]["indicators"]
    assert data["combined"]["error"]["type"] == "resource_not_found_exception"
    assert req["combined"]["route"] == "_health_report/disk,shards_capacity"
    node, = data["inspect6"]["nodes"]
    mem = data["inspect6"]["nodes"][node]["jvm"]["mem"]
    old = mem["pools"]["old"]
    ratio = 100 * old["used_in_bytes"] / old["max_in_bytes"]
    for stage, limit in (("control", "60%"), ("tight", "1b"), ("reset", None)):
        assert req[stage + "_setting"]["body"] == {"persistent": {"indices.breaker.request.limit": limit}}
        assert data[stage + "_setting"]["acknowledged"]
        assert req[stage]["route"] == "daily/_search?request_cache=false&allow_partial_search_results=false"
        assert req[stage]["body"] == {"size": 0, "aggs": {"teams": {"terms": {"field": "team"}}}}
        if stage == "tight":
            cause, = data[stage]["error"]["root_cause"]
            assert cause["type"] == "circuit_breaking_exception" and cause["reason"].startswith("[request]")
            assert cause["bytes_wanted"] > cause["bytes_limit"] == 1
            continue
        result = data[stage]
        assert not result["timed_out"] and result["_shards"]["failed"] == 0
        assert result["hits"]["total"] == {"value": 4, "relation": "eq"}
        assert result["aggregations"]["teams"]["buckets"] == [{"key": x, "doc_count": 2} for x in "AB"]
    for step, trips in zip(("initial", "control_stats", "tight_stats", "reset_stats"), (0, 0, 1, 1)):
        item = data[step]["nodes"][node]
        assert item["thread_pool"]["search"]["rejected"] == 0
        assert item["breakers"]["request"]["tripped"] == trips
    print(path.name, "heap %", mem["heap_used_percent"], "old %", round(ratio, 2),
          "wanted", cause["bytes_wanted"], "took", data["control"]["took"], data["reset"]["took"])
    return node, [(r["method"], r["route"], r["body"], r["status"]) for r in rows]


a, first = inspect(root / "run1.jsonl")
b, second = inspect(root / "run2.jsonl")
assert a != b and first == second
print("Two independent nodes, identical requests and statuses. Search rejections 0, trips 0/0/1/1.")
