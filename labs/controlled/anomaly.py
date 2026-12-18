"""Fixed replay with a null control, a mild event and a strong event."""

import hashlib
import json
from collections import defaultdict

import signals as ml


def fixture(profile):
    # Repeat a normal hour with identical time of day at the incident position.
    by_hour = defaultdict(list)
    for obj in ml.gen():
        h = (obj["ts"] - ml.start) // ml.hour
        by_hour[h].append(obj)
    for h in range(ml.n):
        if h != ml.incident:
            yield from by_hour[h]
            continue
        if profile == "strong":
            yield from by_hour[h]
            continue
        for x in by_hour[h - 24]:
            obj = {**x, "ts": x["ts"] + 24 * ml.hour}
            if obj["kind"] == "host":
                obj["capacity"] = 100 + h * 0.1
            if profile == "mild":
                offset = (obj["ts"] - ml.start - h * ml.hour) // 1000
                if obj.get("service") == "web":
                    if offset >= 24:
                        continue
                    obj.update(rate=24, latency=61)
                if obj.get("host") == "app0":
                    obj.update(wait=0.16)
                if obj.get("client") == "c0":
                    for j in range(1, 4):
                        yield {
                            **obj,
                            "ts": obj["ts"] + j * 1000,
                            "url": "page" + str(j),
                        }
            yield obj
        if profile == "mild":
            yield {
                "ts": ml.start + h * ml.hour,
                "kind": "login",
                "user": "operator",
                "region": "r0",
            }


def run():
    info = ml.req("GET", "")
    if info["cluster_name"] != "controlled-87":
        raise RuntimeError()
    for r in (1, 2):
        result = {"version": info["version"], "profiles": {}}
        for profile in (
            ["normal", "mild", "strong"] if r == 1 else ["strong", "mild", "normal"]
        ):
            idx = f"controlled-ml-{r}-{profile}"
            rows = list(fixture(profile))
            case = {
                "input_sha256": hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
                "count": len(rows),
                "jobs": {},
            }
            result["profiles"][profile] = case
            original = ml.gen
            try:
                ml.gen = lambda rows=rows: iter(rows)
                ml.data(idx)
            finally:
                ml.gen = original
            try:
                for label, (kind, detectors) in {
                    **ml.cases,
                    "08user": ("login", [ml.det("time_of_day", by="user")]),
                }.items():
                    rec = ml.run(idx, label, kind, detectors)
                    case["jobs"][label] = rec
                    print(r, profile, label, round(rec["score"], 2), rec["other25"])
                    ml.output(f"anomaly{r}", result)
            finally:
                ml.req("DELETE", idx)


if __name__ == "__main__":
    run()
