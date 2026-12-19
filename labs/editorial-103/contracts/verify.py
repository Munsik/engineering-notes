"""Validate every recorded request and response, including per-run PIT IDs."""
from pathlib import Path
import json

from cases import exercise

if not __debug__:
    raise RuntimeError("Keep assertions enabled")

for n in (1, 2):
    rows = [json.loads(s) for s in Path(__file__).with_name(f"run{n}.ndjson").read_text().splitlines()]
    assert rows[0][5]["version"]["number"] == "9.6.0"
    assert rows[1][5]["license"]["type"] == "trial"
    assert rows[2][5]["number_of_nodes"] == 1 and not rows[2][5]["timed_out"]
    it = iter(rows[3:])

    def read(method, route, data=None, status=200):
        row = next(it)
        assert row[:5] == [method, route, data, None, status]
        result = row[5]
        assert not result.get("is_partial") and not result.get("timed_out") and not result.get("_shards", {}).get("failed")
        return result

    exercise(read)
    assert next(it, None) is None
    node, = rows[3][5]["nodes"].values()
    assert node["os"]["allocated_processors"] == 2
    for key in ("search", "write", "write_coordination"):
        pool = node["thread_pool"][key]
        assert (pool["size"], pool["queue_size"]) == ((4, 4000) if key == "search" else (2, 10000))
    settings = rows[4][5]["defaults"]
    assert settings["ingest"]["pipeline"] == {"max_pipelines": "10000",
        "max_pipeline_size": "1mb", "max_total_metadata_size": "25mb"}
    assert settings["search"]["max_buckets"] == "65536"
    assert settings["xpack"]["ml"]["max_open_jobs"] == "512"
    assert [row[5]["model_memory_estimate"] for row in rows[5:7]] == ["26mb", "167mb"]
    docs = [row[5]["docs"][0]["doc"] for row in rows[10:14]]
    assert [d["_source"]["marker"] for d in docs] == ["new", "original", "new", "new"]
    assert all(d["executed_pipelines"] == ["parent"] for d in docs)
    assert all("error" not in d for d in docs[:2])
    assert "_id should have been set" in docs[2]["error"]["reason"]
    assert "failed to parse field [price]" in docs[3]["error"]["reason"]
    assert [row[5]["hits"]["hits"][0]["sort"] for row in rows[22:24]] == [
        [1764000000000, 0], [1764000000000, 1]]
    print(n, len(rows), "requests verified")
