"""Replay recorded calls or capture two new isolated Elasticsearch runs."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "forecast-and-limits"))
import trial

T = 1767225600000  # 2026-01-01 00:00:00 UTC
versions = [dict(section=s, rev=v, start=T+(v-2)*86400000, end=T+(v-1)*86400000,
                 priority=p) for s, v, p in (
    ("base", 2, 4), ("exception", 1, 3), ("exception", 2, 2), ("base", 1, 1))]
traffic = [dict(minute=i, outcome=o) for i in range(15)
           for o in (["failure"] if i < 4 else ["success"]*9)]
trial.DATA = {"versions": versions, "traffic": traffic}


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    for index, rows in trial.DATA.items():
        fields = {k: {"type": "date" if k in ("start", "end") else
                      "integer" if isinstance(v, int) else "keyword"} for k, v in rows[0].items()}
        send("PUT", index, {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                            "mappings": {"properties": fields}})
        send("POST", index+"/_bulk?refresh=true&filter_path=errors",
             "".join('{"index":{}}\n'+json.dumps(x)+'\n' for x in rows))
    for tag, ts in [("before", T-1), ("boundary", T), ("missing", None), ("restored", T)]:
        filters = [] if ts is None else [{"range": {"start": {"lte": ts}}},
                                         {"range": {"end": {"gt": ts}}}]
        send("POST", "versions/_search?filter_path=timed_out,_shards,hits.hits._source",
             {"size": 2, "sort": [{"priority": "desc"}], "query": {"bool": {"filter": filters}}}, tag)
    for field in ("minute", "outcome"):
        send("POST", "traffic/_search?filter_path=timed_out,_shards,aggregations",
             {"size": 0, "aggs": {"rows": {"terms": {"field": field, "size": 20},
                 "aggs": {"failed": {"filter": {"term": {"outcome": "failure"}}}}}}}, field)


def verify(data, run):
    assert data["run"] == run and data["input"] == trial.DATA
    calls = iter(data["calls"])
    out = {}
    def replay(method, path, body=None, tag=None):
        m, p, b, name, status, r = next(calls)
        assert (m, p, b, name) == (method, path, body, tag) and status in (200, 201)
        if not path:
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type": "trial", "status": "active"}
        if "_bulk" in path:
            assert not r["errors"]
        if tag:
            assert not r["timed_out"] and r["_shards"]["failed"] == 0
            if "hits" in r:
                out[tag] = [(h["_source"]["section"], h["_source"]["rev"]) for h in r["hits"]["hits"]]
            else:
                rows = r["aggregations"]["rows"]
                assert rows["sum_other_doc_count"] == 0
                out[tag] = {x["key"]: (x["failed"]["doc_count"], x["doc_count"]) for x in rows["buckets"]}
    sequence(replay, run)
    assert next(calls, None) is None
    assert out["before"] == [("exception", 1), ("base", 1)]
    assert out["boundary"] == out["restored"] == [("base", 2), ("exception", 2)]
    assert out["missing"] == [("base", 2), ("exception", 1)]
    assert out["minute"] == {i: (1, 1) if i < 4 else (0, 9) for i in range(15)}
    assert out["outcome"] == {"failure": (4, 4), "success": (0, 99)}
    rates = out["minute"].values()
    print(run, out["missing"], 100*sum(f/n for f, n in rates)/len(rates),
          100*sum(f for f, n in rates)/sum(n for f, n in rates))
    return out


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B compare.py [--capture]")
    trial.sequence = sequence
    outputs = []
    for i in (1, 2):
        file = HERE / f"run{i}.json"
        if sys.argv[1:]:
            result = trial.capture(i)
            with file.open("x") as f:
                json.dump(result, f, indent=2)
                f.write("\n")
        outputs.append(verify(json.loads(file.read_text()), i))
    assert outputs[0] == outputs[1]
