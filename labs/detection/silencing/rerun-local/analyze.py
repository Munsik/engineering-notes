"""Summarize results/run1 and results/run2 and check the pre-registered expectations in PLAN.md.

    python3 -B analyze.py results/run1 results/run2 > results/summary.json

Offline: reads only the saved responses. Minutes are counted from each experiment's T0 (floor).
"""

import collections
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path


def t(s):
    m = re.match(r"\w{3} (\w{3} \d{2} \d{4} \d{2}:\d{2}:\d{2}) GMT\+0000", s)
    if m:  # workflow execution.startedAt rendered as a JavaScript date string
        return dt.datetime.strptime(m.group(1), "%b %d %Y %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    s = re.sub(r"(\.\d{6})\d+", r"\1", s.replace("Z", "+00:00"))
    return dt.datetime.fromisoformat(s)


def gh(v):
    return hashlib.sha256(f"service.name|{v}".encode()).hexdigest()


def load(run, name):
    p = run / (name + ".json")
    return json.loads(p.read_text()) if p.exists() else None


def minute(ts, t0):
    return int((t(ts) - t0).total_seconds() // 60)


def notified(actions, names, t0):
    """policy -> service -> sorted minute labels, from .alert-actions 'notified' records."""
    out = collections.defaultdict(lambda: collections.defaultdict(list))
    for a in actions:
        if a["action_type"] != "notified":
            continue
        pol = a["reason"].replace("notified by policy ", "")
        s = names.get(a.get("group_hash"), "?")
        out[pol][s].append((minute(a["@timestamp"], t0), "i" if a.get("alert_status") == "inactive" else ""))
    return {p: {s: [f"{m}{f}" for m, f in sorted(v)] for s, v in sorted(d.items())} for p, d in sorted(out.items())}


def receipts(notify, names, t0):
    out = collections.defaultdict(list)
    for n in notify:
        g = re.search(r'group_hash\W+(\w+)', n.get("payload_json", ""))
        st = re.search(r'alert_status\W+(\w+)', n.get("payload_json", ""))
        s = names.get(g.group(1) if g else None, "grouped")
        out[(n["policy_id"], s)].append(f"{minute(n['executed_at'], t0)}{'i' if st and st.group(1) == 'inactive' else ''}")
    return {f"{p} {s}": sorted(v, key=lambda x: int(x.rstrip('i'))) for (p, s), v in sorted(out.items())}


def suppress_counts(actions):
    c = collections.Counter()
    for a in actions:
        if a["action_type"] == "suppress":
            c[a.get("action_subtype") or a.get("reason", "")[:40]] += 1
    return dict(c)


def in_range(ts, a, b):
    return a <= t(ts) < b


def exp1(run):
    meta = load(run, "exp1-meta")
    t0 = t(meta["T0"])
    names = {gh("notes96-" + s): s for s in "alpha beta gamma delta eps".split()}
    acts = load(run, "exp1-alert-actions")
    ev = [e for e in load(run, "exp1-rule-events") if e["rule"]["id"] == "notes-96-ua2-main"]
    human = {a["action_type"]: a for a in acts if a["action_type"] in ("ack", "unack", "deactivate", "snooze", "unsnooze")}
    unsnooze = [a for a in acts if a["action_type"] == "unsnooze"]
    mw = meta["maintenance_window"]
    mw_start = t(mw["schedule"]["custom"]["start"])
    mw_end = mw_start + dt.timedelta(minutes=4)
    reqs = load(run, "requests")
    psnz = next(r for r in reqs if r["path"].endswith("notes-96-ua2-rep1/_snooze"))
    psnz_at, psnz_until = t(psnz["at"]), t(psnz["body"]["snoozed_until"])
    nfy = [a for a in acts if a["action_type"] == "notified"]

    def fired(pol, svc, a, b):
        return [x["@timestamp"] for x in nfy if x["reason"].endswith(pol) and names.get(x["group_hash"]) == svc
                and in_range(x["@timestamp"], a, b)]

    ack_at, unack_at = t(human["ack"]["@timestamp"]), t(human["unack"]["@timestamp"])
    after_unack = sorted(t(x["@timestamp"]) for x in nfy if names.get(x["group_hash"]) == "alpha"
                         and t(x["@timestamp"]) >= unack_at)
    deact = t(human["deactivate"]["@timestamp"])
    beta = sorted((t(e["@timestamp"]), e["status"], e["alert"]["id"]) for e in ev if names.get(e["group_hash"]) == "beta")
    beta_rec = [b for b in beta if b[1] == "recovered" and b[0] >= deact - dt.timedelta(seconds=2)]
    beta_ids = []
    for b in beta:
        if b[2] not in beta_ids:
            beta_ids.append(b[2])
    snz = human["snooze"]
    snz_at, snz_exp = t(snz["@timestamp"]), t(snz["expiry"])
    gamma_after = sorted(t(x["@timestamp"]) for x in nfy if names.get(x["group_hash"]) == "gamma" and t(x["@timestamp"]) >= mw_end)
    beta_in_mw = sorted({minute(x, t0) for x in fired("rep1", "beta", mw_start, mw_end)})
    crit = [x for x in nfy if x["reason"].endswith("crit")]
    pols = {p["id"]: p.get("snoozed_until") for p in load(run, "exp1-action-policies")["items"]}
    ci = load(run, "exp1-classic-internal")
    cp = load(run, "exp1-classic-public")
    checks = {
        "1_ack_silences_both": not fired("rep1", "alpha", ack_at, unack_at) and not fired("pst3", "alpha", ack_at, unack_at),
        "1_ack_suppress_count": suppress_counts(acts).get("ack", 0),
        "1_first_alpha_notice_after_unack_s": round((after_unack[0] - unack_at).total_seconds(), 1) if after_unack else None,
        "2_recovered_after_deactivate_s": round((beta_rec[0][0] - deact).total_seconds(), 1) if beta_rec else None,
        "2_beta_inactive_notice_near_deactivate": [x["@timestamp"] for x in nfy if names.get(x["group_hash"]) == "beta"
                                                   and x.get("alert_status") == "inactive"
                                                   and in_range(x["@timestamp"], deact, deact + dt.timedelta(seconds=90))],
        "2_beta_alert_ids": len(beta_ids),
        "3_gamma_silent_in_window": not [x for x in nfy if names.get(x["group_hash"]) == "gamma" and in_range(x["@timestamp"], mw_start, mw_end)],
        "3_mw_suppress_count": suppress_counts(acts).get("maintenance_window", 0),
        "3_first_gamma_notice_after_end_s": round((gamma_after[0] - mw_end).total_seconds(), 1) if gamma_after else None,
        "3_beta_rep1_minutes_in_window": beta_in_mw,
        "4_eps_silent_until_expiry": not [x for x in nfy if names.get(x["group_hash"]) == "eps" and in_range(x["@timestamp"], snz_at, snz_exp)],
        "4_snooze_set_to_expiry_s": round((snz_exp - snz_at).total_seconds(), 3),
        "4_snooze_suppress_count": suppress_counts(acts).get("snooze", 0),
        "4_unsnooze_records": len(unsnooze),
        "5_rep1_silent_in_policy_snooze": not [x for x in nfy if x["reason"].endswith("rep1") and in_range(x["@timestamp"], psnz_at, psnz_until)],
        "5_policy_snooze_suppress_records": [k for k in suppress_counts(acts) if "policy" in k and "snooze" in k],
        "5_snoozed_until_after_expiry": pols.get("notes-96-ua2-rep1"),
        "5_past_snooze_status": meta["past_snooze_status"],
        "6_crit": [(names.get(x["group_hash"]), x.get("alert_status"), minute(x["@timestamp"], t0)) for x in crit],
        "classic_public_snooze_fields": [k for k in cp if "snooze" in k],
        "classic_internal_snooze_schedule": bool(ci.get("snooze_schedule")),
    }
    return {"T0": meta["T0"], "operations_min": {k: round((t(v["@timestamp"]) - t0).total_seconds() / 60, 2) for k, v in human.items()},
            "maintenance_window": [mw["schedule"]["custom"]["start"], "4m"], "policy_snooze": [psnz["at"], psnz["body"]["snoozed_until"]],
            "notified_minutes": notified(acts, names, t0),
            "receipts_minutes": receipts(load(run, "exp1-notify"), names, t0) if isinstance(load(run, "exp1-notify"), list) else load(run, "exp1-notify"),
            "fire_by_policy": dict(collections.Counter(a["reason"].split()[-1] for a in acts if a["action_type"] == "fire")),
            "suppress": suppress_counts(acts), "checks": checks}


def exp2(run):
    meta = load(run, "exp2-meta")
    t1 = t(meta["T1"])
    names = {gh("notes96-" + s): s for s in ["zeta", "theta"]}
    acts = [a for a in load(run, "exp2-alert-actions") if a.get("group_hash") in names]
    mw = meta["maintenance_window"]
    a, b = t(mw["schedule"]["custom"]["start"]), t(mw["schedule"]["custom"]["start"]) + dt.timedelta(minutes=8)
    nfy = [x for x in acts if x["action_type"] == "notified"]
    log = [e for e in load(run, "exp2-classic-event-log")
           if e.get("kibana", {}).get("alerting", {}).get("instance_id") in ("notes96-zeta", "notes96-theta")]
    first = {}
    for e in sorted(log, key=lambda e: e["@timestamp"]):
        i = e["kibana"]["alerting"]["instance_id"]
        first.setdefault((i, e["event"]["action"]), bool(e.get("kibana", {}).get("alert", {}).get("maintenance_window_ids")))
    ev = sorted((t(e["@timestamp"]), names[e["group_hash"]], e["status"]) for e in load(run, "exp2-rule-events")
                if e["rule"]["id"] == "notes-96-ua2-main" and e.get("group_hash") in names)
    span = {}
    for ts, s, st in ev:
        span.setdefault(s, {}).setdefault(st, []).append(minute(ts.isoformat(), t1))
    checks = {
        "7_zeta_active_notices_in_window": [x["@timestamp"] for x in nfy if names[x["group_hash"]] == "zeta"
                                            and x.get("alert_status") == "active" and in_range(x["@timestamp"], a, b)],
        "7_zeta_inactive_notices": sorted({x["reason"].split()[-1] for x in nfy if names[x["group_hash"]] == "zeta"
                                           and x.get("alert_status") == "inactive"}),
        "7_theta_first_active_after_end_s": min([round((t(x["@timestamp"]) - b).total_seconds(), 1) for x in nfy
                                                 if names[x["group_hash"]] == "theta" and x.get("alert_status") == "active"
                                                 and t(x["@timestamp"]) >= b] or [None]),
        "7_theta_active_in_window": [x["@timestamp"] for x in nfy if names[x["group_hash"]] == "theta"
                                     and x.get("alert_status") == "active" and in_range(x["@timestamp"], a, b)],
        "7_classic_first_record_has_window_id": {f"{k[0]} {k[1]}": v for k, v in first.items()},
        "7_mw_suppress": dict(collections.Counter(names[x["group_hash"]] for x in acts
                                                  if x["action_type"] == "suppress" and x.get("action_subtype") == "maintenance_window")),
    }
    return {"T1": meta["T1"], "window": [mw["schedule"]["custom"]["start"], "8m"], "rule_event_minutes": span,
            "notified_minutes": notified(acts, names, t1), "checks": checks}


def exp3(run):
    meta = load(run, "exp3-meta")
    t0 = t(meta["T0"])
    names = {gh("notes96-" + s): s for s in ["snz", "ctl"]}
    acts = [a for a in load(run, "exp3-alert-actions") if a.get("rule_id") == "notes-96-ua3-main"]
    ev = [e for e in load(run, "exp3-rule-events") if e["rule"]["id"] == "notes-96-ua3-main"]
    ids = collections.defaultdict(list)
    for e in sorted(ev, key=lambda e: e["@timestamp"]):
        s = names[e["group_hash"]]
        if e["alert"]["id"] not in ids[s]:
            ids[s].append(e["alert"]["id"])
    snz = next(a for a in acts if a["action_type"] == "snooze" and names.get(a["group_hash"]) == "snz")
    after = [a for a in acts if a["action_type"] == "notified" and names.get(a["group_hash"]) == "snz" and a["@timestamp"] > snz["@timestamp"]]
    count = collections.Counter((names.get(a["group_hash"]), a["action_type"], a.get("action_subtype") or "") for a in acts
                                if a["action_type"] in ("fire", "suppress", "notified"))
    finds = load(run, "exp3-find-queries")

    def rows(res):
        cols = [c["name"] for c in res["columns"]]
        return [{c: v for c, v in zip(cols, r) if c in ("group_hash", "rule_id")} for r in res["values"]]

    fq = [{"after": f["after"],
           "old": [names.get(r["group_hash"], r["group_hash"][:8]) for r in rows(f["old"]) if r.get("rule_id") == "notes-96-ua3-main"],
           "new": [names.get(r["group_hash"], r["group_hash"][:8]) for r in rows(f["new"]) if r.get("rule_id") == "notes-96-ua3-main"]}
          for f in finds]
    rec = [{"group": names.get(a["group_hash"]), "type": a["action_type"], "expiry": a.get("expiry"),
            "min": round((t(a["@timestamp"]) - t0).total_seconds() / 60, 2)} for a in load(run, "exp3-snooze-records")]
    checks = {
        "8_alert_ids_per_group": {k: len(v) for k, v in ids.items()},
        "8_snz_notices_after_snooze": len(after),
        "8_counts": {" ".join(k): v for k, v in sorted(count.items())},
        "8_find_queries": fq,
        "8_snooze_records": rec,
    }
    return {"T0": meta["T0"], "notified_minutes": notified(acts, names, t0), "checks": checks}


def exp4(run):
    meta = load(run, "exp4-meta")
    t0 = t(meta["T0"])
    names = {gh("notes96-" + s): s for s in ["mw1", "mw2", "out"]}
    acts = [a for a in load(run, "exp4-alert-actions") if a.get("rule_id") == "notes-96-ua4-main"]
    c = collections.Counter((names.get(a["group_hash"]), a["action_type"], a.get("alert_status") or a.get("action_subtype") or "")
                            for a in acts if a["action_type"] in ("suppress", "notified"))
    ev = collections.Counter((names[e["group_hash"]], e["status"]) for e in load(run, "exp4-rule-events")
                             if e["rule"]["id"] == "notes-96-ua4-main")
    return {"T0": meta["T0"], "rule_events": {" ".join(k): v for k, v in sorted(ev.items())},
            "notified_minutes": notified(acts, names, t0),
            "checks": {"9_counts": {" ".join(k): v for k, v in sorted(c.items())}}}


def scope(run):
    wins = load(run, "scope-windows")
    acts = [a for a in load(run, "scope-alert-actions") if a.get("rule_id") == "notes-96-sc-main"]
    out = []
    for w in wins:
        a = t(w["request"]["schedule"]["custom"]["start"])
        b = a + dt.timedelta(minutes=2)
        inside = [x for x in acts if in_range(x["@timestamp"], a, b)]
        ev_all = sorted({x["@timestamp"] for x in load(run, "scope-rule-events")}, key=t)
        evals = sorted({x["@timestamp"][:19] for x in load(run, "scope-rule-events") if in_range(x["@timestamp"], a, b)})
        prev = [e for e in ev_all if t(e) < a]
        out.append({"n": w["n"], "condition": w["condition"], "returned_scope": w["returned_scope"],
                    "start_after_eval_seen_at_creation_s": round((a - t(w["last_eval_before"])).total_seconds(), 2),
                    "start_after_last_eval_s": round((a - t(prev[-1])).total_seconds(), 2) if prev else None,
                    "evaluations_inside": evals,
                    "fire": sum(x["action_type"] == "fire" for x in inside),
                    "suppress": sum(x["action_type"] == "suppress" for x in inside),
                    "suppress_reasons": sorted({x.get("action_subtype") or "" for x in inside if x["action_type"] == "suppress"})})
    return out


def main():
    res = {}
    for p in sys.argv[1:]:
        run = Path(p)
        r = {"environment": load(run, "environment")}
        for name, f in [("exp1", exp1), ("exp2", exp2), ("exp3", exp3), ("exp4", exp4), ("scope", scope)]:
            try:
                r[name] = f(run)
            except Exception as e:  # report, never hide
                r[name] = {"analysis_error": repr(e)}
        res[run.name] = r
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
