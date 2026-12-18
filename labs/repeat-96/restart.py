"""Starts and stops only its own disposable loopback Elasticsearch processes."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

import requests

binary = Path(sys.argv[1]).resolve() / "bin/elasticsearch"
cluster = "en-" + uuid.uuid4().hex[:10]
session = requests.Session()
session.trust_env = False
procs = {}
names = ["master", "a", "b"]
allocation = "cluster.routing.allocation.enable"
expensive = "search.allow_expensive_queries"
health_keys = "status,number_of_nodes,active_primary_shards,active_shards,unassigned_shards,timed_out"


def launch(i):
    command = [str(binary), "-Ecluster.name="+cluster, "-Enode.name="+names[i],
               "-Enode.roles="+("master" if i == 0 else "data,ingest"),
               "-Enetwork.host=127.0.0.1", f"-Ehttp.port={19470+i}", f"-Etransport.port={19570+i}",
               "-Ediscovery.seed_hosts=127.0.0.1:19570", "-Expack.security.enabled=false",
               "-Expack.ml.enabled=false", "-Eingest.geoip.downloader.enabled=false",
               f"-Epath.data={tmp}/data{i}", f"-Epath.logs={tmp}/logs{i}"]
    if i == 0:
        command.append("-Ecluster.initial_master_nodes=master")
    env = dict(os.environ, ES_JAVA_OPTS="-Xms512m -Xmx512m -XX:ActiveProcessorCount=2")
    with open(f"{tmp}/node{i}.log", "a") as log:
        procs[i] = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)


def stop(i):
    p = procs[i]
    if p.poll() is None:
        p.terminate()
        p.wait(timeout=90)


def call(method, path, body=None, probe=False, **kwargs):
    r = session.request(method, "http://127.0.0.1:19471/"+path, json=body, timeout=100, **kwargs)
    data = r.json()
    if path == "" and (data["cluster_name"] != cluster or data["version"]["number"] != "9.6.0"):
        raise RuntimeError("Wrong cluster")
    if probe:
        return {"status": r.status_code, "response": data}
    if not r.ok or data.get("timed_out") or data.get("errors"):
        raise RuntimeError(r.text[:800])
    return data


def wait_nodes(n):
    call("GET", f"_cluster/health?wait_for_nodes={n}&timeout=80s")


def state():
    return {k: {"health": call("GET", f"_cluster/health/{k}?filter_path={health_keys}"),
                "count": call("GET", k+"/_count?filter_path=count,_shards.failed", probe=True)}
            for k in ["protected", "single"]}


def setting(key, value):
    return call("PUT", "_cluster/settings", {"persistent": {key: value}})


def run():
    result = {"version": call("GET", "")["version"], "rounds": []}
    for k in ["protected", "single"]:
        settings = {"number_of_shards": 1, "number_of_replicas": int(k == "protected")}
        if k == "single":
            settings["index.routing.allocation.require._name"] = "b"
        call("PUT", k, {"settings": settings, "mappings": {"properties": {"tag": {"type": "keyword"}}}})
        body = "".join('{"create":{}}\n'+json.dumps({"tag": f"service-{i%8}"})+"\n" for i in range(800))
        call("POST", k+"/_bulk?refresh=true&filter_path=errors", data=body+"\n",
             headers={"Content-Type": "application/x-ndjson"})
    for r in range(2):
        call("GET", "_cluster/health/protected,single?wait_for_status=green&timeout=60s")
        row = {"before": state(), "search": []}
        for enabled in [True, False, None]:
            setting(expensive, enabled)
            probes = []
            for query in [{"term": {"tag": "service-1"}}, {"wildcard": {"tag": "*-1"}}]:
                probes.append(call("POST", "protected/_search?request_cache=false&filter_path=took,hits.total,error.type,error.root_cause.type,error.root_cause.reason,status",
                                   {"size": 0, "query": query}, probe=True))
            row["search"].append({"setting": enabled, "probes": probes})
        setting(allocation, "primaries")
        stop(2)
        wait_nodes(2)
        row["down"] = state()
        launch(2)
        wait_nodes(3)
        call("GET", "_cluster/health/single?wait_for_status=green&timeout=60s")
        row["rejoined"] = state()
        setting(allocation, None)
        call("GET", "_cluster/health/protected,single?wait_for_status=green&timeout=60s")
        row["restored"] = state()
        row["settings"] = call("GET", "_cluster/settings?flat_settings=true&filter_path=persistent.search.*,persistent.cluster.routing.allocation.*")
        result["rounds"].append(row)
        print(r, row, flush=True)
    Path(__file__).with_name("local-restart.json").write_text(json.dumps(result, indent=2)+"\n")


with tempfile.TemporaryDirectory(prefix="notes-restart-") as tmp:
    try:
        for i in range(3):
            launch(i)
        for _ in range(100):
            if any(p.poll() is not None for p in procs.values()):
                raise RuntimeError("Startup failure")
            try:
                call("GET", "")
                break
            except requests.ConnectionError:
                time.sleep(1)
        wait_nodes(3)
        run()
    except Exception:
        for path in Path(tmp).glob("node*.log"):
            print(path.read_text()[-800:])
        raise
    finally:
        for i in reversed(procs):
            stop(i)
