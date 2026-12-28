"""Summarize the local reruns against PLAN.md.

    python3 -B analyze.py results/run1 results/run2 > results/summary.json

Reads only the files run.py wrote. Times are UTC; offsets are minutes from the generator's now (part A)
or seconds from the first event.ingested (part B).
"""

import datetime as dt
import json
import sys
from pathlib import Path


def load(d, name):
    return json.loads((d / (name + ".json")).read_text())


def ts(v):
    if isinstance(v, (int, float)):
        return dt.datetime.fromtimestamp(v / 1000, dt.timezone.utc)
    return dt.datetime.fromisoformat(v.replace("Z", "+00:00"))


def executions(log, rid):
    out = []
    for e in log:
        if e.get("rule", {}).get("id") != rid or e.get("event", {}).get("action") != "execute":
            continue
        counts = (e.get("kibana", {}).get("alert", {}).get("rule", {}).get("execution", {})
                  .get("metrics", {}).get("alert_counts", {}))
        out.append({"at": ts(e["@timestamp"]), "outcome": e["event"].get("outcome"),
                    "error": (e.get("error") or {}).get("message"),
                    "new": counts.get("new", 0), "active": counts.get("active", 0),
                    "recovered": counts.get("recovered", 0)})
    return sorted(out, key=lambda x: x["at"])


def fmt(x, base):
    return f"+{(x - base).total_seconds() / 60:.2f}m"


def part_a(d):
    plan, log, snaps, reqs = load(d, "a-plan"), load(d, "a-event-log"), load(d, "a-bucket-snapshots"), load(d, "requests")
    N = ts(plan["now"])
    init = next(ts(r["at"]) for r in reqs if r["path"] == "kbn:/internal/ml/saved_objects/initialize"
                and ts(r["at"]) > N)
    spike_in = next(ts(r["at"]) for r in reqs if "_bulk" in r["path"] and ts(r["at"]) > N + dt.timedelta(minutes=40))
    rules = {r: executions(log, r) for r in
             ["notes-96-ad-rule", "notes-96-ad-rule2", "notes-96-ad-rule3", "notes-96-ad-rule4"]}

    # 4. bucket score and event.ingested across the per-minute snapshots. Interim results are rewritten
    # (new event.ingested) at every datafeed run until the bucket is final, so expectation 4 is judged
    # on final results only; interim rewrites are counted separately.
    hist = {}
    for s in snaps:
        for b in s.get("buckets", []):
            hist.setdefault(b["timestamp"], []).append(
                (b["anomaly_score"], (b.get("event") or {}).get("ingested"), bool(b.get("is_interim"))))
    buckets = []
    for t, h in sorted(hist.items()):
        fin = [x for x in h if not x[2]]
        intr = [x for x in h if x[2]]
        scores = [x[0] for x in fin]
        ing = sorted({x[1] for x in fin if x[1]})
        buckets.append({"bucket": fmt(ts(t), N),
                        "first": round(scores[0], 1) if scores else None,
                        "last": round(scores[-1], 1) if scores else None,
                        "max": round(max(x[0] for x in h), 1), "final_snapshots": len(fin),
                        "score_changed": len({round(x, 3) for x in scores}) > 1,
                        "ingested": [fmt(ts(i), N) for i in ing], "ingested_values": len(ing),
                        "interim_snapshots": len(intr), "interim_ingested_values": len({x[1] for x in intr})})

    r1 = rules["notes-96-ad-rule"]
    before = [e for e in r1 if e["at"] < init]
    after = [e for e in r1 if e["at"] > init]
    first_ok = next((e for e in r1 if e["outcome"] == "success"), None)

    def alerts(ex):
        return [f"{fmt(e['at'], N)} new {e['new']} rec {e['recovered']} act {e['active']}"
                for e in ex if e["new"] or e["recovered"] or e["active"]]

    spike2 = ts(plan["spike2"])
    s2 = [b for b in buckets if b["bucket"] == fmt(spike2, N)]
    s2_h = next((h for t, h in hist.items() if ts(t) == spike2), [])
    s2_int = next((ts(i) for _, i, interim in s2_h if interim and i), None)
    s2_ing = next((ts(i) for _, i, interim in s2_h if not interim and i), None)

    def first_new_after(ex, t):
        return next((e for e in ex if e["at"] > t and e["new"]), None)

    checks = {
        "1_rule1_fails_before_init": bool(before) and all(
            e["outcome"] == "failure" and "No known job with id" in (e["error"] or "") for e in before),
        "1_rule1_first_after_init_success": bool(after) and after[0]["outcome"] == "success",
        "2_first_success_opens_then_recovers": {},
        "3_spike2_opens_after_ingested": {},
        "4_ingested_constant_when_score_changes": all(
            b["ingested_values"] == 1 for b in buckets if b["score_changed"]),
        "4_buckets_with_score_change": sum(b["score_changed"] for b in buckets),
        "4_interim_buckets_with_ingested_rewrites": sum(b["interim_ingested_values"] > 1 for b in buckets),
        "5_rule3_new": sum(e["new"] for e in rules["notes-96-ad-rule3"]),
        "5_rule4_new": sum(e["new"] for e in rules["notes-96-ad-rule4"]),
    }
    for r in ["notes-96-ad-rule", "notes-96-ad-rule2"]:
        ex = [e for e in rules[r] if e["outcome"] == "success"]
        if ex:
            nxt = ex[1] if len(ex) > 1 else None
            checks["2_first_success_opens_then_recovers"][r] = bool(
                ex[0]["new"] >= 1 and nxt and nxt["recovered"] >= 1)
            reopen = [e for e in ex[2:] if e["new"] and e["at"] < spike_in]
            checks["2_first_success_opens_then_recovers"][r + "_no_reopen_before_spikes"] = not reopen
        if s2_ing:
            f = first_new_after(rules[r], s2_ing)
            prev = [e for e in rules[r] if spike_in < e["at"] <= s2_ing and e["new"]]
            between = [e for e in rules[r] if s2_ing < e["at"] < (f["at"] if f else s2_ing)]
            checks["3_spike2_opens_after_ingested"][r] = {
                "first_new_after_final_ingested_s": round((f["at"] - s2_ing).total_seconds(), 1) if f else None,
                "executions_between": len(between),
                "new_before_final_ingested": len(prev),
                "executions_while_interim": len([e for e in rules[r] if s2_int and s2_int < e["at"] <= s2_ing])}
    return {
        "times": {"init": fmt(init, N), "spike_input": fmt(spike_in, N), "spike2_bucket": fmt(spike2, N),
                  "spike2_interim_ingested": fmt(s2_int, N) if s2_int else None,
                  "spike2_final_ingested": fmt(s2_ing, N) if s2_ing else None,
                  "rule1_first_success": fmt(first_ok["at"], N) if first_ok else None,
                  "rule1_failures_before_init": len(before)},
        "alerts": {r: alerts(ex) for r, ex in rules.items()},
        "buckets_score_ge_10": [b for b in buckets if b["max"] >= 10],
        "snapshots": len(snaps), "snapshot_errors": sum(1 for s in snaps if "error" in s or s.get("status") != 200),
        "checks": checks,
    }


