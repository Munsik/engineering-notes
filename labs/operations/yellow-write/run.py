"""Run two isolated, disposable 9.6.0 trials. No external cluster endpoint."""
import json
from pathlib import Path
import subprocess
import sys
import time

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"



def docker(*args, **opts):
    return subprocess.check_output(["docker", *args], timeout=120, **opts).decode().strip()


def capture(path):
    node = docker("run", "--pull=never", "-d", "--network", "none", "--memory", "2160m",
                  "--cpus", "2", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
                  "-e", "discovery.type=single-node", "-e", "node.name=only",
                  "-e", "network.host=127.0.0.1", "-e", "xpack.security.enabled=false",
                  "-e", "xpack.license.self_generated.type=basic",
                  "-e", "ingest.geoip.downloader.enabled=false", IMAGE)
    try:
        for _ in range(120):
            if docker("exec", node, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9200 || true') == "200":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Elasticsearch startup")
        for _ in range(60):
            license_data = docker("exec", node, "curl", "-sS", "http://127.0.0.1:9200/_license?filter_path=license.type")
            if json.loads(license_data).get("license", {}).get("type") == "basic":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Basic license not confirmed")
        with path.open("x") as out:
            def api(label, method, route, body=None):
                args = [] if body is None else ["-H", "Content-Type: application/json", "--data-binary", "@-"]
                reply = docker("exec", "-i", node, "curl", "-sS", "--max-time", "60", "-w", "\n%{http_code}", "-X",
                               method, *args, "http://127.0.0.1:9200/" + route,
                               input=json.dumps(body).encode() if body is not None else None)
                raw, code = reply.rsplit("\n", 1)
                data = json.loads(raw)
                print(json.dumps(dict(step=label, method=method, route=route, body=body, status=int(code), result=data),
                                 separators=(",", ":")), file=out, flush=True)
                print(label, code, str(data)[:115], flush=True)
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")
            api("create", "PUT", "probe-yellow", {"settings": {"number_of_shards": 1, "number_of_replicas": 0}})
            api("ready", "GET", "_cluster/health?wait_for_status=green&timeout=30s")
            api("no_target", "GET", "_cluster/allocation/explain")
            api("defaults", "GET", "probe-yellow/_settings?include_defaults=true&filter_path=*.defaults.index.allocation.max_retries,*.defaults.index.unassigned.node_left.delayed_timeout,*.defaults.index.write.wait_for_active_shards")
            api("replica", "PUT", "probe-yellow/_settings", {"index.number_of_replicas": 1})
            def check(label):
                api(label, "GET", "_cluster/health/probe-yellow")
            check("yellow")
            api("report", "GET", "_health_report/shards_availability?filter_path=indicators.shards_availability.status,indicators.shards_availability.symptom")
            api("shards", "GET", "_cat/shards/probe-yellow?format=json&h=index,shard,prirep,state,unassigned.reason")
            api("explain", "GET", "_cluster/allocation/explain?filter_path=index,primary,shard,current_state,can_allocate,node_allocation_decisions.deciders",
                {"index": "probe-yellow", "shard": 0, "primary": False})
            for copies in ("all", "1"):
                api("write_"+copies, "PUT", "probe-yellow/_doc/1?refresh=true&timeout=2s&wait_for_active_shards="+copies, {"n": 1})
                api("count_"+copies, "GET", "probe-yellow/_count")
            check("after")
            api("reset", "PUT", "probe-yellow/_settings", {"index.number_of_replicas": 0})
            check("green")
            api("final", "GET", "probe-yellow/_count")
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
