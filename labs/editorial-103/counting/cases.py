"""Counts before and after expansion, enrichment and sequence grouping."""


def exercise(call):
    def create(name, fields, mode="standard"):
        body = {"settings": {"index.mode": mode, "number_of_replicas": 0, "number_of_shards": 1},
                "mappings": {"properties": {f: {"type": "keyword"} for f in fields}}}
        call("PUT", name, body)

    def put(index, i, fields):
        call("PUT", f"{index}/_doc/{i}?refresh=true", fields, status=201)

    def check(query, expected):
        r = call("POST", "_query", {"query": query})
        assert not r["is_partial"] and r["values"] == expected, r["values"]

    create("audit-demo", ["user.name", "elasticsearch.audit.request.id", "elasticsearch.audit.indices"])
    for i, (request, indices) in enumerate([
        ("r1", ["logs-hr-a", "logs-hr-b"]), ("r1", ["logs-hr-a"]),
        ("r2", ["logs-hr-a", "logs-it-b"]), (None, ["logs-hr-b"])], 1):
        put("audit-demo", i, {"user.name": "ops", "elasticsearch.audit.request.id": request,
                              "elasticsearch.audit.indices": indices})
    stats = (" | STATS requests = COUNT_DISTINCT(elasticsearch.audit.request.id), "
             "matched_rows = COUNT(*), missing_rows = COUNT(*) WHERE elasticsearch.audit.request.id IS NULL"
             " BY user.name | KEEP user.name, requests, matched_rows, missing_rows")
    check("FROM audit-demo" + stats, [["ops", 2, 4, 1]])
    check('FROM audit-demo | MV_EXPAND elasticsearch.audit.indices'
          ' | WHERE elasticsearch.audit.indices LIKE "logs-hr-*"' + stats, [["ops", 2, 5, 1]])

    create("alerts-demo", ["aid"])
    create("judgments-demo", ["aid", "result"], "lookup")
    for aid in ["x", "y", "z"]:
        put("alerts-demo", aid, {"aid": aid})
    put("judgments-demo", 1, {"aid": "x", "result": "accepted"})
    put("judgments-demo", 2, {"aid": "y", "result": "rejected"})
    join = ("FROM alerts-demo | LOOKUP JOIN judgments-demo ON aid"
            " | STATS n = COUNT(*), with_label = COUNT(result), ids = COUNT_DISTINCT(aid)"
            " | KEEP n, with_label, ids")
    check(join, [[3, 2, 3]])
    put("judgments-demo", 3, {"aid": "x", "result": "accepted"})
    check(join, [[4, 3, 3]])

    create("sequence-demo", [])
    for i, number in enumerate([1, 2, 2, 3, 4, 5, 6, 10, 11, 12], 1):
        put("sequence-demo", i, {"seq": number})
    check("FROM sequence-demo | STATS BY seq | EVAL block = FLOOR((seq - 1) / 3)"
          " | STATS present = COUNT(*) BY block | SORT block | KEEP block, present",
          [[0, 3], [1, 3], [3, 3]])
