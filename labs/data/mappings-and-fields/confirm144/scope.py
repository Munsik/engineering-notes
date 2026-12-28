"""Separate scope check for a node-wide estimate. Loopback on a fresh container only."""
from record import HERE, docker, IMAGE, run
import json, time, re


def capture(n):
    out = HERE / ("scope"+str(n))
    out.mkdir()
    cid = docker("run", "-d", "--pull=never", "--cpus=1", "--memory=2200m", "-p", "127.0.0.1::9200",
                 "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false",
                 "-e", "xpack.ml.enabled=false", "-e", "ingest.geoip.downloader.enabled=false",
                 "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g", IMAGE)
    try:
        endpoint = docker("port", cid, "9200/tcp")
        assert re.fullmatch(r"127\.0\.0\.1:\d+", endpoint)
        run.ES = "http://"+endpoint
        run.S.trust_env = False
        for _ in range(120):
            try:
                if run.S.get(run.ES+"/_license", timeout=3).json().get("license", {}).get("status") == "active":
                    break
            except (run.requests.RequestException, ValueError):
                pass
            time.sleep(1)
        else:
            raise TimeoutError("license")

        def request(name, method, path, body=None, optional=False):
            sc, reply = run.es(method, path, body, ok=None)
            (out/(name+".json")).write_text(json.dumps([method, path, sc, reply], indent=2)+"\n")
            if not optional:
                assert sc in (200, 201)
            return reply

        assert request("version", "GET", "/")["version"]["number"] == "9.5.5"
        assert request("license", "GET", "/_license?filter_path=license.status,license.type")["license"]["type"] == "basic"
        request("node", "GET", "/_nodes?filter_path=nodes.*.jvm.mem.heap_max_in_bytes,nodes.*.os.allocated_processors,nodes.*.settings.xpack")
        idx = "/lab-fields-50000"
        request("create", "PUT", idx, {"settings": {"number_of_replicas": 0, "index.mapping.total_fields.limit": 50100}})

        def snapshot(tag):
            node = request(tag+"-nodes", "GET", "/_nodes/_local/stats/indices?level=indices&filter_path=nodes.*.indices.mappings,nodes.*.indices.indices.*.mappings")
            request(tag+"-indices", "GET", "/_stats?expand_wildcards=all&filter_path=indices.*.total.mappings,indices.*.primaries.mappings,indices.*.uuid", optional=True)
            request(tag+"-names", "GET", "/_cat/indices?expand_wildcards=all&format=json&h=index,uuid,docs.count")
            print(n, tag, next(iter(node["nodes"].values()))["indices"]["mappings"])

        time.sleep(30)
        snapshot("baseline")
        time.sleep(5)
        snapshot("before")
        doc = {"@timestamp": "2026-11-27T00:00:00Z"}
        doc.update({f"f{i:05d}": i for i in range(50000)})
        request("write", "POST", idx+"/_doc?refresh=true", doc)
        snapshot("after")
        request("remove", "DELETE", idx)
        time.sleep(2)
        snapshot("removed")
    finally:
        docker("rm", "-fv", cid)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    for number in (1, 2):
        capture(number)
