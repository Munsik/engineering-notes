import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

trial.DATA = [[4, 2, 1, 3, 5], [16]*6 + [25, 14, 14, 14, 14, 15]]


def sequence(req, run):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.status,license.type")
    req("PUT", "sections", {"settings": {"number_of_replicas": 0, "number_of_shards": 1}})
    for i, rank in enumerate(trial.DATA[0], 1):
        req("PUT", f"sections/_doc/{i}?refresh=true", {"a": 6-i, "b": 6-rank})
    children = [{"standard": {"query": {"script_score": {"query": {"match_all": {}},
                 "script": {"source": f"doc['{f}'].value"}}}}} for f in "ab"]
    for size, window in [(2, 2), (2, 10), (2, None), (5, None)]:
        config = {"retrievers": children, "rank_constant": 60}
        if window:
            config["rank_window_size"] = window
        req("POST", "sections/_search?filter_path=_shards,hits.hits._id,hits.hits._score",
            {"size": size, "retriever": {"rrf": config}}, "rrf")
    req("PUT", "cpu", {"settings": {"number_of_replicas": 0},
        "mappings": {"properties": {"ts": {"type": "date"}, "value": {"type": "double"}}}})
    for i, value in enumerate(trial.DATA[1]):
        req("PUT", f"cpu/_doc/{i}?refresh=true",
            {"ts": trial.START + i*600000, "value": value/100})
    for span in ["10m", "1h"]:
        req("POST", "cpu/_search?filter_path=_shards,aggregations", {"size": 0, "aggs": {
            "times": {"date_histogram": {"field": "ts", "fixed_interval": span},
                      "aggs": {"avg": {"avg": {"field": "value"}}}}}}, span)


trial.sequence = sequence

if __name__ == "__main__" and sys.argv[1:] == ["--capture"]:
    for n in (1, 2):
        data = trial.capture(n)
        with (root / f"run{n}.json").open("x") as out:
            print(json.dumps(data, indent=2), file=out)
        print(n, "saved", flush=True)



def verify(result, n):
    assert result["run"] == n and result["input"] == trial.DATA
    calls = iter(result["calls"])
    observed = []

    def replay(method, path, body=None, tag=None):
        m, p, b, t, code, r = next(calls)
        assert [m, p, b, t] == [method, path, body, tag] and code in (200, 201)
        if path.startswith("?"):
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type": "trial", "status": "active"}
        if tag:
            assert r["_shards"]["failed"] == 0
            if tag == "rrf":
                observed.append([(x["_id"], x["_score"]) for x in r["hits"]["hits"]])
            else:
                observed.append([(x["doc_count"], x["avg"]["value"]) for x in r["aggregations"]["times"]["buckets"]])

    sequence(replay, n)
    assert next(calls, None) is None
    print(n, observed)
    assert [a[0][0] for a in observed[:4]] == ["2", "3", "3", "3"]
    assert observed[1] == observed[2] == observed[3][:2]
    assert observed[4] == [(1, x/100) for x in trial.DATA[1]]
    assert all(k == 6 and abs(v-.16) < 1e-9 for k, v in observed[5]) and len(observed[5]) == 2
    return observed


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    assert verify(json.loads((root / "run1.json").read_text()), 1) == verify(
        json.loads((root / "run2.json").read_text()), 2)
