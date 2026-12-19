---
title: "RAG 검색 결과를 LLM에 전달할 때 문맥·권한·출처 관리"
description: "맞는 문서를 찾았어도 답의 근거가 prompt에 빠질 수 있습니다. 사용자 권한으로 범위를 제한하고 실제로 넘긴 절과 출처, 날짜를 확인합니다."
related:
  - search/06-retrieval-layer
  - access/02-dls-fls
  - search/10-rag-evaluation
sidebar:
  label: 07. LLM context 조립
  order: 7
---

검색 결과 상위 몇 건을 그대로 prompt에 붙이면 대부분 그럴듯한 답이 나옵니다. 문제는 그렇지 않은 몇 건입니다.
1등 chunk에 답이 없어서 "찾지 못했다"고 답하거나, 너무 많이 넘겨서 모델이 문서끼리 비교하다 엉뚱한 결론을 내거나, 사용자가 볼 수 없는 문서의 내용을 답에 섞습니다.
이 단계를 context engineering이라고 부르기도 합니다. [06](../06-retrieval-layer/)의 검색 계층 뒤, LLM 앞에서 결정할 것들입니다.

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. Agent Builder는 Stack GA 9.3+입니다.
- 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. index는 [06](../06-retrieval-layer/)의 절 단위 index(`jina-embeddings-v5-text-small`)를 그대로 쓰고, 검색은 linear(lexical 0.3, semantic 0.7) + `jina-reranker-v3`입니다. 답을 만든 LLM은 EIS의 Anthropic Claude Haiku 4.5(`.anthropic-claude-4.5-haiku-completion`)입니다.
- 질문 8개짜리 작은 실험입니다. 어떤 단위가 어떤 실패를 만드는지 보는 용도입니다.
- 실험 코드와 결과는 [`labs/search/context-assembly/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-assembly)에 있습니다.
- Elasticsearch 9.6.0의 검색 결과로 문맥 길이를 바꿔 가며 로컬 Ollama의 응답과 토큰 수를 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## context 조립 단계

```mermaid
flowchart LR
  A["사용자 질문"] --> B["질의 재작성<br/>대화 맥락 반영"]
  B --> C["권한 필터<br/>사용자 권한으로 검색"]
  C --> D["검색<br/>06의 hybrid + rerank"]
  D --> E["고르기<br/>몇 건, 앞뒤 절, 중복 제거"]
  E --> F["형식 맞추기<br/>ID, 제목, 날짜, 본문"]
  F --> G["LLM"]
  G --> H["출처 표시"]
  D -.-> L[("기록<br/>질문, 검색 결과, context, 답")]
  F -.-> L
  H -.-> L
```

권한 필터가 검색 앞에 있다는 점이 중요합니다. 검색 뒤에 거르면 상위 N건이 모두 걸러질 수 있고, 무엇보다 걸러진 문서의 존재가 답에 새어 나갈 수 있습니다.

## 넘길 단위

### 정해야 하는 것

| 단위 | 좋은 점 | 문제 |
| --- | --- | --- |
| 1등 chunk 하나 | 짧고 출처가 분명합니다 | 1등이 틀리면 답이 없습니다 |
| 상위 몇 개 chunk | 1등이 틀려도 뒤에서 보완합니다 | 관련 없는 chunk가 섞이면 모델이 헷갈립니다 |
| chunk와 앞뒤 절 | 잘린 문맥을 이어 줍니다 | 같은 문서가 길어집니다 |
| 문서 전체 | 문맥이 다 있습니다 | 길고, 출처를 절 단위로 달 수 없습니다 |

### 실측: 같은 질문, 다른 단위

질문 8개마다 검색 결과에서 1등 chunk, 상위 3개, 상위 10개, 1등 chunk가 속한 문서 전체를 각각 넘겼습니다. 답에 필요한 사실이 들어 있는지 봤습니다.

| 질문 | 1등 chunk | 상위 3개 | 상위 10개 | 문서 전체 |
| --- | --- | --- | --- | --- |
| SecureLink 동시에 몇 대까지 접속 가능 | 맞음 | 맞음 | 맞음 | 맞음, 절 없이 인용 |
| 운영 DB에서 데이터 좀 조회해야 합니다 | 찾지 못함 | 승인 시간 빠짐 | 맞음 | 맞음 |
| Orbit에서 잘못 배포한 버전 되돌리기 | 맞음 | 맞음 | 맞음 | 맞음 |
| CorpSync 용량 다 차면 어떻게 되나 | 맞음 | 맞음 | 맞음 | 맞음 |
| 새벽에 호출 왔는데 못 받으면 어떻게 되나요 | 맞음 | 맞음 | 맞음 | 맞음 |
| SEV2 장애 사후 검토는 언제까지 | 맞음 | 찾지 못했다고 한 뒤 답함 | 찾지 못했다고 한 뒤 답함 | 맞음 |
| 회의실 예약이 저절로 취소됐어요 | 맞음 | 맞음 | 맞음 | 맞음 |
| 사내 식당 이번 주 메뉴(문서에 없음) | 찾지 못함 | 찾지 못함 | 찾지 못함 | 찾지 못함 |

context 크기는 1등 chunk가 140자 안팎, 상위 3개가 500자 안팎, 상위 10개가 1,800자 안팎, 문서 전체가 500자 안팎이었습니다. 이 실험의 문서가 짧아서 문서 전체가 상위 3개와 비슷한 길이입니다.

두 가지 실패가 보입니다.

- "운영 DB에서 데이터 좀 조회해야 합니다"는 검색 1등이 같은 문서의 오류 코드 절이었습니다. 1등만 넘기자 "찾지 못했습니다"가 나왔고, 상위 3개에도 신청 방법 절이 빠져 승인 시간 4시간이 답에 없었습니다. 정답 문서는 맞혔는데 정답 절이 상위 3개 안에 없던 경우입니다. 같은 문서의 앞뒤 절을 붙이거나 문서 전체를 넘긴 구성에서 해결됐습니다.
- "SEV2 장애 사후 검토는 언제까지"는 1등 chunk만 넘기면 바로 답했는데, 여러 건을 넘기자 "찾지 못했습니다"로 시작한 뒤 답을 덧붙였습니다. 문서가 "SEV1과 SEV2는"으로 묶어 썼는데, 다른 절과 함께 보면서 SEV2만의 기준을 찾으려 한 것으로 보입니다. 더 많이 넘기는 것이 늘 안전하지는 않습니다.

운영 DB 질문에서는 상위 세 건에 두 정답 중 한 절만 들어갔습니다. [12편](../12-context-metrics/)에서는 같은 질문을 Elasticsearch 9.6.0에서 다시 검색했습니다. 새 순위로 Recall과 nDCG를 계산하고 모델에 넘기는 절 수를 바꿔 봅니다.

제가 쓰는 기본값은 이렇습니다.

1. rerank 뒤 상위 3에서 5개 chunk를 넘깁니다.
2. 상위 결과에 같은 문서의 chunk가 2개 이상이면, 그 문서의 해당 절들과 사이에 있는 절을 이어 붙여 한 덩어리로 넘깁니다. 같은 문서의 chunk가 흩어져 있으면 모델이 각각 다른 문서로 읽습니다.
3. 문서가 짧고 절이 서로 의존하는 유형(절차서, 정책)은 문서 전체를 넘깁니다. 대신 절마다 ID를 붙여 출처를 절 단위로 받습니다.
4. 문서에 없는 질문으로 "찾지 못했다"고 답하는지를 질문 세트에 꼭 넣습니다.

### Elastic에서는

- 미리 절 단위로 넣은 index라면 같은 문서의 다른 절은 `doc_id`로 바로 가져옵니다. 06처럼 `doc_id`, `section` 필드를 두는 이유입니다.
- 문서 하나를 `semantic_text`에 통째로 넣은 index에서는 semantic highlighting으로 관련 chunk만 가져옵니다. `number_of_fragments`와 `order: score`로 상위 몇 개를 고르고, `highlight_query`에 `match_all`을 주면 모든 chunk를 원래 순서대로 받습니다([Search and retrieve semantic_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval#highlighting-fragments)).

```json
POST lab-rl-a4b/_search
{
  "size": 3,
  "_source": ["doc_id", "title", "updated"],
  "query": { "semantic": { "field": "content", "query": "운영 DB에서 데이터 좀 조회해야 합니다" } },
  "highlight": {
    "fields": {
      "content": { "type": "semantic", "number_of_fragments": 2, "order": "score" }
    }
  }
}
```

- 비슷한 chunk가 상위를 차지하면 `diversify` retriever(MMR)로 다양성을 줄 수 있습니다. Stack preview 9.3이고, `semantic_text` dense 필드를 대상으로 쓰는 것은 preview 9.4입니다. 이 글의 실측에서는 쓰지 않았습니다.
- vector는 9.2부터 `_source`에 기본으로 나오지 않습니다(`_source.exclude_vectors`). context를 만들 때 큰 vector가 같이 넘어오지 않게 `_source`에 필요한 필드만 적습니다.

## 출처와 날짜

context에 넣는 각 chunk에 ID, 제목, 갱신 날짜를 붙였습니다.

```text
[db-access#2] 운영 데이터베이스 접근 신청 > 2. 신청 방법 (갱신 2026-10-15)
사내 포털의 권한 신청에서 대상 데이터베이스, 사용 목적, 필요한 시간을 적습니다. ...
```

- ID를 붙이고 "답 끝에 [문서ID]로 근거를 적으라"고 하면, 8개 질문 모두 근거 ID를 적었습니다. 문서 전체를 넘긴 경우에는 절 ID를 붙이지 않아 `[vpn-win]`처럼 문서 단위로만 인용했습니다.
- 갱신 날짜를 넣으면 같은 주제의 옛 문서와 새 문서가 함께 검색될 때 모델이 새 쪽을 고를 근거가 됩니다. 더 확실하게는 검색 단계에서 옛 버전을 뺍니다([06 문서 준비](../06-retrieval-layer/#문서-준비)).
- 답에 적힌 ID가 실제로 context에 있던 ID인지는 애플리케이션에서 확인합니다. 없는 ID를 지어내는 경우를 거릅니다.

문서가 바뀌거나 지워지면 index에 반영된 시점부터 검색과 답에 반영됩니다. 원본 시스템과 index 사이의 동기화 주기가 곧 답의 최신성입니다. 지운 문서는 index에서도 지워야 하므로, 동기화 작업이 삭제를 따라가는지 확인합니다.

## 권한

### 정해야 하는 것

RAG에서 권한은 "누구의 권한으로 검색하는가"로 정해집니다. 서비스 계정 하나로 검색하고 결과를 애플리케이션에서 거르는 구성은 거르는 코드에 구멍이 하나만 있어도 다른 사람의 문서가 context에 들어갑니다.
권한을 검색 엔진이 적용하게 하고, 사용자마다 그 사용자의 권한으로 검색하는 구성을 권합니다.

### 실측: DLS가 걸린 두 API key로 같은 질문

절마다 `audience` 필드(`all`, `dev`, `ops`)를 넣고, document level security(DLS)가 걸린 API key 두 개를 만들었습니다.

```json
POST _security/api_key
{
  "name": "lab-rl-dls-all",
  "expiration": "1d",
  "role_descriptors": {
    "r": {
      "cluster": ["monitor_inference"],
      "indices": [
        { "names": ["lab-rl-c1"], "privileges": ["read"], "query": { "term": { "audience": "all" } } }
      ]
    }
  }
}
```

| 검색 주체 | 보이는 절 | "운영 DB에서 데이터 좀 조회해야 합니다" | "새벽에 호출 왔는데 못 받으면 어떻게 되나요" |
| --- | --- | --- | --- |
| 관리자 | 65 | 절차 답변 | 부 당직, 운영팀장 순서로 넘어감 |
| `audience: all` key | 35 | 찾지 못했습니다 | 찾지 못했습니다 |
| `audience: all, dev` key | 49 | 절차 답변 | 찾지 못했습니다 |

권한이 없는 사용자의 검색 결과에는 DB 접근 문서가 아예 없었고, LLM은 다른 문서로 답을 지어내지 않고 "찾지 못했습니다"라고 했습니다. 검색 단계에서 막으면 LLM 쪽에서 따로 막을 것이 없습니다.

하나 더 확인한 것이 있습니다. `semantic` 질의와 reranker는 검색 중에 inference API를 부릅니다. key에 cluster 권한 `monitor_inference`가 없으면 아래처럼 원인을 알기 어려운 오류가 납니다.

```text
[text_similarity_reranker] search failed - retrievers '[rank_docs_retriever]' returned errors ...
Computing updated ranks for results failed
```

DLS와 FLS의 설계와 성능은 [보안과 접근 통제 02](../../access/02-dls-fls/)에서 다룹니다.

## agent가 검색을 tool로 쓸 때

### 정해야 하는 것

agent에 검색을 tool로 주면 질의를 agent가 만듭니다. 정할 것이 늘어납니다.

- tool 설명: 언제 이 tool을 쓰는지. agent는 설명을 보고 tool을 고릅니다
- 권한: tool이 누구의 권한으로 검색하는지
- 재시도: 결과가 없을 때 agent가 몇 번 다시 검색하는지. 지연과 비용이 늘어납니다
- 기록: agent가 어떤 질의로 무엇을 받았는지 남는지

### Elastic에서는: Agent Builder의 index search tool

Agent Builder의 index search tool은 index pattern을 받아 자연어 질의로 검색합니다. 공식 문서는 tool이 현재 사용자나 API key의 권한으로 Elasticsearch에 요청한다고 적고 있습니다([Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)). 실제로 그런지 같은 agent를 관리자와 DLS가 걸린 API key로 불러 확인했습니다.

```json
POST kbn:/api/agent_builder/tools
{
  "id": "lab.it_manual_search",
  "type": "index_search",
  "description": "사내 IT 운영 매뉴얼(VPN, 계정, 배포, DB 접근, 백업, 장애, 당직, 장비)을 절 단위로 검색합니다. 사내 IT 절차를 묻는 질문에 씁니다.",
  "configuration": { "pattern": "lab-rl-c1" }
}
```

질문은 "운영 DB에서 데이터 좀 조회해야 합니다. 신청하면 몇 시간 동안 쓸 수 있나요?"였습니다.

![Agent Builder 대화 화면. lab.it_manual_search tool을 한 번 부른 뒤 기본 4시간, 최대 8시간이라고 답하고 근거로 db-access#2를 적었습니다.](../../../assets/search/agent-builder-tool-call.jpg)

| 호출 주체 | tool 호출 | 응답 시간 | 답 |
| --- | --- | --- | --- |
| 관리자 | 1번 | 12.8초 | 기본 4시간, 최대 8시간. 근거 `db-access#2` |
| `audience: all` API key | 3번 | 23.4초 | 세 번 검색했지만 문서를 찾지 못함. 서비스 데스크 문의 권장 |

- tool은 호출한 key의 DLS를 그대로 따랐습니다. 첫 검색 결과가 외장 저장장치, 계정 잠김, 위키 권한 절이었습니다.
- 결과가 없자 agent가 질의를 바꿔 두 번 더 검색했습니다. 응답 시간이 거의 두 배가 됐습니다. 권한이 없는 질문이 많은 서비스라면, instructions에 "한 번 검색해서 없으면 바로 찾지 못했다고 답하라"를 넣어 재시도를 줄입니다.
- key에는 `feature_agentBuilder.read`, `feature_actions.read`, cluster `monitor_inference`, index `read`와 `view_index_metadata`를 줬습니다. index search tool은 내부에서 mapping을 보므로 `view_index_metadata`가 필요합니다.

Agent Builder를 쓰는 사용자 권한, 스케줄, 연결 LLM 교체 같은 운영 문제는 [09](../09-agents-in-production/)에서 이어서 다룹니다. MCP server로 다른 agent에 같은 tool을 내보낼 때도 권한 원칙은 같습니다. 9.6에 나오는 Context Engine은 Stack experimental이라 이 글에서는 다루지 않았습니다.

## 기록과 실패 분석

답이 틀렸을 때 어느 단계가 문제였는지 찾으려면 아래 네 가지가 한 건으로 남아야 합니다.

| 남길 것 | 이것으로 찾는 실패 |
| --- | --- |
| 원래 질문과 다시 쓴 질의 | 질의 재작성이 뜻을 바꿈 |
| 검색 결과 ID와 점수 | 정답 문서가 검색되지 않음(06의 문제) |
| LLM에 넘긴 context | 정답 문서는 검색됐지만 넘기지 않음(이 글의 문제) |
| 답과 인용한 ID | 넘긴 context에 답이 있는데 틀림(prompt나 모델의 문제) |

위 실측의 "운영 DB" 질문을 이 표로 보면, 검색 결과 상위 3개에 정답 문서는 있었고(06 단계는 문서 수준에서 성공), 넘긴 context에 정답 절이 없었습니다(이 글의 단계에서 실패). 고칠 곳은 chunk 고르기입니다.

Agent Builder는 9.5부터 agent trace를 `traces-agent_builder.otel-*` data stream에 모을 수 있습니다(Stack GA 9.5). 이 data stream을 읽을 수 있는 사람은 모든 trace를 볼 수 있으므로, trace에 들어가는 질문과 검색 결과의 민감도를 생각해 index 권한을 따로 줍니다.

## 근거를 열 개까지 늘려 본 결과

별도 질문 8개에 BGE-M3 결합 순위를 쓰고 로컬 Gemma 4에 64번 요청했습니다. 상위 1·3·10개 절과 첫 절이 속한 문서 전체 순으로 넣고, 두 번째는 순서를 뒤집었습니다. 두 번 모두 입력 토큰 중앙값은 각각 147.5 / 309 / 925 / 353개였고 공백을 뺀 기대 문구가 포함된 답변은 조건마다 6/8이었습니다.

열 개 절의 Ollama 전체 처리 시간 중앙값은 1,279.10ms에서 525.35ms로 바뀌었습니다. 캐시와 순서 영향을 분리하지 못했습니다. 토큰이 늘어도 문구 적중이 그대로라면 먼저 한 절에서 시작하고, `4시간`과 `100GB`처럼 빠진 문구가 질문에 꼭 필요한지 사람이 검토하세요. 이 방식으로 사실성이나 인용 정확도를 판정할 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [answer1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer1.json) · [answer2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer2.json) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## 정답과 출처를 따로 채점하면

이전 질문 중 운영 DB 접속 방법을 묻는 질문에 `4시간`을 요구하면, 올바른 접속 경로를 설명해도 틀린 답으로 처리됩니다. 이번에는 질문 7개를 한 가지 사실만 묻도록 좁히고 근거가 없는 질문을 하나 추가했습니다. 기존 순위를 고정해 문맥 구성을 세 가지로 바꿔 두 번씩 총 48개 답변을 새로 생성했습니다.

표의 각 칸은 **기대 답 포함 · 절 ID 완전 일치 · 대괄호 제거 후 ID 일치 · 근거 문장 일치** 순서입니다. 분모는 정답이 있는 질문 7개입니다. 마지막 지표는 올바른 절에서 인용문이 그대로 발견되고 지정한 핵심 표현을 포함해야 통과합니다.

| 문맥 | 1회 | 2회 |
| --- | --- | --- |
| 상위 1절 | 7/7 · 5/7 · 7/7 · 7/7 | 7/7 · 5/7 · 7/7 · 7/7 |
| 상위 10절 | 7/7 · 6/7 · 7/7 · 7/7 | 7/7 · 6/7 · 7/7 · 7/7 |

`[vpn-win#3]`처럼 대괄호를 붙이면 근거가 맞아도 ID 검증에 실패했습니다. 인용 형식을 명시하고 서버에서 허용한 형식만 정규화하세요. 정답 문서 전체를 후보에서 뺀 조건에서는 두 번 모두 8/8이 답변을 보류했습니다. 근거가 있을 때도 보류율이 높으면 검색 누락부터 확인하세요. 모든 정답 절이 이미 1위였고 문항과 채점 기준도 달라졌으므로 앞의 6/8과 개선 폭을 계산할 수 없습니다. 문장 대조로 답변 전체의 사실성을 보증할 수도 없습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [context1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context1.json) · [context2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**답변에서 중요한 조건이 빠지면 사용자가 볼 수 있는 원문과 실제 prompt를 대조하세요.**

올바른 문서를 찾아도 필요한 절이 잘릴 수 있습니다. 누락된 절이 입력에 남아 있다면 생성 과정과 인용 연결을 조사하세요.

</aside>

| 결정 | 시작점 | 바꾸는 신호 |
| --- | --- | --- |
| 넘길 양 | rerank 뒤 상위 3에서 5개 chunk | 정답 문서는 있는데 정답 절이 빠짐: 같은 문서의 앞뒤 절을 이어 붙임 |
| 같은 문서의 chunk | 이어 붙여 한 덩어리로 | |
| 문서 전체 | 짧고 절끼리 의존하는 문서 | 문서가 길면 절 단위로 돌아감 |
| 형식 | `[ID] 제목 > 절 (갱신 날짜)` + 본문 | |
| 출처 | 답에 ID를 적게 하고 애플리케이션에서 ID를 검증 | |
| 권한 | 사용자 권한으로 검색, DLS로 검색 엔진이 적용 | |
| agent tool | 사용자 권한으로 호출, 재시도 한도를 instructions에 | 응답 시간이 길어짐: 재시도 횟수를 기록에서 확인 |
| 기록 | 질문, 검색 결과, context, 답을 한 건으로 | |
