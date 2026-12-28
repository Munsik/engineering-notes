---
title: "Elasticsearch bool query의 must·filter·should와 검색 비용"
description: "점수가 필요 없는 조건은 filter에 둡니다. bool에 must나 filter가 있으면 should의 기본 최소 일치 수는 0이므로 필수 조건이라면 명시합니다."
related:
  - search/01-query-languages
  - operations/06-expensive-queries
  - search/04-korean-analysis
sidebar:
  label: 02. Query DSL
  order: 2
tags: [search, performance]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

ERROR 또는 503을 찾는 검색에 결제 서비스 필터를 추가했더니 INFO 200까지 나타났습니다. 장애 후보만 남겨야 할까요? 결제 로그를 모두 보여 주되 장애 후보에 가점을 줘야 할까요? 이 예에서는 ERROR이거나 HTTP 상태 코드가 503이면 장애 후보로 봅니다.

:::note[정정 · 2026년 12월 19일]
현재 캐시 항목 수는 `cache_size`입니다. 이전 글은 누적 추가 횟수인 `cache_count`와 혼동했습니다. 숫자 ID 실험에서도 일반 조회 300건과 별도 프로파일링 101건을 구분하고 두 회차의 중앙값을 각각 적었습니다.
:::

:::note[기준]
- 2026년 12월 25일에 확인한 구독표에서 Query DSL은 [자체 관리형](https://www.elastic.co/subscriptions)의 Basic부터, [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)의 Standard부터 사용할 수 있습니다. Serverless는 시험하지 않았습니다. 아래 9.6.0 문서 ID 비교는 실험별로 Basic과 Trial을 구분했습니다.
- [이전 실험 A~G](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl)의 README에 따르면 로컬 9.5.7 Basic 단일 노드(vCPU 1개, heap 1GB, 보안 끔)를 썼습니다. A~D와 G는 합성 로그 100만 건(`lab-logs`, primary shard 1개, 강제 병합 후 segment 1개), E는 숫자 ID 100만 건, F는 같은 로그 생성기로 만든 30만 건입니다. 같은 노드에서 이어서 실행한 회차의 요약만 남아 있습니다. 당시 버전 응답과 개별 시간 표본은 없습니다.
- I와 J는 Elastic Cloud Hosted(ECH) 9.5.5의 요약입니다. 당시 실행 코드는 남아 있지 않습니다. 저장소의 `exp_i`는 로컬 비교용입니다.
- 2026년 12월 27일 추가 실험은 9.5.7과 9.6.0에서 각각 두 번씩 새 로컬 Basic 단일 노드(CPU 1개, heap 1GiB)로 진행했습니다. [한국어 계획](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/PLAN.ko.md), [영어 계획](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/PLAN.md)과 [요청·응답 원본](https://github.com/Munsik/engineering-notes/tree/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/captures)에서 새 합성 입력과 결과를 대조할 수 있습니다. 아래 추가 실험에서 별도 표기가 없으면 두 버전의 두 회차에서 같은 결과가 나왔습니다.
- 비용이 큰 query 유형(큰 terms 집계, 깊은 페이지, 앞이 열린 wildcard, script)과 보호 설정은 [운영 06](../../operations/06-expensive-queries/)에서 다뤘습니다.
- [Dev Tools 예제](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/console/02-query-dsl.console)는 실습 전용 환경에서 실행하세요. 첫 검색에는 시간 조건이 있어 아래 전체 기간 집계와 건수가 다를 수 있습니다.
:::

[핵심 판단](#key-takeaway)

## query context와 filter context

같은 조건도 어디에 두느냐에 따라 두 가지로 실행됩니다([Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)).

| | query context | filter context |
| --- | --- | --- |
| 묻는 것 | 얼마나 잘 맞는가(`_score` 계산) | 맞는가, 아닌가 |
| 어디서 | `query`, `bool.must`, `bool.should` | `bool.filter`, `bool.must_not`, `constant_score.filter`, `filter` 집계 |
| 노드 query 캐시 | 점수를 계산한 결과는 저장하지 않음 | 조건에 따라 저장 가능 |
| 쓰임 | 검색어처럼 순위에 영향을 줘야 하는 조건 | 기간, 상태값, 카테고리처럼 맞고 틀림만 있는 조건 |

결제 서비스라는 조건은 두 화면 모두에서 필수입니다. 첫 화면은 장애 조건을 충족한 문서만 남깁니다. 두 번째 화면은 장애 조건이 맞으면 점수를 더합니다. 먼저 조건마다 이 역할을 적어 보세요.

### query cache가 실제로 걸리는 조건

filter context라고 해서 모두 cache에 들어가지는 않습니다([Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)).

- `term` query는 cache 대상이 아닙니다. 반복 조회의 적중 여부는 다른 절과 구분해서 보세요.
- Elasticsearch는 query 사용 이력을 보고 저장할 대상을 고릅니다.
- segment 단위로 cache합니다. 문서가 1만 건 이상이고 shard 문서의 3% 이상인 segment만 대상입니다. merge가 일어나면 cache가 무효가 될 수 있습니다.
- 자체 관리형 노드 설정 문서의 기본값은 heap의 최대 10%, query 최대 10,000개입니다.

[실험 A](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_a.json)에서는 결제 서비스(`term`), ERROR 또는 WARN(`terms`), 상태 코드 500 이상(`range`)을 함께 옮겼습니다. 두 회차 모두 `must`와 `filter`에서 각각 677건이 일치했습니다. 마지막 행은 서비스만 남긴 별도 비교입니다. 이때 두 회차 모두 응답이 `value: 10000`, `relation: gte`였습니다. 이 기록만으로는 정확한 건수를 알 수 없습니다.

여기서 `max_score`는 일치한 문서 중 가장 높은 관련도 점수입니다. `filter`만 두면 모두 0점이므로 일치 여부는 건수와 ID로 확인하세요. 캐시에 새로 들어간 항목과 적중 횟수는 각각 누적 삽입 횟수와 재사용 횟수의 증가분입니다.

| 위치 | `max_score` | query cache에 새로 들어간 항목 | 적중 |
| --- | --- | --- | --- |
| `must` | 4.08 | 1 | 42 |
| `filter` | 0.0 | 3 | 84 |
| `filter`에 `term` 하나만 | 0.0 | 0 | 0 |

각 행의 캐시 통계에는 준비 요청 3회와 측정 요청 40회가 모두 들어갑니다. 두 회차 모두 `filter`의 적중은 84회, 미적중은 48회였습니다. 한 요청에서 여러 항목을 조회할 수 있습니다. 적중 비율은 캐시 조회 기준으로 84/132(63.6%)이며, 빨라진 요청 수는 알 수 없습니다.

적중률이 높으면 캐시에 저장한 결과를 자주 재사용했다는 뜻입니다. 낮으면 같은 조건이 반복되는지, segment가 충분히 큰지 확인하세요. 조회가 한 번도 없으면 적중률을 계산할 수 없습니다.

[`took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)은 조정 노드가 요청을 받아 응답을 보낼 준비를 할 때까지 걸린 시간입니다. 같은 조건에서 중앙값이 낮을수록 보통 더 빨리 처리했지만, 일부 긴 지연은 드러나지 않습니다. 느린 요청은 개별 시간도 확인하세요.

준비 요청을 뺀 40회의 `took` 중앙값은 `must`와 `filter` 순으로 첫 회차에 7ms와 1ms, 다음 회차에는 둘 다 1ms였습니다. 동시 요청을 늘린 경우는 측정하지 않았습니다.

어떤 조건과 함께 캐시 통계가 바뀌었을까요? [ECH 9.5.5 실험](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_i_ech-9.5.5.json)에서는 문서 200,001건을 segment 하나에 넣고 `must`의 조합마다 한 회차에 40회 조회했습니다.

| `must`에 둔 조건 | query cache에 새로 들어간 항목 |
| --- | --- |
| `term`, `range`, `term` + `range` | 0 |
| `terms`, `term` + `terms`, `terms` + `range`, 셋 모두 | 1 |

이전 ECH 기록에서는 `terms`가 있을 때만 추가 횟수가 늘었습니다. 통계에 저장된 항목의 이름은 없습니다.

추가 실험에서는 합성 문서 16,384건을 한 segment에 넣고 요청 캐시를 껐습니다. 조건을 바꿀 때마다 캐시를 비우고 별도 준비 요청 없이 40번씩 조회했습니다. 일곱 `must` 조합 중 `terms`가 있는 네 조합에서만 항목이 하나씩 늘었습니다.

세 조건을 모두 요구하면 `must`와 `filter`에서 각각 2,048건이 일치했습니다. `filter`의 적중 74회와 미적중 50회는 캐시 조회 124회 중 59.7%가 적중했다는 뜻입니다. 각 요청에서 돌려받은 10건의 조건을 확인했습니다. 전체 ID 목록이나 속도 순위는 비교하지 않았습니다.

Search Profiler에서 각 조건이 점수에 반영되는지 확인하세요. 먼저 일치한 문서 ID를 맞춥니다. 순위가 중요하다면 `must`에서 `filter`로 옮기기 전에 같은 ID의 점수도 비교하세요.

## bool의 네 가지 절

| 절 | 의미 | 점수 | 이럴 때 |
| --- | --- | --- | --- |
| `must` | 모두 맞아야 함(AND) | 더함 | 검색어 조건 |
| `filter` | 모두 맞아야 함(AND) | 0 | 기간, 상태, 카테고리 |
| `should` | 최소 일치 수만큼 충족 | 점수 계산 시 더함 | 필수 OR 조건 또는 순위 조정 |
| `must_not` | 맞으면 제외(NOT) | 0 | 제외 조건 |

([Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query))

### should와 minimum_should_match

`should`의 동작은 같은 `bool`에 무엇이 같이 있느냐에 따라 바뀝니다.

- `should`가 하나 이상 있고 `must`와 `filter`가 모두 없으면 `minimum_should_match` 기본값은 1입니다. `must_not`을 추가해도 그대로입니다.
- `must`나 `filter`가 있으면 기본값은 0입니다. `should`가 하나도 맞지 않아도 통과할 수 있습니다.

[실험 D](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_d.json)에서 전체 기간을 대상으로 `_count`를 요청마다 한 번 실행했습니다. 서비스 제한 없이 ERROR 또는 503만 찾으면 69,434건입니다.

| query | 건수 |
| --- | --- |
| `filter: [service=payment]` | 125,063 |
| `filter: [service=payment]`, `should: [level=ERROR, status=503]` | 125,063 |
| 위와 같고 `"minimum_should_match": 1` | 8,652 |
| `filter: [service=payment, {bool: {should: [level=ERROR, status=503]}}]` | 8,652 |

두 번째 행은 결제 로그 전체를 보여 줍니다. 장애만 남기면서 관련도에도 반영하려면 세 번째 행처럼 최소 일치 수를 1로 지정합니다. 장애 여부로 순위를 매기지 않으면 아래처럼 `filter` 안에 별도 `bool`을 둡니다. 바깥의 서비스 필터는 안쪽 기본값을 바꾸지 않습니다.

실험 D는 마지막 두 행의 문서 ID를 남기지 않았습니다. 두 검색에 같은 문서가 들어 있고 같은 점수를 받았을까요?

추가 실험에서는 일곱 건을 따로 넣었습니다. 결제 로그는 a(ERROR 200), b(INFO 503), c(INFO 200), e(ERROR 503), g(WARN 500)입니다. 장바구니 로그는 d(ERROR 503), f(INFO 200)입니다. 결제 필터를 고정하고 아래 세 검색을 비교했습니다.

| 장애 후보 조건 | 반환 ID | 점수가 0보다 큰 ID |
| --- | --- | --- |
| 같은 `bool`의 `should`, 기본값 | a, b, c, e, g | a, b, e |
| 같은 `bool`에 `minimum_should_match: 1` | a, b, e | a, b, e |
| 필터 안 별도 `bool`에 `should`만 | a, b, e | 없음 |

두 버전 모두 두 회차의 결과가 같았습니다. 기본값으로 되돌리자 c와 g가 다시 나왔습니다. 장애 후보만 보여 주되 가점이 필요 없으면 아래처럼 필터에 넣으세요.

```console
GET lab-logs/_search
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "service.name": "payment" } },
        { "bool": { "should": [
          { "term": { "log.level": "ERROR" } },
          { "term": { "http.response.status_code": 503 } }
        ] } }
      ]
    }
  }
}
```

### 값 두 개를 한 절에 넣으면

세 가지 점검 x, y, z 중 둘 이상을 통과한 요청을 찾습니다. `passed`는 통과한 항목을 담은 `keyword` 배열입니다. a는 x, b는 x와 y, c는 세 항목을 모두 통과했고 d에는 필드가 없습니다. 같은 환경 필터와 `minimum_should_match: 2`를 유지한 채 x와 y를 [`terms` 한 절](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-terms-query)로 묶으면 b가 남을까요?

[자체 관리형 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/14c5a442af25f8572ab140f865be5282ad7e9b09/labs/editorial-103/scope-and-clauses) 확인했습니다. `should`에 `term` 절을 세 개 두면 b와 c가 남았습니다. x와 y를 묶고 z를 별도 절로 두면 c만 남았습니다. b는 값 두 개가 맞아도 일치한 절은 하나입니다. 세 절로 되돌리자 b와 c가 다시 나왔습니다. 점검 항목별로 하나씩 세려면 절을 나눠 두세요.

[핵심 판단](#key-takeaway)

### 짤 때 지키는 것

- 필수 조건 중 점수에 반영할 것은 `must`, 일치 여부만 볼 것은 `filter`에 둡니다.
- `must_not`은 일치하는 문서를 제외합니다. 이 절만 있으면 남은 문서의 점수는 0입니다.
- `bool` 중첩은 얕게 둡니다. 공식 문서도 깊은 중첩이 느려질 수 있다고 적고 있습니다.
- 어떤 조건이 맞았는지 확인하려면 `_name`을 붙입니다. 응답의 `matched_queries`에 이름이 나옵니다.

다음 예시에서 `must`는 검색어 일치를 요구하고 `should`는 가점을 줍니다. 포함할 범위는 `filter`로 정하고 제외할 문서는 `must_not`으로 거릅니다.

```console
GET lab-logs/_search
{
  "size": 3,
  "_source": ["message"],
  "query": {
    "bool": {
      "must": [
        { "match": { "message": { "query": "connection pool", "operator": "and", "_name": "q_message" } } }
      ],
      "should": [
        { "term": { "log.level": { "value": "ERROR", "_name": "boost_error" } } }
      ],
      "filter": [
        { "terms": { "service.name": ["payment", "checkout"], "_name": "f_service" } }
      ],
      "must_not": [
        { "term": { "labels.env": { "value": "stage", "_name": "x_stage" } } }
      ]
    }
  }
}
```

응답의 `matched_queries`에 `boost_error`가 없으면 이 절의 가점이 없습니다. 다른 절의 점수까지 비교해야 최종 순위를 알 수 있습니다.

## 자주 쓰는 query

| query | 대상 필드 | 쓰임 | 주의 |
| --- | --- | --- | --- |
| `term`, `terms` | `keyword`, 숫자, `date`, `ip` | 정확한 값 | `text`에서는 검색어를 분석하지 않아 색인된 토큰과 일치해야 함 |
| `range` | 숫자, `date`, `ip` | 범위 | 날짜에 `now`를 쓰면 cache가 어려움(아래) |
| [`exists`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query) | 여러 타입 | 색인된 값 확인 | 기본 mapping에서 `null`과 빈 배열은 불일치 |
| `match` | `text` | 단어 검색. `operator`, `minimum_should_match`, `fuzziness` | 기본 `keyword` mapping에서 정확히 일치하는 값을 찾을 때는 `term` 사용 |
| `match_phrase` | `text` | 순서가 맞는 구 | `match_only_text`에서는 `_source`를 읽어 느림 |
| `multi_match` | 여러 `text` | 여러 필드에서 검색 | `copy_to` 적용 전후에 일치 문서와 시간 비교 |
| `query_string` | 여러 필드 | Lucene 문법 | 문법 오류를 허용하려면 `simple_query_string` 검토 |
| `prefix`, `wildcard`, `regexp`, `fuzzy` | `keyword`, `text` | 접두사, 패턴, 편집 거리 | 확장되는 용어 수와 실행 비용 확인 |
| [`kql`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query) | 여러 필드 | KQL 표현식 | Elastic Stack 9.1부터 정식 지원. `query`에 문자열 전달 |

## mapping이 검색을 바꾸는 지점

실험 F에서는 같은 로그 30만 건을 세 가지 방식으로 색인했습니다.

- mapping 없이 일반 index에 넣음(dynamic 기본)
- 필드 타입을 정한 명시 mapping(`keyword`, `ip`, `long`, `message`는 `match_only_text`)
- `logs-lab-default` data stream에 넣음(Elasticsearch 내장 `logs-*-*` template)

먼저 mapping 없이 넣은 index에서 `term`이 어떻게 되는지 보면 차이가 바로 드러납니다.

```console
GET lab-map-dynamic/_count
{ "query": { "term": { "host.name": "host-00007" } } }

