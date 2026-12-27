"""Shared constants for a prospective, disposable 9.5.5 confirmation."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.5.5"
INPUTS = {
    "run.py": "918f529bfaa9f826cacb74c415e9d12a09bfa3a8cb85cc2928d4b9be2d6f3319",
    "results/exp_a_time_range.json": "08e51a81a443fed3bfdd4f9f0d4cdb60901cee2f46a820a3d2480a39eeffc5c9",
    "results/exp_b_duplicates.json": "c657d8f691f31d82acc1adca2362f5642b6372f505bb541cbdaa20309f8306e2",
    "results/exp_c_past_index.json": "94ac28824f7273659b216af4bf895b27c74ae02a0977ee12e046a3fc8e44f813",
    "results/exp_d_size_basic.json": "bf19f638fcd50d59eab0a6e23609f5d61c5b72baf6003e4a40b376259d4e0571",
    "results/exp_d_size_trial.json": "9e393e5f190f2928645b24d52561c96b553d5bb5238b4bb61142a11cc4651f39",
    "results/exp_e_downsample.json": "c6ba993be177a29b6c1f0e37305950a3f0bbfedac61ea486487b3fb9a23c953e",
}
FILES = ["PLAN.md", "record.py", "protocol.py", "verify.py"]
PHASES = {"basic": ["A", "B", "C", "D"], "trial": ["D", "E100", "E0"]}
MODES = ["standard", "logsdb", "time_series"]
PREFIX = "metrics-lab."
NAMES = {s: PREFIX + s + "-default" for s in
         ["range", "range-fs", "dup", "past", "ds", "sizestandard", "sizelogsdb", "sizetimeseries"]}
PAST = "data_stream.past_tsdb_index_creation_enabled"
MERGE = "indices.merge.disk.watermark.high"
WATER = "cluster.routing.allocation.disk.watermark."
CLUSTER = "/_cluster/settings?flat_settings=true&include_defaults=true"
LIC = "/_license?filter_path=license.status,license.type"
NODE = ("/_nodes?filter_path=_nodes,nodes.*.jvm.mem.heap_max_in_bytes,"
        "nodes.*.os.allocated_processors,nodes.*.settings.xpack.security.enabled,"
        "nodes.*.settings.xpack.ml.enabled")
FS = "/_nodes/stats/fs?filter_path=_nodes,nodes.*.fs.timestamp,nodes.*.fs.total"
SETTINGS = "/_settings?flat_settings=true&include_defaults=true"
STATS = "/_stats/docs,store,segments,merge"
USAGE = "/_disk_usage?run_expensive_tasks=true"
GiB = 1 << 30


def check(flag, detail):
    if not flag:
        raise ValueError(detail)


def digest(path):
    with path.open("rb") as f:
        h = sha256()
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
        return h.hexdigest()


def provenance():
    for path, expected in INPUTS.items():
        check(digest(LAB / path) == expected, ("parent input changed", path))
    return {"original": INPUTS, "protocol": {f: digest(HERE / f) for f in FILES}}


def utc():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000Z")


def stamp(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def write(path, obj):
    with path.open("x", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False, allow_nan=False)
        f.write("\n")


def settings_subset(data):
    # Never publish arbitrary node paths, endpoints or unneeded settings.
    prefixes = ("indices.merge.disk.", "cluster.routing.allocation.disk.",
                "data_stream.past_tsdb_", "data_streams.past_tsdb_")
    return {mode: {k: v for k, v in data[mode].items() if k.startswith(prefixes)}
            for mode in ("defaults", "persistent", "transient")}


def environment(data, tier):
    root = data["version"]
    check(root["version"]["number"] == "9.5.5" and root["version"]["build_type"] == "docker"
          and not root["version"]["build_snapshot"] and root["cluster_uuid"] not in ("", "_na_"),
          "unexpected build or cluster")
    check(data["license"] == {"license": {"type": tier, "status": "active"}}, "license")
    for key in ("node", "fs"):
        counts = data[key]["_nodes"]
        check(counts["total"] == counts["successful"] == 1 and counts["failed"] == 0, key)
    node_id, = data["node"]["nodes"]
    node = data["node"]["nodes"][node_id]
    check(node["jvm"]["mem"]["heap_max_in_bytes"] == GiB and
          node["os"]["allocated_processors"] == 1, "heap or CPU")
    check(all(str(node["settings"]["xpack"][k]["enabled"]).lower() == "false"
              for k in ("security", "ml")), "unexpected node options")
    settings = data["settings"]
    check(not settings["persistent"] and not settings["transient"], "cluster override")
    defaults = settings["defaults"]
    check(all(k in defaults for k in (MERGE, WATER + "low", WATER + "high", WATER + "flood_stage")),
          "watermark evidence missing")
    node_fs = data["fs"]["nodes"][node_id]["fs"]
    check(node_fs["timestamp"] > 0, "fs timestamp")
    fs = node_fs["total"]
    total, free, avail = (fs[k + "_in_bytes"] for k in ("total", "free", "available"))
    check(total >= free >= avail >= 2 * GiB and 100 * (total - avail) < 85 * total,
          "insufficient data disk headroom")
    return (node_id, root["cluster_uuid"], defaults,
            round(100 * (1 - free / total), 3), round(100 * (1 - avail / total), 3))


def during_merge(before, fs, settings, phase, tier):
    # E intentionally keeps the past-index switch active until exp_e() returns.
    # The GET-settings defaults section can omit a key while it is overridden.
    if phase.startswith("E"):
        check(set(settings["persistent"]) == {PAST} and
              str(settings["persistent"][PAST]).lower() == "true", "missing E override")
    else:
        check(not settings["persistent"], "unexpected D overrides")
    check(not settings["transient"], "transient overrides")
    def fixed(values):
        return {k: v for k, v in values["defaults"].items() if k != PAST}
    check(fixed(before["settings"]) == fixed(settings), "merge settings drift")
    return environment({**before, "fs": fs}, tier)
