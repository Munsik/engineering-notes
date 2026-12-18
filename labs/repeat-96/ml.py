"""Two fresh sets of bounded historical datafeeds. Run only on the disposable node in README."""
import json
import sys
import time
import uuid
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "anomaly-detection/operating-loop"))
from gen_metrics import samples

session = requests.Session()
session.trust_env = False
prefix = "enad-" + uuid.uuid4().hex[:10]
end = 1797465600000  # UTC midnight
start = end - 14 * 86400000
hosts = [f"h{i:02}" for i in range(1, 51)]
settings = {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"}
properties = {k: {"type": v} for k, v in zip(
    ["@timestamp", "host.name", "service.name", "latency_ms", "requests", "errors"],
    ["date", "keyword", "keyword", "double", "long", "long"])}
job = "/_ml/anomaly_detectors/"
feed = "/_ml/datafeeds/"


def api(method, path, body=None, **kw):
    r = session.request(method, "http://127.0.0.1:19276" + path, json=body, timeout=120, **kw)
    if not r.ok:
        raise RuntimeError(path, r.text[:1200])
    return r.json()


def load():
    lines = []
    for sample in samples(start, end):
        lines.extend(['{"create":{}}', json.dumps(sample)])
        if len(lines) == 8400:
            out = api("POST", f"/{prefix}/_bulk?filter_path=errors,items.*.error",
                      data="\n".join(lines)+"\n", headers={"Content-Type": "application/x-ndjson"})
            if out["errors"]:
                raise RuntimeError(out)
            lines.clear()
    api("POST", f"/{prefix}/_refresh")
    if lines or api("GET", f"/{prefix}/_count")["count"] != 201600:
        raise RuntimeError("Incomplete input")


def measure(label, span="15m", host=None, skip=False, dual=False):
    name = prefix + "-" + label
    detector = {"function": "high_mean", "field_name": "latency_ms"}
    influencers = ["service.name"]
    if not host:
        detector["partition_field_name"] = "host.name"
        influencers.append("host.name")
    if skip:
        detector["custom_rules"] = [{"actions": ["skip_result"], "conditions": [
            {"applies_to": "actual", "operator": "gt", "value": 120}]}]
    detectors = [detector]
    if dual:
        detectors.append({"function": "high_mean", "field_name": "errors"})
    cfg = {"analysis_config": {"bucket_span": span, "detectors": detectors, "influencers": influencers},
           "analysis_limits": {"model_memory_limit": "16mb" if host else "256mb"},
           "data_description": {"time_field": "@timestamp"}}
    src = {"job_id": name, "indices": [prefix], "frequency": "5m"}
    if host:
        src["query"] = {"term": {"host.name": host}}
    api("PUT", job + name, cfg)
    try:
        api("PUT", feed + name, src)
        api("POST", job + name + "/_open")
        api("POST", feed + name + "/_start", {"start": str(start), "end": str(end)})
        for _ in range(240):
            stats = api("GET", job + name + "/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.model_bytes,jobs.model_size_stats.memory_status,jobs.model_size_stats.total_partition_field_count")["jobs"][0]
            if stats["state"] == "closed":
                break
            time.sleep(.25)
        if (stats["state"] != "closed" or stats["data_counts"]["processed_record_count"] != (4032 if host else 201600)
                or stats["model_size_stats"]["memory_status"] != "ok"):
            raise RuntimeError(stats)
        if host == "h12":
            result = api("GET", job + name + "/results/records?filter_path=count,records.timestamp,records.detector_index,records.actual,records.typical,records.record_score,records.initial_record_score,records.is_interim",
                         {"start": str(end-21600000), "end": str(end-18000000), "page": {"size": 100}, "exclude_interim": True, "sort": "timestamp"})
            stats["window"] = result
        print(label, stats["model_size_stats"]["model_bytes"], flush=True)
        return stats
    finally:
        api("DELETE", job + name + "?force=true&wait_for_completion=true")


def main():
    info = api("GET", "/")
    if info["cluster_name"] != "notes-local-ad" or info["version"]["number"] != "9.6.0":
        raise RuntimeError("Wrong node")
    result = {"version": info["version"], "start": start, "end": end, "settings": settings, "runs": []}
    api("PUT", "/" + prefix, {"settings": settings, "mappings": {"properties": properties}})
    try:
        load()
        for r in (1, 2):
            run = {}
            result["runs"].append(run)
            keys = ["5m", "1h", "skip", "dual", "partition"] + hosts
            for key in (keys if r == 1 else reversed(keys)):
                run[key] = measure(f"r{r}-{key}", key if key in ("5m", "1h") else "15m",
                                   key if key in hosts else None if key == "partition" else "h12",
                                   key == "skip", key == "dual")
                (ROOT / "local-ml.json").write_text(json.dumps(result, indent=2)+"\n")
    finally:
        api("DELETE", "/" + prefix)


if __name__ == "__main__":
    main()
