#!/usr/bin/env python3
"""Before upgrading 9.5.x to 9.6.x, list what the 9.6.0 breaking changes will touch.

Uses the Python standard library. In addition to GET, the metrics branch may
send POST /_index_template/_simulate/{name} (manage_index_templates).
Treat the output as a candidate list. A failed request can stop the scan.

  ES_URL=https://localhost:9200 python3 precheck-96.py
  ES_URL=... ES_AUTH="ApiKey <base64>" python3 precheck-96.py

Checked on Elasticsearch 9.5.7 (single node, 2026-12-14).
"""
import json, os, ssl, sys, urllib.request

ES = os.environ.get("ES_URL", "http://localhost:9200").rstrip("/")
AUTH = os.environ.get("ES_AUTH")
CTX = ssl.create_default_context()
if os.environ.get("ES_INSECURE") == "1":
    CTX.check_hostname, CTX.verify_mode = False, ssl.CERT_NONE


def get(path, method="GET"):
    req = urllib.request.Request(ES + path, method=method)
    if AUTH:
        req.add_header("Authorization", AUTH)
    with urllib.request.urlopen(req, context=CTX) as r:
        return json.load(r)


MB = 1024 * 1024
print("version", get("/")["version"]["number"])

# 1. Time series data streams (#161049 minimum lifecycle, #161501 metrics policy)
print("\n[1] time series data streams")
ds_all = get("/_data_stream?expand_wildcards=all")["data_streams"]
metrics = get("/_ilm/policy/metrics").get("metrics", {})
mp = metrics.get("policy", {})
metrics_unmodified = (
    metrics.get("version") == 1
    and list(mp.get("phases", {})) == ["hot"]
    and list(mp["phases"]["hot"].get("actions", {})) == ["rollover"]
)
print(f"  built-in metrics policy: version={metrics.get('version')} unmodified={metrics_unmodified}")
for ds in ds_all:
    if ds.get("index_mode") != "time_series":
        continue
    name, policy, dsl = ds["name"], ds.get("ilm_policy"), ds.get("lifecycle")
    write = ds["indices"][-1]
    if dsl and dsl.get("enabled", True):
        verdict = "has its own data stream lifecycle: no change"
    elif not policy:
        verdict = "NO lifecycle: 9.6 minimum lifecycle starts rollover and tail merge right after the upgrade"
    elif write.get("prefer_ilm") is False:
        verdict = (f"ILM policy [{policy}] with prefer_ilm false: 9.6 moves it to the minimum lifecycle, "
                   "ILM delete and downsample stop")
    elif policy == "metrics" and metrics_unmodified:
        tmpl = ds.get("template")
        sim = get(f"/_index_template/_simulate/{tmpl}", "POST") if tmpl else {}
        s = sim.get("template", {}).get("settings", {}).get("index", {})
        explicit = s.get("lifecycle", {}).get("prefer_ilm")
        if explicit is None:
            verdict = "unmodified metrics policy, prefer_ilm not set: data stream lifecycle from the next rollover"
        else:
            verdict = f"metrics policy, template sets prefer_ilm={explicit}: no change"
    else:
        verdict = f"ILM policy [{policy}]: no change"
    print(f"  {name}: {verdict}")

# 2. Lookup indices with an ILM policy (#157195)
print("\n[2] lookup indices with a lifecycle policy")
settings = get("/_all/_settings/index.mode,index.lifecycle.name?flat_settings&expand_wildcards=all")
found = False
for idx, v in sorted(settings.items()):
    s = v.get("settings", {})
    if s.get("index.mode") == "lookup":
        found = True
        pol = s.get("index.lifecycle.name")
        print(f"  {idx}: policy={pol or '-'}" + ("  -> 9.6 stops ILM on this index" if pol else ""))
if not found:
    print("  none")

# 3. Ingest pipelines against the 9.6 default limits (#152703)
print("\n[3] ingest pipelines")
pipes = get("/_ingest/pipeline")
sizes = {k: len(json.dumps(v, separators=(",", ":")).encode()) for k, v in pipes.items()}
total = sum(sizes.values())
print(f"  count={len(sizes)} (limit 10000)  total~{total / MB:.2f}mb (limit 25mb)")
for k, n in sorted(sizes.items(), key=lambda x: -x[1])[:5]:
    flag = "  -> over 1mb: cannot be PUT again on 9.6" if n > MB else ""
    print(f"  {k}: ~{n / 1024:.0f}kb{flag}")

# 4. dense_vector fields whose fields API output changes (#159603)
print("\n[4] dense_vector fields")
fc = get("/_field_caps?fields=*&types=dense_vector&include_unmapped=true&expand_wildcards=all")
idx_list = sorted({i for f in fc.get("fields", {}).values()
                   for i in f["dense_vector"].get("indices", fc["indices"])})
if not idx_list:
    print("  none")
else:
    vs = get("/" + ",".join(idx_list) +
             "/_settings/index.mapping.exclude_source_vectors?flat_settings&include_defaults")
    for idx, v in sorted(vs.items()):
        s = {**v.get("defaults", {}), **v.get("settings", {})}
        excl = s.get("index.mapping.exclude_source_vectors")
        flag = "  -> fields API output may change for string-encoded vectors" if excl == "false" else ""
        print(f"  {idx}: exclude_source_vectors={excl}{flag}")
