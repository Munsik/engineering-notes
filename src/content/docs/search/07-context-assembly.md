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

“운영 DB에서 데이터 좀 조회해야 합니다.” 검색 상위 세 건이 모두 접근 신청 매뉴얼인데 답에는 기본 이용 시간이 없습니다. 사용자가 경로만 물었다면 이 답은 틀렸을까요? 이용 시간까지 안내해야 한다면 어느 절을 추가해야 할까요? 후보에 매뉴얼도 없다면 [후보 검색](../06-retrieval-layer/)부터 확인하세요.

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 12월 21일에 다시 확인했습니다. Agent Builder는 Stack GA 9.3+입니다.
- 실측은 Elastic Cloud Hosted 9.5.5 Enterprise에서 했습니다. index는 [06](../06-retrieval-layer/)의 절 단위 index(`jina-embeddings-v5-text-small`)를 그대로 쓰고, 검색은 linear(lexical 0.3, semantic 0.7) + `jina-reranker-v3`입니다. 답을 만든 LLM은 EIS의 Anthropic Claude Haiku 4.5(`.anthropic-claude-4.5-haiku-completion`)입니다.
- 합성 문서와 질문 8개로 각 구성을 한 번씩 비교했습니다.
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
  D -.-> L[("기록<br/>요청 ID와 단계별 절 ID")]
  F -.-> L
  H -.-> L
