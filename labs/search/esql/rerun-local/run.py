"""Send ../../console/03-esql-runtime-search-96.console verbatim to a fresh local ES 9.6.0 node, twice (PLAN.md).

    ES=http://localhost:19230 python3 -B run.py results/node1
"""

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ES = os.environ["ES"]
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=False)
CONSOLE = (HERE.parents[1] / "console" / "03-esql-runtime-search-96.console").read_text()
CONTROL = [
    ("english", 'FROM notes-96-esql-rt | EVAL s = TO_TEXT("Pools", {"analyzer":"english"}) | WHERE MATCH(s, "pool") | STATS c = COUNT(*)'),
    ("standard", 'FROM notes-96-esql-rt | EVAL s = TO_TEXT("Pools", {"analyzer":"standard"}) | WHERE MATCH(s, "pool") | STATS c = COUNT(*)'),
]


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(ES + "/" + path.lstrip("/"), data=data, method=method, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def blocks():
    """[(comment, method, path, body)] in console order."""
    out, comment = [], ""
    lines = CONSOLE.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("# "):
            comment = line[2:]
        elif re.match(r"^(GET|PUT|POST|DELETE) ", line):
            method, path = line.split(" ", 1)
            body = None
            if i + 1 < len(lines) and lines[i + 1].startswith("{"):
                body = json.loads(lines[i + 1])
                i += 1
            out.append((comment, method, path, body))
            comment = ""
        i += 1
    return out


def main():
    env = {"root": call("GET", "/")[1], "license": call("GET", "_license")[1]}
    (OUT / "environment.json").write_text(json.dumps({k: json.loads(v) for k, v in env.items()}, indent=1) + "\n")
    for rnd in (1, 2):
        log = []
        for comment, method, path, body in blocks():
            st, text = call(method, path, body)
            log.append({"expect": comment, "method": method, "path": path, "body": body, "status": st, "response": text})
            if path == "notes-96-esql-rt" and method == "DELETE":
                break
        # controls on a freshly recreated index (same document), then delete
        call("PUT", "notes-96-esql-rt", blocks()[0][3])
        call("POST", "notes-96-esql-rt/_doc?refresh=true", blocks()[1][3])
        for name, q in CONTROL:
            st, text = call("POST", "_query?format=txt", {"query": q})
            log.append({"expect": "control " + name, "method": "POST", "path": "_query?format=txt", "body": {"query": q},
                        "status": st, "response": text})
        log.append({"method": "DELETE", "path": "notes-96-esql-rt", "status": call("DELETE", "notes-96-esql-rt")[0]})
        (OUT / f"round{rnd}.json").write_text(json.dumps(log, ensure_ascii=False, indent=1) + "\n")
        print(time.strftime("%H:%M:%S"), "round", rnd, [(x["status"], x["response"].strip().splitlines()[-1][:20] if x.get("response") else "") for x in log], flush=True)


main()
