"""E-A1S (PLAN.md, follow-up): python3 -B alloc_seq.py <ES base url> <new output dir>
Same as alloc.py E-A1 except that every open request is sent one at a time."""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Client

out = os.path.abspath(sys.argv[2]); os.makedirs(out)
es = Client(sys.argv[1], os.path.join(out, "calls.jsonl"))
res = {"environment": es.environment()}
res["ml_defaults"] = es("GET", "/_cluster/settings?include_defaults=true&flat_settings=true&filter_path=defaults.xpack.ml.*")[1]
J = "/_ml/anomaly_detectors/"
BODY = {"description": "job 수 실험용", "groups": ["lab-many"],
        "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]},
        "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "16mb"}}


def summary(pattern):
    jobs = es("GET", f"{J}{pattern}/_stats")[1].get("jobs", [])
    return {"assigned": sum(1 for j in jobs if j["state"] == "opened" and j.get("node")),
            "waiting": sum(1 for j in jobs if j["state"] in ("opened", "opening") and not j.get("node")),
            "states": sorted({j["state"] for j in jobs})}


res["set_12"] = es("PUT", "/_cluster/settings", {"persistent": {"xpack.ml.max_open_jobs": 12}})
pre = [f"pre-{i:02d}" for i in range(1, 4)]
test = [f"test-{i:02d}" for i in range(1, 16)]
for i in pre + test + ["lazy-01"]:
    es("PUT", J + i, BODY)
res["pre_open"] = [es("POST", f"{J}{i}/_open", {"timeout": "60s"})[0] for i in pre]
res["pre"] = summary("pre-*")
for b in range(3):
    opened = [(i, *es("POST", f"{J}{i}/_open", {"timeout": "60s"})) for i in test[5 * b:5 * b + 5]]
    time.sleep(5)
    res[f"batch{b + 1}"] = {"open_status": [c for _, c, _ in opened],
                            "open_errors": [r["error"]["caused_by"]["reason"] if "caused_by" in r.get("error", {}) else r
                                            for _, c, r in opened if c >= 400],
                            "test": summary("test-*"), "all": summary("*")}
res["memory_after"] = es("GET", "/_ml/memory/_stats")[1]
res["set_lazy"] = es("PUT", "/_cluster/settings", {"persistent": {"xpack.ml.max_lazy_ml_nodes": 1}})
c, r = es("POST", f"{J}lazy-01/_open", {"timeout": "60s"})
time.sleep(5)
res["lazy_open"] = {"status": c, "response": r,
                    "stats": [{k: j.get(k) for k in ("state", "node", "assignment_explanation")}
                              for j in es("GET", f"{J}lazy-01/_stats")[1]["jobs"]]}
with open(os.path.join(out, "alloc_seq.json"), "x") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print("done", out)
