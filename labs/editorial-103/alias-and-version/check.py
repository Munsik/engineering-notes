"""Offline assertions by default. Capture only on disposable nodes."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = [{"_source": {"event": "test"}}]
route = "_ingest/pipeline/stage"


def body(value):
    return {"processors": [{"set": {"field": "tagged", "value": value}}]}


def sequence(req, run):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.type,license.status")
    for name in ["v1", "v2", "v3"]:
        req("PUT", name, {"settings": {"number_of_replicas": 0}})
    for alias in ["baseline", "shared"]:
        req("PUT", "v1/_alias/" + alias)
        req("GET", "_alias/" + alias)
        if alias == "shared":
            req("PUT", "v3/_alias/" + alias)
        req("POST", "_aliases", {"actions": [
            {"remove": {"alias": alias, "index": "v1", "must_exist": True}},
            {"add": {"alias": alias, "index": "v2"}}]})
        req("GET", "_alias/" + alias)
    req("PUT", route, dict(body("old"), version=1))
    for expected in [2, 1]:
        try:
            req("PUT", route + "?if_version=" + str(expected), body("new"))
        except RuntimeError:
            if expected != 2:
                raise
        req("GET", route)
        req("POST", route + "/_simulate?filter_path=docs.doc._source", {"docs": trial.DATA})


trial.sequence = sequence


def verify(record, run):
    calls = iter(record["calls"])
    results = []

    def replay(method, path, payload=None):
        m, p, b, _, code, r = next(calls)
        assert (m, p, b) == (method, path, payload)
        if path.endswith("?if_version=2"):
            print(code, r)
            assert code == 400 and "version" in str(r["error"]).lower()
        else:
            assert code == 200 and r.get("acknowledged", True)
        results.append(r)

    sequence(replay, run)
    assert next(calls, None) is None and record["run"] == run and record["input"] == trial.DATA
    assert results[0]["version"]["number"] == "9.6.0" and results[1]["license"]["type"] == "trial"
    for i, expected in [(6, ["v1"]), (8, ["v2"]), (10, ["v1"]), (13, ["v2", "v3"])]:
        print(run, i, sorted(results[i]))
        assert sorted(results[i]) == expected
    for i, version, value in [(16, 1, "old"), (19, 2, "new")]:
        print(run, results[i], results[i+1])
        stored = results[i]["stage"]
        assert stored["version"] == version and stored["processors"] == body(value)["processors"]
        assert results[i+1]["docs"] == [{"doc": {"_source": {"event": "test", "tagged": value}}}]


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("use python3 -B check.py [--capture]")
    for run in (1, 2):
        path = root / f"run{run}.json"
        if sys.argv[1:]:
            record = trial.capture(run)
            with path.open("x") as out:
                print(json.dumps(record, indent=2), file=out)
        verify(json.loads(path.read_text()), run)
