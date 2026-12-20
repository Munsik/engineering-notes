"""Compare the raw records without connecting to a cluster."""
import json
from pathlib import Path
import sys


def verify(path):
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    steps = {row["step"]: row for row in rows}
    assert len(steps) == len(rows) == 21
    for row in rows:
        expected = {"seed": 201, "before-write": 400, "after-write": 201}.get(row["step"], 200)
        assert row["status"] == expected, row["step"]

    def result(label):
        return steps[label]["result"]

    assert result("version")["version"]["number"] == "9.6.0"
    assert result("license")["license"]["type"] == "basic"
    limits = result("defaults")["defaults"]["ingest"]["pipeline"]
    assert [limits[k] for k in ("max_pipelines", "max_pipeline_size", "max_total_metadata_size")] == ["10000", "1mb", "25mb"]
    assert result("next")["template"]["mappings"]["properties"]["elapsed"]["type"] == "keyword"
    roll = result("roll")
    old, new = roll["old_index"], roll["new_index"]
    assert roll["rolled_over"] and old != new and result("seed")["_index"] == old
    doc = {"@timestamp": "2026-12-01T00:00:00Z", "order": "demo"}
    assert steps["seed"]["body"] == doc
    assert steps["before-write"]["route"] == steps["after-write"]["route"]
    for stage, kind in (("before", "long"), ("after", "keyword")):
        mappings = result(stage + "-mapping")
        observed = {name: val["mappings"]["properties"]["elapsed"]["type"] for name, val in mappings.items()}
        assert observed == ({old: "long"} if stage == "before" else {old: "long", new: "keyword"})
        assert steps[stage + "-write"]["body"] == doc
        assert steps[stage + "-pipeline"]["body"]["docs"] == [{"_source": doc}]
        assert steps[stage + "-ingest"]["body"]["docs"] == [{"_source": doc, "_id": "retry", "_index": "orders-test"}]
        pipeline = result(stage + "-pipeline")["docs"][0]["doc"]
        ingest = result(stage + "-ingest")["docs"][0]["doc"]
        assert pipeline["_source"] == ingest["_source"] == dict(doc, elapsed="35ms")
        assert ingest["effective_mapping"]["_doc"]["properties"]["elapsed"]["type"] == kind
        hits = result(stage + "-docs")["hits"]["hits"]
        saved = {(h["_id"], h["_index"]): h["_source"] for h in hits}
        expected = {("seed", old): dict(doc, elapsed=35)}
        if stage == "before":
            for error in [ingest["error"], result("before-write")["error"]]:
                assert error["type"] == "document_parsing_exception"
                assert all(x in error["reason"] for x in ("elapsed", "long", "35ms"))
        else:
            assert "error" not in ingest and result("after-write")["_index"] == new
            expected[("retry", new)] = dict(doc, elapsed="35ms")
        assert len(hits) == len(expected) and saved == expected
    types = result("types")["fields"]["elapsed"]
    assert {k: v["indices"] for k, v in types.items()} == {"long": [old], "keyword": [new]}
    return [(r["step"], r["method"], r["route"], r["body"], r["status"]) for r in rows]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "raw")
    assert verify(folder / "run1.jsonl") == verify(folder / "run2.jsonl")
    print("Two matching trials. Both writes went from 400 to 201. Both types remain.")
