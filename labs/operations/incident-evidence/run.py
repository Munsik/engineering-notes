"""Collect only synthetic data. Start two new offline nodes and remove just those containers."""
from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
OPS = HERE.parent
IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
URL = "http://127.0.0.1:9200"
SCRIPT = OPS / "offline-collect.sh"
CONSOLE = OPS / "incident-first-30min.console"


def docker(*args):
    return subprocess.check_output(["docker", *args], timeout=180)


def inputs():
    routes = re.findall(r'^  "([a-z_]+)\|([^"]+)"', SCRIPT.read_text(), re.M)
    requests = [line.split(" ", 1) for line in CONSOLE.read_text().splitlines()
                if line.strip() and not line.startswith("#")]
    assert len(routes) == 37 and len(requests) == 12 and all(m == "GET" for m, _ in requests)
    return routes, ["/" + path for _, path in requests]


def capture(dest):
    routes, commands = inputs()
    node = docker("run", "--pull=never", "--network", "none", "--memory", "2160m", "--cpus", "2",
                  "-d", "-e", "discovery.type=single-node", "-e", "node.name=only",
                  "-e", "network.host=127.0.0.1", "-e", "xpack.security.enabled=false",
                  "-e", "xpack.license.self_generated.type=basic", "-e", "ingest.geoip.downloader.enabled=false",
                  "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m", IMAGE).decode().strip()
    try:
        def shell(*args):
            return docker("exec", node, *args)

        def request(method, route, data=None):
            opts = ["-H", "Content-Type: application/json", "-d", json.dumps(data)] if data else []
            raw = shell("curl", "-sS", "--max-time", "60", "-w", "\n%{http_code}", "-X",
                        method, *opts, URL + route)
            body, code = raw.rsplit(b"\n", 1)
            return int(code), body

        for _ in range(120):
            if b'"basic"' in shell("sh", "-c", f'curl -fs {URL}/_license?filter_path=license.type || true'):
                break
            time.sleep(1)
        else:
            raise TimeoutError("Basic license")
        docker("cp", str(SCRIPT), node + ":/tmp/collect.sh")
        with dest.open("x") as out:
            def record(phase, source, route, code, raw, method="GET", data=None):
                row = dict(phase=phase, source=source, method=method, route=route, input=data,
                           status=code, size=len(raw), sha256=hashlib.sha256(raw).hexdigest())
                if source == "control" or route in ["/_cluster/allocation/explain", "/_cluster/health",
                                                     "/_cluster/settings?flat_settings=true"]:
                    row["response"] = json.loads(raw)
                print(json.dumps(row, separators=(",", ":")), file=out, flush=True)

            def control(route, data=None):
                method = "PUT" if data else "GET"
                code, body = request(method, route, data)
                record("setup", "control", route, code, body, method, data)
                assert code == 200, (route, code, body)
                return json.loads(body)

            control("/?filter_path=version.number,version.build_hash")
            control("/_license?filter_path=license.type")
            control("/evidence", {"settings": {"number_of_shards": 1, "number_of_replicas": 0}})
            assert control("/_cluster/health?wait_for_status=green&timeout=30s")["status"] == "green"
            for phase in ["green", "yellow"]:
                if phase == "yellow":
                    control("/evidence/_settings", {"index.number_of_replicas": 1})
                folder = "/tmp/" + phase
                shell("env", "ES_URL="+URL, "OUT="+folder, "bash", "/tmp/collect.sh")
                lines = shell("cat", folder+"/_status.txt").decode().splitlines()
                for (name, path), line in zip(routes, lines, strict=True):
                    label, code = line.split()
                    assert label == name
                    record(phase, "collector", path, int(code), shell("cat", folder+"/"+name+".txt"))
                for path in commands:
                    record(phase, "console", path, *request("GET", path))
                print(dest.name, phase, len(lines), len(commands), flush=True)
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for n in (1, 2):
        capture(root / f"run{n}.jsonl")
