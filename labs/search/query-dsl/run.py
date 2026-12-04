"""02. Query DSL 실측 스크립트(단일 노드).

  python3 run.py --load        # lab-logs(100만 건, 명시 mapping, 최근 약 3시간 시각) 적재 후 force merge
  python3 run.py --exp A       # bool must 대 filter: took, query cache 통계
  python3 run.py --exp B       # now 대 now/m: query cache와 request cache 적중
  python3 run.py --exp C       # track_total_hits 기본값(10,000) 대 true, false
  python3 run.py --exp D       # should와 minimum_should_match 기본값 함정(결과 건수)
  python3 run.py --exp E       # 숫자 ID: long 대 keyword term 조회
  python3 run.py --exp F       # 같은 문서를 dynamic 기본, 명시 mapping, logs data stream 기본 template에 넣고 비교
  python3 run.py --exp G       # size: 0 집계: now-1h/m 대 절대 시각(Kibana가 보내는 형태)의 request cache 적중
  python3 run.py --exp H       # 점수를 계산하는 match query에서 track_total_hits 기본값 대 true (F의 lab-map-dynamic 사용)
  python3 run.py --exp I       # must에 둔 조건 조합별 query cache 항목: 어느 절이 cache에 들어가는지

전제: Elasticsearch 9.5.x 단일 노드, 보안 끔. 공통 생성기 ../../_datagen/loggen.py를 쓴다.
"""
import argparse, os, random, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import es, drop, bulk_load, clear_cache, timed_search, save, summarize
import loggen

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = "lab-logs"
N = int(os.environ.get("N", "1000000"))


def qc_stats(index):
    _, r = es("GET", f"/{index}/_stats/query_cache,request_cache")
    p = r["_all"]["primaries"]
    return {"query_cache": {k: p["query_cache"][k] for k in ("hit_count", "miss_count", "cache_count")},
            "request_cache": {k: p["request_cache"][k] for k in ("hit_count", "miss_count")}}


def delta(a, b):
    return {g: {k: b[g][k] - a[g][k] for k in a[g]} for g in a}


