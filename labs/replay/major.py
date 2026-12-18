"""Standalone ES and Kibana upgrade. No mounted host data. Separate project per run."""

import json
import subprocess as sp
import time
from pathlib import Path

import requests

clock = time.monotonic


def docker(*args):
    return sp.check_output(["docker", *args], text=True).strip()


def http(method, path, body=None, kb=False):
    r = requests.request(
        method,
        ("http://127.0.0.1:15784/api/" if kb else "http://127.0.0.1:19288/") + path,
        json=body,
        headers={"kbn-xsrf": "test"},
        timeout=120,
    )
    if not r.ok:
        raise ValueError(path, r.status_code, r.text[:380])
    return r.json() if r.text else {}


def wait(fn):
    for i in range(135):
        try:
            if v := fn():
                return v
        except (ValueError, requests.RequestException):
            pass
        time.sleep(2)
    raise TimeoutError()


def run(r):
    group = "notesmajor84-" + str(r)
    es, kb = group + "-es", group + "-kb"
    volumes = [group + "-data", group + "-repo"]
    for name in volumes:
        if name in docker("volume", "ls", "-q").splitlines():
            raise ValueError("existing volume")
    docker("network", "create", group)
    record = {}

    def dump():
        Path(f"results/major{r}.json").write_text(json.dumps(record, indent=2) + "\n")
        print(r, list(record)[-1], str(list(record.values())[-1])[:140])

    def stop(name):
        docker("stop", "-t", "70", name)
        docker("rm", "-v", name)

    def start(v):
        t = clock()
        docker(
            "run",
            "-d",
            "--name",
            es,
            "--network",
            group,
            "--network-alias",
            "es",
            "-p",
            "127.0.0.1:19288:9200",
            "-v",
            volumes[0] + ":/usr/share/elasticsearch/data",
            "-v",
            volumes[1] + ":/snap",
            "-e",
            "path.repo=/snap",
            "-e",
            "xpack.security.enabled=false",
            "-e",
            "xpack.ml.enabled=false",
            "-e",
            "discovery.type=single-node",
            "-e",
            "ingest.geoip.downloader.enabled=false",
            "-e",
            "ES_JAVA_OPTS=-Xms640m -Xmx640m -XX:ActiveProcessorCount=2",
            "docker.elastic.co/elasticsearch/elasticsearch:" + v,
        )
        info = wait(lambda: http("GET", ""))
        assert info["version"]["number"] == v
        health = http("GET", "_cluster/health?wait_for_status=yellow&timeout=50s")
        record[v] = {
            "es_s": round(clock() - t, 2),
            "status": health["status"],
            "version": info["version"],
        }
        dump()
        return info["cluster_uuid"]

    def view():
        return http("GET", "data_views/data_view/bench-view", kb=True)["data_view"][
            "title"
        ]

    def launch(v):
        t = clock()
        docker(
            "run",
            "-d",
            "--name",
            kb,
            "--network",
            group,
            "-p",
            "127.0.0.1:15784:5601",
            "-e",
            'ELASTICSEARCH_HOSTS=["http://es:9200"]',
            "-e",
            "TELEMETRY_ENABLED=false",
            "-e",
            "XPACK_FLEET_AGENTS_ENABLED=false",
            "-e",
            "NODE_OPTIONS=--max-old-space-size=1300",
            "docker.elastic.co/kibana/kibana:" + v,
        )
        wait(
            lambda: (
                http("GET", "status", kb=True)["status"]["overall"]["level"]
                == "available"
            )
        )
        record[v]["kb_s"] = round(clock() - t, 2)
        dump()

    try:
        for vol in volumes:
            docker("volume", "create", vol)
        docker(
            "run",
            "--rm",
            "-v",
            volumes[1] + ":/snap",
            "python:3.12-alpine",
            "chown",
            "1000:0",
            "/snap",
        )
        uuid = start("8.19.10")
        launch("8.19.10")
        http("PUT", "fixture", {"settings": {"number_of_replicas": 0}})
        for i in range(12):
            http("PUT", "fixture/_doc/" + str(i), {"seq": i})
        http("POST", "fixture/_refresh")
        http(
            "POST",
            "data_views/data_view",
            {"data_view": {"id": "bench-view", "title": "fixture*"}},
            True,
        )
        record["before"] = view()
        http(
            "PUT", "_snapshot/replay", {"type": "fs", "settings": {"location": "/snap"}}
        )
        snap = http(
            "PUT",
            "_snapshot/replay/before?wait_for_completion=true",
            {
                "indices": "fixture",
                "include_global_state": False,
                "feature_states": ["kibana"],
            },
        )["snapshot"]
        record["snapshot"] = {
            "state": snap["state"],
            "features": [s["feature_name"] for s in snap["feature_states"]],
            "shards": snap["shards"],
        }
        dump()
        http("DELETE", "data_views/data_view/bench-view", kb=True)
        stop(kb)
        http("DELETE", "fixture")
        t = clock()
        res = http(
            "POST",
            "_snapshot/replay/before/_restore?wait_for_completion=true",
            {
                "indices": "fixture",
                "include_global_state": False,
                "feature_states": ["kibana"],
            },
        )
        record["restore"] = {
            "seconds": round(clock() - t, 2),
            "shards": res["snapshot"]["shards"],
            "count": http("GET", "fixture/_count")["count"],
        }
        dump()
        stop(es)
        record["same_uuid"] = uuid == start("9.6.0")
        launch("9.6.0")
        record["after"] = {
            "title": view(),
            "seq": sorted(
                x["_source"]["seq"]
                for x in http("GET", "fixture/_search?size=20")["hits"]["hits"]
            ),
        }
        dump()
        assert (
            record["after"]["seq"] == list(range(12))
            and record["after"]["title"] == record["before"]
        )
    except Exception:
        sp.run(["docker", "logs", "--tail", "45", es], check=False)
        raise
    finally:
        for name in [kb, es]:
            if (
                name
                in docker(
                    "ps", "-a", "--filter", "network=" + group, "--format", "{{.Names}}"
                ).splitlines()
            ):
                docker("rm", "-f", "-v", name)
        for vol in volumes:
            docker("volume", "rm", vol)
        docker("network", "rm", group)


if __name__ == "__main__":
    for r in [1, 2]:
        run(r)