GET lab-map-dynamic/_count
{ "query": { "term": { "host.name.keyword": "host-00007" } } }

# 어떤 타입으로 잡혔는지
GET lab-map-dynamic/_mapping/field/host.*
```

실험 F의 30만 건에서는 첫 요청이 0건, 두 번째가 1,499건이었습니다. 세 번째 응답에서 `host.ip`의 타입과 하위 필드도 확인하세요.

| 항목 | dynamic 기본 | 명시 mapping | logs data stream 기본 |
| --- | --- | --- | --- |
| index mode | standard | standard | logsdb |
| `host.name` | `text` + `.keyword` | `keyword` | `keyword` |
| `host.ip` | `text` + `.keyword` | `ip` | `ip` |
| `message`(field caps) | `text` | `text` | `text` |
| 필드 수(field caps) | 55 | 38 | 45 |
| 저장 크기(force merge 후) | 128MB | 103MB | 60MB |
| `term host.name: host-00007` | 0건 | 1,499건 | 1,499건 |
| `term host.ip: 10.0.0.0/24` | 0건 | 300,000건 | 300,000건 |
| `match_phrase message`, `size: 10` | 6ms | 357.5ms | 322.5ms |

호스트나 대역이 조회되지 않으면 대상 index의 mapping부터 보세요. 호스트 이름 전체로 찾으려면 `keyword` 필드를 찾고, CIDR로 검색하려면 `host.ip`가 `ip`로 설정됐는지 확인하세요.

저장 크기는 primary shard의 `store_bytes`를 1,000,000으로 나눠 MB 단위로 반올림했습니다. `_field_caps`에서는 이름이 밑줄로 시작하지 않는 필드만 셌습니다. `message`는 세 곳 모두 `text`로 보고됩니다. 실제 mapping 타입은 `GET <index>/_mapping/field/message`로 확인하세요.

1. 기본 동적 mapping에서 날짜나 숫자로 감지되지 않은 문자열은 두 필드로 들어갑니다. `text`와 `.keyword`(`ignore_above` 256)입니다([Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)). 9.5.7에서 한 번 잰 동적 mapping의 저장 크기는 명시 mapping보다 24.4% 컸습니다. 원본 바이트 수의 차이 25,171,202를 명시 mapping의 103,213,820으로 나눴습니다. 여러 필드의 타입도 함께 바뀌어 이 차이를 다중 필드 하나로 설명할 수 없습니다.
   - `host.name`에 `term`을 쓰면 0건입니다. standard analyzer가 `host`, `00007`로 나눠 저장했기 때문입니다. `host.name.keyword`를 써야 맞습니다.
   - IP는 `ip`로 잡히지 않아 CIDR 조회를 할 수 없습니다.
   - 256자를 넘는 값은 `.keyword`에 들어가지 않아 정확히 일치하는 검색에서 빠집니다.
2. 실험의 [로그 data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)은 `logsdb`였고 `host.ip`가 `ip`로 잡혔습니다. 운영 환경에서는 스트림 이름만으로 판단하지 말고 실제 index 모드와 mapping을 확인하세요.
3. [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)는 구 검색에서 원문을 읽어 위치를 확인합니다. [같은 구 검색](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_f.json)에서 최대 10건을 요청한 결과는 위 표와 같았습니다. 반면, 문서 없이 정확한 건수만 구하니 순서대로 0.5ms, 1ms, 1.5ms였습니다. 각 조건에서 준비 요청 3회를 뺀 뒤 문서 반환 요청 20회와 건수 조회 10회의 중앙값을 각각 기록했습니다. 각각 한 묶음만 남아 있어 회차 간 편차는 알 수 없습니다. 자주 쓰는 화면의 반환 건수와 정렬 조건으로 다시 비교하세요.

   두 조건은 반환 건수와 `track_total_hits` 설정이 다릅니다. 건수 조회는 준비 요청 3회 후에도 요청 캐시를 끄지 않았습니다. 캐시 적중 기록이 없어 시간 차이에서 원문 확인 비용만 분리할 수 없습니다.

추가 실험에서는 같은 두 문서를 새 index에 넣을 때마다 한 필드의 mapping만 바꿨습니다. x에는 `host-00007`, `10.0.0.7`, `connection pool exhausted`를 넣었습니다. y는 이름과 대역이 다르고 마지막 두 단어의 순서가 반대입니다. 동적 mapping에서 `host-00007`은 `host`와 `00007`로 나뉘고 `host.name.keyword`의 `term`만 x를 찾았습니다. 이름을 `keyword`로 지정하면 `host.name`에서 x를 찾았습니다. `10.0.0.0/24`로 x를 찾으려면 `host.ip`도 `ip`로 지정해야 했습니다. 메시지의 타입을 `text`에서 `match_only_text`로 바꿔도 단어 순서가 맞는 x만 남았습니다.

### 검색을 위해 mapping에서 정할 것

| 값의 성격 | 타입 | 이유 |
| --- | --- | --- |
| 상태값, 코드, 호스트명, 사용자 ID | `keyword` | `term`, 집계, 정렬 |
| 주문번호처럼 숫자로 된 ID | `keyword`(범위 검색이 필요하면 multi-field로 숫자도) | 공식 문서는 `term` 조회에 `keyword`가 대개 더 빠르다고 함 |
| 사람이 읽는 문장(제목, 본문) | `text`와 언어 analyzer | 단어 검색, 구 검색, 점수 |
| 로그 메시지 | `match_only_text`(구 검색이 잦으면 `text`) | 저장 공간 |
| 고유 값이 많은 긴 로그에서 패턴을 자주 검색 | `wildcard` 검토 | 실제 패턴과 정확한 값 조회를 모두 비교 |
| index 전체에서 같은 값 | `constant_keyword` | 상수로 필터 조건을 단순화할 수 있음 |
| 집계와 정렬만 하는 `keyword` | `index: false`와 doc values 유지 | 저장 공간과 추후 검색 비용을 비교 |

다음은 일반 로그 index용 template입니다. 알려진 필드의 타입을 지정하고 나머지 문자열은 `keyword`로 받습니다. 새 실습 환경에서 문서 한 건을 넣고 CIDR, 숫자 범위, 사용자 필터를 함께 확인하세요.

```console
PUT _index_template/lab-app-logs
{
  "index_patterns": ["lab-app-logs-*"],
  "priority": 200,
  "template": {
    "settings": { "number_of_shards": 1 },
    "mappings": {
      "dynamic_templates": [
        { "strings_as_keyword": {
            "match_mapping_type": "string",
            "mapping": { "type": "keyword", "ignore_above": 1024 }
        } }
      ],
      "properties": {
        "@timestamp": { "type": "date" },
        "message":    { "type": "match_only_text" },
        "host":       { "properties": { "name": { "type": "keyword" }, "ip": { "type": "ip" } } },
        "order_id":   { "type": "keyword", "fields": { "num": { "type": "long" } } },
        "env":        { "type": "constant_keyword", "value": "prod" }
      }
    }
  }
}

