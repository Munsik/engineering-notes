---
title: "Elasticsearch 검색 언어 선택 기준과 Query DSL·ES|QL·KQL 비교"
description: "실행할 화면이나 API가 지원하는 언어를 먼저 확인합니다. 같은 조건을 옮겨도 필드 타입과 문자열 분석 방식에 따라 결과가 달라지므로 같은 데이터로 건수를 대조합니다."
related:
  - search/02-query-dsl
  - search/03-esql
  - detection/01-trustworthy-alerting
sidebar:
  label: 01. Query language 고르기
  order: 1
---

Discover에서 찾은 주문을 애플리케이션에서는 찾을 수 없습니다. KQL로 쓴 조건을 Query DSL이나 ES|QL로 옮길 때 어떤 필드와 비교 방식을 유지해야 같은 주문이 나올까요?

:::note[기준]
- Elasticsearch, Kibana 9.5.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 기능마다 GA 버전이 다른 경우는 본문에 따로 적었습니다.
- 실측은 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, JVM heap 1GB, 보안 끔)에서 했습니다. 실험 코드와 결과는 [`labs/search/query-languages/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-languages)에 있습니다.
- 본문의 Dev Tools 요청은 [`labs/search/console/01-query-languages.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 모아 두었고, ECH 9.5.5에서 모두 실행해 확인했습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 일곱 가지 표현이 반환하는 문서 ID도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## 일곱 가지 언어

공식 문서가 나열하는 query language는 일곱 가지입니다([Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)).

| 언어 | 실행 위치 | 결과 형태 | 잘하는 일 | 하지 못하거나 불편한 일 |
| --- | --- | --- | --- | --- |
| Query DSL | `_search` API | 문서 목록(hits)과 집계 | 관련도 점수, 하이라이트, 페이지 넘김, 집계, retriever로 묶는 hybrid 검색 | JSON이 길어지고, 결과를 가공하거나 다른 index와 붙이기 어려움 |
| ES\|QL | `_query` API, Kibana 여러 화면 | 표(열과 행) | 필터, 계산, 집계, `LOOKUP JOIN`, 파싱을 한 줄의 pipe로. 검색 함수와 `_score`도 씀 | 일반 `FROM` 질의는 기본 설정에서 `LIMIT` 생략 시 1,000행, 상한 10,000행 ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)) |
| PromQL | ES\|QL 안의 source command | 표 | Prometheus 문법으로 시계열 조회. 9.5 GA, 9.4 preview | 시계열 data stream 전용 |
| EQL | `_eql` API | 이벤트와 sequence | "A 다음 B" 같은 순서, 빠진 이벤트 찾기. `@timestamp`가 있어야 함 | 집계와 변환 |
| Elasticsearch SQL | `_sql` API, JDBC/ODBC | 표 | BI 도구 연결. `_sql/translate`로 Query DSL을 볼 수 있음 | 새 분석 기능은 ES\|QL 쪽에 먼저 들어옴 |
| KQL | Kibana 검색창, Query DSL `kql` query, ES\|QL `KQL()` | 필터 | 필드 조건을 짧게 쓰기 | 필터만 함. 집계, 변환, 정렬은 하지 않음([KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql)) |
| Lucene query syntax | Kibana 검색창, `query_string` query | 필터와 점수 | 정규식, fuzzy, 와일드카드 | nested object와 scripted field를 검색하지 못함([Lucene query syntax](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax)). 문법 오류가 나기 쉬움 |

KQL은 Kibana에서만 쓰는 언어로 알려져 있지만, 9.1부터 Query DSL의 [`kql` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)가 GA여서 `_search`에서도 받습니다(9.0은 preview). ES|QL에서는 `KQL()` 함수로 씁니다. 그래서 같은 KQL 문자열을 Kibana 검색창, `_search`, ES|QL 세 곳에서 그대로 씁니다.

![Discover 검색창의 언어 메뉴. 같은 화면에서 KQL과 Lucene을 고르고, 오른쪽 위 "Query in ES|QL"로 ES|QL 편집기로 바꿉니다.](../../../assets/search/discover-language-switch.jpg)

## 고르는 순서

먼저 "결과를 누가, 어떤 형태로 쓰는가"를 묻습니다. 아래 순서는 제가 고객과 언어를 정할 때 쓰는 방법입니다.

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
  A --> G{"Prometheus 메트릭 query를<br/>그대로 옮김"}
  G --> PROMQL["PromQL(ES|QL 안)"]
