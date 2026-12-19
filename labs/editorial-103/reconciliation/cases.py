"""The sender has seven complete blocks. One partial block, one absent, one duplicate."""


def exercise(call):
    name = "lab.syslog-sequence"
    call("PUT", name, {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                       "mappings": {"properties": {"labels.run": {"type": "keyword"},
                                                    "labels.seq": {"type": "long"}}}})
    sent = set(range(1, 7001))
    missing = set(range(2001, 3001)) | set(range(5001, 5301))
    observed = sorted(sent - missing) + [5301]
    for start in range(0, len(observed), 800):
        batch = []
        for n in observed[start:start + 800]:
            batch.extend([{"index": {"_index": name}}, {"labels.run": "run-01", "labels.seq": n}])
        r = call("POST", "_bulk?filter_path=errors", batch)
        assert r == {"errors": False}, r
    assert not call("POST", name + "/_refresh")["_shards"]["failed"]

    def check(query, expected):
        r = call("POST", "_query", {"query": query})
        assert not r["is_partial"] and r["values"] == expected, r["values"]

    base = 'FROM lab.syslog-* | WHERE labels.run == "run-01"'
    check(base + " | STATS got = COUNT(*), lo = MIN(labels.seq), hi = MAX(labels.seq)"
          " | EVAL span = hi - lo + 1, miss = span - got | KEEP got, span, miss", [[5701, 7000, 1299]])
    groups = (base + " | STATS BY labels.seq | EVAL block = FLOOR((labels.seq - 1) / 1000)"
              " | STATS present = COUNT(*), first_seq = MIN(labels.seq), last_seq = MAX(labels.seq) BY block")
    check(groups + " | WHERE present < 1000 | SORT block", [[700, 5301, 6000, 5]])
    check(groups + " | SORT block", [[1000, 1, 1000, 0], [1000, 1001, 2000, 1],
                                     [1000, 3001, 4000, 3], [1000, 4001, 5000, 4],
                                     [700, 5301, 6000, 5], [1000, 6001, 7000, 6]])
    check(groups.replace("(labels.seq - 1)", "labels.seq") + " | WHERE present < 1000 | SORT block",
          [[999, 1, 999, 0], [1, 2000, 2000, 2], [999, 3001, 3999, 3],
           [700, 5000, 5999, 5], [1, 7000, 7000, 7]])
    assert sent - set(observed) == missing and len(missing) == 1300

    # Two 5xx events, an OK event, and one without a status.
    call("PUT", "checks", {"settings": {"number_of_replicas": 0},
                           "mappings": {"properties": {"code": {"type": "integer"}}}})
    for i, code in enumerate([500, 503, 200, None]):
        call("PUT", f"checks/_doc/{i}?refresh=true", {"code": code}, status=201)
    for filt, answer in [("", [4, 3, 2, 2]), (" | WHERE code == 200", [1, 1, 0, 0]),
                         (" | WHERE code IS NULL", [1, 0, 0, 0]), (" | WHERE code == 404", [0, 0, None, 0])]:
        check("FROM checks" + filt + " | EVAL flag = CASE(code >= 500, 1, 0)"
              " | STATS rows = COUNT(*), known = COUNT(code), via_case = SUM(flag),"
              " via_where = COUNT(*) WHERE code >= 500 | KEEP rows, known, via_case, via_where", [answer])

    # Reconstruct the earlier worked example separately. Check its own denominator.
    name = "legacy-range"
    call("PUT", name, {"settings": {"number_of_shards": 1, "number_of_replicas": 0},
                       "mappings": {"properties": {"labels.run": {"type": "keyword"},
                                                    "labels.seq": {"type": "long"}}}})
    observed = sorted(set(range(1, 20001)) - set(range(5001, 5301))) + list(range(12001, 12051))
    for start in range(0, len(observed), 800):
        batch = []
        for n in observed[start:start + 800]:
            batch.extend([{"index": {"_index": name}}, {"labels.run": "run-01", "labels.seq": n}])
        assert call("POST", "_bulk?filter_path=errors", batch) == {"errors": False}
    assert not call("POST", name + "/_refresh")["_shards"]["failed"]
    legacy = base.replace("lab.syslog-*", name)
    check(legacy + " | STATS copies = COUNT(*) BY labels.seq"
          " | STATS received = COUNT(*), duplicated = SUM(CASE(copies > 1, 1, 0)),"
          " min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)"
          " | EVAL expected = max_seq - min_seq + 1, missing = expected - received"
          " | KEEP received, duplicated, min_seq, max_seq, expected, missing", [[19700, 50, 1, 20000, 20000, 300]])
    check(groups.replace(base, legacy) + " | WHERE present < 1000 | SORT block", [[700, 5301, 6000, 5]])
