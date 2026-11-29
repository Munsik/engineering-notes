"""01. 같은 조건을 언어별로 써서 결과가 같은지 확인한다(lab-logs 사용, query-dsl/run.py --load 먼저).

  python3 run.py

조건: service.name이 payment이고, log.level이 ERROR 또는 WARN이고, status code가 500 이상.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import es, save

HERE = os.path.dirname(os.path.abspath(__file__))
IDX = "lab-logs"
KQL = 'service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500'
LUCENE = 'service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500'


def count_dsl(q):
    _, r = es("POST", f"/{IDX}/_count", {"query": q})
    return r["count"]


def esql(q):
    _, r = es("POST", "/_query", {"query": q})
    return r["values"][0][0]


res = {
    "query_dsl_bool": count_dsl({"bool": {"filter": [
        {"term": {"service.name": "payment"}},
        {"terms": {"log.level": ["ERROR", "WARN"]}},
        {"range": {"http.response.status_code": {"gte": 500}}}]}}),
    "query_dsl_kql_query": count_dsl({"kql": {"query": KQL}}),
    "query_dsl_query_string(Lucene)": count_dsl({"query_string": {"query": LUCENE}}),
    "esql_where": esql(f'FROM {IDX} | WHERE service.name == "payment" AND log.level IN ("ERROR", "WARN") '
                       'AND http.response.status_code >= 500 | STATS c = COUNT(*)'),
    "esql_kql_function": esql(f"FROM {IDX} | WHERE KQL(\"\"\"{KQL}\"\"\") | STATS c = COUNT(*)"),
    "esql_qstr_function": esql(f"FROM {IDX} | WHERE QSTR(\"\"\"{LUCENE}\"\"\") | STATS c = COUNT(*)"),
}
_, sql = es("POST", "/_sql?format=json", {"query": f"SELECT COUNT(*) FROM \"{IDX}\" WHERE \"service.name\" = 'payment' "
                                                    "AND \"log.level\" IN ('ERROR','WARN') AND \"http.response.status_code\" >= 500"})
res["sql"] = sql["rows"][0][0]
_, tr = es("POST", "/_sql/translate", {"query": f"SELECT \"host.name\" FROM \"{IDX}\" WHERE \"service.name\" = 'payment' LIMIT 5"})
res["sql_translate(SQL이 만든 Query DSL)"] = tr["query"]
# EQL: 같은 사용자에게 30초 안에 WARN 다음 ERROR가 이어진 sequence
_, eql = es("POST", f"/{IDX}/_eql/search", {
    "query": 'sequence by user.name with maxspan=30s [any where log.level == "WARN"] [any where log.level == "ERROR"]',
    "size": 3, "fields": ["user.name", "log.level"]}, ok=None)
res["eql_sequence_found"] = len(eql.get("hits", {}).get("sequences", [])) if isinstance(eql, dict) else eql
save(HERE, "result.json", res)
