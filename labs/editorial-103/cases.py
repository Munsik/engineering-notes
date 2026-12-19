"""Assertions specify expected business results independently of Elasticsearch."""
import secrets


def exercise(call):
    def put(path, body, status=200, **kwargs):
        return call("PUT", path, body, status=status, **kwargs)

    def ids(index, query=None, user=None):
        result = call("POST", index + "/_search", {"size": 1 if index == "alloc" else 10, "query": query or {"match_all": {}}}, user=user)
        return {row["_id"]: sorted(row["_source"]) for row in result["hits"]["hits"]}

    def index(name, extra=None, props=None):
        put(name, {"settings": {"number_of_replicas": 0, "number_of_shards": 1, **(extra or {})},
                   "mappings": {"properties": props or {}}})

    index("tickets", {"refresh_interval": "-1"}, {"team": {"type": "keyword"}})
    for key in ("a", "b"):
        put("tickets/_doc/" + key, {"team": key, "private": 7}, 201)
    assert call("GET", "tickets/_doc/a")["found"] and ids("tickets") == {}
    call("POST", "tickets/_refresh")
    assert set(ids("tickets")) == {"a", "b"}

    for role, extra in [("limited", {"query": {"term": {"team": "a"}},
                                      "field_security": {"grant": ["team"]}}), ("broad", {})]:
        put("_security/role/" + role, {"indices": [{"names": ["tickets"], "privileges": ["read"], **extra}]})
    for name, roles in (("desk", ["limited"]), ("combined", ["limited", "broad"])):
        put("_security/user/" + name, {"password": secrets.token_hex(24), "roles": roles}, private=True)
    assert ids("tickets", user="desk") == {"a": ["team"]}
    assert ids("tickets", user="combined") == {"a": ["private", "team"], "b": ["private", "team"]}

    cond = {"should": [{"term": {"team": "a"}}]}
    assert set(ids("tickets", {"bool": cond})) == {"a"}
    cond["filter"] = [{"exists": {"field": "team"}}]
    assert set(ids("tickets", {"bool": cond})) == {"a", "b"}
    cond["minimum_should_match"] = 1
    assert set(ids("tickets", {"bool": cond})) == {"a"}
    assert call("POST", "_query", {"query": 'FROM tickets METADATA _id | WHERE team == "a" | KEEP _id'})["values"] == [["a"]]

    for mode, tokens in [("none", ["가곡역"]), ("discard", ["가곡", "역"]),
                         ("mixed", ["가곡역", "가곡", "역"])]:
        result = call("POST", "_analyze", {"tokenizer": {"type": "nori_tokenizer",
                                                         "decompound_mode": mode}, "text": "가곡역"})
        assert [x["token"] for x in result["tokens"]] == tokens

    def synonyms(word, status=200):
        put("_synonyms/products", {"synonyms_set": [{"id": "1", "synonyms": word}]}, status)

    synonyms("laptop, notebook", 201)
    index("products", {"analysis": {
        "analyzer": {"lookup": {"type": "custom", "tokenizer": "standard", "filter": ["expand"]}},
        "filter": {"expand": {"type": "synonym_graph", "synonyms_set": "products", "updateable": True}}}},
        {"title": {"type": "text", "analyzer": "standard", "search_analyzer": "lookup"}})
    put("products/_doc/p?refresh=true", {"title": "laptop"}, 201)
    for word, expected in [("notebook", {"p"}), ("portable", set())]:
        assert set(ids("products", {"match": {"title": word}})) == expected
    synonyms("laptop, portable")
    for word, expected in [("notebook", set()), ("portable", {"p"}), ("laptop", {"p"})]:
        assert set(ids("products", {"match": {"title": word}})) == expected

    for flag in (False, True):
        name = "extra-" + str(flag).lower()
        index(name, {"mapping.total_fields.limit": 1,
                     "mapping.total_fields.ignore_dynamic_beyond_limit": flag}, {"x": {"type": "long"}})
        result = put(name + "/_doc/x?refresh=true", {"x": 1, "y": 2}, 201 if flag else 400)
        if flag:
            assert ids(name) == {"x": ["x", "y"]}
            assert ids(name, {"exists": {"field": "y"}}) == {}
        else:
            assert "total fields" in str(result["error"]) and not ids(name)

    def template(kind):
        put("_index_template/receipts", {"index_patterns": ["receipts-*"],
            "template": {"settings": {"number_of_replicas": 0, "index.default_pipeline": "stamp"},
                         "mappings": {"properties": {"code": {"type": kind}}}}})

    def pipeline(value):
        put("_ingest/pipeline/stamp", {"processors": [{"set": {"field": "code", "value": value}}]})

    pipeline(7)
    template("long")
    put("receipts-000001", {"aliases": {"receipts": {"is_write_index": True}}})
    put("receipts/_doc/1?refresh=true", {}, 201)
    template("keyword")
    pipeline("pending")
    assert "code" in str(put("receipts/_doc/2?refresh=true", {}, 400)["error"])
    assert call("POST", "receipts/_rollover")["rolled_over"]
    put("receipts/_doc/2?refresh=true", {}, 201)
    assert set(ids("receipts")) == {"1", "2"}

    index("sent")
    for i in [2, 3, 4, 4, 4, 5, 6, 7, 8, 9]:
        call("POST", "sent/_doc", {"seq": i}, status=201)
    call("POST", "sent/_refresh")
    data = call("POST", "_query", {"query": "FROM sent | STATS n = COUNT(*) BY seq | SORT seq | KEEP seq, n"})
    assert not data["is_partial"] and [c["name"] for c in data["columns"]] == ["seq", "n"]
    assert data["values"] == [[i, 3 if i == 4 else 1] for i in range(2, 10)]
    assert sum(row[1] for row in data["values"]) == 10
    assert set(range(1, 11)) - {row[0] for row in data["values"]} == {1, 10}

    index("alloc", {"number_of_replicas": 1, "max_result_window": 1})
    put("alloc/_doc/1?refresh=true", {"x": 1}, 201)
    assert call("GET", "_cluster/health/alloc")["status"] == "yellow" and "1" in ids("alloc")
    assert "window" in str(call("POST", "alloc/_search", {"size": 2}, status=400)["error"])
    put("alloc/_settings", {"number_of_replicas": 0})
    assert call("GET", "_cluster/health/alloc?wait_for_status=green")["status"] == "green"
    assert "1" in ids("alloc")
