"""Use the isolated Docker runner or verify the archived responses."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = {"qty": [1, 1, 2], "attempts": {
    "a": [503, 200], "b": [200, 503], "c": [200, 200], "d": [], "e": [None]}}


def sequence(send, run):
    send("GET", "")
    send("GET", "_license?filter_path=license.type,license.status")
    settings = {"number_of_shards": 1, "number_of_replicas": 0}
    send("PUT", "receipts", {"settings": settings})
    for i, qty in enumerate(trial.DATA["qty"]):
        body = '{"create":{"_id":"b"}}\n' + json.dumps({"qty":qty}) + "\n"
        send("POST", "receipts/_bulk?refresh=true", body, i)
        send("GET", "receipts/_doc/b", None, i)
    fields = {"attempts":{"type":"nested", "properties":{
        "op":{"type":"keyword"}, "status":{"type":"integer"}}}}
    send("PUT", "requests", {"settings": settings, "mappings":{"properties":fields}})
    for name, values in trial.DATA["attempts"].items():
        attempts = [{"op":op, **({} if status is None else {"status":status})}
                    for op,status in zip(["payment","cart"],values)]
        send("PUT", "requests/_doc/"+name, {"attempts":attempts})
    send("POST", "requests/_refresh")

    def nested(q):
        return {"nested":{"path":"attempts","query":q}}

    bad = {"term":{"attempts.status":503}}
    present = {"exists":{"field":"attempts.status"}}
    missing = {"bool":{"must_not":[present]}}
    for name, query in [
        ("inside", nested({"bool":{"must_not":[bad]}})),
        ("outside", {"bool":{"must_not":[nested(bad)]}}),
        ("known", {"bool":{"filter":[nested(present)], "must_not":[nested(bad),nested(missing)]}}),
        ("restore", nested({"bool":{"must_not":[bad]}}))]:
        send("POST", "requests/_search?request_cache=false", {"query":query},name)


def verify(data,run):
    assert data["input"] == trial.DATA and data["run"] == run
    calls = iter(data["calls"])

    def replay(m,path,body=None,tag=None):
        row = next(calls)
        assert row[:4] == [m,path,body,tag]
        status,r = row[-2:]
        assert status == (201 if path.startswith("requests/_doc/") else 200)
        if not path:
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type":"trial","status":"active"}
        if "_shards" in r:
            assert r["_shards"]["failed"] == 0
        if "_bulk" in path:
            item, = r["items"]
            assert item["create"]["status"] == [201,409,409][tag]
            assert r["errors"] == bool(tag)
            print(run, tag, status, item["create"]["status"])
        if path == "receipts/_doc/b":
            assert r["_source"] == {"qty":1} and r["_version"] == 1
        if "_search" in path:
            expected = {"inside":"abce","outside":"cde","known":"c","restore":"abce"}[tag]
            assert not r["timed_out"] and r["hits"]["total"] == {"relation":"eq","value":len(expected)}
            ids = sorted(h["_id"] for h in r["hits"]["hits"])
            print(run,tag,ids)
            assert ids == list(expected)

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
