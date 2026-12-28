"""Judge the local reruns against PLAN.md.

    python3 -B analyze.py results/run1 results/run2 > results/summary.json

Reads only the files run.py wrote. Minutes are relative to each experiment's T0.
"""

import collections
import datetime as dt
import json
import sys
from pathlib import Path

SVC = {"85f7d6": "checkout", "d2e30f": "inventory"}  # group hashes of service.name in these runs


def t(s):
    if s[0].isalpha():
        return dt.datetime.strptime(s[4:24], "%b %d %Y %H:%M:%S").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.fromisoformat(s[:19] + "+00:00")


def load(d, n):
    return json.loads((d / (n + ".json")).read_text())


def experiment(d, ex):
    t0 = t(load(d, ex + "-plan")["T0"])

    def m(s):
        return round((t(s) - t0).total_seconds() / 60, 2)

    seq = collections.defaultdict(list)
    for e in sorted(load(d, ex + "-30-rule-events"), key=lambda e: e["@timestamp"]):
        data = e.get("data") or {}
        svc = data.get("service.name") or SVC.get(e["group_hash"][:6], e["group_hash"][:6])
        st = e["alert"]["status"] if e["type"] == "alert" else "signal"
        seq[(e["rule"]["id"], svc)].append([m(e["@timestamp"]), st, e.get("status"), e.get("severity") or data.get("severity")])
    changes = {}
    for k, v in seq.items():
        out = []
        for row in v:
            lab = row[1] + ("/" + row[2] if row[2] in ("no_data",) else "") + ("(" + row[3] + ")" if row[3] else "")
            if not out or out[-1][1] != lab:
                out.append([row[0], lab])
        changes["%s %s" % k] = out
    receipts = []
    for n in load(d, ex + "-30-notify"):
        for a in json.loads(n["payload_json"])["alerts"]:
            svc = ((a.get("data") or {}).get("service") or {}).get("name") or SVC.get(a["group_hash"][:6])
            receipts.append([m(n["executed_at"]), n["policy_id"], a["rule_id"], svc, a["alert_status"]])
    receipts.sort()
    actions = collections.Counter()
    for a in load(d, ex + "-30-alert-actions"):
        actions["%s %s %s" % (a["action_type"], a.get("rule_id"), a.get("reason", "").split(" ")[-1] if a["action_type"] in ("fire", "notified", "suppress") else "")] += 1
    v2 = load(d, ex + "-30-event-log-v2")
    v2_counts = collections.Counter(x["event"]["action"] for x in v2)
    failed = [[m(x["@timestamp"]), x["kibana"]["alerting_v2"]["dispatcher"].get("failure_reason"),
               [s["id"] for s in x["kibana"]["saved_objects"]]] for x in v2 if x["event"]["action"] == "dispatch_failed"]
    classic = [[a["kibana.alert.rule.uuid"] if "kibana.alert.rule.uuid" in a else a.get("kibana.alert.rule.name"),
                a["kibana.alert.instance.id"], a["kibana.alert.status"], m(a["kibana.alert.start"]),
                m(a["kibana.alert.end"]) if a.get("kibana.alert.end") else None]
               for a in load(d, ex + "-30-classic-alerts")]
    return {"T0": t0.isoformat(), "changes": changes, "receipts": receipts, "alert_actions": dict(sorted(actions.items())),
            "event_log_v2": dict(v2_counts), "dispatch_failed": failed, "classic_alerts": classic,
            "events_after": {k: len(v) for k, v in seq.items()}, "seq": seq}


def first(changes, key, lab):
    return next((x[0] for x in changes.get(key, []) if x[1].startswith(lab)), None)


