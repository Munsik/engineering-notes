---
title: "Elasticsearch에서 무거운 query 찾기와 검색 비용 제한"
description: "실행 중인 task에서 자원을 오래 쓰는 요청을 찾습니다. 대규모 집계, 깊은 페이지 조회, 앞에 wildcard가 붙는 검색을 구분해 제한과 대안을 정합니다."
related:
  - operations/05-slow-cluster
  - search/02-query-dsl
  - operations/03-node-failure-triage
sidebar:
  label: 06. 무거운 query
  order: 6
---

사용자가 마지막 페이지를 열 때와 큰 집계를 실행할 때 모두 검색이 느려집니다. 두 요청에 같은 제한을 걸면 필요한 조회까지 막힐 수 있습니다. 실행 중인 작업을 요청 본문과 맞춰 비용이 커지는 지점을 찾습니다.

:::note[정정 · 2026년 12월 19일]
이전 예제는 다음 페이지에 시각만 넘겼습니다. 같은 시각에 여러 문서가 있으면 누락될 수 있습니다. 첫 페이지에서는 `search_after`를 빼고 다음부터 마지막 문서의 `sort` 배열을 그대로 넘기세요.
:::

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 기능마다 GA 버전이 다른 경우는 본문에 적었습니다.
- Serverless에서는 아래 클러스터 설정 대부분을 바꿀 수 없습니다. self-managed와 Elastic Cloud Hosted 기준으로 씁니다.
- 명령 모음은 [`labs/operations/expensive-queries.console`](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/operations/expensive-queries.console)에 있습니다.
- 명령 모음은 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 실행해 확인했습니다. 보호 설정은 공용 lab이라 값 대신 `null`로 보내 설정 이름이 받아지는지만 확인했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[핵심 판단](#key-takeaway)

## 위험한 query 유형

| 유형 | 부담이 큰 이유 | 대안 |
| --- | --- | --- |
| 고유값이 많은 필드의 terms 집계, 큰 `size` | bucket마다 heap을 쓰고, keyword 필드는 global ordinals를 만듦 | composite 집계로 나눠 가져오기, 기간 줄이기 |
| 깊은 페이지(`from` + `size`가 큼) | shard마다 `from + size`개를 모아 정렬 | `search_after`와 PIT |
| 앞이 열린 wildcard(`*error`), 긴 regexp | term dictionary 전체를 훑음 | `wildcard` 필드 타입, 검색어 설계 변경 |
| `script` query, `script_score` | 문서마다 script 실행 | 색인 시점에 값 계산 |
| runtime field로 검색, 집계 | 문서마다 값을 계산 | 자주 쓰면 색인 필드로 |
| text 필드 집계(`fielddata: true`) | fielddata를 heap에 올림 | keyword multi-field |
| 넓은 기간 + 많은 index | 대상 shard 수만큼 일이 늘어남 | 기간 제한, data tier별 data view |

Elasticsearch가 "expensive"로 분류해 한꺼번에 막을 수 있는 query는 아래와 같습니다([Limit expensive queries](https://www.elastic.co/docs/reference/query-languages/querydsl#query-dsl-allow-expensive-queries)).

- 선형으로 훑어야 하는 query: `script` query, index되지 않고 doc values만 있는 숫자, 날짜, keyword 등의 필드 검색
- 시작 비용이 큰 query: `fuzzy`, `regexp`, `prefix`, `wildcard`(모두 `wildcard` 필드 타입은 예외), text와 keyword 필드의 `range`
- joining query(`nested`, `has_child` 등), runtime field 검색
- 문서마다 비용이 큰 query: `script_score`, `percolate`

terms 집계와 깊은 페이지는 이 목록에 없습니다. 이 둘은 아래의 개수 한도로 막습니다.

색인하지 않고 doc values만 있는 keyword 필드 검색도 expensive query입니다. `logsdb_columnar` index mode(9.5, 9.6 tech preview)는 text가 아닌 필드를 기본으로 색인하지 않으므로, 이 mode를 쓰는 클러스터에서 `search.allow_expensive_queries: false`를 켜면 keyword term 검색까지 막힙니다([Query DSL](https://www.elastic.co/docs/reference/query-languages/querydsl#query-dsl-allow-expensive-queries), [데이터 설계 03](../../data/03-storage-footprint/#저장-공간을-차지하는-네-가지-구조)).

## 보호 설정

| 설정 | 기본값 | 막는 것 | 동적 변경 |
| --- | --- | --- | --- |
| `search.max_buckets` | 65,536 | 한 응답의 집계 bucket 수 | 가능 |
| `search.allow_expensive_queries` | `true` | 위의 expensive query 전체 | 가능 |
| `search.default_search_timeout` | 없음(`-1`) | 요청에 timeout이 없을 때 쓰는 기본 timeout. 넘으면 task 취소 | 가능 |
| `index.max_result_window` | 10,000 | `from + size` | index 설정 |
| `index.max_inner_result_window` | 100 | inner hits, top hits 집계의 `from + size` | index 설정 |
| `index.max_terms_count` | 65,536 | terms query의 term 수 | index 설정 |
| `index.max_regex_length` | 1,000 | regexp, prefix query의 값 길이 | index 설정 |
| `search.max_open_scroll_context` | 500 | 동시에 열린 scroll 수 | 가능 |
| [`esql.query.result_truncation_max_size`](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) | 10,000 | 일반 ES\|QL `FROM` 질의의 상한. [이 값만 높여도](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.ko.md) `LIMIT` 생략 시 기본값은 그대로 유지됨 | 가능 |

근거: [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings), [Index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), [The search API](https://www.elastic.co/docs/solutions/search/the-search-api#search-timeout), [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations).

공식 high JVM memory pressure 문서가 예로 드는 조합입니다.

```console
PUT _cluster/settings
{
  "persistent": {
    "search.max_buckets": 20000,
    "search.allow_expensive_queries": false,
    "search.default_search_timeout": "1m"
  }
}
```

설정마다 알아 둘 동작입니다.

- `search.allow_expensive_queries: false`는 해당 query를 실행하지 않고 설정 이름이 들어간 오류를 돌려줍니다. Kibana에서 wildcard 검색이나 runtime field를 쓰는 화면이 함께 막힐 수 있으므로 사용자에게 먼저 알립니다.
- `search.default_search_timeout`은 요청에 `timeout`이 없을 때만 적용되고, 시간을 넘으면 task 취소 API로 요청을 취소합니다. 판정 해상도는 `thread_pool.estimated_time_interval`(기본 200ms)을 따르므로 200ms보다 짧은 값은 의미가 없습니다([The search API](https://www.elastic.co/docs/solutions/search/the-search-api#search-timeout)).
- 요청 본문의 `timeout`은 shard마다 query 단계에 적용되고, 넘으면 부분 결과를 돌려줍니다. 요청 전체를 끝내는 장치가 아닙니다(같은 문서).
- ES|QL의 `LIMIT`과 결과 상한은 돌려주는 행 수만 제한합니다. `WHERE`와 `STATS`는 대상 데이터 전체에서 돕니다. 상한이 있다고 무거운 ES|QL이 가벼워지지는 않습니다([ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)).
- `index.max_result_window`를 올려 깊은 페이지를 허용하지 않습니다. 공식 문서도 이 값을 올리는 대신 `search_after`를 쓰라고 설명합니다.

bucket이 많은 집계는 `search.max_buckets`에 걸리기 전에 request circuit breaker에 먼저 걸리기도 합니다. 429 `[request]` breaker 오류의 원인을 좁히는 방법은 [03](../03-node-failure-triage/#circuit-breaker-429)에 있습니다.

단일 shard에 서로 다른 값 3개를 넣고 `search.max_buckets`를 2로 낮췄습니다. 같은 terms 집계에서 bucket 2개를 요청하면 성공했고 3개를 요청하면 두 회차 모두 HTTP 400과 `too_many_buckets_exception`이 돌아왔습니다. [격리 실험](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries)의 한도를 운영 권장값으로 쓰지 마세요.

**제한을 켜면 어떤 검색이 멈출까요?** 별도의 로컬 9.6.0에서 keyword 8종을 각각 100건씩 넣고 `search.allow_expensive_queries`를 true → false → null로 두 번 바꿨습니다. `term: service-1`은 여섯 번 모두 100건이었습니다. [wildcard](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-wildcard-query) `*-1`은 매번 100건 → HTTP 400 → 100건이었습니다. 제한 중 성공률은 term 2/2, wildcard 0/2입니다. 차단을 무검색 결과로 처리하면 장애가 숨습니다. 적용 전 dashboard가 보낸 요청을 재생하고, 정확히 일치시킬 수 있는 조건부터 바꾸세요. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

## Kibana 쪽 제한

Kibana의 [고급 설정](https://www.elastic.co/docs/reference/kibana/advanced-settings)에서 현재 Space의 값을 확인합니다. 2026년 12월 19일 ECH 9.6.0의 기본 Space에서 [Search Timeout](https://www.elastic.co/docs/reference/kibana/advanced-settings#search-timeout)을 조회하니 1,200,000ms였습니다. 설정 화면에서 확인한 값입니다. 20분 동안 요청을 실행한 결과는 아닙니다.

| 설정 | 기본값 | 내용 |
| --- | --- | --- |
| `search:timeout` | Stack 9.0~9.5는 600,000ms(10분), 9.6은 1,200,000ms(20분) | Kibana 검색 요청에 적용할 최대 시간입니다. 0은 이 제한만 해제합니다. |
| `histogram:maxBars` | 1,000 | 날짜, 숫자 histogram의 최대 막대 수. 넘으면 간격을 넓힘 |
| `discover:sampleSize` | 500 | Discover 문서 표에 가져오는 최대 문서 수 |
| `data_views:fields_excluded_data_tiers` | 없음 | 필드 목록을 읽을 때 뺄 tier(예: `data_cold,data_frozen`) |

`histogram:maxBars`는 `search.max_buckets`를 한 시각화의 최대 집계 수로 나눈 값보다 작게 둡니다(같은 문서). dashboard 기본 시간 범위를 짧게 두는 것도 효과가 큽니다. 30일 범위로 열리는 dashboard는 열 때마다 30일치를 집계합니다.

## 실행 중인 query를 찾아 취소하기

### Kibana Query activity

Stack 9.4부터 preview로 Kibana의 Query activity 화면에서 실행 중인 ES|QL, Query DSL, EQL, SQL, multi-search, async search를 한 번에 볼 수 있습니다. 실행 시간, 출처(Discover, Dashboard 등), query 본문을 보고 바로 취소할 수 있습니다. 기본으로 100ms 넘게 돈 query만 보이고, 값은 `query_activity:minRunningTime`으로 바꿉니다([Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)).

| 동작 | Elasticsearch 권한 | Kibana 권한 |
| --- | --- | --- |
| 목록 보기 | `monitor` | Query activity read |
| 취소 | `manage` | Query activity all |

### task 관리 API

Query activity를 쓸 수 없는 버전에서는 task 관리 API를 씁니다([Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)).

```console
GET _tasks?detailed=true&human=true&group_by=parents&actions=indices:data/read/search*,indices:data/read/esql*,indices:data/read/eql*,indices:data/read/sql*,indices:data/read/msearch*,indices:data/read/async_search*

POST _tasks/<node_id>:<task_id>/_cancel
```

1. `running_time`이 긴 task를 고릅니다. `group_by=parents`로 보면 shard 단위 child task가 parent 아래에 묶입니다.
2. `description`의 query 본문과 `headers`의 `X-Opaque-Id`로 누가 보낸 요청인지 확인합니다.
3. `cancellable`이 `true`인지 보고, child가 아닌 parent task를 취소합니다. 한 query가 task를 여러 개 만들기 때문입니다.
4. `cancelled: true`는 취소 요청을 받았다는 뜻일 뿐입니다. 목록에서 사라질 때까지 다시 조회합니다. 사라지지 않으면 hot threads로 무엇이 멈춰 있는지 봅니다.

task 목록은 지금 도는 작업의 snapshot입니다. 이미 끝난 query는 보이지 않으므로, 반복되는 무거운 query는 [05의 query logging이나 slow log](../05-slow-cluster/#느린-요청을-기록해-두기)로 찾습니다.

## 같은 결과를 더 가볍게 얻는 방법

**고유값이 많은 필드의 전체 목록**은 composite 집계로 나눠 가져옵니다. 한 번에 정해진 수만큼 bucket을 받고 `after_key`로 다음 묶음을 요청합니다.

```console
GET logs-app-*/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "now-1d" } } },
  "aggs": {
    "by_user": {
      "composite": {
        "size": 1000,
        "sources": [ { "user": { "terms": { "field": "user.name" } } } ]
      }
    }
  }
}
```

**오차가 0인데도 서비스 5개가 빠졌습니다.** ECH 9.6.0에서 서비스 8개에 25,000건씩 넣고 두 번 비교했습니다. [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)의 `size: 3`은 매번 3개만 돌려줬습니다. 반환된 bucket의 건수 오차 상한은 0이었지만, 목록 밖 문서 수(`sum_other_doc_count`)는 125,000이었습니다. 고유 서비스 수를 분모로 한 목록 완성도는 3/8, 37.5%입니다.

[composite](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation)는 매번 3 → 3 → 2 → 0개로 끝났습니다. 중복을 뺀 키가 8/8로 두 번 모두 100%였습니다. 상위 항목만 보면 terms로 충분합니다. 전수 대조라면 응답의 `after_key`를 그대로 써서 다음 페이지를 받습니다. 이 작은 실험으로 대규모 집계의 속도나 heap 절감량까지 판단할 수는 없습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-aggregation.json)

[일반 운영 권고](https://www.elastic.co/docs/deploy-manage/production-guidance/general-recommendations)에 따라 먼저 사용자가 실제로 읽을 결과 수를 정하세요. 한 화면에 20건을 보여 주려는데 수천 건을 가져온 뒤 버린다면 요청의 `size`부터 줄이세요. 문서 하나가 지나치게 크면 검색하고 보여 줄 단위로 분리할 수 있는지 검토하세요.

**깊은 페이지**는 point in time(PIT)과 `search_after`를 씁니다. 공식 문서는 깊은 페이지에 scroll을 더 이상 권하지 않습니다([Paginate search results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)).

```console
POST logs-app-*/_pit?keep_alive=1m

GET _search
{
  "size": 1000,
  "pit": { "id": "<pit_id>", "keep_alive": "1m" },
  "sort": [ { "@timestamp": "asc" } ]
}

GET _search
{
  "size": 1000,
  "pit": { "id": "<latest_pit_id>", "keep_alive": "1m" },
  "sort": [ { "@timestamp": "asc" } ],
  "search_after": [ 1764000000000, 0 ]
}

DELETE _pit
{
  "id": "<latest_pit_id>"
}
```

두 번째 요청의 숫자는 예시입니다. PIT를 쓰면 Elasticsearch가 같은 시각의 문서를 구별하는 `_shard_doc` 값을 정렬 기준에 추가합니다. 응답에 새 `pit_id`가 오면 다음 요청과 종료에 가장 최근 값을 사용하세요.

9.6.0 단일 노드에서 시각이 같은 3건을 한 건씩 읽었습니다. 첫 건의 정렬값은 `[1764000000000, 0]`이었습니다. 시각만 보냈을 때 HTTP 200과 빈 페이지가 왔습니다. 두 값을 모두 보내자 두 번째 문서가 나왔습니다. [두 회차의 요청과 응답](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)에서 결과가 같았습니다.

**부분 문자열 검색**이 자주 필요한 필드는 `wildcard` 필드 타입으로 mapping합니다. 이 타입의 wildcard, regexp, fuzzy, prefix query는 expensive query 목록에서 빠집니다.

**오래 걸리는 분석**은 async search로 보내 연결을 붙잡지 않게 합니다. Kibana의 background search도 async search로 돌고, Query activity에 Async search로 보입니다.

## 판단 기준

결과 창 상한을 1로 줄인 index에서 1건 요청은 성공하고 2건 요청은 HTTP 400으로 거절됐습니다. 한도가 적용되는 조건만 확인한 시험입니다. 적절한 운영 상한이나 집계 비용은 이 결과로 정할 수 없습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**깊은 페이지 조회와 대규모 집계를 일괄 차단하기 전에 요청별로 병목을 확인하세요.**

실행 중인 task를 요청 원문과 연결하세요. 페이지 조회와 집계를 한 번에 하나씩 바꿔 같은 결과가 나오는지 확인하고 지연이 그대로면 다른 병목을 찾으세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 새로 운영을 시작함 | `search.default_search_timeout`을 1분에서 5분 사이로, `search.max_buckets`는 기본값 유지 |
| 사용자가 많은 로그 클러스터 | Kibana dashboard 기본 시간 범위를 짧게, `histogram:maxBars` 기본값 유지 |
| 같은 사용자의 무거운 query가 반복됨 | query logging으로 찾아 대안을 안내. 그래도 반복되면 `search.allow_expensive_queries: false` |
| 앞이 열린 wildcard가 꼭 필요함 | 그 필드만 `wildcard` 타입으로 |
| 지금 클러스터가 느림 | Query activity나 tasks API로 찾아 취소, 그다음 원인 query를 고침 |
| breaker 한도를 올리자는 의견 | 올리지 않음. query를 고치거나 [03](../03-node-failure-triage/)의 heap 원인부터 |

## 참고 문서

- [Limit expensive queries](https://www.elastic.co/docs/reference/query-languages/querydsl)
- [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings)
- [Index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [Kibana advanced settings](https://www.elastic.co/docs/reference/kibana/advanced-settings)
- [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)
- [Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)
- [Paginate search results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)
