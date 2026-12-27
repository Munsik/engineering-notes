"""Offline summary of results/env{1,2}: python3 -B analyze.py > results/summary.json"""
import json, os, statistics
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
out = {}
for e in ("env1", "env2"):
    o = out[e] = {}
    a = json.load(open(f"{R}/{e}/alloc/alloc.json"))
    o["a0_put_600"] = [a["a0_put_600"][0], a["a0_put_600"][1]["error"]["reason"]]
    o["a1_concurrent"] = {f"batch{b}": {"open_status": a[f"a1_batch{b}"]["open_status"], "test_assigned": a[f"a1_batch{b}"]["test"]["assigned"],
                                       "node_assigned": a[f"a1_batch{b}"]["all"]["assigned"]} for b in (1, 2, 3)}
    o["a1_concurrent_reason"] = a["a1_batch1"]["open_errors"][0]["error"]["caused_by"]["reason"].split("Reason: ")[1]
    s = json.load(open(f"{R}/{e}/alloc_seq/alloc_seq.json"))
    o["a1s_sequential"] = {"pre_assigned": s["pre"]["assigned"], **{f"batch{b}": {"open_status": s[f"batch{b}"]["open_status"],
                           "test_assigned": s[f"batch{b}"]["test"]["assigned"], "node_assigned": s[f"batch{b}"]["all"]["assigned"]} for b in (1, 2, 3)}}
    o["a1s_reason"] = s["batch3"]["open_errors"][0].split("Reason: ")[1]
    o["a1s_lazy_open_status"] = s["lazy_open"]["status"]
    d = json.load(open(f"{R}/{e}/split/local-ml.json"))
    u = json.load(open(f"{R}/{e}/split/stats-unfiltered.json"))
    env = json.load(open(f"{R}/{e}/split/environment.json"))
    o["split_env"] = {"input_sha256": env["input_sha256"], "error": env["error"],
                      "os": [(n["os"]["name"], n["os"]["arch"]) for n in env["nodes"]["nodes"].values()]}
    runs = []
    for r in d["runs"]:
        hb = [r[f"h{k:02}"]["model_size_stats"]["model_bytes"] for k in range(1, 51)]
        p = r["partition"]["model_size_stats"]["model_bytes"]
        runs.append({"host_sum": sum(hb), "host_median": statistics.median(hb), "host_min": min(hb), "host_max": max(hb),
                     "host_over_16MiB": sum(b > 16 * 2**20 for b in hb), "partition": p, "ratio": sum(hb) / p,
                     "memory_status": sorted({x["model_size_stats"]["memory_status"] for x in r.values()}),
                     "processed": sorted({x["data_counts"]["processed_record_count"] for x in r.values()})})
    o["split_runs"] = runs
    ms = [j["model_size_stats"] for j in u.values()]
    o["unfiltered"] = {"jobs": len(u), "exceeded_nonzero": sum(1 for m in ms if m.get("model_bytes_exceeded")),
                       "limits": sorted({m.get("model_bytes_memory_limit") for m in ms}),
                       "peak_equals_model_bytes": sum(1 for m in ms if m.get("peak_model_bytes") == m.get("model_bytes")),
                       "assignment_memory_basis": sorted({m.get("assignment_memory_basis") for m in ms})}
runs = {(e, i): {k: v["model_size_stats"]["model_bytes"] for k, v in r.items()}
        for e in ("env1", "env2") for i, r in enumerate(json.load(open(f"{R}/{e}/split/local-ml.json"))["runs"], 1)}
keys = list(runs[("env1", 1)])
out["split_max_relative_difference_per_job"] = {
    f"{a[0]}r{a[1]}-{b[0]}r{b[1]}": round(max(abs(runs[a][k] - runs[b][k]) / runs[b][k] for k in keys), 4)
    for a, b in ((("env1", 1), ("env1", 2)), (("env2", 1), ("env2", 2)), (("env1", 1), ("env2", 1)), (("env1", 2), ("env2", 2)))}
print(json.dumps(out, indent=1, ensure_ascii=False))