POST lab-app-logs-2026.11/_doc?refresh=true
{ "@timestamp": "2026-11-29T01:00:00Z", "message": "order failed: payment timeout", "host": { "name": "host-00001", "ip": "10.0.0.1" }, "order_id": "1000123", "user": "user0001" }

# 기대: CIDR, 숫자 범위, mapping에 없던 문자열(user)의 term이 모두 맞아 1건
GET lab-app-logs-2026.11/_search
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "host.ip": "10.0.0.0/24" } },
        { "range": { "order_id.num": { "gte": 1000000 } } },
        { "term": { "user": "user0001" } }
      ]
    }
  }
}
```

추가 실험에서 위 세 조건을 함께 쓰자 방금 색인한 문서의 ID 하나만 나왔습니다. CIDR, 숫자 하한, 사용자 중 하나씩만 원문과 맞지 않게 바꾸면 매번 0건이었고, 원래 조건으로 되돌리자 같은 ID가 다시 나왔습니다.

이전 실험에서는 숫자 ID 100만 건을 `long`과 `keyword`로 함께 색인했습니다. [실험 E](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_e.json)에서 필드별 300회 필터 조회의 `took` 중앙값은 두 회차 모두 0ms였습니다. 밀리초 단위로 두 방법을 구분할 수 없었습니다. 앞의 101건은 `term`으로 별도 프로파일링했습니다. query 노드 시간의 중앙값은 `long`이 43.8µs와 42.2µs, `keyword`가 51.7µs와 43.2µs였습니다. 필드별 디스크 사용량 추정치는 각각 10.2MB와 16.5MB였습니다.

[ECH 9.5.5 실험 J](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_j_numeric_id_ech-9.5.5.json)는 고유 ID 200만 건을 segment 하나에 넣었습니다. 요청 캐시를 끄고 `size: 0`, `track_total_hits: true`로 20회씩 프로파일링한 query 시간의 중앙값입니다. 1,000개 조건만 두 회차에 모두 있습니다.

| `terms`에 넣은 ID 수 | `long` | `keyword` |
| --- | --- | --- |
| 1개(`term`) | 0.05ms | 0.04ms |
| 10개 | 0.15ms | 0.16ms |
| 100개 | 1.0ms | 0.18ms |
| 1,000개 | 8.0ms, 8.6ms(2회) | 0.83ms, 0.83ms(2회) |

1회차에 계정 ID 100개로 찾은 문서는 99,457건이고 중앙값은 `long` 10.9ms, `keyword` 12.0ms였습니다. 표의 고유 ID 100개는 2회차에만 조회했고 100건이 일치했습니다. 두 필드의 시간 순서가 달라도 회차와 일치 건수가 함께 달라 원인을 한 가지로 좁힐 수 없습니다. [숫자 식별자 mapping](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number)을 정할 때는 범위 검색 필요 여부부터 따지고, 실제 목록 길이와 ID별 문서 수를 함께 재현하세요.

**`0007`과 `7`을 구별해야 할까요?** 추가 실험의 세 문서에 문자열 `0007`, `7`, `8`과 숫자 7, 7, 8을 각각 넣었습니다. 문자열 `7`은 한 건, 숫자 7은 두 건이 일치했습니다. 앞자리 0에 의미가 있다면 원래 문자열을 `keyword`로 보존하세요.

[9.6.0 릴리스 기록](https://www.elastic.co/docs/release-notes/elasticsearch)에 추가된 `long`의 `index_terms`도 별도 index에서 확인했습니다. 이 설정만 `true`로 바꾸면 9.5.7은 두 번 모두 mapping을 거절했고(HTTP 400), 9.6.0은 두 번 모두 수락했습니다. 9.6.0의 단일 값·목록·범위 검색은 기본 mapping과 같은 ID를 반환했습니다. 이 시험으로 실험 J의 시간 차이를 설명할 수 없습니다.

## 색인 시점에 미리 해 두기

다음은 공식 튜닝 가이드에서 골라 실제 검색으로 비교할 항목입니다([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)).

- 여러 필드를 찾는 `multi_match`나 `query_string`이 느리면 `copy_to`로 검색할 값을 한 필드에 모아 보세요. 같은 요청으로 일치 문서와 처리 시간이 어떻게 바뀌는지 확인하세요. 아래 예제에서는 `PUT` 뒤에 `title`과 `description`이 있는 문서를 넣고 검색하세요.

  ```console
  PUT lab-copyto
  {
    "mappings": {
      "properties": {
        "title":       { "type": "text", "copy_to": "all_text" },
        "description": { "type": "text", "copy_to": "all_text" },
        "brand":       { "type": "keyword", "copy_to": "all_text" },
        "all_text":    { "type": "text" }
      }
    }
  }

  GET lab-copyto/_search
  { "query": { "match": { "all_text": { "query": "nuri earphones", "operator": "and" } } } }
  ```

  `all_text`는 `_source`에 저장되지 않고 index에만 있습니다. 필드별 가중치가 필요하면 `multi_match`의 `^`를 그대로 씁니다.
- 자주 쓰는 범위는 값으로 만듭니다. 가격대 range 집계를 매번 돌리는 대신 `price_range` 같은 `keyword` 필드를 색인 시점에 넣고 `terms` 집계를 씁니다.
- 객체별 조건의 짝을 유지해야 한다면 `nested`를 제거하기 전에 다른 객체의 값이 잘못 조합되지 않는지 확인합니다.
- 구 검색과 접두사 검색이 잦은 `text` 필드에서는 각각 `index_phrases`와 `index_prefixes`를 적용해 저장 크기와 검색 시간을 비교합니다.
- 자주 함께 거는 필터가 있다면 index 정렬 전후에 검색 시간과 색인 처리량을 함께 측정합니다.
- `keyword`의 `terms` 집계가 잦으면 `eager_global_ordinals`를 검토하고 refresh 시간과 heap 사용량을 확인합니다.
- **쓰기가 끝난 index는 force merge**: 시간 기반 index처럼 더 쓰지 않는 index만 대상입니다([설계 02](../../data/02-merge-and-force-merge/)).

## 요청 시점에 줄이기

### 날짜를 반올림하고, cache 두 가지를 구분한다

Elasticsearch에는 검색 cache가 두 가지 있습니다.

| | query cache | shard request cache |
| --- | --- | --- |
| 담는 것 | filter context 조건이 맞는 문서 집합(segment별) | shard별 응답 전체(집계, `hits.total`) |
| 대상 | filter context의 cache 가능한 query | 기본은 `size: 0` 요청만 |
| 키 | query | 요청 JSON 전체의 hash |
| 무효화 | 병합으로 segment가 바뀔 때 | refresh로 문서 변경을 반영하거나 mapping을 갱신할 때 |

([Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache))

[실험 B](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_b.json)에서는 각 조건을 회차마다 20번씩 조회했습니다. 아래 수치는 1회차와 2회차의 캐시 카운터 증가분입니다. 요청 캐시는 모든 조건에서 미적중도 0이어서 조회 자체가 없었습니다. 두 요청 모두 서비스별 집계를 포함했습니다. 한쪽은 문서도 최대 10건 요청했고 다른 쪽은 집계만 요청했습니다.

| 범위(`gte`, `lte`) | query 캐시 적중(`size: 10`) | 미적중(`size: 10`) | 요청 캐시 적중(`size: 0`) |
| --- | --- | --- | --- |
| `now-1h` ~ `now` | 19, 19 | 24, 24 | 0, 0 |
| `now-1h/m` ~ `now/m` | 34, 38 | 9, 5 | 0, 0 |


[날짜 경계](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)를 바꾸면 결과도 달라집니다. 추가 실험의 결제·장바구니 문서 일곱 건에서 2026년 11월 29일 09:15:30~10:15:30(UTC) 양끝을 포함하면 b와 c만 남았습니다. 고정한 두 시각에 `||/m`을 붙이면 09:15:00.000부터 10:15:59.999까지로 넓어져 a, d, g도 들어왔습니다. 원래 시각으로 되돌리자 b와 c만 남았습니다. 정확한 직전 한 시간이 필요하면 원래 범위를 유지하세요.

[실험 G](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_g.json)에서는 `size: 0`으로 전체 기간을 겨냥한 상대 범위(`now-4h/m`부터 `now/m`까지)와 최초·최종 문서의 절대 시각을 비교했습니다. 두 조건 모두 두 회차 각각 20회 중 요청 캐시 적중 19회였습니다. 요청 시각과 집계 결과를 저장하지 않아 두 범위가 같은 문서를 포함했는지, 내부에서 어떤 조건을 제거했는지는 확인할 수 없습니다.

같은 기간의 집계를 반복할 때는 아래 예시 시각을 데이터에 맞게 바꾸고 요청 본문을 고정하세요. 보안이 켜진 환경에서 [캐시 초기화](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache)에는 index 권한 `manage`, [통계 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)에는 `monitor`가 필요합니다. 초기화는 실습 index에서만 하세요. 아래 `primaries`에는 replica에서 처리한 검색이 빠집니다. replica까지 합산하려면 두 곳의 `primaries`를 모두 `total`로 바꾸세요.

```console
# 측정 전에 cache 비우기
POST lab-logs/_cache/clear

