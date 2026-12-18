import json
import platform
import subprocess
import sys
import time
from pathlib import Path

import requests

net = "notesops18"
image = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"
url = "http://127.0.0.1:19281/"
clock = time.monotonic


def d(*args):
    return subprocess.check_output(["docker", *args], text=True).strip()


def compact(data):
    import re

    # Keep per-request arrays on one line while preserving structured snapshots.
    raw = json.dumps(data, ensure_ascii=False, indent=2)
    return re.sub(
        r"\[\n([^\[\]{}]+)\n *\]",
        lambda m: json.dumps(json.loads(m[0]), ensure_ascii=False),
        raw,
    )


def save(name, data):
    Path("results/" + name + ".json").write_text(compact(data) + "\n")


def call(path, body=None, method=None):
    r = requests.request(
        method or ("POST" if body else "GET"), url + path, json=body, timeout=45
    )
    if not r.ok:
        raise RuntimeError(path, r.status_code, r.text[:400])
    return r.json()


def wait(fn, limit=120, interval=0.5):
    end = clock() + limit
    while clock() < end:
        try:
            if r := fn():
                return r
        except requests.ConnectionError:
            pass
        time.sleep(interval)
    raise TimeoutError(str(fn))


def health():
    return call(
        "_cluster/health?filter_path=status,number_of_nodes,unassigned_shards,relocating_shards,initializing_shards"
    )


def verify_lab():
    if (
        call("")["cluster_name"] != net
        or d("inspect", "--format", '{{index .Config.Labels "lab"}}', net + "n1") != net
    ):
        raise RuntimeError("Expected the private notesops18 cluster")


def ready():
    a = health()
    return (
        a["number_of_nodes"] == 3
        and a["status"] == "green"
        and not a["relocating_shards"]
    )


def start():
    if any(
        x.startswith(net)
        for x in (
            d("ps", "-a", "--format", "{{.Names}}")
            + "\n"
            + d("network", "ls", "--format", "{{.Name}}")
        ).splitlines()
    ):
        raise RuntimeError("name occupied")
    d("network", "create", net)
    for name in ["n1", "n2", "n3"]:
        opts = [
            "cluster.name=" + net,
            "node.name=" + name,
            "node.roles=" + ("data,ingest" if name == "n3" else "master,data,ingest"),
            "discovery.seed_hosts=n1,n2",
            "cluster.initial_master_nodes=n1,n2",
            "xpack.security.enabled=false",
            "node.store.allow_mmap=false",
            "xpack.ml.enabled=false",
            "ingest.geoip.downloader.enabled=false",
            "cluster.info.update.interval=10s",
            "thread_pool.search.size=1",
            "thread_pool.search.queue_size=4",
            "ES_JAVA_OPTS=-Xms512m -Xmx512m -XX:ActiveProcessorCount=2",
        ]
        d(
            "run",
            "-d",
            "--network",
            net,
            "--network-alias",
            name,
            "--name",
            net + name,
            "--label",
            "lab=" + net,
            "--tmpfs",
            "/usr/share/elasticsearch/data:rw,size=256m,uid=1000,gid=0,mode=0770",
            *(["-p", "127.0.0.1:19281:9200"] if name == "n1" else []),
            *[v for e in opts for v in ["-e", e]],
            image,
        )
    wait(lambda: requests.get(url).ok, 180)
    wait(ready)
    save(
        "cluster",
        {
            "version": call("")["version"],
            "docker": d(
                "info",
                "--format",
                "{{.ServerVersion}} {{.Architecture}} {{.NCPU}} {{.MemTotal}}",
            ),
            "image": d(
                "image", "inspect", image, "--format", "{{index .RepoDigests 0}}"
            ),
            "mac": platform.mac_ver()[0],
            "python": platform.python_version(),
            "requests": requests.__version__,
            "health": health(),
        },
    )
    print("ready", health())


def stop():
    for name in d(
        "ps", "-a", "--filter", "label=lab=" + net, "--format", "{{.Names}}"
    ).splitlines():
        if name in [net + x for x in ("n1", "n2", "n3", "victim")]:
            d("rm", "-f", "-v", name)
    d("network", "rm", net)


if __name__ == "__main__":
    {"start": start, "stop": stop}[sys.argv[1]]()