def load():
    drop(IDX)
    es("PUT", f"/{IDX}", {"settings": {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"},
                          "mappings": loggen.mapping()})
    start = (datetime.now(timezone.utc) - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%M:%SZ")
    n = bulk_load(IDX, loggen.gen(N, hosts=200, start=start))
    es("POST", f"/{IDX}/_forcemerge?max_num_segments=1")
    _, c = es("GET", f"/{IDX}/_count")
    save(HERE, "load.json", {"docs": n, "count": c["count"], "start": start})


def exp_a():
    """점수가 필요 없는 조건을 must에 둘 때와 filter에 둘 때."""
    conds = [{"term": {"service.name": "payment"}},
             {"terms": {"log.level": ["ERROR", "WARN"]}},
             {"range": {"http.response.status_code": {"gte": 500}}}]
    variants = {
        "must": {"query": {"bool": {"must": conds}}},
        "filter": {"query": {"bool": {"filter": conds}}},
        "filter_term_only": {"query": {"bool": {"filter": [conds[0]]}}},
    }
    res = {}
    for rnd in (1, 2):
        for name, body in variants.items():
            clear_cache(IDX)
            before = qc_stats(IDX)
            s, r = timed_search(IDX, body, runs=40)
            res[f"{name}_round{rnd}"] = {"took": s, "hits": r["hits"]["total"], "max_score": r["hits"]["max_score"],
                                         "cache_delta": delta(before, qc_stats(IDX))}
    save(HERE, "exp_a.json", res)


def exp_b():
    """now를 그대로 쓸 때와 분 단위로 반올림할 때. 같은 요청을 20번 반복."""
    def body(gte, lte, size):
        return {"size": size, "query": {"bool": {"filter": [
            {"range": {"@timestamp": {"gte": gte, "lte": lte}}},
            {"terms": {"log.level": ["ERROR", "WARN"]}}]}},
            "aggs": {"by_svc": {"terms": {"field": "service.name"}}}}
    res = {}
    for rnd in (1, 2):
        for name, (gte, lte) in {"now": ("now-1h", "now"), "now_rounded": ("now-1h/m", "now/m")}.items():
            for size in (10, 0):
                clear_cache(IDX)
                before = qc_stats(IDX)
                s, r = timed_search(IDX, body(gte, lte, size), runs=20, warmup=0)
                res[f"{name}_size{size}_round{rnd}"] = {"took": s, "cache_delta": delta(before, qc_stats(IDX))}
    save(HERE, "exp_b.json", res)


def exp_c():
    body = {"query": {"bool": {"filter": [{"term": {"labels.env": "prod"}}]}}, "sort": [{"@timestamp": "desc"}]}
    res = {}
    for rnd in (1, 2):
        for name, tth in {"default": None, "true": True, "false": False}.items():
            b = dict(body)
            if tth is not None:
                b["track_total_hits"] = tth
            clear_cache(IDX)
            s, r = timed_search(IDX, b, runs=30)
            res[f"{name}_round{rnd}"] = {"took": s, "total": r["hits"].get("total")}
    save(HERE, "exp_c.json", res)


def exp_d():
    """filter와 should를 같이 쓰면 minimum_should_match 기본값이 0이 된다."""
    f = [{"term": {"service.name": "payment"}}]
    sh = [{"term": {"log.level": "ERROR"}}, {"term": {"http.response.status_code": 503}}]

    def count(q):
        _, r = es("POST", f"/{IDX}/_count", {"query": q})
        return r["count"]
    res = {
        "filter_only": count({"bool": {"filter": f}}),
        "filter_plus_should": count({"bool": {"filter": f, "should": sh}}),
        "filter_plus_should_msm1": count({"bool": {"filter": f, "should": sh, "minimum_should_match": 1}}),
        "should_only": count({"bool": {"should": sh}}),
        "filter_with_nested_should_bool": count({"bool": {"filter": f + [{"bool": {"should": sh}}]}}),
    }
    save(HERE, "exp_d.json", res)


def exp_e():
    """주문번호 같은 숫자 ID를 long과 keyword로 같이 넣고 term 조회 비용을 비교."""
    idx = "lab-ids"
    drop(idx)
    es("PUT", f"/{idx}", {"settings": {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"},
                          "mappings": {"properties": {"id_long": {"type": "long"}, "id_kw": {"type": "keyword"}}}})
    rnd = random.Random(7)
    ids = [rnd.randrange(10**9, 10**10) for _ in range(N)]
    bulk_load(idx, ({"id_long": i, "id_kw": str(i)} for i in ids))
    es("POST", f"/{idx}/_forcemerge?max_num_segments=1")
    probe = rnd.sample(ids, 300)
    res = {}
    for rnd_no in (1, 2):
        for field in ("id_long", "id_kw"):
            clear_cache(idx)
            took = []
            for v in probe:
                val = v if field == "id_long" else str(v)
                _, r = es("POST", f"/{idx}/_search", {"size": 1, "query": {"bool": {"filter": [{"term": {field: val}}]}}})
                took.append(r["took"])
            row = summarize(took)
            # took은 ms 정수라 분해능이 낮다. profile로 query 단계 시간(ns)을 같이 본다.
            ns = []
            for v in probe[:101]:
                val = v if field == "id_long" else str(v)
                _, r = es("POST", f"/{idx}/_search", {"size": 1, "profile": True, "query": {"term": {field: val}}})
                q = r["profile"]["shards"][0]["searches"][0]["query"][0]
                ns.append(q["time_in_nanos"])
            row["profile_query_median_us"] = round(sorted(ns)[50] / 1000, 1)
            row["profile_query_type"] = q["type"]
            res[f"{field}_round{rnd_no}"] = row
    _, du = es("POST", f"/{idx}/_disk_usage?run_expensive_tasks=true")
    res["disk_usage_bytes"] = {k: du[idx]["fields"][k]["total_in_bytes"] for k in ("id_long", "id_kw")}
    save(HERE, "exp_e.json", res)


def exp_f():
    """같은 30만 건을 세 가지 mapping에 넣는다."""
    n = 300000
    docs = list(loggen.gen(n, hosts=200))
    targets = {"lab-map-dynamic": None, "lab-map-explicit": loggen.mapping()}
    for idx, m in targets.items():
        drop(idx)
        body = {"settings": {"number_of_shards": 1, "number_of_replicas": 0, "refresh_interval": "-1"}}
        if m:
            body["mappings"] = m
        es("PUT", f"/{idx}", body)
        bulk_load(idx, iter(docs))
    ds = "logs-lab-default"
    drop(ds)
    bulk_load(ds, iter(docs), op="create")
    allidx = list(targets) + [ds]
    for idx in allidx:
        es("POST", f"/{idx}/_forcemerge?max_num_segments=1")
    res = {}
    for idx in allidx:
        _, mp = es("GET", f"/{idx}/_mapping")
        m = next(iter(mp.values()))["mappings"]
        _, st = es("GET", f"/{idx}/_stats/store,docs")
        _, fc = es("GET", f"/{idx}/_field_caps?fields=*")

        def ftype(f):
            t = fc["fields"].get(f)
            return sorted(t.keys()) if t else None
        _, sett = es("GET", f"/{idx}/_settings?include_defaults=true")
        s0 = next(iter(sett.values()))
        mode = s0.get("settings", {}).get("index", {}).get("mode") or s0.get("defaults", {}).get("index", {}).get("mode")
        row = {
            "index_mode": mode,
            "store_bytes": st["_all"]["primaries"]["store"]["size_in_bytes"],
            "fields_in_field_caps": len([k for k in fc["fields"] if not k.startswith("_")]),
            "message": ftype("message"), "host.name": ftype("host.name"), "host.ip": ftype("host.ip"),
            "http.response.status_code": ftype("http.response.status_code"), "date_detection": m.get("date_detection"),
        }

        def cnt(q):
            _, r = es("POST", f"/{idx}/_count", {"query": q}, ok=None)
            return r.get("count", r.get("error", {}).get("type") if isinstance(r, dict) else r)
        row["term host.name=host-00007"] = cnt({"term": {"host.name": "host-00007"}})
        row["term host.name.keyword=host-00007"] = cnt({"term": {"host.name.keyword": "host-00007"}})
        row["match message=pool exhausted"] = cnt({"match": {"message": "pool exhausted"}})
        row["term host.ip=10.0.0.0/24"] = cnt({"term": {"host.ip": "10.0.0.0/24"}})
        row["range status_code gte 500"] = cnt({"range": {"http.response.status_code": {"gte": 500}}})
        s, _ = timed_search(idx, {"size": 10, "query": {"match_phrase": {"message": "connection pool exhausted"}}}, runs=20)
        row["match_phrase_size10_took"] = s
        s, _ = timed_search(idx, {"size": 0, "track_total_hits": True,
                                  "query": {"match_phrase": {"message": "connection pool exhausted"}}}, runs=10)
        row["match_phrase_count_took"] = s
        res[idx] = row
    save(HERE, "exp_f.json", res)


def exp_g():
    """request cache는 size: 0 요청만, 그리고 now가 없을 때만 쓴다. Kibana는 절대 시각을 보낸다."""
    _, r = es("POST", f"/{IDX}/_search", {"size": 1, "sort": [{"@timestamp": "desc"}], "_source": ["@timestamp"]})
    last = r["hits"]["hits"][0]["_source"]["@timestamp"]
    _, r = es("POST", f"/{IDX}/_search", {"size": 1, "sort": [{"@timestamp": "asc"}], "_source": ["@timestamp"]})
    first = r["hits"]["hits"][0]["_source"]["@timestamp"]

    def body(gte, lte):
        return {"size": 0, "query": {"bool": {"filter": [{"range": {"@timestamp": {"gte": gte, "lte": lte}}},
                                                       {"terms": {"log.level": ["ERROR", "WARN"]}}]}},
                "aggs": {"by_svc": {"terms": {"field": "service.name"}}}}
    res = {"data_range": [first, last]}
    for rnd in (1, 2):
        for name, b in {"relative_now_rounded": body("now-4h/m", "now/m"), "absolute": body(first, last)}.items():
            clear_cache(IDX)
            before = qc_stats(IDX)
            s, _ = timed_search(IDX, b, runs=20, warmup=0)
            res[f"{name}_round{rnd}"] = {"took": s, "cache_delta": delta(before, qc_stats(IDX))}
    save(HERE, "exp_g.json", res)


def exp_h():
    idx = "lab-map-dynamic"
    body = {"query": {"match": {"message": "user session oauth2"}}}
    res = {}
    for rnd in (1, 2):
        for name, tth in {"default": None, "true": True}.items():
            b = dict(body)
            if tth is not None:
                b["track_total_hits"] = tth
            clear_cache(idx)
            s, r = timed_search(idx, b, runs=30)
            res[f"{name}_round{rnd}"] = {"took": s, "total": r["hits"].get("total")}
    save(HERE, "exp_h.json", res)


def exp_i():
    """must에 둔 term, terms, range를 조합별로 40번씩 보내고 query cache 항목 수를 본다.
    terms는 Lucene에서 ConstantScoreQuery로 바뀌어 안쪽이 점수 없이 실행되므로 must에서도 cache에 들어간다."""
    t = {"term": {"service.name": "payment"}}
    ts = {"terms": {"log.level": ["ERROR", "WARN"]}}
    rg = {"range": {"http.response.status_code": {"gte": 500}}}
    combos = {"term": [t], "terms": [ts], "range": [rg], "term_terms": [t, ts], "term_range": [t, rg],
              "terms_range": [ts, rg], "all": [t, ts, rg]}
    res = {}
    for name, conds in combos.items():
        clear_cache(IDX)
        before = qc_stats(IDX)
        s, r = timed_search(IDX, {"query": {"bool": {"must": conds}}}, runs=40)
        res[name] = {"max_score": r["hits"]["max_score"], "cache_delta": delta(before, qc_stats(IDX))}
    save(HERE, "exp_i.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--exp")
    a = ap.parse_args()
    if a.load:
        load()
    if a.exp:
        globals()["exp_" + a.exp.lower()]()
