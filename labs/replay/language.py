"""Seeded catalog, synonyms and ID-level query language replay. Local throwaway node."""

import os
import runpy
import sys
import time

from signals import output, req

os.environ["ES"] = "http://127.0.0.1:19292"
assert req("GET", "")["cluster_name"] == "replay-ad"
sys.path.insert(0, "../search")
import loggen
from common import bulk_load, drop, es, tokens

ko = runpy.run_path("../search/korean-analysis/run.py")["exp_a"].__globals__
sy = runpy.run_path("../search/synonyms/run.py")


def analyze(r):
    rows = {}
    ko["save"] = lambda _, f, v: rows.update({f: v})
    for c in "abch":
        ko["exp_" + c]()
        output("nori" + str(r), rows)


def changes(r):
    rows = []
    for refresh in [False, True] if r == 1 else [True, False]:
        tag = f"lab-change-{r}-{int(refresh)}"
        sy["put_set"](tag, {"b1": "갤럭시, galaxy"})
        sy["syn_index"](tag, [tag])

        def read(tag=tag):
            return tokens(tag, analyzer="ko_search", text="모델3")

        before = read()
        ms = []
        for i in range(20):
            t = time.monotonic()
            _, res = es(
                "PUT",
                f"/_synonyms/{tag}/x{i}?refresh={str(refresh).lower()}",
                {"synonyms": f"모델{i}, model{i}"},
            )
            ms.append(round((time.monotonic() - t) * 1000, 3))
        mid = read()
        reload = 0
        if not refresh:
            t = time.monotonic()
            _, res = es("POST", f"/{tag}/_reload_search_analyzers")
            reload = round((time.monotonic() - t) * 1000, 3)
        rows.append(
            {
                "refresh": refresh,
                "put_ms": ms,
                "reload_ms": reload,
                "before": before,
                "mid": mid,
                "after": read(),
                "response": res,
            }
        )
        drop(tag)
        es("DELETE", "/_synonyms/" + tag)
    output("syn" + str(r), rows)


def query():
    idx = "replay-languages"
    props = loggen.mapping()
    props["properties"]["seq"] = {"type": "integer"}
    es(
        "PUT",
        "/" + idx,
        {
            "settings": {"number_of_replicas": 0, "refresh_interval": "-1"},
            "mappings": props,
        },
    )
    bulk_load(
        idx,
        (
            {**x, "seq": i}
            for i, x in enumerate(
                loggen.gen(1000000, hosts=200, start="2026-12-01T00:00:00Z")
            )
        ),
    )


def compare(r):
    idx = "replay-languages"
    kql = 'service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500'
    lucene = "service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500"
    queries = {
        "bool": {
            "bool": {
                "filter": [
                    {"term": {"service.name": "payment"}},
                    {"terms": {"log.level": ["ERROR", "WARN"]}},
                    {"range": {"http.response.status_code": {"gte": 500}}},
                ]
            }
        },
        "kql": {"kql": {"query": kql}},
        "query_string": {"query_string": {"query": lucene}},
    }
    results = {}
    for key, q in queries.items():
        a = req(
            "POST", idx + "/_search", {"query": q, "size": 5000, "_source": ["seq"]}
        )
        results[key] = sorted(v["_source"]["seq"] for v in a["hits"]["hits"])
    for key, expr in [
        (
            "where",
            'service.name == "payment" AND log.level IN ("ERROR","WARN") AND http.response.status_code >= 500',
        ),
        ("kql_fn", 'KQL("""' + kql + '""")'),
        ("qstr", 'QSTR("""' + lucene + '""")'),
    ]:
        a = req(
            "POST",
            "_query",
            {"query": "FROM " + idx + " | WHERE " + expr + " | KEEP seq | LIMIT 5000"},
        )
        results[key] = sorted(v[0] for v in a["values"])
    a = req(
        "POST",
        "_sql?format=json",
        {
            "query": f"""SELECT seq FROM "{idx}" WHERE "service.name" = 'payment' AND "log.level" IN ('ERROR','WARN') AND "http.response.status_code" >= 500""",
            "fetch_size": 5000,
        },
    )
    assert "cursor" not in a
    results["sql"] = sorted(v[0] for v in a["rows"])
    output("language" + str(r), results)
    print(r, [len(v) for v in results.values()])


if __name__ == "__main__":
    for mode in sys.argv[1:]:
        if mode == "load":
            query()
        else:
            for r in [1, 2]:
                {"ko": analyze, "syn": changes, "query": compare}[mode](r)
