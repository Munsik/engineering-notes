"""Synthetic tier checks only. One fresh local container per invocation."""
import argparse
import datetime
import hashlib
import http.client
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import time

BASE = Path(__file__).resolve().parent
PREF = "index.routing.allocation.include._tier_preference"
EXCL = "index.routing.allocation.exclude._name"
SHARDS = {"index.number_of_shards": 1, "index.number_of_replicas": 0}
MAPPING = {"properties": {"@timestamp": {"type": "date"}, "entry": {"type": "keyword"}}}
TARGETS = "tier151-hot,tier151-full,tier151-part"
FROZEN = "tier151-part"
REGULAR = "tier151-restored"
STREAM = "tier151-ilm"
REPO = "/_snapshot/tier151"
SNAP = REPO + "/ledger"
NODE = "tier151"
REL = ["capture.py", "verify.py", "input.json", "PLAN.md", "PLAN.ko.md"]


def require(ok, note):
    if not ok:
        raise RuntimeError(note)


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=180).strip()


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def record(f, **entry):
    print(json.dumps(dict(utc=stamp(), **entry), separators=(",", ":")), file=f, flush=True)


def run(f, version):
    image = "docker.elastic.co/elasticsearch/elasticsearch:" + version
    context = docker("context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    require(context.startswith("unix:///") and
            (os.environ.get("DOCKER_HOST") or context).startswith("unix:///"), "local socket required")
    args = ["--pull=never", "--memory=3g", "--cpus=1", "-p", "127.0.0.1::9200"]
    for env in ("node.name=" + NODE, "discovery.type=single-node", "xpack.security.enabled=false",
                "xpack.ml.enabled=false", "ingest.geoip.downloader.enabled=false",
                "xpack.license.self_generated.type=trial", "ES_JAVA_OPTS=-Xms1g -Xmx1g",
                "path.repo=/tmp/tier151-repo", "xpack.searchable.snapshot.shared_cache.size=1gb"):
        args.extend(["-e", env])
    fingerprint = {p: hashlib.sha256((BASE / p).read_bytes()).hexdigest() for p in REL}
    docs = json.loads((BASE / "input.json").read_text("utf-8"))
    cid = docker("run", "-d", *args, image)
    require(re.fullmatch("[0-9a-f]{64}", cid), "unexpected container ID")
    try:
        address = docker("port", cid, "9200/tcp")
        require(re.fullmatch(r"127\.0\.0\.1:\d+", address), "not loopback")
        port = int(address.split(":")[1])
        record(f, label="environment", version=version, files=fingerprint,
               image=image, args=args, client=[platform.system(), platform.machine(), platform.python_version()],
               image_id=docker("inspect", "--format", "{{.Image}}", cid),
               cpu=docker("inspect", "--format", "{{.HostConfig.NanoCpus}}", cid),
               memory=docker("inspect", "--format", "{{.HostConfig.Memory}}", cid))

        def call(label, method, path, body=None, *, observe=False):
            content = json.dumps(body, separators=(",", ":")).encode() if body is not None else None
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=120)
            start = time.monotonic_ns()
            args = dict(label=label, method=method, path=path, body=body, start_ns=start)
            try:
                conn.request(method, path, body=content, headers={"Content-Type": "application/json"})
                reply = conn.getresponse()
                raw = reply.read()
                end = time.monotonic_ns()
                try:
                    result = json.loads(raw)
                except ValueError:
                    result = {"non_json": raw.decode("utf-8", "replace")}
                record(f, **args, end_ns=end, status=reply.status, warnings=reply.headers.get_all("Warning", []),
                       response=result)
            except (OSError, http.client.HTTPException) as e:
                record(f, **args, end_ns=time.monotonic_ns(), transport=type(e).__name__)
                raise
            finally:
                conn.close()
            if not observe:
                require(reply.status in (200, 201) and "non_json" not in result, (label, reply.status))
            return result

        deadline = time.monotonic() + 240
        while time.monotonic() < deadline:
            try:
                info = call("probe", "GET", "/", observe=True)
                if info.get("cluster_uuid") not in (None, "_na_"):
                    break
            except (OSError, http.client.HTTPException):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("startup")
        require(info["version"]["number"] == version and info["name"] == NODE, "unexpected node")
        call("ready", "GET", "/_cluster/health?wait_for_status=yellow&timeout=60s")
        for _ in range(60):
            data = call("license", "GET", "/_license?filter_path=license.type,license.status", observe=True)
            if data.get("license") == {"type": "trial", "status": "active"}:
                break
            time.sleep(1)
        else:
            raise TimeoutError("trial unavailable")
        call("nodes", "GET", "/_nodes?filter_path=nodes.*.name,nodes.*.version,nodes.*.roles,"
             "nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.jvm.version,nodes.*.os.allocated_processors,"
             "nodes.*.settings.xpack.searchable.snapshot.shared_cache.size")
        call("repository", "PUT", REPO, {"type": "fs", "settings": {"location": "snapshots"}})
        exercise(call, docs)
        lifecycle(call, docs[STREAM])
        call("end", "GET", "/")
    finally:
        docker("rm", "-f", "-v", cid)
        record(f, label="removed")


