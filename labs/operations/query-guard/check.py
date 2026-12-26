"""Recompute historical counts separately from the new, isolated trials."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
old = here.parents[1] / "repeat-96"
raw = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
local = json.loads((old / "local-restart.json").read_text())
ech = json.loads((old / "ech-aggregation.json").read_text())
assert len(ech) == 10 and len(local["rounds"]) == 2
for i, trial in enumerate(local["rounds"]):
    assert [s["setting"] for s in trial["search"]] == [True, False, None]
    for s in trial["search"]:
        exact, suffix = s["probes"]
        assert exact["status"] == 200 and exact["response"]["hits"]["total"]["value"] == 100
        if s["setting"] is False:
            assert suffix["status"] == 400 and "allow_expensive_queries" in str(suffix)
        else:
            assert suffix["status"] == 200 and suffix["response"]["hits"]["total"]["value"] == 100
    rows = ech[i*5:i*5+5]
    assert not any(r["timed_out"] or r["_shards"]["failed"] for r in rows)
    top, *pages = [r["aggregations"]["s"] for r in rows]
    assert len(top["buckets"]) == 3 and top["doc_count_error_upper_bound"] == 0
    assert top["sum_other_doc_count"] == 125000
    assert [len(p["buckets"]) for p in pages] == [3, 3, 2, 0]
    assert [p["after_key"]["svc"] for p in pages[:-1]] == ["checkout", "search", "user"]
    all_keys = {b["key"]["svc"] for p in pages for b in p["buckets"]}
    assert len(all_keys) == 8 and all(b["doc_count"] == 25000 for p in pages for b in p["buckets"])
    assert {b["key"] for b in top["buckets"]} < all_keys
    print("archive", i+1, "suffix 100/rejected/100, top 3/8, composite 8/8")

samples = []
for i in (1, 2):
    rows = list(map(json.loads, (raw / f"run{i}.jsonl").read_text().splitlines()))
    d = {r["step"]: r for r in rows}
    assert len(rows) == len(d) == 40
    def result(label):
        return d[label]["result"]
    def ids(label):
        return [h["_id"] for h in result(label)["hits"]["hits"]]
    assert result("license")["license"]["type"] == "basic"
    assert result("version")["version"]["number"] == "9.6.0"
    assert result("ready")["number_of_nodes"] == 1
    assert result("defaults")["defaults"]["search"] == {
        "allow_expensive_queries": "true", "max_buckets": "65536", "default_search_timeout": "-1"}
    assert result("window")["guard"]["defaults"]["index"]["max_result_window"] == "10000"
    for label, row in d.items():
        if label in ("limited_docvalues", "limited_suffix"):
            assert row["status"] == 400 and "allow_expensive_queries" in str(row["result"])
        elif label == "buckets3":
            assert row["status"] == 400 and "too_many_buckets_exception" in str(row["result"])
        else:
            assert row["status"] in (200, 201), label
            assert not row["result"].get("timed_out") and not row["result"].get("_shards", {}).get("failed")
    for phase, setting in (("default", True), ("limited", False), ("reset", None)):
        assert d[phase]["body"]["persistent"]["search.allow_expensive_queries"] is setting
        assert result(phase)["acknowledged"]
        assert ids(phase+"_exact") == ["1"]
        assert sorted(ids(phase+"_pattern")) == ["1", "2"]
        if setting is not False:
            assert ids(phase+"_docvalues") == ["1"] and sorted(ids(phase+"_suffix")) == ["1", "2"]
        assert len(result(phase+"_terms")["aggregations"]["names"]["buckets"]) == 2
    assert len(result("buckets2")["aggregations"]["names"]["buckets"]) == 2
    pages = [result(f"page{n}")["aggregations"]["names"] for n in range(3)]
    assert [len(p["buckets"]) for p in pages] == [2, 1, 0]
    assert [b["key"]["name"] for p in pages for b in p["buckets"]] == ["api-1", "service-1", "service-2"]
    for n in (1, 2):
        assert d[f"page{n}"]["body"]["aggs"]["names"]["composite"]["after"] == pages[n-1]["after_key"]
    assert not ids("short") and not ids("pit3")
    assert sorted(ids("pit0")+ids("pit1")+ids("pit2")) == ["1", "2", "3"]
    for n in range(3):
        sort = result(f"pit{n}")["hits"]["hits"][0]["sort"]
        assert len(sort) == 2 and d[f"pit{n+1}"]["body"]["search_after"] == sort
    assert result("close")["succeeded"]
    samples.append([(r["method"], r["route"], r["body"], r["status"]) for r in rows[:33]])
    print("new", i, "limited exact=1, dv=400, suffix=400, pattern=2, buckets=2/400, pages=2+1+0, PIT=3")
assert samples[0] == samples[1]
