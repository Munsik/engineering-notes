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
                  "--cpus", "2", "--tmpfs", "/usr/share/elasticsearch/data:rw,size=256m,uid=1000,gid=0,mode=0770",
                  "-e", "cluster.info.update.interval=10s", "-e", "ES_JAVA_OPTS=-Xms768m -Xmx768m",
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
            api("create", "PUT", "water", {"settings": {"number_of_shards": 1, "number_of_replicas": 0}})
            api("ready", "GET", "_cluster/health?wait_for_status=green&timeout=30s")
            api("config", "GET", "_cluster/settings?include_defaults=true&filter_path=defaults.cluster.info.update.interval,defaults.cluster.routing.allocation.disk.watermark")
            api("allocation", "GET", "_cat/allocation?format=json&s=disk.percent:desc")
            api("indices", "GET", "_cat/indices?format=json&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb")
            api("translog", "GET", "_stats/translog?level=shards&filter_path=indices.*.shards.*.translog")
            api("recovery", "GET", "_cat/recovery?format=json&active_only=true")
            api("ilm", "GET", "*/_ilm/explain?only_errors=true")
            def write(label):
                api(label, "PUT", "water/_doc/test", {"test": 1})
            def observe(phase, blocked):
                start = time.monotonic()
                for n in range(90):
                    settings = api(phase, "GET", "water/_settings?flat_settings=true")
                    value = settings.get("water", {}).get("settings", {}).get("index.blocks.read_only_allow_delete")
                    print(json.dumps(dict(step=phase+"_time", seconds=round(time.monotonic()-start, 3))), file=out)
                    if (value == "true") == blocked:
                        return
                    time.sleep(0.5)
                raise TimeoutError(phase)
            fs = "_nodes/stats/fs?filter_path=nodes.*.fs.total"
            write("before")
            nodefs = next(iter(api("initial", "GET", fs)["nodes"].values()))["fs"]["total"]
            if nodefs["total_in_bytes"] != 256*1048576 or nodefs["available_in_bytes"] < 253*1048576:
                raise RuntimeError("Need an empty 256 MiB tmpfs")
            fixture = "/usr/share/elasticsearch/data/fixture"
            docker("exec", node, "dd", "if=/dev/zero", "of="+fixture, "bs=1M", "count=247")
            observe("rise", True)
            api("full", "GET", fs)
            api("disk", "GET", "_health_report/disk?filter_path=indicators.disk.status,indicators.disk.symptom")
            write("during")
            api("delete_doc", "DELETE", "water/_doc/test")
            docker("exec", node, "rm", fixture)
            write("immediate")
            observe("fall", False)
            write("after")
            api("final", "GET", fs)
    finally:
        docker("rm", "-fv", node)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    root.mkdir(exist_ok=False)
    for run in (1, 2):
        capture(root / f"run{run}.jsonl")