def part_b(d):
    buckets, log = load(d, "b-buckets"), load(d, "b-event-log")
    out = {"buckets": {}, "rules": {}}
    first_ing = {}
    for b in buckets:
        j = b["job_id"]
        out["buckets"].setdefault(j, []).append(round(b["anomaly_score"], 1))
        i = ts(b["event"]["ingested"])
        first_ing[j] = min(first_ing.get(j, i), i)
    for j in ["timed-1", "timed-2"]:
        for delay in [1, 2]:
            rid = f"{j}-{delay}"
            ex = executions(log, rid)
            f = next((e for e in ex if e["new"]), None)
            out["rules"][rid] = {
                "executions": len(ex), "failures": sum(e["outcome"] != "success" for e in ex),
                "new_total": sum(e["new"] for e in ex),
                "first_new_after_ingested_s": round((f["at"] - first_ing[j]).total_seconds(), 1)
                if f and j in first_ing else None}
    out["checks"] = {
        "three_buckets_ge_25_per_job": all(len(v) == 3 for v in out["buckets"].values()) and len(out["buckets"]) == 2,
        "delay1_opens": all(out["rules"][f"{j}-1"]["new_total"] >= 1 for j in ["timed-1", "timed-2"]),
        "delay2_silent": all(out["rules"][f"{j}-2"]["new_total"] == 0 for j in ["timed-1", "timed-2"]),
    }
    return out


if __name__ == "__main__":
    res = {}
    for a in sys.argv[1:]:
        d = Path(a)
        res[d.name] = {"environment": load(d, "environment"), "B": part_b(d), "A": part_a(d)}
    print(json.dumps(res, ensure_ascii=False, indent=1))
