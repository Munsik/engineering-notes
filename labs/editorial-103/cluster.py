"""Two disposable, offline Docker nodes. No host ports, volumes or shared data."""
import hashlib
import json
import os
from pathlib import Path
import platform
import secrets
import subprocess
import sys
import time

from cases import exercise

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
PLUGIN = "analysis-nori-9.6.0.zip"


def docker(*args, **kwargs):
    return subprocess.check_output(["docker", *args], text=True, **kwargs).strip()


def once(out):
    password = secrets.token_hex(24)
    cid = docker("run", "-d", "--network", "none", "--cpus", "2", "--memory", "2700m",
                 "-e", "ELASTIC_PASSWORD", "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g",
                 "-e", "xpack.security.enabled=true", "-e", "xpack.security.http.ssl.enabled=false",
                 "-e", "xpack.license.self_generated.type=trial", "-e", "discovery.type=single-node",
                 "-e", "ingest.geoip.downloader.enabled=false", "-e", "node.name=review",
                 "--entrypoint", "bash", IMAGE, "-ec",
                 f"until test -e /tmp/ready; do sleep 1; done; "
                 f"bin/elasticsearch-plugin install -b file:///tmp/{PLUGIN} && "
                 "exec /usr/local/bin/docker-entrypoint.sh eswrapper",
                 env=dict(os.environ, ELASTIC_PASSWORD=password))
    try:
        docker("cp", PLUGIN, f"{cid}:/tmp/{PLUGIN}")
        docker("exec", cid, "touch", "/tmp/ready")
        for _ in range(120):
            if docker("inspect", "-f", "{{.State.Running}}", cid) != "true":
                raise RuntimeError("Container stopped. Inspect its startup configuration.")
            if docker("exec", cid, "sh", "-c",
                      "curl -s --max-time 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:9200 || true") == "401":
                break
            time.sleep(1)
        else:
            raise TimeoutError("startup")
        time.sleep(8)  # Allow local license initialization after HTTP starts.
        with out.open("x") as dest:
            audit = Path(__file__).with_name("capture.py").is_file()
            seq = 0

            def call(method, route, data=None, *, user=None, status=200, private=False):
                headers = ["-H", "es-security-runas-user:" + user] if user else []
                nonlocal seq
                seq += 1
                if audit:
                    headers.extend(["-H", f"X-Opaque-Id:review-{seq}"])
                secret = 'user = "elastic:' + password + '"\n'
                if route.startswith("_bulk?"):
                    payload = "".join(json.dumps(item) + "\n" for item in data)
                    secret += "data-binary = " + json.dumps(payload) + "\n"
                elif data is not None:
                    secret += "data = " + json.dumps(json.dumps(data, ensure_ascii=False),
                                                     ensure_ascii=False) + "\n"
                raw, code = docker("exec", "-i", cid, "curl", "-sS", "-K", "-", "--max-time", "90",
                                   "-H", "Content-Type: application/json", *headers, "-X", method,
                                   "-w", "\n%{http_code}", "http://127.0.0.1:9200/" + route,
                                   input=secret).rsplit("\n", 1)
                value = json.loads(raw)
                if private:
                    data = {"roles": data["roles"]}
                if route.startswith("_bulk?"):
                    payload = "".join(json.dumps(item) + "\n" for item in data)
                    data = {"lines": len(data), "sha256": hashlib.sha256(payload.encode()).hexdigest()}
                row = [method, route, data, user, int(code), value]
                line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                if password in line:
                    raise ValueError("Unexpected sensitive response")
                print(line, file=dest, flush=True)
                if int(code) != status:
                    raise RuntimeError(route, code, raw[:450])
                if "hits" in value:
                    assert not value["timed_out"] and not value["_shards"]["failed"]
                return value

            assert call("GET", "")["version"]["number"] == "9.6.0"
            assert call("GET", "_license?filter_path=license.type")["license"]["type"] == "trial"
            assert not call("GET", "_cluster/health?wait_for_status=yellow&timeout=30s")["timed_out"]
            exercise(call)
            if audit:
                from capture import collect
                collect(docker, cid, out)
    finally:
        docker("rm", "-fv", cid)


if __name__ == "__main__":
    if not __debug__:
        raise ValueError("Keep assertions enabled")
    dest = Path(sys.argv[1])
    dest.mkdir(exist_ok=False)
    print(platform.system(), platform.machine(), platform.python_version(),
          docker("image", "inspect", "-f", "{{.Id}}", IMAGE), flush=True)
    for i in (1, 2):
        once(dest / f"run{i}.ndjson")
        print("Verified", i, flush=True)
