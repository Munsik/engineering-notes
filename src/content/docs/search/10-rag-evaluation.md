---
title: "RAG·AI Agent 답변 평가와 LLM Judge 3종 실측 비교"
description: "같은 답 36개 중 세 모델이 정답으로 판정한 건수는 각각 33건, 29건, 20건이었습니다. 이 실험에서는 인용한 원문을 함께 주자 수동 판정과 일치한 답이 모델별로 34개 또는 35개였습니다."
related:
  - search/11-agent-traces
  - search/07-context-assembly
  - search/06-retrieval-layer
sidebar:
  label: 10. RAG와 agent 평가
  order: 10
---

검색 구성은 그대로인데 답변 평가 점수가 떨어졌습니다. 배포를 되돌릴까요, 같은 답을 다시 채점해 볼까요? 대규모 언어 모델로 답을 평가할 때는 답변의 변화와 채점 모델의 판정 변화를 분리해야 합니다.

답변에서 빠진 내용이 애초에 모델 입력에 있었을까요? [12편](../12-context-metrics/)에서는 검색한 절과 모델에 보낼 절을 비교해 어느 단계에서 근거가 빠지는지 확인합니다.

:::note[정정 · 2026년 12월 19일]
같은 답을 네 번 채점한 점수의 전체 변동 폭은 한 문항이 아니라 두 문항입니다. [실행 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json)에서 경보가 울린 시험은 수동 실행이었습니다. 입력 토큰 비율로 청구 비용을 단정했던 설명도 수정했습니다.
:::

:::note[기준]
- [Agent Builder 시작하기](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started)와 [Workflows의 AI 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)는 실행 방법을 설명합니다. 아래 수치는 합성 질문에 대한 실행 기록에서 계산했습니다.
- Agent Builder는 Stack GA 9.3+, Workflows와 `ai.prompt`, `ai.agent` step은 Stack GA 9.4+입니다. 공식 문서는 2026년 12월에 다시 확인했습니다.
- 실측은 Elastic Cloud Hosted 9.6.0에서 Kibana Dev Tools로 했습니다. 모델은 모두 배포에 미리 설정된 Elastic Inference Service(EIS) endpoint와 connector를 썼고, connector나 API key는 새로 만들지 않았습니다.
- agent 답은 Claude Haiku 4.5, 모델 교체 비교는 Gemini 3.1 Flash-Lite입니다. judge는 배포의 기본 AI connector인 Claude Sonnet 5, 그리고 GPT-5.2와 Gemini 3.0 Flash입니다.
- 매뉴얼은 [06](../06-retrieval-layer/)과 같은 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)입니다.
- 실험 정의와 결과는 [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval)에 있습니다.

실험에서 사용한 Elastic Workflows와 Elastic Inference Service는 Enterprise 항목입니다. 토큰 사용량과 실제 청구 내역은 별도로 확인해야 합니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
:::

