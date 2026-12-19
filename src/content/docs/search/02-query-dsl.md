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
---

검색 대상 팀을 좁히는 필터를 추가했더니 오히려 결과가 늘었습니다. 기존 `should` 절이 여전히 필수 조건인지, 순위에만 영향을 주는지 어떻게 구분할까요?

:::note[기준]
- Elasticsearch 9.5.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 실측은 로컬 Elasticsearch 9.5.7 단일 노드(vCPU 1, JVM heap 1GB, 보안 끔)에서 했습니다. 데이터는 synthetic 로그 100만 건(`lab-logs`, primary 1개, force merge 후 segment 1개)과 같은 생성기의 30만 건입니다. 단일 노드라 절대 시간보다 cache 통계와 결과 건수에 의미가 있습니다. 실험 코드와 결과는 [`labs/search/query-dsl/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-dsl)에 있습니다.
- 비용이 큰 query 유형(큰 terms 집계, 깊은 페이지, 앞이 열린 wildcard, script)과 보호 설정은 [운영 06](../../operations/06-expensive-queries/)에서 다뤘습니다.
- 본문의 Dev Tools 요청은 [`labs/search/console/02-query-dsl.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 모아 두었고, ECH 9.5.5에서 모두 실행해 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## query context와 filter context

같은 조건도 어디에 두느냐에 따라 두 가지로 실행됩니다([Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)).

| | query context | filter context |
| --- | --- | --- |
| 묻는 것 | 얼마나 잘 맞는가(`_score` 계산) | 맞는가, 아닌가 |
| 어디서 | `query`, `bool.must`, `bool.should` | `bool.filter`, `bool.must_not`, `constant_score.filter`, `filter` 집계 |
| cache | 하지 않음 | query cache 후보 |
| 쓰임 | 검색어처럼 순위에 영향을 줘야 하는 조건 | 기간, 상태값, 카테고리, 권한처럼 맞고 틀림만 있는 조건 |

공식 문서는 점수에 영향을 줘야 하는 조건만 query context에 두고 나머지는 모두 filter context에 두라고 권합니다.

### query cache가 실제로 걸리는 조건

filter context라고 해서 모두 cache에 들어가지는 않습니다([Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)).

- `term` query는 cache 대상이 아닙니다. 이미 충분히 빨라서입니다.
- 여러 번 쓰인 query만 cache합니다. Elasticsearch가 사용 이력을 보고 정합니다.
- segment 단위로 cache합니다. 문서가 1만 건 이상이고 shard 문서의 3% 이상인 segment만 대상입니다. merge가 일어나면 cache가 무효가 될 수 있습니다.
- 기본 크기는 heap의 10%, 최대 10,000개 query입니다.

같은 조건 세 개(`term` 1개, `terms` 1개, `range` 1개)를 `must`와 `filter`에 각각 넣고 40번 보냈습니다.

| 위치 | `max_score` | query cache에 새로 들어간 항목 | 적중 |
| --- | --- | --- | --- |
| `must` | 4.08 | 1 | 42 |
| `filter` | 0.0 | 3 | 84 |
| `filter`에 `term` 하나만 | 0.0 | 0 | 0 |

`filter`에 둔 쪽이 `terms`, `range`와 둘을 묶은 조건까지 cache에 올렸습니다. `term` 하나만 둔 경우는 문서 설명대로 한 번도 cache되지 않았습니다. `must`에서도 항목 하나가 cache에 들어갔습니다. 100만 건 단일 segment에서는 두 방식 모두 수 ms 안이라 시간 차이는 의미 있게 재지 못했습니다. 점수 계산과 cache의 차이는 문서 수와 동시 요청이 늘수록 커집니다.

`must`에서 cache에 들어간 것은 `terms`였습니다. ECH 9.5.5에서 20만 건, segment 1개인 index로 `must`에 조건을 하나씩, 둘씩 넣어 40번씩 보냈습니다.

| `must`에 둔 조건 | query cache에 새로 들어간 항목 |
| --- | --- |
| `term`, `range`, `term` + `range` | 0 |
| `terms`, `term` + `terms`, `terms` + `range`, 셋 모두 | 1 |

`must`의 `terms`는 점수가 1로 고정됩니다. Lucene은 term이 16개 이하인 `terms`를 segment마다 `ConstantScoreQuery`로 바꿔 실행하고, `ConstantScoreQuery`는 안쪽 query를 점수 없이 실행하므로 query cache를 거칩니다(Lucene 소스 `AbstractMultiTermQueryConstantScoreWrapper.java`, `ConstantScoreQuery.java`). 점수를 계산하는 절은 cache 대상이 아니라는 설명과 어긋나지 않습니다. `terms`가 안에서 점수 없는 query로 바뀌었을 뿐입니다.

![Search Profiler. `must`에 둔 조건은 Lucene query에 `+`로, `filter`에 둔 조건은 `#`으로 표시됩니다. `#`은 점수를 계산하지 않는 절입니다.](../../../assets/search/search-profiler-must-filter.jpg)

## bool의 네 가지 절

| 절 | 의미 | 점수 | 이럴 때 |
| --- | --- | --- | --- |
| `must` | 모두 맞아야 함(AND) | 더함 | 검색어 조건 |
| `filter` | 모두 맞아야 함(AND) | 0 | 기간, 상태, 권한, 카테고리 |
| `should` | 하나 이상 맞으면 좋음(OR) | 더함 | 순위를 올리는 조건, 또는 `minimum_should_match`와 함께 OR 조건 |
| `must_not` | 맞으면 제외(NOT) | 0 | 제외 조건 |

([Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query))

### should와 minimum_should_match

`should`의 동작은 같은 `bool`에 무엇이 같이 있느냐에 따라 바뀝니다.

- `should`만 있으면 `minimum_should_match` 기본값은 1입니다. OR 조건처럼 동작합니다.
- `must`나 `filter`가 같이 있으면 기본값은 0입니다. `should`는 점수만 올리고 결과를 줄이지 않습니다.

"payment 서비스 중에서 ERROR이거나 503인 것"을 의도하고 쓴 query의 건수입니다.

| query | 건수 |
| --- | --- |
| `filter: [service=payment]` | 125,063 |
| `filter: [service=payment]`, `should: [level=ERROR, status=503]` | 125,063 |
| 위와 같고 `"minimum_should_match": 1` | 8,652 |
| `filter: [service=payment, {bool: {should: [level=ERROR, status=503]}}]` | 8,652 |

두 번째 query는 `should`가 아무 일도 하지 않아 payment 전체가 나왔습니다. OR 조건으로 쓰려면 `minimum_should_match: 1`을 명시하거나, 마지막 줄처럼 `should`만 든 `bool`을 `filter` 안에 넣습니다. 뒤쪽 방식은 OR 조건까지 filter context에 들어가 점수 계산을 하지 않습니다.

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

### 짤 때 지키는 것

- 검색어 조건만 `must`에, 나머지는 `filter`에 둡니다.
- 제외 조건은 `must_not`입니다. `must_not`만 있는 `bool`은 모든 문서에 점수 0을 줍니다.
- `bool` 중첩은 얕게 둡니다. 공식 문서도 깊은 중첩이 느려질 수 있다고 적고 있습니다.
- 어떤 조건이 맞았는지 확인하려면 `_name`을 붙입니다. 응답의 `matched_queries`에 이름이 나옵니다.

네 절을 모두 쓰면 이런 구조가 됩니다. 검색어만 `must`에 두고, 순위를 올리는 조건은 `should`, 나머지는 `filter`와 `must_not`입니다.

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

응답의 hit마다 `"matched_queries": ["q_message", "boost_error", "f_service"]`처럼 맞은 절의 이름이 붙습니다. ERROR가 아닌 문서에는 `boost_error`가 빠지고 점수만 낮아집니다.

## 자주 쓰는 query

| query | 대상 필드 | 쓰임 | 주의 |
| --- | --- | --- | --- |
| `term`, `terms` | `keyword`, 숫자, `date`, `ip` | 정확히 같은 값 | `text` 필드에 쓰면 analyzer를 거치지 않아 대개 0건 |
| `range` | 숫자, `date`, `ip` | 범위 | 날짜에 `now`를 쓰면 cache가 어려움(아래) |
| `exists` | 모든 타입 | 값이 있는지 | |
| `match` | `text` | 단어 검색. `operator`, `minimum_should_match`, `fuzziness` | `keyword`에 쓰면 `term`처럼 동작 |
| `match_phrase` | `text` | 순서가 맞는 구 | `match_only_text`에서는 `_source`를 읽어 느림 |
| `multi_match` | 여러 `text` | 여러 필드에서 검색 | 필드가 많을수록 느림. `copy_to`로 줄임 |
| `query_string` | 여러 필드 | Lucene 문법 | 사용자 입력에 쓰면 문법 오류가 남. 사용자 입력에는 `simple_query_string` |
| `prefix`, `wildcard`, `regexp`, `fuzzy` | `keyword`, `text` | 부분 문자열 | expensive query. 자주 쓰면 `wildcard` 타입이나 `index_prefixes` |
| `kql` | 여러 필드 | KQL 문자열을 그대로 받음(9.1 GA) | |

## mapping이 검색을 바꾸는 지점

같은 로그 30만 건을 세 가지로 넣었습니다.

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

첫 요청은 0건, 두 번째는 맞는 건수가 나옵니다. 세 번째 응답에서 `host.ip`가 `ip`가 아니라 `text`와 `keyword` 하위 필드로 잡힌 것도 확인됩니다.

| 항목 | dynamic 기본 | 명시 mapping | logs data stream 기본 |
| --- | --- | --- | --- |
| index mode | standard | standard | logsdb |
| `host.name` | `text` + `.keyword` | `keyword` | `keyword` |
| `host.ip` | `text` + `.keyword` | `ip` | `ip` |
| `message` | `text` + `.keyword` | `match_only_text` | `match_only_text` |
| 필드 수(field caps) | 55 | 38 | 45 |
| 저장 크기(force merge 후) | 128MB | 103MB | 60MB |
| `term host.name: host-00007` | 0건 | 1,499건 | 1,499건 |
| `term host.ip: 10.0.0.0/24` | 0건 | 300,000건 | 300,000건 |
| `match_phrase message` 10건 반환 | 6ms | 358ms | 322ms |

![mapping 없이 넣은 index의 Mappings 화면. `host.name`은 Text와 keyword multi-field 두 개로, `host.ip`도 ip가 아니라 Text로 잡혔습니다.](../../../assets/search/index-mapping-dynamic-host.jpg)

표에서 볼 것은 세 가지입니다.

1. dynamic 기본은 문자열을 모두 두 필드로 만듭니다. `text`와 `.keyword`(`ignore_above` 256)입니다([Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)). 같은 값을 두 번 색인하므로 명시 mapping보다 24% 컸습니다.
   - `host.name`에 `term`을 쓰면 0건입니다. standard analyzer가 `host`, `00007`로 나눠 저장했기 때문입니다. `host.name.keyword`를 써야 맞습니다.
   - IP는 `ip`로 잡히지 않아 CIDR 조회를 할 수 없습니다.
   - 256자를 넘는 값은 `.keyword`에 들어가지 않아 정확히 일치하는 검색에서 빠집니다.
2. logs data stream은 dynamic 기본과 다릅니다. 내장 `ecs@mappings`는 `message`를 `match_only_text`로, 알 수 없는 문자열을 `keyword`(`ignore_above` 1024)로 mapping합니다. `logs@mappings`는 `date_detection`을 끕니다(Elasticsearch 소스 `x-pack/plugin/core/template-resources/src/main/resources/`의 `ecs@mappings.json`, `logs@mappings.json`, main 브랜치에서 확인). 9.0부터 새로 만드는 logs data stream은 logsdb index mode가 기본이라([Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)) 크기도 가장 작았습니다.
3. `match_only_text`는 구 검색이 느립니다. 위치 정보를 저장하지 않아 `match_phrase`가 `_source`를 읽어 확인합니다. 점수도 모두 1.0입니다([match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)). 실측에서는 `text`보다 50배 이상 느렸습니다. 로그를 주로 단어로 찾는다면 문제가 되지 않습니다. 사람이 `"..."`로 구 검색을 자주 한다면 그 필드만 `text`로 바꾸는 것을 검토합니다.

### 검색을 위해 mapping에서 정할 것

| 값의 성격 | 타입 | 이유 |
| --- | --- | --- |
| 상태값, 코드, 호스트명, 사용자 ID | `keyword` | `term`, 집계, 정렬 |
| 주문번호처럼 숫자로 된 ID | `keyword`(범위 검색이 필요하면 multi-field로 숫자도) | 공식 문서는 `term` 조회에 `keyword`가 대개 더 빠르다고 함 |
| 사람이 읽는 문장(제목, 본문) | `text`와 언어 analyzer | 단어 검색, 구 검색, 점수 |
| 로그 메시지 | `match_only_text`(구 검색이 잦으면 `text`) | 저장 공간 |
| 부분 문자열 검색이 잦은 값(URL, 명령줄) | `wildcard` | 앞이 열린 패턴도 expensive query에서 빠짐 |
| index마다 값이 하나로 정해진 필드 | `constant_keyword` | 맞지 않는 index는 query 전에 건너뜀. ES\|QL에도 같은 효과 |
| 검색하지 않고 집계와 정렬만 하는 값 | `index: false`(doc values 유지) | 디스크 절약. ES\|QL도 doc values로 읽음 |

로그 index를 새로 만들 때 제가 출발점으로 쓰는 template입니다. 모르는 문자열은 `keyword`로 받고, 아는 필드만 타입을 정합니다. logs data stream 기본 mapping과 같은 방향이고, 일반 index에서 쓸 때를 위한 것입니다.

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

# CIDR, 숫자 범위, mapping에 없던 문자열(user)의 term이 모두 맞음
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

숫자 ID는 같은 값 100만 건을 `long`과 `keyword`로 넣고 300개를 `term`으로 조회해 봤습니다. profile 기준 query 단계 중앙값이 `long` 43µs, `keyword` 43~52µs로 이 크기에서는 차이가 없었습니다. 디스크는 `keyword`가 16.5MB, `long`이 10.2MB였습니다. 차이는 ID 여러 개를 한 번에 찾을 때 드러났습니다. ECH 9.5.5에서 고유 ID 200만 건(segment 1개)에 `terms`로 ID 여러 개를 넣고, profile의 query 시간 중앙값(20회)을 쟀습니다.

| `terms`에 넣은 ID 수 | `long` | `keyword` |
| --- | --- | --- |
| 1개(`term`) | 0.05ms | 0.04ms |
| 10개 | 0.15ms | 0.16ms |
| 100개 | 1.0ms | 0.18ms |
| 1,000개 | 8.0ms, 8.6ms(2회) | 0.83ms, 0.83ms(2회) |

`long`의 `terms`는 Lucene에서 `PointInSetQuery`로 실행되고, 값이 늘수록 BKD tree를 값마다 따라 내려갑니다. `keyword`는 terms dictionary에서 값을 찾습니다. 주문 번호 목록이나 사용자 ID 목록으로 거르는 화면처럼 ID를 수십 개 이상 한 번에 넣는 경우가 공식 권장이 효과를 내는 조건입니다. 범위 검색이 필요 없는 ID는 `keyword`로 둡니다. 계정 ID 100개처럼 값 하나가 문서 수천 건에 걸리는 경우는 두 타입이 비슷했습니다(약 10만 건 일치, `long` 10.9ms, `keyword` 12.0ms).

## 색인 시점에 미리 해 두기

공식 튜닝 가이드에서 Query DSL에 효과가 있는 항목입니다([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)).

- 찾는 필드 수를 줄입니다. `multi_match`나 `query_string`은 필드가 많을수록 느립니다. 여러 필드를 `copy_to`로 한 필드에 모아 그 필드만 찾습니다.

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
- 조인을 피합니다. `nested`는 몇 배, parent-child는 수백 배 느려질 수 있습니다. 비정규화로 해결되면 그쪽이 낫습니다.
- **`index_phrases`, `index_prefixes`**: 구 검색이나 prefix 검색이 많은 `text` 필드에 둡니다. `index_prefixes`는 Query DSL에만 효과가 있고 ES|QL과 EQL은 쓰지 않습니다. `index_phrases`는 ES|QL `MATCH_PHRASE`에도 효과가 있습니다.
- **index sorting**: 자주 같이 거는 조건(AND)이 있으면 그 필드로 정렬해 두면 빨라집니다. 대신 색인이 조금 느려집니다. ES|QL도 `SORT` 순서가 index 정렬과 같으면 segment를 끝까지 읽지 않고 멈춥니다.
- **eager global ordinals**: `terms` 집계를 자주 하는 `keyword` 필드에 둡니다. heap을 더 쓰고 refresh가 느려질 수 있습니다. ES|QL `STATS BY`에는 효과가 없습니다.
- **쓰기가 끝난 index는 force merge**: 시간 기반 index처럼 더 쓰지 않는 index만 대상입니다([설계 02](../../data/02-merge-and-force-merge/)).

## 요청 시점에 줄이기

### 날짜를 반올림하고, cache 두 가지를 구분한다

Elasticsearch에는 검색 cache가 두 가지 있습니다.

| | query cache | shard request cache |
| --- | --- | --- |
| 담는 것 | filter context 조건이 맞는 문서 집합(segment별) | shard별 응답 전체(집계, `hits.total`) |
| 대상 | filter context의 cache 가능한 query | 기본은 `size: 0` 요청만 |
| 키 | query | 요청 JSON 전체의 hash |
| 무효화 | merge 등으로 segment가 바뀔 때 | refresh로 내용이 바뀔 때 |

([Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache))

`now`를 쓴 범위는 매 순간 값이 바뀌어 cache하기 어렵습니다. 분 단위로 반올림(`now-1h/m`)하면 같은 분 안의 요청이 query cache를 공유합니다. 같은 요청을 20번 보낸 결과입니다.

| 범위 | query cache 적중 | 미적중 | request cache 적중(`size: 0`) |
| --- | --- | --- | --- |
| `now-1h` ~ `now` | 19 | 24 | 0 |
| `now-1h/m` ~ `now/m` | 36 | 7 | 0 |
| 절대 시각(Kibana가 보내는 형태) | | | 19 |

반올림하면 query cache 적중이 거의 두 배가 됐습니다. 반면 request cache는 반올림해도 적중하지 않았습니다. 공식 문서도 `now`를 쓰는 query 대부분은 request cache에 들어가지 않는다고 적고 있습니다.
예외가 하나 있었습니다. 범위가 shard의 데이터 전체를 덮어 Elasticsearch가 범위 조건을 지울 수 있을 때(`now-4h/m`로 데이터 전체를 덮은 경우)는 request cache에 들어갔습니다.
dashboard처럼 같은 집계를 반복하는 애플리케이션은 시각을 절대값으로 계산해서 보내야 request cache를 씁니다.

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

`request_cache.hit_count`가 요청 횟수만큼 오르면 cache를 쓰는 것입니다. `query_cache.cache_count`는 지금 cache에 들어 있는 filter 수입니다.

### 전체 건수를 세지 않는다

`track_total_hits` 기본값은 10,000입니다. 10,000건까지만 정확히 세고, 넘으면 `"relation": "gte"`로 돌려줍니다([The search API](https://www.elastic.co/docs/solutions/search/the-search-api)).

`@timestamp` 내림차순으로 정렬해 90%가 맞는 조건을 조회했을 때, 기본값 14ms, `true` 14ms, `false` 8ms였습니다. 이 조건에서는 기본값과 `true`의 차이가 측정 오차 안이었고, 건수를 아예 세지 않는 `false`가 가장 빨랐습니다. 화면에 "10,000건 이상"이면 충분하다면 기본값을, 건수가 필요 없는 API라면 `false`를 씁니다.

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
- 같은 사용자의 연속 요청은 `preference`에 세션 값을 주면 같은 shard 복사본으로 가서 node 단위 cache를 같이 씁니다.
- 기본 검색 timeout은 없습니다. `search.default_search_timeout`을 정해 둡니다.

## 확인 방법

- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)는 query와 집계 단계별 시간을 보여 줍니다. profile 자체의 비용이 커서 절대 시간보다 상대 비교에 씁니다.
- Kibana Dev Tools의 Search Profiler가 같은 결과를 그림으로 보여 줍니다.
- `GET <index>/_stats/query_cache,request_cache`의 `hit_count`, `miss_count`, `cache_count`로 cache가 실제로 쓰이는지 봅니다.
- `_validate/query?explain`은 query가 Lucene에서 어떻게 바뀌는지 보여 줍니다. analyzer와 synonym이 적용된 모습도 여기서 봅니다.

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

첫 요청의 `explanation`은 `+(ConstantScore(message:pool) ConstantScore(message:exhausted)) #service.name:payment`였습니다(ECH 9.5.5). `+`는 점수를 더하는 필수 절, `#`은 점수 없는 filter입니다. `match_only_text`라 단어마다 `ConstantScore`가 붙었습니다. 두 번째 요청은 응답의 `profile.shards[].searches[].query`에서 절마다 걸린 시간을 봅니다.

## 판단 기준

A팀만 고르는 `should`는 ID `a` 한 건을 찾았습니다. 두 문서 모두 통과하는 `exists` 필터를 더하자 `a`와 `b`가 나왔습니다. `minimum_should_match: 1`을 지정하면 다시 `a`만 남았습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/main/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**반드시 일치해야 하는 should 조건에는 최소 일치 수를 명시하세요.**

Must나 filter를 추가하면 기본값이 0이 될 수 있습니다. Should가 하나도 맞지 않는 문서를 넣고 결과에서 제외되는지 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 기간, 상태, 권한 조건 | `filter` |
| 검색어 | `must`의 `match` |
| `filter`와 OR 조건 | `should`만 든 `bool`을 `filter` 안에 넣거나 `minimum_should_match: 1` |
| `text` 필드에 `term`을 씀 | 의도가 정확히 같은 값이면 `keyword`(`.keyword`), 단어 검색이면 `match` |
| mapping 없이 적재 중 | 문자열 성격별로 명시 mapping. 로그는 `logs-*-*` data stream 기본 template 활용 |
| 로그에서 구 검색이 잦음 | 그 필드만 `text`로. 나머지는 `match_only_text` |
| 상대 시간(`now`) 조건 | 분 단위 반올림. 반복 집계는 절대 시각으로 보내 request cache 사용 |
| 정확한 전체 건수가 필요 없음 | `track_total_hits` 기본값, 건수가 아예 필요 없으면 `false` |
| 여러 필드에서 검색 | `copy_to`로 필드 수 줄이기 |
| 느린 query 원인 파악 | Profile API, Search Profiler, cache 통계 |

## 참고 문서

- [Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)
- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)
- [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
- [Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
