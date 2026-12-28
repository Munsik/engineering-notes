"""Repeat experiments 1-4 of detection/03 on a disposable local Elasticsearch/Kibana 9.6.0.

Only run against an empty local lab. No external actions: notifications go to a workflow
that writes documents. Credentials come from the environment and are never written out.

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... \
        python3 -B run.py results/run1

Operation offsets follow the ECH run of 2026-12-14 (see PLAN.md).
"""

import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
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


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def call(method, path, body=None, ndjson=None, expect_ok=True):
    """path starting with kbn: goes to Kibana. Every call is logged with status and body."""
    if path.startswith("kbn:"):
        url = KB + path[4:]
    else:
        url = ES + "/" + path.lstrip("/")
    headers = dict(H)
    data = None
    if ndjson is not None:
        headers["content-type"] = "application/x-ndjson"
        data = ndjson
    r = requests.request(method, url, json=body if ndjson is None else None, data=data,
                         auth=AUTH, headers=headers, timeout=120)
    try:
        resp = r.json()
    except ValueError:
        resp = r.text
    big = path.endswith("_bulk?refresh=true")
    logged = resp
    if big and isinstance(resp, dict):
        logged = {"errors": resp.get("errors"), "items": len(resp.get("items", []))}
    elif "ignore_unavailable" in path and isinstance(resp, dict):
        logged = {"hits": len(resp.get("hits", {}).get("hits", []))}
    LOG.append({"at": now().isoformat(timespec="milliseconds"), "method": method, "path": path,
                "status": r.status_code, "body": None if big else body, "response": logged})
    if expect_ok and not r.ok:
        save_log()
        raise RuntimeError(method, path, r.status_code, str(resp)[:400])
    return r.status_code, resp


def save(name, obj):
    (OUT / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def save_log():
    save("requests", LOG)


def parse_console(text):
    """Split a Dev Tools file into (method, path, body|ndjson) requests."""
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
    out = []
    for method, path, lines in reqs:
        raw = "\n".join(lines).strip()
        if "_bulk" in path:
            out.append((method, path, None, raw + "\n"))
        elif raw:
            out.append((method, path, json.JSONDecoder().raw_decode(raw)[0], None))
        else:
            out.append((method, path, None, None))
    return out


def run_console(name, skip=()):
    for method, path, body, nd in parse_console((WORK / name).read_text()):
        if any(s in path for s in skip):
            continue
        if method == "DELETE":
            call(method, path, expect_ok=False)
        else:
            call(method, path, body, nd)


def gen(script, *args):
    shutil.copy(SRC / script, WORK / script)
    p = subprocess.run([sys.executable, "-B", script, *args], cwd=WORK, capture_output=True, text=True, check=True)
    return p.stdout


def plan(name):
    return json.loads((WORK / name).read_text())


def wait_until(t, label):
    d = (t - now()).total_seconds()
    print(f"{now():%H:%M:%S} wait {d:.0f}s -> {label}", flush=True)
    if d > 0:
        time.sleep(d)


def group_hash(v):
    return hashlib.sha256(f"service.name|{v}".encode()).hexdigest()


def series_id(rule, svc):
    raw = f"1::rule::default::{rule}::{group_hash(svc)}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")


def latest_alert_id(rule, svc):
    _, res = call("POST", ".rule-events/_search", {
        "size": 1, "sort": [{"@timestamp": "desc"}],
        "query": {"bool": {"filter": [{"term": {"rule.id": rule}}, {"term": {"type": "alert"}},
                                      {"term": {"group_hash": group_hash(svc)}}]}},
        "_source": ["alert.id", "episode.id", "episode.status", "@timestamp"]})
    return res["hits"]["hits"][0]["_source"]["alert"]["id"]


def dump(index, query, name, sort="@timestamp"):
    req = {"size": 10000, "query": query}
    if sort:
        req["sort"] = [{sort: "asc"}]
    _, res = call("POST", index + "/_search?ignore_unavailable=true", req, expect_ok=False)
    if not (isinstance(res, dict) and "hits" in res):
        save(name, {"error": res})
        return 0
    hits = res["hits"]["hits"]
    save(name, [h["_source"] for h in hits])
    return len(hits)


def since(t):
    return {"range": {"@timestamp": {"gte": iso(t)}}}


def snooze_series(rule, svc, until=None):
    body = {} if until is None else {"snoozed_until": iso(until)}
    return call("POST", f"kbn:/internal/alerting/v2/series/{series_id(rule, svc)}/_snooze", body)


def esql(q):
    return call("POST", "_query", {"query": q})[1]


