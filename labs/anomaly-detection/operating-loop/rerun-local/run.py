"""Repeat the ml/10 operating-loop cases on a disposable local Elasticsearch/Kibana 9.6.0 (PLAN.md).

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... \
        python3 -B run.py results/run1

Input: ../gen_metrics.py samples() with a fixed now. Requests: ../operating-loop.console, plus the two
control jobs and the verdict variants in PLAN.md. Credentials come from the environment and are never
written out. Original results under ../results and ../../../replay/results are not touched.
"""

import copy
import datetime as dt
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
sys.path.insert(0, str(SRC))
from gen_metrics import samples  # noqa: E402

ES, KB, PW = os.environ["LAB_ES"], os.environ["LAB_KB"], os.environ["LAB_PW"]
AUTH = ("elastic", PW)
H = {"kbn-xsrf": "lab", "x-elastic-internal-origin": "kibana"}
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=False)
LOG = []
NOW = int(dt.datetime(2026, 12, 27, 1, 10, tzinfo=dt.timezone.utc).timestamp() * 1000)
START = NOW - 14 * 86400000
CUT = NOW - 86400000
CONSOLE = (SRC / "operating-loop.console").read_text()
JOBS = ["lab-loop-control", "lab-loop-latency", "lab-loop-latency-rule", "lab-loop-scope-only"]


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(ms):
    return dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc).isoformat().replace("+00:00", "Z")


def call(method, path, body=None, ndjson=None, expect_ok=True, keep=True):
    url = KB + path[4:] if path.startswith("kbn:") else ES + "/" + path.lstrip("/")
    headers = dict(H)
    if ndjson is not None:
        headers["content-type"] = "application/x-ndjson"
    r = requests.request(method, url, json=None if ndjson is not None else body, data=ndjson,
                         auth=AUTH, headers=headers, timeout=300)
    try:
        resp = r.json()
    except ValueError:
        resp = r.text
    logged = resp
    if ndjson is not None and isinstance(resp, dict):
        logged = {"errors": resp.get("errors"), "items": len(resp.get("items", []))}
    elif not keep and isinstance(resp, dict):
        logged = {"hits": len(resp.get("hits", {}).get("hits", []))}
    LOG.append({"at": now().isoformat(timespec="milliseconds"), "method": method, "path": path,
                "status": r.status_code, "body": None if ndjson is not None else body, "response": logged})
    if expect_ok and not r.ok:
        save("requests", LOG)
        raise RuntimeError(method, path, r.status_code, str(resp)[:400])
    return r.status_code, resp