```

“그럼 몇 시간까지요?”를 “운영 DB 접근을 승인받으면 몇 시간까지 쓸 수 있나요?”로 바꿀 때는 현재 사용자가 볼 수 있는 대화만 참조하세요. 검색한 뒤 권한을 검사하면 상위 결과가 모두 사라질 수 있습니다. 원문과 앞뒤 절을 추가로 읽을 때도 같은 사용자 권한을 적용하세요.

## 넘길 단위

### 정해야 하는 것

| 단위 | 좋은 점 | 문제 |
| --- | --- | --- |
| 1등 chunk 하나 | 짧고 출처가 분명합니다 | 1등이 틀리면 답이 없습니다 |
| 상위 몇 개 chunk | 1등이 틀려도 뒤에서 보완합니다 | 관련 없는 chunk가 섞이면 모델이 헷갈립니다 |
| chunk와 앞뒤 절 | 잘린 문맥을 이어 줍니다 | 같은 문서가 길어집니다 |
| 문서 전체 | 서로 의존하는 절을 함께 읽습니다 | 절 ID를 생략하면 인용 범위가 넓어집니다 |

### 실측: 같은 질문, 다른 단위

같은 순위에서 1위 절, 상위 3절, 상위 10절, 1위 절이 속한 문서 전체를 각각 보냈습니다. 표의 ‘맞음’은 기대 문구를 확인한 결과입니다. 당직 질문의 1위 답은 `부당직자`로 붙여 써서 자동 검사에 실패했지만 실험 메모에 따라 맞음으로 표시했습니다.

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

[원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json)에서 문맥 길이의 중앙값은 표 순서대로 150자, 493자, 1,807자, 533.5자입니다. 이 자료에서는 매뉴얼 한 편이 상위 10절보다 짧았습니다.

- 운영 DB 상위 세 절은 `db-access#3`, `#1`, `#4`입니다. 신청 방법을 설명하는 `#2`가 빠졌습니다. 상위 10절과 문서 전체를 보냈을 때는 `4시간`이 답에 나왔습니다. 앞뒤 절만 추가하는 조건은 시험하지 않았습니다.
- SEV2 사후 검토 기한은 상위 3절과 10절에서 모두 “찾지 못했습니다” 뒤에 `5영업일`이 나왔습니다. 문구가 일치해도 답이 모순될 수 있습니다. [검색 문단의 위치와 방해 효과를 비교한 연구](https://arxiv.org/abs/2505.15561)처럼 순서만 바꿔 재시험해 볼 만합니다. 이 기록만으로 원인을 단정할 수 없습니다.

운영 DB 질문에서 필요한 두 절 중 하나만 상위 세 건에 들었습니다. [12편](../12-context-metrics/)에서는 Elasticsearch 9.6.0에서 새로 검색한 순위로 Recall과 nDCG를 계산합니다.

절 수를 정할 때는 질문별로 필요한 사실과 예외를 먼저 적으세요. 한 절로 충분한 질문과 여러 절이 필요한 질문을 나눠 비교합니다. 모델의 문맥 한도에서 지시문, 대화 이력, 도구 정의, 답변에 쓸 토큰을 빼고 남은 범위에 근거를 넣으세요. 서로 참조하는 절은 같은 버전인지 확인하고 절 ID를 유지하세요. 예외까지 담을 여유가 없으면 답의 범위를 좁히거나 보류합니다.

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

유사한 결과가 반복되면 [diversify retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/diversify-retriever)를 별도로 시험하세요. dense embedding을 쓰는 `semantic_text`에서는 `query_vector` 또는 `query_vector_builder`를 지정합니다. 위 실험에서는 쓰지 않았습니다. `_source`에는 필요한 필드만 요청하세요.

## 출처와 날짜

context에 넣는 각 chunk에 ID, 제목, 갱신 날짜를 붙였습니다.

```text
[db-access#2] 운영 데이터베이스 접근 신청 > 2. 신청 방법 (갱신 2026-10-15)
사내 포털의 권한 신청에서 대상 데이터베이스, 사용 목적, 필요한 시간을 적습니다. ...
```

실험 코드는 답에 문서 ID 문자열이 있는지만 검사했습니다. 전체 문서 조건에서는 `[vpn-win]`처럼 문서 ID만 보냈습니다. 서비스에서는 답이 인용한 절 ID가 실제 입력 목록에 있는지, 그 절이 답의 수치와 예외까지 뒷받침하는지 따로 확인하세요.

[문서 준비](../06-retrieval-layer/#문서-준비) 단계에서 버전과 시행 기간을 기록하세요. 과거 규정을 물으면 해당 날짜에 유효했던 버전을 고릅니다. 삭제나 권한 회수 뒤에는 index와 응답 캐시, 대화 이력에 이전 내용이 남아 다시 노출되는지 확인하세요.

## 권한

### 정해야 하는 것

[문서 수준 보안(DLS)](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)을 쓸 때는 읽기 전용 역할을 권합니다. 같은 index에 대한 사용자 역할의 DLS 조건은 OR로 합칩니다. 다른 역할이 제한 없이 읽기를 허용하면 모든 문서가 보입니다. 절마다 권한이 다르면 별도 문서로 저장하세요.

[자체 운영 구독표](https://www.elastic.co/pricing/self-managed)에서 DLS는 Platinum과 Enterprise에 포함됩니다. 이 실험은 Hosted Enterprise에서 실행했습니다. 다른 배포 형태에서는 [구독 조건](https://www.elastic.co/subscriptions)을 확인하세요.

### 실측: DLS가 걸린 두 API key로 같은 질문

각 절의 `audience` 값은 `all`, `dev`, `ops` 중 하나입니다. 아래 예시는 Elasticsearch 권한만 보여 줍니다. 실험 스크립트는 Kibana Console을 통해 검색하려고 두 키에 `feature_dev_tools.all`도 줬습니다.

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
| 관리자 | 65 | 개별 응답 기록 없음 | 개별 응답 기록 없음 |
| `audience: all` key | 35 | 찾지 못함 | 개별 응답 기록 없음 |
| `audience: all, dev` key | 49 | 접근 절차 안내 | 찾지 못함 |

두 키로 문서 수를 세고 검색했습니다. 답변 생성은 별도의 로그인 세션에서 실행했습니다. `all` 키로 DB를 검색한 상위 세 건에 접근 매뉴얼이 없었습니다. 이 결과로 모델 호출과 캐시까지 권한을 검증할 수는 없습니다. 외부 모델에 보낼 수 있는 자료인지 확인하고 허용한 필드만 보내세요.

이 구성에서 `monitor_inference`를 빼자 검색이 아래 오류로 실패했습니다. 같은 오류가 나면 [권한 목록](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)과 inference 요청 기록을 함께 확인하세요.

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

`all` 키의 첫 결과는 외장 저장장치, 계정 잠김, 위키 권한에 관한 절이었습니다. 검색 결과는 있었지만 답의 근거가 없었습니다. 호출 주체마다 한 번 측정했으므로 시간 차이를 재시도 비용으로 계산할 수 없습니다. 재시도를 줄이려면 지시문에 중단 조건을 적고 애플리케이션에서 호출 횟수와 시간을 제한하세요.

키에 `feature_agentBuilder.read`, `feature_actions.read`, `monitor_inference`, `read`, `view_index_metadata`를 부여했습니다. 이는 실험 설정입니다. mapping 조회에는 `view_index_metadata`가 필요하고 Elasticsearch Inference API를 호출할 때는 `monitor_inference`가 필요합니다.

Agent Builder를 쓰는 사용자 권한, 스케줄, 연결 LLM 교체 같은 운영 문제는 [09](../09-agents-in-production/)에서 이어서 다룹니다. MCP server로 다른 agent에 같은 tool을 내보낼 때도 권한 원칙은 같습니다. 9.6의 Context Engine은 이 시험에 포함하지 않았습니다.

## 기록과 실패 분석

요청 ID로 단계를 연결하세요. 절 ID도 민감하면 가명으로 기록하세요. 원문이 필요할 때만 접근을 제한한 환경에서 민감한 값을 가리고 짧은 보존 기간을 정하세요.

| 확인할 기록 | 다음 조치 |
| --- | --- |
| 원래 질문과 재작성한 질의의 차이 | 대상과 날짜가 바뀌었는지 확인 |
| 허용된 후보 절 ID와 순위 | 필요한 절이 없으면 검색 조건 확인 |
| 최종 입력의 절 ID, 버전, 포함한 문장 범위 | 절 ID가 있어도 끝 문장이 잘렸는지 확인 |
| 답변의 주장과 인용 ID | 근거 문장과 수치, 예외 대조 |

[Agent Builder 트레이스](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)는 기본적으로 구조 정보만 기록합니다. 대화와 도구 결과 수집은 별도로 켜야 합니다. `traces-agent_builder.otel-*` 전체 대신 필요한 Kibana space의 data stream에만 읽기 권한을 주세요.

## 근거를 열 개까지 늘려 본 결과

앞서 쓴 질문 8개에 BGE-M3 결합 순위를 쓰고 로컬 Gemma 4에 64번 요청했습니다. 상위 1·3·10개 절과 첫 절이 속한 문서 전체 순으로 넣고, 두 번째는 순서를 뒤집었습니다. 두 번 모두 입력 토큰 중앙값은 각각 147.5 / 309 / 925 / 353개였고 공백을 뺀 기대 문구가 포함된 답변은 조건마다 6/8이었습니다.

열 개 절의 Ollama 전체 처리 시간 중앙값은 1,279.10ms에서 525.35ms로 바뀌었습니다. 캐시와 순서 영향을 분리하지 못했습니다. 토큰이 늘어도 문구 적중이 그대로라면 질문별로 `4시간`과 `100GB`처럼 빠진 문구가 질문에 꼭 필요한지 사람이 검토하세요. 이 방식으로 사실성이나 인용 정확도를 판정할 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [answer1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer1.json) · [answer2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer2.json) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## 정답과 출처를 따로 채점하면

이전 질문 중 운영 DB 접속 방법을 묻는 질문에 `4시간`을 요구하면, 올바른 접속 경로를 설명해도 틀린 답으로 처리됩니다. 이번에는 질문 7개를 한 가지 사실만 묻도록 좁히고 근거가 없는 질문을 하나 추가했습니다. 기존 순위를 고정한 세 가지 문맥 조건에서 두 번씩 생성해 둔 답변 48개를 다시 대조했습니다.

표의 각 칸은 **기대 답 포함 · 절 ID 완전 일치 · 대괄호 제거 후 ID 일치 · 근거 문장 일치** 순서입니다. 분모는 정답이 있는 질문 7개입니다. 마지막 지표는 올바른 절에서 인용문이 그대로 발견되고 지정한 핵심 표현을 포함해야 통과합니다.

| 문맥 | 1회 | 2회 |
| --- | --- | --- |
| 상위 1절 | 7/7 · 5/7 · 7/7 · 7/7 | 7/7 · 5/7 · 7/7 · 7/7 |
| 상위 10절 | 7/7 · 6/7 · 7/7 · 7/7 | 7/7 · 6/7 · 7/7 · 7/7 |

`[vpn-win#3]`처럼 대괄호를 붙이면 근거가 맞아도 ID 검증에 실패했습니다. 인용 형식을 명시하고 서버에서 허용한 형식만 정규화하세요. 정답 문서 전체를 후보에서 뺀 조건에서는 두 번 모두 8/8이 답변을 보류했습니다. 근거가 있을 때도 보류율이 높으면 검색 누락부터 확인하세요. 모든 정답 절이 이미 1위였고 문항과 채점 기준도 달라졌으므로 앞의 6/8과 개선 폭을 계산할 수 없습니다. 문장 대조로 답변 전체의 사실성을 보증할 수도 없습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [context1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context1.json) · [context2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context2.json)

## 기본 기한과 연장 조건

연장 신청에 답하려면 기본 기한과 예외 조항이 모두 필요합니다. 검색된 세 절 중 처음 두 절만 넘긴다면 무엇이 빠질까요?

[별도 실험](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets)에서 자체 관리형 Elasticsearch 9.6.0 Basic에 기본 기한(`base`), 안내(`note`), 예외(`exception`), 비공개 절(`private`) 순으로 순위를 매겼습니다. 합성 필드 `visible`이 참인 절만 검색하고 [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)의 `size`를 2, 3, 2로 바꿨습니다.

두 환경 모두 검색 조건에 맞는 절은 세 개였습니다. 두 개만 받으면 예외가 빠졌고 세 개를 받으면 예외가 들어왔습니다. 다시 두 개로 줄이자 예외가 빠졌습니다. 비공개 절은 한 번도 반환되지 않았습니다. 여기서는 모델에 넘길 후보 목록까지만 확인했습니다. 이 필터로 접근 통제를 검증할 수 없으며 모델은 호출하지 않았습니다.

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**답에서 예외가 빠지면 실제 모델 입력에 그 조항이 있었는지부터 확인하세요.**

매뉴얼을 찾아도 기본 기한과 안내만 넘기면 모델은 연장 조건을 읽을 수 없습니다. 검색 담당자는 검색 결과와 실제 입력을 대조하세요. 검색 결과에 있는 조항이 입력에서 잘렸다면 토큰 한도와 절을 넣은 순서를 확인하세요. 검색 결과에도 없다면 사용자 권한으로 같은 버전의 조항을 다시 찾으세요. 예외가 이미 입력에 있었다면 답변 생성 과정과 인용을 확인하세요. 권한이 없거나 근거가 부족하면 연장 가능 여부는 답하지 마세요.

</aside>

| 결정 | 시작점 | 다시 검토할 때 |
| --- | --- | --- |
| 절 수 | 질문에 필요한 사실을 담은 최소 범위 | 관련 절이 빠지면 같은 버전의 참조 절을 추가 |
| 문서 전체 | 모든 절을 읽을 권한이 있는 짧은 절차서 | 토큰이 부족하면 필요한 절만 선택 |
| 출처 | 절 ID, 문서 버전, 시행일 | 날짜가 다르면 해당 시점의 원문과 대조 |
| 권한 | 사용자 권한으로 검색과 추가 조회 | 권한 변경 후 캐시와 대화 이력 재검사 |
| 도구 | 호출 횟수와 시간 제한 | 재시도 전후의 추가 근거와 지연 비교 |
| 기록 | 요청 ID, 절 ID와 문장 범위 | 누락 지점을 모르면 승인된 표본으로 재현 |
