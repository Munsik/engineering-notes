"""Compare all three modes across both licenses on the same disposable node."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from signals import output, req

from sizes import gen, snap


def run(data):
    if (
        req("GET", "")["cluster_name"] != "controlled-87"
        or not (data / "indices").is_dir()
    ):
        raise RuntimeError()
    if req("GET", "_license")["license"]["type"] != "trial":
        raise RuntimeError("start with a fresh Trial data directory")
    base = datetime.now(UTC).replace(microsecond=0, second=0) - timedelta(minutes=110)
    src = list(gen["gen_metrics"](base, hosts=200, minutes=100, seed=3))
    rows = []
    log = {
        "start": base.isoformat(),
        "sha256": hashlib.sha256(json.dumps(src).encode()).hexdigest(),
        "rows": rows,
    }
    for tier in ("trial", "basic"):
        if tier == "basic":
            log["switch"] = req("POST", "_license/start_basic?acknowledge=true")
        assert req("GET", "_license")["license"]["type"] == tier
        active = {}
        try:
            for r in (1, 2):
                modes = ["standard", "logsdb", "time_series"]
                for mode in modes if r == 1 else reversed(modes):
                    idx = f"metrics-check{tier}{r}{mode.replace('_', '')}-default"
                    gen["tsds"](idx, mode=mode)
                    s = next(iter(req("GET", idx + "/_settings").values()))["settings"][
                        "index"
                    ]
                    folder = data / "indices" / s["uuid"] / "0/index"
                    assert folder.is_dir()
                    t = time.monotonic()
                    gen["load"](idx, src)
                    req("POST", idx + "/_forcemerge?max_num_segments=1")
                    req("POST", idx + "/_flush?force=true")
                    initial = snap(idx, t)
                    disk = next(
                        v["store_size_in_bytes"]
                        for k, v in req(
                            "POST", idx + "/_disk_usage?run_expensive_tasks=true"
                        ).items()
                        if k != "_shards"
                    )
                    row = {
                        "tier": tier,
                        "mode": mode,
                        "run": r,
                        "initial": initial,
                        "disk": disk,
                        "reads": [],
                    }
                    rows.append(row)
                    active[idx] = (t, folder, row)
            for i in range(10):
                time.sleep(2)
                for idx, (t, folder, row) in active.items():
                    v = snap(idx, t)
                    v["files"] = sum(
                        f.stat().st_size for f in folder.iterdir() if f.is_file()
                    )
                    row["reads"].append(v)
                output("modes", log)
            for idx, (_, _, row) in active.items():
                last = row["reads"][-1]
                print(idx, row["initial"]["bytes"], row["disk"], last)
        finally:
            for idx in active:
                gen["cleanup"](idx)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
