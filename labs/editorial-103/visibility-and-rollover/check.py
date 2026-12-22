"""Capture in fresh isolated containers or verify the two saved runs."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = {"@timestamp": "2026-01-01T01:00:00Z", "sequence": 42}
query = """FROM visibility
| WHERE @timestamp > NOW() - 1 hour AND @timestamp <= NOW() AND event.ingested IS NOT NULL
| EVAL delay_s = DATE_DIFF("second", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(delay_s, 50), p99 = PERCENTILE(delay_s, 99), worst = MAX(delay_s) BY data_stream.dataset
| SORT p99 DESC"""
fixed = 'TO_DATETIME("2026-01-01T01:00:00Z")'


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    settings = {"number_of_shards": 1, "number_of_replicas": 0}
    fields = {"@timestamp": {"type": "date"}, "event.ingested": {"type": "date"},
              "data_stream.dataset": {"type": "keyword"}}
    send("PUT", "visibility", {"settings": dict(settings, refresh_interval="-1"),
                               "mappings": {"properties": fields}})
    for label, clock in [("start", "00:00:00"), ("end", "01:00:00"),
                         ("future", "01:00:01"), ("missing", "00:30:00")]:
        doc = {"@timestamp": "2026-01-01T"+clock+"Z", "data_stream.dataset": label}
        if label != "missing":
            doc["event.ingested"] = trial.DATA["@timestamp"]
        send("PUT", "visibility/_doc/"+label, doc)
    for phase in ("before", "after"):
        if phase == "after":
            send("POST", "visibility/_refresh")
        send("GET", "visibility/_doc/end", None, "get-"+phase)
        send("POST", "visibility/_search", {"query": {"ids": {"values": ["end"]}}}, phase)
    for tag, q in [("open", query.replace("AND @timestamp <= NOW() ", "")), ("bounded", query)]:
        send("POST", "_query", {"query": q.replace("NOW()", fixed)}, tag)
    send("POST", "_query", {"query": query}, "live-syntax")
    send("PUT", "_index_template/replay", {"index_patterns": ["replay-*"], "data_stream": {},
                                           "template": {"settings": settings}})
    send("PUT", "_data_stream/replay-test")
    for phase in ("first", "same", "next"):
        if phase == "next":
            send("POST", "replay-test/_rollover")
        send("POST", "replay-test/_bulk?refresh=true",
             '{"create":{"_id":"a-42"}}\n'+json.dumps(trial.DATA)+'\n', phase)
        send("POST", "replay-test/_search", {"query": {"ids": {"values": ["a-42"]}}}, phase)


def verify(data, run):
    assert data["run"] == run and data["input"] == trial.DATA
    calls = iter(data["calls"])

    def replay(method, path, body=None, tag=None):
        m, p, b, t, status, r = next(calls)
        assert [m,p,b,t] == [method,path,body,tag] and 200 <= status < 300
        if not path:
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type":"trial", "status":"active"}
        if "_shards" in r:
            assert not r["_shards"]["failed"]
        if path == "visibility/_doc/end" and m == "GET":
            assert r["found"] and r["_source"]["data_stream.dataset"] == "end"
        if path.endswith("_search"):
            assert not r["timed_out"]
            rows = r["hits"]["hits"]
            count = {"before":0,"next":2}.get(tag,1)
            assert r["hits"]["total"] == {"relation":"eq","value":count}
            assert len(rows) == len({v["_index"] for v in rows}) == count
            if path.startswith("replay"):
                assert all(v["_id"]=="a-42" and v["_source"]==trial.DATA for v in rows)
            else:
                assert all(v["_id"]=="end" for v in rows)
        if path == "_query":
            assert not r.get("is_partial")
            if tag != "live-syntax":
                assert [v[-1] for v in r["values"]] == (["end","future"] if tag=="open" else ["end"])
        if "_bulk" in path:
            item, = r["items"]
            assert item["create"]["status"] == (409 if tag=="same" else 201)
        if "_rollover" in path:
            assert r["rolled_over"]

    sequence(replay,run)
    assert next(calls,None) is None
    print(run,"visibility 0/1, bounded end only, create 201/409/201, copies 1/1/2")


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
