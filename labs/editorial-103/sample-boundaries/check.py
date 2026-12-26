"""Capture isolated nodes or validate the archived requests and responses."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

T = 1767225600000
trial.DATA = {"a": [90, 10], "b": [10, 90], "requests": [59999, 60000, 60001]}


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    settings = {"number_of_shards": 1, "number_of_replicas": 0}
    fields = {"@timestamp": {"type": "date"},
              "host": {"type": "keyword", "time_series_dimension": True},
              "level": {"type": "long", "time_series_metric": "gauge"}}
    send("PUT", "raw", {"settings": {**settings, "index.mode": "time_series",
         "index.routing_path": ["host"], "index.time_series.start_time": "2026-01-01T00:00:00Z",
         "index.time_series.end_time": "2026-01-02T00:00:00Z"}, "mappings": {"properties": fields}})
    for host in ("a", "b"):
        for n, level in enumerate(trial.DATA[host]):
            send("POST", "raw/_doc", {"@timestamp": T + n * 60000, "host": host, "level": level})
    send("POST", "raw/_refresh")
    send("PUT", "raw/_block/write")
    send("POST", "raw/_downsample/summary", {"fixed_interval": "5m"})
    send("POST", "summary/_refresh")
    for index in ("raw", "summary", "raw"):
        send("POST", index + "/_search?request_cache=false", {"size": 0, "aggs": {
            "hosts": {"terms": {"field": "host"}, "aggs": {
                **{k: {k: {"field": "level"}} for k in ("min", "max", "sum", "value_count", "avg")},
                "minutes": {"date_histogram": {"field": "@timestamp", "fixed_interval": "1m",
                                               "min_doc_count": 1},
                            "aggs": {"peak": {"max": {"field": "level"}}}}}}}}, index)
    send("PUT", "events", {"settings": settings, "mappings": {"properties": {"ts": {"type": "date"}}}})
    for label, offset in zip("xyz", trial.DATA["requests"]):
        send("PUT", "events/_doc/" + label, {"ts": T + offset})
    send("POST", "events/_refresh")
    for op, n in [("lt", 0), ("lt", 1), ("lte", 0), ("lt", 0)]:
        send("POST", "events/_search?request_cache=false",
             {"query": {"range": {"ts": {"gte": T + n * 60000, op: T + (n + 1) * 60000}}}}, op)


def verify(data, run):
    assert data["input"] == trial.DATA and data["run"] == run
    calls = iter(data["calls"])
    groups = iter(["x", "yz", "xy", "x"])

    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag]
        status, r = row[-2:]
        assert status == (201 if "/_doc" in path else 200), (path, status)
        if not path:
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type": "trial", "status": "active"}
        if "_shards" in r:
            assert r["_shards"]["failed"] == 0
        if "_search" not in path:
            return
        assert not r["timed_out"]
        if path.startswith("events"):
            ids = sorted(h["_id"] for h in r["hits"]["hits"])
            print(run, tag, ids)
            assert ids == list(next(groups))
        else:
            hosts = {h["key"]: h for h in r["aggregations"]["hosts"]["buckets"]}
            assert set(hosts) == {"a", "b"}
            for name, h in hosts.items():
                peaks = [(m["key"] - T, m["peak"]["value"]) for m in h["minutes"]["buckets"]]
                values = {k: h[k]["value"] for k in ("min", "max", "sum", "value_count", "avg")}
                print(run, tag, name, values, peaks)
                assert values == dict(value_count=2, min=10, max=90, sum=100, avg=50)
                assert peaks == ([(0, 90)] if tag == "summary" else
                                 [(i * 60000, v) for i, v in enumerate(trial.DATA[name])])

    sequence(replay, run)
    assert next(calls, None) is None and next(groups, None) is None

if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    trial.sequence = sequence
    for i in (1,2):
        file = root / f"run{i}.json"
        if sys.argv[1:]:
            with file.open("x") as f:
                json.dump(trial.capture(i), f, indent=2)
                f.write("\n")
        verify(json.loads(file.read_text()),i)