# 반복 집계: size 0, 절대 시각
GET lab-logs/_search?request_cache=true
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "range": { "@timestamp": { "gte": "2026-11-29T00:00:00Z", "lt": "2026-11-29T06:00:00Z" } } },
        { "terms": { "log.level": ["ERROR", "WARN"] } }
      ]
    }
  },
  "aggs": { "by_service": { "terms": { "field": "service.name", "size": 10 } } }
}

# 같은 요청을 몇 번 보낸 뒤 적중 수 확인
GET lab-logs/_stats/query_cache,request_cache?filter_path=_all.primaries.query_cache,_all.primaries.request_cache
```

다른 요청이 없는 상태에서 조회 전후의 `request_cache.hit_count` 차이를 확인하세요. [QueryCacheStats](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/cache/query/QueryCacheStats.java#L94-L112)에서 `query_cache.cache_count`는 문서 ID 집합을 추가한 누적 횟수이고 `cache_size`는 현재 남은 집합 수입니다. 예를 들어 빈 캐시에 3개를 넣은 뒤 1개를 내보내면 두 값은 각각 3과 2입니다.

추가 실험에서 16,384건을 서비스별로 집계하는 `size: 0` 요청을 같은 본문으로 네 번씩 보냈습니다. 요청 캐시를 끄면 적중과 미적중이 모두 0회, 켜면 적중 3회와 미적중 1회였습니다. 매번 서비스별로 8,192건씩 나왔습니다. 이 요청에는 상대 시간 조건이 없습니다.

### 전체 건수를 세지 않는다

`track_total_hits`의 [기본 기준값](https://www.elastic.co/docs/solutions/search/the-search-api)은 10,000입니다. 그보다 많으면 응답의 `relation`을 확인하세요. `gte`는 하한이고 `eq`는 정확한 건수입니다.

[실험 C](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_c.json)에서 900,108건이 일치하는 조건으로 `@timestamp` 내림차순 조회를 회차마다 30번씩 실행했습니다. 두 회차의 중앙값은 기본값이 14ms와 14.5ms, `true`가 13ms와 15.5ms, `false`가 두 번 모두 8ms였습니다. 기본값과 `true`의 순서는 바뀌었습니다. 화면에 하한만 표시하면 기본값을, 정확한 건수가 필요하면 `true`를, 건수를 쓰지 않으면 `false`를 선택하세요. 측정 조건은 `labels.env=prod`입니다.

추가 실험의 16,384건 중 운영 환경 로그는 12,288건입니다. 기본값이면 10,000건(`gte`), `true`면 12,288건(`eq`), `false`면 전체 건수 필드가 없었습니다. 최신 10건의 ID와 순서는 모두 같았습니다. 아래는 ERROR 목록을 위한 별도 예시입니다.

```console
GET lab-logs/_search
{
  "size": 20,
  "track_total_hits": false,
  "_source": false,
  "fields": ["@timestamp", "host.name", "message"],
  "sort": [{ "@timestamp": "desc" }],
  "query": { "bool": { "filter": [{ "term": { "log.level": "ERROR" } }] } }
}
```

응답에 `hits.total`이 아예 없습니다. 화면이 이 값을 쓰지 않는지 먼저 확인합니다.

### 그 밖에

- 필요한 필드만 돌려받습니다(`_source` includes, `fields`).
- 깊은 페이지는 `from` 대신 PIT와 `search_after`를 씁니다([운영 06](../../operations/06-expensive-queries/#같은-결과를-더-가볍게-얻는-방법)).
- 클러스터 상태와 shard 배치가 같으면 같은 `preference` 값으로 동일한 shard 복사본을 다시 사용할 수 있습니다.
- 결과를 해석하기 전에 `timed_out`과 `_shards.failed`를 확인하세요. 시간 초과나 shard 실패가 있으면 전체 건수 판정을 보류하세요.

## 확인 방법

- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)는 query와 집계 단계별 시간을 보여 줍니다. 네트워크 지연, 대기열에서 보낸 시간, 조정 노드에서 shard 응답을 합치는 시간은 빠집니다. 측정 자체에도 비용이 드니 사용자 대기 시간은 프로파일링을 끄고 클라이언트에서 따로 재세요.
- Kibana Dev Tools의 Search Profiler가 같은 결과를 그림으로 보여 줍니다.
- 두 캐시의 `hit_count`와 `miss_count` 증가분을 확인합니다. query 캐시에서는 `cache_count`와 `cache_size`도 구분합니다.
- [`_validate/query?explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query)은 검색을 실행하지 않고 기본적으로 index마다 임의의 shard 하나에서 query를 검증합니다. 모든 shard를 확인하려면 `all_shards=true`를 추가하세요. `valid: true`여도 어떤 문서가 남는지는 검색으로 확인해야 합니다.