def save(name, obj):
    (OUT / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def console(name):
    """Body of the first console request whose line is exactly `name`."""
    m = re.search(r"^" + re.escape(name) + r"\n", CONSOLE, re.M)
    return json.JSONDecoder().raw_decode(CONSOLE, m.end())[0]


def search(index, query, size=10000, sort="timestamp", source=None):
    body = {"size": size, "query": query, "sort": [{sort: "asc"}]}
    if source:
        body["_source"] = source
    _, res = call("POST", index + "/_search?ignore_unavailable=true", body, expect_ok=False, keep=False)
    if not (isinstance(res, dict) and "hits" in res):
        return {"error": res}
    return [h["_source"] for h in res["hits"]["hits"]]


def wait_closed(jobs, limit=3600):
    t0 = time.time()
    while time.time() - t0 < limit:
        _, s = call("GET", "_ml/anomaly_detectors/" + ",".join(jobs) + "/_stats", keep=False)
        _, d = call("GET", "_ml/datafeeds/" + ",".join("datafeed-" + j for j in jobs) + "/_stats", keep=False)
        if all(x["state"] == "closed" for x in s["jobs"]) and all(x["state"] == "stopped" for x in d["datafeeds"]):
            return
        time.sleep(15)
    raise RuntimeError("jobs did not close")


def stats(label):
    _, s = call("GET", "_ml/anomaly_detectors/" + ",".join(JOBS) + "/_stats")
    return {"label": label, "jobs": {x["job_id"]: x["data_counts"] for x in s["jobs"]}}


def part_a():
    idx = "lab-loop-metrics"
    call("PUT", idx, {"settings": {"number_of_shards": 1, "number_of_replicas": 0}, "mappings": {"properties": {
        "@timestamp": {"type": "date"}, "host.name": {"type": "keyword"}, "service.name": {"type": "keyword"},
        "latency_ms": {"type": "double"}, "requests": {"type": "long"}, "errors": {"type": "long"}}}})
    lines, total = [], 0
    for s in samples(START, NOW):
        lines += ['{"index":{}}', json.dumps(s)]
        total += 1
        if len(lines) >= 20000:
            _, r = call("POST", idx + "/_bulk", ndjson="\n".join(lines) + "\n")
            assert not r["errors"]
            lines = []
    if lines:
        _, r = call("POST", idx + "/_bulk", ndjson="\n".join(lines) + "\n")
        assert not r["errors"]
    call("POST", idx + "/_refresh")
    save("a-input", {"start": iso(START), "now": iso(NOW), "cut": iso(CUT), "docs": total})

    call("PUT", "_ml/filters/lab-loop-planned-hosts", console("PUT _ml/filters/lab-loop-planned-hosts"))
    j1 = console("PUT _ml/anomaly_detectors/lab-loop-latency")
    j2 = console("PUT _ml/anomaly_detectors/lab-loop-latency-rule")
    defs = {"lab-loop-latency": j1, "lab-loop-latency-rule": j2}
    for extra in ["lab-loop-control", "lab-loop-scope-only"]:
        b = copy.deepcopy(j2)
        b["description"] = "PLAN.md control job (" + extra + ")"
        defs[extra] = b
    for j in JOBS:
        call("PUT", "_ml/anomaly_detectors/" + j, defs[j])
        call("PUT", "_ml/datafeeds/datafeed-" + j, {"job_id": j, "indices": [idx]})
    save("a-jobs", defs)

    for j in JOBS:
        call("POST", "_ml/anomaly_detectors/" + j + "/_open")
    for j in JOBS:
        call("POST", "_ml/datafeeds/datafeed-" + j + "/_start", {"start": iso(START), "end": iso(CUT)})
    wait_closed(JOBS)
    seg = [stats("segment 1")]
    print(f"{now():%H:%M:%S} segment 1 done", flush=True)

    for j in JOBS:
        call("POST", "_ml/anomaly_detectors/" + j + "/_open")
    t_change = now()
    call("POST", "_ml/filters/lab-loop-planned-hosts/_update", console("POST _ml/filters/lab-loop-planned-hosts/_update"))
    upd = console("POST _ml/anomaly_detectors/lab-loop-latency-rule/_update")
    call("POST", "_ml/anomaly_detectors/lab-loop-latency-rule/_update", upd)
    scope_only = copy.deepcopy(upd)
    del scope_only["detectors"][0]["custom_rules"][0]["conditions"]
    call("POST", "_ml/anomaly_detectors/lab-loop-scope-only/_update", scope_only)
    _, after = call("GET", "_ml/anomaly_detectors/" + ",".join(JOBS))
    save("a-jobs-after-change", after)
    time.sleep(5)
    save("a-notifications-after-change", search(".ml-notifications-*", {"bool": {"filter": [
        {"terms": {"job_id": JOBS + [""]}}, {"range": {"timestamp": {"gte": t_change.isoformat()}}}]}}))

    for j in JOBS:
        call("POST", "_ml/datafeeds/datafeed-" + j + "/_start", {"end": iso(NOW)})
    wait_closed(JOBS)
    seg.append(stats("segment 2"))
    save("a-data-counts", seg)
    print(f"{now():%H:%M:%S} segment 2 done", flush=True)

    save("a-records", search(".ml-anomalies-*", {"bool": {"filter": [
        {"terms": {"job_id": JOBS}}, {"term": {"result_type": "record"}},
        {"terms": {"partition_field_value": ["h07", "h12"]}},
        {"range": {"timestamp": {"gte": iso(NOW - 4 * 86400000)}}}]}},
        source=["job_id", "timestamp", "partition_field_value", "record_score", "actual", "typical"]))
    save("a-notifications", search(".ml-notifications-*", {"terms": {"job_id": JOBS}}))

    # B. triage (console #8 lookup index, #9 query with a fixed NOW)
    call("PUT", "lab-asset-criticality", console("PUT lab-asset-criticality"))
    nd = CONSOLE.split("POST lab-asset-criticality/_bulk?refresh=true\n", 1)[1].split("\n\n", 1)[0] + "\n"
    call("POST", "lab-asset-criticality/_bulk?refresh=true", ndjson=nd)
    q9 = CONSOLE.split("# 9.", 1)[1].split('"""')[1].strip().replace("NOW()", f'TO_DATETIME("{iso(NOW)}")')
    _, res = call("POST", "_query", {"query": q9})
    save("b-triage", {"query": q9, "response": res})


def part_c():
    call("GET", "kbn:/internal/ml/saved_objects/initialize")
    base = {"rule_type_id": "xpack.ml.anomaly_detection_alert", "consumer": "alerts", "tags": ["notes-loop"],
            "schedule": {"interval": "1m"}, "actions": [],
            "params": {"jobSelection": {"jobIds": ["lab-loop-latency"], "groupIds": []}, "severity": 75,
                       "resultType": "record", "includeInterim": False, "lookbackInterval": "12h",
                       "topNBuckets": 48, "kqlQueryString": None}}
    ids = {"notes-loop-top48": 48, "notes-loop-topdefault": None}
    for rid, top in ids.items():
        b = copy.deepcopy(base)
        b["name"] = rid
        b["params"]["topNBuckets"] = top
        call("POST", "kbn:/api/alerting/rule/" + rid, b)
    save("c-rules-created", {"at": now().isoformat(), "rules": list(ids)})
    time.sleep(240)
    for rid in ids:
        call("POST", "kbn:/api/alerting/rule/" + rid + "/_disable", expect_ok=False)
    time.sleep(5)
    save("c-alerts", search(".alerts-ml.anomaly-detection.alerts-default",
                            {"terms": {"kibana.alert.rule.uuid": list(ids)}}, sort="@timestamp"))
    save("c-event-log", search(".kibana-event-log-*", {"terms": {"rule.id": list(ids)}}, sort="@timestamp"))
    _, ilm = call("GET", "_ilm/policy/.alerts-ilm-policy", expect_ok=False)
    save("c-ilm", ilm)


def part_d():
    src = (SRC / "../../replay/verdict.py").resolve().read_text()
    assert "for r in [1, 2]" in src  # the inputs below are verdict.py's
    query = (CONSOLE.rsplit("# 10.", 1)[1].split('"""')[1].strip()
             .replace(".alerts-ml.anomaly-detection.alerts-default", "replay-verdicts")
             .replace("NOW()", 'TO_DATETIME("2026-12-18T12:00:00Z")'))
    mapping = console("PUT lab-ad-verdicts")
    base = {"mix": ["true_positive", "false_positive", "true_positive", "unknown", None],
            "pending": ["unknown", None]}
    variants = {
        "V0": base,
        "V1": {**base, "mix": ["true_positive", "false_positive", "true_positive", None, None]},
        "V2": {**base, "mix": ["true_positive", "false_positive", "true_positive", "unknown", "unknown"]},
        "V3": {**base, "mix": ["planned", "false_positive", "true_positive", "unknown", None]},
    }
    out = {}
    for name, groups in list(variants.items()) + [("V4", None)]:
        call("PUT", "lab-ad-verdicts", mapping)
        call("PUT", "replay-verdicts", {"mappings": {"properties": {
            "kibana.alert.uuid": {"type": "keyword"}, "kibana.alert.job_id": {"type": "keyword"},
            "kibana.alert.start": {"type": "date"}}}})
        rows = []
        items = []
        for group, labels in (groups or base).items():
            for i, label in enumerate(labels):
                items.append((group, i, label, f"2026-12-18T00:0{i + 1}:00Z"))
        if name == "V4":
            items.append(("pending", 2, "true_positive", "2026-12-18T00:01:00Z"))
        for group, i, label, at in items:
            id = group + str(i)
            a = {"kibana.alert.uuid": id, "kibana.alert.job_id": group, "kibana.alert.start": "2026-12-18T00:00:00Z"}
            v = {"kibana.alert.uuid": id, "verdict": label, "decided_at": at} if label else None
            call("PUT", "replay-verdicts/_doc/" + id, a)
            if v:
                call("PUT", "lab-ad-verdicts/_doc/" + id, v)
            rows.append([a, v])
        call("POST", "lab-ad-verdicts,replay-verdicts/_refresh")
        _, before = call("POST", "_query", {"query": "FROM replay-verdicts | STATS n = COUNT(*)"})
        _, joined = call("POST", "_query", {"query": "FROM replay-verdicts | LOOKUP JOIN lab-ad-verdicts ON kibana.alert.uuid | STATS n = COUNT(*)"})
        _, res = call("POST", "_query", {"query": query})
        out[name] = {"input": rows, "rows_before_join": before, "rows_after_join": joined, "query": query, "response": res}
        call("DELETE", "lab-ad-verdicts,replay-verdicts")
    save("d-verdicts", out)


def main():
    _, info = call("GET", "")
    _, lic = call("GET", "_license")
    _, kb = call("GET", "kbn:/api/status")
    save("environment", {"elasticsearch": info["version"]["number"], "kibana": kb["version"]["number"],
                         "license": lic["license"]["type"], "started": now().isoformat(timespec="seconds")})
    part_d()
    print(f"{now():%H:%M:%S} verdicts done", flush=True)
    part_a()
    part_c()
    save("requests", LOG)
    print("done", now().isoformat(timespec="seconds"), flush=True)


if __name__ == "__main__":
    main()
