"""Paired first and repeated reads on the same freshly built primary."""

import hashlib
import json
import os
import runpy
import time
from datetime import UTC, datetime, timedelta

from signals import output, req, root

os.environ["ES"] = root.rstrip("/")
gen = runpy.run_path("../data/time-series/run.py")


def snap(idx, t):
    s = req("GET", idx + "/_stats/docs,store,segments,merge,flush")["_all"]["primaries"]
    return {
        "ms": round((time.monotonic() - t) * 1000),
        "docs": s["docs"]["count"],
        "bytes": s["store"]["size_in_bytes"],
        "segments": s["segments"]["count"],
        "merging": s["merges"]["current"],
        "flushes": s["flush"]["total"],
    }


def run():
    info = req("GET", "")
    if info["cluster_name"] != "controlled-87":
        raise RuntimeError("use an isolated local node")
    base = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=110)
    source = list(gen["gen_metrics"](base, hosts=200, minutes=100, seed=3))
    rows = []
    result = {
        "version": info["version"],
        "start": base.isoformat(),
        "sha256": hashlib.sha256(json.dumps(source).encode()).hexdigest(),
        "license": req("GET", "_license")["license"]["type"],
        "overrides": req("GET", "_cluster/settings"),
        "rows": rows,
    }
    for r in range(1, 5):
        for mode in (
            ["standard", "time_series"] if r % 2 else ["time_series", "standard"]
        ):
            idx = f"metrics-controlled{r}{mode.replace('_', '')}-default"
            gen["tsds"](idx, mode=mode)
            try:
                n = gen["load"](idx, source)
                before = snap(idx, time.monotonic())
                merge = req("POST", idx + "/_forcemerge?max_num_segments=1")
                t = time.monotonic()
                reads = [snap(idx, t)]
                for offset in [0.25, 1, 2, 3]:
                    time.sleep(max(0, t + offset - time.monotonic()))
                    reads.append(snap(idx, t))
                req("POST", idx + "/_flush?force=true")
                after = [snap(idx, t)]
                for _ in range(3):
                    time.sleep(0.7)
                    after.append(snap(idx, t))
                usage = next(
                    iter(
                        v
                        for k, v in req(
                            "POST", idx + "/_disk_usage?run_expensive_tasks=true"
                        ).items()
                        if k != "_shards"
                    )
                )
                final = snap(idx, t)
                assert (
                    n == 120000
                    and all(x["docs"] == n for x in [before, *reads, *after, final])
                    and not merge["_shards"]["failed"]
                )
                rows.append(
                    {
                        "run": r,
                        "mode": mode,
                        "before": before,
                        "merge": merge,
                        "reads": reads,
                        "after_flush": after,
                        "disk_usage": usage,
                        "final": final,
                    }
                )
                output("sizes", result)
                print(
                    r,
                    mode,
                    [x["bytes"] for x in [before, *reads, *after, final]],
                    usage["store_size_in_bytes"],
                )
            finally:
                gen["cleanup"](idx)


if __name__ == "__main__":
    run()
