"""Repeat the ml/06 rule-execution cases on a disposable local Elasticsearch/Kibana 9.6.0.

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... \
        python3 -B run.py results/run1

Part B repeats labs/replay/timing.py (same input, jobs and rules) without touching its results.
Part A repeats the ECH run of 2026-12-14 with the operation offsets in PLAN.md.
Credentials come from the environment and are never written out. No external actions.
"""

import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
ES, KB, PW = os.environ["LAB_ES"], os.environ["LAB_KB"], os.environ["LAB_PW"]
AUTH = ("elastic", PW)
H = {"kbn-xsrf": "lab", "x-elastic-internal-origin": "kibana"}
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=False)
WORK = OUT / "_gen"
WORK.mkdir()
LOG = []


def now():
    return dt.datetime.now(dt.timezone.utc)


def call(method, path, body=None, ndjson=None, expect_ok=True, keep=True):
    url = KB + path[4:] if path.startswith("kbn:") else ES + "/" + path.lstrip("/")
    headers = dict(H)
    if ndjson is not None:
        headers["content-type"] = "application/x-ndjson"
    r = requests.request(method, url, json=None if ndjson is not None else body, data=ndjson,
                         auth=AUTH, headers=headers, timeout=120)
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


def wait_until(t, label):
    d = (t - now()).total_seconds()
    print(f"{now():%H:%M:%S} wait {d:.0f}s -> {label}", flush=True)
    if d > 0:
        time.sleep(d)


def search(index, query, size=10000, sort="@timestamp"):
    _, res = call("POST", index + "/_search?ignore_unavailable=true",
                  {"size": size, "query": query, "sort": [{sort: "asc"}]}, expect_ok=False, keep=False)
    if not (isinstance(res, dict) and "hits" in res):
        return {"error": res}
    return [h["_source"] for h in res["hits"]["hits"]]


def rule_body(name):
    src = (SRC / "03-rules.console").read_text()
    return json.loads(re.search(r"POST kbn:/api/alerting/rule/" + name + r"\n(\{.*?\n\})", src, re.DOTALL)[1])


