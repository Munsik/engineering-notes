"""Disposable Docker network. See README for the local replay order."""

import json
import platform
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

import requests

root = Path.cwd()
tmp = (
    root.parents[2] / ".notes-bench-runtime"
)  # sibling of the disposable repository copy
net = "enfv18"
es = "http://127.0.0.1:19600"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


def run(name, img, *opts, cmd=()):
    return docker(
        "run",
        "-d",
        "--name",
        net + name,
        "--network",
        net,
        "--network-alias",
        name,
        *opts,
        img,
        *cmd,
    )


def rm(*names):
    for name in names:
        if net + name in docker("ps", "-a", "--format", "{{.Names}}").splitlines():
            docker("rm", "-f", "-v", net + name)


def save(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def wait(fn, seconds=120):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        try:
            if x := fn():
                return x
        except requests.ConnectionError:
            pass
        time.sleep(0.4)
    raise TimeoutError(fn)


def api(path, body=None, method=None):
    r = requests.request(
        method or ("GET" if body is None else "POST"),
        es + "/" + path,
        auth=("elastic", pw),
        json=body,
        timeout=30,
    )
    if not r.ok:
        raise ValueError(path, r.status_code, r.text[:300])
    return r.json()


if __name__ == "__main__" and sys.argv[1] == "start":
    reserved = {
        net + x for x in ("agent", "canary", "control", "fs", "kb", "ls", "kafka", "es")
    }
    for cmd in [
        ("ps", "-a", "--format", "{{.Names}}"),
        ("volume", "ls", "-q"),
        ("network", "ls", "--format", "{{.Name}}"),
    ]:
        if (reserved | {net}).intersection(docker(*cmd).splitlines()):
            raise RuntimeError(
                "Reserved enfv18 name already exists. Use a clean Docker context."
            )
    tmp.mkdir(mode=0o700)
    docker("network", "create", net)
    pw = secrets.token_hex(20)
    (tmp / "pwd").write_text(pw)
    run(
        "es",
        "docker.elastic.co/elasticsearch/elasticsearch:9.6.0",
        "-p",
        "127.0.0.1:19600:9200",
        "-e",
        "ELASTIC_PASSWORD=" + pw,
        "-e",
        "xpack.security.enabled=true",
        "-e",
        "xpack.security.autoconfiguration.enabled=false",
        "-e",
        "xpack.security.http.ssl.enabled=false",
        "-e",
        "xpack.security.transport.ssl.enabled=false",
        "-e",
        "xpack.security.audit.enabled=true",
        "-e",
        "xpack.license.self_generated.type=trial",
        "-e",
        "discovery.type=single-node",
        "-e",
        "ingest.geoip.downloader.enabled=false",
        "-e",
        "ES_JAVA_OPTS=-Xms768m -Xmx768m -XX:ActiveProcessorCount=2",
    )
    wait(lambda: requests.get(es + "/", auth=("elastic", pw)).ok)
    info = api("")
    wait(lambda: requests.get(es + "/_license", auth=("elastic", pw)).ok)
    save(
        "environment.json",
        {
            "version": info["version"],
            "license": api("_license")["license"]["type"],
            "docker": docker(
                "info",
                "--format",
                "{{.ServerVersion}} {{.Architecture}} {{.NCPU}} {{.MemTotal}}",
            ),
            "python": platform.python_version(),
            "requests": requests.__version__,
            "macos": platform.mac_ver()[0],
            "images": [
                x
                for x in docker(
                    "images",
                    "--digests",
                    "--format",
                    "{{.Repository}}:{{.Tag}} {{.Digest}}",
                ).splitlines()
                if x.split()[0].startswith(("docker.elastic.co/", "apache/kafka:"))
            ],
        },
    )
    print("ready")
else:
    pw = (tmp / "pwd").read_text()
    if __name__ == "__main__" and sys.argv[1] == "stop":
        rm("agent", "canary", "control", "fs", "kb", "ls", "kafka", "es")
        for name in ("canary", "control"):
            if net + name in docker("volume", "ls", "-q").splitlines():
                docker("volume", "rm", net + name)
        docker("network", "rm", net)
        shutil.rmtree(tmp)
