"""Run labs/search/synonyms/run.py A-H unchanged against $ES, plus pre-registered control arms.

python3 -B drive.py <new output dir>

common.es is wrapped to log every request and full response (calls.jsonl), and common.save is
redirected to the output dir, so the original results/exp_*.json are never touched.
"""
import hashlib, json, os, platform, runpy, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
SEARCH = os.path.normpath(os.path.join(HERE, "..", ".."))
RUN = os.path.join(SEARCH, "synonyms", "run.py")
sys.path.insert(0, SEARCH)
import common, requests

out = os.path.abspath(sys.argv[1]); os.makedirs(out)
log = open(os.path.join(out, "calls.jsonl"), "x")
_es, STEP = common.es, {"exp": None}


def es(method, path, body=None, raw=None, ok=(200, 201)):
    t0 = time.monotonic()
    code, r = _es(method, path, body, raw, ok=None)
    print(json.dumps({"exp": STEP["exp"], "method": method, "path": path, "body": body,
                      "raw": raw.decode() if raw else None, "status": code, "response": r,
                      "ms": round((time.monotonic() - t0) * 1000, 1)}, ensure_ascii=False), file=log, flush=True)
    if ok and code not in ok:
        raise RuntimeError(f"{method} {path} -> {code} {str(r)[:600]}")
    return code, r


def save(_here, name, obj):
    with open(os.path.join(out, name), "x") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)


common.es, common.save = es, save
g = runpy.run_path(RUN, run_name="rerun")          # module body only; __main__ block not executed
g["es"] = es; g["save"] = save


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


env = {"code_sha256": {p: sha(os.path.join(SEARCH, p)) for p in ("common.py", "catalog.py", "synonyms/run.py")},
       "python": platform.python_version(), "requests": requests.__version__, "start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
STEP["exp"] = "env"
for k, p in (("root", "/"), ("plugins", "/_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.version,nodes.*.os"),
             ("license", "/_license"), ("jvm", "/_nodes/jvm?filter_path=nodes.*.jvm.mem.heap_max_in_bytes"),
             ("breaker_defaults", "/_cluster/settings?include_defaults=true&flat_settings=true&filter_path=defaults.indices.breaker*")):
    env[k] = es("GET", p)[1]

for x in "abcdefgh":
    STEP["exp"] = x
    g["exp_" + x]()

es_, put_set, syn_index, health, count, tokens, drop, bulk_load = (g[k] for k in
    ("es", "put_set", "syn_index", "health", "count", "tokens", "drop", "bulk_load"))

# Control A1: allocation explain for the strict mixed index (addition; exp_a drops it, so recreate it identically).
STEP["exp"] = "a1"
code, r = syn_index("lab-syn-mixed-strict", "lab-syn-a", mode="mixed", lenient=False)
time.sleep(2)
_, ex = es("GET", "/_cluster/allocation/explain", {"index": "lab-syn-mixed-strict", "shard": 0, "primary": True}, ok=None)
save(None, "ctl_a1.json", {"create_status": code, "health": health("lab-syn-mixed-strict"), "allocation_explain": ex})
drop("lab-syn-mixed-strict")

# Control C0: exp_c with lenient left at its default (only that change).
STEP["exp"] = "c0"
put_set("lab-syn-c0", {"r1": "노트북, 랩탑"})
name = "lab-syn-strict0"
syn_index(name, "lab-syn-c0")
bulk_load(name, iter([{"title": "가벼운 랩탑 추천"}]))
res = {"1_health": health(name), "1_search_노트북": count(name, "노트북")}
_, r = es("PUT", "/_synonyms/lab-syn-c0/r2", {"synonyms": "그리고, 그러나"}, ok=None)
res["2_put_bad_rule_failed"] = r.get("reload_analyzers_details", {}).get("_shards", {}).get("failed")
res["2_search_노트북"] = count(name, "노트북")
es("POST", f"/{name}/_close")
es("POST", f"/{name}/_open?wait_for_active_shards=0", ok=None)
time.sleep(3)
res["3_health_after_reopen"] = health(name)
res["3_search_after_reopen"] = count(name, "노트북")
save(None, "ctl_c0.json", res)
drop(name)

# Control D1: exp_d with r2 = "의, 에서" (only that change).
STEP["exp"] = "d1"
put_set("lab-syn-d1", {"r1": "노트북, 랩탑"})
name = "lab-syn-lenient1"
syn_index(name, "lab-syn-d1")
bulk_load(name, iter([{"title": "가벼운 랩탑 추천"}, {"title": "블루투스이어폰 할인"}]))
_, r1 = es("PUT", "/_synonyms/lab-syn-d1/r2", {"synonyms": "의, 에서"})
_, r2 = es("PUT", "/_synonyms/lab-syn-d1/r3", {"synonyms": "무선이어폰, 블루투스이어폰"})
es("POST", f"/{name}/_close")
es("POST", f"/{name}/_open?wait_for_active_shards=1")
time.sleep(2)
save(None, "ctl_d1.json", {"put_bad_rule_failures": r1["reload_analyzers_details"]["_shards"]["failed"],
     "put_good_rule_failures": r2["reload_analyzers_details"]["_shards"]["failed"], "health_after_reopen": health(name),
     "search_노트북": count(name, "노트북"), "search_무선이어폰": count(name, "무선이어폰"),
     "tokens_에서": tokens(name, analyzer="ko_search", text="에서")})
drop(name)

# Control H1: the exp_h mid-position rule against a lenient (default) validator index.
STEP["exp"] = "h1"
put_set("lab-syn-h1-validate", {"seed": "노트북, 랩탑"})
code, _ = syn_index("lab-syn-h1-validator", "lab-syn-h1-validate")
_, r = es("PUT", "/_synonyms/lab-syn-h1-validate/r9", {"synonyms": "검증용규칙, 시험규칙"}, ok=None)
save(None, "ctl_h1.json", {"validator_create": code, "failed": r.get("reload_analyzers_details", {}).get("_shards", {}).get("failed"),
     "health": health("lab-syn-h1-validator")})
drop("lab-syn-h1-validator")

STEP["exp"] = "env"
env["end_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
save(None, "environment.json", env)
print("done", out)
