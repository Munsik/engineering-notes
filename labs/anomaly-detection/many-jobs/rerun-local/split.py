"""E-S (see PLAN.md): python3 -B split.py <new output dir>

Loads ../../../repeat-96/ml.py unchanged as a module (it talks to http://127.0.0.1:19276) and
- redirects its output file (ROOT/local-ml.json) to the output dir,
- logs every request and response (requests session wrapper),
- before each job DELETE, sends one unfiltered GET .../_stats and keeps the response,
- checks the input hash used by ../../../repeat-96/console.py before running.
"""
import hashlib, importlib.util, json, os, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
ML = HERE.parents[2] / "repeat-96" / "ml.py"
out = Path(sys.argv[1]).resolve(); out.mkdir(parents=True)
spec = importlib.util.spec_from_file_location("ml_rerun", ML)
ml = importlib.util.module_from_spec(spec); spec.loader.exec_module(ml)

values = [[] for _ in range(50)]
for i, s in enumerate(ml.samples(ml.start, ml.end)):
    values[i % 50].append(round(10 * s["latency_ms"]))
digest = hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()
assert digest == "3f8ac25f8042b76d1263b462f0deb505be71ff12b6ddafcbac4ce8669f9e3abc", digest

log = (out / "calls.jsonl").open("x")
full = {}
orig = ml.session.request


def logged(method, url, **kw):
    path = url.split("19276", 1)[1]
    if method == "DELETE" and path.startswith(ml.job) and "?force" in path:
        jid = path[len(ml.job):].split("?")[0]
        full[jid] = orig("GET", "http://127.0.0.1:19276" + ml.job + jid + "/_stats", timeout=120).json()["jobs"][0]
    r = orig(method, url, **kw)
    body = kw.get("json")
    print(json.dumps({"method": method, "path": path, "body": body if body is not None else
                      (f"<ndjson {len(kw['data'])} bytes>" if kw.get("data") else None),
                      "status": r.status_code, "response": r.json() if r.content else None},
                     ensure_ascii=False), file=log, flush=True)
    return r


ml.session.request = logged
ml.ROOT = out
env = {"input_sha256": digest, "ml_py_sha256": hashlib.sha256(ML.read_bytes()).hexdigest(), "prefix": ml.prefix,
       "start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
for k, p in (("root", "/"), ("license", "/_license"), ("ml_info", "/_ml/info"), ("ml_memory", "/_ml/memory/_stats"),
             ("nodes", "/_nodes/_local?filter_path=nodes.*.os,nodes.*.jvm.mem,nodes.*.attributes")):
    env[k] = ml.api("GET", p)
error = None
try:
    ml.main()
except Exception as e:  # recorded, not hidden: a memory_status other than ok is itself a result
    error = repr(e)[:4000]
env["end_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
env["error"] = error
(out / "environment.json").write_text(json.dumps(env, indent=1) + "\n")
(out / "stats-unfiltered.json").write_text(json.dumps(full, indent=1) + "\n")
print("done", out, "error" if error else "ok")
