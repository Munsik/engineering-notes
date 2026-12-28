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
                  "--cpus", "2", "-e", "path.repo=/tmp/backups", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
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
            api("create", "PUT", "orders-test", {"settings": {"number_of_shards": 1, "number_of_replicas": 0}})
            def put(key, amount):
                api("write_"+key, "PUT", "orders-test/_doc/"+key+"?refresh=true", {"order": key, "amount": amount})

            def read(label, index):
                api(label, "GET", index+"/_search?filter_path=_shards,hits.total,hits.hits._id,hits.hits._source",
                    {"size": 10, "sort": ["amount"]})

            put("A", 10)
            put("B", 20)
            read("before", "orders-test")
            api("repo", "PUT", "_snapshot/backup-repo", {"type": "fs", "settings": {"location": "test"}})
            api("verify", "POST", "_snapshot/backup-repo/_verify")
            api("policy", "PUT", "_slm/policy/orders-test",
                {"schedule": "0 0 0 1 1 ? 2099", "name": "<orders-{now/d}>", "repository": "backup-repo",
                 "config": {"indices": ["orders-test"], "include_global_state": False}})
            name = api("execute", "POST", "_slm/policy/orders-test/_execute")["snapshot_name"]
            for i in range(60):
                result = api(f"wait_{i}", "GET", "_snapshot/backup-repo/"+name)
                if result.get("snapshots") and result["snapshots"][0]["state"] == "SUCCESS":
                    break
                time.sleep(1)
            else:
                raise TimeoutError("Snapshot incomplete")
            put("C", 30)
            api("delete_A", "DELETE", "orders-test/_doc/A?refresh=true")
            api("restore", "POST", "_snapshot/backup-repo/"+name+"/_restore?wait_for_completion=true",
                {"indices": "orders-test", "include_global_state": False, "rename_pattern": "(.+)",
                 "rename_replacement": "restored-$1"})
            api("ready", "GET", "_cluster/health/orders-test,restored-orders-test?wait_for_status=green&timeout=30s")
            read("live", "orders-test")
            read("restored", "restored-orders-test")
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