```console
GET lab-logs/_validate/query?explain
{ "query": { "bool": { "must": [{ "match": { "message": "pool exhausted" } }], "filter": [{ "term": { "service.name": "payment" } }] } } }

GET lab-logs/_search
{
  "size": 0,
  "profile": true,
  "query": { "bool": { "must": [{ "term": { "service.name": "payment" } }], "filter": [{ "range": { "http.response.status_code": { "gte": 500 } } }] } }
}
```

첫 요청의 `explanation`에서 검색어와 서비스 조건을 확인하세요. `+`는 필수 절, `#`은 점수를 계산하지 않는 필터를 뜻합니다. 두 번째 요청은 응답의 `profile.shards[].searches[].query`에서 절마다 걸린 시간을 봅니다.

## 같은 두 건에 어떤 문서가 남았나

운영 환경의 A팀 문서만 필요합니다. 합성 문서 세 건의 ID와 팀, 환경은 `a`(A, prod), `b`(A, dev), `c`(B, prod)입니다. 기대한 ID는 `a` 하나입니다.

A팀을 찾는 `should`만 두면 `a`, `b`가 나옵니다. 같은 `bool`에 prod 필터를 더하면 두 건 그대로지만 `b` 대신 `c`가 들어옵니다. `minimum_should_match: 1`을 명시하면 `a`만 남습니다. 필터 안에 A팀 `should`만 담은 별도 `bool`을 두어도 `a`만 남습니다. 원래의 prod 필터와 선택 조건으로 되돌리면 다시 `a`, `c`입니다.

