"""Capture only on four newly allocated, loopback-only Elasticsearch test nodes."""
import gzip
import importlib.util
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import timedelta
from hashlib import sha256

from protocol import (CLUSTER, FS, GiB, HERE, IMAGE, LAB, LIC, NAMES, NODE,
                      PAST, PHASES, SETTINGS, STATS, USAGE, check, digest,
                      during_merge, environment, iso, provenance, settings_subset, utc, write)


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=150).strip()


def load_parent():
    spec = importlib.util.spec_from_file_location("original_time_series", LAB / "run.py")
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    parent.S.trust_env = False
    # Explicitly refuse redirects, including on reads. Never use an inherited ES URL.
    parent.ES = ""
    return parent


class Session:
    def __init__(self, lab, endpoint, stream, phase, tier):
        self.lab, self.origin, self.stream = lab, endpoint, stream
        self.phase, self.tier = phase, tier
        self.active = set()
        self.n = 0

    def call(self, tag, method, path, body=None, raw=None, ok=(200, 201)):
        check(path.startswith("/") and not path.startswith("//"), path)
        payload = raw if raw is not None else json.dumps(body) if body is not None else ""
        content = "application/x-ndjson" if raw is not None else "application/json"
        response = self.lab.S.request(method, self.origin + path, data=payload or None,
                                      headers={"Content-Type": content},
                                      timeout=(4, 150), allow_redirects=False)
        status = response.status_code
        reply = response.json()
        if path == CLUSTER:
            reply = settings_subset(reply)
        if path == "/_license":
            reply = {"license": {k: reply["license"][k] for k in ("status", "type")}}
        self.n += 1
        row = [self.n, utc().isoformat(), tag, method, path, body,
               sha256(payload.encode()).hexdigest(), status, reply]
        self.stream.write(json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n")
        self.stream.flush()
        check(not ok or status in ok, (method, path, status))
        check(status < 300 or (method == "DELETE" and status == 404), (method, path, status))
        check(not reply.get("timed_out") and not reply.get("is_partial"), (path, "partial"))
        if "_shards" in reply:
            check(reply["_shards"]["failed"] == 0, path)
        if "acknowledged" in reply:
            check(reply["acknowledged"] is True, path)
        if raw is not None:
            ops = [x["create"] for x in reply["items"]]
            check(len(ops) * 2 == raw.count("\n"), "bulk count")
            if self.phase.startswith(("D", "E")):
                check(not reply["errors"] and all(item["status"] == 201 and
                      item["_shards"]["failed"] == 0 and not item.get("error") and
                      item.get("failure_store") != "used" for item in ops), "bulk item failed")
        return status, reply

    def get(self, tag, path):
        return self.call(tag, "GET", path)[1]

    def post(self, tag, path, body=None):
        return self.call(tag, "POST", path, body)[1]

    def snapshot(self, when):
        check(shutil.disk_usage(HERE).free >= GiB, "host has less than 1 GiB free")
        data = {k: self.get(when + "." + k, path) for k, path in [
            ("version", "/"), ("license", LIC), ("node", NODE), ("fs", FS), ("settings", CLUSTER)]}
        environment(data, self.tier)
        return data

    def read_stream(self, name):
        prefix = "/" + name
        self.get("stream", "/_data_stream/" + name)
        self.get("settings", prefix + SETTINGS)
        self.get("mapping", prefix + "/_mapping")
        self.post("points", prefix + "/_search", {"size": 16, "track_total_hits": True})
        if name == NAMES["range-fs"]:
            # Query the two failed documents separately using their stream selector.
            self.post("failures.refresh", prefix + "::failures/_refresh")
            self.post("failures", prefix + "::failures/_search", {"size": 16, "track_total_hits": True})
        if name == NAMES["range"]:
            # Separate probes run after the original writes and search.
            window = self.get("bounds.before", "/_data_stream/" + name)
            bounds, = window["data_streams"][0]["time_series"]["temporal_ranges"]
            for edge in ("start", "end"):
                point = self.lab.doc(self.lab.NOW(), host="edge")
                point["@timestamp"] = bounds[edge]
                payload = json.dumps({"create": {}}) + "\n" + json.dumps(point) + "\n"
                self.call("bounds." + edge, "POST", prefix + "/_bulk?refresh=true", raw=payload)
            self.get("bounds.after", "/_data_stream/" + name)
            self.post("bounds.points", prefix + "/_search", {"size": 16, "track_total_hits": True})

    def settled(self, prefix):
        self.get("size.settings", prefix + SETTINGS)
        self.get("size.count", prefix + "/_count")
        self.post("size.flush", prefix + "/_flush?force=true")
        data = self.post("size.usage", prefix + USAGE)
        usage, = [v["store_size_in_bytes"] for k, v in data.items() if k != "_shards"]
        streak = 0
        for _ in range(20):
            time.sleep(1)
            stats = self.get("size.poll", prefix + STATS)["_all"]["primaries"]
            stable = (stats["segments"]["count"] == 1 and stats["merges"]["current"] == 0
                      and stats["store"]["size_in_bytes"] == usage and usage > 0)
            streak = streak + 1 if stable else 0
            if streak == 3:
                break
        # Keep all samples, even if convergence fails. Offline verification decides.
        if prefix.endswith("-ds-5m"):
            self.post("summary.all", prefix + "/_search", {"size": 3000, "track_total_hits": True})

    def original(self, method, path, body=None, raw=None, ok=(200, 201)):
        if path == "/_cluster/settings":
            check(method == "PUT" and body in [{"persistent": {PAST: x}} for x in
                                                 (False, True, None)], "forbidden setting")
        if method == "DELETE" and path.startswith("/_data_stream/"):
            name = path.rsplit("/", 1)[1]
            if name in self.active and self.phase in ("A", "B", "C"):
                self.read_stream(name)
        if method == "POST" and "/_forcemerge?" in path:
            fs = self.get("merge.fs", FS)
            settings = self.get("merge.settings", CLUSTER)
            during_merge(self.start, fs, settings, self.phase, self.tier)
        if method == "POST" and "/_downsample/" in path:
            self.get("block.settings", path.split("/_downsample/")[0] + SETTINGS)
        code, reply = self.call("original", method, path, body, raw, ok)
        if path == "/_cluster/settings":
            self.get("override", CLUSTER)
        if path.startswith("/_data_stream/"):
            name = path.rsplit("/", 1)[1]
            if method == "PUT":
                self.active.add(name)
                if self.phase.startswith(("D", "E")):
                    self.get("created", path)
            elif method == "DELETE":
                self.active.discard(name)
        if path.endswith("/_stats/store,docs"):
            self.settled(path.split("/_stats/")[0])
        return code, reply


def capture(root, number, tier, clocks, image, protocol):
    folder = root / f"{tier}{number}"
    folder.mkdir()
    lab = load_parent()
    check(shutil.disk_usage(root).free >= GiB, "host disk")
    opts = ["--pull=never", "--cpus=1", "--memory=2600m", "-p", "127.0.0.1::9200",
            "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
            "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
            "-e", "xpack.license.self_generated.type=" + tier, "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g"]
    cid = docker("run", "-d", *opts, image)
    check(re.fullmatch("[0-9a-f]{64}", cid), "unexpected container ID")
    try:
        check(docker("inspect", "-f", "{{.Image}}", cid) == image, "wrong image")
        endpoint = docker("port", cid, "9200/tcp")
        check(re.fullmatch(r"127\.0\.0\.1:\d+", endpoint), "not loopback")
        origin = "http://" + endpoint
        for _ in range(150):
            try:
                r = lab.S.get(origin + LIC, timeout=3, allow_redirects=False)
                if r.status_code == 200 and r.json()["license"]["status"] == "active":
                    break
            except (KeyError, ValueError, lab.requests.RequestException):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("license")
        write(folder / "node.json", {"image": image, "opts": opts, "tier": tier, "run": number,
              "python": platform.python_version(), "arch": platform.machine(),
              "requests": lab.requests.__version__, "protocol": protocol})
        for phase in PHASES[tier]:
            out = folder / phase
            out.mkdir()
            print(folder.name, phase, utc().isoformat(), flush=True)
            with gzip.open(out / "raw.jsonl.gz", "xt", encoding="utf-8", compresslevel=3) as stream:
                s = Session(lab, origin, stream, phase, tier)
                before = s.snapshot("before")
                s.start = before
                now = utc().replace(microsecond=0)
                if phase == "A" and "ABC" not in clocks:
                    clocks["ABC"] = now
                if phase == "D" and phase not in clocks:
                    # Five minutes of future allowance for a common D fixture across all nodes.
                    clocks[phase] = now + timedelta(minutes=5)
                if phase == "E100" and phase not in clocks:
                    base = now.replace(minute=now.minute // 5 * 5, second=0) - timedelta(minutes=5)
                    clocks["E0"], clocks["E100"] = base, base + timedelta(seconds=100)
                clock = clocks["ABC" if phase in ("A", "B", "C") else phase]
                if phase == "D":
                    check(now - clock < timedelta(minutes=9), "shared D fixture too old")
                write(out / "clock.json", {"utc": iso(now), "reference": iso(clock)})
                lab.es = s.original
                lab.OUT = str(out)
                lab.NOW = lambda: clock
                getattr(lab, "exp_" + phase[0].lower())()
                check(not s.active, "unexpected open stream")
                after = s.snapshot("after")
                write(out / "environment.json", {"before": before, "after": after})
    finally:
        lab.S.close()
        docker("rm", "-fv", cid)


def main():
    if sys.argv[1:] != ["capture"] or not __debug__ or not sys.dont_write_bytecode:
        raise SystemExit("Use python3 -B record.py capture in an unrecorded copy.")
    def interrupted(signum, _frame):
        raise SystemExit(128 + signum)
    signal.signal(signal.SIGTERM, interrupted)
    protocol = provenance()
    endpoint = docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    check(endpoint.startswith("unix://") and os.environ.get("DOCKER_HOST", "unix://").startswith("unix://"),
          "use a local Unix-socket Docker engine")
    image = docker("image", "inspect", "-f", "{{.Id}}", IMAGE)
    check(re.fullmatch("sha256:[0-9a-f]{64}", image), "image not present")
    root = HERE / "captures"
    root.mkdir()
    write(root / "start.json", {"utc": utc().isoformat(), "image": image, "tag": IMAGE,
          "docker_server": docker("version", "--format", "{{.Server.Version}}"),
          "protocol": protocol})
    clocks = {}
    for n in (1, 2):
        for tier in ("basic", "trial"):
            capture(root, n, tier, clocks, image, protocol)
    check(provenance() == protocol, "inputs changed during capture")
    files = {p.relative_to(root).as_posix(): digest(p) for p in sorted(root.rglob("*")) if p.is_file()}
    write(root / "manifest.json", {"utc": utc().isoformat(), "sha256": files})


if __name__ == "__main__":
    main()
