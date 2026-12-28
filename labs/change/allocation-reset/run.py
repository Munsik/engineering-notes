"""Two disposable Docker clusters. No host ports or external routes."""
from pathlib import Path
import json
import subprocess
import sys
import time

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
KEY = "cluster.routing.allocation.enable"


def docker(*args):
    return subprocess.check_output(["docker", *args], timeout=120, text=True).strip()


def trial(log):
    nodes = []
    try:
        for i, name in enumerate(("n0", "n1", "n2")):
            opts = ["cluster.name=allocation-test", "node.name=" + name,
                    "network.host=127.0.0.1", f"http.port={9200+i}", f"transport.port={9300+i}",
                    "discovery.seed_hosts=127.0.0.1:9300,127.0.0.1:9301,127.0.0.1:9302",
                    KEY+"=primaries",
                    "node.roles=" + ("master" if name == "n0" else "master,data,ingest"),
                    "ES_JAVA_OPTS=-Xms512m -Xmx512m -XX:ActiveProcessorCount=2",
                    "xpack.security.enabled=false", "xpack.ml.enabled=false",
                    "xpack.license.self_generated.type=basic", "ingest.geoip.downloader.enabled=false"]
            if name != "n2":
                opts.append("cluster.initial_master_nodes=n0,n1,n2")
            nodes.append(docker("run", "-d", "--pull=never", "--network", "none" if i == 0 else "container:"+nodes[0],
                                "--memory", "1650m", "--cpus", "2",
                                *(a for item in opts for a in ("-e", item)), IMAGE))
        def req(step, method, path, body=None):
            args = [] if body is None else ["-H", "Content-Type: application/json", "-d", json.dumps(body)]
            result = docker("exec", nodes[1], "curl", "-sS", "--max-time", "85", "-X", method,
                            "-w", "\n%{http_code}", *args, "http://127.0.0.1:9201/"+path)
            data, status = result.rsplit("\n", 1)
            response = json.loads(data)
            print(json.dumps(dict(step=step, method=method, path=path, body=body,
                                  status=int(status), response=response), separators=(",", ":")), file=log, flush=True)
            print(step, status, flush=True)
            if int(status) >= 300 or response.get("timed_out"):
                raise RuntimeError(step, data[:300])
            return response

        for _ in range(130):
            if docker("exec", nodes[1], "sh", "-c",
                      'curl -so /dev/null -w "%{http_code}" http://127.0.0.1:9201/_cluster/health || true') == "200":
                break
            time.sleep(1)
        else:
            print(docker("logs", "--tail", "5", nodes[1])[-600:])
            raise TimeoutError("Cluster did not form")
        req("version", "GET", "?filter_path=version.number")
        req("ready", "GET", "_cluster/health?wait_for_nodes=3&timeout=60s")
        for _ in range(60):
            result = docker("exec", nodes[1], "curl", "-sS",
                            "http://127.0.0.1:9201/_license?filter_path=license.type")
            if json.loads(result).get("license", {}).get("type") == "basic":
                break
            time.sleep(1)
        else:
            raise TimeoutError("No Basic license")
        req("license", "GET", "_license?filter_path=license.type")
        req("voters", "GET", "_cluster/state?filter_path=metadata.cluster_coordination.last_committed_config,nodes.*.name")
        def change(label, value):
            req(label, "PUT", "_cluster/settings", {"persistent": {KEY: value}})
        def state(label, count, color):
            req(label+"-settings", "GET", "_cluster/settings?include_defaults=true&filter_path=*.cluster.routing.allocation.enable")
            req(label+"-health", "GET", f"_cluster/health/orders?wait_for_nodes={count}&wait_for_status={color}&wait_for_no_relocating_shards=true&timeout=65s")
            req(label+"-count", "GET", "orders/_count")

        change("baseline", "all")
        req("index", "PUT", "orders", {"settings": {"number_of_shards": 1, "number_of_replicas": 1, "index.unassigned.node_left.delayed_timeout": "0"}})
        req("event", "PUT", "orders/_doc/order1?refresh=true", {"value": 10})
        state("before", 3, "green")
        change("restrict", "primaries")
        docker("stop", "-t", "60", nodes[2])
        state("down", 2, "yellow")
        docker("start", nodes[2])
        state("back", 3, "yellow")
        change("clear", None)
        state("cleared", 3, "yellow")
        req("reason", "POST", "_cluster/allocation/explain", {"index":"orders", "shard":0, "primary":False})
        change("restore", "all")
        state("final", 3, "green")
    except Exception:
        for node in nodes:
            print(docker("inspect", "--format", "{{.State.Status}} {{.State.OOMKilled}}", node))
            print(docker("logs", "--tail", "8", node)[-2600:])
        raise
    finally:
        for node in reversed(nodes):
            docker("rm", "-fv", node)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir()
    for n in (1, 2):
        with (folder/f"run{n}.jsonl").open("x") as log:
            trial(log)
