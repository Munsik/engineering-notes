"""Repeat the ml/09 A2 ML check on a fresh local Elasticsearch 9.6.0 node (PLAN.md).

    ES=http://localhost:19220 python3 -B run.py results/run1

Requests are printed by ../mes.mjs (load, start, reads) and sent verbatim; each read is repeated without
filter_path. Security is off on the disposable node, so no credentials are used.
"""

import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ES = sys.argv[2] if len(sys.argv) > 2 else __import__("os").environ["ES"]
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=False)
LOG = []


def call(method, path, body=None, ndjson=None):
    data = ndjson.encode() if ndjson is not None else (json.dumps(body).encode() if body is not None else None)
    ct = "application/x-ndjson" if ndjson is not None else "application/json"
    req = urllib.request.Request(ES + "/" + path.lstrip("/"), data=data, method=method, headers={"content-type": ct})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            status, text = r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        status, text = e.code, e.read().decode()
    try:
        resp = json.loads(text)
    except ValueError:
        resp = text
    logged = {"errors": resp.get("errors"), "items": len(resp.get("items", []))} if ndjson and isinstance(resp, dict) else resp
    LOG.append({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "method": method, "path": path,
                "status": status, "body": "<ndjson %d lines>" % ndjson.count("\n") if ndjson else body, "response": logged})
    return status, resp


def save(name, obj):
    (OUT / (name + ".json")).write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n")


def group(name):
    text = subprocess.check_output(["node", "mes.mjs", name], cwd=HERE.parent, text=True)
    out = []
    for block in text.strip().split("\n\n"):
        head, _, rest = block.partition("\n")
        method, path = head.split(" ", 1)
        out.append((method, path, rest))
    return out


def send(method, path, rest):
    if "_bulk" in path:
        return call(method, path, ndjson=rest + "\n")
    return call(method, path, json.loads(rest) if rest else None)


def unfiltered(path):
    return path.split("?filter_path=")[0] if "?filter_path=" in path else path


def main():
    assert subprocess.check_output(["node", "mes.mjs"], cwd=HERE.parent, text=True).startswith("7 hashes verified")
    env = {k: call("GET", p)[1] for k, p in [("root", ""), ("license", "_license"), ("nodes", "_nodes/os,jvm"),
                                              ("health", "_cluster/health")]}
    save("environment", env)
    out = {"load": [], "start": [], "reads": [], "reads_unfiltered": [], "extra": {}}
    for m, p, r in group("load"):
        out["load"].append(send(m, p, r))
    for m, p, r in group("start"):
        out["start"].append(send(m, p, r))
    jobs = ["enfv-mes-b21c-1", "enfv-mes-b21c-2"]
    for _ in range(300):
        st = call("GET", "_ml/anomaly_detectors/enfv-mes-b21c*/_stats")[1]["jobs"]
        if all(j["state"] == "closed" for j in st):
            break
        time.sleep(1)
    for m, p, r in group("reads"):
        out["reads"].append(send(m, p, r))
        out["reads_unfiltered"].append(send(m, unfiltered(p), r))
    for j in jobs:
        q = lambda i: {"start": str(1793491200000 + i * 900000), "end": str(1793491200000 + (i + 1) * 900000)}
        out["extra"][j] = {
            "job": call("GET", f"_ml/anomaly_detectors/{j}")[1],
            "buckets": [call("GET", f"_ml/anomaly_detectors/{j}/results/buckets", dict(q(i), exclude_interim=True))[1] for i in (1248, 1344)],
            "influencers": call("GET", f"_ml/anomaly_detectors/{j}/results/influencers", q(1344))[1],
            "snapshots": call("GET", f"_ml/anomaly_detectors/{j}/model_snapshots")[1],
        }
    out["health_after"] = call("GET", "_cluster/health")[1]
    save("results", out)
    print("done", [x[1] for x in out["reads"]][1:], flush=True)


try:
    main()
finally:
    save("requests", LOG)