자체 관리형 Elasticsearch 9.6.0 Basic 두 환경에서 다섯 요청의 결과 ID가 모두 일치했습니다. 순위와 응답 시간은 비교하지 않았습니다.

다섯 조건 중 하나까지만 빠져도 된다면 `minimum_should_match`에 무엇을 넣어야 할까요? [비율 계산 규칙](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-minimum-should-match)에 따라 `75%`는 3.75를 내림해 세 개만 요구합니다. `-25%`는 빠져도 되는 개수 1.25를 내림해 하나만 허용합니다. 운영 필터를 고정한 [9.6.0 Basic 합성 시험](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/editorial-103/query-and-rollout) 두 회차 모두 `75%`에서는 `three`와 `four`가, `-25%`에서는 `four`만 남았습니다.

[query와 응답](https://github.com/Munsik/engineering-notes/tree/229c76ac9cc0e83ec75ea5fe7003db6050172921/labs/editorial-103/series-and-filters)

### 결제 시도에서 503이 났을까?

한 요청 안에 결제와 장바구니 시도가 하나씩 있습니다. 두 시도를 `nested` 배열로 저장했습니다. 요청 a의 상태 코드는 결제 503, 장바구니 200입니다. b는 결제 200, 장바구니 503이고 c는 둘 다 200입니다. 결제와 503을 각각 별도 [`nested` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-nested-query)로 찾고 바깥 `bool.filter`에서 둘 다 요구하면 어떤 요청이 남을까요?

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/307b7ae28c110a10a0292dbf62b3c0e5ff2a3859/labs/editorial-103/pairs-and-values) 모두 a와 b가 나왔습니다. 각 query가 서로 다른 시도에서 일치해도 같은 상위 요청을 반환하기 때문입니다. 결제 시도에서 503이 난 요청만 필요하다면 하나의 `nested` 안에서 두 조건을 모두 요구하세요. 그러자 a만 남았고 다시 두 query로 나누면 b도 돌아왔습니다.