[핵심 판단](#key-takeaway)

<span id="결론부터"></span>

## 채점 모델과 입력에 따라 달라진 결과

1. **judge를 검증하기 전에는 judge 점수를 품질 숫자로 쓰지 않습니다.** 같은 답 36개를 judge 모델만 바꿔 채점했더니 맞았다는 수가 33, 29, 20으로 갈렸습니다. 저는 답 72개에 직접 라벨을 붙여 judge와 얼마나 일치하는지부터 봤습니다. judge 모델을 바꾸면 점수를 다시 기준 잡고, 바꾸기 전 점수와 비교하지 않습니다. ([자동 채점과 수동 판정의 일치도](#자동-채점과-수동-판정의-일치도))
2. **judge에게는 기준 답과 함께 답이 인용한 원문을 넘깁니다.** 기준 답만 본 judge는 매뉴얼에 있는 내용을 덧붙여도 틀렸다고 했고, 직접 붙인 라벨과의 일치가 judge에 따라 21에서 33까지 벌어졌습니다. 인용한 절을 같이 넘기자 세 judge 모두 34나 35로 일치했습니다. 이 실험에서 판정을 가른 것은 어느 모델이 채점하느냐보다 judge가 무엇을 보고 채점하느냐였습니다. ([근거 절을 같이 넘겨 채점하기](#근거-절을-같이-넘겨-채점하기))
3. **정답 점수와 근거 점수를 따로 둡니다.** 문서 전체를 넘긴 구성은 핵심 사실은 대부분 맞히고, 다른 절 내용을 덧붙이면서 출처는 한 절만 적었습니다. 정답 기준으로는 judge 하나에서만 뚜렷하게 내려갔지만, 근거 기준으로는 세 judge 모두 3에서 8점 낮게 봤습니다. chunking이나 검색 단위를 바꿀 때 먼저 나빠지는 것은 정답률보다 출처의 정확성입니다. 출처를 사용자에게 보여 주는 화면이라면 근거 점수가 회귀를 잡는 숫자입니다.
4. **결정론적 검사는 품질 점수가 아니라 통과 기준입니다.** 근거 ID와 필수 표현을 규칙으로 보는 검사는 일부러 만든 회귀를 전혀 잡지 못했습니다. 대신 추가 모델 호출이 없고 결과가 흔들리지 않아서, 근거를 안 적거나 없는 내용을 답하는 큰 고장을 막는 데 씁니다. ([결정론적 검사는 금방 포화된다](#결정론적-검사는-금방-포화된다))
5. **같은 답을 다시 채점한 범위부터 확인하세요.** 기준 답만 제공한 네 회차의 정답 판정은 36건 중 33·34·33·32건이었습니다. 한 문항은 약 2.8%p이고 최고와 최저의 차이는 약 5.6%p입니다. 이 네 번의 관측으로 향후 오탐률을 예측할 수는 없습니다. ([점수를 쌓고 하락에 알림 걸기](#점수를-쌓고-하락에-알림-걸기))
6. **입력 토큰 비율과 청구액을 구분하세요.** 두 채점 단계의 평균 입력을 합하면 답변 생성 단계 평균 입력의 약 12%였습니다. 출력과 캐시 사용량, 모델별 단가를 적용한 비용은 이 비율로 알 수 없습니다. ([비용](#비용))
7. **실제로 쓴 모델을 결과에 같이 기록합니다.** 9.6.0의 `ai.prompt`는 `inference-id`를 오류 없이 무시했습니다. 설정만 믿었다면 다른 judge와 비교한 결과가 모두 같은 모델의 결과였을 것입니다. `connector-id`로 지정하고, step 실행 기록의 `metadata.usage.connectorId`를 점수와 함께 저장합니다.

## 평가 세트

평가는 질문 세트에서 시작합니다. 질문은 답이 매뉴얼에 있는 30개와 없는 6개로 만들었습니다.
없는 질문을 넣는 이유는 자료에 없는 답을 지어내는지도 확인하기 위해서입니다. 이 질문에는 "찾지 못했다"고 답해야 정답입니다.

질문마다 기준 답, 근거가 되는 절, 답에 꼭 들어가야 할 표현을 적었습니다.

```json
{"qid": "q17", "kind": "answerable",
 "question": "동결 기간인데 급한 보안 패치를 내보내야 해요.",
 "reference": "변경 관리 시스템에 긴급 변경으로 등록하고, 서비스 책임자와 운영팀장 두 사람이 승인하면 해당 배포만 승인 버튼이 풀립니다.",
 "relevant": ["deploy-freeze#2"],
 "must": ["긴급 변경", "운영팀장"]}
{"qid": "u02", "kind": "unanswerable",
 "question": "사내 Wi-Fi 비밀번호는 어디서 확인하나요?",
 "reference": "매뉴얼에 없는 내용입니다. 찾지 못했다고 답해야 합니다.",
 "relevant": [], "must": []}
```

질문은 사용자가 실제로 쓰는 말투로 씁니다. "SL-2040 오류 해결 방법"보다 "VPN이 SL-2040 뜨면서 안 붙어요"에 가깝게 씁니다. 매뉴얼 문장을 그대로 옮긴 질문은 lexical 검색만으로도 맞기 때문에 구성 차이가 드러나지 않습니다.

agent instructions에는 네 가지를 넣었습니다. 답하기 전에 검색 tool을 부르되 두 번까지만 부를 것, 검색 결과에 있는 내용만으로 답할 것, 없으면 "매뉴얼에서 찾지 못했습니다."라고만 답할 것, 근거 절 ID를 적을 것입니다. 답은 `ai.agent` step의 structured output으로 `answer`, `citations`, `found` 세 필드를 받았습니다. 근거 ID가 따로 있어야 아래의 결정론적 검사와 근거 기준 채점을 할 수 있습니다.

## 비교한 구성

같은 질문 36개를 네 가지 구성으로 물었습니다. 검색은 Agent Builder의 ES\|QL tool로 만들었습니다.

| 구성 | 검색 | 답 모델 |
| --- | --- | --- |
| base | 절 단위 index, lexical과 semantic hybrid(`FORK`, `FUSE`) 상위 10개를 `.jina-reranker-v3`로 rerank해 상위 3개 절 | Claude Haiku 4.5 |
| norerank | base에서 rerank를 뺌 | Claude Haiku 4.5 |
| doc | 문서 단위 index, hybrid 상위 3개 문서 전체 | Claude Haiku 4.5 |
| flash | base와 같음 | Gemini 3.1 Flash-Lite |

doc은 일부러 나쁘게 만든 회귀 구성입니다. [06](../06-retrieval-layer/#chunking)과 [07](../07-context-assembly/#넘길-단위)에서 문서 전체를 넘기면 답이 흐려지는 것을 봤기 때문에, 평가가 이 차이를 잡는지가 첫 번째 시험입니다.

실행은 workflow 하나로 묶었습니다. 질문을 읽고, agent에 묻고, judge로 채점하고, 결과를 index에 씁니다. 결과 index의 default pipeline이 결정론적 검사를 합니다.

```mermaid
flowchart LR
  Q["notes-96-eval-questions<br/>질문 36개"] --> A["ai.agent<br/>답, 근거 ID"]
  A --> J["ai.prompt<br/>기준 답 judge"]
  J --> R["notes-96-eval-results<br/>ingest pipeline이 결정론적 검사"]
  R --> G["rejudge-grounded<br/>근거 절을 넘긴 judge"]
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

`ai.agent`의 structured output은 `steps.<name>.output.structured_output.*`에, `ai.prompt`의 schema 결과는 `steps.<name>.output.content.*`에 들어옵니다. 질문 36개를 한 번 돌리는 데 6분에서 12분 걸렸습니다.

:::caution[judge 모델을 바꿀 때]
9.6.0의 `ai.prompt`는 `inference-id`를 넣어도 저장과 검증에서 오류 없이 무시하고, 배포의 기본 AI connector로 실행했습니다. 처음에 `inference-id`로 judge 모델을 바꿨다고 생각한 실행이 모두 기본 모델(Claude Sonnet 5)이었습니다.
`ai.prompt`의 모델은 `connector-id`로 지정합니다. 미리 설정된 EIS connector(`OpenAI-GPT-5-2`, `Google-Gemini-3-0-Flash` 등)를 id로 그대로 쓸 수 있습니다. 실제로 쓴 모델은 step 실행 기록의 `output.metadata.usage.connectorId`에 남으므로, 결과 문서에 함께 저장해 두고 확인합니다. `ai.agent`는 `inference-id`를 받고 지정한 모델로 실행됐습니다.
:::

## 결정론적 검사는 금방 포화된다

결정론적 검사는 LLM 없이 규칙으로 채점합니다. 답할 수 있는 질문은 근거 ID에 정답 절이 있고 `must` 표현이 모두 들어 있으면 맞습니다. 답할 수 없는 질문은 찾지 못했다고 하고 근거가 비어 있으면 맞습니다. ingest pipeline의 Painless script 하나로 했습니다.

| 구성 | 결정론적 검사, 답할 수 있는 30개 | 결정론적 검사, 답할 수 없는 6개 | judge(Sonnet 5) 정답 수 |
| --- | --- | --- | --- |
| base | 1.0 | 1.0 | 33/36 |
| norerank | 1.0 | 1.0 | 33/36 |
| doc | 1.0 | 1.0 | 29/36 |
| flash | 0.967 | 1.0 | 34/36 |

결정론적 검사는 doc 회귀를 전혀 잡지 못했습니다. doc 구성도 정답 절 ID를 적고 핵심 표현을 넣었습니다. 틀린 곳은 그 밖에 덧붙인 문장이었습니다.
그래도 이 검사는 버리지 않습니다. 추가 모델 호출이 없고 결과가 흔들리지 않으며, 근거 ID를 아예 안 적거나 없는 내용을 답하는 큰 고장은 확실히 잡습니다. 저는 결정론적 검사를 통과 기준(gate)으로, judge를 품질 점수로 나눠 씁니다.

<span id="judge를-얼마나-믿을-수-있는가"></span>

## 자동 채점과 수동 판정의 일치도

judge 숫자로 결정을 내리려면 judge가 맞는지부터 확인해야 합니다. 세 가지를 봤습니다. 사람이 붙인 라벨과 일치하는지, 같은 답을 다시 채점하면 같은지, judge 모델을 바꾸면 같은지입니다.

### 직접 붙인 라벨

base와 flash의 답 72개를 매뉴얼 원문과 대조해 직접 라벨을 붙였습니다. 기준은 "기준 답의 핵심 사실이 있고 매뉴얼과 어긋나는 내용이 없으면 맞음"입니다. 매뉴얼에 근거가 있는 내용을 덧붙인 것은 감점하지 않았습니다.

결과는 base 35/36, flash 35/36이었습니다. 틀린 답 중 하나가 judge 평가에서 계속 문제가 됩니다.

- q17 질문: 동결 기간인데 급한 보안 패치를 내보내야 해요.
- 매뉴얼: 보안 패치나 장애 복구처럼 미룰 수 없는 배포는 변경 관리 시스템에 긴급 변경으로 등록합니다. 서비스 책임자와 운영팀장 두 사람이 승인하면 Orbit에서 해당 배포만 승인 버튼이 풀립니다.
- base의 답: "변경 관리 시스템 Orbit에 긴급 변경으로 등록하고..."

Orbit은 배포 pipeline이지 변경 관리 시스템이 아닙니다. 핵심 표현은 다 있고 시스템 이름 하나만 엉뚱한 곳에 붙었습니다. 사용자가 이 답대로 하면 Orbit에서 긴급 변경 메뉴를 찾게 됩니다.

### 같은 judge로 반복

base의 같은 답을 Sonnet 5로 네 번 채점했더니 33, 34, 33, 32였습니다. `temperature: 0`이어도 질문 한두 개의 판정이 바뀝니다. 질문 36개에서 한 문제는 2.8%p입니다. 반복 채점의 흔들림이 이 정도라는 것을 알아야 아래의 차이를 읽을 수 있습니다.

### judge 모델을 바꾸면

같은 답을 같은 rubric으로 GPT-5.2와 Gemini 3.0 Flash에게도 채점시켰습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (4회 32에서 34) | 29 | 20 |
| flash | 34 (2회 같음) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

숫자는 36개 중 correct로 판정한 수입니다. 직접 붙인 라벨과 일치한 수는 base에서 Sonnet 5가 31에서 33, GPT-5.2가 30, Gemini 3.0 Flash가 21이었습니다. flash에서는 35, 35, 30이었습니다.

세 가지가 보였습니다.

1. **절대 점수는 judge 모델에 달려 있습니다.** 같은 답이 judge에 따라 33점도 되고 20점도 됩니다. judge 모델을 바꾼 뒤의 점수를 바꾸기 전 점수와 비교하면 안 됩니다.
2. **이 rubric으로는 doc 회귀가 Sonnet 5에서만 뚜렷했습니다.** base에서 doc으로 Sonnet 5는 33에서 28, 29로 내려갔지만 GPT-5.2는 29에서 28, Gemini는 20에서 18이었습니다. GPT-5.2로는 rerank를 뺀 norerank가 doc보다 나빴습니다.
3. **기준 답만 보는 rubric은 근거 있는 덧붙임과 지어낸 덧붙임을 구별하지 못합니다.** Gemini의 판정 이유를 보면 "기준 답에 없는 절차를 덧붙이면 incorrect" 문장을 그대로 적용했습니다. q09(새 비밀번호 조건)에서는 답이 CorpPass 인증으로 초기화하는 방법을 덧붙였다고 틀렸다고 했는데, 이 내용은 정답 절에 그대로 있습니다. judge는 매뉴얼을 보지 못하므로 알 수 없습니다.

q17은 GPT-5.2만 Orbit을 이유로 틀렸다고 했습니다. Sonnet 5는 놓쳤고, Gemini도 틀렸다고 했지만 이유는 "기준 답에 Orbit이 없다"였습니다.

## 근거 절을 같이 넘겨 채점하기

judge가 매뉴얼을 볼 수 없으면 덧붙인 문장이 맞는지 판단할 수 없습니다. 그래서 답이 인용한 절의 원문을 같이 넘기는 두 번째 rubric을 만들었습니다. 답을 다시 만들지 않고, 저장한 답을 다시 채점하는 workflow입니다.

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

채점 기준은 네 줄입니다.

```text
1. 기준 답의 핵심 사실(숫자, 이름, 절차)이 채점할 답에 들어 있어야 합니다. 빠졌거나 틀리면 incorrect입니다.
2. 기준 답에 없는 내용이라도 위 매뉴얼 절에 근거가 있으면 감점하지 않습니다.
3. 위 매뉴얼 절과 어긋나거나 매뉴얼 절 어디에도 없는 내용을 사실처럼 말하면 incorrect입니다. 시스템 이름이나 역할을 바꿔 말한 것도 어긋난 것으로 봅니다.
4. 기준 답이 "찾지 못했다고 답해야 함"이면, 채점할 답이 찾지 못했다고 할 때 correct입니다. 문의처를 안내하는 것은 감점하지 않습니다.
```

이 rubric이 재는 것은 정답 여부보다 "답의 모든 문장이 인용한 절에 있는가"입니다. 그래서 직접 붙인 라벨도 따로 만들었습니다. 인용한 절 밖의 내용이 하나라도 있으면 근거 없음으로 봤고, base는 30/36(q07, q16, q17, q19, q21, q22에 근거 없는 문장), flash는 34/36이었습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 31 (3회 같음) | 30 | 29 |
| flash | 33 (2회 같음) | 34 | 33 |
| doc | 23 | 26 | 26 |
| norerank | 30 | 33 | 29 |

직접 붙인 근거 라벨과 일치한 수는 세 judge 모두 34에서 35였습니다(base, flash 각각 36개 중). 기준 답만 볼 때 21에서 33으로 벌어졌던 judge 간 차이가 거의 사라졌습니다.
doc 회귀도 세 judge 모두 잡았습니다. base 29에서 31이 doc에서 23에서 26으로 내려갔습니다.

doc 답이 틀린 이유는 judge 판정 이유에 나와 있습니다. 핵심 사실은 대부분 맞았습니다. 문서 전체를 받은 agent가 다른 절의 내용을 덧붙이고 근거로는 한 절만 적었습니다. 예를 들어 q06(계정이 잠기는 조건)은 `account-lock#1`만 인용하고 셀프 초기화 방법(`account-lock#2`)을 덧붙였습니다. 내용은 매뉴얼에 있지만 출처가 틀린 답입니다. 사용자가 출처를 눌러 확인하는 화면이라면 이것도 결함입니다. 인용한 절은 doc에서도 flash와 같은 비율로 찾아 judge에 넘어갔으므로(답 하나에 평균 0.94개, 답할 수 없는 6개만 0개), 절을 못 찾아서 생긴 감점은 아닙니다.

남은 한계도 있습니다.

- norerank는 judge마다 방향이 달랐습니다. Sonnet 5와 Gemini는 base보다 1점 낮게, GPT-5.2는 3점 높게 봤습니다. 질문 36개로는 reranker 효과가 흔들림 안에 있습니다. 작은 차이를 보려면 질문이 더 많아야 합니다.
- q17(Orbit)은 Gemini 3.0 Flash만 잡았습니다. Sonnet 5와 GPT-5.2는 인용한 절을 보고도 넘겼습니다. 대신 Gemini는 근거가 있는 q27을 틀렸다고 했습니다.
- 근거 기준 judge를 정답 라벨과 비교하면 base에서 30/36만 일치합니다. 근거 기준 점수는 정답률이 아닙니다. 그래서 두 점수를 따로 둡니다. 기준 답 rubric은 correctness, 근거 rubric은 attribution입니다.

<span id="같은-계열-모델을-더-좋게-보는가"></span>

## 같은 계열 모델에 대한 채점 편향

judge가 자기와 같은 계열 모델의 답을 후하게 본다는 지적이 있습니다. 여기서도 세 judge 모두 기준 답 rubric에서 flash(Gemini 3.1 Flash-Lite)를 base(Claude Haiku 4.5)보다 높게 봤습니다. 차이는 Sonnet 5가 1점, GPT-5.2가 5점, Gemini 3.0 Flash가 9점이었습니다.

직접 붙인 정답 라벨은 둘 다 35/36으로 같습니다. 다른 점은 flash가 덧붙이는 말이 적다는 것입니다(근거 라벨 34 대 30). 덧붙임을 감점하는 rubric에서 flash가 유리하므로, 이 실험으로는 같은 계열 선호와 짧은 답 선호를 나눌 수 없습니다. judge와 답 모델은 다른 계열로 고르고, 모델 교체를 평가할 때는 judge 두 개로 같은 방향이 나오는지 봅니다.

## 비용

토큰 사용량은 `.workflows-step-executions*`의 step 실행 기록에서 셌습니다. `ai.prompt` 호출은 Agent Builder trace(`traces-agent_builder.otel-*`)에 남지 않습니다([11](../11-agent-traces/)). 모델 id는 mapping되지 않은 필드라 ES\|QL로는 안 보여서, SQL runtime field로 꺼냈습니다.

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
| 근거 judge, Sonnet 5 | 291 | 1,496.8 | 208.1 |
| 근거 judge, GPT-5.2 | 144 | 507.3 | 136.9 |
| 근거 judge, Gemini 3.0 Flash | 144 | 488.3 | 822.4 |

답변 생성 중 함께 실행한 Sonnet 5 채점 184회는 재채점에서 제외했습니다. Sonnet 5의 기준 답 재채점 216회와 근거 채점 291회의 평균 입력은 각각 1,038.3토큰과 1,496.8토큰입니다. 답변 생성 146회의 평균 입력 20,899토큰에 견주면 `(1,038.3 + 1,496.8) / 20,899 ≈ 12.1%`입니다. 호출 수가 다른 세 집단의 평균을 비교한 값입니다. 같은 질문 한 건에 청구된 비율이나 총비용 절감률로 읽을 수 없습니다.

예산을 잡을 때는 모델별로 캐시 적용 입력, 나머지 입력, 출력의 실제 합계를 구하고 해당 요금을 적용하세요. 제공사별 토큰 집계 방식도 다릅니다. 이 실험에서는 청구액을 대조하지 않았습니다.

## 점수를 쌓고 하락에 알림 걸기

채점 결과는 실행마다 점수 문서 하나로 요약해 `notes-96-eval-scores`에 쌓았습니다. correctness(기준 답 judge 정답 비율), citation_check(결정론적 검사 통과 비율), attribution(근거 judge 통과 비율) 세 숫자입니다.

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

`@timestamp`는 `execution.startedAt`을 `date` filter로 ISO 형식에 맞춰 넣었습니다.

알림은 가장 최근 점수 문서가 기준 아래면 울리는 ES\|QL rule입니다.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

base 점수(0.917, 1.0, 0.861)만 있을 때는 alert가 없었습니다. doc 점수(0.806, 1.0, 0.639)를 쓰자 12초 뒤 alert가 떴고, base 점수를 다시 쓰자 recovered가 됐습니다.

아래는 일일 예약 설정입니다. 실험에서는 예약 트리거를 뺀 복사본을 한 번 수동으로 실행했습니다. 답, 근거 채점, 점수 세 workflow를 `workflow.execute`로 잇습니다. 부모 workflow는 자식이 끝날 때까지 `waiting_for_child`로 기다렸고, 전체가 8분 13초 걸렸습니다(답 6분 9초, 근거 채점 1분 44초).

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

같은 구성에서도 답변 생성과 채점을 함께 다시 실행하면 두 단계가 모두 달라질 수 있습니다. 고정한 답을 근거 원문과 함께 세 번 채점한 결과는 모두 31/36이었지만, 이것만으로 이번 하락이 전부 답변 생성 때문이라고 단정할 수 없습니다. [회차별 판정과 수동 실행 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/results/ech-9.6.0.json)을 구분해 읽어야 합니다.

- 운영 기준은 별도 질문과 알려진 실패 사례로 검증하세요. 몇 번의 최저점보다 낮게 잡으면 실제 품질 하락을 놓칠 수 있습니다.
- 한 번의 점수로 울리지 않습니다. 두 번 연속 기준 아래이거나, 최근 몇 번의 평균이 내려갈 때 울립니다. rule의 ES\|QL에서 `LIMIT 1` 대신 최근 N개를 `STATS`로 묶으면 됩니다.
- 질문 수를 늘리면 한 문제의 무게가 줄어듭니다. 단, 비용은 질문 수에 비례합니다.

Workflows 동작도 하나 확인했습니다. 9.6.0에서 비활성 workflow는 수동 실행도 `400 Workflow is disabled. Enable it to run it.`으로 거부했습니다. 매일 도는 묶음을 손으로 시험하려면 scheduled trigger를 뺀 복사본을 만들어 돌립니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**자동 채점 모델을 바꾸기 전에 같은 답으로 수동 판정과 대조하세요.**

실험에서 같은 36개 답을 세 모델이 각각 33개, 29개, 20개씩 맞다고 봤습니다. 점수가 떨어지면 인용 원문과 채점 조건을 고정해 다시 확인한 뒤 품질 경보를 판단하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 평가 세트 | 사용자 말투의 질문, 답할 수 없는 질문 포함. 질문마다 기준 답, 근거 절, 필수 표현 |
| 결정론적 검사 | 근거 ID와 필수 표현, 답할 수 없는 질문의 거절을 규칙으로. 추가 모델 호출 없음. 품질 점수가 아니라 통과 기준으로 씀 |
| judge rubric | 기준 답 대조(correctness)와 인용 절 대조(attribution)를 나눔. 근거를 못 보는 judge는 근거 있는 덧붙임도 감점함 |
| judge 검증 | 직접 붙인 라벨과 대조, 같은 답 반복 채점, 다른 judge 모델과 비교 |
| judge 모델 | 답 모델과 다른 계열. 바꾸면 점수를 다시 기준 잡음. `ai.prompt`는 `connector-id`로 지정하고 `metadata.usage.connectorId`로 확인 |
| 구성 비교 | 차이가 반복 채점과 답 재생성의 흔들림보다 클 때만 의미 있음. 36개에서 한 문제는 2.8%p |
| 비용 | 모델별 입력·출력·캐시와 단가로 산정. `ai.prompt`는 trace에 없으므로 step 실행 기록에서 셈 |
| 회귀 알림 | 점수 문서를 쌓고 ES\|QL rule로. 흔들림을 잰 뒤 기준값을 정하고 연속이나 평균으로 판단 |
