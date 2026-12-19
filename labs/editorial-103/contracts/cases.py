"""Paired and exploratory observations. No load or external calls."""


def exercise(call):
    def get(url):
        return call("GET", url)

    def put(url, data, status=200):
        return call("PUT", url, data, status=status)

    def post(url, data):
        return call("POST", url, data)

    # Record effective defaults before modifying any settings.
    get("_nodes/_local/thread_pool,os?filter_path=nodes.*.os.allocated_processors,nodes.*.thread_pool.search,nodes.*.thread_pool.write,nodes.*.thread_pool.write_coordination")
    get("_cluster/settings?include_defaults=true&filter_path=defaults.ingest.pipeline,defaults.search.max_buckets,defaults.xpack.ml.max_machine_memory_percent,defaults.xpack.ml.max_open_jobs,defaults.xpack.ml.max_lazy_ml_nodes")
    for cardinality in (500, 5000):
        q = {"analysis_config": {"bucket_span": "15m", "detectors": [
            {"function": "count", "partition_field_name": "host.name"}],
            "influencers": ["host.name"]},
            "overall_cardinality": {"host.name": cardinality},
            "max_bucket_cardinality": {"host.name": 500}}
        post("_ml/anomaly_detectors/_estimate_model_memory", q)

    def mark(value):
        return {"processors": [{"set": {"field": "marker", "value": value}}]}

    put("_ingest/pipeline/leaf", mark("original"))
    put("_ingest/pipeline/parent", {"processors": [{"pipeline": {"name": "leaf"}}]})
    settings = {"number_of_shards": 1, "number_of_replicas": 0}
    put("staging", {"settings": {**settings, "default_pipeline": "parent"},
                    "mappings": {"properties": {"price": {"type": "long"}}}})
    for target, use_id, price in [("parent", True, 35), ("leaf", True, 35),
                                  ("parent", False, 35), ("parent", True, "35ms")]:
        doc = {"_index": "staging", "_source": {"price": price}}
        if use_id:
            doc["_id"] = "sample"
        post("_ingest/_simulate", {"docs": [doc], "pipeline_substitutions": {target: mark("new")}})
    assert get("staging/_count")["count"] == 0
    put("staging/_doc/control?refresh=true", {"price": 35}, 201)
    assert get("staging/_source/control")["marker"] == "original"

    # Equal timestamps: record response both with and without implicit tiebreaker.
    put("tied", {"settings": settings, "mappings": {"properties": {"@timestamp": {"type": "date"}}}})
    for i in (1, 2, 3):
        put(f"tied/_doc/{i}?refresh=true", {"@timestamp": 1764000000000}, 201)
    pit = post("tied/_pit?keep_alive=1m", None)["id"]
    query = {"size": 1, "sort": [{"@timestamp": "asc"}], "pit": {"id": pit, "keep_alive": "1m"}}
    first = post("_search", query)
    after = first["hits"]["hits"][0]["sort"]
    assert len(after) == 2
    query["pit"]["id"] = first.get("pit_id", pit)
    r = post("_search", {**query, "search_after": after})
    assert r["hits"]["hits"][0]["_id"] != first["hits"]["hits"][0]["_id"]
    query["pit"]["id"] = r.get("pit_id", query["pit"]["id"])
    r = call("POST", "_search", {**query, "search_after": after[:1]}, status=200)
    assert r["hits"]["total"]["value"] == 3 and r["hits"]["hits"] == []
    assert call("DELETE", "_pit", {"id": r.get("pit_id", query["pit"]["id"])})["succeeded"]
