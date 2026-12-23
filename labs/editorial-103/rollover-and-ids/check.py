"""Rollover eligibility and local IDs in separate source indices."""
import json
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = [{"name": "east", "amount": 10}, {"name": "west", "amount": 20}]


def sequence(req, run, pause=time.sleep):
    req("GET", "?filter_path=version.number")
    req("PUT", "log-000001", {"settings": {"number_of_shards": 2, "number_of_replicas": 0},
                              "aliases": {"logs-write": {"is_write_index": True}}})
    req("PUT", "log-000001/_doc/A?refresh=true", {"value": 1})
    req("POST", "log-000001/_flush")
    pause(12)
    req("GET", "log-000001/_stats/store?level=shards&filter_path=indices.*.shards.*.store.size_in_bytes")
    for minimum in (None, "1kb", "1gb"):
        conditions = {"max_docs": 1}
        if minimum:
            conditions["min_primary_shard_size"] = minimum
        req("POST", "logs-write/_rollover?dry_run=true", {"conditions": conditions})
    for row in trial.DATA:
        req("PUT", row["name"] + "/_doc/A?refresh=true", row)
    for dest in ("plain", "qualified"):
        for row in trial.DATA:
            body = {"source": {"index": row["name"]}, "dest": {"index": dest}}
            if dest == "qualified":
                body["script"] = {"source": "ctx._id = params.prefix + ctx._id", "params": {"prefix": row["name"] + "-"}}
            req("POST", "_reindex?refresh=true", body)
        req("GET", dest + "/_search?filter_path=hits.hits._id,hits.hits._source")


trial.sequence = sequence


def verify(record, run):
    calls = iter(record["calls"])
    results = []

    def replay(method, path, body=None):
        m, p, b, _, code, r = next(calls)
        assert (m, p, b) == (method, path, body) and code in (200, 201)
        results.append(r)

    sequence(replay, run, lambda _: None)
    assert next(calls, None) is None and record["run"] == run
    assert results[0]["version"]["number"] == "9.6.0"
    shards = results[4]["indices"]["log-000001"]["shards"]
    sizes = sorted(s[0]["store"]["size_in_bytes"] for s in shards.values())
    flags = [list(r["conditions"].values()) for r in results[5:8]]
    print(run, sizes, flags)
    assert [len(v) for v in flags] == [1, 2, 2]
    assert all(r["conditions"]["[max_docs: 1]"] for r in results[5:8])
    assert len(sizes) == 2 and sizes[0] < 1024 <= sizes[1] < 2**30
    assert all(r["dry_run"] for r in results[5:8])
    assert [all(v) for v in flags] == [True, True, False]
    for start, expected in ((10, {"A": trial.DATA[1]}), (13, {"east-A": trial.DATA[0], "west-A": trial.DATA[1]})):
        assert all(not r["timed_out"] and r["total"] == 1 and not r["failures"] for r in results[start:start + 2])
        docs = {r["_id"]: r["_source"] for r in results[start + 2]["hits"]["hits"]}
        print(run, docs)
        assert docs == expected


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("use python3 -B check.py [--capture]")
    for run in (1, 2):
        path = root / f"run{run}.json"
        if sys.argv[1:]:
            with path.open("x") as out:
                print(json.dumps(trial.capture(run), indent=2), file=out)
        verify(json.loads(path.read_text()), run)
