"""Compare defaults for explicitly selected index modes and actual query results."""


def exercise(call):
    for mode in ("standard", "logsdb"):
        name = f"sample-{mode}"
        call("PUT", name, {"settings": {"index.mode": mode, "number_of_replicas": 0},
                           "mappings": {"properties": {"tag": {"type": "keyword"},
                                                        "code": {"type": "integer"}}}})
        info = call("GET", name + "/_settings?include_defaults=true&flat_settings=true&filter_path=*.settings.index*mode,*.defaults.index*mapping*,*.settings.index*mapping*")
        for length in (8191, 8192):
            call("PUT", f"{name}/_doc/{length}?refresh=true", {"@timestamp": "2026-12-01T00:00:00Z", "tag": "a" * length}, status=201)
        call("PUT", name + "/_doc/bad?refresh=true", {"@timestamp": "2026-12-01T00:00:00Z", "code": "unknown"}, status=400 if mode == "standard" else 201)
        found = call("POST", name + "/_search", {"_source": False, "query": {"exists": {"field": "tag"}}})
        assert {d["_id"] for d in found["hits"]["hits"]} == ({"8191", "8192"} if mode == "standard" else {"8191"})
        found = call("POST", name + "/_search", {"_source": False, "query": {"exists": {"field": "_ignored"}}})
        assert {d["_id"] for d in found["hits"]["hits"]} == (set() if mode == "standard" else {"8192", "bad"})
        expected = "true" if mode == "logsdb" else "false"
        settings = {**info[name]["defaults"], **info[name]["settings"]}
        assert settings["index.mode"] == mode
        assert settings["index.mapping.ignore_above"] == ("8191" if mode == "logsdb" else "2147483647")
        assert settings["index.mapping.ignore_malformed"] == expected
        assert settings["index.mapping.total_fields.ignore_dynamic_beyond_limit"] == expected