def exp1_and_2():
    print(gen("gen.py"))
    p = plan("plan.json")
    T0 = dt.datetime.fromisoformat(p["T0"].replace("Z", "+00:00"))
    start = T0 - dt.timedelta(minutes=5)
    at = lambda m, s=0: T0 + dt.timedelta(minutes=m, seconds=s)
    run_console("01-data.console")
    # int3 is created later, at the ECH time (+17:50).
    run_console_setup = parse_console((SRC / "02-setup.console").read_text())
    for method, path, body, nd in run_console_setup:
        if "notes-96-ua2-int3" in path:
            int3 = (method, path, body)
            continue
        call(method, path, body, nd)
    timed = parse_console((WORK / "03-timed.console").read_text())
    mw, csnz, psnz = timed
    wait_until(at(9, 20), "ack alpha")
    call("POST", f"kbn:/api/alerting/v2/alerts/{latest_alert_id('notes-96-ua2-main', 'notes96-alpha')}/_ack", {})
    wait_until(at(9, 30), "deactivate beta")
    call("POST", f"kbn:/api/alerting/v2/alerts/{latest_alert_id('notes-96-ua2-main', 'notes96-beta')}/_deactivate",
         {"reason": "notes-96 test: manual resolve"})
    wait_until(at(9, 50), "maintenance window gamma")
    _, mwres = call(mw[0], mw[1], mw[2])
    wait_until(at(10, 10), "classic snooze schedule")
    call(csnz[0], csnz[1], csnz[2])
    wait_until(at(13, 2), "unack alpha")
    call("POST", f"kbn:/api/alerting/v2/alerts/{latest_alert_id('notes-96-ua2-main', 'notes96-alpha')}/_unack", {})
    wait_until(at(15, 22), "snooze eps 6m")
    snooze_series("notes-96-ua2-main", "notes96-eps", now() + dt.timedelta(minutes=6))
    wait_until(at(17, 50), "create int3")
    call(*int3)
    wait_until(at(18, 16), "policy snooze rep1")
    call(psnz[0], psnz[1], psnz[2])
    # A past instant must be rejected.
    past = call("POST", "kbn:/api/alerting/v2/action_policies/notes-96-ua2-pst3/_snooze",
                {"snoozed_until": iso(now() - dt.timedelta(minutes=1))}, expect_ok=False)
    wait_until(at(33), "collect experiment 1")
    collect("exp1", start, "notes-96-ua2", ["notes-96-ua2-main", "notes-96-ua2-meta-nodata", "notes-96-ua2-meta-long"],
            {"T0": p["T0"], "plan": p, "past_snooze_status": past[0], "maintenance_window": mwres})
    call("GET", "kbn:/internal/alerting/rule/notes-96-ua2-classic")
    save("exp1-classic-internal", LOG[-1]["response"])
    save("exp1-classic-public", call("GET", "kbn:/api/alerting/rule/notes-96-ua2-classic")[1])

    print(gen("gen2.py"))
    p2 = plan("plan2.json")
    T1 = dt.datetime.fromisoformat(p2["T1"].replace("Z", "+00:00"))
    run_console("05-data2.console")
    m2 = parse_console((WORK / "06-mw2.console").read_text())[0]
    _, mw2res = call(m2[0], m2[1], m2[2])
    wait_until(T1 + dt.timedelta(minutes=16), "collect experiment 2")
    collect("exp2", T1 - dt.timedelta(minutes=4), "notes-96-ua2", ["notes-96-ua2-main"],
            {"T1": p2["T1"], "plan": p2, "maintenance_window": mw2res})


def collect(name, t, notify_prefix, rules, meta):
    meta = dict(meta)
    meta["collected_at"] = now().isoformat(timespec="seconds")
    save(name + "-meta", meta)
    dump(".rule-events", {"bool": {"filter": [{"terms": {"rule.id": rules}}, since(t)]}}, name + "-rule-events")
    dump(".alert-actions", since(t), name + "-alert-actions")
    dump(notify_prefix + "-notify", {"match_all": {}}, name + "-notify", sort=None)
    dump(".kibana-event-log-*", {"bool": {"filter": [{"term": {"event.provider": "alerting"}}, since(t)]}},
         name + "-classic-event-log")
    dump(".alerts-stack.alerts-default", {"match_all": {}}, name + "-classic-alerts", sort="kibana.alert.start")
    save(name + "-action-policies", call("GET", "kbn:/api/alerting/v2/action_policies?per_page=50")[1])
    save(name + "-maintenance-windows", call("GET", "kbn:/api/maintenance_window/_find")[1])
    save_log()


