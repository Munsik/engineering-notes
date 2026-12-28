"""Synthetic controls for the December revision. Replayed by verify.py."""


def exercise(call):
    def put(path, data, status=200):
        return call("PUT", path, data, status=status)

    def post(path, data):
        return call("POST", path, data)

    def get(path):
        return call("GET", path)

    def create(index, properties, **settings):
        put(index, {"settings": {"number_of_shards": 1, "number_of_replicas": 0, **settings},
                    "mappings": {"properties": properties}})

    def add(index, i, data, options=""):
        put(f"{index}/_doc/{i}?refresh=true{options}", data, 201)

    # Three mutually exclusive initial routes, same final processor.
    for name in ("base", "override", "last"):
        put("_ingest/pipeline/" + name, {"processors": [
            {"append": {"field": "route", "value": name}}]})
    create("route-test", {"route": {"type": "keyword"}},
           default_pipeline="base", final_pipeline="last")
    for i, (param, expect) in enumerate([("", ["base", "last"]),
                                        ("&pipeline=override", ["override", "last"]),
                                        ("&pipeline=_none", ["last"])], 1):
        add("route-test", i, {}, param)
        assert get(f"route-test/_source/{i}")["route"] == expect

    # Three documents but four values, with one document missing the field.
    create("count-test", {"tag": {"type": "keyword"}, "n": {"type": "integer"}})
    for i, tags in enumerate([["a", "b", "c"], ["a"], None], 1):
        add("count-test", i, {"n": i, **({"tag": tags} if tags else {})})
    q = "FROM count-test | STATS rows = COUNT(*), tags = COUNT(tag) | KEEP rows, tags"
    assert post("_query", {"query": q})["values"] == [[3, 4]]
    assert post("count-test/_count", {"query": {"exists": {"field": "tag"}}})["count"] == 2
    assert post("_query", {"query": "FROM count-test | WHERE tag != \"a\" | STATS c = COUNT(*)"})["values"] == [[0]]

    # An overwrite and two previously missing IDs. Compare identical source to two destinations.
    for index, extra, expected in [("preserve", {"op_type": "create"}, (1, 0, 99)),
                                   ("replace", {}, (0, 1, 1))]:
        create(index, {"n": {"type": "integer"}})
        add(index, 1, {"n": 99})
        stats = post("_reindex?refresh=true", {"source": {"index": "count-test"},
                     "dest": {"index": index, **extra}, "conflicts": "proceed"})
        assert stats["created"] == 2 and not stats["failures"] and not stats["timed_out"]
        assert (stats["version_conflicts"], stats["updated"],
                get(index + "/_source/1")["n"]) == expected

    # Values above ignore_above and explicit null: different source and _ignored.
    create("presence", {"code": {"type": "keyword", "ignore_above": 3}})
    for i, data in enumerate([{"code": "abc"}, {"code": "abcd"}, {"code": None}, {}], 1):
        add("presence", i, data)
    for condition, expected in [({"exists": {"field": "code"}}, "1"),
                                ({"term": {"_ignored": "code"}}, "2")]:
        hits = post("presence/_search", {"query": condition})["hits"]["hits"]
        assert [h["_id"] for h in hits] == [expected]
    assert get("presence/_source/2")["code"] == "abcd"

    # A document added between pages sorts strictly after the cursor.
    create("page-test", {"n": {"type": "integer"}})
    for n in (1, 3):
        add("page-test", n, {"n": n})
    pit = post("page-test/_pit?keep_alive=1m", None)["id"]

    def page(pit, cursor=None):
        data = {"size": 1, "sort": [{"n": "asc"}]}
        if cursor:
            data["search_after"] = cursor
        if pit:
            data["pit"] = {"id": pit, "keep_alive": "1m"}
        r = post("_search" if pit else "page-test/_search", data)
        hit = r["hits"]["hits"][0]
        return hit["_id"], hit["sort"], r.get("pit_id", pit)

    a, curr, pit = page(pit)
    b, live, _ = page(None)
    assert a == b == "1"
    add("page-test", 2, {"n": 2})
    old, _, pit = page(pit, curr)
    new, _, _ = page(None, live)
    assert (old, new) == ("3", "2")
    assert call("DELETE", "_pit", {"id": pit})["succeeded"]

    # Independent buckets and result windows have different protections.
    put("_cluster/settings", {"transient": {"search.max_buckets": 2}})
    for size, expected in [(2, 200), (3, 400)]:
        r = call("POST", "page-test/_search", {"size": 0, "aggs": {
            "k": {"terms": {"field": "n", "size": size}}}}, status=expected)
        if expected == 200:
            assert len(r["aggregations"]["k"]["buckets"]) == 2
        else:
            assert "too_many_buckets_exception" in str(r)