def green(call, name, prefix="green."):
    result = call(prefix + name, "GET", "/_cluster/health/" + name + "?wait_for_status=green&timeout=90s")
    require(result.get("status") == "green" and result.get("timed_out") is False, name)


def index_docs(call, name, items):
    for key, doc in items.items():
        call("create." + key, "PUT", f"/{name}/_create/{key}?refresh=true", doc)


def searches(call, phase):
    exclude = {"bool": {"must_not": {"terms": {"_tier": ["data_frozen"]}}}}
    for tag, allow, filtered in (("open", "true", False), ("strict", "false", False),
                                 ("exclude", "true", True)):
        dsl = {"size": 20, "track_total_hits": True}
        esql = {"query": f"FROM {TARGETS} METADATA _index, _id | KEEP _index, _id, entry | LIMIT 20"}
        if filtered:
            dsl["query"] = esql["filter"] = exclude
        call(phase + ".dsl." + tag, "POST",
             f"/{TARGETS}/_search?request_cache=false&allow_partial_search_results={allow}",
             dsl, observe=True)
        call(phase + ".esql." + tag, "POST", "/_query?allow_partial_results=" + allow, esql, observe=True)


def compare(call, phase):
    states = "/_cat/shards/" + TARGETS + "?format=json&h=index,shard,prirep,state,node,unassigned.reason"
    call(phase + ".settings", "GET", "/" + TARGETS + "/_settings?flat_settings=true")
    call(phase + ".before", "GET", states)
    searches(call, phase)
    call(phase + ".after", "GET", states)


