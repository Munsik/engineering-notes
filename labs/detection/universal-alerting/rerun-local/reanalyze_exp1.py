"""Reanalyze the round 137 local reruns of the second experiment (silencing rerun-local exp1-*).

    python3 -B reanalyze_exp1.py ../../silencing/rerun-local/results/run1 ../../silencing/rerun-local/results/run2

Not pre-registered: part of these counts was seen while the plan was drafted. Reads only exp1-*.json
in each folder and prints one JSON document. Minutes are relative to the run's T0 (ECH 08:29 = T0).
"""

import collections
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

FILES = ("exp1-notify", "exp1-rule-events", "exp1-alert-actions", "exp1-meta")


def ts(s):
    if s[0].isalpha():  # "Sat Dec 26 2026 15:58:01 GMT+0000 ..."
        return dt.datetime.strptime(s[4:24], "%b %d %Y %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromisoformat(s[:23].rstrip("Z") + "+00:00")


def run(d):
    raw = {f: (d / (f + ".json")).read_bytes() for f in FILES}
    notify = json.loads(raw["exp1-notify"])
    events = json.loads(raw["exp1-rule-events"])
    actions = json.loads(raw["exp1-alert-actions"])
    meta = json.loads(raw["exp1-meta"])
    t0 = ts(meta["T0"])

    def rel(t):
        s = (t - t0).total_seconds()
        return "%+d:%02d" % (int(s // 60), int(s % 60))

    rows = []
    for n in notify:
        p = json.loads(n["payload_json"])
        rows.append({"policy": n["policy_id"].rsplit("-", 1)[-1], "at": ts(n["executed_at"]),
                     "alerts": [(a["data"]["service"]["name"].replace("notes96-", "") if a.get("data") else
                                 a["group_hash"][:8], a["alert_status"], a["alert_id"], a["last_event_timestamp"])
                                for a in p["alerts"]]})
    rows.sort(key=lambda r: r["at"])
    # services of recovery payloads carry no data; map group_hash -> service from active payloads
    g2s = {}
    for n in notify:
        for a in json.loads(n["payload_json"])["alerts"]:
            if a.get("data"):
                g2s[a["group_hash"][:8]] = a["data"]["service"]["name"].replace("notes96-", "")
    for r in rows:
        r["alerts"] = [(g2s.get(s, s), st, aid, le) for s, st, aid, le in r["alerts"]]

    def times(policy, svc):
        return [rel(r["at"]) + ("i" if st == "inactive" else "") for r in rows if r["policy"] == policy
                for s, st, _, _ in r["alerts"] if s == svc]

    def gaps(policy, svc, status="active"):
        t = [r["at"] for r in rows if r["policy"] == policy for s, st, _, _ in r["alerts"] if s == svc and st == status]
        return [int((b - a).total_seconds()) for a, b in zip(t, t[1:])]

    rep1 = [(s, st, aid, le) for r in rows if r["policy"] == "rep1" for s, st, aid, le in r["alerts"]]
    rep1_minutes = {(s, r["at"].replace(second=0)) for r in rows if r["policy"] == "rep1" for s, _, _, _ in r["alerts"]}
    dup = [k for k, v in collections.Counter(rep1).items() if v > 1]
    int3 = [[rel(r["at"]), sorted((s, st) for s, st, _, _ in r["alerts"])] for r in rows if r["policy"] == "int3"]
    nodata = [rel(ts(e["@timestamp"])) for e in events if e.get("status") == "no_data"]
    meta_seq = {}
    for e in sorted(events, key=lambda e: e["@timestamp"]):
        rid = e["rule"]["id"]
        if "meta" in rid:
            seq = meta_seq.setdefault(rid.rsplit("-", 1)[-1], [])
            st = e["alert"]["status"]
            if not seq or seq[-1][1] != st:
                seq.append([rel(ts(e["@timestamp"])), st])
    by_policy = collections.Counter()
    for a in actions:
        if a["action_type"] in ("fire", "notified"):
            by_policy[(a["reason"].rsplit("-", 1)[-1], a["action_type"])] += 1
        elif a["action_type"] == "suppress" and a["reason"].startswith("suppressed by throttled policy"):
            by_policy[(a["reason"].rsplit("-", 1)[-1], "throttled")] += 1
        elif a["action_type"] == "unmatched":
            by_policy[(a["rule_id"].replace("notes-96-ua2-", ""), "unmatched")] += 1
    return {
        "input_sha256": {f: hashlib.sha256(b).hexdigest() for f, b in raw.items()},
        "T0": meta["T0"], "plan_minutes": {k: rel(ts(v)) for k, v in meta["plan"].items() if isinstance(v, str)},
        "B1_no_data_events": nodata,
        "B1_delta_rep1": times("rep1", "delta"), "B1_delta_pst3": times("pst3", "delta"),
        "B3_beta_pst3": times("pst3", "beta"), "B3_beta_pst3_active_gaps_s": gaps("pst3", "beta"),
        "B3_beta_rep1": times("rep1", "beta"),
        "B5_rep1_records": len(rep1), "B5_rep1_service_minutes": len(rep1_minutes),
        "B5_rep1_same_alert_status_event_twice": len(dup),
        "B6_int3_payloads": int3,
        "B7_crit": [[rel(r["at"]), [(s, st) for s, st, _, _ in r["alerts"]]] for r in rows if r["policy"] == "crit"],
        "B8_meta_status_changes": meta_seq,
        "B9_actions": {"%s %s" % k: v for k, v in sorted(by_policy.items())},
    }


print(json.dumps({Path(p).name: run(Path(p)) for p in sys.argv[1:]}, ensure_ascii=False, indent=1))
