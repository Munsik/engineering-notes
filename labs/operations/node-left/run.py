"""Observe a pause and a restart on two fresh, isolated Docker clusters."""
import json
from pathlib import Path
import subprocess
import sys
import time
import uuid

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"


def docker(*args, **opts):
    return subprocess.check_output(["docker", *args], timeout=120, **opts).decode().strip()


def capture(path):
    net = "notes-" + uuid.uuid4().hex[:12]
    nodes = []
    docker("network", "create", "--internal", net)
    try:
        for name, roles in [("lead", "master,data,ingest"), ("peer", "data,ingest")]:
            env = ["cluster.name="+net, "node.name="+name, "node.roles="+roles,
                   "discovery.seed_hosts=lead", "xpack.security.enabled=false",
                   "xpack.license.self_generated.type=basic", "xpack.ml.enabled=false",
                   "ingest.geoip.downloader.enabled=false", "node.store.allow_mmap=false",
                   "ES_JAVA_OPTS=-Xms512m -Xmx512m -XX:ActiveProcessorCount=2"]
            if name == "lead":
                env.append("cluster.initial_master_nodes=lead")
            nodes.append(docker("run", "--pull=never", "-d", "--network", net,
                                "--network-alias", name, "--memory", "1800m", "--cpus", "2",
                                *[v for setting in env for v in ("-e", setting)], IMAGE))
        node, peer = nodes
        for _ in range(120):
            if docker("exec", node, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true') == "200":
                break
            time.sleep(1)
        else:
            raise TimeoutError("startup")
        for _ in range(60):
            data = docker("exec", node, "curl", "-sS", "http://127.0.0.1:9200/_license?filter_path=license.type")
            if json.loads(data).get("license", {}).get("type") == "basic":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Basic license not confirmed")
        with path.open("x") as out:
            def record(label, **data):
                print(json.dumps(dict(step=label, **data), separators=(",", ":")), file=out, flush=True)

            def api(label, route, body=None, method="GET"):
                args = [] if body is None else ["-H", "Content-Type: application/json", "--data-binary", "@-"]
                reply = docker("exec", "-i", node, "curl", "-sS", "--max-time", "90", "-w", "\n%{http_code}", "-X",
                               method, *args, "http://127.0.0.1:9200/" + route,
                               input=json.dumps(body).encode() if body is not None else None)
                raw, code = reply.rsplit("\n", 1)
                data = json.loads(raw)
                record(label, method=method, route=route, body=body, status=int(code), result=data)
                print(label, code, str(data)[:115], flush=True)
                return data

            health = "_cluster/health?wait_for_nodes="
            def ready(label):
                r = api(label, health+"2&wait_for_status=green&timeout=75s")
                if r["timed_out"]:
                    raise TimeoutError(label)
                api(label+"_nodes", "_cat/nodes?format=json&h=name,node.role,master,uptime&s=name")
            ready("ready")
            api("version", "?filter_path=version.number")
            if api("license", "_license?filter_path=license.type").get("license", {}).get("type") != "basic":
                raise RuntimeError("Unexpected license")
            api("master", "_cat/master?format=json&h=node")
            api("report", "_health_report/master_is_stable?filter_path=indicators.master_is_stable.status")
            api("defaults", "_cluster/settings?include_defaults=true&filter_path=defaults.cluster.fault_detection,defaults.cluster.follower_lag,defaults.cluster.publish,defaults.cluster.no_master_block")
            for idx, ignore in [("reject", False), ("accept", True)]:
                api("create_"+idx, idx, {"settings": {"number_of_shards": 1, "number_of_replicas": 0,
                    "routing.allocation.require._name": "lead", "mapping.total_fields.limit": 1,
                    "mapping.total_fields.ignore_dynamic_beyond_limit": ignore},
                    "mappings": {"properties": {"seq": {"type": "long"}}}}, "PUT")
                api("write_"+idx, idx+"/_doc/1?refresh=true", {"seq": 1, "extra": 42}, "PUT")
                api("read_"+idx, idx+"/_search", {"query": {"match_all": {}}}, "POST")
                api("term_"+idx, idx+"/_search", {"query": {"term": {"extra": 42}}}, "POST")
            api("caps", "accept/_field_caps?fields=seq,extra&filter_path=fields.*.*.type")
            api("stats", "_cluster/stats?filter_path=indices.count,indices.shards.total,indices.mappings.total_field_count,indices.mappings.total_deduplicated_field_count")
            api("tasks", "_cat/pending_tasks?format=json")
            time.sleep(8)
            ready("before")
            for action, undo in [("pause", "unpause"), ("kill", "start")]:
                docker(action, peer)
                start = time.monotonic()
                try:
                    r = api(action, health+"1&timeout=70s")
                    record(action+"_time", seconds=round(time.monotonic()-start, 3),
                           state=docker("inspect", "--format", "{{.State.Status}}", peer))
                    if r["timed_out"]:
                        raise TimeoutError(action)
                finally:
                    docker(undo, peer)
                ready(action+"_return")
                time.sleep(3)
            for line in docker("logs", node, stderr=subprocess.STDOUT).splitlines():
                if any(x in line for x in ("node-left:", "node-join:", "elected-as-master")):
                    record("log", line=line)
                    print(line[:220], flush=True)
    finally:
        for container in reversed(nodes):
            subprocess.run(["docker", "rm", "-fv", container], check=False)
        docker("network", "rm", net)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
