import sys
import json
import time
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

T = 1767225600123
trial.DATA = [["logs-23", "a", "payment"], ["logs-23", "b", "orders"],
              ["logs-24", "b", "payment"], ["logs-24", "c", "orders"]]


def sequence(req, run, sleep=time.sleep):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.status,license.type")
    for idx in ["logs-23", "logs-24", "requests"]:
        req("PUT", idx, {"settings": {"number_of_replicas": 0}, "mappings": {
            "properties": {"service.name": {"type": "keyword"}, "ts": {"type": "date"}}}})
    for idx, key, service in trial.DATA:
        req("PUT", idx + "/_doc/" + key, {"service.name": service})
    req("POST", "logs-*/_refresh")
    for condition in ['service.name == "payment"', '_index == "logs-23"']:
        req("POST", "_query?filter_path=columns,values,is_partial",
            {"query": "FROM logs-23, logs-24 METADATA _index, _id | WHERE " + condition +
                      " | STATS occurrences = COUNT(*) BY _index, _id | SORT _index, _id"})
    job = "_ml/anomaly_detectors/orders"
    feed = "_ml/datafeeds/datafeed-orders"
    req("PUT", job, {"analysis_config": {"bucket_span": "5m", "detectors": [{"function": "count"}]},
                     "analysis_limits": {"model_memory_limit": "32mb"},
                     "data_description": {"time_field": "ts", "time_format": "epoch_ms"}})
    req("PUT", feed, {"job_id": "orders", "indices": ["requests"]})
    for i, rows in enumerate([[("first", T)], [("early", T-1), ("same", T),
                                               ("next", T+1), ("end", T+2)]]):
        for key, ts in rows:
            req("PUT", "requests/_doc/" + key, {"ts": ts})
        req("POST", "requests/_refresh")
        req("GET", "requests/_search?filter_path=hits.hits._id,hits.hits._source,_shards.failed,timed_out",
            {"sort": ["ts"]})
        req("POST", job + "/_open")
        req("POST", feed + "/_start", {"start": str(T-1), "end": str(T+1+i)})
        for _ in range(70):
            r = req("GET", job + "/_stats?filter_path=jobs.state,jobs.data_counts.input_record_count,"
                    "jobs.data_counts.latest_record_timestamp,jobs.data_counts.processed_record_count")
            if r["jobs"][0]["state"] == "closed":
                break
            sleep(1)
        else:
            raise TimeoutError("bounded datafeed")
        req("GET", feed + "/_stats?filter_path=datafeeds.state")


trial.sequence = sequence


def verify(result, n):
    assert result["run"] == n and result["input"] == trial.DATA
    calls = iter(result["calls"])
    seen = []

    def replay(method, path, body=None):
        m, url, payload, tag, code, response = next(calls)
        assert [m, url, payload] == [method, path, body] and 200 <= code < 300
        if path.startswith("_query"):
            assert not response.get("is_partial", False)
            rows = [dict(zip([c["name"] for c in response["columns"]], r)) for r in response["values"]]
            assert all(r["occurrences"] == 1 for r in rows)
            seen.append([[r["_index"], r["_id"]] for r in rows])
        if "jobs.state" in path and response["jobs"][0]["state"] == "closed":
            d = response["jobs"][0]["data_counts"]
            seen.append([d["input_record_count"], d["processed_record_count"], d["latest_record_timestamp"]-T])
        if "datafeeds.state" in path:
            assert response["datafeeds"][0]["state"] == "stopped"
        if "_search" in path:
            assert not response["timed_out"] and response["_shards"]["failed"] == 0
        return response

    sequence(replay, n, lambda _: None)
    assert next(calls, None) is None
    print(n, seen)
    return seen


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    observations = []
    for n in (1, 2):
        p = root / f"run{n}.json"
        if sys.argv[1:]:
            result = trial.capture(n)
            with p.open("x") as f:
                print(json.dumps(result, indent=2), file=f)
        observations.append(verify(json.loads(p.read_text()), n))
    assert observations[0] == observations[1]
    assert observations[0] == [[["logs-23", "a"], ["logs-24", "b"]],
                               [["logs-23", "a"], ["logs-23", "b"]], [1, 1, 0], [2, 2, 1]]