FIND_OLD = """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| STATS last_at = MAX(@timestamp),
        acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze"
  BY group_hash, rule_id
| WHERE acks > unacks OR snooze_until > NOW()
| LIMIT 50"""

FIND_NEW = """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| EVAL indef_at = CASE(action_type == "snooze" AND expiry IS NULL, @timestamp, NULL)
| STATS acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze",
        last_snooze = MAX(@timestamp) WHERE action_type == "snooze",
        last_unsnooze = MAX(@timestamp) WHERE action_type == "unsnooze",
        last_indef = MAX(indef_at)
  BY group_hash, rule_id
| EVAL snoozed = last_snooze > COALESCE(last_unsnooze, TO_DATETIME("1970-01-01T00:00:00Z"))
    AND (last_indef == last_snooze OR snooze_until > NOW())
| WHERE acks > unacks OR snoozed
| LIMIT 50"""


def exp3():
    print(gen("gen3.py", "4"))
    p = plan("plan3.json")
    T0 = dt.datetime.fromisoformat(p["T0"].replace("Z", "+00:00"))
    at = lambda m, s=0: T0 + dt.timedelta(minutes=m, seconds=s)
    run_console("10-snooze-new-episode.console")
    wait_until(at(3, 23), "snooze snz 1h")
    snooze_series("notes-96-ua3-main", "notes96-snz", now() + dt.timedelta(hours=1))
    wait_until(at(21), "collect experiment 3")
    collect("exp3", T0 - dt.timedelta(minutes=3), "notes-96-ua3", ["notes-96-ua3-main"], {"T0": p["T0"], "plan": p})
    finds = []
    wait_until(at(26, 15), "indefinite snooze ctl")
    snooze_series("notes-96-ua3-main", "notes96-ctl")
    time.sleep(30)
    finds.append({"at": now().isoformat(timespec="seconds"), "after": "ctl indefinite", "old": esql(FIND_OLD), "new": esql(FIND_NEW)})
    wait_until(at(30, 3), "unsnooze ctl")
    call("POST", f"kbn:/internal/alerting/v2/series/{series_id('notes-96-ua3-main', 'notes96-ctl')}/_unsnooze", {})
    time.sleep(30)
    finds.append({"at": now().isoformat(timespec="seconds"), "after": "ctl unsnooze", "old": esql(FIND_OLD), "new": esql(FIND_NEW)})
    wait_until(at(32, 33), "unsnooze snz")
    call("POST", f"kbn:/internal/alerting/v2/series/{series_id('notes-96-ua3-main', 'notes96-snz')}/_unsnooze", {})
    wait_until(at(34), "final find")
    finds.append({"at": now().isoformat(timespec="seconds"), "after": "snz unsnooze", "old": esql(FIND_OLD), "new": esql(FIND_NEW)})
    save("exp3-find-queries", finds)
    dump(".alert-actions", {"bool": {"filter": [since(T0 - dt.timedelta(minutes=3)),
                                                {"terms": {"action_type": ["snooze", "unsnooze"]}}]}},
         "exp3-snooze-records")
    save_log()


def exp4():
    print(gen("gen4.py", "4"))
    p = plan("plan4.json")
    T0 = dt.datetime.fromisoformat(p["T0"].replace("Z", "+00:00"))
    run_console("12-recovery-scope.console")
    wait_until(T0 + dt.timedelta(minutes=20), "collect experiment 4")
    collect("exp4", T0 - dt.timedelta(minutes=3), "notes-96-ua4", ["notes-96-ua4-main"], {"T0": p["T0"], "plan": p})


def cleanup_rules():
    for r in ["notes-96-ua2-main", "notes-96-ua2-meta-nodata", "notes-96-ua2-meta-long",
              "notes-96-ua3-main", "notes-96-ua4-main"]:
        call("POST", f"kbn:/api/alerting/v2/rules/{r}/_disable", expect_ok=False)
    call("POST", "kbn:/api/alerting/rule/notes-96-ua2-classic/_disable", expect_ok=False)


