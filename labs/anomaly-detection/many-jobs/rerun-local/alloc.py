"""E-A0 and E-A1 (see PLAN.md): python3 -B alloc.py <ES base url> <new output dir>"""
import concurrent.futures as cf, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import Client

out = os.path.abspath(sys.argv[2]); os.makedirs(out)
es = Client(sys.argv[1], os.path.join(out, "calls.jsonl"))
res = {"environment": es.environment()}
J = "/_ml/anomaly_detectors/"
# Job body verbatim from ../many_jobs.py alloc()
BODY = {"description": "job 수 실험용", "groups": ["lab-many"],
        "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]},
        "data_description": {"time_field": "@timestamp"}, "analysis_limits": {"model_memory_limit": "16mb"}}


def settings(v):
    return es("PUT", "/_cluster/settings", {"persistent": v})


def stats(pattern):
    return es("GET", f"{J}{pattern}/_stats")[1].get("jobs", [])


def summary(pattern):
    jobs = stats(pattern)
    return {"assigned": sum(1 for j in jobs if j["state"] == "opened" and j.get("node")),
            "waiting": sum(1 for j in jobs if j["state"] in ("opened", "opening") and not j.get("node")),
            "states": sorted({j["state"] for j in jobs}),
            "explanations": sorted({j.get("assignment_explanation", "") for j in jobs if j.get("assignment_explanation")})}


def open_batch(ids, timeout):
    with cf.ThreadPoolExecutor(len(ids)) as ex:
        return list(ex.map(lambda i: es("POST", f"{J}{i}/_open", {"timeout": timeout}), ids))


# E-A0: defaults, then an out-of-range value
res["a0_put_600"] = settings({"xpack.ml.max_open_jobs": 600})

# E-A1: count-bound allocation, scaled (max_open_jobs 12, 3 existing + 15 test jobs in batches of 5)
res["a1_set_12"] = settings({"xpack.ml.max_open_jobs": 12})
pre = [f"pre-{i:02d}" for i in range(1, 4)]
test = [f"test-{i:02d}" for i in range(1, 16)]
for i in pre + test + ["lazy-01"]:
    es("PUT", J + i, BODY)
res["a1_pre_open"] = [c for c, _ in open_batch(pre, "60s")]
res["a1_pre"] = summary("pre-*")
res["a1_memory_before"] = es("GET", "/_ml/memory/_stats")[1]
for b in range(3):
    ids = test[5 * b:5 * b + 5]
    t0 = time.time()
    opened = open_batch(ids, "60s")
    trace = []
    while time.time() - t0 < 30:
        s = summary("test-*")
        trace.append([round(time.time() - t0, 1), s["assigned"], s["waiting"]])
        time.sleep(2)
    res[f"a1_batch{b + 1}"] = {"open_status": [c for c, _ in opened],
                              "open_errors": [r for c, r in opened if c >= 400],
                              "trace": trace, "test": summary("test-*"), "all": summary("*")}
res["a1_memory_after"] = es("GET", "/_ml/memory/_stats")[1]

# E-A1L: one change, max_lazy_ml_nodes 1, then open one more job
res["a1l_set_lazy"] = settings({"xpack.ml.max_lazy_ml_nodes": 1})
c, r = es("POST", f"{J}lazy-01/_open", {"timeout": "60s"})
time.sleep(5)
res["a1l_open"] = {"status": c, "response": r, "stats": stats("lazy-01")}
res["environment_end"] = es.environment()
with open(os.path.join(out, "alloc.json"), "x") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print("done", out)
