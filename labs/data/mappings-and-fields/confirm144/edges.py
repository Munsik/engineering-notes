"""Run or replay the preregistered search boundary checks."""
from record import HERE, run, docker
import json, re, sys, time

if not __debug__:
    raise SystemExit("Enable assertions")


def exercise(request):
    def create(index, props, settings=None, extra=None):
        doc = {"settings": {"number_of_replicas": 0, **(settings or {})},
               "mappings": {"properties": props, **(extra or {})}}
        assert request("PUT", "/"+index, doc)["acknowledged"]

    def put(index, key, body, status=201):
        return request("PUT", f"/{index}/_doc/{key}?refresh=true", body, status)

    def find(index, query, expected):
        result = request("POST", f"/{index}/_search?request_cache=false", {"query": query, "size": 10})
        assert not result["timed_out"] and result["_shards"]["failed"] == 0
        hits = result["hits"]
        assert hits["total"] == {"value": len(expected), "relation": "eq"}
        assert sorted(h["_id"] for h in hits["hits"]) == sorted(expected), (index, query, hits)
        return {h["_id"]: h for h in hits["hits"]}

    cluster = request("GET", "/")
    assert cluster["version"]["number"] == "9.6.0"
    assert request("GET", "/_license?filter_path=license.type,license.status")["license"] == {"type": "basic", "status": "active"}
    request("GET", "/_nodes?filter_path=nodes.*.os.allocated_processors,nodes.*.jvm.mem.heap_max_in_bytes")
    limit = "index.mapping.total_fields.limit"
    ignore = "index.mapping.total_fields.ignore_dynamic_beyond_limit"
    values = {"x": 1, "y": 7}
    create("strict", {"x": {"type": "long"}}, {limit: 1, ignore: False})
    assert "Limit of total fields" in put("strict", "old", values, 400)["error"]["reason"]
    create("loose", {"x": {"type": "long"}}, {limit: 1, ignore: True})
    put("loose", "old", values)
    one = find("loose", {"match_all": {}}, ["old"])["old"]
    assert one["_source"] == values and one["_ignored"] == ["y"]
    term = {"term": {"y": 7}}
    find("loose", {"exists": {"field": "y"}}, [])
    assert request("PUT", "/loose/_settings", {limit: 2})["acknowledged"]
    find("loose", term, [])
    put("loose", "new", values)
    find("loose", term, ["new"])
    put("loose", "old", values, 200)
    find("loose", term, ["old", "new"])
    tmpl = {"dynamic_templates": [{"strings": {"match_mapping_type": "string", "mapping": {"type": "keyword"}}}]}
    for idx, config, ids in [("plain", {}, []), ("template", tmpl, ["3"])]:
        create(idx, {}, {limit: 4, ignore: True}, config)
        for i in (1, 2, 3):
            put(idx, str(i), {f"k{i}": "green"})
        find(idx, {"exists": {"field": "k3"}}, ids)
        find(idx, {"term": {"k3": "green"}}, ids)
    code = {"code": {"type": "keyword", "ignore_above": 3}}
    create("lengths", code)
    for key, value in (("short", "abc"), ("long", "abcd"), ("null", None), ("array", ["abc", "abcd"])):
        put("lengths", key, {"code": value})
    put("lengths", "missing", {})
    find("lengths", {"exists": {"field": "code"}}, ["short", "array"])
    find("lengths", {"term": {"_ignored": "code"}}, ["long", "array"])
    find("lengths", {"term": {"code": "abc"}}, ["short", "array"])
    find("lengths", {"term": {"code": "abcd"}}, [])
    create("titles", {"title": {"type": "text"}})
    put("titles", "old", {"title": "Red Cup"})
    mapping = {"properties": {"title": {"type": "text", "fields": {"raw": {"type": "keyword"}}}}}
    assert request("PUT", "/titles/_mapping", mapping)["acknowledged"]
    put("titles", "new", {"title": "Red Cup"})
    red = {"term": {"title.raw": "Red Cup"}}
    find("titles", red, ["new"])
    find("titles", {"exists": {"field": "_ignored"}}, [])
    update = request("POST", "/titles/_update_by_query?refresh=true", {"query": {"ids": {"values": ["old"]}}})
    assert update["updated"] == 1 and not update["failures"] and update["version_conflicts"] == 0
    find("titles", red, ["new", "old"])
    for idx, full in (("full", True), ("omitted", False)):
        create(idx, code, extra={} if full else {"_source": {"excludes": ["code"]}})
        target = idx+"-target"
        create(target, {"code": {"type": "keyword", "ignore_above": 4}})
        for key, value in [("a", "abc"), ("b", "abcd")]:
            put(idx, key, {"code": value, "label": key})
        find(idx, {"exists": {"field": "code"}}, ["a"])
        copied = request("POST", "/_reindex?refresh=true", {"source": {"index": idx}, "dest": {"index": target}})
        assert copied["created"] == 2 and not copied["failures"] and not copied["timed_out"]
        find(target, {"match_all": {}}, ["a", "b"])
        for key, value in [("a", "abc"), ("b", "abcd")]:
            find(target, {"term": {"code": value}}, [key] if full else [])
    return cluster["cluster_uuid"]


def execute(n, capture):
    file = HERE/f"edges{n}.jsonl"
    if capture:
        if file.exists():
            raise FileExistsError(file)
        cid = docker("run", "-d", "--pull=never", "--cpus=1", "--memory=2200m", "-p", "127.0.0.1::9200",
                     "-e", "discovery.type=single-node", "-e", "xpack.security.enabled=false", "-e", "xpack.ml.enabled=false",
                     "-e", "ingest.geoip.downloader.enabled=false", "-e", "ES_JAVA_OPTS=-Xms1g -Xmx1g",
                     "docker.elastic.co/elasticsearch/elasticsearch:9.6.0")
    try:
        if capture:
            endpoint = docker("port", cid, "9200/tcp")
            assert re.fullmatch(r"127\.0\.0\.1:\d+", endpoint)
            run.ES = "http://"+endpoint
            run.S.trust_env = False
            for _ in range(150):
                try:
                    if run.S.get(run.ES+"/_license", timeout=3).json().get("license", {}).get("status") == "active":
                        break
                except (run.requests.RequestException, ValueError):
                    pass
                time.sleep(1)
            else:
                raise TimeoutError("license")
        with file.open("x" if capture else "r") as stream:
            def request(method, path, body=None, status=200):
                if capture:
                    sc, reply = run.es(method, path, body, ok=None)
                    print(json.dumps([method, path, body, sc, reply]), file=stream)
                else:
                    m, p, data, sc, reply = json.loads(next(stream))
                    assert (m, p, data) == (method, path, body)
                assert sc == status and not reply.get("_shards", {}).get("failed", 0), (path, sc)
                return reply
            uuid = exercise(request)
            if not capture:
                assert not stream.read()
            return uuid
    finally:
        if capture:
            docker("rm", "-fv", cid)


if __name__ == "__main__":
    assert sys.argv[1:] in ([], ["capture"])
    assert execute(1, bool(sys.argv[1:])) != execute(2, bool(sys.argv[1:]))
    print("Five search and recovery controls passed twice.")
