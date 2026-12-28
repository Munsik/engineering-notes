"""Use only new, local, disposable nodes. Never accept a cluster URL."""
from contextlib import contextmanager
from datetime import datetime, timezone
import argparse
import gzip
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import time

import requests
from inputs import (BASIC, BOUNDARIES, CONFIG, DATA, DOC, FID, LIMIT, MAPPING, PROPS, QUERIES,
                    SHARDS, SIZES, VERSIONS, order, payload, require, sha, sources, template)


def docker(*args):
    return subprocess.check_output(["docker", *args], timeout=180, text=True).strip()


def now():
    return datetime.now(timezone.utc).isoformat()


def dump(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, indent=2)
        f.write("\n")


def emit(f, **kv):
    f.write(json.dumps(kv, separators=(",", ":")) + "\n")
    f.flush()


@contextmanager
def node(out, version, tier):
    out.mkdir()
    image = f"docker.elastic.co/elasticsearch/elasticsearch:{version}"
    host = os.environ.get("DOCKER_HOST") or docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    require(host.startswith("unix://"), "use a local Docker socket")
    require(not os.environ.get("DOCKER_CONTEXT") or
            docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}").startswith("unix://"),
            "remote Docker context")
    opts = ["--pull=never", "--cpus=1", "--memory=3g", "-p", "127.0.0.1::9200"]
    for item in ("discovery.type=single-node", "xpack.security.enabled=false", "xpack.ml.enabled=false",
                 "ingest.geoip.downloader.enabled=false", "ES_JAVA_OPTS=-Xms1g -Xmx1g",
                 f"xpack.license.self_generated.type={tier}"):
        opts.extend(["-e", item])
    cid = docker("run", "-d", *opts, image)
    require(re.fullmatch("[0-9a-f]{64}", cid), "unexpected container ID")
    try:
        addr = docker("port", cid, "9200/tcp")
        require(re.fullmatch(r"127\.0\.0\.1:\d+", addr), "not loopback")
        with requests.Session() as session:
            session.trust_env = False
            base = "http://" + addr
            info = {"start": now(), "version": version, "tier": tier, "image": image, "opts": opts,
                    "image_id": docker("inspect", "--format", "{{.Image}}", cid),
                    "docker_cpu": docker("inspect", "--format", "{{.HostConfig.NanoCpus}}", cid),
                    "docker_mem": docker("inspect", "--format", "{{.HostConfig.Memory}}", cid),
                    "client": [platform.system(), platform.release(), platform.machine(),
                               platform.python_version(), requests.__version__]}
            dump(out / "environment.json", info)

            @contextmanager
            def logger(filename):
                with gzip.open(out / (filename + ".jsonl.gz"), "xt", compresslevel=1, encoding="utf-8") as f:
                    def call(label, method, path, body=None, *, raw=None, allow=(), wait=600):
                        require(path.startswith("/") and not path.startswith("//"), path)
                        started = time.perf_counter_ns()
                        content = raw if raw is not None else json.dumps(body).encode() if body is not None else b""
                        mime = "application/x-ndjson" if raw is not None else "application/json"
                        response = session.request(method, base + path, headers={"Content-Type": mime}, data=content,
                                                   timeout=(5, wait), allow_redirects=False)
                        data = response.json() if response.content else {}
                        elapsed = time.perf_counter_ns() - started
                        emit(f, label=label, utc=now(), method=method, path=path, body=body, length=len(content),
                             sha256=sha(content), status=response.status_code, ns=elapsed,
                             warnings=response.raw.headers.getlist("Warning"), response=data)
                        require(response.status_code in (200, 201, *allow), (label, response.status_code))
                        if isinstance(data, dict) and "_shards" in data:
                            require(data["_shards"].get("failed") == 0 and not data.get("timed_out"), label)
                        return data
                    yield call

            with logger("node") as call:
                for _ in range(240):
                    try:
                        r = session.get(base + "/", timeout=(2, 4), allow_redirects=False)
                        if r.status_code == 200:
                            break
                    except requests.RequestException:
                        pass
                    time.sleep(1)
                else:
                    raise TimeoutError("node startup")
                root = call("root", "GET", "/?filter_path=version,cluster_uuid")
                require(root["version"]["number"] == version, root)
                for i in range(120):
                    result = call(f"license-{i}", "GET", "/_license?filter_path=license.type,license.status",
                                  allow=(404, 503))
                    if result.get("license") == {"type": tier, "status": "active"}:
                        break
                    time.sleep(1)
                else:
                    raise TimeoutError("license")
                result = call("cluster", "GET", "/_cluster/health?wait_for_status=yellow&timeout=120s")
                require(result["number_of_nodes"] == 1 and not result["timed_out"], result)
                call("identity", "GET", "/?filter_path=version,cluster_uuid")
                call("jvm", "GET", "/_nodes/_local/jvm,os?filter_path=nodes.*.jvm.version,"
                     "nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors,nodes.*.os.arch")
            yield logger
    finally:
        docker("rm", "-f", "-v", cid)
    dump(out / "removed.json", {"end": now(), "removed": True})


