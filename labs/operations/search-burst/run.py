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
                  "--cpus", "2", "-e", "thread_pool.search.size=1", "-e", "thread_pool.search.queue_size=4", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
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
                data = raw if "hot_threads" in route else json.loads(raw)
                print(json.dumps(dict(step=label, method=method, route=route, body=body, status=int(code), result=data),
                                 separators=(",", ":")), file=out, flush=True)
                print(label, code, str(data)[:115], flush=True)
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")
            api("create", "PUT", "load", {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                "mappings": {"properties": {"n": {"type": "long"}}}})
            payload = "".join('{"index":{}}\n{"n":%d}\n' % i for i in range(30000))
            bulk = docker("exec", "-i", node, "curl", "-fsS", "-H", "Content-Type: application/x-ndjson",
                          "--data-binary", "@-", "http://127.0.0.1:9200/load/_bulk?refresh=true&filter_path=errors",
                          input=payload.encode())
            if json.loads(bulk) != {"errors": False}:
                raise RuntimeError(bulk)
            api("count", "GET", "load/_count")
            checks = Path(__file__).resolve().parents[1] / "slow-cluster.console"
            for i, route in enumerate(line[4:] for line in checks.read_text().splitlines() if line.startswith("GET ")):
                api(f"inspect{i}", "GET", route)
            query = {
                "size": 0,
                "query": {"match_all": {}},
                "aggs": {
                    "hash": {
                        "sum": {
                            "script": {
                                "source": "long x=doc['n'].value; for(int j=0;j<200;j++){x=(x*31+j)%1000003;} return x;"
                            }
                        }
                    }
                },
            }
            route = "load/_search?request_cache=false"
            for i in range(5):
                api(f"warm{i}", "POST", route, query)
            metric = "_nodes/stats/thread_pool?filter_path=nodes.*.thread_pool.search"
            for phase in ("serial", "burst", "serial_again"):
                api(phase+"_start", "GET", metric)
                # One shell per batch, one loopback curl per request. Read by launch slot.
                script = r"""
set -eu
cat > /tmp/query.json
send_query() {
    curl -sS --max-time 45 -H 'Content-Type: application/json' --data-binary @/tmp/query.json \
         -w '\n%{http_code} %{time_total}\n' 'http://127.0.0.1:9200/load/_search?request_cache=false' > "/tmp/result-$1"
}
for i in {1..10}; do
    if [[ "$1" == burst ]]; then send_query "$i" & else send_query "$i"; fi
done
wait
for i in {1..10}; do cat "/tmp/result-$i"; done
"""
                lines = docker("exec", "-i", node, "bash", "-c", script, "_", phase,
                               input=json.dumps(query).encode()).splitlines()
                if len(lines) != 20:
                    raise ValueError(lines)
                for i in range(10):
                    code, elapsed = lines[i*2+1].split()
                    print(json.dumps(dict(step=f"{phase}_{i}", method="POST", route=route, body=query,
                                          status=int(code), seconds=float(elapsed), result=json.loads(lines[i*2])),
                                     separators=(",", ":")), file=out, flush=True)
                api(phase+"_end", "GET", metric)
            api("profile", "POST", route, dict(query, profile=True))
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
