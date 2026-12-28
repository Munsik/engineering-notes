"""Repeat the ml/08 Web logs checks on a disposable local Elasticsearch/Kibana 9.6.0 (PLAN.md).

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... python3 -B run.py results/run1

Requests come from ../../hands-on-lab.console and ../../../replay/hands.py. Every response is kept whole in
requests.json (no filter_path on result calls). Credentials come from the environment and are never
written out.
"""

import copy
import datetime as dt
import json
import os
import re
import statistics
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
ES, KB, PW = os.environ["LAB_ES"], os.environ["LAB_KB"], os.environ["LAB_PW"]
AUTH = ("elastic", PW)
H = {"kbn-xsrf": "lab", "x-elastic-internal-origin": "kibana"}
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=False)
LOG = []
CONSOLE = (HERE.parents[1] / "hands-on-lab.console").read_text()
IDX = "kibana_sample_data_logs"
MIN_1218, MAX_1218 = 1796517542912, 1801777526749
HOUR = 1800100800000  # 2027-01-16T12:00:00Z


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds")


def call(method, path, body=None, expect_ok=True, headers=None):
    url = KB + path[4:] if path.startswith("kbn:") else ES + "/" + path.lstrip("/")
    r = requests.request(method, url, json=body, auth=AUTH, headers={**H, **(headers or {})}, timeout=600)
    try:
        resp = r.json()
    except ValueError:
        resp = r.text
    LOG.append({"at": now(), "method": method, "path": path, "status": r.status_code, "body": body, "response": resp})
    if expect_ok and not r.ok:
        save("requests", LOG)
        raise RuntimeError(method, path, r.status_code, str(resp)[:400])
    return r.status_code, resp


