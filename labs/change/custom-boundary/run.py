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
                assert 200 <= int(code) < 300, data
                return data

            api("version", "GET", "?filter_path=version.number")
            api("license", "GET", "_license?filter_path=license.type")

            component = "_component_template/logs@settings"
            for _ in range(60):
                reply = docker("exec", node, "curl", "-s", "http://127.0.0.1:9200/" + component)
                if json.loads(reply).get("component_templates"):
                    break
                time.sleep(1)
            else:
                raise TimeoutError("Built-in template missing")

            def current(label):
                item = api(label, "GET", component)["component_templates"][0]["component_template"]
                return {k: item[k] for k in ("template", "_meta", "version")}

            original = current("baseline")
            assert original["_meta"]["managed"] and original["version"]
            modified = json.loads(json.dumps(original))
            modified["template"]["settings"]["index"]["refresh_interval"] = "37s"
            assert modified != original
            api("change", "PUT", component, modified)
            assert current("read-change") == modified
            api("restore", "PUT", component, original)
            assert current("read-restored") == original

            hook = "logs-demo.access@custom"
            transform = {"processors": [{"set": {"field": "reviewed", "value": True}}]}
            api("hook", "PUT", "_ingest/pipeline/" + hook, transform)
            caller = "_ingest/pipeline/demo-entry"
            base = {"set": {"field": "parsed", "value": True}}
            invoke = {"pipeline": {"name": hook}}
            sample = {"docs": [{"_source": {"message": "sample"}}]}
            for label, processors in (("connected", [base, invoke]), ("removed", [base]), ("reconnected", [base, invoke])):
                api(label, "PUT", caller, {"processors": processors})
                api(label + "-hook", "GET", "_ingest/pipeline/" + hook)
                api(label + "-output", "POST", caller + "/_simulate", sample)
    finally:
        docker('rm', '-fv', node)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(folder / f'run{run}.jsonl')