def exercise(call, docs):
    for src in ("tier151-hot", "tier151-csrc", "tier151-fsrc"):
        call("make." + src, "PUT", "/" + src, {"settings": {**SHARDS, PREF: "data_hot"}, "mappings": MAPPING})
        index_docs(call, src, docs[src])
        if src != "tier151-hot":
            call("merge." + src, "POST", f"/{src}/_forcemerge?max_num_segments=1")
            call("block." + src, "PUT", f"/{src}/_settings", {"index.blocks.write": True})
    call("snapshot", "PUT", SNAP + "?wait_for_completion=true",
         {"indices": "tier151-csrc,tier151-fsrc", "include_global_state": False})
    for src, dest, mode in (("tier151-csrc", "tier151-full", "full_copy"),
                            ("tier151-fsrc", "tier151-control", "full_copy"),
                            ("tier151-fsrc", FROZEN, "shared_cache")):
        call("mount." + dest, "POST", SNAP + "/_mount?wait_for_completion=true&storage=" + mode,
             {"index": src, "renamed_index": dest, "index_settings": {"index.number_of_replicas": 0}})
        green(call, dest, "ready.")
    triple = "tier151-fsrc,tier151-control,tier151-part"
    call("same.settings", "GET", "/" + triple + "/_settings?flat_settings=true")
    call("same.store", "GET", "/" + triple + "/_stats/docs,store?level=indices")
    call("cache.start", "GET", "/_searchable_snapshots/cache/stats")
    call("same.docs", "POST", "/" + triple + "/_search?allow_partial_search_results=false",
         {"size": 20, "track_total_hits": True})
    compare(call, "normal")
    call("exclude", "PUT", "/" + FROZEN + "/_settings", {EXCL: NODE})
    call("close", "POST", "/" + FROZEN + "/_close")
    call("open", "POST", "/" + FROZEN + "/_open?wait_for_active_shards=0")
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        health = call("unassigned", "GET", "/_cluster/health/" + FROZEN)
        if health["unassigned_shards"] == 1 and health["status"] == "red":
            break
        time.sleep(1)
    else:
        raise TimeoutError("unassigned")
    call("explain", "POST", "/_cluster/allocation/explain", {"index": FROZEN, "shard": 0, "primary": True})
    compare(call, "missing")
    compare(call, "retry")
    call("clear", "PUT", "/" + FROZEN + "/_settings", {EXCL: None})
    green(call, FROZEN)
    compare(call, "recovered")
    call("cache.end", "GET", "/_searchable_snapshots/cache/stats")
    st = call("origin", "GET", "/" + FROZEN + "/_settings?flat_settings=true")[FROZEN]["settings"]
    origin = tuple(st["index.store.snapshot." + key] for key in ("repository_name", "snapshot_name", "index_name"))
    require(origin == ("tier151", "ledger", "tier151-fsrc"), "snapshot mismatch")
    call("restore", "POST", SNAP + "/_restore?wait_for_completion=true", {
        "indices": origin[2], "include_global_state": False, "include_aliases": False,
        "rename_pattern": "(.+)", "rename_replacement": REGULAR,
        "index_settings": {PREF: "data_hot", "index.number_of_replicas": 0},
        "ignore_index_settings": ["index.lifecycle.name"]})
    green(call, REGULAR)
    call("restored.settings", "GET", "/" + REGULAR + "/_settings?flat_settings=true")
    lookup = "/" + REGULAR + "," + FROZEN + "/_search?allow_partial_search_results=false"
    call("restored.docs", "POST", lookup, {"size": 20, "track_total_hits": True})
    probe = {"@timestamp": "2026-11-03T00:00:00Z", "entry": "r1"}
    call("blocked.write", "PUT", "/" + REGULAR + "/_create/r1?refresh=true", probe, observe=True)
    call("blocked.docs", "POST", lookup, {"size": 20, "track_total_hits": True})
    call("unblock", "PUT", "/" + REGULAR + "/_settings", {"index.blocks.write": None})
    call("unblocked.settings", "GET", "/" + REGULAR + "/_settings?flat_settings=true")
    call("create.r1", "PUT", "/" + REGULAR + "/_create/r1?refresh=true", probe, observe=True)
    call("restored.write", "POST", lookup, {"size": 20, "track_total_hits": True})


def lifecycle(call, items):
    call("interval", "PUT", "/_cluster/settings", {"persistent": {"indices.lifecycle.poll_interval": "5s"}})
    call("policy", "PUT", "/_ilm/policy/" + STREAM, {"policy": {"phases": {
        "hot": {"actions": {"rollover": {"max_docs": 2}}},
        "frozen": {"min_age": "20s", "actions": {"searchable_snapshot": {"snapshot_repository": "tier151"}}}}}})
    call("template", "PUT", "/_index_template/" + STREAM, {"index_patterns": [STREAM + "*"],
         "priority": 500, "data_stream": {}, "template": {"mappings": MAPPING,
         "settings": {**SHARDS, "index.lifecycle.name": STREAM}}})
    call("stream", "PUT", "/_data_stream/" + STREAM)
    index_docs(call, STREAM, items)
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        result = call("steps", "GET", "/" + STREAM + "/_ilm/explain?expand_wildcards=all")["indices"]
        ds = call("backing", "GET", "/_data_stream/" + STREAM)["data_streams"][0]["indices"]
        require(all(v.get("step") != "ERROR" for v in result.values()), "ILM error")
        if len(ds) == 2 and ds[0]["index_name"].startswith("partial-"):
            st = result.get(ds[0]["index_name"], {})
            if st.get("phase") == "frozen" and st.get("step") == "complete":
                break
        time.sleep(2)
    else:
        raise TimeoutError("ILM")
    call("ilm.settings", "GET", "/" + ds[0]["index_name"] + "/_settings?flat_settings=true")
    call("ilm.docs", "POST", "/" + STREAM + "/_search?allow_partial_search_results=false",
         {"size": 20, "track_total_hits": True})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("version", choices=["9.5.5", "9.6.0"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as out:
        run(out, args.version)
