"""Two separate synthetic cases. Use the existing network-isolated Docker runner."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = {"clock": ["00:45:00", "01:00:01"], "codes": {
    "short": ["abc"], "long": ["abcd"], "both": ["abc", "abcd"], "empty": []}}
fixed = 'TO_DATETIME("2026-01-01T01:00:00Z")'
p7 = """FROM receipts
| WHERE event.ingested >= NOW() - 1 day
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC"""


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    settings = {"number_of_shards": 1, "number_of_replicas": 0}
    fields = {"event.ingested": {"type": "date"}, "host.name": {"type": "keyword"},
              "data_stream.dataset": {"type": "keyword"}}
    send("PUT", "receipts", {"settings": settings, "mappings":{"properties": fields}})
    for i, clock in enumerate(trial.DATA["clock"]):
        send("PUT", f"receipts/_doc/{i}?refresh=true", {"host.name":"h", "data_stream.dataset":"d",
             "event.ingested": "2026-01-01T" + clock + "Z"})
        send("POST", "_query", {"query":p7.replace("NOW()",fixed)}, ["control","open"][i])
    bounded = p7.replace("1 day", "1 day AND event.ingested <= NOW()")
    send("POST", "_query", {"query":bounded.replace("NOW()",fixed)}, "bounded")
    send("POST", "_query", {"query":bounded}, "syntax")
    send("PUT", "arrays", {"settings":settings, "mappings":{"properties":{
        "code":{"type":"keyword", "ignore_above":3}}}})
    for name, values in trial.DATA["codes"].items():
        send("PUT", "arrays/_doc/"+name, {"code":values})
    send("POST", "arrays/_refresh")
    for tag, query in [("exists", {"exists":{"field":"code"}}),
                       ("ignored", {"term":{"_ignored":"code"}}),
                       ("abc", {"term":{"code":"abc"}}), ("abcd", {"term":{"code":"abcd"}})]:
        send("POST", "arrays/_search", {"query":query},tag)


def verify(data,run):
    assert data["input"] == trial.DATA and data["run"] == run
    calls = iter(data["calls"])

    def replay(m,path,body=None,tag=None):
        row = next(calls)
        assert row[:4] == [m,path,body,tag]
        status,r = row[-2:]
        assert status == (201 if "_doc/" in path else 200)
        if not path:
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type":"trial","status":"active"}
        if "_shards" in r:
            assert r["_shards"]["failed"] == 0
        if path == "_query":
            assert not r.get("is_partial")
            if tag != "syntax":
                print(run,tag,r["values"])
                assert [v[1:] for v in r["values"]] == ([] if tag=="open" else [["d","h",15]])
        if path.endswith("_search"):
            expected = {"exists":["both","short"],"ignored":["both","long"],
                        "abc":["both","short"],"abcd":[]}[tag]
            assert not r["timed_out"] and r["hits"]["total"] == {"relation":"eq","value":len(expected)}
            ids = sorted(h["_id"] for h in r["hits"]["hits"])
            print(run,tag,ids)
            assert ids == expected

    sequence(replay,run)
    assert next(calls,None) is None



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
