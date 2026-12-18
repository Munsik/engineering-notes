"""Historical datafeed replay. One hour buckets, last day reserved for evaluation."""

import json
import time
from pathlib import Path

if not __debug__:
    raise SystemExit("These throwaway labs require assertions. Run without -O.")

import requests

hour = 3600000
start = 1794528000000
n = 504
incident = n - 12
root = "http://127.0.0.1:19292/"


def req(method, path, body=None, **kw):
    r = requests.request(method, root + path, json=body, timeout=150, **kw)
    if not r.ok:
        raise ValueError(path, r.status_code, r.text[:430])
    return r.json()


def output(k, v):
    Path("results/" + k + ".json").write_text(
        json.dumps(v, indent=2, ensure_ascii=False) + "\n"
    )


def gen():
    for h in range(n):
        hit = h == incident
        for i in range(1 if hit else 30):
            yield {
                "ts": start + h * hour + i * 1000,
                "kind": "web",
                "status": "500" if hit else ("404" if i % 5 == 0 else "200"),
                "dataset": "app",
                "service": "web",
                "tx": "get",
                "latency": 1700 if hit else 50 + h % 4,
                "rate": 1 if hit else 30,
                "failure": 1 if hit else 0,
            }
        for i in range(150 if hit else 3):
            yield {
                "ts": start + h * hour + i * 1000,
                "kind": "web",
                "status": "500" if hit else "200",
                "dataset": "system",
                "service": "api",
                "tx": "get",
                "latency": 50,
                "rate": 3,
                "failure": 0,
            }
        for i in range(20):
            for j in range(75 if hit and i == 0 else 1):
                yield {
                    "ts": start + h * hour + j * 1000,
                    "kind": "traffic",
                    "client": "c" + str(i),
                    "url": "page" + str(j),
                    "domain": "d" + str(i),
                    "dns": "node" + str(h * 1000 + j) + ".example"
                    if j
                    else "www.example",
                }
        for i in range(4):
            yield {
                "ts": start + h * hour + i * 1000,
                "kind": "host",
                "host": "app" + str(i),
                "wait": (
                    0.85
                    if hit
                    else 0.18
                    if h == incident - 6
                    else 0.01 + (h % 3) * 0.001
                )
                if not i
                else 0.01,
                "proc": "novel" if hit and not i else "common",
                "capacity": 100 + h * 0.1,
            }
        if h % 24 == 8 or hit:
            for i in range(10 if not hit else 1):
                yield {
                    "ts": start + h * hour,
                    "kind": "login",
                    "user": "operator",
                    "region": "r" + str(i),
                }
        for i in range(65 if hit else 2):
            yield {
                "ts": start + h * hour + i * 1000,
                "kind": "msg",
                "dataset": "app",
                "message": "Database connection lost while committing user transaction number "
                + str(i),
            }
        for i in range(2):
            yield {
                "ts": start + h * hour + i * 1000,
                "kind": "msg",
                "dataset": "app",
                "message": "Completed scheduled background sync for local profile "
                + str(i),
            }


def det(f, field=None, by=None, part=None, over=None):
    return {
        k: v
        for k, v in {
            "function": f,
            "field_name": field,
            "by_field_name": by,
            "partition_field_name": part,
            "over_field_name": over,
        }.items()
        if v
    }


one = det("low_count")
two = det("count", part="status")
four = det("high_distinct_count", "url", over="client")
six = det("high_mean", "wait", part="host")
cases = {
    "01": ("web", [one]),
    "02": ("web", [two]),
    "03": (
        "web",
        [
            det(f, k, by="tx", part="service")
            for f, k in [
                ("high_mean", "latency"),
                ("mean", "rate"),
                ("high_mean", "failure"),
                ("low_count", None),
            ]
        ],
    ),
    "04": ("traffic", [four]),
    "05": ("web", [det("low_count", part="dataset")]),
    "06": (
        "host",
        [
            {
                **six,
                "custom_rules": [
                    {
                        "actions": ["skip_result"],
                        "conditions": [
                            {"applies_to": "actual", "operator": "lt", "value": 0.25}
                        ],
                    }
                ],
            }
        ],
    ),
    "06base": ("host", [six]),
    "07": ("host", [det("rare", by="proc", part="host")]),
    "08": ("login", [det("time_of_day", by="user", over="region")]),
    "09": ("traffic", [det("high_info_content", "dns", over="domain")]),
    "10": (
        "msg",
        [{**det("count", by="mlcategory", part="dataset"), "use_null": True}],
    ),
    "11": ("host", [det("mean", "capacity")]),
    "12": ("all", [one, two, four]),
}