def settings(call, key, idx):
    call(key + "-settings", "GET", "/" + idx + "/_settings?include_defaults=true&flat_settings=true")
    call(key + "-mappings", "GET", "/" + idx + "/_mapping")


def backing(call, key, stream):
    obj = call(key + "-lookup", "GET", "/_data_stream/" + stream)
    ds, = obj["data_streams"]
    idx, = ds["indices"]
    require(ds["name"] == stream and idx["index_name"].startswith(".ds-" + stream + "-"), stream)
    return idx["index_name"]


def checks(call, tier):
    for cfg in FID:
        key = "plain-" + cfg
        extra = {} if cfg == "std" else CONFIG[cfg]
        call(key, "PUT", "/" + key, {"settings": {**SHARDS, **extra}, "mappings": {"properties": PROPS}})
        settings(call, key, key)
        call(key + "-write", "PUT", "/" + key + "/_doc/1", BASIC)
        call(key + "-get", "GET", "/" + key + "/_source/1")
    # No host field supplied on either template. Keep the direct create mapped.
    key = "direct-control"
    call(key, "PUT", "/" + key, {"settings": {**SHARDS, "index.mode": "logsdb"},
         "mappings": {"properties": {"host": {"properties": {"name": {"type": "keyword"}}}}}})
    settings(call, key, key)
    for stream in (False, True):
        key = "template-ds" if stream else "template-index"
        spec = {"index_patterns": [key], "priority": 500,
                "template": {"settings": {**SHARDS, "index.mode": "logsdb"}}}
        if stream:
            spec["data_stream"] = {}
        call(key + "-template", "PUT", "/_index_template/" + key, spec)
        call(key, "PUT", ("/_data_stream/" if stream else "/") + key)
        settings(call, key, backing(call, key, key) if stream else key)
    for i in range(90):
        result = call("built-in-" + str(i), "GET", "/_index_template/logs?filter_path=index_templates.name",
                      allow=(404,))
        if result.get("index_templates"):
            break
        time.sleep(1)
    else:
        raise TimeoutError("logs template")
    key = "logs-footprint-default"
    call(key, "PUT", "/_data_stream/" + key)
    settings(call, key, backing(call, key, key))
    if tier == "trial":
        for cfg, modes in FID.items():
            key = "fid-" + cfg
            spec = {"index_patterns": [key], "data_stream": {}, "priority": 500,
                    "template": {"settings": {**modes, "number_of_replicas": 0}, "mappings": MAPPING}}
            call(key + "-template", "PUT", "/_index_template/" + key, spec)
            call(key + "-write", "POST", "/" + key + "/_doc?refresh=true", DOC)
            settings(call, key, backing(call, key, key))
            call(key + "-search", "POST", "/" + key + "/_search", {"size": 1})