def save(name, obj):
    (OUT / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def console(line):
    m = re.search(r"^" + re.escape(line) + r"\n", CONSOLE, re.M)
    return json.JSONDecoder().raw_decode(CONSOLE, m.end())[0]


def wait_closed(job, limit=600):
    for _ in range(limit):
        st = call("GET", f"_ml/anomaly_detectors/{job}/_stats")[1]["jobs"][0]
        if st["state"] == "closed":
            return st
        time.sleep(1)
    raise TimeoutError(job)


def run_job(job, cfg, feed, start, end):
    call("PUT", f"_ml/anomaly_detectors/{job}", cfg)
    call("PUT", f"_ml/datafeeds/datafeed-{job}", feed)
    call("POST", f"_ml/anomaly_detectors/{job}/_open")
    call("POST", f"_ml/datafeeds/datafeed-{job}/_start", {"start": str(start), "end": str(end)})
    return wait_closed(job)


def all_records(job, **extra):
    out, frm = [], 0
    while True:
        body = {"exclude_interim": True, "sort": "record_score", "desc": True, "page": {"from": frm, "size": 10}, **extra}
        r = call("GET", f"_ml/anomaly_detectors/{job}/results/records", body)[1]
        out += r["records"]
        frm += 10
        if frm >= r["count"]:
            return r["count"], out


def count_records(job, **extra):
    return call("GET", f"_ml/anomaly_detectors/{job}/results/records",
                {"exclude_interim": True, "page": {"size": 0}, **extra})[1]["count"]


def forecast(job):
    call("POST", f"_ml/anomaly_detectors/{job}/_open")
    st, fc = call("POST", f"_ml/anomaly_detectors/{job}/_forecast", {"duration": "7d"}, expect_ok=False)
    out = {"status": st, "response": fc}
    if st == 200:
        for _ in range(120):
            s = call("GET", f"_ml/anomaly_detectors/{job}/_stats")[1]["jobs"][0].get("forecasts_stats", {})
            if s.get("status", {}).get("finished"):
                break
            time.sleep(1)
        q = {"bool": {"filter": [{"term": {"forecast_id": fc["forecast_id"]}}, {"term": {"result_type": "model_forecast"}}]}}
        call("POST", ".ml-anomalies-*/_refresh")
        out["count"] = call("POST", ".ml-anomalies-*/_count", {"query": q})[1]["count"]
        out["breakdown"] = call("POST", ".ml-anomalies-*/_search", {"size": 0, "query": q, "aggs": {"d": {
            "terms": {"field": "detector_index", "size": 10},
            "aggs": {"p": {"terms": {"field": "partition_field_value", "size": 10, "missing": "(none)"}}}}}})[1]["aggregations"]
    call("POST", f"_ml/anomaly_detectors/{job}/_close")
    return out


def lab0():
    return call("POST", f"{IDX}/_search", console("GET kibana_sample_data_logs/_search"))[1]["aggregations"]


def main():
    env = {"es": call("GET", "")[1]["version"], "kibana": call("GET", "kbn:/api/status")[1]["version"],
           "license": call("GET", "_license")[1]["license"], "started": now()}
    save("environment", env)

    # A0 install and check the sample
    call("POST", "kbn:/api/sample_data/logs")
    call("POST", f"{IDX}/_refresh")
    native = lab0()
    flt = {"term": {"event.dataset": "sample_web_logs"}}
    native_filtered = call("POST", f"{IDX}/_count", {"query": {"bool": {"filter": [flt]}}})[1]["count"]
    a0 = {"native": native, "filtered": native_filtered,
          "span": native["max_t"]["value"] - native["min_t"]["value"]}
    a0["ok"] = (a0["span"] == MAX_1218 - MIN_1218 and native["codes"]["value"] == 3
                and native["ips"]["value"] == 1001 and native["urls"]["value"] == 448 and native_filtered == 14074)
    # A2 shift to the 12-18 timestamps
    if a0["ok"]:
        delta = int(MIN_1218 - native["min_t"]["value"])
        a0["delta_ms"] = delta
        call("POST", f"{IDX}/_update_by_query?refresh=true&conflicts=abort", {
            "script": {"lang": "painless", "params": {"d": delta}, "source":
                       # `timestamp` is an alias of `@timestamp` in the sample mapping; only `@timestamp` is in _source.
                       "def t = ctx._source['@timestamp']; ctx._source['@timestamp'] = t instanceof Number ? "
                       "t + params.d : Instant.parse(t).plusMillis(params.d).toString();"}})
        a0["aligned"] = lab0()
        a0["aligned_ok"] = (a0["aligned"]["min_t"]["value"] == MIN_1218 and a0["aligned"]["max_t"]["value"] == MAX_1218)
    save("a0-input", a0)
    if not a0.get("aligned_ok"):
        save("requests", LOG)
        raise SystemExit("input differs from 12-18; stopping (PLAN.md A0/A2)")
    mn, mx = MIN_1218, MAX_1218

    base_cfg = console("PUT _ml/anomaly_detectors/lab-weblogs-advanced")
    base_feed = console("PUT _ml/datafeeds/datafeed-lab-weblogs-advanced")

    # E1 replay of hands.py
    e1 = {}
    for kind in ["advanced", "low", "population"]:
        job = "e-" + kind
        cfg = copy.deepcopy(base_cfg)
        cfg["results_index_name"] = job
        if kind != "advanced":
            cfg["analysis_config"]["detectors"] = [cfg["analysis_config"]["detectors"][2 if kind == "low" else 1]]
        feed = dict(copy.deepcopy(base_feed), job_id=job)
        stats = run_job(job, cfg, feed, mn - 1, mx + 3600000)
        n, recs = all_records(job)
        row = {"stats": stats, "count": n, "records": recs, "count_80": count_records(job, record_score=80)}
        row["snapshots"] = call("GET", f"_ml/anomaly_detectors/{job}/model_snapshots")[1]
        row["forecast"] = forecast(job)
        if kind == "advanced" and row["snapshots"]["count"]:
            snap = row["snapshots"]["model_snapshots"][0]["snapshot_id"]
            row["before_revert"] = count_records(job)
            row["revert"] = call("POST", f"_ml/anomaly_detectors/{job}/model_snapshots/{snap}/_revert",
                                 {"delete_intervening_results": True})[1]
            row["after_revert"] = count_records(job)
        row["reset"] = call("POST", f"_ml/anomaly_detectors/{job}/_reset")[1]
        row["after_reset"] = count_records(job)
        e1[kind] = row
        save("e1-replay", e1)
        print(now(), "E1", kind, n, row["forecast"].get("count", row["forecast"]["status"]), flush=True)

    # E2 Lab 2 as written, with the estimate request
    q = {"bool": {"filter": [flt]}}
    card = call("POST", f"{IDX}/_search", {"size": 0, "query": q, "aggs": {
        "codes": {"cardinality": {"field": "response.keyword"}}, "ips": {"cardinality": {"field": "clientip"}},
        "h": {"date_histogram": {"field": "timestamp", "fixed_interval": "1h"}, "aggs": {
            "codes": {"cardinality": {"field": "response.keyword"}}, "ips": {"cardinality": {"field": "clientip"}}}}}})[1]["aggregations"]
    m = re.search(r"^POST _ml/anomaly_detectors/_estimate_model_memory\n(\{.*?\n\})", CONSOLE, re.M | re.S)
    est_text = (m[1].replace("<codes>", str(card["codes"]["value"])).replace("<ips>", str(card["ips"]["value"]))
                .replace("<hourly_codes>", str(max(b["codes"]["value"] for b in card["h"]["buckets"])))
                .replace("<hourly_ips>", str(max(b["ips"]["value"] for b in card["h"]["buckets"]))))
    estimate = call("POST", "_ml/anomaly_detectors/_estimate_model_memory", json.loads(est_text))[1]
    cfg = dict(copy.deepcopy(base_cfg), results_index_name="e-lab2")
    stats2 = run_job("e-lab2", cfg, dict(copy.deepcopy(base_feed), job_id="e-lab2"), mn, mx + 1)
    save("e2-lab2", {"cardinality": {k: v for k, v in card.items() if k != "h"}, "estimate_request": json.loads(est_text),
                     "estimate": estimate, "stats": stats2})
    print(now(), "E2", stats2["data_counts"]["processed_record_count"], flush=True)

    # E3 Lab 3 results with the raw hour
    n, recs = all_records("e-lab2")
    infl = call("GET", "_ml/anomaly_detectors/e-lab2/results/influencers",
                {"sort": "influencer_score", "desc": True, "page": {"size": 100}})[1]
    buckets = call("GET", "_ml/anomaly_detectors/e-lab2/results/buckets",
                   {"exclude_interim": True, "sort": "anomaly_score", "desc": True, "page": {"size": 100}})[1]
    hq = {"bool": {"filter": [flt, {"range": {"timestamp": {"gte": HOUR, "lt": HOUR + 3600000, "format": "epoch_millis"}}}]}}
    hour = call("POST", f"{IDX}/_search", {"size": 0, "query": hq, "aggs": {
        "codes": {"terms": {"field": "response.keyword"}},
        "ips": {"terms": {"field": "clientip", "size": 5}, "aggs": {"urls": {"cardinality": {"field": "url.keyword"}}}},
        "e404": {"filter": {"term": {"response.keyword": "404"}}, "aggs": {"ips": {"terms": {"field": "clientip", "size": 5}}}}}})[1]
    hourly = call("POST", f"{IDX}/_search", {"size": 0, "query": q, "aggs": {
        "h": {"date_histogram": {"field": "timestamp", "fixed_interval": "1h"}}}})[1]["aggregations"]["h"]["buckets"]
    counts = [b["doc_count"] for b in hourly]
    save("e3-results", {"count": n, "records": recs, "influencers": infl, "buckets": buckets, "hour": hour,
                        "hourly_median": statistics.median(counts), "hours": len(counts)})
    print(now(), "E3", n, flush=True)

    # E4 sample module jobs
    e4 = {}
    body = {"indexPatternName": IDX, "prefix": "", "groups": [], "startDatafeed": False, "useDedicatedIndex": False}
    st, resp = call("POST", "kbn:/internal/ml/modules/setup/sample_data_weblogs", body, expect_ok=False,
                    headers={"elastic-api-version": "1"})
    e4["setup"] = {"status": st, "response": resp}
    ok_jobs = [j["id"] for j in resp.get("jobs", []) if j.get("success")] if isinstance(resp, dict) else []
    if st == 200 and len(ok_jobs) == 3:
        e4["jobs"] = call("GET", "_ml/anomaly_detectors/" + ",".join(ok_jobs))[1]
        e4["feeds"] = call("GET", "_ml/datafeeds/" + ",".join("datafeed-" + j for j in ok_jobs))[1]
        e4["stats"] = {}
        for j in ok_jobs:
            call("POST", f"_ml/anomaly_detectors/{j}/_open")
            call("POST", f"_ml/datafeeds/datafeed-{j}/_start", {"start": str(mn), "end": str(mx + 1)})
        for j in ok_jobs:
            e4["stats"][j] = wait_closed(j)
        e4["overall"] = {}
        for n_ in (1, 2, 3):
            e4["overall"][n_] = call("GET", "_ml/anomaly_detectors/" + ",".join(sorted(ok_jobs)) + "/results/overall_buckets",
                                     {"top_n": n_, "overall_score": 50, "exclude_interim": True})[1]
        e4["forecast"] = {j: forecast(j) for j in ("low_request_rate", "url_scanning") if j in ok_jobs}
    save("e4-sample-jobs", e4)
    print(now(), "E4", st, ok_jobs, flush=True)
    save("requests", LOG)
    print(now(), "done", flush=True)


try:
    main()
finally:
    save("requests", LOG)
