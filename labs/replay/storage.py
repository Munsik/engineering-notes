"""Private, ephemeral ES on loopback. Never point the upstream runners at another node."""

import json
import os
import platform
import runpy
import subprocess
import time
from pathlib import Path

if not __debug__:
    raise SystemExit("These throwaway labs require assertions. Run without -O.")

import requests

os.environ["ES"] = "http://127.0.0.1:19287"
ts = runpy.run_path("../data/time-series/run.py")["exp_d"].__globals__
es = ts["es"]


def dump(name, x):
    Path("results/" + name + ".json").write_text(
        json.dumps(x, ensure_ascii=False, indent=2) + "\n"
    )


def fs():
    s = next(
        iter(
            es("GET", "/_nodes/stats/fs?filter_path=nodes.*.fs.total")[1][
                "nodes"
            ].values()
        )
    )["fs"]["total"]
    return {k: s[k] for k in ["available_in_bytes", "total_in_bytes"]}


def mapping():
    rows = []
    for r in (1, 2):
        for n in (100, 1000, 5000, 20000, 50000):
            props = {f"f{i:05}": {"type": "long"} for i in range(n)}
            body = {
                "@timestamp": "2026-11-27T00:00:00Z",
                **{k: i for i, k in enumerate(props)},
            }
            for dynamic in [True, False] if r == 1 else [False, True]:
                path = f"/bench-{r}-{n}-{int(dynamic)}"
                t = time.perf_counter()
                es(
                    "PUT",
                    path,
                    {
                        "settings": {
                            "number_of_replicas": 0,
                            "index.mapping.total_fields.limit": n + 100,
                        },
                        "mappings": {}
                        if dynamic
                        else {"properties": {"@timestamp": {"type": "date"}, **props}},
                    },
                )
                elapsed = [round(1000 * (time.perf_counter() - t), 2)]
                for _ in range(2):
                    t = time.perf_counter()
                    es("POST", path + "/_doc?refresh=true", body)
                    elapsed.append(round(1000 * (time.perf_counter() - t), 2))
                fields = es("GET", path + "/_mapping")[1][path[1:]]["mappings"][
                    "properties"
                ]
                assert len(fields) == n + 1
                rows.append(
                    {
                        "run": r,
                        "n": n,
                        "dynamic": dynamic,
                        "create_first_second_ms": elapsed,
                        "fields": len(fields),
                    }
                )
                dump("mapping", rows)
                print(rows[-1])
                es("DELETE", path)


def stable(name):
    first = original(name)
    es("POST", f"/{name}/_flush?force=true")
    observations = []
    for _ in range(35):
        time.sleep(0.65)
        v = es("GET", f"/{name}/_stats/docs,store,segments,merge")[1]["_all"][
            "primaries"
        ]
        observations.append(
            [
                v["docs"]["count"],
                v["store"]["size_in_bytes"],
                v["segments"]["count"],
                v["merges"]["current"],
            ]
        )
        if (
            len(observations) >= 4
            and observations[-1][2:] == [1, 0]
            and observations[-1] == observations[-2] == observations[-3]
        ):
            break
    else:
        raise ValueError(observations)
    count, b = observations[-1][:2]
    return {"docs": count, "store_bytes": b, "immediate": first, "polls": observations}


original = ts["size"]


def storage():
    out = []
    base = ts["NOW"]().replace(second=0)
    base = base.replace(minute=base.minute // 5 * 5)
    ts["NOW"] = lambda: base
    for license in ["basic", "trial"]:
        if license == "trial":
            es("POST", "/_license/start_trial?acknowledge=true")
        for i in (1, 2):
            row = {"round": i, "now": ts["iso"](base), "fs": fs()}

            def archive(name, x, row=row):
                row[name] = x

            ts["save"] = archive
            ts["exp_d"]()
            if license == "trial":
                ts["exp_e"]()
            print(row)
            out.append(row)
            dump("storage", out)


if __name__ == "__main__":
    info = es("GET", "/")[1]
    assert (
        subprocess.check_output(
            ["docker", "inspect", "--format", "{{.Config.Hostname}}", "enreplay-data"],
            text=True,
        ).strip()
        == info["name"]
    )
    dump(
        "dataenv",
        {
            "version": info["version"],
            "disk": fs(),
            "mac": platform.mac_ver()[0],
            "python": platform.python_version(),
            "requests": requests.__version__,
            "overrides": es("GET", "/_cluster/settings")[1],
        },
    )
    if "--mapping" in __import__("sys").argv:
        mapping()
    if "--immediate" not in __import__("sys").argv:
        ts["size"] = stable
    storage()
