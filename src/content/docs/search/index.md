---
title: 검색
description: 원하는 데이터를 빠르고 정확하게 찾기 위해 query language를 고르는 기준, Query DSL과 ES|QL을 가볍게 쓰는 방법, 한국어 분석기(Nori)와 사용자 사전, Synonyms API 운영, semantic search와 RAG의 검색 계층, LLM context 조립, Agent Builder와 Workflows 운영, RAG와 agent의 답 품질 평가와 trace 관측, 검색 지표와 context 평가까지 순서대로 정리합니다.
sidebar:
  label: 개요
  order: 0
---

검색이 느리거나 결과가 이상하다는 문의를 따라가 보면 원인은 대개 세 곳 중 하나에 있습니다.
query를 짜는 방식, 필드를 mapping한 방식, 그리고 텍스트를 token으로 나누는 방식입니다.
01편부터 05편까지는 검색 성능과 텍스트 분석을 다룹니다. 06편부터 12편까지는 semantic search, RAG, agent를 운영하면서 품질을 측정하고 실패 원인을 찾는 방법을 다룹니다.

한국어 검색을 기본 시나리오로 씁니다. 로그와 보안 이벤트 검색에도 같은 원리가 적용되므로 예제는 상품 카탈로그와 synthetic 로그를 섞어 씁니다.

더 빨리 끝난 검색이 같은 문서를 찾았을까요? 한 가지 질문을 고르고, 바꾸기 전에 기대하는 문서와 빠져서는 안 되는 결과를 적어 두세요. [ES|QL 실행 결과](03-esql/)를 대조하고, 순위가 중요하다면 [상위 결과와 답변에 쓸 근거](12-context-metrics/)까지 확인하세요. 마지막으로 어떤 오류와 비용을 감수할 수 있는지, 언제 변경을 되돌릴지 기록하세요.

:::note[기준]
- Elasticsearch와 Kibana 9.5.x, 9.6.0을 사용했습니다. 실험별 버전과 환경은 각 글에서 확인할 수 있습니다.
- 배포 형태는 self-managed와 Elastic Cloud Hosted(ECH)를 기준으로 합니다.
- 공식 문서로 확인한 내용에는 출처를 달았습니다. 출처가 없는 판단과 권장은 제 현장 경험에서 나온 것이고, 아직 확인하지 못한 내용에는 "확인 필요"라고 표시했습니다. 소스 코드나 직접 실행한 결과로 확인한 내용은 그 근거를 같이 적었습니다.
- 실측 코드와 결과는 저장소의 [`labs/search/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search)에 있습니다. 글마다 본문의 Dev Tools 요청을 [`labs/search/console/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console)에 `.console` 파일로 모아 두었습니다. Dev Tools에 붙여 넣어 위에서부터 실행하면 됩니다.
:::

## 구성

