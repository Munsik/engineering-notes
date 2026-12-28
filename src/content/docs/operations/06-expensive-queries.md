---
title: "Elasticsearch에서 무거운 query를 찾고 검색 비용을 제한하는 방법"
description: "실행 중인 task에서 자원을 오래 쓰는 요청을 찾습니다. 대규모 집계, 깊은 페이지 조회, 앞에 wildcard가 붙는 검색을 구분해 제한과 대안을 정합니다."
related:
  - operations/05-slow-cluster
  - search/02-query-dsl
  - operations/03-node-failure-triage
sidebar:
  label: 06. 무거운 query
  order: 6
tags: [performance, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

서비스 이름이 `-1`로 끝나는 로그를 찾고 싶습니다. 검색 비용을 줄이려고 `*-1`을 `service-1`로 바꾸면 `api-1`이 빠집니다. 검색 결과에서 서비스 하나가 사라진 셈입니다. 먼저 지켜야 할 조건이 정확한 이름인지, 접미사인지, 모든 서비스의 목록인지 구분하세요.

:::note[정정 · 2026년 12월 19일]
이전 예제는 다음 페이지에 시각만 넘겼습니다. 같은 시각에 여러 문서가 있으면 누락될 수 있습니다. 첫 페이지에서는 `search_after`를 빼고 다음부터 마지막 문서의 `sort` 배열을 그대로 넘기세요.
:::

:::note[적용 범위]
2026년 12월 20일 직접 운영하는 Elasticsearch 9.6.0 Basic에서 [두 번 실험했습니다](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard). [구독표](https://www.elastic.co/subscriptions)에서 Query DSL과 wildcard 필드는 Basic에 포함됩니다. [Serverless](https://www.elastic.co/docs/reference/query-languages/querydsl)에서는 `search.allow_expensive_queries`를 설정할 수 없습니다.

Kibana Query activity는 미리 보기 기능이며 [작업 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)와 [취소](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel)는 API 참조에서 실험 단계로 표시됩니다. 이번 비교는 보안을 끈 격리 노드에서 검색 동작을 확인했습니다. Kibana 화면과 역할별 취소 권한은 시험하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

## 위험한 query 유형

| 요청에서 찾을 단서 | 확인할 비용과 대안 |
| --- | --- |
| 고유값이 많은 필드에서 [terms 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)의 `size`가 큼 | 상위 몇 개만 필요한지 확인하세요. 모든 키가 필요하면 [composite](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation)로 나눠 읽습니다. |
| [깊은 페이지](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) | 각 shard가 앞 페이지의 결과까지 유지할 수 있습니다. 순차 조회에는 PIT와 `search_after`를 검토하세요. |
| [앞이 열린 패턴](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-wildcard-query)이나 [복잡한 정규식](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-regexp-query) | 검사할 용어나 정규식 처리 비용이 늘 수 있습니다. 범위를 좁히고 실제 mapping으로 시험하세요. |
| [스크립트나 런타임 필드 검색](https://www.elastic.co/docs/reference/query-languages/querydsl) | 문서를 읽을 때마다 계산하는 값을 자주 쓴다면 색인 시 계산하는 방안과 비교하세요. |
| [text 필드의 fielddata](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text) | heap 사용량이 늘 수 있습니다. 원문 값별 집계에는 keyword 하위 필드를 검토하세요. |

## 보호 설정

[조회 명령 모음](https://github.com/Munsik/engineering-notes/blob/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/expensive-queries.console)은 실험의 `guard` index와 필드 이름을 사용합니다. 실제 요청에 맞게 바꾸세요. 다음은 클러스터 설정과 실행 중인 검색 작업을 조회하는 예입니다.

```console
GET _cluster/settings?include_defaults=true&filter_path=*.search.max_buckets,*.search.allow_expensive_queries,*.search.default_search_timeout
GET _tasks?detailed=true&human=true&group_by=parents&actions=indices:data/read/search*,indices:data/read/msearch*
```

| 설정 | 9.6.0 실험 노드의 기본값 | 적용 범위 |
| --- | --- | --- |
| [`search.allow_expensive_queries`](https://www.elastic.co/docs/reference/query-languages/querydsl) | `true` | `false`로 바꾸면 클러스터 전체에서 지정된 유형의 검색을 제한합니다. |
| [`search.max_buckets`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) | 65,536 | 한 응답에 담을 수 있는 집계 버킷 수입니다. |
| [`index.max_result_window`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) | 10,000 | index별로 `from + size`를 제한합니다. |
| [`search.default_search_timeout`](https://www.elastic.co/docs/solutions/search/the-search-api) | `-1` | 요청에 별도 시간 제한이 없을 때 쓰는 기본값입니다. 이 값에서는 기본 시간 제한이 없습니다. |

[요청의 `timeout`](https://www.elastic.co/docs/solutions/search/the-search-api)은 shard별 query 단계에 적용됩니다. 화면까지 응답이 도착할 시간을 보장하지 않습니다. 누락을 허용할 수 없으면 [`allow_partial_search_results=false`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)를 검토하고 응답의 `timed_out`과 `_shards.failed`도 확인하세요.

[요청 circuit breaker](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)는 집계 같은 요청에 필요한 메모리를 제한합니다. 버킷 개수가 한도 안이어도 메모리 부족으로 실패할 수 있습니다. 오류가 `circuit_breaking_exception`이면 [메모리 진단](../03-node-failure-triage/)부터 시작하세요.

### 같은 검색이 필드에 따라 달라지는 이유

[새 실험](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard)에서는 회차마다 노드 하나를 새로 띄워 primary shard 하나에 `service-1`, `api-1`, `service-2`를 넣었습니다. 각 이름을 세 가지 방식으로 저장했습니다. 표의 숫자는 일치한 문서 수입니다. HTTP 400은 요청 거절입니다.

| 요청과 필드 | 허용 | 제한 | 원복 |
| --- | --- | --- | --- |
| `term: service-1` · 색인한 keyword | 1 | 1 | 1 |
| `term: service-1` · doc values만 있는 keyword | 1 | HTTP 400 | 1 |
| `wildcard: *-1` · 색인한 keyword | 2 | HTTP 400 | 2 |
| `wildcard: *-1` · wildcard 필드 | 2 | 2 | 2 |

`search.allow_expensive_queries`를 `true`, `false`, `null` 순서로 바꿨습니다. 마지막에는 직접 넣은 값을 지워 기본값으로 돌아갔습니다. 두 회차의 12개 조건에서 건수와 상태 코드 차이는 모두 0이었습니다. 이 표로는 어느 검색이 더 빨랐는지 알 수 없습니다. heap 사용량도 측정하지 않아 제한을 켠 뒤 늘었는지 줄었는지 판단할 수 없습니다.

제한을 켜도 wildcard 필드에서는 두 문서를 모두 찾았습니다. 정확한 이름으로 바꾸면 한 문서만 남습니다. [필드 선택](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)은 고유값 수와 값의 길이, 자주 쓰는 패턴을 보고 결정하세요. [prefix 검색](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-prefix-query)도 text 필드에서 `index_prefixes`가 지원하는 길이라면 제한의 예외입니다.

[과거 로컬 실험](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/local-restart.json)에서는 keyword 값 8종에 각각 100건을 넣었습니다. 두 회차 모두 `term`은 계속 100건, `wildcard`는 100건 → HTTP 400 → 100건이었습니다. 당시에는 두 요청의 일치 건수가 같았습니다. [입력과 실행 절차](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96)가 다른 이번 실험에서는 접미사가 같은 서비스가 하나 더 있어 결과가 갈렸습니다.

## Kibana 쪽 제한

[Kibana 고급 설정](https://www.elastic.co/docs/reference/kibana/advanced-settings)에서 현재 스페이스의 `search:timeout`을 밀리초 단위로 확인하세요. 0은 Kibana의 해당 시간 제한만 해제합니다. 히스토그램 막대가 너무 촘촘하면 `histogram:maxBars`와 조회 기간을 확인합니다. 막대 수와 응답 전체의 버킷 수는 다를 수 있습니다.

## 실행 중인 query를 찾아 취소하기

### Kibana Query activity

[Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)는 Stack 9.4부터 미리 보기 기능입니다. 이 화면을 사용할 수 있다면 기본 설정에서 100밀리초 넘게 실행 중인 요청을 볼 수 있습니다. 조회에는 Elasticsearch의 `monitor`와 Kibana의 Query activity 읽기 권한, 취소에는 `manage`와 Query activity 전체 권한이 필요합니다. 이번 Basic 실험은 Elasticsearch API만 사용했습니다.

### task 관리 API

1. [작업 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list)에 필요한 클러스터 권한은 `monitor`입니다. 위 예제는 검색과 다중 검색으로 범위를 좁혔습니다. [다른 query 유형](https://www.elastic.co/docs/reference/query-languages/query-task-management)은 작업 필터가 다릅니다.
2. 실행 시간과 `description`을 확인합니다. 클라이언트가 보낸 [`X-Opaque-Id`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/api-conventions)가 있으면 요청 기록과 대조하세요. 식별자 하나로 요청자를 단정하지 마세요.
3. 중단해도 되는 요청인지 확인한 뒤 `cancellable: true`인 상위 작업을 찾습니다. [취소 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel)는 `POST _tasks/<node_id>:<task_id>/_cancel`처럼 대상 하나를 지정하세요. [클러스터 권한 목록](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)과 작업 관리 안내는 `cancel_task`를 설명하지만 API 참조에는 `manage`가 적혀 있습니다. 운영 권한을 넓히기 전에 대상 버전에서 전용 역할로 시험하세요.
4. [`cancelled: true`](https://www.elastic.co/docs/reference/query-languages/query-task-management)는 취소 요청을 받았다는 뜻입니다. 다시 조회해 종료를 확인하세요. 이미 끝난 요청은 [로그로 추적합니다](../05-slow-cluster/).

## 같은 결과를 더 가볍게 얻는 방법

**전체 키 목록** [과거 Hosted 응답](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/ech-aggregation.json)에서 서비스 8개에 각각 25,000건이 있었습니다. 두 번 모두 [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation)의 `size: 3`은 3개만 반환했습니다. 건수 오차 상한은 0이지만 빠진 버킷의 문서 수 합계(`sum_other_doc_count`)는 125,000입니다. 전체 서비스 중 3/8, 즉 37.5%만 보입니다.

[composite 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation)는 두 번 모두 3개, 3개, 2개, 0개 순서로 총 8개를 찾았습니다. 과거 요청은 미리 정한 키를 썼습니다. 새 실험은 응답의 `after_key`를 다음 요청의 `after`에 그대로 넣었습니다. 두 번 모두 버킷 한도를 2로 낮추자 terms로 3개를 한꺼번에 요청하면 HTTP 400이었고 composite로는 2개, 1개, 0개 순서로 모두 읽었습니다. 데이터가 바뀌는 동안의 목록 완성도는 이 실험으로 알 수 없습니다.

**같은 시각의 문서** [PIT](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)는 조회 시점의 index 상태를 유지하고 정렬에 `_shard_doc`을 추가합니다. 최신 PIT ID와 마지막 문서의 정렬값 전체를 복사하세요. 아래 숫자는 예시입니다.

```console
POST guard/_pit?keep_alive=1m
GET _search
{
  "size": 1, "pit": { "id": "<pit_id>", "keep_alive": "1m" },
  "sort": [ { "stamp": "asc" } ]
}

GET _search
{
  "size": 1, "pit": { "id": "<latest_pit_id>", "keep_alive": "1m" },
  "sort": [ { "stamp": "asc" } ],
  "search_after": [ 1764000000000, 0 ]
}

DELETE _pit
{ "id": "<latest_pit_id>" }
```

[두 회차 원본](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard)에서 같은 시각의 문서 3건을 한 건씩 읽었습니다. 첫 문서의 시각만 넘기면 HTTP 200과 빈 페이지가 왔습니다. 정렬값 전체를 넘기면 세 문서의 ID를 빠짐없이 읽었습니다. 첫 응답이 성공해도 페이지별 ID를 대조해야 누락을 찾을 수 있습니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**깊은 페이지 조회와 대규모 집계를 일괄 차단하기 전에 요청별로 병목을 확인하세요.**

실행 중인 task를 요청 원문과 연결하세요. 페이지 조회 방식과 집계 방식을 한 번에 하나씩 바꿔 결과가 같은지, 지연이 줄었는지 확인하세요. 지연이 그대로라면 다른 병목을 찾으세요.

</aside>
