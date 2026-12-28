---
title: "Elasticsearch 검색 언어 선택 기준과 Query DSL·ES|QL·KQL 비교"
description: "검색 화면과 API가 지원하는 언어를 고른 뒤, 같은 시간 범위에서 일치한 문서 ID를 대조합니다. 단어 검색과 전체 값 비교를 구분해야 빠진 문서를 찾을 수 있습니다."
related:
  - search/02-query-dsl
  - search/03-esql
  - detection/01-trustworthy-alerting
sidebar:
  label: 01. Query language 고르기
  order: 1
tags: [search]
measuredVersions: ["9.5.7", "9.6.0"]
lastReviewed: '2026-12-28'
---

Discover에서 결제 오류 두 건을 찾았습니다. 서비스 검색창에도 두 건이 뜹니다. 그런데 어제와 오늘 로그를 함께 열어 보니 오늘 결제 오류 한 건이 빠지고 어제 주문 오류가 섞였습니다. 두 목록에 표시된 문서 ID까지 같다면 어디를 확인해야 할까요?

서비스에서 정렬과 강조 표시가 필요하면 Query DSL을 쓰세요. Discover에서 쓰던 KQL(Kibana Query Language) 조건은 `_search` 요청의 `kql` query에 넣으면 됩니다. 서비스별 오류 건수를 표로 보려면 ES|QL에서 같은 조건으로 문서를 거른 뒤 집계하세요. 어느 쪽이든 교체 전에 원본 로그에서 조사할 문서를 정하고, 집계하기 전의 결과와 대조하세요.