def console(call):
    # Same 9.6.0 console fixtures. Request typed ES|QL rows and unfiltered JSON.
    for mode in ("columnar", "standard"):
        key = "notes-96-" + mode + "-check"
        props = {"message": {"type": "text"}, "tag": {"type": "keyword", "ignore_above": 10},
                 "n": {"type": "long", "ignore_malformed": True}}
        setup = {"settings": {**SHARDS, "index.mode": mode}, "mappings": {"properties": props}}
        call(mode, "PUT", "/" + key, setup)
        call(mode + "-defaults", "GET", "/" + key + "/_mapping/field/message?include_defaults=true")
        call(mode + "-write", "POST", "/" + key + "/_doc?refresh=true",
             {"message": "a b c", "tag": "abcdefghijklmnopqrstuvwxyz", "n": "not-a-number"})
        call(mode + "-term", "POST", "/" + key + "/_search", {"query": {"term": {"tag": "abcdefghijklmnopqrstuvwxyz"}}})
        fields = " METADATA _ignored | KEEP n*, tag, _ignored" if mode == "standard" else " | KEEP n*, tag"
        call(mode + "-query", "POST", "/_query", {"query": "FROM " + key + fields})
        if mode == "columnar":
            call("hidden", "POST", "/_query", {"query": "FROM " + key + " | KEEP `n._on_failure`, n, tag"}, allow=(400,))
            call("fields", "POST", "/" + key + "/_search",
                 {"_source": False, "docvalue_fields": ["n._on_failure", "n"]})
            call("mapping", "GET", "/" + key + "/_mapping")
            call("original-auto", "POST", "/" + key + "/_doc?refresh=true", {"tag": "x" * 33000}, allow=(400,))
    key = "notes-96-columnar-idx"
    call("original-on-index", "PUT", "/" + key, {"settings": {**SHARDS, "index.mode": "columnar"},
         "mappings": {"properties": {"tag": {"type": "keyword", "index": True}}}})
    call("original-on", "POST", "/" + key + "/_doc?refresh=true", {"tag": "x" * 33000}, allow=(400,))
    call("original-count", "GET", "/" + key + "/_count")
    key = "notes-96-columnar-phrase"
    props = {"message": {"type": "text"}, "raw": {"type": "text", "index": False},
             "n": {"type": "long", "ignore_malformed": True}}
    call("phrase", "PUT", "/" + key, {"settings": {**SHARDS, "index.mode": "columnar"},
                                      "mappings": {"properties": props}})
    call("phrase-defaults", "GET", "/" + key + "/_mapping/field/message,raw?include_defaults=true")
    bulk = []
    for i, text in enumerate(("disk full on node a", "full disk on node b"), start=1):
        bulk.append({"index": {"_id": str(i)}})
        bulk.append({"message": text, "raw": text, **({"n": "not-a-number"} if i == 1 else {})})
    call("phrase-bulk", "POST", "/" + key + "/_bulk?refresh=true",
         raw=b"".join(json.dumps(item).encode() + b"\n" for item in bulk))
    call("phrase-get", "GET", "/" + key + "/_doc/1")
    for field in ("message", "raw"):
        call("phrase-" + field, "POST", "/" + key + "/_search", {"query": {"match_phrase": {field: "disk full"}}})
    call("raw-term", "POST", "/" + key + "/_search", {"query": {"term": {"raw": "disk"}}})
    call("phrase-query", "POST", "/_query", {"query": "FROM " + key +
                                             ' METADATA _id | WHERE MATCH_PHRASE(message, "disk full") | KEEP _id'})
    for flag, definition in BOUNDARIES.items():
        name = "bound-" + flag
        call(name, "PUT", "/" + name, {"settings": {**SHARDS, "index.mode": "columnar"},
             "mappings": {"properties": {"tag": definition}}})
        call(name + "-defaults", "GET", "/" + name + "/_mapping/field/tag?include_defaults=true")
        for length in SIZES:
            call(f"{name}-{length}", "POST", "/" + name + "/_doc?refresh=true",
                 {"tag": "x" * length}, allow=(400,))
        call(name + "-count", "GET", "/" + name + "/_count")



