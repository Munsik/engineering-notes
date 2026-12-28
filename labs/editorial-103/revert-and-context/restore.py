"""Capture or replay a bounded, two-stage synthetic job in each disposable node."""
import json
from pathlib import Path
import sys
import time

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "forecast-and-limits"))
import trial

start, hour = trial.START, trial.HOUR
trial.DATA = [{"ts": start + h * hour, "value": 1000 if h == 175 else 10 + h % 3}
              for h in range(192)]


def sequence(req, run, sleep=time.sleep):
    req("GET", "?filter_path=version.number")
    req("GET", "_license?filter_path=license.type,license.status")
    req("PUT", "sample", {"settings": {"number_of_replicas": 0},
        "mappings": {"properties": {"ts": {"type": "date"}, "value": {"type": "double"}}}})
    body = "".join('{"index":{}}\n' + json.dumps(d) + "\n" for d in trial.DATA)
    req("POST", "sample/_bulk?refresh=true&filter_path=errors", body)
    job = "_ml/anomaly_detectors/series"
    feed = "_ml/datafeeds/feed-series"
    req("PUT", job, {"analysis_config": {"bucket_span": "1h", "detectors": [trial.MEAN]},
                     "analysis_limits": {"model_memory_limit": "16mb"}, "data_description": {"time_field": "ts"}})
    req("PUT", feed, {"job_id": "series", "indices": ["sample"]})

    def ingest(a, b):
        req("POST", job + "/_open")
        req("POST", feed + "/_start", {"start": str(start+a*hour), "end": str(start+b*hour)})
        for _ in range(90):
            stats = req("GET", job + "/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count")
            if stats["jobs"][0]["state"] == "closed":
                return
            sleep(1)
        raise TimeoutError("feed")

    def measure(label):
        req("POST", job + "/results/records?filter_path=count,records.timestamp,records.record_score",
            {"start": str(start+168*hour), "end": str(start+192*hour),
             "exclude_interim": True, "page": {"size": 24}}, label)

    ingest(0, 168)
    snap = req("GET", job + "/model_snapshots?filter_path=model_snapshots.snapshot_id,model_snapshots.timestamp,model_snapshots.latest_record_time_stamp,model_snapshots.latest_result_time_stamp")
    sid = snap["model_snapshots"][0]["snapshot_id"]
    ingest(168, 192)
    measure("before")
    req("POST", job + "/model_snapshots/" + sid + "/_revert?filter_path=model.snapshot_id",
        {"delete_intervening_results": True})
    measure("reverted")
    ingest(168, 192)
    measure("replayed")
    req("POST", job + "/_reset")
    measure("reset")


def check(data, n):
    assert data["run"] == n and data["input"] == trial.DATA
    calls = iter(data["calls"])
    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:5] == [method, path, body, tag, 200]
        if tag:
            print(n, tag, row[-1])
        return row[-1]
    sequence(replay, n, lambda _: None)
    assert next(calls, None) is None


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["--capture"])
    trial.sequence = sequence
    for n in [1, 2]:
        dest = here / f"ml{n}.json"
        if sys.argv[1:]:
            data = trial.capture(n)
            with dest.open("x") as f:
                json.dump(data, f, indent=2)
                f.write("\n")
        check(json.loads(dest.read_text()), n)