def data(idx):
    keys = [
        "kind",
        "status",
        "dataset",
        "service",
        "tx",
        "client",
        "url",
        "domain",
        "dns",
        "host",
        "proc",
        "user",
        "region",
    ]
    req(
        "PUT",
        idx,
        {
            "settings": {"number_of_replicas": 0},
            "mappings": {
                "properties": {
                    "ts": {"type": "date"},
                    "message": {"type": "text"},
                    **{k: {"type": "keyword"} for k in keys},
                }
            },
        },
    )
    buf = []
    for obj in gen():
        buf.extend(['{"create":{}}', json.dumps(obj)])
        if len(buf) >= 6000:
            bulk(idx, buf)
            buf = []
    if buf:
        bulk(idx, buf)
    req("POST", idx + "/_refresh")


def bulk(idx, buf):
    assert not req(
        "POST",
        idx + "/_bulk?filter_path=errors",
        data="\n".join(buf) + "\n",
        headers={"Content-Type": "application/x-ndjson"},
    )["errors"]


def run(idx, label, kind, dets):
    name = idx + "-" + label
    job = "_ml/anomaly_detectors/" + name
    feed = "_ml/datafeeds/" + name
    cfg = {"bucket_span": "1h", "detectors": dets}
    if label == "10":
        cfg.update(
            categorization_field_name="message",
            per_partition_categorization={"enabled": True, "stop_on_warn": True},
        )
    src = {
        "job_id": name,
        "indices": [idx],
        "query": {"term": {"kind": kind}}
        if kind != "all"
        else {"terms": {"kind": ["web", "traffic"]}},
    }
    if label == "01":
        src["query"] = {"term": {"service": "web"}}
    req(
        "PUT",
        job,
        {
            "analysis_config": cfg,
            "data_description": {"time_field": "ts"},
            "analysis_limits": {"model_memory_limit": "64mb"},
        },
    )
    try:
        req("PUT", feed, src)
        req("POST", job + "/_open")
        req(
            "POST",
            feed + "/_start",
            {"start": str(start), "end": str(start + n * hour)},
        )
        for _ in range(300):
            stat = req(
                "GET",
                job
                + "/_stats?filter_path=jobs.state,jobs.data_counts.processed_record_count,jobs.model_size_stats.model_bytes,jobs.model_size_stats.memory_status",
            )["jobs"][0]
            if stat["state"] == "closed":
                break
            time.sleep(0.25)
        assert (
            stat["state"] == "closed"
            and stat["data_counts"]["processed_record_count"] > 0
        )
        record = req(
            "GET",
            job
            + "/results/records?filter_path=count,records.timestamp,records.detector_index,records.actual,records.typical,records.record_score,records.by_field_value,records.partition_field_value,records.over_field_value",
            {
                "start": str(start + (n - 24) * hour),
                "end": str(start + n * hour),
                "exclude_interim": True,
                "page": {"size": 1000},
            },
        )
        assert record["count"] < 1000
        scores = {
            int((x["timestamp"] - start) // hour): 0 for x in record.get("records", [])
        }
        for x in record.get("records", []):
            h = int((x["timestamp"] - start) // hour)
            scores[h] = max(scores[h], x["record_score"])
        result = {
            "stats": stat,
            "input": src,
            "config": cfg,
            "records": record,
            "score": scores.get(incident, 0),
            "other25": sum(x >= 25 for h, x in scores.items() if h != incident),
        }
        if label == "11":
            req("POST", job + "/_open")
            f = req("POST", job + "/_forecast", {"duration": "6h"})
            for _ in range(40):
                rows = req(
                    "POST",
                    ".ml-anomalies-*/_search",
                    {
                        "query": {
                            "bool": {
                                "filter": [
                                    {"term": {"forecast_id": f["forecast_id"]}},
                                    {"term": {"result_type": "model_forecast"}},
                                ]
                            }
                        },
                        "_source": [
                            "forecast_prediction",
                            "timestamp",
                            "forecast_upper",
                            "forecast_lower",
                        ],
                        "sort": ["timestamp"],
                    },
                )["hits"]["hits"]
                if len(rows) >= 6:
                    break
                time.sleep(0.5)
            result["forecast"] = [v["_source"] for v in rows]
        return result
    finally:
        req("DELETE", job + "?force=true&wait_for_completion=true")


if __name__ == "__main__":
    node = req("GET", "")
    assert node["cluster_name"] == "replay-ad"
    for r in [1, 2]:
        idx = "replay-ml-" + str(r)
        if requests.head(root + idx).ok:
            req("DELETE", idx)
        data(idx)
        res = {
            "version": node["version"],
            "start": start,
            "incident": incident,
            "cases": {},
        }
        for key, (kind, ds) in {
            **cases,
            **{"12s" + str(i): ("all", [d]) for i, d in enumerate([one, two, four])},
        }.items():
            try:
                a = run(idx, key, kind, ds)
                print(r, key, a["score"], a["other25"], len(a.get("forecast", [])))
                res["cases"][key] = a
            finally:
                output("ml" + str(r), res)
        req("DELETE", idx)