def scope_compare():
    """Same rule and policy; omit scope vs scope.alerting_v2 enabled, both 120 s, aligned 30 s after an evaluation."""
    idx, rule, pol, wf = "notes-96-sc-lat", "notes-96-sc-main", "notes-96-sc-rep1", "workflow-notes96-sc-notify"
    call("PUT", idx, {"mappings": {"properties": {"@timestamp": {"type": "date"}, "service.name": {"type": "keyword"},
                                                  "latency_ms": {"type": "float"}}}})

    def send():
        nd = "".join(json.dumps({"index": {}}) + "\n" + json.dumps(
            {"@timestamp": iso(now()), "service.name": s, "latency_ms": 5000}) + "\n" for s in ["west", "east"])
        call("POST", idx + "/_bulk?refresh=true", ndjson=nd)

    send()
    yaml = ("name: notes-96 sc notify\ndescription: notes-96 lab.\nenabled: true\ntags: [notes-96]\ntriggers:\n"
            "  - type: manual\nsteps:\n  - name: record\n    type: elasticsearch.index\n    with:\n"
            "      index: notes-96-sc-notify\n      document:\n        executed_at: '{{ execution.startedAt }}'\n"
            "        policy_id: '{{ inputs.payload.policyId }}'\n        payload_json: '{{ inputs.payload | json }}'\n")
    call("POST", "kbn:/api/workflows/workflow", {"id": wf, "yaml": yaml})
    call("PUT", f"kbn:/api/alerting/v2/rules/{rule}", {
        "kind": "alert", "metadata": {"name": "notes-96 sc latency", "tags": ["notes-96"], "routing_tags": ["notes-96-sc"]},
        "time_field": "@timestamp", "schedule": {"every": "1m", "lookback": "2m"},
        "query": {"base": f"FROM {idx} | STATS p95_latency_ms = PERCENTILE(latency_ms, 95) BY service.name",
                  "breach": {"segment": "WHERE p95_latency_ms > 2000"}},
        "grouping": {"fields": ["service.name"]}, "state_transition": {"pending": {"count": 0}, "recovering": {"count": 0}},
        "recovery": {"strategy": "no_breach"}, "no_data": {"strategy": "resolve"}})
    call("PUT", f"kbn:/api/alerting/v2/action_policies/{pol}", {
        "name": "notes-96 sc every time", "description": "notes-96 lab.",
        "destinations": [{"type": "workflow", "id": wf}], "matcher": {"tags": ["notes-96-sc"]},
        "grouping": {"mode": "per_alert"}, "throttle": {"strategy": "every_time"}})
    t_start = now()
    windows = []

    def last_eval():
        _, res = call("POST", ".rule-events/_search", {"size": 1, "sort": [{"@timestamp": "desc"}],
                                                        "query": {"term": {"rule.id": rule}}, "_source": ["@timestamp"]})
        hits = res["hits"]["hits"]
        return dt.datetime.fromisoformat(hits[0]["_source"]["@timestamp"].replace("Z", "+00:00")) if hits else None

    # Let the rule open alerts and settle.
    deadline = now() + dt.timedelta(minutes=4)
    while now() < deadline:
        send()
        time.sleep(10)
    for n, cond in enumerate(["omit", "v2", "omit", "v2"]):
        le = last_eval()
        start = le + dt.timedelta(seconds=90)  # 30 s after the next evaluation
        while start - now() < dt.timedelta(seconds=20):
            start += dt.timedelta(minutes=1)
        obj = {"title": f"notes-96 sc {n} {cond}", "enabled": True,
               "schedule": {"custom": {"start": start.strftime("%Y-%m-%dT%H:%M:%S.000Z"), "duration": "2m"}}}
        if cond == "v2":
            obj["scope"] = {"alerting_v2": {"enabled": True}}
        _, res = call("POST", "kbn:/api/maintenance_window", obj)
        windows.append({"n": n, "condition": cond, "request": obj, "last_eval_before": le.isoformat(),
                        "returned_scope": res.get("scope"), "id": res.get("id")})
        end = start + dt.timedelta(minutes=2)
        while now() < end + dt.timedelta(minutes=2):
            send()
            time.sleep(10)
    save("scope-windows", windows)
    dump(".rule-events", {"bool": {"filter": [{"term": {"rule.id": rule}}, since(t_start)]}}, "scope-rule-events")
    dump(".alert-actions", since(t_start), "scope-alert-actions")
    dump("notes-96-sc-notify", {"match_all": {}}, "scope-notify", sort=None)
    save_log()


if __name__ == "__main__":
    info = call("GET", "")[1]
    kbs = call("GET", "kbn:/api/status")[1]
    lic = call("GET", "_license")[1]["license"]
    save("environment", {"elasticsearch": info["version"]["number"], "lucene": info["version"]["lucene_version"],
                         "kibana": kbs["version"]["number"], "kibana_build": kbs["version"].get("build_hash"),
                         "license": lic["type"], "started": now().isoformat(timespec="seconds")})
    exp1_and_2()
    exp3()
    exp4()
    cleanup_rules()
    scope_compare()
    save_log()
    shutil.rmtree(WORK)
    print("done", now().isoformat(timespec="seconds"))
