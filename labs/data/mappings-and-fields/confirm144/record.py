"""Record the original mapping experiments on two local disposable nodes."""
from pathlib import Path
from collections import Counter
import subprocess, gzip, time, sys, json, hashlib, os, re

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.5.5"


def docker(*args):
    return subprocess.check_output(["docker", *args], text=True, timeout=150).strip()


def fields(props, prefix=""):
    for key, prop in props.items():
        name = prefix + key
        yield name
        for child in ("properties", "fields"):
            yield from fields(prop.get(child, {}), name+".")


def capture(n):
    out = HERE / ("run"+str(n))
    out.mkdir()
    cid = docker("run", "-d", "--pull=never", "--cpus=1", "--memory=2600m", "-p", "127.0.0.1::9200",
                 "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
                 "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
                 "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g", IMAGE)
    try:
        endpoint = docker("port", cid, "9200/tcp")
        assert re.fullmatch(r"127\.0\.0\.1:\d+", endpoint)
        run.ES = "http://"+endpoint
        run.S.trust_env = False
        run.OUT = str(out)
        for _ in range(150):
            try:
                if run.S.get(run.ES+"/_license", timeout=3).json().get("license", {}).get("status") == "active":
                    break
            except (run.requests.RequestException, ValueError):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("license")
        with gzip.open(out/"raw.jsonl.gz", "xt", encoding="utf-8") as stream:
            def record(method, path, body=None, raw=None, ok=(200, 201)):
                status, reply = original(method, path, body, raw, ok=None)
                data = raw if raw is not None else json.dumps(body) if body is not None else ""
                digest = hashlib.sha256(data.encode()).hexdigest()
                print(json.dumps([method, path, digest, status, reply], separators=(",", ":")), file=stream)
                if ok and status not in ok:
                    raise RuntimeError(method, path, status)
                if "/_bulk?" in path:
                    index = path.split("/")[1]
                    items = [it["create"] for it in reply["items"]]
                    assert len(items) == 2000
                    codes = Counter(it["status"] for it in items)
                    last = items[-1]
                    result = {"status_counts": dict(codes), "last": last}
                    if 200 <= last["status"] < 300:
                        doc = list(run.gen_uuid_docs(2000))[-1]["monitoring"]["dataset"]
                        key = next(iter(doc))
                        q = {"term": {"monitoring.dataset."+key+".events": doc[key]["events"]}}
                        for tag, query in [("id", {"ids": {"values": [last["_id"]]}}),
                                           ("id_and_term", {"bool": {"filter": [{"ids": {"values": [last["_id"]]}}, q]}})]:
                            _, hits = record("POST", "/"+index+"/_search", {"query": query, "fields": ["_ignored"], "size": 1})
                            assert hits["_shards"]["failed"] == 0 and not hits["timed_out"]
                            result[tag] = hits["hits"]
                    save(index, result)
                if path.endswith("/_mapping") and "lab-fields" not in path:
                    index = path.split("/")[1]
                    save(index+"-paths", list(fields(reply[index]["mappings"]["properties"])))
                return status, reply
            def save(name, obj):
                (out/(name+".json")).write_text(json.dumps(obj, indent=2)+"\n")
            run.es = record
            env = {"image": docker("inspect", "-f", "{{.Image}}", cid)}
            for k, path in [("cluster", "/"), ("license", "/_license?filter_path=license.type,license.status"),
                            ("node", "/_nodes?filter_path=nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors,nodes.*.settings.xpack")]:
                env[k] = record("GET", path)[1]
            save("environment", env)
            assert env["cluster"]["version"]["number"] == "9.5.5" and env["license"]["license"]["type"] == "basic"
            for fn in [run.exp_a, run.exp_b, run.exp_c, run.exp_d]:
                fn()
    finally:
        run.es = original
        docker("rm", "-fv", cid)


original = run.es
if __name__ == "__main__":
    if not __debug__ or sys.argv[1:] != ["capture"]:
        raise SystemExit("Run with assertions enabled and argument capture")
    for number in (1, 2):
        capture(number)
