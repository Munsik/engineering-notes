---
title: "ES|QL 검색 성능 개선과 Lucene에 조건을 넘기는 기준"
description: "같은 결과를 내는 조건이라도 Lucene에서 먼저 걸러낼 수 있는지에 따라 처리량이 달라집니다. 필드 타입과 검색 함수를 확인하고 같은 데이터에서 실행 시간을 비교합니다."
related:
  - search/01-query-languages
  - operations/05-slow-cluster
  - ingest/06-flow-dashboard
sidebar:
  label: 03. ES|QL
  order: 3
---

같은 사건을 찾는 ES|QL query 두 개 중 하나가 더 빨리 끝납니다. 계산한 열의 조건을 앞쪽으로 옮기면서 빠진 문서는 없을까요? 먼저 문서 ID와 누락된 값을 대조한 뒤 실행 비용을 비교합니다.

:::note[정정 · 2026년 12월 19일]
조건부 집계 두 식이 빈 입력에서도 같다는 전제를 바로잡았습니다. 파싱 시간 차이의 원인도 단정하지 않습니다.
:::

:::note[기준]
- Elasticsearch, Kibana 9.5.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. command마다 GA 버전이 달라 표에 따로 적었습니다.
- 실측은 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, JVM heap 1GB, 보안 끔)에서 했습니다. 단일 노드이고 데이터가 작아 절대값보다 비교에 의미가 있습니다. 측정은 두 번씩 반복했고 표에는 두 번의 중앙값을 적었습니다. 실험 코드와 결과는 [`labs/search/esql/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/esql)에 있습니다. 보완 실측(실험 H)은 Elastic Cloud Hosted 9.5.5에서 같은 절차로 했고, 본문에 "ECH 9.5.5"로 표시했습니다.
- 데이터: synthetic 로그 100만 건(`lab-logs`, 명시 mapping, `message`는 `match_only_text`)과 30만 건(`lab-map-dynamic`, dynamic 기본 mapping, `message`는 `text`). 생성기는 [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen)입니다.
- 본문의 Dev Tools 요청은 [`labs/search/console/03-esql.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 모아 두었고, ECH 9.5.5에서 모두 실행해 확인했습니다.
- runtime search의 9.6 동작은 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 다시 확인했습니다. 20만 건 표는 12월 18일 재측정 값이고, option과 analyzer는 문서 한 건으로 따로 확인했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[핵심 판단](#key-takeaway)

## 주요 command

자주 쓰는 command와 9.x에서 GA가 된 버전입니다. 버전 표시가 없는 것은 8.x부터 GA입니다([ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)).

| 묶음 | command | 쓰임 | 9.x 상태 |
| --- | --- | --- | --- |
| 데이터 소스 | `FROM` | index, data stream, alias에서 읽기. `METADATA _score, _index`로 메타 필드를 같이 읽음 | GA |
| | `TS` | 시계열 data stream 전용 source command. `RATE`, `TBUCKET`을 씀 | 9.4 GA(9.2, 9.3 preview) |
| | `PROMQL` | Prometheus 문법으로 시계열 조회 | 9.5 GA(9.4 preview) |
| 거르기와 고르기 | `WHERE`, `KEEP`, `DROP`, `RENAME`, `LIMIT`, `SORT` | 행과 열 줄이기, 정렬 | GA |
| 계산 | `EVAL` | 새 열 계산 | GA |
| 집계 | `STATS ... BY` | 그룹 집계. 집계마다 `WHERE`를 붙일 수 있음 | GA |
| | `INLINE STATS` | 행을 유지한 채 그룹 집계 값을 붙임 | 9.3 GA(9.2 preview) |
| 파싱 | `DISSECT`, `GROK` | 문자열에서 필드 추출 | GA |
| 붙이기 | `ENRICH` | enrich policy로 값 붙이기 | GA |
| | `LOOKUP JOIN` | `lookup` mode index와 조인 | 9.1 GA(9.0 preview) |
| 다중 값 | `MV_EXPAND` | 배열을 행으로 펼침 | GA |
| 검색 결과 다루기 | `FORK` | 같은 입력으로 여러 갈래 실행 | 9.4 GA |
| | `FUSE` | 여러 갈래 결과를 RRF 등으로 합침 | 9.5 GA |
| | `RERANK` | inference endpoint로 다시 순위 매김 | 9.4 GA |
| | `COMPLETION` | LLM 호출 | 9.3 GA |
| 분석 | `CHANGE_POINT` | 변화 지점 찾기 | 9.2 GA |
| | `SAMPLE` | 무작위 표본 | 9.5 GA |

### 자주 쓰는 함수

command 안에서 쓰는 함수 중 검색과 집계에 자주 나오는 함수입니다. 전체 목록은 [Functions and operators](https://www.elastic.co/docs/reference/query-languages/esql/esql-functions-operators)에 있습니다.

| 묶음 | 함수 | 쓰임 |
| --- | --- | --- |
| 검색 | `MATCH`(`:`), `MATCH_PHRASE`, `QSTR`, `KQL` | analyzer를 타는 검색. 아래 절에서 다룸 |
| 시간 | `NOW()`, `DATE_TRUNC`, `TRANGE`(9.3 GA) | 시간 범위와 시간 단위 묶기. `WHERE TRANGE(1h)`처럼 범위를 짧게 씀 |
| 그룹 | `BUCKET`, `CATEGORIZE`(9.1 GA) | 시간이나 숫자 구간으로 묶기, 비슷한 로그 메시지끼리 묶기 |
| 집계 | `COUNT`, `COUNT_DISTINCT`, `SUM`, `AVG`, `PERCENTILE`, `VALUES`, `TOP` | `STATS` 안에서 씀. `COUNT_DISTINCT`는 근사값 |
| 조건 | `CASE`, `COALESCE` | 조건에 따라 값 고르기, null 대체 |
| 문자열 | `CONCAT`, `SUBSTRING`, `TO_LOWER`, `STARTS_WITH` | 값 가공. 조건에 쓰면 pushdown 여부를 profile로 확인 |
| 형 변환 | `TO_STRING`, `TO_LONG`, `TO_DATETIME`, `TO_IP` | index마다 타입이 다른 필드를 맞출 때 |
| IP, 다중 값 | `CIDR_MATCH`, `MV_COUNT`, `MV_FIRST` | 대역 조건, 배열 필드 다루기 |

**문서와 값의 개수를 구분하세요.** 9.6.0에서 세 문서에 각각 `["a","b","c"]`, `["a"]`를 넣거나 `tag`를 생략했습니다. [두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries) 모두 `COUNT(*)`는 3, `COUNT(tag)`는 4였습니다. `exists`로 `tag`가 있는 문서만 세면 2건입니다. [COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count)에 필드를 주면 한 문서가 여러 값을 기여할 수 있습니다. 수집 누락을 볼 때는 먼저 어떤 ID를 한 건으로 셀지 정하세요.

## 필터와 검색은 다르다

ES|QL에는 문서를 찾는 방법이 두 가지 있습니다([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).

- **필터**: `==`, `IN`, `<`, `LIKE`, `CIDR_MATCH` 같은 비교. 맞는지 아닌지만 정합니다.
- **검색 함수**: `MATCH`(연산자 `:`), `MATCH_PHRASE`, `QSTR`, `KQL`. 필드의 analyzer와 synonym을 쓰고, 점수를 계산할 수 있습니다. `MATCH`, `QSTR`, `KQL`은 9.1에서 GA가 됐습니다([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)).

| 함수 | Query DSL에서 대응하는 것 | 쓰임 |
| --- | --- | --- |
| `MATCH(field, "q", {options})`, `field : "q"` | `match` | 단어 검색. `operator`, `fuzziness`, `minimum_should_match` 같은 옵션 |
| `MATCH_PHRASE(field, "q")` | `match_phrase` | 순서가 맞는 구 검색 |
| `QSTR("...")` | `query_string` | Lucene 문법 |
| `KQL("...")` | `kql` | KQL 문법. Kibana 검색창의 조건을 그대로 옮길 때 |

### 점수는 요청해야 계산한다

`METADATA _score`가 없으면 `MATCH`도 필터로만 동작합니다. 관련도 순서가 필요하면 `METADATA _score`를 붙이고 `SORT _score DESC`로 정렬합니다.

```sql
FROM lab-logs METADATA _score
| WHERE MATCH(message, "connection pool exhausted")
| SORT _score DESC
| KEEP _score, message
| LIMIT 10
```

실측에서 `METADATA _score` 없이 같은 조건을 쓰면 점수 열 없이 문서만 나왔고, 붙이면 `_score`가 3.0으로 나왔습니다. `match_only_text`는 점수가 상수라 모든 문서가 같은 값입니다.

### 검색 함수는 앞쪽에 둔다

검색 함수는 `FROM` 바로 뒤의 `WHERE`나 그 근처에 있어야 합니다. 뒤로 가면 검증 오류가 납니다([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position)).
실측에서 `EVAL` 뒤의 `MATCH`는 통과했고, `STATS` 뒤의 `MATCH`는 `[MATCH] function cannot be used after STATS` 오류가 났습니다. `LIMIT` 뒤에서도 같은 오류가 났습니다.

index가 없는 값(`EVAL`로 계산한 열, `STATS` 결과)을 `MATCH`로 찾는 runtime search는 9.5에서 preview, 9.6에서 GA입니다([Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)). 쓸 때는 열의 타입을 먼저 봅니다. `CONCAT` 같은 문자열 함수는 `keyword`를 돌려주므로, 그 열에 건 `MATCH`는 값 전체가 같아야만 맞습니다. 단어 하나로 찾으려면 `TO_TEXT`로 `text`로 바꿉니다.

2026년 12월 18일 ECH 9.6.0에서 기존 여섯 조건에 사전 필터를 더해 다시 쟀습니다. 합성 로그 20만 건의 `message`는 모두 `request handled`이고 서비스 8개에 25,000건씩입니다. 모든 query는 `STATS c = COUNT(*)`로 끝납니다. 같은 index에서 순서를 바꿔 네 번씩 실행했고 첫 회도 포함했습니다.

| Query | 건수 | 회차별 시간(ms) | 중앙값(ms) |
| --- | ---: | --- | ---: |
| `WHERE service.name == "payment"` | 25,000 | 27, 9, 9, 8 | 9 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "payment")` | 0 | 879, 390, 382, 603 | 496.5 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "request handled payment")` | 25,000 | 737, 402, 392, 391 | 397 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment")` | 25,000 | 967, 872, 592, 598 | 735 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH_PHRASE(m, "handled payment")` | 25,000 | 710, 536, 527, 522 | 531.5 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment cart", {"operator": "OR"})` | 50,000 | 3079, 2048, 1596, 1368 | 1822 |
| `WHERE service.name == "payment"` 후 4행 실행 | 25,000 | 371, 167, 136, 139 | 153 |

먼저 건수를 봅니다. 2행은 네 번 모두 **0건**입니다. 빨라도 원하는 문서를 놓칩니다. 4행과 7행은 모두 25,000건이었고, 서비스 조건을 먼저 걸자 `documents_found`가 20만에서 25,000으로 줄었습니다. 중앙값은 **735ms에서 153ms**로 내려갔습니다. 여기서는 서비스명에만 payment가 들어갑니다. 다른 서비스의 메시지에도 payment가 나온다면 이 필터는 검색 범위를 바꿉니다. 서비스만 찾을 때는 1행으로 충분합니다.

`took`은 서버가 보고한 처리 시간입니다. 클라이언트 왕복 시간은 빠집니다. 중앙값은 네 값을 정렬한 뒤 가운데 두 값의 평균입니다. 4행은 592–967ms, 6행은 1,368–3,079ms로 흔들렸고 건수 편차와 부분 응답은 없었습니다. 실험 전후 데이터 노드가 3대에서 4대로 바뀌었고 종료 시 shard 2개가 이동 중이었습니다. 캐시와 배경 부하도 통제하지 못했습니다. 용량을 정할 때는 노드 구성이 안정된 상태에서 다시 잽니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-runtime.json)

0건이 오류 없이 나오므로 놓치기 쉽습니다. 문서가 밝힌 9.5의 제한도 함께 봅니다. `MATCH`와 `:`만 되고 `MATCH_PHRASE`는 안 됩니다. 위치 제한은 indexed field와 같고, option을 받지 않으며, 항상 standard analyzer로 분석하고, `_score`에 반영되지 않습니다.

9.6에서는 이 제한이 풀렸습니다. `MATCH_PHRASE`도 runtime search로 돌고, `STATS`, `LIMIT`, `FORK` 뒤에도 쓸 수 있으며, `operator`, `fuzziness` 같은 option이 indexed field와 같게 동작합니다. 값을 분석하는 analyzer는 열을 만드는 `TO_TEXT`의 `analyzer` option으로 정합니다(기본 standard). 점수는 index 통계가 없어 BM25가 아니고, 맞은 query term마다 `boost`(기본 1.0)를 더해 `_score`에 들어갑니다. 위 표의 `MATCH_PHRASE`와 `operator` 행은 9.6에서만 됩니다.

위치 제한과 option, analyzer는 12월 14일 ECH 9.6.0에서 문서 한 건으로 확인했습니다. `message`(`text`)는 `connection pool exhausted`, `svc`(`keyword`)는 `a`입니다. 요청은 [`labs/search/console/03-esql-runtime-search-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql-runtime-search-96.console)에 있습니다.

| query | 결과 |
| --- | --- |
| `STATS c = COUNT(*) BY message \| WHERE MATCH(message, "pool")` | 오류. indexed field 대상은 `STATS` 뒤에 쓸 수 없음 |
| `STATS c = COUNT(*) BY svc, m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1행 |
| `LIMIT 5 \| WHERE MATCH(message, "pool")` | 오류 |
| `LIMIT 5 \| EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |
| `EVAL m = CONCAT(message, " ", svc) \| WHERE MATCH(m, "pool")` | 0건 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |

같은 `m = TO_TEXT(CONCAT(message, " ", svc))`에서 `MATCH_PHRASE(m, "pool exhausted")`는 맞고 `"exhausted pool"`은 맞지 않았습니다. `MATCH(m, "pool missing")`은 맞았지만 `operator: AND`를 주면 맞지 않았고, `MATCH(m, "pol", {"fuzziness": 1})`은 맞았습니다. `MATCH(m, "pool exhausted pool")`의 `_score`는 3.0이었습니다. `TO_TEXT`에 `{"analyzer": "english"}`를 주면 `Pools`가 들어간 값이 `MATCH(..., "pool")`에 맞았습니다. mapping된 필드에 바로 `TO_TEXT(message, {"analyzer": "english"})`를 쓰면 이 option을 지원하지 않는다는 400 오류가 납니다.

9.6에서도 indexed field에 거는 `MATCH`는 `STATS`, `LIMIT` 앞에 둬야 합니다. 그 뒤에서 찾으려면 `TO_TEXT`로 만든 열을 씁니다. `CONCAT`만 한 열은 여전히 `keyword`라 0건이 오류 없이 나옵니다. 그리고 `MATCH`, `MATCH_PHRASE`는 `WHERE`와 `STATS`(또는 `EVAL` 안의 [`SCORE()`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/score), 9.3부터 preview)에서만 쓸 수 있습니다. `EVAL p = MATCH_PHRASE(m, "pool exhausted")`처럼 맞았는지를 열로 만들려고 하면 9.6.0에서 400 오류가 났습니다.

자주 쓰는 조합이면 `copy_to`나 multi-field로 색인해 두는 편이 빠릅니다.

## 문자열 찾기: LIKE 대 검색 함수

같은 단어를 세 가지로 찾았습니다. 건수는 모두 같았습니다.

| 필드 타입 | `LIKE "*pool exhausted*"` | `MATCH(..., {"operator":"AND"})` | `MATCH_PHRASE` |
| --- | --- | --- | --- |
| `match_only_text`(100만 건) | 6,218ms | 25ms | 3,507ms |
| `text`(30만 건) | 597ms | 14ms | 10ms |

- `LIKE`는 단어 검색에 쓰지 않습니다. `text` 필드에서도 `MATCH`보다 40배 이상 느렸습니다. 9.0부터 `LIKE`도 Lucene으로 내려가지만 앞이 열린 와일드카드는 inverted index를 효율적으로 쓰지 못합니다(같은 문서).
- `match_only_text`의 `MATCH_PHRASE`는 위치 정보가 없어 `_source`를 읽어 확인하므로 느립니다([match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)). 로그 data stream의 기본 `message`가 이 타입이므로, 구 검색이 잦은 필드라면 [02](../02-query-dsl/#mapping이-검색을-바꾸는-지점)처럼 mapping을 다시 봅니다.

## Lucene pushdown

`WHERE`의 조건이 Lucene query로 바뀌어 내려가면 맞지 않는 문서를 아예 읽지 않습니다. `keyword`, 숫자, `date`, `ip`, geo 타입의 조건이 대상입니다([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#filter-early-with-where)).

내려갔는지는 `profile: true` 응답의 operator 이름으로 봅니다. `LuceneSourceOperator`나 `LuceneCountOperator`에 query가 붙어 있으면 Lucene에서 거른 경우이고, `FilterOperator`가 따로 있으면 행을 읽은 뒤 거른 경우입니다.

```console
# 필드를 그대로 비교: LuceneCountOperator만 나옴
POST _query
{
  "query": """FROM lab-logs | WHERE service.name == "payment" | STATS c = COUNT(*)""",
  "profile": true
}

# 계산한 열에 조건: LuceneSourceOperator, ValuesSourceReaderOperator, FilterOperator가 나옴
POST _query
{
  "query": """FROM lab-logs | EVAL s = CONCAT(service.name, "") | WHERE s == "payment" | STATS c = COUNT(*)""",
  "profile": true
}
```

operator 이름은 응답의 `profile.drivers[].operators[].operator`에 있습니다. 두 요청은 같은 건수를 돌려줍니다.

| 조건 | operator | took |
| --- | --- | --- |
| `service.name == "payment"` | `LuceneCountOperator` | 10ms |
| `log.level IN ("ERROR", "WARN")` | `LuceneCountOperator` | 11ms |
| `http.response.status_code >= 500` | `LuceneCountOperator` | 10ms |
| `CIDR_MATCH(host.ip, "10.0.0.0/25")` | `LuceneCountOperator` | 10ms |
| `service.name LIKE "pay*"` | `LuceneCountOperator` | 10ms |
| `TO_LOWER(service.name) == "payment"` | `LuceneCountOperator` | 10ms |
| `EVAL s = CONCAT(service.name, "") \| WHERE s == "payment"` | `LuceneSourceOperator` + `ValuesSourceReaderOperator` + `FilterOperator` | 113ms |

profile을 열지 않아도 Discover의 ES|QL 편집기 아래에 처리한 문서 수가 나옵니다. 조건에 맞는 문서 수보다 훨씬 크면 pushdown이 안 된 경우로 봅니다.

![Discover ES|QL 편집기 아래의 처리 문서 수. 계산한 열에 조건을 건 위쪽 query는 6만 건을 모두 읽었고, 필드를 그대로 비교한 아래쪽 query는 1건으로 끝났습니다(ECH 9.5.5 lab).](../../../assets/search/esql-documents-processed.jpg)

9.5.7에서는 `TO_LOWER`를 씌운 비교도 내려갔습니다. planner가 버전마다 좋아지므로, 어떤 함수가 내려가는지 외우기보다 profile로 확인하는 편이 정확합니다.
계산한 열에 조건을 거는 것은 내려가지 않았습니다. 필드 값을 그대로 비교할 수 있으면 `EVAL` 앞에서 거르고, 계산이 꼭 필요한 조건은 색인 시점에 필드로 만들어 둡니다.

## text 필드에서 생기는 차이

검색 함수를 쓰지 않으면 `text` 필드는 `keyword`처럼 동작합니다. 대소문자를 구분하고 전체 문자열이 같아야 합니다([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).
dynamic 기본 mapping(`text` + `.keyword`)으로 넣은 index에서 확인했습니다.

| 조건 | 결과 |
| --- | --- |
| `message == "pool exhausted"` | 0건 |
| `MATCH(message, "pool exhausted", {"operator":"AND"})` | 29,948건 |
| `host.name == "HOST-00007"` | 0건 |
| `host.name == "host-00007"` | 1,499건 |

값이 그대로 들어 있는 `keyword` 하위 필드가 있으면 planner가 그 필드로 바꿔 읽으므로 `message`와 `message.keyword`의 비용이 같습니다. 하위 필드가 없거나 `ignore_above`가 걸려 있으면 바꿔 읽지 못하고 `_source`를 읽습니다([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#prefer-fields-backed-by-doc-values)). dynamic 기본 mapping이 만드는 `.keyword`에는 `ignore_above: 256`이 있으므로, 이 경우는 `_source`를 읽는 쪽입니다. 같은 값을 자주 비교한다면 `keyword` 필드를 따로 명시 mapping합니다. 한국어 Nori 필드에서 같은 차이를 본 결과는 [04](../04-korean-analysis/#esql에서-nori-필드)에 있습니다.

## 공식 anti-pattern과 실측

공식 성능 가이드는 시간 범위, 이른 `WHERE`, `KEEP`이 가장 효과가 크다고 정리합니다([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#common-anti-patterns)). 그중 몇 가지를 재 봤습니다.

### KEEP과 LIMIT

| query | 열 | 행 | 응답 크기 | took |
| --- | --- | --- | --- | --- |
| `KEEP` 없음, `LIMIT 1000` | 22 | 1,000 | 428KB | 78ms |
| `KEEP` 4개 열, `LIMIT 1000` | 4 | 1,000 | 124KB | 57ms |
| `KEEP` 4개 열, `LIMIT 100` | 4 | 100 | 13KB | 23ms |

반환 행 수가 같아도 네 열만 남기자 응답이 428KB에서 124KB로 줄었습니다. 행 수를 늘리기 전에 호출하는 쪽에서 실제로 필요한 열부터 확인하세요.

일반 `FROM` 질의에서 [Elasticsearch 9.5.7](https://github.com/elastic/elasticsearch/blob/v9.5.7/x-pack/plugin/esql/src/main/java/org/elasticsearch/xpack/esql/analysis/AnalyzerSettings.java#L21-L51)은 `LIMIT`을 생략할 때의 기본값(1,000행)과 상한(10,000행)을 따로 둡니다. [격리된 9.6.0 환경에서 두 번](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.ko.md) 정렬된 10,003행을 요청했습니다. 두 번 모두 10,000행만 받았고 상한만 높이자 10,003행을 모두 받았습니다. 그래도 `LIMIT`을 생략하면 1,000행이었습니다. 응답이 커지면 직렬화 비용도 커질 수 있습니다. 시계열 집계의 별도 설정은 [LIMIT 문서](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)에서 확인하세요.

### 조건부 집계: CASE 대 집계별 WHERE

```sql
FROM lab-logs
| WHERE @timestamp > NOW() - 4 hours
| STATS total = COUNT(*),
        errors = COUNT(*) WHERE log.level == "ERROR",
        warns = COUNT(*) WHERE log.level == "WARN"
  BY service.name
```

[9.5.7의 회차별 중앙값](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_d.json)은 `CASE`와 `SUM` 조합이 193 / 121ms, 집계별 `WHERE`가 111.5 / 84ms였습니다. 두 회차 모두 후자가 빨랐습니다.

속도를 비교하기 전에 입력이 비어 있을 때의 값을 정하세요. [9.6.0 trial 단일 노드 두 회차](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation)에서 상태 코드 500, 503, 200과 코드가 없는 문서 한 건을 넣었습니다. 500 이상은 두 식 모두 2건이었습니다. 200만 남기면 둘 다 0이지만 404만 남겨 입력이 없어지면 그룹 없는 집계에서 `SUM(CASE(...))`은 `null`, 조건부 `COUNT(*)`는 0이었습니다. 경보에는 전체 행 수와 코드가 있는 행 수도 남겨야 수집 중단과 오류 0건을 구분할 수 있습니다.

### DISSECT 대 GROK

[두 회차의 중앙값](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_g.json)은 `DISSECT`가 1,764 / 1,714.5ms, `GROK`이 1,891.5 / 2,141ms였습니다. 이 실험은 필드 읽기와 파싱 시간을 분리하지 않았습니다. 형식이 다른 행을 섞어 누락된 필드를 먼저 비교하세요.

### 같은 집계를 Query DSL로

최근 4시간의 ERROR를 host별로 세는 상위 10개 집계는 Query DSL `terms` 집계가 4ms, ES|QL `STATS ... BY`가 19ms였습니다(request cache 끔). 단순한 상위 N개 집계를 짧은 주기로 반복해 부르는 애플리케이션이라면 Query DSL이 여전히 가볍습니다. 대신 `terms` 집계는 global ordinals를 쓰고, ES|QL `STATS BY`는 다른 grouping 구현을 쓰므로 eager global ordinals 설정의 효과도 Query DSL에만 있습니다([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed#_warm_up_global_ordinals)).

### 그 밖의 공식 권장

- `FROM *`처럼 넓은 패턴은 mapping을 찾는 데만 오래 걸립니다. 필요한 패턴만 씁니다.
- 고유값이 많은 필드(`url.full`, 문서 ID, 날짜 원값)로 `STATS BY`를 하면 bucket이 수백만 개가 되어 circuit breaker에 걸립니다. 시간은 `DATE_TRUNC`나 `BUCKET`으로 묶습니다.
- `LOOKUP JOIN` 앞에서 거르고, lookup index는 작게 유지합니다.
- 시계열 data stream은 `FROM` 대신 `TS`를 씁니다(9.4 GA).
- 대략적인 값이면 되는 dashboard 집계는 approximate `STATS`(9.4 preview)를 검토합니다.

## 자주 쓰는 query 묶음

로그 분석에서 반복해서 쓰는 query 형태입니다. 모두 시간 범위와 `WHERE`를 먼저 두고, 필요한 열만 남깁니다. Discover의 ES|QL 편집기에는 `query` 안의 내용만 붙여 넣습니다.

### 서비스별 오류율

집계별 `WHERE`로 전체 건수와 오류 건수를 한 번에 셉니다.

```console
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 15 minutes
    | STATS total = COUNT(*), errors = COUNT(*) WHERE log.level == "ERROR" BY service.name
    | EVAL error_rate = ROUND(errors * 100.0 / total, 2)
    | SORT error_rate DESC
    | LIMIT 10
  """
}
```

### 5분 단위 추이

`BUCKET`에 간격을 주면 그 간격으로 시각을 묶습니다. 고유값이 많은 원래 시각으로 `BY`를 하지 않습니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 3 hours AND log.level == "ERROR"
| STATS errors = COUNT(*) BY bucket = BUCKET(@timestamp, 5 minutes)
| SORT bucket
```

### 비슷한 메시지끼리 묶기

`CATEGORIZE`(9.1 GA)는 숫자와 ID가 달라도 같은 형태의 메시지를 한 묶음으로 셉니다. 처음 보는 오류가 어떤 종류인지 볼 때 씁니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
| STATS c = COUNT(*) BY pattern = CATEGORIZE(message)
| SORT c DESC
| LIMIT 10
```

lab에서는 `.*?connection.+?pool.+?exhausted.+?for.+?datasource...` 같은 pattern과 건수가 나왔습니다. `active=447`처럼 매번 다른 값은 pattern에서 빠집니다.

### 행을 남긴 채 그룹 값 붙이기

host가 그 서비스 오류에서 차지하는 비율을 구합니다. `INLINE STATS`(9.3 GA)는 행을 줄이지 않고 그룹 합계를 열로 붙입니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
| STATS host_errors = COUNT(*) BY service.name, host.name
| INLINE STATS service_errors = SUM(host_errors) BY service.name
| EVAL share = ROUND(host_errors * 100.0 / service_errors, 1)
| SORT share DESC
| LIMIT 10
```

### 메시지에서 값을 뽑아 분위수 구하기

파싱 전에 `MATCH`와 `WHERE`로 행을 줄입니다. 위에서 본 대로 읽는 행 수가 시간을 정합니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND service.name == "payment" AND MATCH(message, "completed")
| DISSECT message "%{verb} %{path} completed status=%{status} duration=%{duration}ms user=%{user}"
| EVAL duration_ms = TO_LONG(duration)
| STATS p50 = PERCENTILE(duration_ms, 50), p95 = PERCENTILE(duration_ms, 95), n = COUNT(*) BY verb
```

### 담당 팀 붙이기

`LOOKUP JOIN`(9.1 GA)은 `index.mode: lookup`인 index와 붙입니다. 공식 권장대로 lookup index는 작게 두고, 집계로 행을 줄인 뒤 붙입니다. 조인할 행이 적어집니다.

```console
PUT lab-service-owners
{
  "settings": { "index.mode": "lookup" },
  "mappings": { "properties": { "service.name": { "type": "keyword" }, "team": { "type": "keyword" }, "oncall": { "type": "keyword" } } }
}

POST lab-service-owners/_bulk?refresh=true
{ "index": {} }
{ "service.name": "payment", "team": "pay-platform", "oncall": "pay-oncall" }
{ "index": {} }
{ "service.name": "checkout", "team": "commerce", "oncall": "commerce-oncall" }

POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
    | STATS errors = COUNT(*) BY service.name
    | LOOKUP JOIN lab-service-owners ON service.name
    | SORT errors DESC
    | KEEP service.name, team, oncall, errors
  """
}
```

lookup index에 없는 서비스는 행이 빠지지 않고 `team`, `oncall`이 `null`로 나왔습니다. 담당이 정해지지 않은 서비스를 찾는 데도 씁니다.

## 느린 query 찾기

| 도구 | 상태 | 쓰임 |
| --- | --- | --- |
| Discover와 dashboard의 Inspect | GA | 보낸 query와 `took`. Kibana 렌더링 시간과 구분 |
| `profile: true` | GA | operator별 시간과 pushdown 여부. 형식은 바뀔 수 있어 자동화에 쓰지 않음 |
| Query activity | 9.4 preview | 실행 중인 ES\|QL, DSL, EQL, SQL을 보고 취소 |
| Query logging | 9.4 preview | 기준 시간을 넘은 query를 data stream에 기록. 9.1부터는 ES\|QL 전용 파일 로그도 있음 |

![Discover Inspect의 Statistics 탭. 처리한 문서 수와 Elasticsearch가 query를 처리한 시간을 Kibana가 그린 시간과 나눠 봅니다.](../../../assets/search/esql-inspect-statistics.jpg)

![Query activity 화면. 실행 중인 query를 언어와 상관없이 보고, 오른쪽 버튼으로 취소합니다.](../../../assets/search/query-activity.jpg)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**반환 행이 줄어든 ES|QL 실행은 같은 작업의 성능 비교에서 제외하세요.**

예를 들어 집계 앞에 LIMIT을 두면 집계 대상 자체가 줄어듭니다. 같은 입력에서 필터 위치와 필드 타입을 대조하고 반환 행과 집계값을 맞춘 뒤 실행 계획과 시간을 비교하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 텍스트에서 단어 찾기 | `LIKE` 대신 `MATCH`, 순서가 중요하면 `MATCH_PHRASE` |
| 관련도 순서가 필요함 | `FROM ... METADATA _score`와 `SORT _score DESC` |
| `text` 필드를 `==`로 비교함 | `MATCH`나 `KQL()`로 바꾸거나 `.keyword`를 명시 |
| 조건이 계산한 열에 걸림 | 원 필드로 조건을 바꿀 수 있으면 `EVAL` 앞에서 거름. 아니면 색인 시점에 필드로 |
| 조건부 집계 | 빈 입력을 0으로 셀 때는 조건부 `COUNT(*)`를 검토하고 전체 행 수도 표시 |
| 결과를 Kibana나 API로 돌려받음 | `KEEP`으로 필요한 열만, `LIMIT`은 필요한 만큼만 |
| 같은 상위 N개 집계를 자주 호출하는 앱 | Query DSL `terms` 집계와 request cache를 먼저 검토 |
| 느린지 아닌지 판단이 안 됨 | `profile: true`로 `FilterOperator`, `ValuesSourceReaderOperator`가 어디에 있는지 봄 |

## 참고 문서

- [Optimize ES|QL query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
