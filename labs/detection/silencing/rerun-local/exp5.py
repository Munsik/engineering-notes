"""Experiment 5 (PLAN.md): only the group_hash clause of the window scope changes, same service.

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... \
        python3 -B exp5.py run results/run1-exp5
    python3 -B exp5.py analyze results/run1-exp5 results/run2-exp5 > results/exp5-summary.json

Four 15-minute cycles. Window C+1m for 10m; both services breach C+3m to C+6m.
Credentials come from the environment and are never written out. No external actions.
"""

import datetime as dt
import hashlib
import json
import os
import random
import re
import sys
import time
from pathlib import Path

RULE, POL, WF, IDX = "notes-96-gh-main", "notes-96-gh-rep1", "workflow-notes96-gh-notify", "notes-96-gh-lat"
SVC, REF = "notes96-gh", "notes96-ref"
CYCLE, WIN_START, WIN_LEN, BREACH = 15, 1, 10, (3, 6)
CONDITIONS = ["name", "name+hash", "name", "name+hash"]


def group_hash(v):
    return hashlib.sha256(f"service.name|{v}".encode()).hexdigest()


def kql(cond):
    q = f'data.service.name: "{SVC}"'
    return q if cond == "name" else f'{q} or group_hash: "{group_hash(SVC)}"'


def ts(v):
    """ISO time with Z and up to nanoseconds -> aware datetime (microseconds)."""
    m = re.match(r"(.{19})(\.\d+)?(Z|[+-]\d\d:\d\d)?$", v)
    frac = (m.group(2) or ".0")[:7]
    return dt.datetime.fromisoformat(m.group(1) + frac + "+00:00")


