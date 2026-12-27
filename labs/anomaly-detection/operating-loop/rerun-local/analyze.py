"""Summarize the local reruns against PLAN.md.

    python3 -B analyze.py results/run1 results/run2 > results/summary.json

Reads only the files run.py wrote. Times are shown in KST like the article.
"""

import datetime as dt
import json
import sys
from pathlib import Path

KST = dt.timedelta(hours=9)
JOBS = {"control": "lab-loop-control", "J1": "lab-loop-latency", "J2": "lab-loop-latency-rule",
        "J3": "lab-loop-scope-only"}


def load(d, n):
    return json.loads((d / (n + ".json")).read_text())


def kst(ms):
    return (dt.datetime.fromtimestamp(ms / 1000, dt.timezone.utc) + KST).strftime("%m-%d %H:%M")


def run(d):
    inp = load(d, "a-input")
    now = dt.datetime.fromisoformat(inp["now"].replace("Z", "+00:00"))
    nights = [(now + KST - dt.timedelta(days=k)).strftime("%m-%d") for k in (2, 1, 0)]
    recs = load(d, "a-records")
    table = {}
    for r in recs:
        table.setdefault((r["partition_field_value"], kst(r["timestamp"])), {})[r["job_id"]] = round(r["record_score"], 1)

    def h07(day, hm):
        return {k: table.get(("h07", day + " " + hm), {}).get(j) for k, j in JOBS.items()}

    before = {day + " " + hm: h07(day, hm) for day in nights[:2] for hm in ("02:00", "02:15")}
    after = {nights[2] + " " + hm: h07(nights[2], hm) for hm in ("02:00", "02:15")}
    h12 = sorted((t, v) for (h, t), v in table.items() if h == "h12" and max(x for x in v.values()) >= 50)
    notes = [n for n in load(d, "a-notifications")
             if "Filter [lab-loop-planned-hosts]" in n.get("message", "") or n.get("message") == "Job updated: [detectors]"]
    tri = load(d, "b-triage")["response"]
    cols = [c["name"] for c in tri["columns"]]
    rows = [dict(zip(cols, v)) for v in tri["values"]]
    alerts = load(d, "c-alerts")
    created = load(d, "c-rules-created")
    by_rule = {}
    for a in alerts if isinstance(alerts, list) else []:
        rid = a.get("kibana.alert.rule.uuid") or a.get("kibana", {}).get("alert", {}).get("rule", {}).get("uuid")
        score = a.get("kibana.alert.anomaly_score")
        by_rule.setdefault(rid, []).append({
            "status": a.get("kibana.alert.status"), "start": a.get("kibana.alert.start"),
            "anomaly_score_values": len(score) if isinstance(score, list) else (1 if score is not None else 0),
            "anomaly_score": score})
    ilm = load(d, "c-ilm")
    pol = ilm.get(".alerts-ilm-policy", {}).get("policy", {}) if isinstance(ilm, dict) else {}
    ver = load(d, "d-verdicts")

    def vals(v):
        r = ver[v]["response"]
        c = [x["name"] for x in r["columns"]]
        return {x["kibana.alert.job_id"]: [x[k] for k in ("alerts", "decided", "tp", "median_wait_min",
                                                          "decided_ratio", "tp_ratio", "undecided_ratio")]
                for x in (dict(zip(c, row)) for row in r["values"])}

    v = {k: vals(k) for k in ver}
    h12_75 = sum(1 for t, s in h12 if s.get("lab-loop-latency", 0) >= 75)
    checks = {
        "A1_before_all_jobs_same_and_present": all(
            None not in x.values() and len(set(x.values())) == 1 for x in before.values()),
        "A2_after_no_record_J1_J2_J3": all(x[k] is None for x in after.values() for k in ("J1", "J2", "J3")),
        "A3_after_control_has_record": any(x["control"] is not None for x in after.values()),
        "A4_filter_message": any("added items: ['h07'], removed items: ['h99']" in n["message"] for n in notes),
        "A4_job_updated_J2_J3": sorted(n["job_id"] for n in notes if n["message"] == "Job updated: [detectors]")
        == ["lab-loop-latency-rule", "lab-loop-scope-only"],
        "A5_h12_all_jobs": bool(h12) and all(len(s) == 4 for t, s in h12),
        "B_first_row_h12_high_ge90": bool(rows) and rows[0]["host.name"] == "h12" and rows[0]["criticality"] == "high"
        and rows[0]["max_score"] >= 90,
        "B_first_row_buckets_ge5": bool(rows) and rows[0]["buckets"] >= 5,
        "B_other_rows_no_criticality": all(r["criticality"] is None for r in rows[1:]),
        "C_top48_opened": bool(by_rule.get("notes-loop-top48")),
        "C_ilm_hot_30d_50gb_no_delete": pol.get("phases", {}).get("hot", {}).get("actions", {}).get("rollover", {})
        .get("max_age") == "30d" and "delete" not in pol.get("phases", {}),
        "D_V0": v["V0"] == {"mix": [5, 3, 2, 2.0, 60.0, 66.7, 40.0], "pending": [2, 0, 0, None, 0.0, None, 100.0]},
        "D_V1_eq_V0": v["V1"] == v["V0"],
        "D_V2_eq_V0": v["V2"] == v["V0"],
        "D_V3_mix": v["V3"]["mix"][1:3] == [3, 1] and v["V3"]["mix"][5] == 33.3,
        "D_V4_pending": v["V4"]["pending"] == [3, 1, 1, 1.0, 33.3, 100.0, 66.7],
    }
    return {
        "environment": load(d, "environment"), "input": inp,
        "h07_before": before, "h07_after": after,
        "h12_records_ge50": [[t, s] for t, s in h12], "h12_records_ge75_J1": h12_75,
        "notifications": [[kst(n["timestamp"]), n["job_id"], n["message"]] for n in notes],
        "triage": rows, "rules_created": created, "alerts_by_rule": by_rule,
        "ilm_hot": pol.get("phases", {}).get("hot"), "ilm_phases": sorted(pol.get("phases", {})),
        "verdicts": v, "checks": checks,
    }


print(json.dumps({Path(p).name: run(Path(p)) for p in sys.argv[1:]}, ensure_ascii=False, indent=1))