```

- 사용자가 검색어를 넣고 관련도 순서로 결과를 보는 서비스는 Query DSL을 기본으로 둡니다. 하이라이트, `search_after` 페이지 넘김, search template, retriever 조합이 모두 `_search`에 있습니다.
- 로그와 보안 이벤트를 분석해 표로 보거나 dashboard, 알림, Agent Builder tool로 넘기는 일은 ES|QL로 시작합니다. 한 query 안에서 필터, 계산, 집계, 조인이 이어지고 결과가 표라서 다음 단계로 넘기기 쉽습니다.
- KQL은 화면에서 좁혀 보는 용도로 둡니다. 저장해 두고 오래 쓸 조건이 계산이나 집계를 필요로 하면 ES|QL로 옮깁니다.
- Lucene 문법은 정규식이나 fuzzy가 꼭 필요할 때만 씁니다. `*error`처럼 앞이 열린 와일드카드는 term dictionary 전체를 훑습니다([운영 06](../../operations/06-expensive-queries/#위험한-query-유형)).
- SQL은 BI 도구 연결용으로 둡니다. 새로 짜는 분석은 ES|QL이 기능을 더 빨리 받습니다.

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

100만 건의 synthetic 로그에서 "payment 서비스이고, 레벨이 ERROR 또는 WARN이고, status code가 500 이상"이라는 조건을 일곱 가지 방법으로 썼습니다.

| 방법 | 조건 | 건수 |
| --- | --- | --- |
| Query DSL `bool.filter` | `term`, `terms`, `range` | 677 |
| Query DSL `kql` | `service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500` | 677 |
| Query DSL `query_string` | `service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500` | 677 |
| ES\|QL `WHERE` | `service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500` | 677 |
| ES\|QL `KQL()`, `QSTR()` | 위의 KQL, Lucene 문자열 그대로 | 677, 677 |
| SQL | `WHERE "service.name" = 'payment' AND ...` | 677 |

조건을 받는 필드가 `keyword`와 숫자일 때는 언어가 달라도 결과가 같습니다. `_sql/translate`를 부르면 SQL의 `WHERE`가 `term` query로 바뀐 것을 볼 수 있습니다.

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

# Query DSL kql(9.1 GA). Kibana 검색창의 문자열 그대로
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

결과가 달라지는 것은 `text` 필드에서입니다.
- KQL과 Query DSL `match`는 `text` 필드의 analyzer를 탑니다.
- ES|QL의 `==`와 `LIKE`는 `text` 필드를 `keyword`처럼 다룹니다. 대소문자를 구분하고 전체 문자열이 같아야 합니다([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).

그래서 KQL로 만든 조건을 ES|QL `WHERE`로 옮기면 건수가 줄어들 수 있습니다. 옮길 때는 `KQL()`이나 `MATCH()`로 감싸면 같은 결과가 나옵니다. 자세한 내용은 [03](../03-esql/#text-필드에서-생기는-차이)에 있습니다.

![ES|QL 편집기에서 KQL 문자열을 `KQL()`로 감싼 query. 같은 조건을 KQL 검색창에 넣었을 때와 같은 1,325건이 나옵니다(ECH 9.5.5 lab).](../../../assets/search/discover-esql-kql-function.jpg)

## 기능별로 받는 언어

같은 조건을 여러 기능에 쓰려면 기능이 어떤 언어를 받는지 알아야 합니다.

| 기능 | 받는 언어 | 근거 |
| --- | --- | --- |
| Discover | KQL, Lucene, ES\|QL | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Dashboard | 검색창은 KQL, Lucene. 패널은 data view 기반 또는 ES\|QL | 같은 문서 |
| Elasticsearch query rule | Query DSL, ES\|QL, KQL, Lucene. DSL은 `query`, `fields`, `_source`, `runtime_mappings`만 씀 | [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) |
| Security detection rule | custom query, threshold, indicator match, new terms는 KQL 또는 Lucene. 순서는 EQL rule, 집계와 변환은 ES\|QL rule | [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type) |
| Maps | ES\|QL layer(beta) | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Agent Builder | ES\|QL tool(parameter를 받는 query), index search tool(검색 방식을 agent가 정함). 9.3 GA | [ES\|QL tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/esql-tools), [Index search tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools) |
| Security Timeline | 기본 query 창은 KQL, Correlation 탭은 EQL, ES\|QL 탭은 ES\|QL | [Timeline](https://www.elastic.co/docs/solutions/security/investigate/timeline) |
| SLO(custom query 등) | good, total 이벤트와 대상 문서를 KQL filter로 지정 | [Create an SLO](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-slo) |
| Workflows | `elasticsearch.search`(Query DSL), `elasticsearch.esql.query`(ES\|QL). 9.4 GA | [Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch), [Step types](https://www.elastic.co/docs/explore-analyze/workflows/reference/step-types) |
| Transform | `source.query`에 Query DSL | [Create transform API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-transform-put-transform) |
| ML anomaly detection datafeed | Query DSL | [Create datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) |
| Watcher | search input에 Query DSL | [Watcher](https://www.elastic.co/docs/explore-analyze/alerting/watcher) |

Query DSL은 Transform, datafeed, Watcher처럼 오래전부터 있던 기능이 공통으로 받는 언어입니다. ES|QL은 dashboard, 알림, agent, workflow처럼 최근 기능으로 넓어지고 있습니다. KQL은 Security rule, Timeline, SLO처럼 조건만 거는 화면에 남아 있습니다. 그래서 운영 중인 환경에서는 같은 조건이 세 언어로 흩어져 있는 경우가 많고, 조건을 바꿀 때 어느 기능에 어떤 언어로 들어가 있는지부터 찾게 됩니다.

![Elasticsearch query rule을 만드는 화면. 한 rule 유형 안에서 KQL or Lucene, Query DSL, ES|QL 중 하나를 고릅니다.](../../../assets/search/es-query-rule-query-type.jpg)

## 옮겨 쓸 때 달라지는 점

- **행 수 한도.** 일반 `FROM` 질의는 [기본 설정](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit)에서 `LIMIT`을 생략하면 최대 1,000행을 반환하고, 직접 지정해도 10,000행을 넘지 않습니다. 두 설정은 따로 바꿀 수 있습니다. [Discover](https://www.elastic.co/docs/explore-analyze/discover/esql-results)에서 결과를 내보낼 때와 시계열 집계를 할 때는 별도 한도가 적용됩니다. [Elasticsearch 9.6.0 API에서 두 번](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.ko.md) 확인한 결과, `STATS total = COUNT(*) | LIMIT 5`는 입력 10,003건을 모두 셌습니다. `LIMIT 5`를 `STATS` 앞으로 옮기자 5건만 셌습니다. 둘 다 반환한 결과는 한 행입니다.
- **점수**: ES|QL은 `METADATA _score`를 요청하지 않으면 `MATCH`도 필터로만 동작합니다. 관련도 순서가 필요하면 `METADATA _score`와 `SORT _score DESC`를 같이 씁니다([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).
- **시간대**: 9.4부터 Discover, dashboard, Maps의 ES|QL은 Kibana의 `dateFormat:tz`를 따릅니다([Timezone handling](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana#esql-kibana-timezone)). rule은 이 설정을 쓰지 않습니다. 9.5에서 ES|QL을 쓰는 Elasticsearch query rule은 query 앞에 `SET time_zone`(9.4 GA)이 없으면 UTC로 돕니다. 9.6부터는 쿼리에 시간대를 지정하지 않으면 클러스터의 `esql.query.settings.time_zone`을 따릅니다. 둘 다 설정하지 않으면 UTC를 씁니다. 업무 시간 조건을 rule로 옮길 때는 `SET time_zone="Asia/Seoul";`을 query 앞에 둡니다([Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query#rule-type-es-query-esql-timezone)). rule에 넣기 전에 Dev Tools에서 같은 query로 시간이 서울 기준으로 잘리는지 봅니다.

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

- **KQL과 Lucene의 차이**: KQL은 정규식과 fuzzy를 지원하지 않습니다. Lucene은 nested object를 검색하지 못합니다. 두 문법은 연산자 표기도 다르므로(`and`와 `AND`, 범위 표기) 문자열을 그대로 바꿔 넣으면 안 됩니다.

<span id="건수가-같으면-문서도-같을까"></span>

## 같은 건수에서 문서 ID 대조

로컬 9.6.0에 seed 42로 로그 100만 건을 만들고 원본 순번 `seq`를 붙였습니다. 같은 index에 결제 서비스의 WARN·ERROR 중 상태 코드 500 이상을 찾는 7개 표현을 각각 두 번 실행했습니다. 세 DSL query, 세 ES|QL 표현과 SQL이 모두 매회 677건을 반환했습니다.

정렬한 ID 집합에서 서로 한쪽에만 있는 ID 수는 모든 비교에서 0개였습니다. 값이 크면 괄호 우선순위, 필드 타입, 분석기와 반환 상한부터 맞춰 보세요. 여기서는 반환 한도를 5,000건으로 뒀습니다. 이 일치는 해당 조건에 한정되며 실행 속도나 관련도 순서는 비교하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [language1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language1.json) · [language2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language2.json)

## 판단 기준

두 문서에 같은 형식의 `keyword` 필드를 두고 A팀을 찾았습니다. 필수 일치 조건을 명시한 Query DSL과 ES|QL은 모두 ID `a`만 반환했습니다. 이 비교는 분석된 문장 검색이나 KQL까지 검증하지 않습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**질의 언어를 바꿀 때는 같은 입력에서 일치한 문서 ID를 비교하세요.**

화면이 지원하는 문법이라도 분석된 문자열과 정확한 값의 비교는 다를 수 있습니다. 결과가 갈리면 필드 타입과 분석 결과를 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 검색창이 있는 서비스(상품, 문서, 고객지원) | Query DSL. 하이라이트, 페이지 넘김, retriever가 필요 |
| 로그, 보안 이벤트를 표로 분석 | ES\|QL |
| Kibana에서 빠르게 좁혀 보기 | KQL. 같은 문자열을 DSL `kql`과 ES\|QL `KQL()`에서 재사용 |
| 이벤트 순서, 빠진 이벤트 | EQL |
| 계산이나 집계가 들어간 알림 | ES\|QL을 쓰는 Elasticsearch query rule 또는 Security ES\|QL rule. 시간대 확인 |
| Transform, datafeed, Watcher | Query DSL만 받음 |
| BI 도구 연결 | SQL과 JDBC/ODBC |
| KQL 조건을 ES\|QL로 옮김 | `text` 필드는 `==` 대신 `KQL()`이나 `MATCH()` |

## 참고 문서

- [Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)
- [KQL syntax reference](https://www.elastic.co/docs/reference/query-languages/kql)
- [KQL query (Query DSL)](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)
- [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type)