def run(d):
    a, b = experiment(d, "a"), experiment(d, "b")
    ca, cb = a["changes"], b["changes"]
    k = "notes-96-ua-keep"
    i = "notes-96-ua-ignore"
    keep_inv_last = max(x[0] for x in a["seq"][(k, "inventory")])
    rec_a = a["receipts"]
    rel = {r: [x[1] for x in cb.get("notes-96-b-%s %s" % (r, "checkout"), [])] for r in ("u0", "p1", "r1")}

    def evals(r, svc, lab):
        return [x[0] for x in b["seq"][("notes-96-b-" + r, svc)] if x[1] == lab]

    def close(r, svc):
        return first(cb, "notes-96-b-%s %s" % (r, svc), "inactive")

    unm_a = {x.split(" ")[1] for x in a["alert_actions"] if x.startswith("unmatched")}
    unm_b = {x.split(" ")[1] for x in b["alert_actions"] if x.startswith("unmatched")}
    late = [x for x in b["receipts"] if x[1] == "notes-96-b-late"]
    early = [x for x in b["receipts"] if x[1] == "notes-96-b-early"]
    pb = [x for x in b["receipts"] if x[1] == "notes-96-b-pb" and x[2] == "notes-96-b-u0"]
    cl_b = {(x[0], x[1]): x for x in b["classic_alerts"]}
    c_pr = load(d, "c-policy-responses")
    c_rec = collections.Counter()
    for n in load(d, "c-notify"):
        for al in json.loads(n["payload_json"])["alerts"]:
            c_rec["%s %s" % (n["policy_id"].replace("notes-96-pc-", ""), al["rule_id"].replace("notes-96-pc-", ""))] += 1
    checks = {
        "A1_keep": [x[1].split("(")[0] for x in ca[k + " checkout"]][:2] == ["pending", "active"]
        and [x[1].split("(")[0] for x in ca[k + " checkout"]][-2:] == ["recovering", "inactive"],
        "A1_ignore": ca[i + " checkout"][0][1].startswith("active") and ca[i + " checkout"][-1][1].startswith("inactive"),
        "A2_classic_second_run_start_first_clear_recovered": all(x[2] == "recovered" for x in a["classic_alerts"]),
        "A3_keep_high_critical_high": [x[1] for x in ca[k + " checkout"] if x[1].startswith("active")] == ["active(high)", "active(critical)", "active(high)"],
        "A4_ignore_inventory_inactive": ca[i + " inventory"][-1][1].startswith("inactive"),
        "A4_keep_inventory_no_data_then_silent": ca[k + " inventory"][-1][1].startswith("active/no_data")
        and sum(1 for x in a["seq"][(k, "inventory")] if x[2] == "no_data") == 1 and keep_inv_last < 15,
        "A5_workflow_not_found_only_before_workflow": bool(a["dispatch_failed"]) and all(x[1] == "workflow_not_found" and x[0] < 8 for x in a["dispatch_failed"]),
        "A5_receipts_only_checkout_recovering_inactive": [(x[3], x[4]) for x in rec_a] == [("checkout", "recovering"), ("checkout", "inactive")],
        "A6_no_receipt_on_severity_change": len(rec_a) == 2,
        "A7_signal_only_signal_events": all(x[1] == "signal" for kk, v in ca.items() if kk.startswith("notes-96-ua-signal") for x in v)
        and not any("ua-signal" in x for x in a["alert_actions"]),
        "A8_unmatched_only_ignore": unm_a == {i},
        "B1_p1_one_eval_later_same_close": first(cb, "notes-96-b-p1 checkout", "pending") is not None
        and abs(first(cb, "notes-96-b-p1 checkout", "active") - first(cb, "notes-96-b-u0 checkout", "active")) >= 0.9
        and abs(close("p1", "checkout") - close("u0", "checkout")) < 1.5,
        "B2_r1_recovering_then_inactive": first(cb, "notes-96-b-r1 checkout", "recovering") is not None
        and abs(close("r1", "checkout") - close("u0", "checkout") - 1) < 1.5,
        "B3_u0_inactive_kl_open_rs_no_data_inactive": cb["notes-96-b-u0 inventory"][-1][1].startswith("inactive")
        and cb["notes-96-b-kl inventory"][-1][1].startswith("active/no_data") and cb["notes-96-b-rs inventory"][-1][1].startswith("inactive/no_data"),
        "B4_rs_r1_inactive_at_no_data": cb["notes-96-b-rs-r1 inventory"][-1][1].startswith("inactive/no_data")
        and not any(x[1].startswith("recovering") for x in cb["notes-96-b-rs-r1 inventory"]),
        "B5_unmatched_only_nt": unm_b == {"notes-96-b-nt"} and not any("notes-96-b-nt" in x and x.startswith("fire") for x in b["alert_actions"]),
        "B6_signal_rule_created": load(d, "b-signal-create")["status"] in (200, 201),
        "B7_early_active_and_inactive": {(x[3], x[4]) for x in early} == {("checkout", "active"), ("inventory", "active"), ("checkout", "inactive"), ("inventory", "inactive")},
        "B7_late_failed_then_only_inactive": any(x[1] == "workflow_not_found" and "notes-96-b-late" in x[2] for x in b["dispatch_failed"])
        and {x[4] for x in late} == {"inactive"},
        "B8_c1_first_c2_second": cl_b[("notes-96-b-c2", "checkout")][3] - cl_b[("notes-96-b-c1", "checkout")][3] > 0.9,
        "B9_pb_u0_one_receipt_per_change": sorted((x[3], x[4]) for x in pb) == [("checkout", "active"), ("checkout", "inactive"), ("inventory", "active"), ("inventory", "inactive")],
        "C_route_base_both_true_all_not_false": all(c_rec.get(p + " route", 0) >= 3 for p in ("base", "both", "true", "all")) and not c_rec.get("false route"),
        "C_label_only_all": c_rec.get("all label", 0) >= 3 and all(not c_rec.get(p + " label") for p in ("base", "both", "true", "false")),
        "C_empty_matcher_400": c_pr["empty_matcher"][0] == 400,
        "C_per_alert_interval_400_per_field_201": c_pr["interval_per_alert"][0] == 400 and c_pr["interval_per_field"][0] in (200, 201),
    }
    for x in (a, b):
        x.pop("seq")
        x.pop("events_after")
    return {"environment": load(d, "environment"), "a": a, "b": b, "b_signal_create": load(d, "b-signal-create"),
            "c_receipts": dict(sorted(c_rec.items())), "c_policy_responses": {kk: (v if isinstance(v, int) else v[0]) for kk, v in c_pr.items()},
            "c_messages": {kk: v[1].get("message") for kk, v in c_pr.items() if isinstance(v, list) and v[0] == 400},
            "checks": checks}


print(json.dumps({Path(p).name: run(Path(p)) for p in sys.argv[1:]}, ensure_ascii=False, indent=1))
