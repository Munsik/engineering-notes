---
title: 검색
description: 원하는 데이터를 빠르고 정확하게 찾기 위해 query language를 고르는 기준, Query DSL과 ES|QL을 가볍게 쓰는 방법, 한국어 분석기(Nori)와 사용자 사전, Synonyms API 운영까지 순서대로 정리합니다.
sidebar:
  label: 개요
  order: 0
---

검색이 느리거나 결과가 이상하다는 문의를 따라가 보면 원인은 대개 세 곳 중 하나에 있습니다.
query를 짜는 방식, 필드를 매핑한 방식, 그리고 텍스트를 token으로 나누는 방식입니다.
이 컬렉션은 그 세 가지를 차례로 다룹니다. 먼저 검색 효율화(01에서 05)를 정리하고, 이어서 검색 품질을 측정하고 개선하는 글을 더할 예정입니다.

한국어 검색을 기본 시나리오로 씁니다. 로그와 보안 이벤트 검색에도 같은 원리가 적용되므로 예제는 상품 카탈로그와 synthetic 로그를 섞어 씁니다.

:::note[기준]
- Elasticsearch, Kibana 9.5.x 기준입니다. 글마다 맨 위에 기준 버전과 실측 환경을 따로 적었습니다.
- 배포 형태는 self-managed와 Elastic Cloud Hosted(ECH)를 기준으로 합니다.
- 공식 문서로 확인한 내용에는 출처를 달았습니다. 출처가 없는 판단과 권장은 제 현장 경험에서 나온 것이고, 아직 확인하지 못한 내용에는 "확인 필요"라고 표시했습니다. 소스 코드나 직접 실행한 결과로 확인한 내용은 그 근거를 같이 적었습니다.
- 실측 코드와 결과는 저장소의 [`labs/search/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search)에 있습니다. 글마다 본문의 Dev Tools 요청을 [`labs/search/console/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 `.console` 파일로 모아 두었습니다. Dev Tools에 붙여 넣어 위에서부터 실행하면 됩니다.
:::

## 구성

| # | 주제 | 다루는 내용 |
| --- | --- | --- |
| 01 | [Query language 고르기](01-query-languages/) | 일곱 가지 언어의 실행 위치와 잘하는 일, 고르는 순서, Kibana와 Elastic 기능마다 받는 언어, 같은 조건을 옮길 때 달라지는 점 |
| 02 | [Query DSL](02-query-dsl/) | query context와 filter context, `must`, `should`, `filter`, `must_not`의 쓰임과 `minimum_should_match` 함정, query cache와 request cache, 기본 dynamic mapping과 명시 매핑의 검색 차이, 색인 시점에 미리 해 두는 방법 |
| 03 | [ES\|QL](03-esql/) | 주요 command와 버전별 GA, 필터와 검색 함수의 차이, Lucene pushdown, `text` 필드에서 생기는 차이, 공식 anti-pattern과 실측 |
| 04 | [한국어 분석기](04-korean-analysis/) | analyzer 구조, Nori의 `decompound_mode`와 품사 필터, 기본 stoptags의 함정, 사용자 사전을 바꿀 때 재색인이 필요한 이유와 절차, 권장 구성 |
| 05 | [Synonyms API](05-synonyms/) | 사전과 synonym의 역할 분리, search-time `synonym_graph`, Nori와 같이 쓸 때 rule이 조용히 빠지거나 index가 RED가 되는 조건, 검증 index를 거치는 변경 절차 |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| KQL로 만든 조건을 ES\|QL로 옮겼더니 건수가 줄었다 | ES\|QL의 `==`와 `LIKE`는 `text` 필드를 `keyword`처럼 다룹니다. `KQL()`이나 `MATCH()`로 감싸면 analyzer를 탑니다. | [01](01-query-languages/#실측-같은-조건을-언어별로-쓰기), [03](03-esql/#text-필드에서-생기는-차이) |
| `filter`와 `should`를 같이 썼는데 `should`가 무시된다 | `must`나 `filter`가 있으면 `minimum_should_match` 기본값이 0입니다. 조건으로 쓰려면 1을 명시합니다. | [02](02-query-dsl/#should와-minimum_should_match) |
| 점수가 필요 없는 조건은 어디에 두나 | `filter`에 둡니다. 점수를 계산하지 않고, `range`와 `terms` 같은 조건은 query cache에 들어갑니다. `term` 하나는 cache 대상이 아닙니다. | [02](02-query-dsl/#query-context와-filter-context) |
| 매핑을 정하지 않고 넣으면 무엇이 문제인가 | 문자열이 모두 `text`와 `.keyword` 두 필드가 됩니다. `term` query가 0건이 되고, 저장 크기가 커집니다. | [02](02-query-dsl/#매핑이-검색을-바꾸는-지점) |
| ES\|QL에서 `LIKE "*단어*"`를 써도 되나 | 단어 검색이면 `MATCH`나 `MATCH_PHRASE`를 씁니다. inverted index를 씁니다. | [03](03-esql/#문자열-찾기-like-대-검색-함수) |
| 한국어는 기본 analyzer로 안 되나 | standard analyzer는 띄어쓰기로만 나눕니다. "엘라스틱서치를"이 한 token이라 "엘라스틱서치"로 찾지 못합니다. | [04](04-korean-analysis/#같은-문장을-다섯-가지로-나눠-보기) |
| "정상 종료"를 찾았는데 "비정상 종료"가 나온다 | Nori 기본 품사 필터가 접두사 "비"를 지웁니다. 사용자 사전에 넣거나 stoptags를 조정합니다. | [04](04-korean-analysis/#품사-필터와-기본-stoptags) |
| 사용자 사전에 단어를 추가하면 바로 적용되나 | index를 닫았다 열어야 하고, 기존 문서는 다시 색인해야 합니다. 그 전에는 오히려 검색이 안 될 수 있습니다. | [04](04-korean-analysis/#사용자-사전을-바꾸면-생기는-일) |
| synonym을 바꿀 때마다 재색인해야 하나 | search-time synonym을 Synonyms API로 관리하면 재색인 없이 바로 적용됩니다. | [05](05-synonyms/#재색인-없이-바뀌는지) |
| synonym을 넣었는데 적용되지 않는다 | Nori `decompound_mode: mixed`를 search analyzer에 쓰면 복합어가 든 rule이 조용히 빠집니다. | [05](05-synonyms/#nori와-같이-쓸-때-rule이-빠지는-조건) |
| synonym rule을 넣은 뒤 재시작했더니 index가 RED다 | `lenient: false`에서 처리할 수 없는 rule이 set에 저장된 채로 남은 경우입니다. 운영 set에 넣기 전에 검증 index로 거릅니다. | [05](05-synonyms/#lenient-false에서-생기는-시한폭탄) |

## 읽는 순서

01을 먼저 읽기를 권합니다. 02와 03이 각각 Query DSL과 ES|QL만 다루므로 어느 언어를 어디에 쓰는지 01에서 먼저 정하는 편이 좋습니다.
04와 05는 이어서 읽어야 합니다. 05의 synonym 동작이 04의 analyzer 구성을 전제로 합니다.
비용이 큰 query 유형과 보호 설정은 [운영 06](../operations/06-expensive-queries/)에, 필드 수의 비용은 [설계 06](../data/06-mappings-and-fields/)에 있습니다.