:::note[기준]
- Elasticsearch와 Kibana 9.5.x를 기준으로 삼고 [Elastic Stack 9.6.0](https://www.elastic.co/docs/release-notes)에서 확인한 결과는 따로 표시했습니다. 2026년 12월 25일에 공식 문서와 구독표를 확인했습니다.
- [일곱 표현의 건수](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/query-languages)는 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1개, JVM heap 1GB, Basic, 보안 끔)에서 한 번 기록했습니다. 9.6.0에서 같은 조건으로 두 번 모은 순번 목록은 따로 비교합니다.
- [Dev Tools 예제](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console/01-query-languages.console)는 `lab-logs`에 실습 데이터를 넣은 뒤 실행하세요.
- 검색을 바꾸기 전에 원본에서 조사할 문서와 문서별 횟수를 정하세요. 자체 관리형 9.6.0에서 나온 결과로 이 대조 방법을 살펴봅니다. [자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 SQL API는 Basic에 포함되지만 JDBC와 ODBC 클라이언트는 Basic에 포함되지 않습니다.
:::

[핵심 판단](#key-takeaway)

## 일곱 가지 언어

공식 문서가 나열하는 query language는 일곱 가지입니다([Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)).

| 언어 | 실행 위치 | 결과 형태 | 잘하는 일 | 하지 못하거나 불편한 일 |
| --- | --- | --- | --- | --- |
| Query DSL | `_search` API | 문서 목록(hits)과 집계 | 관련도 점수, 하이라이트, 페이지 넘김, 집계, retriever로 묶는 hybrid 검색 | JSON이 길어지고, 결과를 가공하거나 다른 index와 붙이기 어려움 |
| ES\|QL | `_query` API, Kibana 여러 화면 | 표(열과 행) | 필터, 계산, 집계, `LOOKUP JOIN`, 파싱을 한 줄의 pipe로. 검색 함수와 `_score`도 씀 | 일반 `FROM` query는 기본 설정에서 `LIMIT` 생략 시 1,000행, 상한 10,000행 ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)) |
| PromQL | ES\|QL의 [PROMQL 명령](https://www.elastic.co/docs/reference/query-languages/esql/commands/promql) | 표 | Prometheus 문법으로 메트릭 조회 | 시계열 index가 필요하며 PromQL 문법 일부만 지원 |
| EQL | `_eql/search` API | 이벤트와 시퀀스 | 순서와 빠진 이벤트 찾기. [시간 필드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-eql-search) 기본값은 `@timestamp` | 집계와 변환 |
| Elasticsearch SQL | `_sql` API, JDBC/ODBC | 표 | BI 도구 연결. `_sql/translate`로 생성된 Query DSL 확인 | 드라이버를 쓰면 구독 조건 확인 |
| KQL | Kibana 검색창, Query DSL `kql` query, ES\|QL `KQL()` | 필터 | 필드 조건을 짧게 쓰기 | 필터만 함. 집계, 변환, 정렬은 하지 않음([KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql)) |
| Lucene query syntax | Kibana 검색창, `query_string` query | 필터와 점수 | 정규식, fuzzy, 와일드카드 | [Kibana의 Lucene 문법](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax)으로는 `nested` 객체와 스크립트 필드를 검색할 수 없음 |

기존 KQL 조건은 `_search`에서 Query DSL의 [`kql` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)로, ES|QL에서는 [`KQL()`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/kql)으로 실행할 수 있습니다. 두 기능 모두 Elastic Stack 9.1부터 정식 지원합니다. ES|QL의 `KQL()`에 `case_insensitive` 같은 옵션을 넘기려면 9.3.0 이상이 필요합니다. 먼저 Discover와 같은 index, 시간 범위, 추가 필터를 적용하세요.

예를 들어 `payment`만 입력하면 DSL의 `kql` query는 기본 검색 필드에 따라 서비스명 외에 다른 필드까지 검색할 수 있습니다. 결제 서비스로 한정하려면 `service.name: "payment"`처럼 필드를 지정하세요. 두 방식 모두 `case_insensitive`의 기본값은 `false`입니다. DSL 문서에 따르면 이 옵션을 켰을 때 필드명과 `keyword`·`text` 검색어의 대소문자를 무시합니다. ES|QL 함수 문서가 명시한 범위는 `keyword` 필드입니다. 필드명이나 분석된 문장에서도 같은 결과가 나오는지는 ID로 확인하세요.

Discover의 검색창 옆 언어 메뉴에서 KQL과 [Lucene](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax)을 바꿀 수 있습니다. [ES|QL 모드](https://www.elastic.co/docs/explore-analyze/discover/try-esql)에서는 `FROM`에 조회 대상을 지정합니다. 기존 데이터 뷰와 같은 index가 포함되는지 먼저 확인하세요.

## 고르는 순서

검색창에 문서를 보여 줄지, 집계한 표를 넘길지, 사건의 순서를 찾을지 먼저 정하세요.

```mermaid
flowchart TD
  A["결과를 누가 쓰는가"] --> B{"사람이 Kibana에서<br/>조건으로 좁혀 보기"}
  B -->|"필드 조건만"| KQL["KQL"]
  B -->|"계산, 집계, 조인, 파싱"| ESQL1["ES|QL"]
  A --> C{"애플리케이션의 검색창<br/>관련도 순서, 하이라이트, 페이지"}
  C --> DSL["Query DSL과 retriever"]
  A --> D{"이벤트의 순서나<br/>빠진 이벤트"}
  D --> EQL["EQL"]
  A --> E{"표 형태의 분석 결과<br/>dashboard, 알림, agent tool"}
  E --> ESQL2["ES|QL"]
  A --> F{"BI 도구가 JDBC, ODBC로 연결"}
  F --> SQL["SQL"]
  A --> G{"Prometheus 메트릭 조회"}
  G --> PROMQL["PromQL(ES|QL 안)"]
```

- 관련도 순서로 문서를 보여 주는 서비스에서는 Query DSL로 시작하세요. `_search` 요청에 하이라이트와 `search_after` 페이지 넘김을 지정할 수 있습니다.
- 로그나 보안 이벤트에서 값을 계산하고 다른 데이터와 조인해 표로 전달하려면 ES|QL을 검토하세요.
- Kibana에서 문서를 좁혀 볼 때는 KQL로 시작하세요. 집계까지 필요하면 ES|QL의 `WHERE KQL(...)` 뒤에 `STATS`를 붙일 수 있습니다.
- Lucene 문법은 정규식이나 fuzzy가 꼭 필요할 때만 씁니다. `*error`처럼 앞이 열린 와일드카드를 쓰면 검색할 용어가 많아질 수 있습니다([운영 06](../../operations/06-expensive-queries/#위험한-query-유형)).
- BI 도구가 SQL 드라이버를 요구하면 도구가 지원하는 버전과 구독을 확인하세요.

순서를 묻는 조건은 다른 언어로 쓰기 어렵습니다. "같은 사용자에게 30초 안에 WARN 다음 ERROR가 이어진 경우"는 EQL `sequence` 한 번으로 찾습니다. `by`에 둔 필드가 같은 이벤트끼리 묶이고, `maxspan`을 넘으면 sequence가 끊깁니다([EQL syntax](https://www.elastic.co/docs/reference/query-languages/eql/eql-syntax)).

```console
GET lab-logs/_eql/search
{
  "query": """
    sequence by user.name with maxspan=30s
      [any where log.level == "WARN"]
      [any where log.level == "ERROR"]
  """,
  "size": 3,
  "fields": ["user.name", "log.level", "service.name"]
}
```

## 실측: 같은 조건을 언어별로 쓰기

9.5.7의 합성 로그 100만 건에서 결제 서비스(`payment`)의 ERROR 또는 WARN 중 상태 코드가 500 이상인 로그를 찾았습니다. [한 차례의 기록](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/query-languages/results/result.json)에서 아래 일곱 표현은 모두 같은 건수를 반환했습니다. 이 표로 확인할 수 있는 것은 이 입력에서 각 표현으로 센 건수까지입니다.

| 방법 | 조건 | 건수 |
| --- | --- | --- |
| Query DSL `bool.filter` | `term`, `terms`, `range` | 677 |
| Query DSL `kql` | `service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500` | 677 |
| Query DSL `query_string` | `service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500` | 677 |
| ES\|QL `WHERE` | `service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500` | 677 |
| ES\|QL `KQL()`, `QSTR()` | 위의 KQL, Lucene 문자열 그대로 | 677, 677 |
| SQL | `WHERE "service.name" = 'payment' AND ...` | 677 |

이 표는 언어 일곱 가지를 모두 시험한 결과가 아닙니다. Query DSL과 ES|QL이 각각 세 가지 표현, SQL이 한 가지입니다. 이 기록에는 개별 문서 ID가 없습니다. `_sql/translate`에서 `term`으로 바뀐 조건은 아래의 서비스 이름 하나입니다. 위 세 조건을 모두 번역한 결과는 확인하지 않았습니다.

앞의 EQL 예시에서 `service.name`은 결과에 표시할 필드입니다. 같은 사용자가 장바구니에서 WARN, 결제에서 ERROR를 남겨도 30초 안에 순서가 맞으면 조건을 충족할 수 있습니다. 결제 서비스 안에서 일어난 순서만 찾으려면 두 이벤트에 모두 `service.name == "payment"` 조건을 추가하세요. 기록된 실행은 서비스 조건 없이 사용자 이름과 로그 수준만 요청했습니다. 시퀀스를 최대 3개 요청해 3개를 받았으므로 전체 수는 알 수 없습니다.

Dev Tools에서는 아래처럼 씁니다. 같은 KQL 문자열을 `kql` query와 `KQL()`에 그대로 넣는 점을 보면 됩니다. ES|QL 안의 문자열에서 따옴표는 `\"`로 씁니다.

```console
# Query DSL bool.filter
GET lab-logs/_count
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "service.name": "payment" } },
        { "terms": { "log.level": ["ERROR", "WARN"] } },
        { "range": { "http.response.status_code": { "gte": 500 } } }
      ]
    }
  }
}

# Query DSL kql
GET lab-logs/_count
{
  "query": {
    "kql": {
      "query": "service.name: \"payment\" and log.level: (\"ERROR\" or \"WARN\") and http.response.status_code >= 500"
    }
  }
}

# ES|QL WHERE
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500
    | STATS c = COUNT(*)
  """
}

# ES|QL KQL()
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE KQL("service.name: \"payment\" and log.level: (\"ERROR\" or \"WARN\") and http.response.status_code >= 500")
    | STATS c = COUNT(*)
  """
}

# SQL이 만든 Query DSL 보기
POST _sql/translate
{
  "query": "SELECT \"host.name\" FROM \"lab-logs\" WHERE \"service.name\" = 'payment' LIMIT 5"
}
```

`text` 필드에서 단어 하나를 찾을 때는 비교 연산부터 살펴보세요.
- 문장에서 단어를 찾으려면 해당 필드의 분석기가 만든 토큰을 확인하세요.
- ES|QL에서 `==`는 대소문자를 구분해 전체 문자열과 비교합니다. `LIKE`는 전체 값이 패턴과 맞는지 확인합니다([제약 사항](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).

기존 KQL 조건은 `KQL()`로 시험하세요. Query DSL의 `match`를 옮긴다면 [`MATCH(필드, 검색어)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match)를 사용합니다. 두 함수의 입력 형식이 다릅니다. [검색 03의 사례](../03-esql/#text-필드에서-생기는-차이)처럼 누락되거나 새로 들어온 ID를 확인하세요.

위 `KQL()` 예시에서 `http.response.status_code >= 500` 조건을 빼면 결제 서비스의 WARN·ERROR 중 상태 코드가 500보다 작은 로그도 들어올 수 있습니다. Discover에서도 같은 세 조건을 유지하고, `STATS`를 하기 전에 대상 문서를 확인하세요.

## 기능별로 받는 언어

먼저 조건을 넣을 곳을 확인하세요. 같은 Elasticsearch query 규칙에서도 선택한 언어에 따라 입력할 수 있는 항목이 달라집니다.

| 기능 | 받는 언어 | 근거 |
| --- | --- | --- |
| Discover | KQL, Lucene, ES\|QL | [KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql), [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Dashboard | 검색창 기본값은 KQL. 패널은 data view 기반 또는 ES\|QL | [KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql), [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Elasticsearch query rule | Query DSL, ES\|QL, KQL, Lucene. DSL은 `query`, `fields`, `_source`, `runtime_mappings`만 씀 | [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) |
| Security detection rule | custom query, threshold, indicator match, new terms는 KQL 또는 Lucene. 순서는 EQL rule, 집계와 변환은 ES\|QL rule | [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type), [Threshold](https://www.elastic.co/docs/solutions/security/detect-and-alert/threshold), [Indicator match](https://www.elastic.co/docs/solutions/security/detect-and-alert/indicator-match), [New terms](https://www.elastic.co/docs/solutions/security/detect-and-alert/new-terms) |
| Maps | ES\|QL layer | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Agent Builder | ES\|QL tool(parameter를 받는 query), index search tool(검색 방식을 agent가 정함) | [ES\|QL tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/esql-tools), [Index search tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools) |
| Security Timeline | 기본 query 창은 KQL, Correlation 탭은 EQL, ES\|QL 탭은 ES\|QL | [Timeline](https://www.elastic.co/docs/solutions/security/investigate/timeline) |
| SLO(custom query 등) | 대상 문서를 고르는 query filter는 KQL. custom query의 good, total query 예시도 KQL 문법 | [Create an SLO](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-slo) |
| Workflows | `elasticsearch.search`(Query DSL), `elasticsearch.esql.query`(ES\|QL) | [Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch), [Step types](https://www.elastic.co/docs/explore-analyze/workflows/reference/step-types) |
| Transform | `source.query`에 Query DSL | [Create transform API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-transform-put-transform) |
| ML anomaly detection datafeed | Query DSL | [Create datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) |
| Watcher | search input에 Query DSL. Serverless에서는 쓸 수 없음 | [Watcher](https://www.elastic.co/docs/explore-analyze/alerting/watcher) |

dashboard 패널과 규칙에 저장된 query를 각각 확인하세요. 예를 들어 Elasticsearch query 규칙에 `_search` 요청을 통째로 붙여도 위 표의 네 필드 외에 `size`나 `sort`는 적용되지 않습니다.

[자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 한 클러스터의 ES|QL과 SQL API는 Basic에 포함됩니다. 이 query를 어디에 쓸지도 확인하세요. Watcher는 Basic에 포함되지 않고, SLO와 이상 탐지 작업은 Platinum과 Enterprise에 표시됩니다. 자체 관리형 Platinum은 기존 고객용입니다. Elastic Workflows는 Enterprise에 표시됩니다. Elastic Cloud Hosted는 [클라우드 구독표](https://www.elastic.co/subscriptions/cloud)에서 해당 플랜을 확인하세요. 예를 들어 Basic 환경에서 ES|QL query를 실행했더라도 [Agent Builder](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder)에서 도구로 쓰려면 Elastic Stack에서 Enterprise 구독이 필요합니다.

위 표의 두 Agent Builder 도구는 Elastic Stack 9.3부터 정식 지원합니다. Workflows의 단계 유형 문서에는 9.4부터 정식 지원으로 표시됩니다. 개별 단계의 지원 버전도 확인하세요. 규칙을 저장한 뒤에는 [백그라운드 실행에 쓰는 API 키](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)가 대상 index를 읽을 수 있는지도 확인하세요.

[Elasticsearch query 규칙](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)은 query 유형에 따라 경보를 만드는 단위가 달라집니다. KQL·Lucene 또는 Query DSL을 쓰면 시간 범위, 임계값과 작업에 보낼 문서 수를 확인하세요. ES|QL을 쓰면 일치하는 결과 전체에서 경보 하나를 만들지, 결과 행마다 만들지 확인하세요. 집계한 한 행이 여러 문서를 나타낼 수 있습니다.

## 옮겨 쓸 때 달라지는 점

- **행 수 한도.** 일반 `FROM` query는 [기본 설정](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)에서 `LIMIT`을 생략하면 최대 1,000행을 반환하고, 직접 지정해도 10,000행을 넘지 않습니다. 두 설정은 따로 바꿀 수 있습니다. [Discover](https://www.elastic.co/docs/explore-analyze/discover/esql-results)에서 결과를 내보낼 때와 시계열 집계를 할 때는 별도 한도가 적용됩니다. [Elasticsearch 9.6.0 API에서 두 번](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md) 확인한 결과, `STATS total = COUNT(*) | LIMIT 5`는 입력 10,003건을 모두 셌습니다. `LIMIT 5`를 `STATS` 앞으로 옮기자 5건만 셌습니다. 둘 다 반환한 결과는 한 행입니다.
- **점수.** ES|QL은 `METADATA _score`를 요청하지 않으면 `MATCH`도 필터로만 동작합니다. 관련도 순서가 필요하면 `METADATA _score`와 `SORT _score DESC`를 같이 씁니다([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).
- **시간대.** Discover, dashboard, Maps에서 ES|QL을 실행할 때는 [Kibana의 `dateFormat:tz`](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana#esql-kibana-timezone)를 확인하세요. [Elasticsearch query 규칙](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query#rule-type-es-query-esql-timezone)에는 이 설정이 적용되지 않습니다. 규칙에서는 `SET time_zone`을 우선합니다. 생략하면 Elastic Stack 9.6 이상에서 `esql.query.settings.time_zone`을 설정한 클러스터는 그 값을, 그 외에는 UTC를 씁니다. 아래 예시는 서울 시각 09시 이상 18시 미만인 오류를 셉니다. 시작은 현재 시각 15분 전이고 상한 조건이 없어 미래 시각이 찍힌 오류도 들어올 수 있습니다.

  ```console
  POST _query?format=txt
  {
    "query": """
      SET time_zone = "Asia/Seoul";
      FROM lab-logs
      | WHERE @timestamp >= NOW() - 15 minutes AND log.level == "ERROR"
      | EVAL hour = DATE_EXTRACT("hour_of_day", @timestamp)
      | WHERE hour >= 9 AND hour < 18
      | STATS errors = COUNT(*) BY service.name
    """
  }
  ```

- **KQL과 Lucene의 차이.** 상태 코드가 500 이상이라는 조건을 [KQL](https://www.elastic.co/docs/reference/query-languages/kql)로 쓰면 `http.response.status_code >= 500`, [Query DSL의 `query_string`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-query-string-query)으로 쓰면 `http.response.status_code:>=500`입니다. `query_string`에서 `AND`와 `OR`를 섞을 때는 앞의 로그 수준 조건처럼 괄호로 묶으세요. `nested` 문서를 검색할 때는 Query DSL의 `nested` query를 쓰세요.

<span id="건수가-같으면-문서도-같을까"></span>

## 같은 건수에서 문서 ID 대조

로컬 9.6.0에 seed 42로 로그 100만 건을 만들고 원본 순번 `seq`를 붙였습니다. 같은 index에 결제 서비스의 WARN·ERROR 중 상태 코드 500 이상을 찾는 7개 표현을 각각 두 번 실행했습니다. 세 DSL query, 세 ES|QL 표현과 SQL이 모두 매회 677건을 반환했습니다. 일곱 표현을 비교하기 전에 정해 둔 판정 기준은 기록에서 확인할 수 없습니다.

각 결과의 `seq`는 677개 모두 고유했고 한쪽에만 있는 순번은 매번 0개였습니다. `_search`의 `size`와 ES|QL의 `LIMIT`은 각각 5,000입니다. SQL은 `fetch_size`를 5,000으로 설정했습니다. [실행 코드](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/language.py)는 SQL 응답에 다음 페이지를 가리키는 커서가 없는지 검사하고 각 검색의 순번을 정렬해 저장했습니다. 이 목록으로는 원래 응답이 일부였는지, 어떤 순서로 반환됐는지 확인할 수 없습니다. 속도와 순위는 따로 평가하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay) · [공통 실험 안내](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [language1.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/language1.json) · [language2.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/language2.json)

그런데 일곱 표현이 모두 같은 로그를 놓쳤다면 결과끼리만 비교해서는 알 수 없습니다. 그래서 [로그 생성기](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/_datagen/loggen.py)를 같은 조건으로 두 번 돌려 검색 엔진을 거치지 않고 대상 순번을 뽑았습니다. 두 번 모두 상태 코드 500이 455건, 503이 222건이었습니다. 이렇게 얻은 677개 순번은 보관한 두 회차의 일곱 목록과 각각 일치했습니다. 당시 index를 다시 조회한 결과는 아닙니다.

목록의 마지막 순번 `998609`를 첫 순번 `689`로 바꾼 복사본도 677행입니다. 이대로 한 행에 한 번씩 조치하면 한 건을 건너뛰고 다른 한 건은 두 번 처리합니다. 빠진 순번과 중복된 순번을 따로 확인하세요.

순번만 남기면 어떤 정보가 사라질까요? [비교 함수](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/language.py)는 응답에서 순번만 추려 저장합니다. 시간 초과, shard 실패, ES|QL 부분 응답 표시는 확인하지 않고, SQL 응답에 커서가 있을 때만 저장 전에 멈춥니다. 당시 검색에서 이런 문제가 발생했는지는 알 수 없습니다.

재시험할 때는 ID 목록과 함께 JSON 응답을 보관하세요.

- [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)에서 `timed_out`이 참이거나 `_shards.failed`가 0보다 크면 비교를 멈추세요. `allow_partial_search_results=false`로 shard 시간 초과나 실패 때 요청이 실패하도록 설정할 수 있습니다.
- [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query)에서는 `is_partial`을 확인하세요. [기본 설정](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)에서는 일부 shard가 실패해도 결과가 올 수 있습니다. 비교할 때는 `POST /_query?allow_partial_results=false`로 요청하세요.
- [SQL 응답](https://www.elastic.co/docs/reference/query-languages/sql/sql-pagination)에 `cursor`가 있으면 그 값으로 다음 페이지를 요청하세요. 커서가 없어질 때까지 받은 행을 모두 모으세요.

shard가 모두 응답해도 `size`나 `LIMIT` 때문에 일부 ID만 보일 수 있습니다. 전체 목록을 확보하지 못했다면 교체를 보류하세요.

`_search`에서 여러 페이지를 받는 사이에 index가 갱신되면 결과 순서가 바뀔 수 있습니다. [페이지를 넘길 때](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)는 검색 시점의 index 상태를 고정하는 PIT(point in time)를 열고, 조회 시작과 끝을 절대 시각으로 지정하세요. 다음 요청에서는 `query`와 `sort`를 유지하고 최신 PIT ID를 쓰세요. 마지막 문서의 `sort` 값은 동점 순서를 가르는 `_shard_doc`까지 모두 `search_after`에 넣으세요. 조회가 끝나면 최신 ID로 PIT를 닫으세요. ES|QL이나 SQL도 같은 시점의 데이터를 봤는지는 따로 확인하세요.

### 두 날짜에 같은 문서 ID가 있다면

처음의 결제 오류를 예로 들어 보겠습니다. 한 클러스터에서 기본 라우팅을 쓰는 두 index가 있고, 비교하는 동안 내용은 바뀌지 않는다고 가정합니다. 아래 예시에서 결제 오류는 문서마다 한 번씩 조사합니다.

| 원본 index | 결제 오류의 `_id` | 조사에서 제외할 주문 오류의 `_id` |
| --- | --- | --- |
| 어제 `logs-23` | `a` | `b` |
| 오늘 `logs-24` | `b` | `c` |

두 index에서 결제 오류만 찾으면 `a`와 `b`가 나옵니다. 어제의 오류를 서비스 구분 없이 전부 가져와도 `a`와 `b`가 나옵니다. 두 번째 목록을 쓰면 오늘 조사할 `logs-24`의 `b`가 빠집니다. **건수와 ID가 모두 같아도 이 검색으로 교체하면 안 됩니다.**

ES|QL에서는 [index 이름과 문서 ID](https://www.elastic.co/docs/reference/query-languages/esql/esql-metadata-fields)를 함께 요청하세요. 아래 예시는 네 문서가 모두 오류이고 `service.name`이 단일값 `keyword`일 때 각 문서가 몇 행에 나오는지 [두 필드로 묶어](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by) 셉니다.

```esql
FROM logs-23, logs-24 METADATA _index, _id
| WHERE service.name == "payment"
| STATS occurrences = COUNT(*) BY _index, _id
```

기대하는 결과는 `(logs-23, a)`와 `(logs-24, b)`가 각각 한 번입니다. 순서가 바뀌어도 조사 대상은 같습니다. 부분 응답이라면 두 쌍이 보여도 전체 결과를 다시 받아 확인하세요.

[기존 실험 기록](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/README.ko.md)([영문](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/README.md))에서 두 조건이 반환한 문서의 출처를 다시 대조했습니다. 자체 관리형 Elasticsearch 9.6.0 Trial을 두 번 새로 시작해 같은 네 문서에 대해 ES|QL의 `WHERE` 조건만 바꾼 기록입니다. [1회차](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/run1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/run2.json) 모두 두 응답의 `is_partial`은 `false`였습니다.

| 조건 | 한 번씩 나온 index와 ID | 조사 대상과 대조 |
| --- | --- | --- |
| `service.name == "payment"` | `(logs-23, a)`, `(logs-24, b)` | 두 문서 모두 일치 |
| `_index == "logs-23"` | `(logs-23, a)`, `(logs-23, b)` | 오늘 결제 오류 누락, 어제 주문 오류 포함 |

두 번째 결과로 조사하면 오늘의 결제 오류를 놓칩니다. 여기서는 서비스명만 넣은 합성 문서로 출처를 비교했습니다. 오류 발생과 실제 조사 완료 여부는 측정하지 않았습니다.

[사용자 지정 라우팅](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)을 쓰면 한 index의 서로 다른 shard에 같은 `_id`가 있을 수 있습니다. 이때는 원본에서 고유성을 확인한 이벤트 식별자로 대조하세요. 결제 한 건에 로그가 여러 개이고 결제마다 한 번만 조사한다면 결제 ID로 묶어야 합니다.

[같은 index에서 이벤트 두 건을 서로 다른 shard에 저장해 봤습니다](https://github.com/Munsik/engineering-notes/tree/1aaa3fcef55c5059624b7f1fbbebec734dd389d3/labs/editorial-103/targets-and-routing). 두 문서의 `_id`가 모두 `b`이면 Query DSL로 두 건이 조회돼도 ES|QL에서 `STATS BY _id`로 묶은 결과는 한 행입니다. 비교용 index에서 ID를 `b`와 `c`로 나누면 두 행입니다. 원본 이벤트 키로 묶으면 두 index 모두 E1과 E2가 한 행씩 남습니다. 자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번 모두 같은 결과를 얻었습니다.

종료가 확인된 티켓만 빼려면 상태가 없는 티켓은 어떻게 해야 할까요? `status`는 단일값 `keyword`이고 `null_value`를 설정하지 않았습니다. a는 `open`, b는 `closed`, c는 명시적 `null`이고 d에는 필드가 없습니다.

[자체 관리형 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/2b9ce1a90bc9a3abf7245aca332b30ca12f1b7fa/labs/editorial-103/drop-and-null) 비교했습니다. Query DSL에서 `must_not`으로 `status`가 `closed`인 문서만 제외하면 a·c·d가 남았습니다. ES|QL의 `WHERE status != "closed"`는 a만 남겼습니다. [`OR status IS NULL`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/operators)을 붙이자 두 회차 모두 a·c·d가 나왔습니다. 미확인 티켓도 조사해야 할 때 이 조건을 추가하세요. [핵심 판단](#key-takeaway)

## 태그가 두 개인 문서

빨간 태그가 하나라도 있으면 조사 대상입니다. `keyword` 필드인 `tag`에 a는 red, b는 red와 blue, c는 blue만 넣고 d는 필드를 생략했습니다. 어떤 ID가 남아야 할까요?

[격리 실험](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope)에서 자체 관리형 Elasticsearch 9.6.0 Basic을 두 번 새로 구성했습니다. 두 번 모두 Query DSL의 `term`으로 red를 찾으면 a와 b가 나왔습니다. 아래 ES|QL query는 a만 반환했습니다. [실행 전에 정한 조사 대상](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/search-scope/plan.ko.md)은 a와 b입니다. 이 query로 교체하면 b를 놓칩니다.

```esql
FROM items METADATA _id
| WHERE tag == "red"
| KEEP _id
| LIMIT 10
```

[다중값 필드](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)에서 이 비교는 b에 대해 null을 돌려줍니다. `WHERE` 바로 앞에 [`MV_EXPAND tag`](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand)를 넣어 값마다 행을 만들자 두 번 모두 a와 b가 나왔고, 그 단계를 빼면 다시 a만 남았습니다. 여러 값이 조건에 맞으면 같은 문서가 여러 행에 나타날 수 있습니다. 행 수와 고유 문서 수를 따로 기록하세요.

이번에는 두 검색 모두 단일값 문서만 대상으로 삼았다고 가정해 보세요. 양쪽이 a만 반환하면 서로 다른 ID는 없습니다. 하지만 조사 대상 a와 b에 비춰 보면 두 검색 모두 b를 놓쳤습니다. 기존 검색 결과를 그대로 정답으로 쓰면 이 누락을 찾지 못합니다.

한 문서에 일치하는 태그가 두 개라면 어떻게 될까요? [별도 시험](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck)에서 b의 blue를 rose로 바꾸고 r로 시작하는 태그를 찾았습니다. 두 회차 모두 Query DSL의 `prefix`는 a와 b를 한 번씩 반환했습니다. ES|QL에서 `MV_EXPAND tag | WHERE tag LIKE "r*"`를 쓰면 b가 두 행에 나옵니다. 이 예제처럼 index 안에서 `_id`가 고유하고 문서마다 한 번만 조치한다면 필터 뒤에 `STATS BY _id`를 넣어 a와 b를 한 행씩 남깁니다. 태그별로 조치할 때는 두 행을 유지하세요.

[핵심 판단](#key-takeaway)

## 판단 기준

두 문서에 같은 형식의 `keyword` 필드를 두고 A팀을 찾았습니다. 필수 일치 조건을 명시한 Query DSL과 ES|QL은 모두 ID `a`만 반환했습니다. 이 비교는 분석된 문장 검색이나 KQL까지 검증하지 않습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**건수만으로는 검색을 교체하지 마세요. 같은 두 건이라도 오늘 조사할 결제 오류가 빠질 수 있습니다.**

검색 담당자는 먼저 원본 로그에서 조사할 대상과 대상별 조치 횟수를 적으세요. 한 클러스터에서 기본 라우팅을 쓰고 문서마다 한 번씩 조사한다면 index와 문서 ID를 한 쌍으로 기록합니다. 오늘 결제 오류 `(logs-24, b)` 대신 어제 주문 오류 `(logs-23, b)`가 나온다면 `b` 하나가 빠지고 다른 `b`가 잘못 들어온 겁니다. 사용자 지정 라우팅을 쓴다면 원본에서 고유성을 확인한 이벤트 ID를 쓰세요.

기간과 데이터를 고정하고 기존 검색과 새 검색의 결과를 각각 원본 목록과 대조하세요. 일부만 받았다면 교체를 보류하고 전체 결과를 다시 받으세요. 두 검색 모두 대상과 조치 횟수가 원본과 일치해야 이 조사에서 동등하다고 판단할 수 있습니다. 기존 검색만 틀렸다면 오류 수정으로 따로 검토하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 검색창이 있는 서비스(상품, 문서, 고객지원) | Query DSL. 하이라이트, 페이지 넘김, retriever가 필요 |
| 로그, 보안 이벤트를 표로 분석 | ES\|QL |
| Kibana에서 빠르게 좁혀 보기 | KQL. 같은 문자열을 DSL `kql`과 ES\|QL `KQL()`에서 재사용 |
| 이벤트 순서, 빠진 이벤트 | EQL |
| 계산이나 집계가 들어간 알림 | ES\|QL을 쓰는 Elasticsearch query rule 또는 Security ES\|QL rule. 시간대 확인 |
| Transform, datafeed, Watcher | Query DSL로 조건 작성 |
| BI 도구 연결 | SQL과 JDBC/ODBC |
| KQL 조건을 ES\|QL로 옮김 | `KQL()`로 시험하고, 단어 검색은 `MATCH`로 찾은 ID와 비교 |

## 참고 문서

- [Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)
- [KQL syntax reference](https://www.elastic.co/docs/reference/query-languages/kql)
- [KQL query (Query DSL)](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)
- [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type)
