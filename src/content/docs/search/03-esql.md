---
title: "ES|QL 검색 성능 개선과 Lucene에 조건을 넘기는 기준"
description: "같은 결과를 내는 조건이라도 Lucene에서 먼저 걸러낼 수 있는지에 따라 ES|QL이 처리할 문서 수가 달라질 수 있습니다. 필드 타입과 검색 함수를 확인하고 같은 데이터에서 실행 시간을 비교합니다."
related:
  - search/01-query-languages
  - operations/05-slow-cluster
  - ingest/06-flow-dashboard
sidebar:
  label: 03. ES|QL
  order: 3
---

메시지와 서비스명을 합친 열에서 ES|QL로 `payment`를 찾았습니다. 실험에서는 `payment` 서비스의 로그만 먼저 남기자 실행 시간이 줄었습니다. `cart`가 남긴 `payment failed`도 찾아야 한다면 이 변경을 적용해도 될까요?

:::note[정정 · 2026년 12월 21일]
같은 건수만으로 검색 결과가 같다고 볼 수 없습니다. 조건부 집계의 빈 입력, 파싱 시간, 점수와 상위 10개 집계의 비교 범위를 원본에 맞게 좁혔습니다.
:::

:::note[기준]
- Elasticsearch와 Kibana 9.5.x가 기준입니다. 9.6.0 실측은 따로 표시했습니다. 2026년 12월 21일 공식 문서에서 Stack 기준 기능 상태와 제약을 대조했습니다. 자체 운영과 Elastic Cloud Hosted(ECH)를 다룹니다. 여러 index의 문서 식별과 라우팅 조건은 2026년 12월 23일에 확인했습니다.
- [실험 A–G](https://github.com/Munsik/engineering-notes/tree/main/labs/search/esql)는 로컬 9.5.7 단일 노드(Basic, vCPU 1개, JVM heap 1GB, 보안 끔)에서 실행했습니다. 시간 표의 두 값은 같은 노드에서 연달아 실행한 두 회차 각각의 중앙값입니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/run.py)는 회차마다 A·B·D는 2회 예열 후 10회, C는 2회 후 15회, E는 3회 후 15회, G는 1회 후 8회 측정합니다. [공통 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/common.py)는 ES|QL 응답에 `took`이 없으면 왕복 시간을 씁니다. 개별 시간과 대체 여부는 남지 않아 과거 요약값으로만 봅니다. C·D·E·G는 실행 시각 기준 최근 4시간(`NOW() - 4 hours`)을 조건으로 써 경계 시각이 기록되지 않았습니다.
- 데이터: synthetic 로그 100만 건(`lab-logs`, 명시 mapping, `message`는 `match_only_text`)과 30만 건(`lab-map-dynamic`, dynamic 기본 mapping, `message`는 `text`). 생성기는 [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen)입니다.
- [실험 H](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_h.json)는 ECH 9.5.5의 동작 기록입니다. [Dev Tools 예제](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql.console)는 본문과 시간 범위, 행 수, 담당 팀 예시가 일부 다릅니다. 생성·삭제 요청은 이름이 겹치지 않는 격리 환경에서만 실행하세요.
- runtime search의 9.6 동작은 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 다시 확인했습니다. 20만 건 표는 12월 18일 재측정 값이고, option과 analyzer는 문서 한 건으로 따로 확인했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[핵심 판단](#key-takeaway)

## 주요 command

[명령 목록](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)에서 자주 쓰는 기능을 골랐습니다. 버전은 Stack의 정식 출시(GA) 기준입니다. [검색 기능표](https://www.elastic.co/docs/solutions/search/esql-for-search)의 첫 지원 버전에는 미리 보기가 포함됩니다.

| 묶음 | command | 쓰임 | 9.x 상태 |
| --- | --- | --- | --- |
| 데이터 소스 | `FROM` | index, data stream, alias에서 읽기. `METADATA _score, _index`로 메타 필드를 같이 읽음 | GA |
| | [`TS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) | 시계열 index에서 시계열 집계 함수 사용 | 9.4 GA(9.2, 9.3 preview) |
| | [`PROMQL`](https://www.elastic.co/docs/reference/query-languages/esql/commands/promql) | Prometheus 문법으로 시계열 조회 | 9.5 GA(9.4 preview) |
| 거르기와 고르기 | `WHERE`, `KEEP`, `DROP`, `RENAME`, `LIMIT`, `SORT` | 행과 열 줄이기, 정렬 | GA |
| 계산 | `EVAL` | 새 열 계산 | GA |
| 집계 | `STATS ... BY` | 그룹 집계. 집계마다 `WHERE`를 붙일 수 있음 | GA |
| | [`INLINE STATS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/inlinestats-by) | 행을 유지한 채 그룹 집계 값을 붙임 | 9.3 GA(9.2 preview) |
| 파싱 | `DISSECT`, `GROK` | 문자열에서 필드 추출 | GA |
| 붙이기 | `ENRICH` | enrich policy로 값 붙이기 | GA |
| | [`LOOKUP JOIN`](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join) | `lookup` mode index와 조인 | 9.1 GA(9.0 preview) |
| 다중 값 | `MV_EXPAND` | 배열을 행으로 펼침 | GA |
| 검색 결과 다루기 | [`FORK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fork) | 같은 입력으로 여러 갈래 실행 | 9.4 GA |
| | [`FUSE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fuse) | 여러 갈래의 결과를 합쳐 점수 계산 | 9.5 GA |
| | [`RERANK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/rerank) | inference endpoint로 다시 순위 매김 | 9.4 GA |
| | [`COMPLETION`](https://www.elastic.co/docs/reference/query-languages/esql/commands/completion) | LLM 호출 | 9.3 GA |
| 분석 | `CHANGE_POINT` | 변화 지점 찾기(Platinum 필요) | 9.2 GA |
| | [`SAMPLE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/sample) | 무작위 표본 | 9.5 GA |

2026년 12월 23일에 확인한 공식 구독표의 ES|QL 항목에는 자체 운영 Basic과 ECH Standard가 포함됩니다. [CHANGE_POINT](https://www.elastic.co/docs/reference/query-languages/esql/commands/change-point)와 [CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize)에는 Platinum 라이선스가 필요합니다. GA는 구독 등급을 뜻하지 않습니다. `RERANK`와 `COMPLETION`은 여기서 실행하지 않았습니다. 사용할 추론 서비스의 구독 조건과 호출 비용은 [자체 운영](https://www.elastic.co/subscriptions) 또는 [ECH](https://www.elastic.co/subscriptions/cloud) 기준으로 확인하세요.

### 자주 쓰는 함수

command 안에서 쓰는 함수 중 검색과 집계에 자주 나오는 함수입니다. 전체 목록은 [Functions and operators](https://www.elastic.co/docs/reference/query-languages/esql/esql-functions-operators)에 있습니다.

| 묶음 | 함수 | 쓰임 |
| --- | --- | --- |
| 검색 | `MATCH`(`:`), `MATCH_PHRASE`, `QSTR`, `KQL` | 필드 타입과 analyzer에 따라 단어나 값 전체를 검색 |
| 시간 | `NOW()`, `DATE_TRUNC`, [`TRANGE`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/date-time-functions/trange)(9.3 GA) | 시간 범위와 시간 단위 묶기. `WHERE TRANGE(1h)`처럼 범위를 짧게 씀 |
| 그룹 | `BUCKET`, `CATEGORIZE`(9.1 GA, Platinum 필요) | 시간·숫자 구간이나 비슷한 로그 형식으로 묶기 |
| 집계 | `COUNT`, `COUNT_DISTINCT`, `SUM`, `AVG`, `PERCENTILE`, `VALUES`, `TOP` | `STATS` 안에서 씀. [`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)는 근사값 |
| 조건 | `CASE`, `COALESCE` | 조건에 따라 값 고르기, null 대체 |
| 문자열 | `CONCAT`, `SUBSTRING`, `TO_LOWER`, `STARTS_WITH` | 값 가공. 조건에 쓰면 pushdown 여부를 profile로 확인 |
| 형 변환 | `TO_STRING`, `TO_LONG`, `TO_DATETIME`, `TO_IP` | index마다 타입이 다른 필드를 맞출 때 |
| IP, 다중 값 | `CIDR_MATCH`, `MV_COUNT`, `MV_FIRST` | 대역 조건, 배열 필드 다루기 |

**문서와 값의 개수를 구분하세요.** 9.6.0에서 세 문서에 각각 `["a","b","c"]`, `["a"]`를 넣거나 `tag`를 생략했습니다. [두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries) 모두 `COUNT(*)`는 3, `COUNT(tag)`는 4였습니다. `exists`로 `tag`에 색인된 값이 있는 문서만 세면 2건입니다. [COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count)에 필드를 주면 한 문서가 여러 값을 기여할 수 있습니다. 수집 누락을 볼 때는 먼저 어떤 ID를 한 건으로 셀지 정하세요.

## 필터와 검색은 다르다

[ES|QL 검색](https://www.elastic.co/docs/solutions/search/esql-for-search)에서 조건을 고를 때는 값 전체가 같아야 하는지, 분석한 단어가 들어 있으면 되는지 구분하세요.

- **필터**: `==`, `IN`, `<`, `LIKE`, `CIDR_MATCH` 같은 비교. 맞는지 아닌지만 정합니다.
- **검색 함수**: `MATCH`(연산자 `:`), `MATCH_PHRASE`, `QSTR`, `KQL`. 필드에 설정한 analyzer와 동의어 규칙을 적용할 수 있고 점수도 요청할 수 있습니다. `MATCH`, `QSTR`, `KQL`은 9.1에서 GA가 됐습니다([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)).

| 함수 | Query DSL에서 대응하는 것 | 쓰임 |
| --- | --- | --- |
| `MATCH(field, "q", {options})`, `field : "q"` | `match` | 단어 검색. `operator`, `fuzziness`, `minimum_should_match` 같은 옵션 |
| `MATCH_PHRASE(field, "q")` | `match_phrase` | 순서가 맞는 구 검색 |
| `QSTR("...")` | `query_string` | Lucene 문법 |
| `KQL("...")` | `kql` | Kibana 검색창의 KQL 조건. 옮긴 뒤 대상 필드와 결과를 확인 |

### 관련도 순 정렬

`WHERE MATCH(...)`로 걸러낸 결과를 관련도 순으로 보려면 `METADATA _score`를 요청하고 `SORT _score DESC`로 정렬합니다.

```sql
FROM lab-logs METADATA _score
| WHERE MATCH(message, "connection pool exhausted")
| SORT _score DESC
| KEEP _score, message
| LIMIT 10
```

[실험 F](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_f.json)는 `pool`로 메시지만 조회한 요청과 `connection pool exhausted`로 점수까지 요청한 결과를 한 건씩 남겼습니다. 후자의 점수는 3.0입니다. 검색어와 반환 열이 모두 달라 이 값으로 전체 문서의 점수 분포나 점수 계산 비용은 알 수 없습니다.

### 검색 함수는 앞쪽에 둔다

색인된 필드의 검색 함수는 `FROM`에 가까운 `WHERE`에 둡니다. 사이에 어떤 명령이 오는지가 중요합니다([위치 제약](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position)).
한 번 실행한 9.5.7 실험 F에서 `EVAL x = 1` 뒤의 `MATCH(message, "pool")`은 원래 필드인 `message`를 검색해 100,110건을 찾았습니다. `STATS`로 묶은 `message`를 검색하면 오류가 났습니다. 한 번 실행한 ECH 9.5.5 실험 H에서도 `STATS`와 `LIMIT` 뒤의 검색이 각각 거절됐습니다.

index가 없는 값(`EVAL`로 계산한 열, `STATS` 결과)을 `MATCH`로 찾는 runtime search는 9.5에서 preview, 9.6에서 GA입니다([Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)). 쓸 때는 열의 타입을 먼저 봅니다. `CONCAT` 같은 문자열 함수는 `keyword`를 돌려주므로, 그 열에 건 `MATCH`는 값 전체가 같아야만 맞습니다. 단어 하나로 찾으려면 `TO_TEXT`를 써서 `text`로 바꿉니다.

2026년 12월 18일 ECH 9.6.0에서 사전 필터의 영향을 측정했습니다. 합성 로그 20만 건의 `message`는 모두 `request handled`이고 서비스 8개에 25,000건씩입니다. 각 query는 `STATS c = COUNT(*)`로 끝납니다. 같은 index에서 순서를 바꿔 네 번씩 실행했고 첫 회도 포함했습니다. 4행에 서비스 필터를 추가하면 어떤 문서가 제외될지 먼저 예상해 보세요.

| Query | 건수 | 회차별 시간(ms) | 중앙값(ms) |
| --- | ---: | --- | ---: |
| `WHERE service.name == "payment"` | 25,000 | 27, 9, 9, 8 | 9 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "payment")` | 0 | 879, 390, 382, 603 | 496.5 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "request handled payment")` | 25,000 | 737, 402, 392, 391 | 397 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment")` | 25,000 | 967, 872, 592, 598 | 735 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH_PHRASE(m, "handled payment")` | 25,000 | 710, 536, 527, 522 | 531.5 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment cart", {"operator": "OR"})` | 50,000 | 3079, 2048, 1596, 1368 | 1822 |
| `WHERE service.name == "payment"` 후 4행 실행 | 25,000 | 371, 167, 136, 139 | 153 |

2행은 네 번 모두 0건입니다. 4행과 7행은 한 행씩 반환했고 집계값은 25,000으로 같았습니다. 이 입력에서 `payment`는 서비스명에만 있으므로 두 식이 같은 문서를 셀 것으로 예상합니다. 사전 필터를 추가하자 `documents_found`는 200,000에서 25,000으로, 중앙값은 735ms에서 153ms로 줄었습니다. 원본에는 문서 ID가 없어 두 집합의 일치 여부를 직접 대조하지 못했습니다.

`took`은 서버가 보고한 처리 시간입니다. 클라이언트 왕복 시간은 빠집니다. 중앙값은 네 값을 정렬한 뒤 가운데 두 값의 평균입니다. 4행은 592–967ms, 6행은 1,368–3,079ms로 흔들렸고 건수 편차와 부분 응답은 없었습니다. 실험 전후 데이터 노드가 3대에서 4대로 바뀌었고 종료 시 shard 2개가 이동 중이었습니다. 캐시와 배경 부하도 통제하지 못했습니다. 용량을 정할 때는 노드 구성이 안정된 상태에서 다시 잽니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-runtime.json)

예를 들어 `cart` 서비스의 메시지가 `payment failed`라면 4행은 그 문서를 찾지만 7행은 놓칩니다. 7행은 4행에 조건을 하나 더 붙이므로 같은 입력에서 새 문서가 추가되지는 않습니다. 서비스명만 찾으려면 1행이면 됩니다.

조건을 **교체**하면 건수가 그대로여도 문서가 바뀔 수 있습니다. Elasticsearch 9.6.0 Trial에서 [합성 문서 세 건을 같은 index에 넣어 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/d0e4e16af9b91b70e506a4bf4f7f6635423d29db/labs/editorial-103/membership-and-score). `service.name`은 `keyword`, `message`는 표준 분석기를 쓰는 `text`입니다.

| `_id` | `service.name` | `message` |
| --- | --- | --- |
| A | payment | request handled |
| B | cart | payment failed |
| C | payment | payment failed |

두 회차 모두 `WHERE MATCH(message, "payment")`는 B와 C를 찾았습니다. 이 조건을 `WHERE service.name == "payment"`로 **교체**하자 A와 C가 나왔습니다. 2건이라는 숫자는 같지만 `cart`의 장애 B가 일반 요청 A로 바뀌었습니다.

서비스 조건을 **추가**하면 어떤 문서가 남을까요? 다음은 같은 세 문서에 두 가지 검색을 적용했을 때의 예상 결과입니다. 세 문서 실험에서는 이 두 조합을 실행하지 않았습니다.

- **메시지**에서 단어를 찾으면 B와 C가 일치합니다. 서비스 조건을 추가하면 C만 남습니다.
- 시간 표 4행처럼 **메시지와 서비스명을 합친 열**에서는 세 문서 모두 일치합니다. A에도 서비스명으로 `payment`가 들어가기 때문입니다. 7행처럼 서비스 조건을 추가하면 A와 C가 남습니다.

[여러 index](https://www.elastic.co/docs/reference/query-languages/esql/commands/from)를 함께 검색하면 `_id`까지 같아도 문서가 바뀔 수 있습니다. 한 클러스터에서 기본 라우팅을 쓰고 `message`는 `text`, `service.name`은 `keyword`로 설정해 두 건만 저장했습니다. 두 문서의 `_id`는 모두 `42`입니다.

- `logs-a`에는 `cart`가 남긴 `payment failed`가 있습니다.
- `logs-b`에는 `payment`가 남긴 `request handled`가 있습니다.

두 검색에서 각각 어느 문서가 남을지 먼저 예상해 보세요. 집계 전에 [index 이름과 문서 ID](https://www.elastic.co/docs/reference/query-languages/esql/esql-metadata-fields)를 함께 남기세요. 다음 식을 실행한 뒤 두 번째 줄만 `| WHERE service.name == "payment"`로 바꿔 비교하세요.

```sql
FROM logs-a,logs-b METADATA _index, _id
| WHERE MATCH(message, "payment")
| KEEP _index, _id
```

[Elasticsearch 9.6.0 Trial 단일 노드 두 곳](https://github.com/Munsik/engineering-notes/tree/e1a0c2ebab12df489f5a86caf045e8208e8ce30e/labs/editorial-103/index-and-filter)에서 같은 순서로 실행했습니다. 두 회차 모두 각 식은 `42` 한 건을 반환했습니다. 원래 검색으로 돌아가자 다시 `logs-a`가 나왔습니다. 메시지 검색에서 서비스 필터로 바꾸면 `(logs-a, 42)`가 빠지고 `(logs-b, 42)`가 들어옵니다. 다른 서비스가 기록한 결제 장애까지 찾아야 한다면 기존 검색을 유지하세요. 결제 서비스가 남긴 로그만 필요하다면 `(logs-b, 42)`가 맞습니다. [사용자 지정 라우팅](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)을 쓰면 같은 index의 다른 shard에도 같은 ID가 있을 수 있습니다. 이때는 index 안에서 ID가 고유한지 확인하기 전까지 이 쌍만으로 판단하지 마세요.

[ES|QL REST API](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest)의 `documents_found`는 작업량을 가늠하는 값입니다. 앞선 시간 표의 1행에서는 이 값이 1인데도 집계값은 25,000이었습니다. [부분 응답 여부](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)와 [반환 한도](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)는 따로 확인하세요. `is_partial`이 `false`여도 기본 설정에서 `LIMIT`을 생략하면 최대 1,000행만 받습니다.

원본과 시간 범위를 고정하세요. 부분 응답이면 비교를 멈추고, 문서 목록이 반환 한도에 닿으면 두 식 모두 한도보다 적은 행을 반환하도록 시간 범위를 겹치지 않게 나누세요. 필수 문서가 양쪽에서 모두 빠지면 두 결과만 비교해서는 놓칩니다. 구간마다 기대 목록과 두 결과를 대조해 문서별 누락·추가 횟수와 필드 값이 없는 문서를 기록한 뒤 [핵심 판단](#key-takeaway)을 적용하세요.

시간 표 2행은 9.6.0에서 측정했습니다. [`CONCAT`의 반환 타입](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/string-functions/concat)은 `keyword`라서 `payment`만으로는 `request handled payment`와 일치하지 않습니다.

**ECH 9.5.5에서 0건이 나온 이유는 확인 필요**

[실험 H](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/results/exp_h.json)에서 `pool`을 찾았을 때 `message`는 1건, `m = CONCAT(message, " ", svc)`는 0건이었습니다. [현재 코드](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/run.py#L166-L180)에 있는 전체 값 `connection pool exhausted a` 검색과 `TO_TEXT` 변환 후 검색은 당시 기록에 없습니다. 같은 문서 한 건으로 두 조건을 다시 실행하세요. 값 전체를 검색하거나 `TO_TEXT`로 변환한 뒤 `pool`을 검색하면 각각 1건이 예상됩니다. 어느 쪽이든 다르게 나오면 열 타입만으로 0건을 설명하기 어렵습니다.

[9.5의 runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)는 `MATCH`와 `:`만 지원합니다. 위치 제한은 색인된 필드와 같고 option을 받지 않습니다. `text`는 standard analyzer로 분석하며 검색 결과는 `_score`에 반영되지 않습니다.

9.6에서는 계산한 열에 `MATCH_PHRASE`와 `MATCH`를 쓸 수 있습니다. `text` 식을 검색하는 `MATCH`는 `operator`, `fuzziness`도 받습니다. `STATS`, `LIMIT`, `FORK` 뒤에서 계산한 열을 검색할 수 있지만 `FUSE` 뒤에서는 안 됩니다. `TO_TEXT`의 기본 analyzer는 `standard`입니다.

`METADATA _score`를 요청하면 `text` 식에 대한 `MATCH`는 일치한 검색어마다 `boost`(기본 1.0)를 더합니다. 같은 검색어를 반복해도 각각 셉니다. `MATCH_PHRASE`는 구가 맞은 행에 한 번 더합니다. `FORK`나 하위 query를 둔 `FROM` 뒤에서는 검색을 각 갈래로 넘기지 못하면 필터만 적용되고 점수는 더하지 않습니다.

위치 제한과 option, analyzer는 12월 14일 ECH 9.6.0에서 문서 한 건으로 시험했습니다. 아래 결과는 요청마다 남긴 주석에서 읽었습니다. ECH 실행의 원본 응답과 반복 기록은 없습니다. 2026-12-27 로컬 Elasticsearch 9.6.0 새 노드 두 곳에서 같은 요청을 두 번씩 보내자 17개 결과가 모두 주석과 같았고 오류는 모두 HTTP 400이었습니다([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/6ae484a397009ebaa9c7ce9e75d103f4b0e76d14/labs/search/esql/rerun-local)). `message`(`text`)는 `connection pool exhausted`, `svc`(`keyword`)는 `a`입니다. 요청은 [`labs/search/console/03-esql-runtime-search-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql-runtime-search-96.console)에 있습니다.

| query | 결과 |
| --- | --- |
| `STATS c = COUNT(*) BY message \| WHERE MATCH(message, "pool")` | 오류. indexed field 대상은 `STATS` 뒤에 쓸 수 없음 |
| `STATS c = COUNT(*) BY svc, m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1행 |
| `LIMIT 5 \| WHERE MATCH(message, "pool")` | 오류 |
| `LIMIT 5 \| EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |
| `EVAL m = CONCAT(message, " ", svc) \| WHERE MATCH(m, "pool")` | 0건 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |

계산한 `text` 열에서 `MATCH_PHRASE`는 `pool exhausted`를 찾았고 역순 구는 찾지 못했습니다. `MATCH`로 `pool missing`을 검색하면 기본 OR에서는 일치했고 AND에서는 일치하지 않았습니다. `pol`에 `fuzziness: 1`을 주면 일치했습니다. `pool exhausted pool`의 점수는 3.0이었습니다.

`english` analyzer 예제는 원래 `pool`이 든 메시지에 `Pools`를 붙였습니다. 이 입력으로는 어간 추출 때문에 검색됐는지 알 수 없습니다. 확인하려면 `Pools`만 있는 값을 `english`와 `standard`로 비교하세요. 원래의 `text` 필드에 `TO_TEXT(message, {"analyzer":"english"})`를 적용한 요청은 400 오류로 기록됐습니다. 로컬 9.6.0 두 노드에서 `TO_TEXT("Pools", {"analyzer":"english"})`와 `standard`로 만든 값에 `MATCH(s, "pool")`을 적용하자 두 번 모두 둘 다 0건이었습니다. 이 결과로는 어간 추출 때문에 검색됐다고 볼 수 없습니다. 상수로 만든 값이라 필드에서 만든 식과 같은지는 확인하지 않았습니다.

색인된 `message`를 그대로 그룹 키로 쓰거나 `text`에 다시 `TO_TEXT`를 적용하면 필드의 성격이 유지돼 위치 제약을 받습니다. `WHERE`에서 계산한 열을 검색하는 경우와 `EVAL`에서 [SCORE()](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/score)로 점수를 구하는 경우도 구분하세요. 후자는 9.3부터 preview입니다.

같은 조합을 자주 찾는다면 색인 시점에 별도 필드를 만드는 비용과 조회 시간, 검색 결과를 함께 비교하세요.

## 문자열 찾기: LIKE 대 검색 함수

[실험 A](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_a.json)의 각 회차에서 마지막으로 기록한 건수는 세 식 모두 `lab-logs` 100,110건, `lab-map-dynamic` 29,948건입니다. 시간은 회차별 중앙값(ms)입니다.

| 필드 타입 | `LIKE "*pool exhausted*"` | `MATCH(..., {"operator":"AND"})` | `MATCH_PHRASE` |
| --- | --- | --- | --- |
| `match_only_text`(100만 건) | 6,323 / 6,113 | 23 / 27 | 3,550 / 3,463.5 |
| `text`(30만 건) | 626 / 568 | 15 / 12.5 | 11.5 / 9 |

- `LIKE`는 문자열 패턴, `MATCH`의 AND는 두 단어, `MATCH_PHRASE`는 분석한 구를 찾습니다. 예를 들어 표준 분석기에서 `exhausted pool`은 이 중 AND에만 맞습니다. [8.18과 9.0부터](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) `LIKE`도 Lucene으로 넘길 수 있지만 앞에 와일드카드를 붙이면 여전히 비용이 클 수 있습니다.
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)에는 위치 정보가 없어 구를 확인할 때 `_source`를 읽습니다. 두 index의 문서 수도 달라 표의 행 간 차이를 필드 타입만의 효과로 볼 수 없습니다. [02](../02-query-dsl/#mapping이-검색을-바꾸는-지점)에서 mapping을 비교하는 방법을 확인하세요.

## Lucene pushdown

[Lucene pushdown](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#filter-early-with-where)은 Lucene이 처리할 수 있는 `WHERE` 조건을 검색 단계에서 적용해 뒤의 연산에 넘기는 행을 줄이는 최적화입니다. 이때 달라지는 것은 기존 조건을 실행하는 위치입니다. 앞선 시간 표 7행에서는 서비스 조건을 새로 추가해 검색 범위까지 좁혔습니다.

`profile: true`로 조건별 실행 계획을 대조하세요. `LuceneSourceOperator`가 있어도 일부 조건은 행을 읽은 뒤 `FilterOperator`에서 처리할 수 있습니다.

```console
# 필드를 그대로 비교하는 요청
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

[실험 B](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_b.json)에서 두 요청 모두 125,063건을 셌습니다. 아래 표에는 `profile.drivers[].operators[].operator` 중 구별에 필요한 이름만 적었습니다. 시간은 profile을 끈 별도 요청의 회차별 중앙값입니다.

| 조건 | 주요 operator | 시간(ms) |
| --- | --- | --- |
| `service.name == "payment"` | `LuceneCountOperator` | 7.5 / 12 |
| `log.level IN ("ERROR", "WARN")` | `LuceneCountOperator` | 9.5 / 11.5 |
| `http.response.status_code >= 500` | `LuceneCountOperator` | 9.5 / 10 |
| `CIDR_MATCH(host.ip, "10.0.0.0/25")` | `LuceneCountOperator` | 12 / 7.5 |
| `service.name LIKE "pay*"` | `LuceneCountOperator` | 11.5 / 9 |
| `TO_LOWER(service.name) == "payment"` | `LuceneCountOperator` | 9.5 / 9.5 |
| `EVAL s = CONCAT(service.name, "") \| WHERE s == "payment"` | `LuceneSourceOperator` + `ValuesSourceReaderOperator` + `FilterOperator` | 156 / 69 |

Discover의 처리 문서 수는 단서입니다. 집계값과 차이가 크면 실행 계획을 열어 후속 필터를 확인하세요.

![Discover ES|QL 편집기 아래의 처리 문서 수. 계산한 열에 조건을 건 위쪽 query는 60K, 아래쪽의 직접 비교는 1로 표시됩니다(ECH 9.5.5 lab).](../../../assets/search/esql-documents-processed.jpg)

이 9.5.7 기록에서는 `TO_LOWER`를 써도 `LuceneCountOperator`가 보였습니다. `CONCAT`을 쓰면 두 회차 모두 `FilterOperator`가 추가됐습니다.
`Payment`처럼 대문자가 섞여 있으면 `TO_LOWER`를 빼면서 결과가 달라질 수 있습니다. 함수 제거 전후에 같은 문서가 남는지 확인하세요.

## text 필드에서 생기는 차이

검색 함수를 쓰지 않으면 `text` 필드는 `keyword`처럼 동작합니다. 대소문자를 구분하고 전체 문자열이 같아야 합니다([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).
dynamic 기본 mapping(`text` + `.keyword`)으로 넣은 index에서 실험 F로 조건마다 한 번씩 확인했습니다.

| 조건 | 결과 |
| --- | --- |
| `message == "pool exhausted"` | 0건 |
| `MATCH(message, "pool exhausted", {"operator":"AND"})` | 29,948건 |
| `host.name == "HOST-00007"` | 0건 |
| `host.name == "host-00007"` | 1,499건 |

원래 값을 그대로 담는 하위 필드가 있으면 [실행 계획](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#prefer-fields-backed-by-doc-values)에서 그 필드의 doc values를 대신 읽을 수 있습니다. [기본 dynamic mapping](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)의 `.keyword`에는 `ignore_above: 256`이 있습니다. 이 경우 원래 `text` 값을 읽으려면 `_source`에 접근합니다. 직접 `.keyword`를 지정하면 256자를 넘는 값이 검색에서 빠질 수 있습니다. 한국어 분석은 [04](../04-korean-analysis/#esql에서-nori-필드)에서 대조합니다.

## 공식 anti-pattern과 실측

[공식 성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#common-anti-patterns)는 넓은 시간 범위, 필터 누락, 불필요한 열 반환을 지연 원인으로 꼽습니다.

### KEEP과 LIMIT

| query | 열 | 행 | JSON 크기(바이트) | 시간(ms) |
| --- | --- | --- | --- | --- |
| `KEEP` 없음, `LIMIT 1000` | 22 | 1,000 | 427,724 / 427,724 | 91 / 65 |
| `KEEP` 4개 열, `LIMIT 1000` | 4 | 1,000 | 124,253 / 124,253 | 62 / 51 |
| `KEEP` 4개 열, `LIMIT 100` | 4 | 100 | 12,663 / 12,664 | 25 / 21 |

[실험 C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_c.json)는 각 회차의 마지막 응답을 Python에서 JSON으로 다시 직렬화해 UTF-8 바이트 수를 쟀습니다. 실제 전송량은 확인하지 않았습니다. 1,000행을 유지하면서 열을 줄인 첫 두 행은 호출하는 쪽이 네 열만 쓸 때 비교하세요. 마지막 행에서는 반환 건수까지 바뀝니다.

일반 `FROM`의 [기본 반환량과 상한](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)은 각각 1,000행과 10,000행입니다. `TS`와 `PROMQL`에는 별도 설정이 있습니다. [9.6.0 격리 실험 두 회차](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.ko.md)([영문 절차](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md)) 모두 10,003행을 정렬해 요청했을 때 10,000행을 받았습니다. 상한만 10,003으로 높이면 명시한 10,003행을 받았고, `LIMIT`을 생략하면 여전히 1,000행이었습니다.

같은 입력에서 `LIMIT 5 | STATS total = COUNT(*)`와 `STATS total = COUNT(*) | LIMIT 5`는 각각 한 행을 돌려줬습니다. 두 회차 모두 앞 식은 5건, 뒤 식은 10,003건을 셌습니다. **반환 행이 같아도 집계값이 다르면 성능 비교를 멈추세요.** 운영 데이터에서 얼마나 걸릴지는 확인하지 않았습니다.

### 조건부 집계: CASE 대 집계별 WHERE

```sql
FROM lab-logs
| WHERE @timestamp > NOW() - 4 hours
| STATS total = COUNT(*),
        errors = COUNT(*) WHERE log.level == "ERROR",
        warns = COUNT(*) WHERE log.level == "WARN"
  BY service.name
```

[9.5.7의 회차별 중앙값](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_d.json)은 `CASE`와 `SUM` 조합이 193 / 121ms, 집계별 `WHERE`가 111.5 / 84ms였습니다. 두 회차 모두 후자가 빨랐습니다. 회차별 표본은 `auth` 한 그룹뿐입니다. 두 식 모두 전체 125,099건, 오류 7,589건, 경고 15,078건이었습니다. 다른 그룹의 값까지 같은지는 확인하지 못했습니다.

[9.6.0 trial 단일 노드 두 회차](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation)에서는 500, 503, 200과 코드가 없는 문서 한 건을 넣었습니다. 그룹 없이 500 이상을 세자 두 식 모두 2건이었습니다. 200만 남기거나 코드 없는 문서만 남기면 두 식 모두 0이었습니다. 404만 남겨 입력이 비면 `SUM(CASE(...))`은 `null`, 조건부 `COUNT(*)`는 0이었습니다.

경보에는 전체 행 수와 코드가 있는 행 수도 표시하세요. 그룹별 집계에서 서비스 행 자체가 없으면 예상 서비스 목록과 마지막 수집 시각부터 대조합니다.

### DISSECT 대 GROK

[두 회차의 중앙값](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_g.json)은 `DISSECT`가 1,764 / 1,714.5ms, `GROK`이 1,891.5 / 2,141ms였습니다. 이 실험은 필드 읽기와 파싱 시간을 분리하지 않았습니다. 형식이 다른 행을 섞어 누락된 필드를 먼저 비교하세요. 각 회차 마지막 응답에서 `st`가 `null`이 아닌 행은 모두 12,536건이었습니다. 추출값이 같은지는 이 기록으로 알 수 없습니다.

### Query DSL과 상위 10개 그룹 비교

[실험 E](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_e.json)는 요청 시각 기준 최근 4시간의 ERROR를 host별로 셌습니다. 회차별 중앙값은 Query DSL `terms`가 3 / 4ms, ES|QL `STATS`가 20 / 18ms였습니다. 두 회차 모두 1위는 `host-00171`의 345건입니다. 저장한 순위는 1위뿐이고 시작 시각도 DSL은 `gte`, ES|QL은 `>`로 달랐습니다. 따라서 어느 쪽이 같은 일을 더 빨리 했는지는 판단을 보류합니다.

다시 잴 때는 양쪽의 시작·종료 시각과 경계 포함 여부를 고정하고 동률 정렬 기준과 10개 그룹을 모두 맞추세요. 여러 shard의 [terms 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)는 건수가 근사값일 수 있습니다. 이 실험은 DSL 요청에만 `request_cache=false`를 지정했습니다. [request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)는 `now`가 들어간 요청 대부분에 적용되지 않습니다.

### 그 밖의 공식 권장

- `FROM *`처럼 넓은 패턴은 mapping을 찾는 데만 오래 걸립니다. 필요한 패턴만 씁니다.
- 고유값이 많은 필드로 `STATS BY`를 실행하면 메모리 사용량이 커져 circuit breaker가 작동할 수 있습니다. 시간은 `DATE_TRUNC`나 `BUCKET`으로 묶습니다.
- `LOOKUP JOIN` 앞에서 거르고, lookup index는 작게 유지합니다.
- 시계열 index에서 시계열 집계 함수를 쓰려면 `TS`를 사용합니다(9.4 GA).
- 오차를 허용하는 탐색용 dashboard라면 [근사 STATS](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-approximation)(9.4 preview, 9.5 GA)를 검토합니다. 자체 운영과 ECH에서는 Enterprise 구독이 필요합니다. 정확한 건수가 필요한 경보에는 쓰지 않습니다.

## 자주 쓰는 query 묶음

로그 분석에서 반복해서 쓰는 query 형태입니다. 모두 시간 범위와 `WHERE`를 먼저 두고, 필요한 열만 남깁니다. Discover의 ES|QL 편집기에는 `query` 안의 내용만 붙여 넣습니다.

### 서비스별 오류율

최근 15분을 10시 15분에 마감한다면 10시 정각은 포함하고 10시 15분은 다음 구간에 넣습니다. 시작 조건만 쓰면 시계가 빠른 서버가 보낸 10시 16분의 오류까지 들어옵니다. 아래 여섯 예제는 종료 시각을 제외합니다. 두 식을 비교할 때는 양쪽의 `NOW()`를 같은 고정 시각으로 바꾸고 늦게 도착한 행도 따로 확인하세요.

[합성 로그로 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/7d1aadec8d643ef0941cca76a15b4ff3a19f7264/labs/editorial-103/partial-results). Elasticsearch 9.6.0 Trial에서 00:00부터 00:15 UTC 직전까지 오류 한 건과 정상 한 건을 보냈습니다. 정상 행이 색인에 실패한 동안에는 종료 미만 조건에서 오류율이 1/1, 시작만 지정하면 3/3이었습니다. 복구 뒤에도 시작만 지정하면 00:15 정각과 1초 뒤의 오류까지 들어와 3/4입니다. 종료 미만 조건을 넣으면 1/2입니다. 한 서비스 안에서 비교하듯 그룹을 나누지 않고 시각을 고정했습니다.

서비스별로 최근 15분의 전체 로그 행 중 `ERROR` 행의 비율(%)을 구합니다. 복구 후 구간 안에 남은 두 행이 같은 서비스의 로그라고 가정해 보세요. `errors`에만 조건을 걸면 1/2입니다. `STATS` 앞에서 오류만 남기면 정상 행이 분모에서도 빠져 1/1이 됩니다.

오류 한 행과 정상 한 행이 한 요청에서 나왔는지, 서로 다른 요청에서 나왔는지는 이 집계로 알 수 없습니다. 요청 실패율을 구하려면 요청 ID별로 최종 결과를 확인한 뒤 실패한 요청 수를 전체 요청 수로 나누세요.

```console
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 15 minutes AND @timestamp < NOW()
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
| WHERE @timestamp >= NOW() - 3 hours AND @timestamp < NOW() AND log.level == "ERROR"
| STATS errors = COUNT(*) BY bucket = BUCKET(@timestamp, 5 minutes)
| SORT bucket
```

### 비슷한 메시지끼리 묶기

[CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize)(9.1 GA, Platinum 필요)는 비슷한 형식의 메시지를 묶습니다. 그룹 키 중 첫 번째에 한 번만 쓸 수 있습니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
| STATS c = COUNT(*) BY pattern = CATEGORIZE(message)
| SORT c DESC
| LIMIT 10
```

예를 들어 `connection pool exhausted`가 반복되면 대표 메시지와 그룹별 건수를 확인하세요. 서로 다른 원인이 같은 형식의 로그를 남길 수 있습니다.

### 행을 남긴 채 그룹 값 붙이기

서비스의 전체 오류 행 중 각 host의 오류 행이 차지하는 비율(%)을 구합니다. `INLINE STATS`(9.3 GA)는 각 행에 서비스 합계를 붙입니다. 요청이 많은 host가 상위에 올 수도 있으므로 요청량과 함께 봅니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
| STATS host_errors = COUNT(*) BY service.name, host.name
| INLINE STATS service_errors = SUM(host_errors) BY service.name
| EVAL share = ROUND(host_errors * 100.0 / service_errors, 1)
| SORT share DESC
| LIMIT 10
```

### 메시지에서 값을 뽑아 분위수 구하기

파싱 전에 `MATCH`로 행을 줄입니다. [PERCENTILE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/percentile)로 구한 p50과 p95는 HTTP 메서드별로 추출한 처리 시간(ms)의 50번째와 95번째 백분위수입니다. p95가 커지면 느린 요청의 경로를 살펴보세요. 분위수는 근삿값입니다.

`n`은 `MATCH`를 통과한 행을 그룹별로 셉니다. 이 중 처리 시간이 숫자로 남은 행 수(`parsed`)와 대조하세요. 느린 요청만 형식이 바뀌어 빠지면 p95가 낮아질 수 있습니다. 두 건수가 다르면 누락된 원문부터 확인하세요. 두 건수가 같을 때는 필터를 적용하기 전의 원문도 확인하세요. 형식이 바뀌어 `completed`가 사라진 로그는 두 집계에서 모두 빠집니다.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND service.name == "payment" AND MATCH(message, "completed")
| DISSECT message "%{verb} %{path} completed status=%{status} duration=%{duration}ms user=%{user}"
| EVAL duration_ms = TO_LONG(duration)
| STATS p50 = PERCENTILE(duration_ms, 50), p95 = PERCENTILE(duration_ms, 95), n = COUNT(*), parsed = COUNT(duration_ms) BY verb
```

### 담당 팀 붙이기

[LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)(9.1 GA)은 `index.mode: lookup`인 index의 열을 붙입니다. 이 예제는 서비스별로 집계한 뒤 담당자를 찾습니다. 빈 실습 환경에서 아래 적재 요청은 한 번만 실행하세요.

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
    | WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
    | STATS errors = COUNT(*) BY service.name
    | LOOKUP JOIN lab-service-owners ON service.name
    | SORT errors DESC
    | KEEP service.name, team, oncall, errors
  """
}
```

일치하는 서비스가 없으면 왼쪽 행은 남고 `team`, `oncall`은 `null`입니다. 담당자가 없다고 결론짓기 전에 키 누락과 다중 값을 점검하세요. 같은 서비스에 두 문서가 맞으면 두 행에 오류 건수가 반복돼 조인 뒤 합계가 부풀 수 있습니다.

## 느린 query 찾기

| 도구 | 상태와 참고 자료 | 쓰임 |
| --- | --- | --- |
| Discover와 dashboard의 Inspect | [성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) | 보낸 query와 서버의 `took`을 확인하고 Kibana 렌더링과 구분 |
| `profile: true` | 응답 형식 변경 가능 | operator별 처리 시간과 필터 위치 조사 |
| [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) | 9.4 preview | 조회는 클러스터 `monitor`와 Kibana 읽기, 취소는 `manage`와 전체 권한 필요 |
| [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) | 9.4 preview, 9.6 GA | 설정한 시간 이상 걸린 요청을 노드의 `*_querylog.json`에 기록. data stream 수집은 따로 설정. [ES\|QL 파일 로그](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-log)는 9.1 GA |

![Discover Inspect의 Statistics 탭. 처리한 문서 수와 Elasticsearch의 query 처리 시간(12ms)을 Kibana에 표시된 요청 시간(57ms)과 나눠 봅니다.](../../../assets/search/esql-inspect-statistics.jpg)

![Query activity 화면. 실행 중인 query를 언어와 상관없이 보고, 오른쪽 버튼으로 취소합니다.](../../../assets/search/query-activity.jpg)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**다른 서비스가 남긴 결제 오류까지 찾아야 한다면 서비스명으로 먼저 거르지 마세요.**

세 문서 실험의 두 회차 모두 메시지에서 `payment`를 찾으면 `cart`의 오류 B와 `payment`의 오류 C가 나왔습니다. 서비스명으로 조건을 교체하면 B 대신 일반 요청 A가 들어와 여전히 2건입니다. 결제 서비스가 남긴 로그 전체가 목적이라면 A와 C가 맞습니다. 메시지에도 `payment`가 있어야 한다면 두 조건을 함께 쓰세요. 이때 예상 결과는 C 한 건입니다.

먼저 `cart`의 `payment failed`처럼 빠져서는 안 되는 로그와 제외할 로그를 정하세요. 원본과 시간 범위를 고정하세요. 한 클러스터에서 기본 라우팅을 쓴다면 집계 전에 `(_index, _id)`별 횟수를 대조하세요. 부분 응답이거나 문서 목록이 반환 한도에 닿으면 비교를 멈추세요. 두 결과 모두 기대 목록과 일치하고 반환 행과 집계값이 같을 때만 실행 계획과 회차별 시간을 비교하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 텍스트에서 단어 찾기 | 개별 단어는 `MATCH`, 구는 `MATCH_PHRASE` |
| 관련도 순서가 필요함 | `FROM ... METADATA _score`와 `SORT _score DESC` |
| `text` 필드를 `==`로 비교함 | 전체 값이 필요하면 `.keyword`의 길이 제한을 확인. 단어 검색이면 `MATCH` |
| 계산한 열에 조건이 걸림 | 같은 문서를 같은 횟수로 찾을 때만 원래 필드로 먼저 거름 |
| 조건부 집계 | 빈 입력을 0으로 셀 때는 조건부 `COUNT(*)`를 검토하고 전체 행 수도 표시 |
| 결과를 Kibana나 API로 돌려받음 | `KEEP`으로 필요한 열만, `LIMIT`은 필요한 만큼만 |
| 같은 상위 N개 집계를 자주 호출하는 앱 | 시간 경계, 동률, 그룹별 건수와 캐시 적용 조건 대조 |
| 느린지 아닌지 판단이 안 됨 | `profile: true`로 `FilterOperator`, `ValuesSourceReaderOperator`가 어디에 있는지 봄 |

변경 기록에는 원래 query와 수정안, 고정한 시간 범위, 문서별 누락·추가 건수, 집계값, 회차별 시간과 보류 사유를 남기세요. 결과가 같아도 지연이 남으면 [검색 부하와 노드 상태](../../operations/05-slow-cluster/)를 대조하세요.

## 참고 문서

- [Optimize ES|QL query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
