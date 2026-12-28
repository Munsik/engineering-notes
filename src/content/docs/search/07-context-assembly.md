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
tags: [rag, search]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

“승인을 받으면 월요일에 신청해도 되나요?” 답에는 금요일까지 신청하라는 안내만 있고, 기록에는 기본 기한과 연장 조건을 담은 두 절의 ID가 모두 남았습니다. 검색할 절 수부터 늘려야 할까요?

같은 요청에서 모델에 보낸 최종 입력을 열어 **승인을 받으면 월요일까지 신청할 수 있다는 문장**을 찾으세요. 검색 결과에만 남았다면 입력을 줄이면서 어디를 잘랐는지 확인합니다. 검색 결과에도 없다면 사용자 권한으로 [후보 검색](../06-retrieval-layer/)을 다시 확인합니다. 최종 입력 기록이 없다면 어느 단계에서 빠졌는지 단정할 수 없습니다. 모델이 그 문장까지 받았다면 답변과 인용을 따로 점검하세요. 아래에서 [절 ID가 남아도 문장이 빠지는 경우](#기본-기한과-연장-조건)를 재현합니다.

:::note[기준]
- 2026년 12월 25일에 [Elasticsearch 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch)과 [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)의 변경 사항을 확인했습니다. [Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started)는 Elastic Stack 9.3부터 정식 지원합니다. 아래 Hosted 실험은 9.5.5에서 실행했습니다.
- 실측은 Elastic Cloud Hosted 9.5.5 Enterprise에서 했습니다. index는 [06](../06-retrieval-layer/)의 절 단위 index(`jina-embeddings-v5-text-small`)를 그대로 쓰고, 검색은 linear(lexical 0.3, semantic 0.7) + `jina-reranker-v3`입니다. 답을 만든 LLM은 EIS의 Anthropic Claude Haiku 4.5(`.anthropic-claude-4.5-haiku-completion`)입니다.
- Hosted에서 문맥 단위를 비교할 때는 합성 문서와 질문 8개를 썼습니다. 문서 전체는 합성 원본에서 직접 읽었으므로 이 비교로는 추가 조회의 권한을 검증할 수 없습니다. 각 질문에 조건별로 응답이 한 건씩만 남아 있어 같은 입력에서 답이 얼마나 자주 달라지는지는 알 수 없습니다.
- 실험 코드와 결과는 [`labs/search/context-assembly/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-assembly)에 있습니다.
- Elasticsearch 9.6.0의 검색 결과로 문맥 길이를 바꿔 가며 로컬 Ollama의 응답과 토큰 수를 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## context 조립 단계

```mermaid
flowchart LR
  A["사용자 질문"] --> B["query 재작성<br/>대화 맥락 반영"]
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
| 1위 chunk 하나 | 짧고 출처가 분명합니다 | 필요한 근거가 없으면 답을 보류해야 합니다 |
| 상위 몇 개 chunk | 뒤에 있는 절이 부족한 근거를 보완할 수 있습니다 | 관련 없는 chunk가 섞일 수 있습니다 |
| chunk와 앞뒤 절 | 잘린 문맥을 이어 줍니다 | 같은 문서가 길어집니다 |
| 문서 전체 | 서로 의존하는 절을 함께 읽습니다 | 절 ID를 생략하면 인용 범위가 넓어집니다 |

### 실측: 같은 질문, 다른 단위

질문마다 순위를 고정하고 1위 절, 상위 3절, 상위 10절, 1위 절이 속한 문서 전체를 각각 보냈습니다. 8문항에 조건별로 한 번씩, 총 32건입니다. 표의 ‘포함’은 미리 정한 문구가 답에 나왔다는 뜻입니다. 정답이 없는 식당 질문은 ‘찾지 못’이 기대 문구입니다. 당직 질문의 1위 답은 `부당직자`로 붙여 써서 자동 검사에 실패했습니다. 실험 메모에서는 뜻이 맞다고 봤습니다.

| 질문 | 1위 절 | 상위 3개 | 상위 10개 | 문서 전체 |
| --- | --- | --- | --- | --- |
| SecureLink 동시에 몇 대까지 접속 가능 | 포함 | 포함 | 포함 | 포함, 절 없이 인용 |
| 운영 DB에서 데이터 좀 조회해야 합니다 | 찾지 못함 | 기본 이용 시간 누락 | 포함 | 포함 |
| Orbit에서 잘못 배포한 버전 되돌리기 | 포함 | 포함 | 포함 | 포함 |
| CorpSync 용량 다 차면 어떻게 되나 | 포함 | 포함 | 포함 | 포함 |
| 새벽에 호출 왔는데 못 받으면 어떻게 되나요 | 띄어쓰기 불일치 | 포함 | 포함 | 포함 |
| SEV2 장애 사후 검토는 언제까지 | 포함 | 찾지 못했다고 한 뒤 답함 | 찾지 못했다고 한 뒤 답함 | 포함 |
| 회의실 예약이 저절로 취소됐어요 | 포함 | 포함 | 포함 | 포함 |
| 사내 식당 이번 주 메뉴(문서에 없음) | 찾지 못함 | 찾지 못함 | 찾지 못함 | 찾지 못함 |

자동 검사에서 문구를 찾은 답은 표의 열 순서대로 6/8, 7/8, 8/8, 8/8입니다. 상위 10절은 8건 모두 통과했지만 SEV2 답은 앞뒤가 맞지 않았습니다.

[원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json)에서 조건별 8건의 문맥 길이 중앙값은 표 순서대로 150자, 493자, 1,807자, 533.5자입니다. 중앙값만 보면 문서 전체가 상위 10절보다 짧습니다. 긴 매뉴얼에서도 같은 결과가 나올지는 확인하지 않았습니다.

- 운영 DB 상위 세 절은 `db-access#3`, `#1`, `#4`입니다. 답에 문서 ID는 나왔지만 기본 이용 시간 `4시간`은 없었습니다. 신청 방법과 이용 시간을 담은 `#2`가 빠졌기 때문인지 확인하려면 이 절만 추가해 비교해야 합니다. 상위 10절과 문서 전체를 보냈을 때는 `4시간`이 답에 나왔습니다. 앞뒤 절만 추가하는 조건은 시험하지 않았습니다.
- SEV2 사후 검토 기한은 상위 3절과 10절에서 모두 “찾지 못했습니다” 뒤에 `5영업일`이 나왔습니다. 문구가 일치해도 답이 모순될 수 있습니다. [검색 문단의 위치와 방해 효과를 비교한 연구](https://arxiv.org/abs/2505.15561)처럼 순서만 바꿔 재시험해 볼 만합니다. 이 기록만으로 원인을 단정할 수 없습니다.

접속 경로와 기본 이용 시간을 모두 안내하려면 `db-access#1`과 `db-access#2`가 필요합니다. 여기서 상위 세 절에 든 것은 둘 중 하나입니다. [12편](../12-context-metrics/)에서는 Elasticsearch 9.6.0에서 새로 검색한 순위로 Recall과 nDCG를 계산합니다.

절 수를 정할 때는 질문별로 필요한 사실과 예외를 먼저 적으세요. 한 절로 충분한 질문과 여러 절이 필요한 질문을 나눠 비교합니다. 모델의 문맥 한도에서 지시문, 대화 이력, 도구 정의, 답변에 쓸 토큰을 빼고 남은 범위에 근거를 넣으세요. 서로 참조하는 절은 같은 버전인지 확인하고 절 ID를 유지하세요. 예외까지 담을 여유가 없으면 답의 범위를 좁히거나 보류합니다.

### Elastic에서는

- 절마다 따로 색인했다면 사용자의 권한으로 같은 버전의 `doc_id`와 필요한 `section`을 함께 조회하세요. `doc_id`만으로 검색하면 [기본적으로 상위 10건](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)만 돌아옵니다. 첫 페이지에 예외 조항이 없다고 해서 문서에 없다고 볼 수는 없습니다.

  [격리한 Elasticsearch 9.6.0 체험판에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/page.py). 일치한 절 11개를 번호순으로 정렬했고 예외는 11번에만 넣었습니다. 기본 조회에서는 1~10번만 보였습니다. `size`를 11로 늘리면 예외가 나타났고 설정을 빼면 다시 빠졌습니다. 전체 일치 건수는 계속 11건이었습니다.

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

[diversify retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/diversify-retriever)는 Stack 9.3부터 미리보기(Preview)로 제공됩니다. 별도 환경에서 시험하세요. dense embedding을 쓰는 `semantic_text`에서는 `query_vector` 또는 `query_vector_builder`를 지정합니다. 위 실험에서는 쓰지 않았습니다. `_source`에는 필요한 필드만 요청하세요.

검색 응답에서 본문을 어디로 받는지도 확인하세요. 위 예제는 `highlight`에서 본문 일부을 읽습니다. [별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/ee45ee6eb223811174e7309b184627f8afebb492/labs/editorial-103/bucket-and-source)에서는 강조 표시 없이 `apply`가 들어간 두 절을 검색했습니다. [응답 필드](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrieve-selected-fields)를 `_source: ["section"]`으로 제한하자 두 ID는 그대로였지만 월요일까지 연장할 수 있다는 문장이 빠졌습니다. `body`를 다시 포함하자 두 회차 모두 문장이 돌아왔습니다. 이 시험은 검색 응답까지만 확인했습니다.

## 출처와 날짜

context에 넣는 각 chunk에 ID, 제목, 갱신 날짜를 붙였습니다.

```text
[db-access#2] 운영 데이터베이스 접근 신청 > 2. 신청 방법 (갱신 2026-10-15)
사내 포털의 권한 신청에서 대상 데이터베이스, 사용 목적, 필요한 시간을 적습니다. ...
```

Hosted 실험의 지시문은 답 끝에 문서 ID를 적도록 했습니다. 인용 검사도 답에 정답 문서 ID 문자열이 있는지만 봤습니다. 문서 전체를 보낸 SecureLink 사례에서 `[vpn-win]`만 적어도 이 요구는 충족합니다. 보관한 결과표에는 32건 각각의 최종 입력 전문과 답변 전문이 없어 어떤 문장까지 전달됐고 답이 그 문장을 정확히 인용했는지 다시 채점할 수 없습니다. 서비스에서는 답이 인용한 절 ID가 실제 입력 목록에 있는지, 그 절이 답의 수치와 예외까지 뒷받침하는지 따로 확인하세요.

[문서 준비](../06-retrieval-layer/#문서-준비) 단계에서 버전과 시행 기간을 기록하세요. 과거 규정을 물으면 해당 날짜에 유효했던 버전을 고릅니다. 삭제나 권한 회수 뒤에는 index와 응답 캐시, 대화 이력에 이전 내용이 남아 다시 노출되는지 확인하세요.

절 ID가 둘 다 맞아도 같은 판본일까요? [Elasticsearch 9.6.0에서 합성 문서 네 건을 두 번 검색했습니다](https://github.com/Munsik/engineering-notes/blob/2df7877487338cc697b3b181bab662732e551894/labs/editorial-103/versions-and-rates/compare.py). 기본 기한과 예외에 각각 구판과 신판을 두고 반환 수는 두 건으로 고정했습니다. 시행 시각은 포함하고 종료 시각은 빼면 교체 1밀리초 전에는 둘 다 구판, 교체 시각에는 둘 다 신판이었습니다. 기간 필터만 빼자 두 번 모두 신판의 기본 기한과 구판의 예외가 섞였습니다. 필터를 복원하자 신판 두 절이 돌아왔습니다. 모델에 넘기기 전에 절 ID와 버전을 함께 대조하세요.

## 권한

### 정해야 하는 것

[문서 수준 보안(DLS)](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)을 쓸 때는 읽기 전용 역할을 사용하세요. 같은 index에 대한 사용자 역할의 DLS 조건은 OR로 합칩니다. 다른 역할이 제한 없이 읽기를 허용하면 모든 문서가 보입니다. 절마다 권한이 다르면 별도 문서로 저장하세요.

실험 환경은 [Elastic Cloud Hosted Enterprise](https://www.elastic.co/subscriptions/cloud)였습니다. Hosted에서는 EIS를 바로 사용할 수 있습니다. [Agent Builder 실행 요금](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/monitor-usage)과 모델 사용료를 따로 확인하세요.

자체 관리형에서는 Enterprise 라이선스에 Agent Builder가 포함됩니다. [EIS 연결](https://www.elastic.co/docs/explore-analyze/elastic-inference/connect-self-managed-cluster-to-eis)에는 Elasticsearch 9.3 이상, Enterprise 또는 유효한 체험판 라이선스, 체험 기간이 남았거나 결제 정보를 등록한 Elastic Cloud 계정이 필요합니다. Cloud Connect로 연결한 뒤 사용할 모델을 확인하세요.

[자체 관리형 구독표](https://www.elastic.co/subscriptions)와 Hosted 구독표에서 DLS는 Platinum과 Enterprise에, linear 검색기와 텍스트 유사도 reranking, Inference API, EIS는 Enterprise에 표시됩니다. 아래의 합성 필터는 Basic에서도 실행했지만 DLS를 사용하지 않았습니다.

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

여섯 칸 중 세 칸만 응답 기록이 있고, 각 기록은 한 번 실행한 결과입니다. 나머지 세 칸은 채점에서 빼세요. 이 표로 사용자별 정답률을 비교할 수는 없습니다. 두 키로 문서 수를 세고 검색했습니다. 답변 생성은 별도의 로그인 세션에서 실행했습니다. `all` 키로 DB를 검색한 상위 세 건에 접근 매뉴얼이 없었습니다. 이 결과로 모델 호출과 캐시까지 권한을 검증할 수는 없습니다. 외부 모델에 보낼 수 있는 자료인지 확인하고 허용한 필드만 보내세요.

이 구성에서 `monitor_inference`를 빼자 검색이 아래 오류로 실패했습니다. 같은 오류가 나면 [권한 목록](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)과 inference 요청 기록을 함께 확인하세요.

```text
[text_similarity_reranker] search failed - retrievers '[rank_docs_retriever]' returned errors ...
Computing updated ranks for results failed
```

DLS와 FLS의 설계와 성능은 [보안과 접근 통제 02](../../access/02-dls-fls/)에서 다룹니다.

## agent가 검색을 tool로 쓸 때

### 정해야 하는 것

agent가 직접 검색 query를 만들 때는 다음 네 가지를 정하세요.

- 어떤 질문에 이 도구를 쓸지 설명에 명시합니다.
- 도구가 어느 사용자의 권한으로 검색할지 정합니다.
- 근거를 못 찾으면 언제 재검색을 멈출지 정합니다.
- 각 호출의 query와 결과를 어디까지 기록할지 정합니다.

### Elastic에서는: Agent Builder의 index search tool

Agent Builder의 [index search 도구](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools)는 index pattern을 받아 자연어 query로 검색합니다. 공식 문서는 tool이 현재 사용자나 API key의 권한으로 Elasticsearch에 요청한다고 적고 있습니다([Agent Builder permissions](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/permissions)). 실제로 그런지 같은 agent를 관리자와 DLS가 걸린 API key로 불러 확인했습니다.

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

`all` 키의 첫 결과는 외장 저장장치, 계정 잠김, 위키 권한에 관한 절이었습니다. 검색 결과는 있었지만 답의 근거가 없었습니다. 호출 주체에 따라 읽을 수 있는 절이 달랐고, 대화별 응답 시간만 기록해 도구를 호출할 때마다 얼마나 걸렸는지 알 수 없습니다. 두 값의 차이를 추가 검색 두 번의 비용으로 볼 수 없습니다. 호출 주체별로 한 번씩만 실행했고, agent가 쓴 LLM과 그림에 보이는 7s가 표의 관리자 호출과 같은 대화의 값인지는 기록에 없습니다. 재시도를 줄이려면 지시문에 중단 조건을 적고 애플리케이션에서 호출 횟수와 시간을 제한하세요.

키에 `feature_agentBuilder.read`, `feature_actions.read`, `monitor_inference`, `read`, `view_index_metadata`를 부여했습니다. 이는 실험 설정입니다. mapping 조회에는 `view_index_metadata`가 필요하고 Elasticsearch Inference API를 호출할 때는 `monitor_inference`가 필요합니다.

Agent Builder를 쓰는 사용자 권한, 스케줄, 연결 LLM 교체 같은 운영 문제는 [09](../09-agents-in-production/)에서 이어서 다룹니다. MCP server로 다른 agent에 같은 tool을 내보낼 때도 권한 원칙은 같습니다. [Context Engine](https://www.elastic.co/docs/explore-analyze/ai-features/context-engine)은 Stack 9.6 이상과 Serverless에서 실험 단계(Experimental)입니다. 이 시험에서는 쓰지 않았습니다.

## 기록과 실패 분석

같은 요청 ID로 검색 응답과 모델에 보낸 최종 요청을 연결하세요. 여러 번 호출했다면 답을 생성한 호출을 구분하세요. 절을 고른 뒤에도 길이를 맞추면서 마지막 문장이 잘릴 수 있습니다. 절 ID도 민감하면 가명으로 기록하세요. 원문이 필요할 때만 접근을 제한한 환경에서 민감한 값을 가리고 짧은 보존 기간을 정하세요.

| 확인할 기록 | 다음 조치 |
| --- | --- |
| 원래 질문과 재작성한 query의 차이 | 대상과 날짜가 바뀌었는지 확인 |
| 허용된 후보 절 ID와 순위 | 필요한 절이 없으면 검색 조건 확인 |
| 최종 입력의 절 ID, 버전, 포함한 문장 범위 | 절 ID가 있어도 끝 문장이 잘렸는지 확인 |
| 답변의 주장과 인용 ID | 근거 문장과 수치, 예외 대조 |

[Agent Builder 트레이스](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)는 기본적으로 구조 정보만 기록합니다. 대화와 도구 결과 수집은 별도로 켜야 합니다. `traces-agent_builder.otel-*` 전체 대신 필요한 Kibana space의 data stream에만 읽기 권한을 주세요.

## 근거를 열 개까지 늘려 본 결과

같은 8문항에 BGE-M3 결합 순위를 적용하고 로컬 Gemma 4에 회차당 32번씩 총 64번 요청했습니다. 첫 회에는 상위 1절, 3절, 10절, 1위 절이 속한 문서 전체 순으로, 둘째 회에는 조건을 거꾸로 적용했습니다. 각 조건에서 8건씩 집계한 입력 토큰 중앙값은 두 회차 모두 표기 순서대로 147.5개, 309개, 925개, 353개였습니다.

두 회차 모두 공백을 빼고 비교하면 네 조건에서 각각 8건 중 6건이 기대 문구를 담았습니다. 매번 빠진 수치는 운영 DB의 `4시간`과 CorpSync의 `100GB`였습니다.

“운영 DB에서 데이터 좀 조회해야 합니다”의 상위 10절 목록에서 `db-access#2`는 두 번 모두 4위였습니다. 답은 두 번 다 이 절을 인용하고 신청서에 필요한 시간을 적으라고 안내했습니다. 기본 이용 시간이 얼마인지는 답하지 않았습니다. 이용 시간까지 안내해야 하는 서비스라면 이 절에서 `4시간`을 명시한 문장이 실제 입력에 남았는지 확인하세요. 저장된 절 목록과 답만으로는 확인할 수 없습니다.

10절 조건에서 8건의 Ollama 전체 처리 시간 중앙값은 1회 1,279.10ms, 2회 525.35ms였습니다. 조건 순서와 캐시의 영향을 분리하지 못해 이 차이로 속도 개선을 판단할 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [answer1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer1.json) · [answer2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/answer2.json) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

### 기본 시간을 직접 물으면

[별도 실험](https://github.com/Munsik/engineering-notes/tree/1641fc77288ce03dd93e7308c55f7ec593a0eca8/labs/editorial-103/revert-and-context)에서 검색을 거치지 않고 로컬 Gemma 4에 합성 매뉴얼의 3·1·4절을 차례로 넣었습니다. 여기에 2절만 덧붙여도 “운영 DB에서 데이터 좀 조회해야 합니다”에는 두 번 다 접속 경로만 안내하고 기본 시간은 말하지 않았습니다.

같은 문의에 “기본 승인 시간은 몇 시간인가요?”를 덧붙였습니다. 두 번 모두 2절이 없으면 찾지 못했다고 답했고, 있으면 2절을 인용해 4시간이라고 답했습니다. 누락을 집계하기 전에 접속 경로만 물어도 기본 시간까지 안내해야 하는지 정하세요. 이 비교로 앞선 Hosted 응답에서 시간이 빠진 원인을 확정할 수는 없습니다.

## 정답과 출처를 따로 채점하면

“운영 DB에서 데이터 좀 조회해야 합니다”에 무조건 `4시간`을 요구하면 경로만 필요한 사용자에게 `DBGate`를 정확히 안내해도 검사에서 탈락합니다. 그래서 접속 경로처럼 한 가지 사실만 묻는 질문 7개와 문서에 답이 없는 질문 1개로 나눴습니다. 질문을 고친 뒤 새로 검색하지 않고 기존 순위를 썼습니다. 로컬 Gemma 4로 8문항에 세 조건을 두 번 적용한 응답은 총 48건입니다.

표에는 근거가 있는 두 조건만 실었습니다. 각 칸의 분모는 회차별로 답할 수 있는 7문항이고, 분자는 다음 검사를 각각 통과한 답의 수입니다.

1. 공백을 뺀 답에 기대 문구가 있는가?
2. 응답의 절 ID가 정답 절 ID와 그대로 일치하는가?
3. ID를 둘러싼 대괄호를 벗기면 일치하는가?
4. 인용문이 정답 절에 그대로 있고 지정한 핵심 표현을 담고 있는가?

| 문맥 | 1회 | 2회 |
| --- | --- | --- |
| 상위 1절 | 7/7 · 5/7 · 7/7 · 7/7 | 7/7 · 5/7 · 7/7 · 7/7 |
| 상위 10절 | 7/7 · 6/7 · 7/7 · 7/7 | 7/7 · 6/7 · 7/7 · 7/7 |

첫 회에 1위 절만 보냈을 때 동시 접속 대수는 `두 대`로 맞았고 인용문도 일치했습니다. 하지만 `[vpn-win#3]`은 기대한 `vpn-win#3`과 달라 두 번째 검사에서만 탈락했습니다. ID 일치율이 낮으면 형식 오류와 다른 절을 가리킨 오류를 구분하세요. 허용한 형식만 정규화하고 인용문이 실제 입력에서 답의 조건까지 뒷받침하는지 확인하세요.

세 번째 조건에서는 정답 문서의 모든 절을 뺐습니다. 두 회차 모두 원래 답이 없던 한 문항까지 8/8이 `근거 없음`으로 답하고 ID와 인용문을 비웠습니다. 근거가 없을 때는 바람직한 보류입니다. 답할 수 있는 질문에서도 보류가 잦다면 정답 절의 검색 여부와 실제 입력을 대조하세요. 이 자료에서는 7문항 모두 정답 절이 이미 1위였습니다. 인용문이 일치해도 답의 다른 주장까지 검증되지는 않습니다. 질문과 기준이 달라 앞의 6/8과 개선 폭을 계산할 수 없습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [context1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context1.json) · [context2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/context2.json)

## 기본 기한과 연장 조건

연장 신청에 답하려면 기본 기한과 예외 조항이 모두 필요합니다. 검색 조건에 맞는 세 절 중 처음 두 절만 반환한다면 무엇이 빠질까요?

[별도 실험](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets)에서 자체 관리형 Elasticsearch 9.6.0 Basic에 기본 기한(`base`), 안내(`note`), 예외(`exception`), 비공개 절(`private`) 순으로 순위를 매겼습니다. 합성 필드 `visible`이 참인 절만 검색하고 [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)의 `size`를 2, 3, 2로 바꿨습니다.

[1회](https://github.com/Munsik/engineering-notes/blob/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets/run1.json)와 [2회](https://github.com/Munsik/engineering-notes/blob/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets/run2.json) 모두 `hits.total.value`는 3이었습니다. `hits.hits`에는 처음과 마지막에 `base`와 `note`만 있었고, 세 건을 요청했을 때만 `exception`이 들어왔습니다. `private`은 한 번도 반환되지 않았습니다. 여기서는 후보 목록까지만 확인했습니다. 이 필터로 접근 통제를 검증할 수 없으며 모델은 호출하지 않았습니다.

검색 뒤에 입력을 줄이면 어떻게 될까요? [별도 모의 계산](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/compare.py)에서 금요일까지 신청하라는 기본 기한과 승인을 받으면 월요일까지 신청할 수 있다는 예외를 한 문자열에 담았습니다. 78자 중 앞 47자만 남기자 두 절의 ID와 예외 절 제목은 그대로인데 승인 조건과 월요일 기한이 함께 사라졌습니다. 78자로 복원하자 두 문장이 모두 돌아왔습니다. 두 번 모두 같은 결과였습니다. 글자 수로 자른 예시이며 모델의 토큰 한도나 응답은 시험하지 않았습니다.

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**답에서 예외가 빠졌다면 같은 요청의 최종 모델 입력에서 예외 문장부터 찾으세요.** 절 ID나 인용만으로는 그 문장이 전달됐는지 알 수 없습니다. 최종 입력을 확인할 수 없다면 원인 판단을 보류하세요.

검색 결과에만 문장이 있다면 입력을 조립할 때 적용한 토큰 한도와 절 순서를 확인하세요. 모의 계산에서는 78자를 47자로 줄이자 예외 절 ID만 남고 승인 조건과 월요일 기한이 사라졌습니다.
검색 결과에도 문장이 없다면 검색 담당자가 사용자 권한으로 같은 판본의 절과 반환 필드를 확인합니다. 합성 검색에서 세 절이 일치해도 두 절만 요청하면 예외가 빠졌습니다.
기본 기한과 예외가 모두 입력에 있다면 답변 담당자가 지시문과 응답을 대조합니다. 답이 맞아도 기본 기한만 인용했다면 예외를 뒷받침하는 출처를 추가하세요.

같은 요청을 다시 보내 두 문장이 전달됐는지, 답에서 두 조건을 설명하고 각각의 근거를 인용했는지 확인하세요. 권한이나 근거가 부족하면 연장 가능 여부는 보류하세요.

</aside>

| 결정 | 시작점 | 다시 검토할 때 |
| --- | --- | --- |
| 절 수 | 질문에 필요한 사실을 담은 최소 범위 | 관련 절이 빠지면 같은 버전의 참조 절을 추가 |
| 문서 전체 | 모든 절을 읽을 권한이 있는 짧은 절차서 | 토큰이 부족하면 필요한 절만 선택 |
| 출처 | 절 ID, 문서 버전, 시행일 | 날짜가 다르면 해당 시점의 원문과 대조 |
| 권한 | 사용자 권한으로 검색과 추가 조회 | 권한 변경 후 캐시와 대화 이력 재검사 |
| 도구 | 호출 횟수와 시간 제한 | 재시도 전후의 추가 근거와 지연 비교 |
| 기록 | 요청 ID, 절 ID와 문장 범위 | 누락 지점을 모르면 승인된 표본으로 재현 |