def matrix(call, first, ds, cfg, file):
    stream = f"sf-{cfg}-{ds}-r{first}"
    call("template", "PUT", "/_index_template/" + stream, template(ds, cfg, stream))
    call("stream", "PUT", "/_data_stream/" + stream)
    index = backing(call, "stream", stream)
    settings(call, "active", index)
    cpu = "/_nodes/_local/stats/process?filter_path=nodes.*.process.cpu.total_in_millis"
    call("start-cpu", "GET", cpu)
    t0 = time.perf_counter_ns()
    with file.open("rb") as f:
        for i in range(DATA[ds]["n"] // LIMIT):
            raw = b"".join(next(f) for _ in range(2 * LIMIT))
            result = call(f"bulk-{i}", "POST", "/" + stream +
                          "/_bulk?filter_path=errors,took,items.*.status,items.*.result,items.*.error,"
                          "items.*._index,items.*._shards.failed", raw=raw)
            require(result["errors"] is False and len(result["items"]) == LIMIT, (stream, i))
            require(all(item["create"]["status"] == 201 for item in result["items"]), (stream, i))
        require(not f.read(1), "unexpected trailing data")
    call("refresh", "POST", "/" + stream + "/_refresh")
    wall = time.perf_counter_ns() - t0
    call("end-cpu", "GET", cpu)
    for slot in ("before", "after"):
        if slot == "after":
            call("merge", "POST", "/" + index + "/_forcemerge?max_num_segments=1")
        call(slot + "-flush", "POST", "/" + stream + "/_flush")
        time.sleep(12)
        stats = call(slot, "GET", "/" + index + "/_stats/store,docs,segments")
        require(stats["_all"]["primaries"]["docs"]["count"] == DATA[ds]["n"], (stream, slot))
    call("disk", "POST", "/" + index + "/_disk_usage?run_expensive_tasks=true")
    for key, query in QUERIES.items():
        for i in range(18):
            call(f"{key}-{i}", "POST", "/" + stream + "/_search?request_cache=false", query)
    call("drop", "DELETE", "/_data_stream/" + stream)
    call("drop-template", "DELETE", "/_index_template/" + stream)
    return wall


def capture(args):
    src = sources()
    dest = args.dest
    require(not dest.exists() and dest.parent.is_dir(), "provide a fresh output directory")
    dest.mkdir()
    dump(dest / "start.json", {"version": args.version, "phase": args.phase, "run": args.run,
                              "sources": src, "start": now()})
    if args.phase == "checks":
        for tier in ("basic", "trial"):
            with node(dest / tier, args.version, tier) as logger:
                with logger("checks") as call:
                    checks(call, tier)
                if tier == "trial" and args.version == "9.6.0":
                    with logger("console") as call:
                        console(call)
    else:
        elapsed = {}
        with tempfile.TemporaryDirectory(prefix="sf-") as tmp:
            require(shutil.disk_usage(tmp).free >= 2 * (1024 ** 3), "reserve 2 GiB for synthetic input")
            with node(dest / "trial", args.version, "trial") as logger:
                prior = None
                for ds, cfg in order(args.run):
                    if prior != ds:
                        if prior:
                            file.unlink()
                        file = Path(tmp) / (ds + ".ndjson")
                        with file.open("xb") as f:
                            f.writelines(payload(ds))
                        prior = ds
                    print(now(), ds, cfg, flush=True)
                    key = ds + "-" + cfg
                    with logger(key) as call:
                        elapsed[key] = matrix(call, args.run, ds, cfg, file)
        dump(dest / "ingest-ns.json", elapsed)
    files = {str(p.relative_to(dest)): sha(p.read_bytes()) for p in dest.rglob("*") if p.is_file()}
    dump(dest / "complete.json", {"end": now(), "files": files})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=("checks", "matrix"))
    parser.add_argument("version", choices=VERSIONS)
    parser.add_argument("run", type=int, choices=(1, 2))
    parser.add_argument("dest", type=Path)
    capture(parser.parse_args())
