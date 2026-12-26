"""A data/master node with no ML role. No datafeed or inference."""
def exercise(call):
    nodes = call("GET", "_nodes?filter_path=nodes.*.roles")["nodes"]
    assert all("ml" not in n["roles"] for n in nodes.values())
    for i, (cluster, job) in enumerate([(0, True), (1, False), (1, True), (0, False)]):
        call("PUT", "_cluster/settings", {"transient": {"xpack.ml.max_lazy_ml_nodes": cluster}})
        route = "_ml/anomaly_detectors/capacity-" + str(i)
        call("PUT", route, {"allow_lazy_open": job,
                            "analysis_config": {"bucket_span": "15m", "detectors": [{"function": "count"}]},
                            "data_description": {"time_field": "ts"}})
        call("POST", route + "/_open?timeout=8s", status=200 if job or cluster else 429)
        call("GET", route + "/_stats?filter_path=jobs.state,jobs.assignment_explanation")
