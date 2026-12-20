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
                assert int(code) == 400 if label == "before-write" else 200 <= int(code) < 300, data
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")

            api("defaults", "GET", "_cluster/settings?include_defaults=true&filter_path=defaults.ingest.pipeline")
            stream = "orders-test"
            doc = {"@timestamp": "2026-12-01T00:00:00Z", "order": "demo"}
            pipe = "_ingest/pipeline/order-time"

            def set_value(label, value):
                api(label, "PUT", pipe, {"processors": [{"set": {"field": "elapsed", "value": value}}]})

            def mapping(kind):
                api(kind, "PUT", "_index_template/order-test", {
                    "index_patterns": ["orders-*"], "data_stream": {},
                    "template": {"settings": {"index.default_pipeline": "order-time",
                                              "index.number_of_replicas": 0},
                                 "mappings": {"properties": {"elapsed": {"type": kind}}}}})

            set_value("numeric", 35)
            mapping("long")
            api("seed", "PUT", stream + "/_create/seed?refresh=true", doc)
            mapping("keyword")
            api("next", "POST", "_index_template/_simulate_index/" + stream +
                "?filter_path=template.mappings.properties.elapsed")
            set_value("text", "35ms")
            for stage in ("before", "after"):
                if stage == "after":
                    api("roll", "POST", stream + "/_rollover")
                api(stage + "-mapping", "GET", stream + "/_mapping?filter_path=*.mappings.properties.elapsed")
                api(stage + "-pipeline", "POST", pipe + "/_simulate", {"docs": [{"_source": doc}]})
                api(stage + "-ingest", "POST", "_ingest/_simulate",
                    {"docs": [{"_index": stream, "_id": "retry", "_source": doc}]})
                api(stage + "-write", "PUT", stream + "/_create/retry?refresh=true", doc)
                api(stage + "-docs", "GET", stream + "/_search?filter_path=hits.hits._index,hits.hits._source,hits.hits._id")
            api("types", "GET", stream + "/_field_caps?fields=elapsed")
    finally:
        docker('rm', '-fv', node)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f'run{run}.jsonl')