이번에는 서비스에 관계없이 503이 한 번이라도 기록된 요청을 빼려 합니다. 시도 배열이 빈 d와 결제 시도에 상태 코드가 없는 e를 추가합니다. `must_not`을 어디에 두면 될까요?

[자체 관리형 9.6.0 Trial의 별도 실험 두 번](https://github.com/Munsik/engineering-notes/tree/447e1fb856800d1734a1dd6a976f91a98b73efa0/labs/editorial-103/conflicts-and-exclusions) 모두 `nested` 안에서 503을 제외하자 a, b, c, e가 남았습니다. a와 b에는 200인 시도가 있고 e의 시도도 503과 일치하지 않습니다. 503을 찾는 `nested` query 전체를 바깥 `bool.must_not`에 넣자 c, d, e가 남았습니다. 시도가 없는 d와 상태가 빠진 e는 미확인으로 분리하세요. 바깥 `bool.filter`에서 상태가 색인된 시도를 하나 이상 요구하고, 503이 있거나 상태가 빠진 시도가 하나라도 있는 요청을 제외하니 c만 남았습니다. 이 결과로 결제 성공 여부까지 알 수는 없습니다.

[핵심 판단](#key-takeaway)

## 판단 기준

별도 실험에서는 합성 문서 두 건을 썼습니다. A팀만 고르는 `should`는 ID `a` 한 건을 찾았습니다. 두 문서 모두 통과하는 `exists` 필터를 더하자 `a`와 `b`가 나왔습니다. `minimum_should_match: 1`을 지정하면 다시 `a`만 남았습니다. [로컬 9.6.0 Trial에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

합성 문서 세 건에서 운영 환경 필터를 추가하자 결과 수는 두 건 그대로인데 A팀 개발 문서 `b` 대신 B팀 운영 문서 `c`가 들어왔습니다. A팀의 운영 문서만 필요하다면 `minimum_should_match: 1`을 지정하고 응답에 ID `a`만 남는지 확인하세요. 모든 팀을 보여 주고 A팀에 가점만 주려면 `c`도 남도록 최소 일치 수를 0으로 두세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**`should` 조건에 하나도 맞지 않는 문서가 나오면 같은 `bool`에 `filter`나 `must`가 있는지, `minimum_should_match` 값은 얼마인지 먼저 확인하세요.**

`should`만 있으면 기본적으로 한 조건 이상에 맞아야 합니다. 여기에 `filter`나 `must`를 추가하면 기본값이 0으로 바뀝니다. 그래서 ERROR와 503 중 어느 쪽에도 해당하지 않는 결제 로그 INFO 200까지 나올 수 있습니다.

결제 장애 후보만 찾으려면 결제 서비스 필터와 같은 `bool`에 ERROR와 503을 각각 `should`로 넣고 `minimum_should_match: 1`을 지정하세요. 검색 담당자는 같은 로그에서 ERROR 200과 INFO 503은 남고 INFO 200은 빠지는지 ID로 확인하세요. 하나라도 어긋나면 배포를 보류하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 기간, 상태, 카테고리 조건 | `filter` |
| 검색어 | `must`의 `match` |
| `filter`와 OR 조건 | `should`만 든 `bool`을 `filter` 안에 넣거나 `minimum_should_match: 1` |
| `text` 필드에 `term`을 씀 | 의도가 정확히 같은 값이면 `keyword`(`.keyword`), 단어 검색이면 `match` |
| mapping 없이 적재 중 | 문자열 성격별로 명시 mapping. 로그는 `logs-*-*` data stream 기본 template 활용 |
| 로그에서 구 검색이 잦음 | 그 필드만 `text`로. 나머지는 `match_only_text` |
| 상대 시간(`now`) 조건 | 시간 경계 변경이 허용될 때만 분 단위로 맞춤. 고정 기간 집계는 절대 시각으로 시험 |
| 정확한 전체 건수가 필요 없음 | `track_total_hits` 기본값, 건수가 아예 필요 없으면 `false` |
| 여러 필드에서 검색 | `copy_to` 전후의 일치 문서와 검색 시간 비교 |
| 느린 query 원인 파악 | Profile API, Search Profiler, cache 통계 |

## 참고 문서

- [Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)
- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)
- [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)
- [Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
- [Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
