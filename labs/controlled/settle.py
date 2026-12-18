"""Observe primary store sampling across an intentionally early read."""

import hashlib
import json
import sys
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from signals import output, req

from sizes import gen, snap


def run(data):
    if req("GET", "")["cluster_name"] != "controlled-87":
        raise RuntimeError()
    base = datetime.now(UTC).replace(microsecond=0, second=0) - timedelta(minutes=110)
    source = list(gen["gen_metrics"](base, hosts=200, minutes=100, seed=3))
    rows = []
    result = {
        "start": base.isoformat(),
        "sha256": hashlib.sha256(json.dumps(source).encode()).hexdigest(),
        "rows": rows,
    }
    active = {}

    def read(row):
        name = row["name"]
        path, t = active[name]
        a = snap(name, t)
        a["files"] = sum(f.stat().st_size for f in path.iterdir() if f.is_file())
        return a

    try:
        for r in [1, 2]:
            for mode in (
                ["standard", "time_series"] if r == 1 else ["time_series", "standard"]
            ):
                for early in [True, False] if r == 1 else [False, True]:
                    name = (
                        f"metrics-store{r}{mode.replace('_', '')}{int(early)}-default"
                    )
                    gen["tsds"](name, mode=mode)
                    uuid = next(iter(req("GET", name + "/_settings").values()))[
                        "settings"
                    ]["index"]["uuid"]
                    path = data / "indices" / uuid / "0/index"
                    assert path.is_dir(), path
                    active[name] = (path, time.monotonic())
                    row = {
                        "name": name,
                        "mode": mode,
                        "early": early,
                        "run": r,
                        "samples": [],
                    }
                    gen["load"](name, source[:5000])
                    if early:
                        row["primed"] = read(row)
                    gen["load"](name, source[5000:])
                    req("POST", name + "/_forcemerge?max_num_segments=1")
                    req("POST", name + "/_flush?force=true")
                    row["samples"].append(read(row))
                    disk = req("POST", name + "/_disk_usage?run_expensive_tasks=true")
                    row["disk"] = next(
                        v["store_size_in_bytes"]
                        for k, v in disk.items()
                        if k != "_shards"
                    )
                    rows.append(row)
                    output("settle", result)
                    print(name, row["samples"][0], row["disk"])
        for i in range(40):
            time.sleep(2)
            for row in rows:
                row["samples"].append(read(row))
            output("settle", result)
        for row in rows:
            print(row["name"], row["samples"][-1])
    finally:
        for name in active:
            gen["cleanup"](name)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