| # | 주제 | 다루는 내용 |
| --- | --- | --- |
| 01 | [Query language 고르기](01-query-languages/) | 일곱 가지 언어의 실행 위치와 잘하는 일, 고르는 순서, Kibana와 Elastic 기능마다 받는 언어, 같은 조건을 옮길 때 달라지는 점 |
| 02 | [Query DSL](02-query-dsl/) | query context와 filter context, `must`, `should`, `filter`, `must_not`의 쓰임과 `minimum_should_match` 함정, query cache와 request cache, 기본 dynamic mapping과 명시 mapping의 검색 차이, 색인 시점에 미리 해 두는 방법 |
| 03 | [ES\|QL](03-esql/) | 같은 문서를 찾는지 확인한 뒤 필터 위치, 실행 계획, 집계값과 처리 시간 비교 |
| 04 | [한국어 분석기](04-korean-analysis/) | analyzer 구조, Nori의 `decompound_mode`와 품사 필터, 기본 stoptags의 함정, 사용자 사전을 바꿀 때 재색인이 필요한 이유와 절차, 권장 구성 |
| 05 | [Synonyms API](05-synonyms/) | 사전과 synonym의 역할 분리, search-time `synonym_graph`, Nori와 같이 쓸 때 rule이 조용히 빠지거나 색인을 다시 열지 못하는 조건, 검증 index를 거치는 변경 절차 |
| 06 | [RAG 검색 계층 구성](06-retrieval-layer/) | 문서 준비, chunking 경계와 크기, EIS Jina 모델과 차원, lexical과 semantic을 합치는 rrf와 linear, reranker, 한국어 문서 실측과 진행 순서 |
| 07 | [LLM context 조립](07-context-assembly/) | 넘길 단위와 양, 출처와 날짜, DLS로 권한을 검색 단계에서 지키기, agent tool의 권한과 재시도, 실패 단계를 가르는 기록 |
| 08 | [모델 의존성과 교체](08-model-dependency/) | 버전마다 다른 기본 endpoint, 같은 차원의 다른 모델로 바꿀 때 조용히 망가지는 검색, dot_product 정규화, 새 index와 alias로 교체 |
| 09 | [Agent와 Workflow 운영](09-agents-in-production/) | 실행 권한 주체, scheduled workflow가 조용히 멈추는 경우, 동시 실행 제한, 정의 백업과 복구, 연결 LLM 교체 |
| 10 | [RAG와 agent 평가](10-rag-evaluation/) | 질문 세트, 결정론적 검사, LLM judge를 직접 붙인 라벨과 다른 judge 모델로 검증하기, 인용 근거를 넘기는 채점, 비용, 점수 하락 알림과 오탐 |
| 11 | [Agent trace 관측과 알림](11-agent-traces/) | 기본 trace에 남는 것, 토큰 비용, 일부러 만든 실패가 찍히는 모습, 공식 알림 예제가 놓치는 실패, rule 반복 동작, 미리 만든 대시보드의 빈 곳 |
| 12 | [검색 지표와 context 평가](12-context-metrics/) | 같은 순위로 Precision, Recall, MRR, MAP, nDCG를 계산하고 답에 필요한 사실이 모델 입력에서 빠진 단계 찾기 |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| KQL로 만든 조건을 ES\|QL로 옮겼더니 건수가 줄었다 | ES\|QL의 `==`와 `LIKE`는 `text` 필드를 `keyword`처럼 다룹니다. 단어 검색이면 `MATCH`로 찾은 ID와 대조하세요. 태그가 여러 개면 값을 펼치기 전후의 ID도 비교하세요. | [01](01-query-languages/#실측-같은-조건을-언어별로-쓰기), [03](03-esql/#text-필드에서-생기는-차이) |
| `filter`와 `should`를 같이 썼는데 `should`가 무시된다 | `must`나 `filter`가 있으면 `minimum_should_match` 기본값이 0입니다. 조건으로 쓰려면 1을 명시합니다. | [02](02-query-dsl/#should와-minimum_should_match) |
| 점수가 필요 없는 조건은 어디에 두나 | `filter`에 두면 점수를 계산하지 않습니다. 캐시 사용 여부는 쿼리 종류와 사용 이력, 세그먼트 크기 등에 따라 달라집니다. | [02](02-query-dsl/#query-context와-filter-context) |
| mapping을 정하지 않고 넣으면 무엇이 문제인가 | 기본 동적 매핑에서는 날짜 등으로 인식되지 않은 문자열에 `text`와 `.keyword`가 생길 수 있습니다. 정확한 값으로 찾을 필드의 매핑과 색인된 값을 확인하세요. | [02](02-query-dsl/#mapping이-검색을-바꾸는-지점) |
| ES\|QL에서 `LIKE "*단어*"`를 써도 되나 | 부분 문자열과 단어는 결과가 다를 수 있습니다. 단어는 `MATCH`, 구는 `MATCH_PHRASE`로 찾고 ID를 대조하세요. | [03](03-esql/#문자열-찾기-like-대-검색-함수) |
| 한국어는 기본 analyzer로 안 되나 | standard는 유니코드 단어 경계를 따릅니다. ‘도시,교통’에서 ‘도시’를 찾지만 ‘도시를’에서는 조사까지 한 토큰으로 남습니다. | [04](04-korean-analysis/#같은-문장을-다섯-가지로-나눠-보기) |
| "정상 종료"를 찾았는데 "비정상 종료"가 나온다 | Nori 기본 품사 필터가 접두사 "비"를 지웁니다. 사용자 사전에 넣거나 stoptags를 조정합니다. | [04](04-korean-analysis/#품사-필터와-기본-stoptags) |
| 사용자 사전에 단어를 추가하면 바로 적용되나 | index를 닫았다 열어야 하고, 기존 문서는 다시 색인해야 합니다. 그 전에는 오히려 검색이 안 될 수 있습니다. | [04](04-korean-analysis/#사용자-사전을-바꾸면-생기는-일) |
| synonym을 바꿀 때마다 재색인해야 하나 | 검색 시점의 규칙만 바꾼다면 재색인은 필요 없습니다. 분석기 갱신과 요청 캐시를 확인하고 기존 표현과 새 표현으로 같은 문서를 찾아보세요. | [05](05-synonyms/#재색인-없이-바뀌는지) |
| synonym을 넣었는데 적용되지 않는다 | Nori `mixed`와 `lenient: true`를 함께 쓰면 복합어가 든 규칙이 빠질 수 있습니다. 분석 결과의 토큰을 확인하세요. | [05](05-synonyms/#nori와-같이-쓸-때-rule이-빠지는-조건) |
| synonym rule을 넣은 뒤 색인을 다시 열었더니 RED다 | `lenient: false`에서 처리하지 못한 규칙이 세트에 남았는지, 샤드 할당이 왜 실패했는지 확인하세요. 운영 set에 넣기 전에 검증 index로 거릅니다. | [05](05-synonyms/#lenient-false에서-생기는-시한폭탄) |
| 한국어 문서를 semantic_text에 넣으면 chunk가 어떻게 되나 | 기본값(250 word)이면 짧은 문서는 통째로 한 chunk가 됩니다. 제목 구조가 있으면 `recursive` markdown이나 절 단위로 미리 잘라 넣습니다. | [06](06-retrieval-layer/#chunking) |
| hybrid는 rrf와 linear 중 무엇으로 | 질의 세트가 없으면 rrf, 있으면 linear로 가중치를 비교합니다. reranker를 넣으면 둘의 차이가 거의 사라졌습니다. | [06](06-retrieval-layer/#hybrid-lexical과-semantic을-합치는-방법) |
| reranker 창을 늘리려는데 오류가 난다 | reranker의 `rank_window_size`는 하위 retriever의 값보다 클 수 없습니다. 둘을 같이 올립니다. | [06](06-retrieval-layer/#rerank) |
| 검색 1등만 LLM에 넘기면 되나 | 1등이 같은 문서의 다른 절이면 답이 없습니다. 상위 몇 개와 같은 문서의 앞뒤 절을 함께 넘깁니다. | [07](07-context-assembly/#넘길-단위) |
| semantic_text의 inference_id를 다른 모델로 바꾸면 | 차원이 같으면 오류 없이 바뀌고 검색 정확도가 0에 가까워졌습니다. 새 index와 alias로 바꿉니다. | [08](08-model-dependency/#같은-차원의-다른-모델로-바꾸면-조용히-망가진다) |
| scheduled workflow가 멈춰도 알 수 있나 | 실행 key가 무효가 되면 실패하지만 목록에는 활성으로 나옵니다. 결과물의 마지막 시각을 rule로 감시합니다. | [09](09-agents-in-production/#scheduled-workflow가-조용히-멈추는-경우) |
| LLM judge 점수를 그대로 믿어도 되나 | 같은 답이 judge 모델에 따라 36개 중 33개에서 20개까지 맞았다고 나왔습니다. 직접 붙인 라벨로 먼저 검증하고, 인용한 근거를 같이 넘기면 judge 사이 차이가 줄었습니다. | [10](10-rag-evaluation/#자동-채점과-수동-판정의-일치도) |
| 아무것도 안 바꿨는데 평가 점수 alert가 울렸다 | 답을 새로 만들면 질문 몇 개의 판정이 바뀝니다. 흔들림을 먼저 재고 연속 실행이나 평균으로 판단합니다. | [10](10-rag-evaluation/#점수를-쌓고-하락에-알림-걸기) |
| 공식 문서의 tool 실패 알림이면 충분한가 | 도구 오류 두 건은 공식 예제의 5건 초과 조건을 충족하지 않았습니다. 인자 오류 두 건은 tool span이 없어 chat span에서 확인했습니다. | [11](11-agent-traces/#공식-예제-알림을-이-trace에-걸면) |
| 매뉴얼을 1위로 찾았는데 답에 필요한 숫자가 빠졌다 | 정답 절이 검색됐는지, 그 절의 해당 문장이 실제 모델 입력에 남았는지 따로 봅니다. | [12](12-context-metrics/) |

## 읽는 순서

01을 먼저 읽기를 권합니다. 02와 03이 각각 Query DSL과 ES|QL만 다루므로 어느 언어를 어디에 쓰는지 01에서 먼저 정하는 편이 좋습니다.
04와 05는 이어서 읽어야 합니다. 05의 synonym 동작이 04의 analyzer 구성을 전제로 합니다.
06부터 11은 RAG와 agent를 운영에 올리는 순서입니다. 06의 검색 계층 위에 07의 context 조립이 있고, 08과 09는 그 구성을 운영하며 바뀌는 것을 다룹니다. 10과 11은 운영 중인 구성의 답 품질과 실패를 숫자로 지켜보는 방법입니다. 권한 설계는 [보안과 접근 통제](../access/)와 같이 읽습니다.
검색 결과에서 답변까지 한 사례를 따라가려면 [06](06-retrieval-layer/), [07](07-context-assembly/), [12](12-context-metrics/), [10](10-rag-evaluation/) 순으로 읽습니다.
비용이 큰 query 유형과 보호 설정은 [운영 06](../operations/06-expensive-queries/)에, 필드 수의 비용은 [설계 06](../data/06-mappings-and-fields/)에 있습니다.