def part_b():
    """Same as labs/replay/timing.py: 1,440 one-minute samples, 15 min at 900 ms, two jobs, delay 1 and 2 rules."""
    end = int(time.time() // 300) * 300 - 300
    rng = random.Random(55)
    idx = "replay-spike"
    call("PUT", idx, {"mappings": {"properties": {"ts": {"type": "date"}, "latency_ms": {"type": "long"}}}})
    samples = [{"ts": (end - 86400 + i * 60) * 1000,
                "latency_ms": 900 if 1320 <= i < 1335 else 50 + rng.randrange(10)} for i in range(1440)]
    nd = "".join(f"{json.dumps(x)}\n" for s in samples for x in ({"index": {}}, s))
    call("POST", idx + "/_bulk?refresh=true", ndjson=nd)
    save("b-spike", samples)
    base = rule_body("notes-96-ad-rule")
    jobs, ids = [], []
    for i in [1, 2]:
        n = "timed-" + str(i)
        call("PUT", "_ml/anomaly_detectors/" + n, {
            "analysis_config": {"bucket_span": "5m", "detectors": [{"function": "high_mean", "field_name": "latency_ms"}]},
            "data_description": {"time_field": "ts"}, "analysis_limits": {"model_memory_limit": "32mb"}})
        call("PUT", "_ml/datafeeds/" + n, {"job_id": n, "indices": [idx]})
        call("POST", "_ml/anomaly_detectors/" + n + "/_open")
        jobs.append(n)
    call("GET", "kbn:/internal/ml/saved_objects/initialize")
    for n in jobs:
        for delay in [1, 2]:
            rid = n + "-" + str(delay)
            body = json.loads(json.dumps(base))
            body.update(name=rid, alert_delay={"active": delay})
            body["params"].update(jobSelection={"jobIds": [n], "groupIds": []}, severity=25)
            call("POST", "kbn:/api/alerting/rule/" + rid, body)
            ids.append(rid)
    time.sleep(13)
    for n in jobs:
        call("POST", "_ml/datafeeds/" + n + "/_start", {"start": str((end - 86400) * 1000), "end": str(end * 1000)})
    time.sleep(15 * 14)
    save("b-buckets", search(".ml-anomalies-*", {"bool": {"filter": [
        {"terms": {"job_id": jobs}}, {"term": {"result_type": "bucket"}}, {"range": {"anomaly_score": {"gte": 25}}}]}},
        sort="timestamp"))
    save("b-event-log", search(".kibana-event-log-*", {"terms": {"rule.id": ids}}))
    for rid in ids:
        call("DELETE", "kbn:/api/alerting/rule/" + rid)
    for n in jobs:
        call("POST", "_ml/anomaly_detectors/" + n + "/_close?force=true", expect_ok=False)
    save("requests", LOG)


def run_console(text):
    reqs, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^(GET|POST|PUT|DELETE) (\S+)\s*$", line)
        if m:
            if cur:
                reqs.append(cur)
            cur = [m.group(1), m.group(2), []]
        elif cur is not None and not line.startswith("#"):
            cur[2].append(line)
    if cur:
        reqs.append(cur)
    for method, path, lines in reqs:
        raw = "\n".join(lines).strip()
        if "_bulk" in path:
            call(method, path, ndjson=raw + "\n")
        elif raw:
            call(method, path, json.JSONDecoder().raw_decode(raw)[0])
        else:
            call(method, path)


SNAPS = []
STOP = threading.Event()


def snapshot_loop():
    """Every minute, the job's bucket results with score >= 1, to see renormalization against event.ingested."""
    while not STOP.wait(60):
        q = {"size": 1000, "sort": [{"timestamp": "asc"}], "query": {"bool": {"filter": [
            {"term": {"job_id": "notes-96-ad-ingested"}}, {"term": {"result_type": "bucket"}},
            {"range": {"anomaly_score": {"gte": 1}}}]}}}
        try:
            r = requests.post(ES + "/.ml-anomalies-*/_search?ignore_unavailable=true", json=q, auth=AUTH, timeout=60)
            hits = r.json().get("hits", {}).get("hits", [])
            SNAPS.append({"at": now().isoformat(timespec="seconds"), "status": r.status_code,
                          "buckets": [{k: h["_source"].get(k) for k in ("timestamp", "anomaly_score", "is_interim", "event")}
                                      for h in hits]})
        except Exception as e:  # keep the loop alive and record the failure
            SNAPS.append({"at": now().isoformat(timespec="seconds"), "error": repr(e)})


def part_a():
    shutil.copy(SRC / "gen_ad.py", WORK / "gen_ad.py")
    print(subprocess.run([sys.executable, "-B", "gen_ad.py"], cwd=WORK, capture_output=True, text=True, check=True).stdout)
    plan = json.loads((WORK / "plan.json").read_text())
    N = dt.datetime.fromisoformat(plan["now"].replace("Z", "+00:00"))
    at = lambda m, s=0: N + dt.timedelta(minutes=m, seconds=s)
    run_console((WORK / "01-data.console").read_text())
    wait_until(at(9, 50), "job, open, datafeed")
    run_console((WORK / "02-job.console").read_text())
    snapper = threading.Thread(target=snapshot_loop, daemon=True)
    snapper.start()
    wait_until(at(12, 42), "rule1 (before ML saved object sync)")
    call("POST", "kbn:/api/alerting/rule/notes-96-ad-rule", rule_body("notes-96-ad-rule"))
    wait_until(at(21), "initialize ML saved objects, rule2")
    call("GET", "kbn:/internal/ml/saved_objects/initialize")
    r2 = rule_body("notes-96-ad-rule")
    r2["name"] = "notes-96 ad ingested 2"
    call("POST", "kbn:/api/alerting/rule/notes-96-ad-rule2", r2)
    wait_until(at(45), "spike2 and spike3 input")
    run_console((WORK / "04-spikes.console").read_text())
    wait_until(at(66, 52), "rule3")
    call("POST", "kbn:/api/alerting/rule/notes-96-ad-rule3", rule_body("notes-96-ad-rule3"))
    wait_until(at(72, 41), "rule4")
    call("POST", "kbn:/api/alerting/rule/notes-96-ad-rule4", rule_body("notes-96-ad-rule4"))
    save("a-rule4", call("GET", "kbn:/api/alerting/rule/notes-96-ad-rule4")[1])
    wait_until(at(97), "collect")
    STOP.set()
    snapper.join()
    save("a-plan", plan)
    save("a-bucket-snapshots", SNAPS)
    save("a-event-log", search(".kibana-event-log-*", {"prefix": {"rule.id": "notes-96-ad-rule"}}))
    for rid in ["notes-96-ad-rule", "notes-96-ad-rule2", "notes-96-ad-rule3", "notes-96-ad-rule4"]:
        call("POST", f"kbn:/api/alerting/rule/{rid}/_disable", expect_ok=False)
    save("requests", LOG)


if __name__ == "__main__":
    info = call("GET", "")[1]
    kbs = call("GET", "kbn:/api/status")[1]
    lic = call("GET", "_license")[1]["license"]
    save("environment", {"elasticsearch": info["version"]["number"], "lucene": info["version"]["lucene_version"],
                         "kibana": kbs["version"]["number"], "license": lic["type"],
                         "started": now().isoformat(timespec="seconds")})
    part_b()
    part_a()
    save("requests", LOG)
    shutil.rmtree(WORK)
    print("done", now().isoformat(timespec="seconds"))
