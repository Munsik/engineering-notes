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
tags: [search]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

메시지와 서비스명을 합친 열에서 ES|QL로 `payment`를 찾았습니다. 실험에서는 `payment` 서비스의 로그만 먼저 남기자 실행 시간이 줄었습니다. `cart`가 남긴 `payment failed`도 찾아야 한다면 이 변경을 적용해도 될까요?

:::note[정정 · 2026년 12월 21일]
같은 건수만으로 검색 결과가 같다고 볼 수 없습니다. 조건부 집계의 빈 입력, 파싱 시간, 점수와 상위 10개 집계의 비교 범위를 원본에 맞게 좁혔습니다.
:::

:::note[기준]
- Elasticsearch와 Kibana 9.5.x가 기준입니다. 9.6.0 실측은 따로 표시했습니다. 2026년 12월 21일 공식 문서에서 Stack 기준 기능 상태와 제약을 대조했습니다. 자체 운영과 Elastic Cloud Hosted(ECH)를 다룹니다. 여러 index의 문서 식별과 라우팅 조건은 2026년 12월 23일에 확인했습니다.
- [기존 실험 A–G](https://github.com/Munsik/engineering-notes/tree/main/labs/search/esql)는 로컬 9.5.7 단일 노드(Basic, vCPU 1개, heap 1GB, 보안 끔)에서 실행했습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/run.py)와 같은 노드에서 연속으로 잰 두 회차의 요약이 남아 있습니다. F는 조건별로 한 번씩 기록했습니다. [공통 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/search/common.py)는 ES|QL 응답에 `took`이 없으면 왕복 시간을 씁니다. 개별 시간과 대체 여부, C·D·E·G의 정확한 시작·종료 시각을 확인할 수 없어 당시 시간으로 속도를 비교하지 않습니다.
- 당시 [로그 생성기](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen)로 만든 합성 로그는 `lab-logs` 100만 건(`message`는 `match_only_text`), `lab-map-dynamic` 30만 건(`text`)이었습니다. 아래의 소규모 대조에는 별도 입력을 썼습니다.
- [실험 H](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_h.json)는 ECH 9.5.5의 단일 실행 기록입니다. [Dev Tools 예제](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql.console)는 본문과 시간 범위, 행 수, 담당 팀 예시가 일부 다릅니다. 생성·삭제 요청은 이름이 겹치지 않는 격리 환경에서만 실행하세요.
- ECH 9.6.0의 20만 건 시간 표는 2026년 12월 18일 기록입니다. 12월 14일 한 문서로 시험한 옵션과 분석기는 별도로 다룹니다.
- **12월 27일 로컬 대조**에는 9.5.7과 9.6.0에서 버전별로 새 Basic 단일 노드 두 곳씩을 썼습니다. 각 노드는 CPU 1개, 메모리 2,600 MiB, heap 1 GiB입니다. 별도 표시가 없으면 네 회차의 결과가 같았습니다. 노드당 각 조건은 한 번씩 실행했고 예열이나 캐시 초기화는 하지 않았습니다. 문서와 집계값을 비교하는 실험입니다. [한국어 계획](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/PLAN.ko.md) · [영어 계획](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/PLAN.md) · [요청과 응답](https://github.com/Munsik/engineering-notes/tree/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/captures)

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

2026년 12월 27일에 확인한 공식 구독표의 ES|QL 항목에는 자체 운영 Basic과 ECH Standard가 포함됩니다. [CHANGE_POINT](https://www.elastic.co/docs/reference/query-languages/esql/commands/change-point)와 [CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize)에는 Platinum 라이선스가 필요합니다. GA는 구독 등급을 뜻하지 않습니다. `RERANK`와 `COMPLETION`은 여기서 실행하지 않았습니다. 사용할 추론 서비스의 구독 조건과 호출 비용은 [자체 운영](https://www.elastic.co/subscriptions) 또는 [ECH](https://www.elastic.co/subscriptions/cloud) 기준으로 확인하세요.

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

[기존 F](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_f.json)에서는 점수를 요청할 때 검색어도 바꿨습니다. 12월 27일에는 뒤의 문자열 실험에 쓴 여섯 문서에서 검색어를 `pool`로 고정했습니다. `text`와 `match_only_text` 모두 `METADATA _score` 요청 여부와 관계없이 a부터 e까지 다섯 건이 일치했습니다. 점수를 요청하면 다섯 건 모두 양수였습니다. 이 결과로 점수 계산 비용이나 순위의 품질을 판단할 수 없습니다.

### 검색 함수는 앞쪽에 둔다

색인된 필드의 검색 함수는 `FROM`에 가까운 `WHERE`에 둡니다. 사이에 어떤 명령이 오는지가 중요합니다([위치 제약](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position)).
로컬 대조에서 `EVAL x = 1` 뒤의 `MATCH(message, "pool")`도 두 mapping에서 원래 필드인 `message`를 검색해 a부터 e까지 찾았습니다. `match_only_text`에서 `message`로 묶은 `STATS` 뒤에 같은 검색을 두면 HTTP 400이었습니다. 한 문서로 따로 확인한 H에서도 색인된 `message`를 대상으로 한 `MATCH`는 `STATS` 뒤와 `LIMIT` 뒤에서 각각 거절됐습니다.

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

두 회차 모두 `WHERE MATCH(message, "payment")`는 B와 C를 찾았습니다. 이 조건을 `WHERE service.name == "payment"`로 **교체**하자 A와 C가 나왔습니다. 2건이라는 숫자는 같지만 `cart`의 장애 B가 일반 요청 A로 바뀌었습니다. 결제 서비스가 남긴 모든 로그가 목적이라면 A와 C가 맞습니다.

서비스 조건을 **추가**하면 어떤 문서가 남을까요? 12월 27일 로컬 대조에서는 같은 세 문서를 넣고 매번 ID 목록과 건수를 따로 조회했습니다. 조건을 교체하면 이번에도 B·C가 A·C로 바뀌었고 원래 조건으로 돌리면 B·C가 돌아왔습니다.

- **메시지**를 검색하면 B와 C가 나왔습니다. 서비스 조건을 추가하면 C만 남았고 필터를 빼자 B와 C가 돌아왔습니다.
- 시간 표 4행처럼 **메시지와 서비스명을 합친 열**을 검색하면 세 문서 모두 나왔습니다. A에도 서비스명으로 `payment`가 들어갑니다. 7행처럼 서비스로 먼저 거르면 A와 C가 남았고 필터를 빼자 세 문서가 모두 돌아왔습니다.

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

12월 27일 로컬 HTTP 기록 560개 중 ES|QL 요청은 380개입니다. 모두 `allow_partial_results=false`를 지정했습니다. 성공한 368개는 모두 `is_partial=false`였고 나머지 12개는 위치 제약으로 예상한 HTTP 400이었습니다. 기본 한도 1,000행을 적용한다는 경고가 160개 응답에 붙었습니다. 이 중 156개는 한 행짜리 집계였고 4개는 앞서 센 거절 응답이었습니다. 경고만으로 잘림 여부를 판단할 수 없습니다.

원본과 시간 범위를 고정하세요. 부분 응답이면 비교를 멈추고, 문서 목록이 반환 한도에 닿으면 두 식 모두 한도보다 적은 행을 반환하도록 시간 범위를 겹치지 않게 나누세요. 필수 문서가 양쪽에서 모두 빠지면 두 결과만 비교해서는 놓칩니다. 구간마다 기대 목록과 두 결과를 대조해 문서별 누락·추가 횟수와 필드 값이 없는 문서를 기록한 뒤 [핵심 판단](#key-takeaway)을 적용하세요.

시간 표 2행은 9.6.0에서 측정했습니다. [`CONCAT`의 반환 타입](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/string-functions/concat)은 `keyword`라서 `payment`만으로는 `request handled payment`와 일치하지 않습니다.

**ECH 9.5.5에서 0건이 나온 이유는 확인 필요**

[ECH 9.5.5의 H](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/results/exp_h.json)에서 `pool`은 `message`에서 1건, `m = CONCAT(message, " ", svc)`에서 0건이었습니다. [코드](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/run.py#L166-L180)에 있는 전체 값 검색과 `TO_TEXT` 대조는 당시 기록에 없습니다.

로컬 9.5.7과 9.6.0에서는 `message`가 `connection pool exhausted`, `svc`가 `a`인 한 문서를 썼습니다. `pool`은 색인한 메시지에서 1건, 결합한 `keyword`에서 0건이었습니다. 결합한 값 전체인 `connection pool exhausted a`는 1건이었습니다. 결합한 열을 `TO_TEXT`로 바꾸면 `pool`은 1건, `absent`는 0건이었습니다. 다시 결합한 `keyword`에서 `pool`을 찾으면 0건이었습니다. 이 대조로 당시 ECH에서 빠진 두 응답까지 알 수는 없습니다.

[9.5의 runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)는 `MATCH`와 `:`만 지원합니다. 위치 제한은 색인된 필드와 같고 option을 받지 않습니다. `text`는 standard analyzer로 분석하며 검색 결과는 `_score`에 반영되지 않습니다.

9.6에서는 계산한 열에 `MATCH_PHRASE`와 `MATCH`를 쓸 수 있습니다. `text` 식을 검색하는 `MATCH`는 `operator`, `fuzziness`도 받습니다. `STATS`, `LIMIT`, `FORK` 뒤에서 계산한 열을 검색할 수 있지만 `FUSE` 뒤에서는 안 됩니다. `TO_TEXT`의 기본 analyzer는 `standard`입니다.

`METADATA _score`를 요청하면 `text` 식에 대한 `MATCH`는 일치한 검색어마다 `boost`(기본 1.0)를 더합니다. 같은 검색어를 반복해도 각각 셉니다. `MATCH_PHRASE`는 구가 맞은 행에 한 번 더합니다. `FORK`나 하위 query를 둔 `FROM` 뒤에서는 검색을 각 갈래로 넘기지 못하면 필터만 적용되고 점수는 더하지 않습니다.

12월 14일 ECH 9.6.0의 [콘솔 요청](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql-runtime-search-96.console)에는 결과 주석만 남았습니다. 12월 27일의 [별도 로컬 재실행](https://github.com/Munsik/engineering-notes/tree/6ae484a397009ebaa9c7ce9e75d103f4b0e76d14/labs/search/esql/rerun-local)에서 새 9.6.0 노드 두 곳에 각각 두 번씩 보냈습니다. 매번 17개 중 13개가 성공하고 4개는 HTTP 400으로 거절됐습니다. 아래는 주석과 일치한 로컬 결과입니다. `message`(`text`)는 `connection pool exhausted`, `svc`(`keyword`)는 `a`입니다. 이 재실행의 라이선스 조회 기록은 비어 있습니다.

| query | 결과 |
| --- | --- |
| `STATS c = COUNT(*) BY message \| WHERE MATCH(message, "pool")` | 오류. indexed field 대상은 `STATS` 뒤에 쓸 수 없음 |
| `STATS c = COUNT(*) BY svc, m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1행 |
| `LIMIT 5 \| WHERE MATCH(message, "pool")` | 오류 |
| `LIMIT 5 \| EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |
| `EVAL m = CONCAT(message, " ", svc) \| WHERE MATCH(m, "pool")` | 0건 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1건 |

계산한 `text` 열에서 `MATCH_PHRASE`는 `pool exhausted`를 찾았고 역순 구는 찾지 못했습니다. `MATCH`로 `pool missing`을 검색하면 기본 OR에서는 일치했고 AND에서는 일치하지 않았습니다. `pol`에 `fuzziness: 1`을 주면 일치했습니다. `pool exhausted pool`의 점수는 3.0이었습니다.

콘솔의 `english` 예제는 이미 `pool`이 있는 메시지에 `Pools`를 붙여 어간 추출의 효과를 가릴 수 있습니다. 색인한 `text` 필드에 `TO_TEXT(message, {"analyzer":"english"})`를 적용한 요청은 HTTP 400이었습니다. 별도로 상수 `Pools`만 변환해 `pool`을 찾자 두 노드의 두 회차 모두 `standard`와 `english`에서 0건이었습니다.

12월 27일 Basic 대조 중 **9.6.0 두 노드**에만 `title`이 `Pools`, `description`이 `available`인 한 문서를 넣었습니다. [Analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze)에서 `Pools`의 토큰은 `standard`가 `pools`, `english`가 `pool`이었습니다. 아래는 각 식을 `TO_TEXT`로 변환할 때 분석기를 지정하고, 변환한 열에서 `MATCH`로 단수와 복수를 따로 찾은 건수입니다.

| 변환할 값 | `standard`로 변환 후 `pool` / `pools` | `english`로 변환 후 `pool` / `pools` |
| --- | --- | --- |
| `"Pools"` | 0 / 1 | 0 / 1 |
| `CONCAT(title, " ", description)` | 0 / 1 | 1 / 1 |
| `CONCAT(title, "")` | 0 / 1 | 1 / 1 |

첫째와 셋째 식의 문자열은 같아도 `english`에서 단수 검색 결과가 달랐습니다. 상수나 토큰만으로 필드에서 만든 식의 동작을 예측하지 마세요. 쓰려는 식을 그대로 시험하세요. 차이가 난 내부 원인은 확인하지 않았습니다.

색인된 `message`를 그대로 그룹 키로 쓰거나 `text`에 다시 `TO_TEXT`를 적용하면 필드의 성격이 유지돼 위치 제약을 받습니다. `WHERE`에서 계산한 열을 검색하는 경우와 `EVAL`에서 [SCORE()](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/score)로 점수를 구하는 경우도 구분하세요. 후자는 9.3부터 preview입니다.

같은 조합을 자주 찾는다면 색인 시점에 별도 필드를 만드는 비용과 조회 시간, 검색 결과를 함께 비교하세요.

## 문자열 찾기: LIKE 대 검색 함수

기존 [A](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_a.json)에서는 세 조건의 건수가 같았지만 두 index의 크기가 달랐습니다. 12월 27일에는 다음 여섯 메시지를 두 mapping에 똑같이 넣었습니다. a는 `connection pool exhausted`, b는 `exhausted pool`, c는 `POOL exhausted now`, d는 `pool almost exhausted`, e는 `pool healthy`, f는 `request handled`입니다.

| `message` mapping | `LIKE "*pool exhausted*"` | `MATCH` 두 단어 AND | `MATCH_PHRASE` | `LIKE` 원복 |
| --- | --- | --- | --- | --- |
| `match_only_text` | a | a b c d | a c | a |
| `text` | a | a b c d | a c | a |

- `LIKE`는 문자열 패턴, `MATCH`의 AND는 두 단어, `MATCH_PHRASE`는 분석한 구를 찾습니다. 예를 들어 표준 분석기에서 `exhausted pool`은 이 중 AND에만 맞습니다. [8.18과 9.0부터](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) `LIKE`도 Lucene으로 넘길 수 있지만 앞에 와일드카드를 붙이면 여전히 비용이 클 수 있습니다.
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)에는 위치 정보가 없어 구를 확인할 때 `_source`를 읽습니다. 표는 일치한 ID를 보여 줍니다. 두 mapping의 비용 차이는 별도로 측정하세요. [02](../02-query-dsl/#mapping이-검색을-바꾸는-지점)에서 mapping을 비교하는 방법을 확인하세요.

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

[기존 B](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_b.json)에는 실행 계획의 일부가 남았습니다. 12월 27일에는 별도 문서 a부터 e까지에 `payment`, `Payment`, `payroll`, `cart`, `payment`를 차례로 넣었습니다. 아래는 ID 조회와 별도로 같은 조건으로 집계한 `profile.drivers[].operators[].operator` 중 일부입니다. 실행 계획을 요청한 집계와 요청하지 않은 집계 모두 ID 개수와 같았습니다.

| 조건 | 집계의 주요 연산자 | 일치한 ID |
| --- | --- | --- |
| `service.name == "payment"` | `LuceneCountOperator` | a e |
| `log.level IN ("ERROR", "WARN")` | `LuceneCountOperator` | a c d |
| `http.response.status_code >= 500` | `LuceneCountOperator` | a c |
| `CIDR_MATCH(host.ip, "10.0.0.0/25")` | `LuceneCountOperator` | a b |
| `service.name LIKE "pay*"` | `LuceneCountOperator` | a c e |
| `TO_LOWER(service.name) == "payment"` | `LuceneCountOperator` | a b e |
| `EVAL s = CONCAT(service.name, "") \| WHERE s == "payment"` | `LuceneSourceOperator` + `ValuesSourceReaderOperator` + `EvalOperator` + `FilterOperator` | a e |

Discover의 처리 문서 수는 단서입니다. 집계값과 차이가 크면 실행 계획을 열어 후속 필터를 확인하세요.

처리한 문서 수만으로 어느 query가 더 빠른지 알 수 없습니다. 로컬 집계에서는 `CONCAT`으로 바꿔도 ID는 a·e였지만 계산과 필터가 보였습니다. 직접 비교로 돌리면 a·e와 `LuceneCountOperator`가 다시 나왔습니다. 다른 데이터나 버전에서도 같은 실행 계획이 나오는지는 다시 확인하세요.
`TO_LOWER`에서도 `LuceneCountOperator`가 보였습니다. 하지만 이 함수를 빼면 `Payment`인 b가 빠집니다. 같은 연산자가 보인다는 이유로 함수를 제거하지 마세요.

## text 필드에서 생기는 차이

검색 함수를 쓰지 않으면 `text` 필드는 `keyword`처럼 동작합니다. 대소문자를 구분하고 전체 문자열이 같아야 합니다([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).
12월 27일 F에서는 앞의 여섯 메시지를 썼습니다. 기본 동적 mapping에서 `message`와 `host.name`은 모두 `text`이고 `.keyword` 하위 필드가 있었습니다. a의 호스트명은 `host-00007`입니다.

| 조건 | 일치한 ID |
| --- | --- |
| `message == "pool exhausted"` | 없음 |
| `message == "connection pool exhausted"` | a |
| `MATCH(message, "pool exhausted", {"operator":"AND"})` | a b c d |
| `host.name == "HOST-00007"` | 없음 |
| `host.name == "host-00007"` | a |

원래 값을 그대로 담는 하위 필드가 있으면 [실행 계획](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#prefer-fields-backed-by-doc-values)에서 그 필드의 doc values를 대신 읽을 수 있습니다. [기본 dynamic mapping](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)의 `.keyword`에는 `ignore_above: 256`이 있습니다. 이 경우 원래 `text` 값을 읽으려면 `_source`에 접근합니다. 직접 `.keyword`를 지정하면 256자를 넘는 값이 검색에서 빠질 수 있습니다. 한국어 분석은 [04](../04-korean-analysis/#esql에서-nori-필드)에서 대조합니다.

## 공식 anti-pattern과 실측

[공식 성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#common-anti-patterns)는 넓은 시간 범위, 필터 누락, 불필요한 열 반환을 지연 원인으로 꼽습니다.

### KEEP과 LIMIT

12월 27일 C·D·E에서는 합성 문서 87건을 썼습니다. 2026년 11월 29일 UTC 10시부터 14시 직전까지 85건 중 ERROR가 81건입니다. 나머지 두 건은 시작 1ms 전과 종료 시각의 ERROR입니다. C는 구간 안의 ERROR를 `@timestamp` 내림차순, `row_key` 오름차순으로 정렬했습니다. 아래 두 버전의 수치는 각각 두 회차의 JSON 바이트 수입니다.

| 조건 | 열 | 행 | 9.5.7 | 9.6.0 |
| --- | --- | --- | --- | --- |
| 전체, `LIMIT 10` | 6 | 10 | 1,402 / 1,402 | 1,449 / 1,449 |
| `KEEP`, `LIMIT 10` | 4 | 10 | 1,030 / 1,030 | 1,076 / 1,075 |
| `KEEP`, `LIMIT 5` | 4 | 5 | 748 / 748 | 793 / 795 |
| `KEEP`, `LIMIT 10` 원복 | 4 | 10 | 1,029 / 1,030 | 1,076 / 1,075 |

[기존 C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_c.json)처럼 메타데이터를 포함한 전체 응답을 Python의 `json.dumps`로 다시 직렬화해 UTF-8 바이트 수를 쟀습니다. 실제 전송량은 확인하지 않았습니다. 처음 두 조건과 원복에서 `h13-11`부터 `h13-02`까지의 행 키·시각·호스트·로그 수준이 모두 같았습니다. 호출자가 네 열만 쓰는 경우에만 두 결과를 같은 작업으로 비교하세요. 한도를 5로 줄이면 `h13-07`까지만 남습니다. 열 건이 필요한 화면이라면 비교를 중지하세요.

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

[기존 D](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_d.json)에서는 9.5.7에서 두 식을 회차마다 각각 10번 실행했습니다. 서버 처리 시간(`took`)의 회차별 중앙값은 `CASE`와 `SUM` 조합이 193 / 121ms, 집계별 `WHERE`가 111.5 / 84ms였습니다. 저장한 표본은 `auth` 한 그룹뿐입니다. 두 식 모두 전체 125,099건, 오류 7,589건, 경고 15,078건을 셌습니다. 시간 차이만으로 다른 그룹의 결과까지 같았는지는 알 수 없습니다.

12월 27일에는 위 예시의 상대 시각을 C와 같은 고정 구간으로 바꿔 전체 85건의 ID를 확인했습니다. `CASE`와 `SUM` 조합, 집계별 `WHERE`, 원래 조합으로 돌아간 뒤의 값이 모두 같았습니다. 전체·오류·경고 순서로 `auth`는 2·0·0건, `cart`는 38·37·1건, `payment`는 45·44·1건입니다.

[9.6.0 trial 단일 노드 두 회차](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation)에서는 500, 503, 200과 코드가 없는 문서 한 건을 넣었습니다. 그룹 없이 500 이상을 세자 두 식 모두 2건이었습니다. 200만 남기거나 코드 없는 문서만 남기면 두 식 모두 0이었습니다. 404만 남겨 입력이 비면 `SUM(CASE(...))`은 `null`, 조건부 `COUNT(*)`는 0이었습니다.

경보에는 전체 행 수와 코드가 있는 행 수도 표시하세요. 그룹별 집계에서 서비스 행 자체가 없으면 예상 서비스 목록과 마지막 수집 시각부터 대조합니다.

### DISSECT 대 GROK

[기존 G](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_g.json)에서는 9.5.7에서 파서별로 회차당 8번 실행했습니다. `took`의 회차별 중앙값은 `DISSECT`가 1,764 / 1,714.5ms, `GROK`이 1,891.5 / 2,141ms였습니다. 필드를 읽는 시간도 포함합니다. 저장한 집계에서 상태 값이 있는 행은 모두 12,536건이었습니다. 추출한 값이 같은지는 이 건수로 알 수 없습니다.

12월 27일에는 같은 시간 구간에 별도의 `payment` 로그 네 건을 넣었습니다. `DISSECT`와 `GROK` 모두 두 메시지에서 메서드·경로·상태·소요 시간(ms)·사용자를 각각 `GET /p 200 31 uma`, `POST /cart 503 7 jin`으로 읽었습니다.

첫 메시지의 상태만 `BAD`로 바꾸면 `DISSECT`는 문자열을 그대로 읽지만 상태에 숫자를 요구한 `GROK`은 다섯 값이 모두 `null`이었습니다. 형식 밖의 네 번째 메시지는 두 패턴 모두 다섯 값이 `null`이었습니다. `DISSECT`, `GROK`, `DISSECT` 순으로 상태가 있는 행은 3·2·3건입니다. 필요한 형식과 값부터 확인하세요.

### Query DSL과 상위 10개 그룹 비교

[기존 E](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_e.json)는 1위만 남았고 시작 조건도 DSL은 `gte`, ES|QL은 `>`로 달랐습니다. 12월 27일에는 단일 shard에서 각 조건의 ERROR 전체 ID 목록과 호스트별 상위 10개 집계를 대조했습니다. 두 방식 모두 건수 내림차순, 동률이면 호스트명 오름차순으로 정렬했습니다. 네 조건 각각에서 DSL과 ES|QL의 ID와 순위별 건수가 모두 일치했습니다.

| 시간 조건 | 전체 ERROR | 10위 | 상위 10개 밖의 ERROR |
| --- | --- | --- | --- |
| 시작 포함, 끝 제외 | 81 | `h03` 3건 | 6 |
| 양쪽 제외 | 80 | `h04` 3건 | 5 |
| 양쪽 포함 | 82 | `h03` 3건 | 7 |
| 시작 포함, 끝 제외로 원복 | 81 | `h03` 3건 | 6 |

시작 시각의 `h03-00`을 빼자 10위 동률이 깨졌습니다. 반대로 종료 시각의 한 건을 추가하면 상위 10개는 그대로여도 집계 대상이 달라집니다. 여러 shard의 [terms 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)는 건수가 근사값일 수 있습니다. 여기서는 DSL 요청에만 `request_cache=false`를 지정했습니다. 시간을 비교하려면 [요청 캐시](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)의 적용 조건부터 맞추세요.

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
| Discover와 dashboard의 Inspect | [성능 가이드](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) | 보낸 query와 서버 `took`을 확인합니다. 화면의 요청 시간을 렌더링 시간으로 해석하지 마세요. |
| `profile: true` | 응답 형식 변경 가능 | operator별 처리 시간과 필터 위치 조사 |
| [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) | 9.4 preview | 조회에는 클러스터 `monitor`와 Kibana Query activity 읽기 권한, 취소 요청에는 클러스터 `manage`와 Query activity 전체 권한이 필요합니다. |
| [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) | 9.4 preview, 9.6 GA | 기본값은 꺼짐. 활성화하면 설정한 시간 기준을 충족한 요청을 조정 노드의 `*_querylog.json`에 기록합니다. data stream 수집은 따로 설정합니다. 기존 [ES\|QL 파일 로그](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-log)는 9.1 GA입니다. |

Query logging은 기존 ES|QL 파일 로그를 대체합니다. 비동기 기록이 부하를 감당하지 못하면 일부 항목이 빠질 수 있습니다. 원래 요청 수는 별도 기록과 대조하세요.

느린 요청을 조사할 때는 query와 조회 구간, 처리한 문서 수, 서버의 `took`, Kibana에 표시된 요청 시간을 함께 남기세요. 아직 실행 중이라면 Query activity에서 어떤 작업인지 확인하고 담당자와 취소 여부를 결정하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**반환 행이 줄었다면 빨라져도 같은 작업의 성능 개선으로 인정하지 마세요.**

다른 서비스가 남긴 결제 오류까지 필요하다면 `payment` 서비스로 먼저 거르지 마세요. 메시지에서 `payment`를 찾으면 `cart`의 결제 오류 B와 `payment`의 결제 오류 C가 남습니다. 여기에 서비스 조건을 더하면 B가 빠지고 C만 남습니다. 메시지 조건을 서비스 조건으로 바꾸면 정상 요청 A와 C가 남습니다. 두 건이라는 합계는 같아도 필요한 오류 하나를 놓칩니다.

먼저 포함할 로그와 제외할 로그를 적고 입력과 시간 범위를 고정하세요. 한 클러스터의 기본 라우팅에서는 집계 전 `(_index, _id)`별 횟수를 기대 목록과 대조하세요. 부분 응답이거나 목록이 반환 한도에 닿으면 비교를 멈추세요. 두 결과 모두 기대 목록과 맞고 반환 행과 집계값까지 같을 때만 실행 계획과 시간을 비교하세요.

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
