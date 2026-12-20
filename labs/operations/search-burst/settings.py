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
            settings = "_cluster/settings?include_defaults=true&filter_path=*.elasticsearch.querylog,*.search.task_watchdog"
            slow = "load/_settings?include_defaults=true&filter_path=*.settings.index.search.slowlog,*.defaults.index.search.slowlog"
            query = {"query": {"term": {"n": 3}}}
            api("write", "PUT", "load/_doc/1?refresh=true", {"n": 3})
            for phase, value in [("initial", None), ("enabled", True), ("cleared", None)]:
                if phase != "initial":
                    api(phase+"_slow", "PUT", "load/_settings", {"index.search.slowlog.threshold.query.warn": "5s" if value else None})
                    for key, changes in [
                        ("querylog", {"elasticsearch.querylog.enabled": value, "elasticsearch.querylog.threshold": "2s" if value else None}),
                        ("watchdog", {"search.task_watchdog.enabled": value}),
                    ]:
                        api(phase+"_"+key, "PUT", "_cluster/settings", {"persistent": changes})
                api(phase+"_cluster", "GET", settings)
                api(phase+"_index", "GET", slow)
                api(phase+"_search", "POST", "load/_search?request_cache=false", query)
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
