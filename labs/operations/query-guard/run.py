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
            api("defaults", "GET", "_cluster/settings?include_defaults=true&filter_path=*.search.max_buckets,*.search.allow_expensive_queries,*.search.default_search_timeout")
            api("create", "PUT", "guard", {
                "settings": {"number_of_shards": 1, "number_of_replicas": 0},
                "mappings": {"properties": {
                    "name": {"type": "keyword", "fields": {
                        "pattern": {"type": "wildcard"},
                        "dv": {"type": "keyword", "index": False}}},
                    "stamp": {"type": "date"}}}})
            api("ready", "GET", "_cluster/health/guard?wait_for_status=green&timeout=30s")
            api("window", "GET", "guard/_settings?include_defaults=true&filter_path=*.defaults.index.max_result_window")
            for i, name in enumerate(["service-1", "api-1", "service-2"], 1):
                api(f"doc{i}", "PUT", f"guard/_doc/{i}?refresh=true", {"name": name, "stamp": 1764000000000})
            key = "search.allow_expensive_queries"
            for phase, value in (("default", True), ("limited", False), ("reset", None)):
                api(phase, "PUT", "_cluster/settings", {"persistent": {key: value}})
                for label, kind, field, term in [
                    ("exact", "term", "name", "service-1"),
                    ("docvalues", "term", "name.dv", "service-1"),
                    ("suffix", "wildcard", "name", "*-1"),
                    ("pattern", "wildcard", "name.pattern", "*-1")]:
                    api(phase+"_"+label, "POST", "guard/_search", {"query": {kind: {field: term}}})
                api(phase+"_terms", "POST", "guard/_search",
                    {"size": 0, "aggs": {"names": {"terms": {"field": "name", "size": 2}}}})
            api("limit", "PUT", "_cluster/settings", {"persistent": {"search.max_buckets": 2}})
            for size in [2, 3]:
                api("buckets"+str(size), "POST", "guard/_search",
                    {"size": 0, "aggs": {"names": {"terms": {"field": "name", "size": size}}}})
            source = {"size": 2, "sources": [{"name": {"terms": {"field": "name"}}}]}
            for n in range(3):
                result = api(f"page{n}", "POST", "guard/_search", {"size": 0, "aggs": {"names": {"composite": source}}})
                names = result["aggregations"]["names"]
                if not names["buckets"] or "after_key" not in names:
                    break
                source["after"] = names["after_key"]
            pit = api("open", "POST", "guard/_pit?keep_alive=1m")["id"]
            body = {"size": 1, "pit": {"id": pit, "keep_alive": "1m"}, "sort": [{"stamp": "asc"}]}
            for n in range(4):
                result = api(f"pit{n}", "POST", "_search", body)
                body["pit"]["id"] = result.get("pit_id", body["pit"]["id"])
                hits = result["hits"]["hits"]
                if not hits:
                    break
                body["search_after"] = hits[-1]["sort"]
                if n == 0:
                    short = api("short", "POST", "_search", {**body, "search_after": body["search_after"][:1]})
                    body["pit"]["id"] = short.get("pit_id", body["pit"]["id"])
            api("close", "DELETE", "_pit", {"id": body["pit"]["id"]})
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
