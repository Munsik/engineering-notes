"""Two independent checks on one isolated node per run."""
from pathlib import Path
import json
import sys
import time

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "forecast-and-limits"))
import trial

start = trial.START + 10 * trial.HOUR
span = 900000
trial.DATA = {"receipts": ["ab", "aa"], "counts": [4, 1, 2, 3, 1, 2]}


def sequence(req, run, wait=time.sleep):
    counts = trial.DATA["counts"]
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.type,license.status")
    for case in trial.DATA["receipts"]:
        req("PUT", case, {"settings": {"number_of_replicas": 0}, "mappings": {"properties": {
            field: {"type": "keyword"} for field in ("space", "task", "slot")}}})
        for i, space in enumerate(case):
            req("PUT", f"{case}/_doc/{i}?refresh=true", {"space": space, "task": "report", "slot": "09:02Z"})
        for keys in ["task, slot", "space, task, slot"]:
            req("POST", "_query?filter_path=columns,values", {"query":
                f"FROM {case} | STATS receipts = COUNT(*) BY {keys} | SORT {keys}"}, case)
    req("PUT", "samples", {"settings": {"number_of_replicas": 0},
        "mappings": {"properties": {"ts": {"type": "date"}}}})
    data = "".join('{"index":{}}\n'+json.dumps({"ts": start + i*span + j*1000})+'\n'
                   for i, count in enumerate(counts) for j in range(count))
    req("POST", "samples/_bulk?refresh=true&filter_path=errors", data)
    job = "_ml/anomaly_detectors/window"
    feed = "_ml/datafeeds/datafeed-window"
    req("PUT", job, {"analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]},
        "analysis_limits": {"model_memory_limit": "16mb"}, "data_description": {"time_field": "ts"}})
    req("PUT", feed, {"job_id": "window", "indices": ["samples"]})
    req("POST", job + "/_open")
    req("POST", feed + "/_start", {"start": str(start), "end": str(start+len(counts)*span)})
    for _ in range(60):
        r = req("GET", job + "/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count")
        if r["jobs"][0]["state"] == "closed":
            break
        wait(1)
    else:
        raise TimeoutError("job")
    prefix = job + "/results/buckets"
    fields = "filter_path=count,buckets.timestamp,buckets.event_count,buckets.is_interim"
    req("GET", prefix + "?exclude_interim=true&sort=timestamp&desc=true&size=5&" + fields, None, "latest")
    req("GET", prefix + f"/{start}?" + fields, None, "target")


    if len(counts) == 7:
        req("GET", prefix + f"/{start+5*span}?" + fields, None, "sixth")


trial.sequence = sequence


def verify(result, n, counts):
    trial.DATA["counts"] = counts
    assert result["run"] == n and result["input"] == trial.DATA
    calls = iter(result["calls"])
    rows = []

    def replay(method, path, body=None, tag=None):
        m, p, b, t, code, r = next(calls)
        assert [m, p, b, t] == [method, path, body, tag] and code in (200, 201)
        if path.startswith("?"):
            assert r["version"]["number"] == "9.6.0"
        if path.startswith("_license"):
            assert r["license"] == {"type": "trial", "status": "active"}
        if "_bulk" in path:
            assert not r["errors"]
        if "_stats" in path and r["jobs"][0]["state"] == "closed":
            assert r["jobs"][0]["data_counts"]["processed_record_count"] == sum(counts)
        if tag:
            rows.append(r)
        return r

    sequence(replay, n, lambda _: None)
    assert next(calls, None) is None
    total = [[2, "report", "09:02Z"]]
    assert [x["values"] for x in rows[:4]] == [
        total, [[1, "a", "report", "09:02Z"], [1, "b", "report", "09:02Z"]],
        total, [[2, "a", "report", "09:02Z"]]]
    # Compare observed final buckets, including the initial shortfall.
    def bucket(i):
        return {"timestamp": start + i*span, "event_count": counts[i], "is_interim": False}

    end = len(counts)-1
    assert rows[4] == {"count": end, "buckets": [bucket(i) for i in range(end-1, end-6, -1)]}
    assert rows[5] == {"count": 1, "buckets": [bucket(0)]}
    if end == 6:
        assert rows[6] == {"count": 1, "buckets": [bucket(5)]}
    print(n, sum(counts), rows[4]["count"], rows[4]["buckets"][-1], rows[5]["buckets"][0])
    return rows


if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] not in ([], ["--capture"]):
        raise SystemExit("python3 -B check.py [--capture]")
    for name, counts in [("run", [4, 1, 2, 3, 1, 2]), ("extended", [4, 1, 2, 3, 1, 2, 1])]:
        trial.DATA["counts"] = counts
        results = []
        for n in (1, 2):
            path = root / f"{name}{n}.json"
            if sys.argv[1:]:
                if path.exists():
                    raise FileExistsError(path)
                with path.open("x") as out:
                    print(json.dumps(trial.capture(n), indent=2), file=out)
            results.append(verify(json.loads(path.read_text()), n, counts))
        assert results[0] == results[1]
