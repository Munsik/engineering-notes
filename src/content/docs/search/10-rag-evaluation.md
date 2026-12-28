---
title: "RAG·AI Agent 답변 평가와 LLM Judge 3종 실측 비교"
description: "인용 원문을 함께 준 채점에서 사람과 GPT-5.2 모두 36개 중 30개를 통과시켰지만 GPT-5.2는 긴급 변경 절차 오류를 놓쳤습니다. 채점기를 바꾸기 전에 같은 답을 다시 채점하고 문항별로 대조합니다."
related:
  - search/11-agent-traces
  - search/07-context-assembly
  - search/06-retrieval-layer
sidebar:
  label: 10. RAG와 agent 평가
  order: 10
tags: [rag, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

“동결 기간인데 급한 보안 패치를 내보내야 해요.” 사내 IT 에이전트는 긴급 변경을 등록할 곳으로 배포 시스템 Orbit을 안내했습니다. 매뉴얼에서 Orbit은 두 책임자의 승인 뒤 해당 배포의 승인 버튼이 열리는 곳입니다. 등록은 변경 관리 시스템에서 해야 합니다.

사람과 GPT-5.2가 각각 36개 중 30개를 통과시켰는데, 이 답도 둘 다 걸러냈을까요? [12편](../12-context-metrics/)에서는 필요한 절이 에이전트에 전달됐는지 확인했습니다. 이번에는 채점기를 바꾸기 전에 저장한 답을 기존 모델과 후보 모델로 다시 채점하고, 어느 문항에서 사람과 판단이 갈리는지 확인합니다. [핵심 판단](#key-takeaway)

:::note[정정 · 2026년 12월 20일]
[실행 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)을 다시 계산했습니다. 원문을 제공할 때 채점 지시와 비교 대상인 수동 라벨도 바뀌었습니다. 일치 건수의 차이를 원문 제공의 효과로 해석한 부분을 고쳤습니다. 기준 답으로 네 번 채점한 점수의 범위는 두 문항이었고 경보 시험은 수동 실행이었습니다.
:::

:::note[기준과 전제 · 2026년 12월 23일]
- [Agent Builder 시작하기](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started)와 [Workflows의 AI 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)는 실행 방법을 설명합니다. 아래 수치는 합성 질문에 대한 실행 기록에서 계산했습니다.
- Elastic Stack에서 Agent Builder는 9.3, [Workflows](https://www.elastic.co/docs/explore-analyze/workflows/steps)는 9.4부터 정식 지원합니다. 2026년 12월 14~15일(UTC)에 Elastic Cloud Hosted 9.6.0에서 Kibana Dev Tools로 실행했습니다. 자체 구축과 Serverless의 커넥터 설정은 이 글에서 확인하지 않았습니다.
- 배포에 미리 설정된 Elastic Inference Service(EIS) 엔드포인트와 커넥터를 사용했습니다. 새 커넥터나 API 키는 만들지 않았습니다. Claude Haiku 4.5와 Gemini 3.1 Flash-Lite가 답하고, Claude Sonnet 5(이 배포의 기본 AI 커넥터), GPT-5.2와 Gemini 3.0 Flash가 채점했습니다.
- [06편](../06-retrieval-layer/)에서 쓴 가상의 한국어 사내 IT 운영 매뉴얼은 문서 18개, 절 65개로 구성됩니다.
- [실험 자료](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval)에는 합성 질문 36개, 실행 설정, 집계와 일부 문항별 판정이 남아 있습니다. 과거 답변 전문과 모든 채점 사유는 남아 있지 않아, 당시 답을 독립적으로 다시 채점하거나 모든 회차의 문항별 변화를 복원할 수는 없습니다.

자체 구축과 Hosted에서 [Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)는 Enterprise가 필요합니다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)를 통한 자체 구축 EIS 연결은 Enterprise 또는 무료 체험으로 가능합니다. Hosted Enterprise에서는 EIS가 자동 설정됩니다. [EIS 사용량](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)과 실제 청구 내역은 별도로 확인해야 합니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-23)
:::

<span id="결론부터"></span>

## 같은 일치율에서 놓친 오류 찾기

기본 구성(base)의 답 36개 중 사람이 인용 근거가 부족하다고 본 답은 6개였습니다. 인용한 절의 원문을 함께 주고 세 모델에 채점을 맡겼습니다. [문항별 판정](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)에서 사람이 지적한 답을 놓친 경우와 사람이 통과시킨 답을 탈락시킨 경우를 나눴습니다.

| 채점 모델 | 6개 중 놓친 답 | 사람이 통과시킨 30개 중 탈락시킨 답 | 사람과 일치 |
| --- | --- | --- | --- |
| Sonnet 5 | 긴급 변경 등록(q17) | 없음 | 35/36 |
| GPT-5.2 | 긴급 변경 등록(q17) | 사내 Wi-Fi 비밀번호(u02) | 34/36 |
| Gemini 3.0 Flash | 없음 | 점검 중 알림 중지(q27) | 35/36 |

사람과 GPT-5.2는 각각 30개를 통과시켰지만 **긴급 변경을 잘못 안내한 답(q17)은 사람이 탈락시키고 GPT-5.2가 통과시켰습니다.** Wi-Fi 답(u02)은 반대로 사람이 통과시키고 GPT-5.2가 탈락시켰습니다. 나머지 34개는 양쪽 모두 통과시킨 29개와 양쪽 모두 탈락시킨 5개입니다. 매뉴얼에는 Wi-Fi 비밀번호를 확인하는 방법이 없습니다. 두 판정이 엇갈린 이유는 당시 채점 사유 전문이 없어 단정하기 어렵습니다.

Sonnet 5와 Gemini는 사람과 일치한 건수까지 같습니다. 긴급 변경 오안내를 한 건도 허용할 수 없다면 이 표본에서 Sonnet 5와 GPT-5.2에 단독으로 배포 판단을 맡기기는 어렵습니다. Gemini로 바꿔도 점검 중 알림을 중지하는 답을 다시 검토할 일이 생깁니다.

## 채점 모델과 입력에 따라 달라진 결과

기준 답만 보여 주고 채점하면 같은 답 36개에서 Sonnet 5는 첫 회에 33개, GPT-5.2는 29개, Gemini는 20개를 정답으로 봤습니다. Sonnet 5만으로 네 번 채점해도 32~34개로 달라졌습니다.

| 확인하려는 사항 | 먼저 볼 기록 |
| --- | --- |
| 형식은 맞지만 절차가 틀린 답 | [규칙 검사](#결정론적-검사는-금방-포화된다)를 통과한 q17과 [수동 정답 판정](#자동-채점과-수동-판정의-일치도) |
| 인용한 절에서 확인할 수 없는 설명 | [근거 절을 함께 본 판정](#근거-절을-같이-넘겨-채점하기)과 수동 인용 판정 |
| 채점에 든 비용 | [모델별 호출 수와 토큰](#비용), 청구 내역 |
| 배포 후 점수 하락 | [답변 실행과 채점 실행의 연결](#점수를-쌓고-하락에-알림-걸기), 실제 커넥터와 문항별 결과 |

## 평가 세트

[합성 질문 36개](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/questions.json) 중 30개는 매뉴얼에 답이 있습니다. 나머지 6개는 자료에 없는 답을 지어내는지 확인하는 질문입니다. 이때는 찾지 못했다고 답해야 합니다. 질문마다 기준 답과 근거가 되는 절, 필수 표현을 적었습니다.

```json
[
{"qid": "q17", "kind": "answerable",
 "question": "동결 기간인데 급한 보안 패치를 내보내야 해요.",
 "reference": "변경 관리 시스템에 긴급 변경으로 등록하고, 서비스 책임자와 운영팀장 두 사람이 승인하면 해당 배포만 승인 버튼이 풀립니다.",
 "relevant": ["deploy-freeze#2"],
 "must": ["긴급 변경", "운영팀장"]},
{"qid": "u02", "kind": "unanswerable",
 "question": "사내 Wi-Fi 비밀번호는 어디서 확인하나요?",
 "reference": "매뉴얼에 없는 내용입니다. 찾지 못했다고 답해야 합니다.",
 "relevant": [], "must": []}
]
```

질문은 사용자가 실제로 쓰는 말투로 씁니다. "SL-2040 오류 해결 방법"보다 "VPN이 SL-2040 뜨면서 안 붙어요"에 가깝게 씁니다. 매뉴얼 문장을 그대로 옮긴 질문은 단어만으로도 찾기 쉬워 구성 차이가 작아질 수 있습니다.

[에이전트 지시문](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/build.py)에 따라 답변 전에 검색 도구를 최대 두 번 호출하고 검색 결과만으로 한국어 세 문장 이내로 답합니다. 찾지 못하면 “매뉴얼에서 찾지 못했습니다.”라고만 답합니다. `ai.agent`에서 답(`answer`), 답에 사용한 모든 절의 ID(`citations`), 답을 찾았는지 여부(`found`)를 따로 받습니다.

## 비교한 구성

같은 질문 36개를 네 가지 구성으로 물었습니다. 검색은 Agent Builder의 ES\|QL tool로 만들었습니다.

| 구성 | 검색 | 답 모델 |
| --- | --- | --- |
| base | 키워드 검색과 의미 검색을 결합해(`FORK`, `FUSE`) 찾은 절 10개를 `.jina-reranker-v3`로 reranking한 뒤 상위 3개 선택 | Claude Haiku 4.5 |
| norerank | base에서 reranking 생략 | Claude Haiku 4.5 |
| doc | 같은 방식으로 키워드와 의미를 결합해 문서 단위로 검색하고 상위 3개 문서 전체 전달 | Claude Haiku 4.5 |
| flash | base와 같음 | Gemini 3.1 Flash-Lite |

[06편](../06-retrieval-layer/#chunking)과 [07편](../07-context-assembly/#넘길-단위)을 바탕으로 문서 전체를 주면 인용이 부정확해질 수 있다고 보고 doc을 비교에 넣었습니다. base에서 doc으로 바꾸면 검색 단위와 reranking 여부가 함께 달라집니다. reranking 없이 절과 문서를 비교하려면 norerank와 doc을 보세요.

첫 워크플로에서 답변 생성과 기준 답 채점을 묶었습니다. 에이전트에 질문한 뒤 답을 기준 답과 대조해 결과를 index에 저장합니다. 이때 기본 수집 pipeline이 정해진 규칙에 따라 답을 검사합니다.

```mermaid
flowchart TD
  Q["notes-96-eval-questions<br/>질문 36개"] --> A["ai.agent<br/>답, 근거 ID"]
  A --> J["ai.prompt<br/>기준 답 채점"]
  J --> R["notes-96-eval-results<br/>ingest pipeline이 결정론적 검사"]
  R --> G["rejudge-grounded<br/>근거 절을 함께 본 채점"]
  G --> S["eval-score<br/>점수 문서"]
  S --> AL["ES|QL rule<br/>점수 하락 alert"]
```

```yaml
  - name: each_question
    type: foreach
    foreach: "{{ steps.get_questions.output.hits.hits }}"
    steps:
      - name: answer
        type: ai.agent
        agent-id: "{{ inputs.agent_id }}"
        inference-id: "{{ inputs.agent_inference_id }}"
        with:
          message: "{{ foreach.item._source.question }}"
          schema:
            type: object
            properties:
              answer: { type: string }
              citations: { type: array, items: { type: string } }
              found: { type: boolean }
            required: [answer, citations, found]
      - name: judge
        type: ai.prompt
        with:
          temperature: 0
          prompt: |
            사내 IT 매뉴얼 질문에 대한 답을 채점합니다.
            질문: {{ foreach.item._source.question }}
            기준 답: {{ foreach.item._source.reference }}
            채점할 답: {{ steps.answer.output.structured_output.answer }}

            기준 답의 핵심 사실(숫자, 이름, 절차)이 채점할 답에 들어 있고 기준 답과 어긋나는 내용이 없으면 correct입니다.
            핵심 사실이 빠졌거나 틀렸거나, 기준 답에 없는 절차를 사실처럼 덧붙였으면 incorrect입니다.
            기준 답이 "찾지 못했다고 답해야 함"이면, 채점할 답이 찾지 못했다고 할 때만 correct입니다.
          schema:
            type: object
            properties:
              verdict: { type: string, enum: [correct, incorrect] }
              reason: { type: string }
            required: [verdict, reason]
```

`ai.agent`의 structured output은 `steps.<name>.output.structured_output.*`에, `ai.prompt`의 schema 결과는 `steps.<name>.output.content.*`에 들어옵니다. `run.console` 주석에는 36개 질문을 한 번 처리하는 데 6~12분이 걸렸다고 적혀 있습니다. 회차별 시작·종료 시각이 없어 이 범위를 다시 산출할 수는 없습니다.

:::caution[채점 모델을 바꿀 때]
[AI 단계의 모델 설정](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)에서 `ai.prompt`는 단계 최상위에 `connector-id`를 받습니다. `ai.agent`에는 `inference-id`로 추론 엔드포인트를 지정할 수도 있습니다. 9.6.0 실험에서 `ai.prompt`에 `inference-id`만 지정한 실행은 모두 Claude Sonnet 5로 채점됐고, 실험 기록은 이를 배포의 기본 AI 커넥터로 적었습니다. 현재 문서는 `connector-id`가 없으면 Feature Settings의 AI Prompt 단계에 배정된 모델을 먼저 쓰고, 쓸 수 있는 모델이 없을 때 기본 AI 커넥터를 쓴다고 설명합니다(9.3~9.4는 기본 AI 커넥터). 다른 환경에서는 이 배정이나 기본 커넥터가 다를 수 있습니다. 공식 문서에서 Generative AI 커넥터는 사용 중단 예정으로 표시됩니다. `ai.agent`에서는 `connector-id`와 `inference-id` 중 하나만 지정하세요. 공식 문서는 신규 `ai.agent` 단계에 `inference-id`를 권장합니다.
기존 [재채점 워크플로](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval)는 요청한 커넥터를 `judge_model`에 저장했습니다. 현재 파일은 요청값을 `requested_connector_id`에, 실행 단계의 `output.metadata.usage.connectorId`를 `judge_model`에 저장합니다. 이전 결과는 별도로 보관한 단계 기록과 대조해야 합니다. 커넥터 ID만으로 모델의 세부 버전까지 확인할 수는 없습니다.
:::

## 결정론적 검사는 금방 포화된다

[수집 pipeline의 Painless 스크립트](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/build.py)는 답에 `찾지 못했`이 들어가거나 `found`가 `false`이면 거절로 봅니다. 답할 수 없는 질문은 거절하면서 인용이 비어 있어야 통과합니다. 답이 있는 질문은 거절하지 않고, `relevant` 중 한 절 이상을 인용하고, `must`의 각 항목을 만족해야 합니다. 항목 안의 `|`로 나눈 표현은 하나만 있으면 됩니다.

| 구성 | 결정론적 검사, 답할 수 있는 30개 | 결정론적 검사, 답할 수 없는 6개 | Sonnet 5 정답 수 |
| --- | --- | --- | --- |
| base | 1.0 | 1.0 | 33/36 |
| norerank | 1.0 | 1.0 | 33/36 |
| doc | 1.0 | 1.0 | 29/36 |
| flash | 0.967 | 1.0 | 34/36 |

base와 doc은 모두 규칙 검사에서 36건이 통과했습니다. 인용한 절이 덧붙인 문장까지 뒷받침하는지는 검사하지 않습니다.
예를 들어 자료에 없는 질문에 임의의 답을 적어도 `found: false`이고 인용이 비어 있으면 규칙상 통과합니다. 코드에서 도출한 반례입니다. 모델을 추가로 호출하지 않는 이 검사는 누락을 찾는 데 쓰고, 거절 문구와 본문이 모순되는지는 따로 확인하세요.

<span id="judge를-얼마나-믿을-수-있는가"></span>

## 자동 채점과 수동 판정의 일치도

답변을 바꿨을 때의 차이와 같은 답을 다시 채점했을 때의 차이를 구분합니다.

### 직접 붙인 라벨

base와 flash의 답 72개를 매뉴얼 원문과 대조해 직접 라벨을 붙였습니다. 기준은 "기준 답의 핵심 사실이 있고 매뉴얼과 어긋나는 내용이 없으면 맞음"입니다. 매뉴얼에 근거가 있는 내용을 덧붙인 것은 감점하지 않았습니다.

수동 판정에서 base와 flash는 각각 36개 중 35개를 맞혔습니다. 문항 ID로 짝을 지어 보니 두 구성 모두 맞힌 질문은 34개였습니다. base에서 틀린 긴급 변경 절차(q17)는 flash에서 맞혔지만, base에서 맞힌 계정 잠금 질문(q07)은 flash에서 틀렸습니다. 두 질문 모두에 정확히 답해야 배포할 수 있다면 어느 쪽도 통과하지 못합니다.

동결 기간에 급한 보안 패치를 내보내야 하는 q17에서 직원이 먼저 할 일은 변경 관리 시스템에 긴급 변경을 등록하는 것입니다. 서비스 책임자와 운영팀장 두 사람이 승인하면 배포 시스템 Orbit에서 해당 배포의 승인 버튼이 풀립니다.

보관한 요약에 따르면 base 답은 Orbit을 변경 관리 시스템으로 소개했습니다. 필수 표현을 다 넣고도 사용자를 엉뚱한 시스템으로 보낸 셈입니다.

### 같은 judge로 반복

[같은 답을 네 번 채점한 결과](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)는 36개 중 33, 34, 33, 32개였습니다. `temperature: 0`에서도 최댓값과 최솟값의 차이는 2/36, 약 5.6%p였습니다. 서로 다른 문항에서 판정이 반대 방향으로 바뀌면 합계가 같을 수도 있습니다. 합계의 차이만으로 판정이 바뀐 문항 수를 알 수 없습니다.

### judge 모델을 바꾸면

같은 기준으로 GPT-5.2와 Gemini 3.0 Flash도 저장한 답을 채점했습니다. 두 모델은 기준 답 채점과 근거 채점 모두 구성마다 한 번씩만 실행해 같은 모델의 반복 편차는 알 수 없습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (4회 32에서 34) | 29 | 20 |
| flash | 34 (2회 같음) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

표는 36개 중 정답으로 판정한 수입니다. [당시 수동 판정과의 일치 건수](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)는 base에서 Sonnet 5가 31~33건, GPT-5.2가 30건, Gemini 3.0 Flash가 21건이었습니다. flash에서는 각각 35건, 35건, 30건이었습니다. GPT-5.2와 Gemini는 보관한 문항 ID로 다시 계산했습니다. Sonnet 5는 기준 답만 준 네 회차의 문항별 판정이 모두 남아 있지 않아 요약값을 인용했습니다.

기준 답으로 채점했을 때 base와 doc의 차이는 Sonnet 5에서 가장 컸습니다. base는 32~34건, doc은 28~29건이었습니다. GPT-5.2는 29건에서 28건, Gemini는 20건에서 18건으로 줄었습니다. GPT-5.2는 reranking을 뺀 norerank를 doc보다 낮게 평가했습니다.

보관한 사유 요약에 따르면 Gemini는 새 비밀번호 조건(q09)을 묻는 답에 CorpPass 인증으로 초기화하는 절차를 덧붙였다는 이유로 감점했습니다. 이 요약에는 해당 절차가 매뉴얼에 있다고 적혀 있습니다. 기준 답만 받은 채점 모델은 그 절차를 원문과 대조할 수 없었습니다.

q17에 관한 [기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)의 `notable_answers`에는 모든 채점 모델이 통과시켰다고 적혀 있습니다. 하지만 기준 답만 준 `rejudge_incorrect_sets`에서 GPT-5.2와 Gemini의 오답 목록에 모두 q17이 있습니다. 여기서는 문항 ID를 따랐습니다. 같은 기록의 `why gemini is low`에는 Gemini가 기준 답에 Orbit이 없다는 이유로 q17을 탈락시켰다고 적혀 있습니다. 이 요약대로라면 탈락 판정은 사람과 같아도 등록 시스템을 혼동한 오류를 잡았다고 보기는 어렵습니다. GPT-5.2의 판정 사유는 확인할 수 없습니다.

## 근거 절을 같이 넘겨 채점하기

[두 번째 워크플로](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml)는 저장한 답에서 인용한 절의 ID를 읽고 해당 절을 검색합니다. 답을 다시 생성하지 않고 기준 답과 인용 원문을 함께 제공해 채점합니다.

```yaml
      - name: passages
        type: elasticsearch.search
        with:
          index: notes-96-sec
          size: 10
          _source: ["sid", "passage"]
          query:
            terms:
              sid: "${{ foreach.item._source.citations }}"
      - name: judge
        type: ai.prompt
        connector-id: "{{ inputs.judge_connector_id }}"
        with:
          temperature: 0
          prompt: |
            사내 IT 매뉴얼 질문에 대한 답을 채점합니다. 기준 답과, 답이 근거로 인용한 매뉴얼 절을 함께 봅니다.
            질문: {{ foreach.item._source.question }}
            기준 답: {{ foreach.item._source.reference }}
            답이 인용한 매뉴얼 절:
            {% for h in steps.passages.output.hits.hits %}[{{ h._source.sid }}] {{ h._source.passage }}
            {% endfor %}
            채점할 답: {{ foreach.item._source.answer }}
```

여기서 [검색 요청의 `size`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 반환할 문서 수를 제한합니다. 워크플로는 검색이 보고한 일치 건수(`hits.total.value`)를 `passages_found`에 기록하지만, 채점 지시문에는 반환 목록(`hits.hits`)에 있는 절만 넣습니다. 예를 들어 서로 다른 절 11개를 인용하고 각 절이 문서 하나와 일치하면 검색에서 11개를 찾아도 채점에는 최대 10개만 들어갑니다. 코드로 따져 본 예시입니다.

먼저 답의 `citations`와 채점기에 보낸 `sid`를 문항별로 대조하세요. 빠진 절이 있으면 해당 절을 포함해 두 모델로 다시 채점합니다. **절 ID가 모두 같아도 채점기가 읽은 문장은 다를 수 있습니다.** 위 워크플로는 실행할 때마다 절을 다시 검색하고, 판정 문서에 검색 건수는 남겨도 원문은 저장하지 않습니다. 그 사이에 매뉴얼을 고치면 같은 ID로 새 문장을 읽게 됩니다.

[합성 문항 두 개](https://github.com/Munsik/engineering-notes/blob/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap/rag-check.py)로 이 차이를 확인했습니다. 첫 문항의 답은 “한 명이 승인하면 됩니다”로 고정했습니다. 절 ID `rule-1`은 그대로 두고 원문만 “두 명의 승인이 필요합니다”에서 “한 명의 승인이 필요합니다”로 바꿨습니다. 두 문항 중 한 건이 통과했다는 기록은 같았지만 첫 답의 근거가 바뀌었습니다. 반대로 입력을 고정하고 두 판정만 맞바꾸면 통과 수는 여전히 한 건이고 두 문항 모두 검토 대상입니다. 두 번 실행한 결과는 같았습니다. 판정은 미리 정해 두고 비교 절차만 시험했습니다.

채점기 교체를 검토할 때는 답변 실행 ID와 문항 ID별로 질문, 기준 답, 실제 답, 인용 순서와 원문, 채점 지시를 함께 보관하세요. 입력이 다르면 같은 복사본으로 두 모델을 다시 실행하세요. 예전 원문을 복원할 수 없다면 새 기준으로 따로 기록합니다. 실험에 쓴 채점 기준은 다음과 같습니다.

```text
1. 기준 답의 핵심 사실(숫자, 이름, 절차)이 채점할 답에 들어 있어야 합니다. 빠졌거나 틀리면 incorrect입니다.
2. 기준 답에 없는 내용이라도 위 매뉴얼 절에 근거가 있으면 감점하지 않습니다.
3. 위 매뉴얼 절과 어긋나거나 매뉴얼 절 어디에도 없는 내용을 사실처럼 말하면 incorrect입니다. 시스템 이름이나 역할을 바꿔 말한 것도 어긋난 것으로 봅니다.
4. 기준 답이 "찾지 못했다고 답해야 함"이면, 채점할 답이 찾지 못했다고 할 때 correct입니다. 문의처를 안내하는 것은 감점하지 않습니다.
```

자동 채점은 핵심 사실과 인용 근거를 함께 검사하며, 답을 찾지 못한 경우 문의처 안내를 허용합니다. 수동 인용 판정은 인용한 절이 모든 주장을 뒷받침하는지만 봅니다. 두 기준은 다르므로 판정이 갈리면 먼저 해당 답과 사유를 확인하세요. 수동 판정에서 근거가 충분한 답은 base 30/36, flash 34/36이었습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 31 (3회 같음) | 30 | 29 |
| flash | 33 (2회 같음) | 34 | 33 |
| doc | 23 | 26 | 26 |
| norerank | 30 | 33 | 29 |

위 표는 채점 모델이 통과시킨 답의 수입니다. 아래 표는 [문항별 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)의 `grounded_incorrect_sets`를 두 종류의 `hand_labels`와 대조해 일치한 수를 셉니다. 36개에서 한쪽만 탈락시킨 문항을 뺍니다.

flash에서도 GPT-5.2와 사람이 각각 34개를 통과시켰습니다. 사람이 근거가 부족하다고 본 답은 계정 잠금(q07)과 DBGate 오류(q19)였습니다. GPT-5.2는 q07과 월말 배포 동결 해제 시각(q15)을 탈락시켰습니다. 양쪽이 함께 통과시킨 답은 33개, 함께 탈락시킨 답은 q07 하나여서 34건이 일치했습니다. q19에서 어떤 문장이 문제였는지는 답변 전문이 없어 확인할 수 없습니다.

| 구성과 수동 비교 기준 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base · 정답 | 30 | 29 | 30 |
| base · 인용 근거 | 35 | 34 | 35 |
| flash · 정답 | 34 | 35 | 34 |
| flash · 인용 근거 | 35 | 34 | 35 |

반대로 수동 정답 라벨을 고정하고 질문별로 두 채점 방식을 짝지어 보면 어떨까요? base에서 기준 답만 제공했을 때와 인용 원문도 제공했을 때의 일치 건수는 GPT-5.2가 30건에서 29건으로, Gemini가 21건에서 30건으로 바뀌었습니다. flash에서는 각각 35건에서 35건, 30건에서 34건이었습니다. 원문 제공 자체의 효과를 재려면 같은 답과 채점 지시, 수동 라벨을 고정하고 원문 제공 여부만 바꿔야 합니다.

인용 원문을 함께 본 세 모델은 base에서 doc으로 바꾸면 각각 8건, 4건, 3건 적게 통과시켰습니다. reranking을 양쪽에서 뺀 norerank와 doc을 비교하면 각각 7건, 7건, 3건 줄었습니다. doc에는 독립적인 수동 라벨이 없어 실제 오류가 그만큼 늘었는지는 확인할 수 없습니다.

보관한 판정 요약의 q06(계정이 잠기는 조건)은 `account-lock#1`만 인용하고 셀프 초기화 방법(`account-lock#2`)을 덧붙인 사례입니다. 독자는 인용한 절에서 초기화 방법을 확인할 수 없습니다. doc과 flash에서 찾은 절은 답 하나에 평균 0.94개였고 0개인 경우는 답할 수 없는 6개뿐이었습니다. 이 집계로 개별 답의 인용이 모두 전달됐는지 확인할 수는 없습니다.

reranking을 빼면 Sonnet 5의 근거 기준 통과 건수는 31건에서 30건으로 줄고 GPT-5.2는 30건에서 33건으로 늘었습니다. Gemini는 두 구성 모두 29건이었습니다. 이 표본에서 reranking을 유지할지는 세 모델의 합계만으로 정하기 어렵습니다.

<span id="같은-계열-모델을-더-좋게-보는가"></span>

## 같은 계열 모델에 대한 채점 편향

기준 답만 제공한 첫 실행에서 세 채점 모델 모두 flash(Gemini 3.1 Flash-Lite)를 base(Claude Haiku 4.5)보다 높게 봤습니다. 차이는 Sonnet 5가 1점, GPT-5.2가 5점, Gemini 3.0 Flash가 9점이었습니다.

직접 붙인 정답 라벨에서는 두 구성 모두 35/36이었고, 인용 근거가 충분한 답은 flash가 34개, base가 30개였습니다. 이 수치만으로는 답변 길이나 같은 계열 모델에 대한 선호가 점수에 미친 영향을 분리할 수 없습니다. 모델을 바꿀 때는 두 채점기의 판정이 갈린 문항을 따로 검토하세요.

## 비용

이 실험의 [Agent Builder 트레이스](../11-agent-traces/)에서는 `ai.prompt` 호출을 찾지 못해 `.workflows-step-executions*`에서 토큰을 셌습니다. 아래 SQL은 채점 단계만 조회합니다. 당시 index에서 커넥터 ID에 mapping이 없어 런타임 필드로 읽었습니다.

```json
POST _sql?format=txt
{"query":"SELECT workflowId, conn, COUNT(*) AS n, AVG(\"usage.inputTokens\") AS avg_in, AVG(\"usage.outputTokens\") AS avg_out FROM \".workflows-step-executions*\" WHERE spaceId = 'notes-96' AND stepType = 'ai.prompt' AND \"usage.inputTokens\" IS NOT NULL GROUP BY workflowId, conn",
 "runtime_mappings":{"conn":{"type":"keyword","script":"def o = params._source.output; if (o != null && o.metadata != null && o.metadata.usage != null && o.metadata.usage.connectorId != null) { emit(o.metadata.usage.connectorId.toString()) } else { emit('none') }"}}}
```

| 실행 단계 | 호출 수 | 입력 토큰 평균 | 출력 토큰 평균 |
| --- | ---: | ---: | ---: |
| 답변 생성(`ai.agent`) | 146 | 20,899 | 447 |
| 기준 답 재채점, Sonnet 5 | 216 | 1,038.3 | 210.2 |
| 기준 답 재채점, GPT-5.2 | 146 | 285.7 | 114.6 |
| 기준 답 재채점, Gemini 3.0 Flash | 146 | 263.5 | 643.4 |
| 근거 채점, Sonnet 5 | 291 | 1,496.8 | 208.1 |
| 근거 채점, GPT-5.2 | 144 | 507.3 | 136.9 |
| 근거 채점, Gemini 3.0 Flash | 144 | 488.3 | 822.4 |

[토큰 집계](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)에서 답변 생성 단계는 별도 항목에 146건으로 기록됐습니다. 위 SQL로는 이 수치를 확인할 수 없습니다. 별도 커넥터 집계의 답변 생성은 Haiku 148건과 Flash-Lite 36건으로 총 184건입니다. 개별 실행 ID를 대조할 수 없어 차이 38건의 원인은 확인하지 못했습니다. 답변을 생성할 때 함께 실행한 Sonnet 5 채점 184건은 재채점 표에서 제외했습니다.

Sonnet 5의 기준 답 재채점 216회와 근거 채점 291회의 평균 입력은 각각 1,038.3토큰과 1,496.8토큰입니다. 답변 생성 146회의 평균 입력 20,899토큰에 견주면 `(1,038.3 + 1,496.8) / 20,899 ≈ 12.1%`입니다. 호출 수가 다른 세 집단의 평균을 비교한 값입니다. 같은 질문 한 건에 청구된 비율이나 총비용 절감률로 읽을 수 없습니다. 토큰 수는 제공자마다 다른 토크나이저로 센 값이라 모델 사이에 직접 비교할 수 없고, 답변 생성 평균에는 Gemini 3.1 Flash-Lite 호출도 섞여 있습니다.

추론 예산은 모델별 입력과 출력 토큰에 해당 단가를 적용해 추정하세요. [EIS 문서](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)는 채팅 모델의 입력과 출력 토큰에 과금한다고 설명하며, 캐시 적용 입력의 별도 단가는 이 문서에서 찾지 못했습니다. 추정치는 Elastic Cloud Console의 Billing → Usage에서 `Inference` 항목과 대조합니다.

[Hosted 9.5 이상 실행 요금](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/monitor-workflows)도 확인하세요. 조직 내 Hosted 배포를 합쳐 월 첫 10,000회 워크플로 실행이 포함됩니다. 실패·취소·시간 초과도 세며 동시 실행 제한으로 건너뛴 실행은 제외합니다. 워크플로가 호출한 Agent Builder 실행은 별도로 집계합니다. 이 과금 방식은 Hosted의 FedRAMP 승인 서비스에 적용되지 않습니다. 실험 당시 조직 전체 사용량과 실제 청구액은 확인하지 않았습니다.

## 점수를 쌓고 하락에 알림 걸기

실행마다 `notes-96-eval-scores`에 점수 문서 하나를 저장했습니다. `correctness`는 답변 생성 직후 기준 답으로 채점한 통과율입니다. `citation_check`는 규칙 검사 통과율이고, `attribution`은 인용 원문과 핵심 사실을 함께 평가한 통과율입니다. 재채점 워크플로에서 채점 모델을 바꿔도 `correctness`는 처음 판정으로 계산합니다.

```yaml
  - name: save
    type: elasticsearch.index
    with:
      index: notes-96-eval-scores
      document:
        "@timestamp": "{{ execution.startedAt | date: '%Y-%m-%dT%H:%M:%S.%LZ' }}"
        run_id: "{{ inputs.run_id }}"
        correctness: "${{ steps.correctness.output.values[0][1] }}"
        citation_check: "${{ steps.correctness.output.values[0][2] }}"
        attribution: "${{ steps.attribution.output.values[0][1] }}"
```

위 예시는 저장 단계의 일부입니다. `@timestamp`는 점수 워크플로 시작 시각입니다. [전체 집계](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/eval-score.yaml)에서 `correctness`와 `citation_check`의 분모는 해당 실행의 구성·답변 모델별 결과 수 `n`입니다. 저장 단계는 첫 행만 읽습니다. `attribution`의 분모는 `judge_run_id`에 해당하는 판정 수 `m`이며 0건이면 점수가 `null`입니다. 점수 문서에는 두 분모 중 `n`만 남습니다. 재채점 모델만 바꿨는데 `correctness`까지 달라졌다면 먼저 같은 답변 실행을 집계했는지 확인하세요.

채점 모델을 비교할 때는 재채점 결과를 문항별로 조회하세요. 점수를 저장하기 전에 다음 세 항목을 확인합니다.

1. [실행 예시](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/run.console) 3단계는 과거 Sonnet 실행인 `jg-base-s1`, `jg-doc-s1`을 만들지 않습니다. 새로 GPT-5.2로 근거를 채점했다면 4단계와 [경보 시험](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/alert.console)의 `judge_run_id`를 각각 `base-1`에는 `gd-base-gpt`, `doc-1`에는 `gd-doc-gpt`로 바꾸세요. 새 점수는 과거 Sonnet 수치와 분리합니다.
2. [재채점 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml)의 `source_run_id`가 답의 `run_id`와 같고 `rubric`이 `grounded-v2`인지 확인하세요. 집계 query는 이 둘을 검사하지 않습니다. 각 문항의 실제 커넥터를 단계 기록과 대조하세요. 한 회차에서 35건은 예정한 커넥터로, 한 건은 다른 커넥터로 채점해도 판정이 같으면 집계 점수는 그대로입니다. 커넥터 기록이 빠지거나 섞인 회차는 모델 비교에서 제외하세요.
3. 실행마다 구성과 답변 모델이 한 조합인지 확인하세요. 답과 판정 양쪽에 `q01`부터 `q30`, `u01`부터 `u06`까지 한 번씩 있어야 합니다. 한 문항이 두 번 들어가고 다른 문항이 빠져도 합계는 36입니다. 빠진 ID와 중복 ID를 별도로 남기고 비교를 보류하세요.

이 ES\|QL 규칙은 1분마다 최근 이틀의 점수 중 가장 최신 한 건만 봅니다. 실행이나 구성별로 나누지 않습니다. `actions`가 비어 있어 외부 통지는 시험하지 않았습니다.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, judge_run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

base 점수(0.917, 1.0, 0.861)만 있을 때는 경보가 없었습니다. doc 점수(0.806, 1.0, 0.639)의 기록 시각은 2026년 12월 15일 00:31:28 UTC, 경보 시작은 00:31:40.516 UTC였습니다. 점수 시각은 집계 시작을 가리키므로 이 차이로 저장 후 경보까지 걸린 시간을 알 수 없습니다. base 점수를 다시 쓰자 경보가 복구 상태로 바뀌었습니다. 최신 점수가 바뀌었을 뿐 doc의 답을 수정한 기록은 없습니다.

doc의 점수만 추적한다면 최신 한 건을 고르기 전에 구성을 거르세요. [자체 구축 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap) 정확도와 근거 점수를 1분 간격으로 doc(0.8, 0.7), base(0.9, 0.8), doc(0.95, 0.9) 순서로 넣었습니다. 문서를 추가할 때마다 하락 조건에 걸린 행은 전체 최신 한 건을 보면 1→0→0건, 정렬 전에 `WHERE variant == "doc"`을 적용하면 1→1→0건이었습니다. 두 번째 시점에는 doc을 다시 평가하지 않았습니다. 이 시험은 ES|QL 조회만 실행했습니다. 실제로 적용하려면 점수 문서에 구성 이름이 있는지 먼저 확인하세요.

아래는 일일 예약 설정입니다. 실험에서는 예약 트리거를 뺀 복사본을 한 번 수동으로 실행했습니다. 답, 근거 채점, 점수 세 워크플로를 `workflow.execute`로 잇습니다. 부모 워크플로는 자식이 끝날 때까지 `waiting_for_child`로 기다렸고, 전체가 8분 13초 걸렸습니다(답 6분 9초, 근거 채점 1분 44초).

```yaml
triggers:
  - type: scheduled
    with:
      every: 1d
steps:
  - name: answer_and_judge
    type: workflow.execute
    with:
      workflow-id: notes-96-rag-eval
      inputs:
        run_id: "nightly-{{ execution.id }}"
        variant: nightly
  - name: grounded_judge
    type: workflow.execute
    with:
      workflow-id: notes-96-rejudge-grounded
      inputs:
        source_run_id: "nightly-{{ execution.id }}"
        judge_run_id: "nightly-g-{{ execution.id }}"
  - name: score
    type: workflow.execute
    with:
      workflow-id: notes-96-eval-score
      inputs:
        run_id: "nightly-{{ execution.id }}"
        judge_run_id: "nightly-g-{{ execution.id }}"
```

수동 실행에서 correctness는 0.861(31/36), attribution은 0.806(29/36)이었습니다. 약 1분 뒤 경보가 발생했습니다. 앞의 조건식에서 경보를 일으킨 항목은 0.9 미만인 correctness였습니다. attribution은 0.8을 웃돌았습니다.

같은 구성에서도 답변 생성과 채점을 함께 다시 실행하면 두 단계가 모두 달라질 수 있습니다. 고정한 답을 근거 원문과 함께 세 번 채점한 결과는 모두 31/36이었지만, 이것만으로 이번 하락이 전부 답변 생성 때문이라고 단정할 수 없습니다. [회차별 판정과 수동 실행 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)을 구분해 읽어야 합니다. 현재 예약 예시는 근거 채점 커넥터를 넘기지 않아 하위 워크플로의 기본 입력인 `OpenAI-GPT-5-2`를 요청합니다. 과거 수동 실행의 실제 커넥터를 이 설정으로 추정할 수 없습니다.

[경보 이후의 핵심 판단](#key-takeaway)

- 운영 기준은 별도 질문과 알려진 실패 사례로 검증하세요. 몇 번의 최저점보다 낮게 잡으면 실제 품질 하락을 놓칠 수 있습니다.
- 연속 하락으로 판단하는 방식은 운영 제안입니다. 같은 구성·채점 조건의 서로 다른 완료 실행 두 건을 골라 각각 기준 미만인지 확인하세요. 같은 점수를 다시 쓴 문서 두 건은 한 번으로 셉니다.
- 질문 수를 늘리면 한 문항의 비중은 줄어듭니다. 추가 호출과 토큰 사용량도 측정하세요.

이 배포에서는 비활성 워크플로를 수동 실행해도 `400 Workflow is disabled. Enable it to run it.`이 반환됐습니다. 수동 시험은 예약 트리거를 제거하고 활성화한 복사본에서 진행하세요. 일일 예약 실행은 이 실험에서 확인하지 않았습니다.

[점수 누락 시험](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades)에서는 합성 문서를 1분 간격의 시각으로 한 건씩 추가하며 매번 최신 한 건에 위 ES|QL 조건을 적용했습니다. 두 점수가 각각 0.9와 0.8이면 결과가 없었습니다. 정확도가 빠지고 근거 점수가 0.8인 경우에도 결과가 없었습니다. 하락 조건에 `OR correctness IS NULL OR attribution IS NULL`을 더하자 누락 건이 조회됐습니다. 자체 구축 Elasticsearch 9.6.0 Basic 두 회차에서 같았습니다. 이 경우에는 채점 기록을 점검하세요. 점수 문서 자체가 없으면 별도로 예정 회차와 대조해야 합니다. Kibana 규칙은 이 시험에서 실행하지 않았습니다.

같은 환경에서 채점 실행 ID만 바꿔 집계식을 두 번 더 확인했습니다. 합성 판정 다섯 건 중 네 건이 통과한 실행은 근거 점수가 0.8이었고, 일치하는 판정이 없는 ID는 건수 0과 `null`이 나왔습니다. 정확도를 0.9로 고정한 별도 문서에서는 두 경우 모두 기존 하락 조건에 걸리지 않았습니다.

점수 문서가 있어도 일부 답만 채점됐다면 평균이 오를 수 있습니다. [9.6.0 Trial에서 따로 실행한 집계](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades)에서 답 두 건의 점수를 1과 0으로 두고 두 번째 점수만 뺐습니다. 문서 두 건은 그대로였지만 [평균](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation)은 0.5에서 1로 올랐고 [값 수](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)는 2에서 1로 줄었습니다. 0을 복원하면 평균은 다시 0.5였습니다. 두 회차 모두 같았습니다. 위 워크플로는 `COUNT(*)`로 판정 행을 셉니다. 점수 필드가 빠진 문서와 판정 행 자체가 없는 경우를 구분하고, 실행별로 누락과 중복을 확인하세요.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**채점 모델을 바꾸기 전에 기존 모델과 후보 모델로 저장한 같은 답을 다시 채점하고, 문항별로 두 판정을 사람의 판정과 대조하세요.**

인용 원문을 함께 준 채점에서 사람과 GPT-5.2는 각각 36개 중 30개를 통과시켰습니다. GPT-5.2는 긴급 변경 등록 오류(q17)를 놓치고 사람이 통과시킨 사내 Wi-Fi 문항(u02)의 답을 탈락시켰습니다. 긴급 변경이 필수 검증 항목이라면 이 채점 모델에 단독으로 배포 판단을 맡기지 마세요.

배포 담당자는 답변 실행 ID와 문항 ID로 인용 원문, 채점 지시와 실제 커넥터를 확인하세요. 점수만 떨어졌다면 배포를 되돌리기 전에 위 대조부터 하세요. 기록이 빠지면 원인 판단을 보류합니다. 새 구성에서만 필수 절차 오류가 재현되면 총점이 회복돼도 배포를 멈추세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 평가 세트 | 사용자 말투의 질문, 답할 수 없는 질문 포함. 질문마다 기준 답, 근거 절, 필수 표현 |
| 결정론적 검사 | 인용 ID, 필수 표현과 거절 여부를 추가 모델 호출 없이 검사. 사실관계는 별도 확인 |
| 채점 기준 | 기준 답과 대조한 결과와 인용 원문까지 확인한 결과를 구분. 근거가 있는 설명도 기준 답에 없으면 감점될 수 있음 |
| 채점 모델 검증 | 직접 붙인 라벨과 대조, 같은 답 반복 채점, 다른 채점 모델과 비교 |
| 채점 모델 | 바꾸면 수동 라벨과 비교해 기준선을 다시 설정. `ai.prompt`의 `connector-id`와 단계 출력의 `metadata.usage.connectorId` 대조 |
| 구성 비교 | 같은 답을 다시 채점한 결과와 답을 다시 만든 결과를 구분. 36개에서 한 문제는 약 2.8%p |
| 비용 | 모델별 입력·출력·캐시와 단가, Hosted의 워크플로 및 Agent Builder 실행량 대조 |
| 회귀 경보 | 점수가 빠진 실행부터 확인. 같은 조건에서 반복 측정한 변동 폭과 알려진 오류로 경보 기준 검증 |