def run(out):
    import requests
    es, kb = os.environ["LAB_ES"], os.environ["LAB_KB"]
    auth = ("elastic", os.environ["LAB_PW"])
    hdr = {"kbn-xsrf": "lab", "x-elastic-internal-origin": "kibana"}
    out.mkdir(parents=True, exist_ok=False)
    log = []

    def now():
        return dt.datetime.now(dt.timezone.utc)

    def iso(t):
        return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def save(name, obj):
        (out / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")

    def call(method, path, body=None, ndjson=None, expect_ok=True):
        url = kb + path[4:] if path.startswith("kbn:") else es + "/" + path.lstrip("/")
        h = dict(hdr)
        if ndjson is not None:
            h["content-type"] = "application/x-ndjson"
        r = requests.request(method, url, json=None if ndjson is not None else body, data=ndjson,
                             auth=auth, headers=h, timeout=120)
        try:
            resp = r.json()
        except ValueError:
            resp = r.text
        logged = resp
        if ndjson is not None and isinstance(resp, dict):
            logged = {"errors": resp.get("errors"), "items": len(resp.get("items", []))}
        elif "_search" in path and isinstance(resp, dict):
            logged = {"hits": len(resp.get("hits", {}).get("hits", []))}
        log.append({"at": now().isoformat(timespec="milliseconds"), "method": method, "path": path,
                    "status": r.status_code, "body": None if ndjson is not None else body, "response": logged})
        if expect_ok and not r.ok:
            save("requests", log)
            raise RuntimeError(method, path, r.status_code, str(resp)[:400])
        return r.status_code, resp

    def dump(index, query, name, sort="@timestamp"):
        req = {"size": 10000, "query": query}
        if sort:
            req["sort"] = [{sort: "asc"}]
        _, res = call("POST", index + "/_search?ignore_unavailable=true", req, expect_ok=False)
        save(name, [h["_source"] for h in res["hits"]["hits"]] if isinstance(res, dict) and "hits" in res
             else {"error": res})

    rng = random.Random(59)
    info = call("GET", "")[1]
    kbs = call("GET", "kbn:/api/status")[1]
    save("environment", {"elasticsearch": info["version"]["number"], "kibana": kbs["version"]["number"],
                         "license": call("GET", "_license")[1]["license"]["type"],
                         "started": now().isoformat(timespec="seconds")})
    call("PUT", IDX, {"mappings": {"properties": {"@timestamp": {"type": "date"}, "service.name": {"type": "keyword"},
                                                  "latency_ms": {"type": "float"}}}})
    cycles = []
    t0 = (now() + dt.timedelta(minutes=4)).replace(second=0, microsecond=0)

    def latency(t):
        for i in range(len(CONDITIONS)):
            c = t0 + dt.timedelta(minutes=i * CYCLE)
            if c + dt.timedelta(minutes=BREACH[0]) <= t < c + dt.timedelta(minutes=BREACH[1]):
                return 5000
        return rng.uniform(300, 500)

    def send():
        t = now()
        nd = "".join(json.dumps({"index": {}}) + "\n" + json.dumps(
            {"@timestamp": iso(t), "service.name": s, "latency_ms": round(latency(t))}) + "\n" for s in [SVC, REF])
        call("POST", IDX + "/_bulk?refresh=true", ndjson=nd)

    send()
    yaml = ("name: notes-96 gh notify\ndescription: notes-96 lab.\nenabled: true\ntags: [notes-96]\ntriggers:\n"
            "  - type: manual\nsteps:\n  - name: record\n    type: elasticsearch.index\n    with:\n"
            "      index: notes-96-gh-notify\n      document:\n        executed_at: '{{ execution.startedAt }}'\n"
            "        policy_id: '{{ inputs.payload.policyId }}'\n        payload_json: '{{ inputs.payload | json }}'\n")
    call("POST", "kbn:/api/workflows/workflow", {"id": WF, "yaml": yaml})
    call("PUT", f"kbn:/api/alerting/v2/rules/{RULE}", {
        "kind": "alert", "metadata": {"name": "notes-96 gh latency", "tags": ["notes-96"], "routing_tags": ["notes-96-gh"]},
        "time_field": "@timestamp", "schedule": {"every": "1m", "lookback": "2m"},
        "query": {"base": f"FROM {IDX} | STATS p95_latency_ms = PERCENTILE(latency_ms, 95) BY service.name",
                  "breach": {"segment": "WHERE p95_latency_ms > 2000"}},
        "grouping": {"fields": ["service.name"]}, "state_transition": {"pending": {"count": 0}, "recovering": {"count": 0}},
        "recovery": {"strategy": "no_breach"}, "no_data": {"strategy": "resolve"}})
    call("PUT", f"kbn:/api/alerting/v2/action_policies/{POL}", {
        "name": "notes-96 gh every time", "description": "notes-96 lab.",
        "destinations": [{"type": "workflow", "id": WF}], "matcher": {"tags": ["notes-96-gh"]},
        "grouping": {"mode": "per_alert"}, "throttle": {"strategy": "every_time"}})
    for i, cond in enumerate(CONDITIONS):
        c = t0 + dt.timedelta(minutes=i * CYCLE)
        start = c + dt.timedelta(minutes=WIN_START)
        obj = {"title": f"notes-96 gh {i} {cond}", "enabled": True,
               "schedule": {"custom": {"start": iso(start), "duration": f"{WIN_LEN}m"}},
               "scope": {"alerting_v2": {"enabled": True, "query": {"kql": kql(cond)}}}}
        _, res = call("POST", "kbn:/api/maintenance_window", obj)
        cycles.append({"n": i, "condition": cond, "cycle_start": iso(c), "request": obj,
                       "returned_scope": res.get("scope"), "id": res.get("id")})
        print(f"{now():%H:%M:%S} cycle {i} {cond} window {iso(start)}", flush=True)
    end = t0 + dt.timedelta(minutes=len(CONDITIONS) * CYCLE)
    while now() < end:
        send()
        time.sleep(10)
    save("cycles", cycles)
    since = {"range": {"@timestamp": {"gte": iso(t0 - dt.timedelta(minutes=5))}}}
    dump(".rule-events", {"bool": {"filter": [{"term": {"rule.id": RULE}}, since]}}, "rule-events")
    dump(".alert-actions", {"bool": {"filter": [{"term": {"rule_id": RULE}}, since]}}, "alert-actions")
    dump("notes-96-gh-notify", {"match_all": {}}, "notify", sort=None)
    save("maintenance-windows", call("GET", "kbn:/api/maintenance_window/_find")[1])
    call("POST", f"kbn:/api/alerting/v2/rules/{RULE}/_disable", expect_ok=False)
    save("requests", log)
    print("done", now().isoformat(timespec="seconds"), flush=True)


def analyze(dirs):
    names = {group_hash(SVC): SVC, group_hash(REF): REF}
    res = {}
    for d in map(Path, dirs):
        load = lambda n: json.loads((d / (n + ".json")).read_text())
        cycles, acts, events = load("cycles"), load("alert-actions"), load("rule-events")
        rows = []
        for c in cycles:
            c0 = ts(c["cycle_start"])
            w0, w1 = c0 + dt.timedelta(minutes=WIN_START), c0 + dt.timedelta(minutes=WIN_START + WIN_LEN)
            c1 = c0 + dt.timedelta(minutes=CYCLE)
            row = {"n": c["n"], "condition": c["condition"], "returned_kql": c["returned_scope"]}
            for g, s in names.items():
                mine = [a for a in acts if a.get("group_hash") == g and c0 <= ts(a["@timestamp"]) < c1]
                inw = [a for a in mine if w0 <= ts(a["@timestamp"]) < w1]
                after = [a for a in mine if ts(a["@timestamp"]) >= w1]
                ev = [e for e in events if e.get("group_hash") == g and c0 <= ts(e["@timestamp"]) < c1
                      and e.get("type") == "alert"]
                statuses = [e.get("alert", {}).get("status") for e in ev]
                inactive = [e for e in ev if e.get("alert", {}).get("status") == "inactive"]
                row[s] = {
                    "episode_statuses": statuses,
                    "opened_in_window": bool(ev) and w0 <= ts(ev[0]["@timestamp"]) < w1,
                    "closed_in_window": bool(inactive) and w0 <= ts(inactive[0]["@timestamp"]) < w1,
                    "inactive_event_data": [e.get("data") for e in inactive],
                    "active_notified_in_window": sum(a["action_type"] == "notified" and a.get("alert_status") == "active"
                                                     for a in inw),
                    "recovery_notified": sum(a["action_type"] == "notified" and a.get("alert_status") == "inactive"
                                             for a in mine),
                    "notified_after_window": sum(a["action_type"] == "notified" for a in after),
                    "mw_suppress": sum(a["action_type"] == "suppress" and a.get("action_subtype") == "maintenance_window"
                                       for a in mine),
                }
            rows.append(row)
        res[d.name] = rows
    return res


if __name__ == "__main__":
    if sys.argv[1] == "run":
        run(Path(sys.argv[2]))
    else:
        print(json.dumps(analyze(sys.argv[2:]), ensure_ascii=False, indent=1))
