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
    kb = None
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
        kb = docker("run", "--pull=never", "-d", "--network", "container:" + node,
                    "--cpus", "2", "--memory", "2600m", "-e", "SERVER_HOST=127.0.0.1",
                    "-e", "ELASTICSEARCH_HOSTS=http://127.0.0.1:9200",
                    "-e", "TELEMETRY_ENABLED=false", "-e", "XPACK_FLEET_AGENTS_ENABLED=false",
                    "docker.elastic.co/kibana/kibana:9.6.0")
        base = "http://127.0.0.1:5601/api/"
        for _ in range(150):
            if docker("exec", node, "sh", "-c", 'curl -so /dev/null -w "%{http_code}" ' + base + 'status || true') == "200":
                break
            time.sleep(1)
        else:
            raise TimeoutError("Kibana startup")
        version = json.loads(docker("exec", kb, "cat", "/usr/share/kibana/package.json"))["version"]
        with path.open("x") as out:
            def record(**row):
                print(json.dumps(row, separators=(",", ":")), file=out, flush=True)
                print(row["step"], row.get("status"), flush=True)

            record(step="versions", kibana=version,
                   elasticsearch=json.loads(docker("exec", node, "curl", "-sS",
                       "http://127.0.0.1:9200/"))["version"]["number"], license=json.loads(license_data))

            def api(label, method, route, body=None, port=5601):
                args = ["-H", "kbn-xsrf: experiment", "-X", method]
                data = None
                if body is not None:
                    data = json.dumps(body).encode()
                    args += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
                raw = docker("exec", "-i", node, "curl", "-sS", "--max-time", "60",
                             "-w", "\n%{http_code}", *args, f"http://127.0.0.1:{port}" + route, input=data)
                result, code = raw.rsplit("\n", 1)
                record(step=label, method=method, route=route, port=port, body=body,
                       status=int(code), result=json.loads(result))
                if code not in ("200", "201"):
                    raise RuntimeError(label, result[:300])
                return json.loads(result)

            day = "2026-12-01T"
            window = {"from": day+"10:00:00Z", "to": day+"11:00:00Z"}
            api("event", "PUT", "/orders/_doc/receipt?refresh=true", {"timestamp": day+"10:30:00Z"}, 9200)
            route = "/api/dashboards/order-check"
            example = Path(__file__).resolve().parent.parent / "dashboards-as-code/dashboards/web-logs-overview.json"
            panel = json.loads(example.read_text())["panels"][0]
            panel["config"]["data_source"].update(name="orders", index_pattern="orders")
            panel["config"]["metrics"] = [{"type": "primary", "operation": "count", "label": "Orders"}]
            spec = {"title": "Orders", "panels": [panel]}
            for label, definition in [("saved", dict(spec, time_range=window)),
                                      ("omitted", spec), ("restored", dict(spec, time_range=window))]:
                api(label, "PUT", route, definition)
                api(label+"-get", "GET", route)
                api(label+"-export", "POST", "/api/saved_objects/_export",
                    {"objects": [{"type": "dashboard", "id": "order-check"}], "excludeExportDetails": True})
            for name, start, end in [("inside", window["from"], window["to"]),
                                     ("outside", window["to"], day+"12:00:00Z")]:
                api(name, "POST", "/orders/_search",
                    {"query": {"range": {"timestamp": {"gte": start, "lt": end}}}}, 9200)
    finally:
        if kb:
            docker("rm", "-fv", kb)
        docker("rm", "-fv", node)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f"run{run}.jsonl")
