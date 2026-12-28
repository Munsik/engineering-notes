"""Repeat the earlier mapping function with separate disposable 9.6.0 nodes."""
import gzip, hashlib, json, os, re, runpy, time
from record import docker, HERE, run

IMAGE = "docker.elastic.co/elasticsearch/elasticsearch:9.6.0"


def capture(n):
    out = HERE/("time"+str(n))
    out.mkdir()
    cid = docker("run", "-d", "--pull=never", "--cpus=1", "--memory=2300m", "-p", "127.0.0.1::9200",
                 "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
                 "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
                 "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g", IMAGE)
    try:
        endpoint = docker("port", cid, "9200/tcp")
        assert re.fullmatch(r"127\.0\.0\.1:\d+", endpoint)
        os.chdir(HERE.parents[2]/"replay")
        state = runpy.run_path("storage.py")["mapping"].__globals__
        upstream = state["ts"]
        upstream["ES"] = "http://"+endpoint
        upstream["S"].trust_env = False
        assert state["es"].__globals__["ES"] == "http://"+endpoint
        for _ in range(150):
            try:
                if upstream["S"].get(upstream["ES"]+"/_license", timeout=3).json().get("license", {}).get("status") == "active":
                    break
            except (run.requests.RequestException, ValueError):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("license")
        meta = {"image": docker("inspect", "-f", "{{.Image}}", cid)}
        for key, path in [("cluster", "/"), ("license", "/_license?filter_path=license.type,license.status"),
                          ("node", "/_nodes?filter_path=nodes.*.os.allocated_processors,nodes.*.jvm.mem.heap_max_in_bytes")]:
            meta[key] = state["es"]("GET", path)[1]
        (out/"environment.json").write_text(json.dumps(meta, indent=2)+"\n")
        assert meta["cluster"]["version"]["number"] == "9.6.0" and meta["license"]["license"]["type"] == "basic"
        original = state["es"]
        pending = []

        def record(method, path, body=None):
            assert path.startswith("/bench-")
            code, reply = original(method, path, body)
            pending.append((method, path, body, code, reply))
            return code, reply

        state["es"] = record
        for cycle in range(1, 4):
            target = out/("cycle"+str(cycle))
            target.mkdir()

            def save(name, rows):
                (target/(name+".json")).write_text(json.dumps(rows, indent=2)+"\n")

            state["dump"] = save
            try:
                state["mapping"]()
            finally:
                with gzip.open(target/"raw.jsonl.gz", "xt", encoding="utf-8") as f:
                    for method, path, body, status, reply in pending:
                        digest = hashlib.sha256((json.dumps(body) if body else "").encode()).hexdigest()
                        print(json.dumps([method, path, digest, status, reply], separators=(",", ":")), file=f)
                pending.clear()
    finally:
        docker("rm", "-fv", cid)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for n in (1, 2):
        capture(n)
