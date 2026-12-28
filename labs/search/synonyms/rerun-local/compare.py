"""Offline judge: python3 -B compare.py results/env1 results/env2  (pre-registered in PLAN.md)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
OLD = os.path.join(HERE, "..", "results")
SKIP = {"exp_b.json": {"put_rule_ms", "put_rule_response"}, "exp_c.json": {"2_put_bad_rule_response"},
        "exp_f.json": {"20_rules_refresh_false_ms", "20_rules_refresh_true_ms", "reload_response"},
        "exp_g.json": {"error"}, "exp_h.json": {"_env", "rc_before", "rc_after"}}
TIMING = {("exp_c.json", "4_health_after_rule_delete")}


def inner(reason):
    while "caused_by" in reason:
        reason = reason["caused_by"]
    return reason.get("reason")


def judge(d):
    fails, notes = [], []
    for f in sorted(x for x in os.listdir(OLD) if x.startswith("exp_")):
        o, n = json.load(open(os.path.join(OLD, f))), json.load(open(os.path.join(d, f)))
        for k, v in o.items():
            if k in SKIP.get(f, ()):
                continue
            if n.get(k) != v:
                (notes if (f, k) in TIMING else fails).append(f"{f}:{k} old={v} new={n.get(k)}")
    b = json.load(open(os.path.join(d, "exp_b.json")))["put_rule_response"]
    rd = b["reload_analyzers_details"]
    if not (b["result"] == "created" and rd["_shards"]["failed"] == 0 and any(
            x["index"] == "lab-syn-live" and "ko_search" in x["reloaded_analyzers"] for x in rd["reload_details"])):
        fails.append("exp_b put_rule_response")
    c = json.load(open(os.path.join(d, "exp_c.json")))["2_put_bad_rule_response"]
    sh = c["reload_analyzers_details"]["_shards"]
    if not (c["result"] == "created" and sh["failed"] == 1 and
            inner(sh["failures"][0]["reason"]) == "term: 그리고 was completely eliminated by analyzer"):
        fails.append("exp_c 2_put_bad_rule_response")
    if json.load(open(os.path.join(d, "exp_f.json")))["reload_response"]["_shards"]["failed"] != 0:
        fails.append("exp_f reload failed")
    g = json.load(open(os.path.join(d, "exp_g.json")))["error"] or ""
    if "analyzer [a] contains filters [s] that are not allowed to run in index time mode" not in g:
        fails.append(f"exp_g error {g}")
    h = json.load(open(os.path.join(d, "exp_h.json")))
    for k in ("rc_before", "rc_after"):
        want = {x: json.load(open(os.path.join(OLD, "exp_h.json")))[k][x] for x in ("hit_count", "miss_count", "evictions")}
        if {x: h[k][x] for x in want} != want:
            fails.append(f"exp_h {k} {h[k]}")
    return fails, notes


def controls(d):
    return {c: json.load(open(os.path.join(d, f"ctl_{c}.json"))) for c in ("c0", "d1", "h1")} | {
        "a1": {k: v for k, v in json.load(open(os.path.join(d, "ctl_a1.json"))).items() if k != "allocation_explain"}}


def strip(d):
    keep = {}
    for f in sorted(x for x in os.listdir(d) if x.startswith(("exp_", "ctl_"))):
        o = json.load(open(os.path.join(d, f)))
        for k in set(SKIP.get(f, ())) | {"allocation_explain"}:
            o.pop(k, None)
        keep[f] = o
    return keep


dirs = sys.argv[1:]
summary = {}
for d in dirs:
    fails, notes = judge(d)
    summary[os.path.basename(d)] = {"fails": fails, "timing_notes": notes, "controls": controls(d)}
summary["env1_equals_env2_on_judged_and_controls"] = len(dirs) == 2 and strip(dirs[0]) == strip(dirs[1])
print(json.dumps(summary, ensure_ascii=False, indent=1, sort_keys=True))
