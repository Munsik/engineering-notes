"""Repeat the detection/02 experiments on a disposable local Elasticsearch/Kibana 9.6.0 (PLAN.md).

    LAB_ES=http://localhost:19200 LAB_KB=http://localhost:15601 LAB_PW=... \
        python3 -B run.py results/run1

A: the ECH run of 2026-12-14 with its operation offsets. B: one setting changed per rule.
C: policy scope and grouping checks. No external actions: policies call workflows that write
documents. Credentials come from the environment and are never written out.
"""

import copy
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
LOCK = threading.Lock()


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def call(method, path, body=None, ndjson=None, expect_ok=True, quiet=False):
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
    elif "ignore_unavailable" in path and isinstance(resp, dict):
        logged = {"hits": len(resp.get("hits", {}).get("hits", []))}
    if not quiet:
        with LOCK:
            LOG.append({"at": now().isoformat(timespec="milliseconds"), "method": method, "path": path,
                        "status": r.status_code, "body": None if ndjson is not None else body,
                        "response": logged})
    if expect_ok and not r.ok:
        save("requests", LOG)
        raise RuntimeError(method, path, r.status_code, str(resp)[:400])
    return r.status_code, resp


def save(name, obj):
    with LOCK:
        (OUT / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def parse_console(text):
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


def console(path):
    return parse_console(Path(path).read_text())


def run_requests(reqs, strict=True):
    for method, path, body, nd in reqs:
        call(method, path, body, nd, expect_ok=strict and method != "DELETE")


def body_of(reqs, path):
    return copy.deepcopy(next(b for m, p, b, n in reqs if p == path))


def gen_data():
    shutil.copy(SRC / "gen.py", WORK / "gen.py")
    p = subprocess.run([sys.executable, "-B", "gen.py", "01-data.console"], cwd=WORK,
                       capture_output=True, text=True, check=True)
    m = re.search(r"T0 (\S+) docs (\d+)", p.stdout)
    t0 = dt.datetime.strptime(m[1], "%Y-%m-%dT%H:%M:%S.000Z").replace(tzinfo=dt.timezone.utc)
    run_requests(console(WORK / "01-data.console"))
    return t0, int(m[2])


def wait_until(t, label):
    d = (t - now()).total_seconds()
    print(f"{now():%H:%M:%S} wait {d:.0f}s -> {label}", flush=True)
    if d > 0:
        time.sleep(d)


def dump(index, query, name, sort="@timestamp"):
    req = {"size": 10000, "query": query}
    if sort:
        req["sort"] = [{sort: "asc"}]
    _, res = call("POST", index + "/_search?ignore_unavailable=true", req, expect_ok=False)
    if not (isinstance(res, dict) and "hits" in res):
        save(name, {"error": res})
        return
    save(name, [h["_source"] for h in res["hits"]["hits"]])


def since(t):
    return {"range": {"@timestamp": {"gte": iso(t)}}}


def esql(q):
    return call("POST", "_query", {"query": q}, expect_ok=False)[1]


def workflow(wid, index):
    yaml = ("name: " + wid + "\ndescription: notes-96 lab. Records each action policy invocation.\n"
            "enabled: true\ntags: [notes-96]\ntriggers:\n  - type: manual\nsteps:\n  - name: record\n"
            "    type: elasticsearch.index\n    with:\n      index: " + index + "\n      document:\n"
            "        executed_at: '{{ execution.startedAt }}'\n        policy_id: '{{ inputs.payload.policyId }}'\n"
            "        group_key: '{{ inputs.payload.groupKey }}'\n        payload_json: '{{ inputs.payload | json }}'\n")
    call("POST", "kbn:/api/workflows/workflow", {"id": wid, "yaml": yaml})


def collect(name, t, rules_v2, classic, notify):
    meta = {"collected_at": now().isoformat(timespec="seconds")}
    dump(".rule-events", {"bool": {"filter": [{"terms": {"rule.id": rules_v2}}, since(t)]}}, name + "-rule-events")
    dump(".alert-actions", since(t), name + "-alert-actions")
    dump(notify, {"match_all": {}}, name + "-notify", sort=None)
    dump(".kibana-event-log-*", {"bool": {"filter": [{"term": {"event.provider": "alerting_v2"}}, since(t)]}},
         name + "-event-log-v2")
    dump(".kibana-event-log-*", {"bool": {"filter": [{"term": {"event.provider": "alerting"}},
                                                     {"terms": {"rule.id": classic}}, since(t)]}},
         name + "-event-log-classic")
    dump(".alerts-stack.alerts-default", {"terms": {"kibana.alert.rule.uuid": classic}}, name + "-classic-alerts",
         sort="kibana.alert.start")
    meta["rules"] = {r: call("GET", "kbn:/api/alerting/v2/rules/" + r, expect_ok=False)[1] for r in rules_v2}
    meta["classic"] = {r: call("GET", "kbn:/api/alerting/rule/" + r, expect_ok=False)[1] for r in classic}
    meta["policies"] = call("GET", "kbn:/api/alerting/v2/action_policies?per_page=50")[1]
    meta["event_log_summary"] = esql(
        'FROM .kibana-event-log-* | WHERE event.provider == "alerting_v2" AND @timestamp >= TO_DATETIME("'
        + iso(t) + '") | STATS n = COUNT(*), first_seen = MIN(@timestamp), last_seen = MAX(@timestamp) BY event.action')
    save(name + "-meta", meta)
    save("requests", LOG)


def exp_a():
    t0, docs = gen_data()
    save("a-plan", {"T0": iso(t0), "docs": docs})
    rp = console(SRC / "02-rules-policy.console")
    wf = console(SRC / "03-workflow.console")
    rules = ["notes-96-ua-keep", "notes-96-ua-ignore", "notes-96-ua-signal"]
    classic = ["notes-96-classic-esql"]
    wait_until(t0 + dt.timedelta(minutes=5), "A rules and policy")
    t_start = now()
    run_requests(rp)
    wait_until(t0 + dt.timedelta(minutes=8), "A workflow")
    run_requests(wf)
    wait_until(t0 + dt.timedelta(minutes=14, seconds=30), "A no_data query")
    save("a-no-data-query", esql('FROM .rule-events | WHERE type == "alert" AND status == "no_data" '
                                 '| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash'))
    wait_until(t0 + dt.timedelta(minutes=22), "A first collection")
    collect("a-22", t_start, rules, classic, "notes-96-ua-notify")
    wait_until(t0 + dt.timedelta(minutes=30), "A second collection")
    collect("a-30", t_start, rules, classic, "notes-96-ua-notify")
    run_requests(console(SRC / "04-cleanup.console"), strict=False)


def exp_b():
    t0, docs = gen_data()
    save("b-plan", {"T0": iso(t0), "docs": docs})
    rp = console(SRC / "02-rules-policy.console")
    u0 = body_of(rp, "kbn:/api/alerting/v2/rules/notes-96-ua-ignore")
    u0["metadata"].update(name="notes-96 b U0", routing_tags=["notes-96-b"])
    variants = {
        "notes-96-b-u0": {},
        "notes-96-b-p1": {"state_transition": {"pending": {"count": 1}, "recovering": {"count": 0}}},
        "notes-96-b-r1": {"state_transition": {"pending": {"count": 0}, "recovering": {"count": 1}}},
        "notes-96-b-kl": {"no_data": {"strategy": "keep_last"}},
        "notes-96-b-rs": {"no_data": {"strategy": "resolve"}},
        "notes-96-b-rs-r1": {"no_data": {"strategy": "resolve"},
                             "state_transition": {"pending": {"count": 0}, "recovering": {"count": 1}}},
        "notes-96-b-nt": {"metadata": {"name": "notes-96 b NT", "tags": ["notes-96"]}},
        "notes-96-b-wf": {"metadata": {"name": "notes-96 b WF", "tags": ["notes-96"], "routing_tags": ["notes-96-wf"]}},
    }
    bodies = {}
    for rid, change in variants.items():
        b = copy.deepcopy(u0)
        b.update(copy.deepcopy(change))
        if "metadata" not in change:
            b["metadata"]["name"] = "notes-96 b " + rid
        bodies[rid] = b
    sig = copy.deepcopy(u0)
    sig["kind"] = "signal"
    sig["metadata"]["name"] = "notes-96 b SIG"
    classic_base = body_of(rp, "kbn:/api/alerting/rule/notes-96-classic-esql")
    workflow("workflow-notes96-b-early", "notes-96-b-notify")
    wait_until(t0 + dt.timedelta(minutes=5), "B rules and policies")
    t_start = now()
    pol = body_of(rp, "kbn:/api/alerting/v2/action_policies/notes-96-ua-policy")
    for pid, tag, wid in [("notes-96-b-pb", "notes-96-b", "workflow-notes96-b-early"),
                          ("notes-96-b-early", "notes-96-wf", "workflow-notes96-b-early"),
                          ("notes-96-b-late", "notes-96-wf", "workflow-notes96-b-late")]:
        p = copy.deepcopy(pol)
        p.update(name=pid, destinations=[{"type": "workflow", "id": wid}], matcher={"tags": [tag]})
        call("PUT", "kbn:/api/alerting/v2/action_policies/" + pid, p)
    for rid, b in bodies.items():
        call("PUT", "kbn:/api/alerting/v2/rules/" + rid, b)
    st, resp = call("PUT", "kbn:/api/alerting/v2/rules/notes-96-b-sig", sig, expect_ok=False)
    dropped = []
    while st == 400 and isinstance(resp, dict):
        m = re.search(r"\[([a-z_]+)\]", str(resp.get("message", "")))
        key = m[1] if m else None
        if key not in sig:
            break
        dropped.append(key)
        del sig[key]
        st, resp = call("PUT", "kbn:/api/alerting/v2/rules/notes-96-b-sig", sig, expect_ok=False)
    save("b-signal-create", {"status": st, "dropped": dropped, "body": sig})
    classic = []
    for n in [1, 2]:
        rid = "notes-96-b-c" + str(n)
        c = copy.deepcopy(classic_base)
        c.update(name=rid, alert_delay={"active": n})
        call("POST", "kbn:/api/alerting/rule/" + rid, c)
        classic.append(rid)
    wait_until(t0 + dt.timedelta(minutes=8), "B late workflow")
    workflow("workflow-notes96-b-late", "notes-96-b-notify")
    rules = list(bodies) + ["notes-96-b-sig"]
    wait_until(t0 + dt.timedelta(minutes=22), "B first collection")
    collect("b-22", t_start, rules, classic, "notes-96-b-notify")
    wait_until(t0 + dt.timedelta(minutes=30), "B second collection")
    collect("b-30", t_start, rules, classic, "notes-96-b-notify")
    for r in rules:
        call("DELETE", "kbn:/api/alerting/v2/rules/" + r, expect_ok=False)
    for r in classic:
        call("DELETE", "kbn:/api/alerting/rule/" + r, expect_ok=False)
    for p in ["notes-96-b-pb", "notes-96-b-early", "notes-96-b-late"]:
        call("DELETE", "kbn:/api/alerting/v2/action_policies/" + p, expect_ok=False)
    for w in ["workflow-notes96-b-early", "workflow-notes96-b-late"]:
        call("DELETE", "kbn:/api/workflows/workflow/" + w, expect_ok=False)


def exp_c():
    idx, notify = "notes-96-pc-lat", "notes-96-pc-notify"
    call("PUT", idx, {"mappings": {"properties": {"@timestamp": {"type": "date"},
                                                  "service.name": {"type": "keyword"},
                                                  "latency_ms": {"type": "float"}}}})
    stop = threading.Event()
    rng = random.Random(61)

    def send():
        while not stop.is_set():
            d = {"@timestamp": iso(now()), "service.name": "west", "latency_ms": 3000 + rng.randint(-100, 100)}
            call("POST", idx + "/_doc?refresh=true", d, quiet=True)
            stop.wait(10)

    th = threading.Thread(target=send, daemon=True)
    th.start()
    workflow("workflow-notes96-pc", notify)
    rp = console(SRC / "02-rules-policy.console")
    base = body_of(rp, "kbn:/api/alerting/v2/rules/notes-96-ua-ignore")
    base["query"]["base"] = base["query"]["base"].replace("notes-96-ua-lat", idx)
    route = copy.deepcopy(base)
    route["metadata"] = {"name": "notes-96 pc route", "tags": ["notes-96"], "routing_tags": ["notes-96-route"]}
    label = copy.deepcopy(base)
    label["metadata"] = {"name": "notes-96 pc label", "tags": ["notes-96", "notes-96-route"]}
    pol = body_of(rp, "kbn:/api/alerting/v2/action_policies/notes-96-ua-policy")
    pol.update(destinations=[{"type": "workflow", "id": "workflow-notes96-pc"}],
               throttle={"strategy": "every_time"})
    both = ["notes-96-route", "ops"]
    policies = {
        "notes-96-pc-base": {"tags": ["notes-96-route"]},
        "notes-96-pc-both": {"tags": both},
        "notes-96-pc-false": {"tags": both, "expression": 'data.severity: "critical"'},
        "notes-96-pc-true": {"tags": both, "expression": 'data.severity: "high"'},
        "notes-96-pc-all": None,
    }
    checks = {}
    for pid, matcher in policies.items():
        p = copy.deepcopy(pol)
        p["name"] = pid
        if matcher is None:
            del p["matcher"]
        else:
            p["matcher"] = matcher
        checks[pid] = call("PUT", "kbn:/api/alerting/v2/action_policies/" + pid, p, expect_ok=False)[0]
    p = copy.deepcopy(pol)
    p.update(name="notes-96-pc-empty", matcher={})
    checks["empty_matcher"] = call("PUT", "kbn:/api/alerting/v2/action_policies/notes-96-pc-empty", p,
                                   expect_ok=False)
    for mode, extra in [("per_alert", {}), ("per_field", {"fields": ["data.service.name"]})]:
        p = copy.deepcopy(pol)
        p.update(name="notes-96-pc-int-" + mode, matcher={"tags": ["notes-96-none"]},
                 grouping={"mode": mode, **extra}, throttle={"strategy": "time_interval", "interval": "3m"})
        checks["interval_" + mode] = call("PUT", "kbn:/api/alerting/v2/action_policies/notes-96-pc-int-" + mode,
                                          p, expect_ok=False)
    save("c-policy-responses", checks)
    time.sleep(20)
    t_start = now()
    call("PUT", "kbn:/api/alerting/v2/rules/notes-96-pc-route", route)
    call("PUT", "kbn:/api/alerting/v2/rules/notes-96-pc-label", label)
    time.sleep(270)
    stop.set()
    th.join()
    collect("c", t_start, ["notes-96-pc-route", "notes-96-pc-label"], [], notify)
    for r in ["notes-96-pc-route", "notes-96-pc-label"]:
        call("DELETE", "kbn:/api/alerting/v2/rules/" + r, expect_ok=False)
    for pid in list(policies) + ["notes-96-pc-empty", "notes-96-pc-int-per_alert", "notes-96-pc-int-per_field"]:
        call("DELETE", "kbn:/api/alerting/v2/action_policies/" + pid, expect_ok=False)


def main():
    _, info = call("GET", "")
    _, lic = call("GET", "_license")
    _, kb = call("GET", "kbn:/api/status")
    save("environment", {"elasticsearch": info["version"]["number"], "kibana": kb["version"]["number"],
                         "license": lic["license"]["type"], "started": now().isoformat(timespec="seconds")})
    exp_a()
    print(f"{now():%H:%M:%S} A done", flush=True)
    exp_b()
    print(f"{now():%H:%M:%S} B done", flush=True)
    exp_c()
    shutil.rmtree(WORK)
    save("requests", LOG)
    print("done", now().isoformat(timespec="seconds"), flush=True)


if __name__ == "__main__":
    main()
