"""03. ES|QL 실측 스크립트(단일 노드).

query-dsl/run.py --load 와 --exp F 로 만든 index를 그대로 쓴다.
  lab-logs          100만 건, 명시 mapping(message는 match_only_text)
  lab-map-dynamic   30만 건, dynamic 기본 mapping(message는 text + .keyword)

  python3 run.py --exp A   # 문자열 찾기: LIKE 대 MATCH 대 MATCH_PHRASE
  python3 run.py --exp B   # Lucene pushdown이 되는 조건과 안 되는 조건(profile의 operator)
  python3 run.py --exp C   # KEEP 유무에 따른 응답 크기와 took
  python3 run.py --exp D   # 조건부 집계: CASE 대 집계별 WHERE
  python3 run.py --exp E   # 같은 집계를 Query DSL과 ES|QL로
  python3 run.py --exp F   # text 필드에 == 를 쓰면 생기는 일, 검색 함수 위치 제약 오류
  python3 run.py --exp G   # DISSECT 대 GROK
  python3 run.py --exp H   # 9.5 runtime search(preview): 계산한 열, STATS와 LIMIT 뒤의 MATCH
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import es, timed_esql, timed_search, save, clear_cache

HERE = os.path.dirname(os.path.abspath(__file__))
T = "@timestamp > NOW() - 4 hours"


def rows(q):
    _, r = es("POST", "/_query", {"query": q}, ok=None)
    if "values" in r:
        return r["values"]
    return {"error": r.get("error", {}).get("reason", r)}


def exp_a():
    res = {}
    for idx, label in (("lab-logs", "match_only_text"), ("lab-map-dynamic", "text")):
        qs = {
            "like": f'FROM {idx} | WHERE message LIKE "*pool exhausted*" | STATS c = COUNT(*)',
            "match": f'FROM {idx} | WHERE MATCH(message, "pool exhausted", {{"operator": "AND"}}) | STATS c = COUNT(*)',
            "match_phrase": f'FROM {idx} | WHERE MATCH_PHRASE(message, "pool exhausted") | STATS c = COUNT(*)',
        }
        for rnd in (1, 2):
            for name, q in qs.items():
                clear_cache(idx)
                s, r = timed_esql(q, runs=10, warmup=2)
                res[f"{label}_{name}_round{rnd}"] = {"took": s, "count": r["values"][0][0]}
    save(HERE, "exp_a.json", res)


def operators(profile):
    names = set()
    for d in profile.get("drivers", []):
        for op in d.get("operators", []):
            names.add(op["operator"].split("[")[0])
    return sorted(names)


def lucene_query(profile):
    for d in profile.get("drivers", []):
        for op in d.get("operators", []):
            if op["operator"].startswith("LuceneSourceOperator") or op["operator"].startswith("LuceneCountOperator"):
                return op["operator"][:300]
    return None


def exp_b():
    base = "FROM lab-logs | WHERE {cond} | STATS c = COUNT(*)"
    conds = {
        "keyword_eq": 'service.name == "payment"',
        "keyword_in": 'log.level IN ("ERROR", "WARN")',
        "range_long": "http.response.status_code >= 500",
        "ip_cidr": 'CIDR_MATCH(host.ip, "10.0.0.0/25")',
        "like_prefix": 'service.name LIKE "pay*"',
        "function_on_field": 'TO_LOWER(service.name) == "payment"',
        "eval_then_where": None,
    }
    res = {}
    for rnd in (1, 2):
        for name, c in conds.items():
            if c is None:
                q = 'FROM lab-logs | EVAL s = CONCAT(service.name, "") | WHERE s == "payment" | STATS c = COUNT(*)'
            else:
                q = base.format(cond=c)
            clear_cache("lab-logs")
            s, r = timed_esql(q, runs=10, warmup=2)
            _, p = es("POST", "/_query", {"query": q, "profile": True})
            res[f"{name}_round{rnd}"] = {"took": s, "count": r["values"][0][0],
                                         "operators": operators(p.get("profile", {})),
                                         "lucene_op": lucene_query(p.get("profile", {}))}
    save(HERE, "exp_b.json", res)


def exp_c():
    res = {}
    qs = {
        "no_keep": f'FROM lab-logs | WHERE {T} AND log.level == "ERROR" | SORT @timestamp DESC | LIMIT 1000',
        "keep4": f'FROM lab-logs | WHERE {T} AND log.level == "ERROR" | KEEP @timestamp, host.name, log.level, message | SORT @timestamp DESC | LIMIT 1000',
        "keep4_limit100": f'FROM lab-logs | WHERE {T} AND log.level == "ERROR" | KEEP @timestamp, host.name, log.level, message | SORT @timestamp DESC | LIMIT 100',
    }
    for rnd in (1, 2):
        for name, q in qs.items():
            s, r = timed_esql(q, runs=15, warmup=2)
            res[f"{name}_round{rnd}"] = {"took": s, "columns": len(r["columns"]), "rows": len(r["values"]),
                                         "response_bytes": len(json.dumps(r, ensure_ascii=False).encode())}
    save(HERE, "exp_c.json", res)


def exp_d():
    case_q = (f'FROM lab-logs | WHERE {T} '
              '| EVAL is_err = CASE(log.level == "ERROR", 1, 0), is_warn = CASE(log.level == "WARN", 1, 0) '
              '| STATS total = COUNT(*), errors = SUM(is_err), warns = SUM(is_warn) BY service.name')
    where_q = (f'FROM lab-logs | WHERE {T} '
               '| STATS total = COUNT(*), errors = COUNT(*) WHERE log.level == "ERROR", '
               'warns = COUNT(*) WHERE log.level == "WARN" BY service.name')
    res = {}
    for rnd in (1, 2):
        for name, q in (("case", case_q), ("agg_where", where_q)):
            s, r = timed_esql(q, runs=10, warmup=2)
            res[f"{name}_round{rnd}"] = {"took": s, "sample": sorted(r["values"], key=lambda x: str(x[-1]))[0]}
    save(HERE, "exp_d.json", res)


def exp_e():
    dsl = {"size": 0, "query": {"bool": {"filter": [{"range": {"@timestamp": {"gte": "now-4h"}}},
                                                     {"term": {"log.level": "ERROR"}}]}},
           "aggs": {"by_host": {"terms": {"field": "host.name", "size": 10}}}}
    esql = (f'FROM lab-logs | WHERE {T} AND log.level == "ERROR" '
            '| STATS c = COUNT(*) BY host.name | SORT c DESC | LIMIT 10')
    res = {}
    for rnd in (1, 2):
        clear_cache("lab-logs")
        s, r = timed_search("lab-logs", dsl, runs=15, params="?request_cache=false")
        res[f"dsl_terms_round{rnd}"] = {"took": s, "top": r["aggregations"]["by_host"]["buckets"][0]}
        s, r = timed_esql(esql, runs=15)
        res[f"esql_stats_round{rnd}"] = {"took": s, "top": r["values"][0]}
    save(HERE, "exp_e.json", res)


def exp_f():
    res = {
        "text_eq_partial": rows('FROM lab-map-dynamic | WHERE message == "pool exhausted" | STATS c = COUNT(*)'),
        "text_match": rows('FROM lab-map-dynamic | WHERE MATCH(message, "pool exhausted", {"operator": "AND"}) | STATS c = COUNT(*)'),
        "text_eq_case": rows('FROM lab-map-dynamic | WHERE host.name == "HOST-00007" | STATS c = COUNT(*)'),
        "text_eq_exact": rows('FROM lab-map-dynamic | WHERE host.name == "host-00007" | STATS c = COUNT(*)'),
        "match_after_stats": rows('FROM lab-logs | STATS c = COUNT(*) BY service.name, message | WHERE MATCH(message, "pool") | LIMIT 1'),
        "match_after_eval_ok": rows('FROM lab-logs | EVAL x = 1 | WHERE MATCH(message, "pool") | STATS c = COUNT(*)'),
        "score_without_metadata": rows('FROM lab-logs | WHERE MATCH(message, "pool") | KEEP message | LIMIT 1'),
        "score_with_metadata": rows('FROM lab-logs METADATA _score | WHERE MATCH(message, "connection pool exhausted") | SORT _score DESC | KEEP _score, message | LIMIT 1'),
    }
    save(HERE, "exp_f.json", res)


def exp_g():
    dissect = (f'FROM lab-logs | WHERE {T} AND service.name == "payment" '
               '| DISSECT message "%{verb} %{path} completed status=%{st} duration=%{dur}ms user=%{u}" '
               '| WHERE st IS NOT NULL | STATS c = COUNT(*)')
    grok = (f'FROM lab-logs | WHERE {T} AND service.name == "payment" '
            '| GROK message "%{WORD:verb} %{URIPATH:path} completed status=%{NUMBER:st} duration=%{NUMBER:dur}ms user=%{WORD:u}" '
            '| WHERE st IS NOT NULL | STATS c = COUNT(*)')
    res = {}
    for rnd in (1, 2):
        for name, q in (("dissect", dissect), ("grok", grok)):
            s, r = timed_esql(q, runs=8, warmup=1)
            res[f"{name}_round{rnd}"] = {"took": s, "count": r["values"][0][0]}
    save(HERE, "exp_g.json", res)


def exp_h():
    idx = "lab-esql-rt"
    es("DELETE", f"/{idx}?ignore_unavailable=true", ok=None)
    es("PUT", f"/{idx}", {"mappings": {"properties": {"message": {"type": "text"}, "svc": {"type": "keyword"}}}})
    es("POST", f"/{idx}/_doc?refresh=true", {"message": "connection pool exhausted", "svc": "a"})
    res = {
        "after_stats": rows(f'FROM {idx} | STATS c = COUNT(*) BY message | WHERE MATCH(message, "pool")'),
        # CONCAT은 keyword를 돌려주므로 MATCH는 값 전체가 같아야 맞는다. 단어로 찾으려면 TO_TEXT로 바꾼다.
        "after_eval_col": rows(f'FROM {idx} | EVAL m = CONCAT(message, " ", svc) | WHERE MATCH(m, "pool") | STATS c = COUNT(*)'),
        "after_eval_col_whole_value": rows(f'FROM {idx} | EVAL m = CONCAT(message, " ", svc) | WHERE MATCH(m, "connection pool exhausted a") | STATS c = COUNT(*)'),
        "after_eval_col_to_text": rows(f'FROM {idx} | EVAL m = TO_TEXT(CONCAT(message, " ", svc)) | WHERE MATCH(m, "pool") | STATS c = COUNT(*)'),
        "after_limit": rows(f'FROM {idx} | LIMIT 5 | WHERE MATCH(message, "pool") | STATS c = COUNT(*)'),
        "indexed_field": rows(f'FROM {idx} | WHERE MATCH(message, "pool") | STATS c = COUNT(*)'),
    }
    es("DELETE", f"/{idx}")
    save(HERE, "exp_h.json", res)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--exp", required=True)
    globals()["exp_" + ap.parse_args().exp.lower()]()
