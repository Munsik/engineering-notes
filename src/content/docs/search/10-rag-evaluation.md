---
title: "RAG·AI Agent 답변 평가와 LLM Judge 3종 실측 비교"
description: "세 채점 모델은 같은 답 36개 중 33개, 29개, 20개를 정답으로 봤습니다. 인용 원문을 본 채점 결과가 수동 판정과 얼마나 일치하는지 정답과 인용 근거로 나눠 확인합니다."
related:
  - search/11-agent-traces
  - search/07-context-assembly
  - search/06-retrieval-layer
sidebar:
  label: 10. RAG와 agent 평가
  order: 10
---

사내 IT 매뉴얼로 답하는 에이전트의 평가 점수가 떨어졌습니다. 검색 설정은 그대로입니다. 배포를 되돌릴까요, 저장한 답을 다시 채점할까요? 먼저 한 가지를 예상해 보세요. 자동 채점 모델 두 개가 각각 36건 중 35건에서 사람과 같은 판정을 내렸다면, 두 모델은 같은 오류를 놓쳤을까요?

답변에서 빠진 내용이 애초에 모델 입력에 있었을까요? [12편](../12-context-metrics/)에서는 검색한 절과 모델에 보낼 절을 비교해 어느 단계에서 근거가 빠지는지 확인합니다.

:::note[정정 · 2026년 12월 20일]
[실행 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)을 다시 계산했습니다. 원문을 제공할 때 채점 지시와 비교 대상인 수동 라벨도 바뀌었습니다. 일치 건수의 차이를 원문 제공의 효과로 해석한 부분을 고쳤습니다. 기준 답으로 네 번 채점한 점수의 범위는 두 문항이었고 경보 시험은 수동 실행이었습니다.
:::

:::note[기준]
- [Agent Builder 시작하기](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/get-started)와 [Workflows의 AI 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)는 실행 방법을 설명합니다. 아래 수치는 합성 질문에 대한 실행 기록에서 계산했습니다.
- Elastic Stack에서 Agent Builder는 9.3부터, [Workflows 단계](https://www.elastic.co/docs/explore-analyze/workflows/steps)는 9.4부터 정식 지원합니다. 측정 기간은 2026년 12월 14~15일(UTC)입니다. 자체 구축과 Serverless의 커넥터 구성은 확인하지 않았습니다.
- 실측은 Elastic Cloud Hosted 9.6.0에서 Kibana Dev Tools로 했습니다. 모델은 모두 배포에 미리 설정된 Elastic Inference Service(EIS) endpoint와 connector를 썼고, connector나 API key는 새로 만들지 않았습니다.
- agent 답은 Claude Haiku 4.5, 모델 교체 비교는 Gemini 3.1 Flash-Lite입니다. judge는 배포의 기본 AI connector인 Claude Sonnet 5, 그리고 GPT-5.2와 Gemini 3.0 Flash입니다.
- 매뉴얼은 [06](../06-retrieval-layer/)과 같은 가상의 사내 IT 운영 매뉴얼 18개 문서(65개 절)입니다.
- [실험 자료](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval)에는 합성 질문 36개, 실행 설정, 집계와 일부 문항별 판정이 남아 있습니다. 과거 답변 전문과 모든 채점 사유는 남아 있지 않아, 당시 답을 독립적으로 다시 채점하거나 모든 회차의 문항별 변화를 복원할 수는 없습니다.

자체 구축과 Hosted에서 [Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting)는 Enterprise가 필요합니다. [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)를 통한 자체 구축 EIS 연결은 Enterprise 또는 무료 체험으로 가능합니다. Hosted Enterprise에서는 EIS가 자동 설정됩니다. [EIS 사용량](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis)과 실제 청구 내역은 별도로 확인해야 합니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-22)
:::

[핵심 판단](#key-takeaway)

<span id="결론부터"></span>

## 같은 일치율에서 놓친 오류 찾기

기본 구성(base)의 답 36개에서 사람은 인용한 절로 뒷받침할 수 없는 답을 6개로 봤습니다. [문항별 오답 목록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)에서 인용 원문을 본 두 채점 모델의 판정을 그 수동 라벨과 대조했습니다.

| 채점 모델 | 사람이 지적한 6건 중 적발 | 나머지 30건 중 잘못 탈락시킨 답 | 일치 |
| --- | --- | --- | --- |
| Sonnet 5 | 5건, 긴급 변경을 등록할 시스템을 잘못 안내한 q17을 놓침 | 없음 | 35/36 |
| Gemini 3.0 Flash | 6건 모두 | q27 한 건 | 35/36 |

긴급 변경 절차가 중요한 팀이라면 q17을 놓치는 채점 모델만으로 배포를 승인하기 어렵습니다. 반면 q27 같은 오탐은 검토할 일을 늘립니다. 같은 일치율에서도 **놓친 오류와 잘못 막은 답을 따로 기록**하세요.

## 채점 모델과 입력에 따라 달라진 결과

1. **자동 채점 결과를 쓰기 전에 직접 판정한 답과 대조하세요.** 같은 답 36개에서 채점 모델(judge)에 따라 정답으로 본 수가 33개, 29개, 20개로 갈렸습니다. 두 구성에서 나온 답 72개에 수동으로 라벨을 붙여 비교했습니다. 채점 모델을 교체하면 새 기준선을 잡으세요. ([자동 채점과 수동 판정의 일치도](#자동-채점과-수동-판정의-일치도))
2. **먼저 어떤 판단에 동의했는지 확인하세요.** 인용 원문을 본 세 모델의 판정을 그대로 두고 비교 기준만 바꿨습니다. 기본 구성의 답 36개에서 인용 근거에 대한 수동 판정과는 34~35건, 정답 여부에 대한 수동 판정과는 29~30건이 일치했습니다. ([근거 절을 같이 넘겨 채점하기](#근거-절을-같이-넘겨-채점하기))
3. **정답과 인용 근거를 따로 평가하세요.** 문서 전체를 넘긴 구성에서는 답변에 다른 절의 설명을 덧붙이면서 출처로 한 절만 적은 사례가 있었습니다. 기본 구성보다 근거 기준을 통과한 답이 모델별로 8개, 4개, 3개 줄었습니다. 검색 단위를 바꿀 때는 사용자가 인용한 절에서 실제로 답을 확인할 수 있는지도 살펴보세요.
4. **규칙으로 확인한 항목만 통과로 보세요.** 근거 ID와 필수 표현이 있어도 시스템 이름을 잘못 붙인 q17은 통과했습니다. ([결정론적 검사는 금방 포화된다](#결정론적-검사는-금방-포화된다))
5. **같은 답을 다시 채점한 범위부터 확인하세요.** 기준 답만 제공한 네 회차의 정답 판정은 36건 중 33·34·33·32건이었습니다. 한 문항은 약 2.8%p이고 최고와 최저의 차이는 약 5.6%p입니다. 이 네 번의 관측으로 향후 오탐률을 예측할 수는 없습니다. ([점수를 쌓고 하락에 알림 걸기](#점수를-쌓고-하락에-알림-걸기))
6. **입력 토큰 비율과 청구액을 구분하세요.** 두 채점 단계의 평균 입력을 합하면 답변 생성 단계 평균 입력의 약 12%였습니다. 출력과 캐시 사용량, 모델별 단가를 적용한 비용은 이 비율로 알 수 없습니다. ([비용](#비용))
7. **요청한 커넥터와 실제 실행 기록을 대조하세요.** 이 실험에서는 `ai.prompt`에 `inference-id`만 바꿔 넣은 실행이 모두 같은 기본 커넥터를 사용했습니다. 재채점 결과에 실행 단계가 반환한 커넥터 ID를 남기세요.

## 평가 세트

평가는 질문 세트에서 시작합니다. 질문은 답이 매뉴얼에 있는 30개와 없는 6개로 만들었습니다.
없는 질문을 넣는 이유는 자료에 없는 답을 지어내는지도 확인하기 위해서입니다. 이 질문에는 "찾지 못했다"고 답해야 정답입니다.

질문마다 기준 답, 근거가 되는 절, 답에 꼭 들어가야 할 표현을 적었습니다.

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

agent instructions에는 네 가지를 넣었습니다. 답하기 전에 검색 tool을 부르되 두 번까지만 부를 것, 검색 결과에 있는 내용만으로 답할 것, 없으면 "매뉴얼에서 찾지 못했습니다."라고만 답할 것, 근거 절 ID를 적을 것입니다. 답은 `ai.agent` step의 structured output으로 `answer`, `citations`, `found` 세 필드를 받았습니다. 근거 ID가 따로 있어야 아래의 결정론적 검사와 근거 기준 채점을 할 수 있습니다.

## 비교한 구성

같은 질문 36개를 네 가지 구성으로 물었습니다. 검색은 Agent Builder의 ES\|QL tool로 만들었습니다.

| 구성 | 검색 | 답 모델 |
| --- | --- | --- |
| base | 절 단위 index, lexical과 semantic hybrid(`FORK`, `FUSE`) 상위 10개를 `.jina-reranker-v3`로 rerank해 상위 3개 절 | Claude Haiku 4.5 |
| norerank | base에서 rerank를 뺌 | Claude Haiku 4.5 |
| doc | 문서 단위 index, hybrid 상위 3개 문서 전체 | Claude Haiku 4.5 |
| flash | base와 같음 | Gemini 3.1 Flash-Lite |

[06편](../06-retrieval-layer/#chunking)과 [07편](../07-context-assembly/#넘길-단위)을 바탕으로 문서 전체를 주면 인용이 부정확해질 수 있다고 보고 doc을 비교에 넣었습니다. base에서 doc으로 바꾸면 검색 단위와 재정렬 여부가 함께 달라집니다. 재정렬 없이 절과 문서를 비교하려면 norerank와 doc을 보세요.

첫 워크플로에서 답변 생성과 기준 답 채점을 묶었습니다. 질문을 읽고, agent에 묻고, judge로 채점하고, 결과를 index에 씁니다. 결과 index의 default pipeline이 결정론적 검사를 합니다.

```mermaid
flowchart TD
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

`ai.agent`의 structured output은 `steps.<name>.output.structured_output.*`에, `ai.prompt`의 schema 결과는 `steps.<name>.output.content.*`에 들어옵니다. `run.console` 주석에는 36개 질문을 한 번 처리하는 데 6~12분이 걸렸다고 적혀 있습니다. 회차별 시작·종료 시각이 없어 이 범위를 다시 산출할 수는 없습니다.

:::caution[judge 모델을 바꿀 때]
[AI 단계의 모델 설정](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)에서 `ai.prompt`는 단계 최상위에 `connector-id`를 받습니다. `ai.agent`에는 `inference-id`로 추론 엔드포인트를 지정할 수도 있습니다. 9.6.0 실험에서 `ai.prompt`에 `inference-id`만 지정한 실행은 모두 기본 커넥터인 Claude Sonnet 5로 채점됐습니다. 다른 환경에서는 AI Prompt 단계의 모델 배정이나 기본 커넥터가 다를 수 있습니다. 공식 문서에서 Generative AI 커넥터는 사용 중단 예정으로 표시됩니다. `ai.agent`에서는 `connector-id`와 `inference-id` 중 하나만 지정하세요. 공식 문서는 신규 `ai.agent` 단계에 `inference-id`를 권장합니다.
기존 [재채점 워크플로](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval)는 요청한 커넥터를 `judge_model`에 저장했습니다. 이번 수정부터는 요청값을 `requested_connector_id`에, 실행 단계의 `output.metadata.usage.connectorId`를 `judge_model`에 저장합니다. 이전 결과는 별도로 보관한 단계 기록과 대조해야 합니다. 커넥터 ID만으로 모델의 세부 버전까지 확인할 수는 없습니다.
:::

## 결정론적 검사는 금방 포화된다

[수집 파이프라인의 Painless 스크립트](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/build.py)는 답에 `찾지 못했`이 들어가거나 `found`가 `false`이면 거절로 봅니다. 답할 수 없는 질문은 거절하면서 인용이 비어 있어야 통과합니다. 답이 있는 질문은 거절하지 않고, `relevant` 중 한 절 이상을 인용하고, `must`의 각 항목을 만족해야 합니다. 항목 안의 `|`로 나눈 표현은 하나만 있으면 됩니다.

| 구성 | 결정론적 검사, 답할 수 있는 30개 | 결정론적 검사, 답할 수 없는 6개 | judge(Sonnet 5) 정답 수 |
| --- | --- | --- | --- |
| base | 1.0 | 1.0 | 33/36 |
| norerank | 1.0 | 1.0 | 33/36 |
| doc | 1.0 | 1.0 | 29/36 |
| flash | 0.967 | 1.0 | 34/36 |

base와 doc은 모두 규칙 검사에서 36건이 통과했습니다. 인용한 절이 덧붙인 문장까지 뒷받침하는지는 검사하지 않습니다.
예를 들어 자료에 없는 질문에 임의의 답을 적어도 `found: false`이고 인용이 비어 있으면 규칙상 통과합니다. 코드에서 도출한 반례입니다. 모델을 추가로 호출하지 않는 이 검사는 누락을 찾는 데 쓰고, 거절 문구와 본문이 모순되는지는 따로 확인하세요.

<span id="judge를-얼마나-믿을-수-있는가"></span>

## 자동 채점과 수동 판정의 일치도

judge 숫자로 결정을 내리려면 judge가 맞는지부터 확인해야 합니다. 세 가지를 봤습니다. 사람이 붙인 라벨과 일치하는지, 같은 답을 다시 채점하면 같은지, judge 모델을 바꾸면 같은지입니다.

### 직접 붙인 라벨

base와 flash의 답 72개를 매뉴얼 원문과 대조해 직접 라벨을 붙였습니다. 기준은 "기준 답의 핵심 사실이 있고 매뉴얼과 어긋나는 내용이 없으면 맞음"입니다. 매뉴얼에 근거가 있는 내용을 덧붙인 것은 감점하지 않았습니다.

수동 판정에서 base와 flash는 각각 36개 중 35개를 맞혔습니다. 문항 ID로 짝을 지어 보니 두 구성 모두 맞힌 질문은 34개였습니다. base에서 틀린 긴급 변경 절차(q17)는 flash에서 맞혔지만, base에서 맞힌 계정 잠금 질문(q07)은 flash에서 틀렸습니다. 두 질문 모두에 정확히 답해야 배포할 수 있다면 어느 쪽도 통과하지 못합니다.

- q17 질문: 동결 기간인데 급한 보안 패치를 내보내야 해요.
- 매뉴얼: 보안 패치나 장애 복구처럼 미룰 수 없는 배포는 변경 관리 시스템에 긴급 변경으로 등록합니다. 서비스 책임자와 운영팀장 두 사람이 승인하면 Orbit에서 해당 배포만 승인 버튼이 풀립니다.
- base 답의 요지(보관한 요약 기준)에는 변경 관리 시스템의 이름이 Orbit이라고 나옵니다.

Orbit은 배포 pipeline이지 변경 관리 시스템이 아닙니다. 핵심 표현은 다 있고 시스템 이름 하나만 엉뚱한 곳에 붙었습니다. 사용자가 이 답대로 하면 Orbit에서 긴급 변경 메뉴를 찾게 됩니다.

### 같은 judge로 반복

[같은 답을 네 번 채점한 결과](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)는 36개 중 33, 34, 33, 32개였습니다. `temperature: 0`에서도 최댓값과 최솟값의 차이는 2/36, 약 5.6%p였습니다. 서로 다른 문항에서 판정이 반대 방향으로 바뀌면 합계가 같을 수도 있습니다. 합계의 차이만으로 판정이 바뀐 문항 수를 알 수 없습니다.

### judge 모델을 바꾸면

같은 답을 같은 rubric으로 GPT-5.2와 Gemini 3.0 Flash에게도 채점시켰습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 33 (4회 32에서 34) | 29 | 20 |
| flash | 34 (2회 같음) | 34 | 29 |
| doc | 29, 28 | 28 | 18 |
| norerank | 33, 32 | 26 | 19 |

표는 36개 중 정답으로 판정한 수입니다. [당시 수동 판정과의 일치 건수](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)는 base에서 Sonnet 5가 31~33건, GPT-5.2가 30건, Gemini 3.0 Flash가 21건이었습니다. flash에서는 각각 35건, 35건, 30건이었습니다. GPT-5.2와 Gemini는 보관한 문항 ID로 다시 계산했습니다. Sonnet 5는 기준 답만 준 네 회차의 문항별 판정이 모두 남아 있지 않아 요약값을 인용했습니다.

세 가지가 보였습니다.

1. **절대 점수는 judge 모델에 달려 있습니다.** 같은 답이 judge에 따라 33점도 되고 20점도 됩니다. judge 모델을 바꾼 뒤의 점수를 바꾸기 전 점수와 비교하면 안 됩니다.
2. **기준 답 채점에서 base와 doc의 차이가 가장 컸던 모델은 Sonnet 5였습니다.** base 32~34건, doc 28~29건이었습니다. GPT-5.2는 29건에서 28건, Gemini는 20건에서 18건으로 줄었습니다. GPT-5.2의 경우 재정렬을 뺀 norerank가 doc보다 낮았습니다.
3. **기준 답만 보는 rubric은 근거 있는 덧붙임과 지어낸 덧붙임을 구별하지 못합니다.** Gemini의 판정 이유를 보면 "기준 답에 없는 절차를 덧붙이면 incorrect" 문장을 그대로 적용했습니다. q09(새 비밀번호 조건)에서는 답이 CorpPass 인증으로 초기화하는 방법을 덧붙였다고 틀렸다고 했는데, 이 내용은 정답 절에 그대로 있습니다. judge는 매뉴얼을 보지 못하므로 알 수 없습니다.

q17에 관한 [기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)의 `notable_answers`에는 모든 채점 모델이 통과시켰다고 적혀 있습니다. 하지만 기준 답만 준 `rejudge_incorrect_sets`에서 GPT-5.2와 Gemini의 오답 목록에 모두 q17이 있습니다. 여기서는 문항 ID를 따랐습니다. 두 모델이 같은 이유로 오답 처리했는지 확인하려면 당시 판정 사유 전문이 필요합니다.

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

이 채점 기준은 정답에 필요한 사실이 있는지와 모든 주장을 인용한 절이 뒷받침하는지 함께 봅니다. 그래서 직접 붙인 라벨도 따로 만들었습니다. 인용한 절 밖의 내용이 하나라도 있으면 근거 없음으로 봤고, base는 30/36(q07, q16, q17, q19, q21, q22에 근거 없는 문장), flash는 34/36이었습니다.

| 구성 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base | 31 (3회 같음) | 30 | 29 |
| flash | 33 (2회 같음) | 34 | 33 |
| doc | 23 | 26 | 26 |
| norerank | 30 | 33 | 29 |

위 표는 **통과한 답의 수**입니다. 아래 표는 같은 판정을 두 종류의 수동 라벨과 대조해 **판정이 일치한 수**를 셉니다. [문항별 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)의 `grounded_incorrect_sets`와 `hand_labels`를 비교했습니다. 양쪽 중 한쪽만 틀렸다고 본 문항을 36개에서 뺍니다. 예를 들어 base에서 Sonnet 5와 수동 근거 판정은 q17 하나만 달라 35건이 일치했습니다.

| 구성과 수동 비교 기준 | Sonnet 5 | GPT-5.2 | Gemini 3.0 Flash |
| --- | --- | --- | --- |
| base · 정답 | 30 | 29 | 30 |
| base · 인용 근거 | 35 | 34 | 35 |
| flash · 정답 | 34 | 35 | 34 |
| flash · 인용 근거 | 35 | 34 | 35 |

반대로 **수동 정답 라벨을 고정**하고 질문별로 두 채점 방식을 짝지어 보면 어떨까요? base에서 기준 답만 제공했을 때와 인용 원문도 제공했을 때의 일치 건수는 GPT-5.2가 30건에서 29건으로, Gemini가 21건에서 30건으로 바뀌었습니다. flash에서는 각각 35건에서 35건, 30건에서 34건이었습니다. 원문 제공 자체의 효과를 재려면 같은 답과 채점 지시, 수동 라벨을 고정하고 원문 제공 여부만 바꿔야 합니다.

인용 원문을 함께 본 세 모델은 base에서 doc으로 바꾸면 각각 8건, 4건, 3건 적게 통과시켰습니다. 재정렬을 양쪽에서 뺀 norerank와 doc을 비교하면 각각 7건, 7건, 3건 줄었습니다. doc에는 독립적인 수동 라벨이 없어 실제 오류가 그만큼 늘었는지는 확인할 수 없습니다.

보관한 판정 요약의 q06(계정이 잠기는 조건)은 `account-lock#1`만 인용하고 셀프 초기화 방법(`account-lock#2`)을 덧붙인 사례입니다. 독자는 인용한 절에서 초기화 방법을 확인할 수 없습니다. doc과 flash에서 찾은 절은 답 하나에 평균 0.94개였고 0개인 경우는 답할 수 없는 6개뿐이었습니다. 이 집계로 개별 답의 인용이 모두 전달됐는지 확인할 수는 없습니다.

남은 한계도 있습니다.

- reranker를 뺐을 때 근거 기준 통과 건수는 Sonnet 5가 31에서 30으로 줄고 GPT-5.2는 30에서 33으로 늘었습니다. Gemini는 두 구성 모두 29건이었습니다. 이 표본에서는 세 모델이 같은 방향으로 움직이지 않았습니다.
- q17(Orbit)은 Gemini 3.0 Flash만 잡았습니다. Sonnet 5와 GPT-5.2는 인용한 절을 보고도 넘겼습니다. 대신 Gemini는 근거가 있는 q27을 틀렸다고 했습니다.
- 두 채점 기준에서 같은 답이 탈락해도 이유는 다를 수 있습니다. 정답과 근거 중 어느 쪽이 문제인지 문항별로 확인하세요.

<span id="같은-계열-모델을-더-좋게-보는가"></span>

## 같은 계열 모델에 대한 채점 편향

기준 답만 제공한 첫 실행에서 세 채점 모델 모두 flash(Gemini 3.1 Flash-Lite)를 base(Claude Haiku 4.5)보다 높게 봤습니다. 차이는 Sonnet 5가 1점, GPT-5.2가 5점, Gemini 3.0 Flash가 9점이었습니다.

직접 붙인 정답 라벨에서는 두 구성 모두 35/36이었고, 인용 근거가 충분한 답은 flash가 34개, base가 30개였습니다. 이 수치만으로는 답변 길이나 같은 계열 모델에 대한 선호가 점수에 미친 영향을 분리할 수 없습니다. 모델을 바꿀 때는 두 채점기의 판정이 갈린 문항을 따로 검토하세요.

## 비용

이 실험에서는 `ai.prompt` 호출을 [Agent Builder trace](../11-agent-traces/)에서 찾을 수 없어 `.workflows-step-executions*`의 단계 기록으로 토큰을 셌습니다. 당시 인덱스에서 매핑되지 않은 커넥터 ID는 SQL 런타임 필드로 읽었습니다.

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

[토큰 집계](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)에 사용한 쿼리는 입력 토큰 수가 기록된 단계만 셉니다. 이때 답변 생성은 146건입니다. 별도 커넥터 집계의 답변 생성은 Haiku 148건과 Flash-Lite 36건으로 총 184건입니다. 개별 실행 ID를 대조할 수 없어 차이 38건의 원인은 확인이 필요합니다. 답변을 생성할 때 함께 실행한 Sonnet 5 채점 184건은 재채점 표에서 제외했습니다.

Sonnet 5의 기준 답 재채점 216회와 근거 채점 291회의 평균 입력은 각각 1,038.3토큰과 1,496.8토큰입니다. 답변 생성 146회의 평균 입력 20,899토큰에 견주면 `(1,038.3 + 1,496.8) / 20,899 ≈ 12.1%`입니다. 호출 수가 다른 세 집단의 평균을 비교한 값입니다. 같은 질문 한 건에 청구된 비율이나 총비용 절감률로 읽을 수 없습니다.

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

위 예시는 저장 단계의 일부입니다. `@timestamp`는 점수 워크플로 시작 시각입니다. [전체 집계](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/eval-score.yaml)에서 `correctness`와 `citation_check`의 분모는 해당 실행의 구성·답변 모델별 결과 수 `n`입니다. 저장 단계는 첫 행만 읽습니다. `attribution`의 분모는 `judge_run_id`에 해당하는 판정 수 `m`이며 0건이면 점수가 `null`입니다. 점수 문서에는 `n`만 남습니다.

**점수를 쓰기 전**에 다음을 확인하세요.

1. [실행 예시](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/run.console) 3단계는 과거 Sonnet 실행인 `jg-base-s1`, `jg-doc-s1`을 만들지 않습니다. 새로 GPT-5.2로 근거를 채점했다면 4단계와 [경보 시험](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/alert.console)의 `judge_run_id`를 각각 `base-1`에는 `gd-base-gpt`, `doc-1`에는 `gd-doc-gpt`로 바꾸세요. 새 점수는 과거 Sonnet 수치와 분리합니다.
2. [재채점 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/workflows/rejudge-grounded.yaml)의 `source_run_id`가 답의 `run_id`와 같고 `rubric`이 `grounded-v2`인지 확인하세요. 집계 쿼리는 이 둘을 검사하지 않습니다. 실제 커넥터가 비어 있으면 모델 비교에서 제외합니다.
3. 실행마다 구성과 답변 모델이 한 조합인지 확인하세요. 답과 판정 양쪽에 `q01`부터 `q30`, `u01`부터 `u06`까지 한 번씩 있어야 합니다. 한 문항이 두 번 들어가고 다른 문항이 빠져도 합계는 36입니다. 빠진 ID와 중복 ID를 별도로 남기고 비교를 보류하세요.

이 ES\|QL 규칙은 1분마다 최근 이틀의 점수 중 가장 최신 한 건만 봅니다. 실행이나 구성별로 나누지 않습니다. `actions`가 비어 있어 외부 통지는 시험하지 않았습니다.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-score-drop
{"rule_type_id":".es-query","consumer":"stackAlerts","name":"notes-96 eval score drop","schedule":{"interval":"1m"},"actions":[],
 "params":{"searchType":"esqlQuery","esqlQuery":{"esql":"FROM notes-96-eval-scores | SORT @timestamp DESC | LIMIT 1 | WHERE correctness < 0.9 OR attribution < 0.8 | KEEP @timestamp, run_id, judge_run_id, correctness, attribution"},
   "timeField":"@timestamp","timeWindowSize":2,"timeWindowUnit":"d","size":0,"threshold":[0],"thresholdComparator":">"}}
```

base 점수(0.917, 1.0, 0.861)만 있을 때는 경보가 없었습니다. doc 점수(0.806, 1.0, 0.639)의 기록 시각은 2026년 12월 15일 00:31:28 UTC, 경보 시작은 00:31:40.516 UTC였습니다. 점수 시각은 집계 시작을 가리키므로 이 차이로 저장 후 경보까지 걸린 시간을 알 수 없습니다. base 점수를 다시 쓰자 경보가 복구 상태로 바뀌었습니다. 최신 점수가 바뀌었을 뿐 doc의 답을 수정한 기록은 없습니다.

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

같은 구성에서도 답변 생성과 채점을 함께 다시 실행하면 두 단계가 모두 달라질 수 있습니다. 고정한 답을 근거 원문과 함께 세 번 채점한 결과는 모두 31/36이었지만, 이것만으로 이번 하락이 전부 답변 생성 때문이라고 단정할 수 없습니다. [회차별 판정과 수동 실행 기록](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/search/rag-eval/results/ech-9.6.0.json)을 구분해 읽어야 합니다. 현재 예약 예시는 근거 채점 커넥터를 넘기지 않아 하위 워크플로의 기본 입력인 `OpenAI-GPT-5-2`를 요청합니다. 과거 수동 실행의 실제 커넥터를 이 설정으로 추정할 수 없습니다.

[경보 이후의 핵심 판단](#key-takeaway)

- 운영 기준은 별도 질문과 알려진 실패 사례로 검증하세요. 몇 번의 최저점보다 낮게 잡으면 실제 품질 하락을 놓칠 수 있습니다.
- 연속 하락으로 판단하는 방식은 운영 제안입니다. 같은 구성·채점 조건의 서로 다른 완료 실행 두 건을 골라 각각 기준 미만인지 확인하세요. 같은 점수를 다시 쓴 문서 두 건은 한 번으로 셉니다.
- 질문 수를 늘리면 한 문항의 비중은 줄어듭니다. 추가 호출과 토큰 사용량도 측정하세요.

Workflows 동작도 하나 확인했습니다. 9.6.0에서 비활성 workflow는 수동 실행도 `400 Workflow is disabled. Enable it to run it.`으로 거부했습니다. 매일 도는 묶음을 손으로 시험하려면 scheduled trigger를 뺀 복사본을 만들어 돌립니다.

[점수 누락 시험](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades)에서는 합성 문서를 1분 간격의 시각으로 한 건씩 추가하며 매번 최신 한 건에 위 ES|QL 조건을 적용했습니다. 두 점수가 각각 0.9와 0.8이면 결과가 없었습니다. 정확도가 빠지고 근거 점수가 0.8인 경우에도 결과가 없었습니다. 하락 조건에 `OR correctness IS NULL OR attribution IS NULL`을 더하자 누락 건이 조회됐습니다. 자체 관리형 Elasticsearch 9.6.0 Basic 두 회차에서 같았습니다. 이 경우에는 채점 기록을 점검하세요. 점수 문서 자체가 없으면 별도로 예정 회차와 대조해야 합니다. Kibana 규칙은 이 시험에서 실행하지 않았습니다.

같은 환경에서 채점 실행 ID만 바꿔 집계식을 두 번 더 확인했습니다. 합성 판정 다섯 건 중 네 건이 통과한 실행은 근거 점수가 0.8이었고, 일치하는 판정이 없는 ID는 건수 0과 `null`이 나왔습니다. 정확도를 0.9로 고정한 별도 문서에서는 두 경우 모두 기존 하락 조건에 걸리지 않았습니다.

점수 문서가 있어도 일부 답만 채점됐다면 평균이 오를 수 있습니다. [9.6.0 Trial에서 따로 실행한 집계](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades)에서 답 두 건의 점수를 1과 0으로 두고 두 번째 점수만 뺐습니다. 문서 두 건은 그대로였지만 [평균](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation)은 0.5에서 1로 올랐고 [값 수](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)는 2에서 1로 줄었습니다. 0을 복원하면 평균은 다시 0.5였습니다. 두 회차 모두 같았습니다. 문항마다 점수 하나를 기대한다면 먼저 실행별로 빠진 문항과 중복 채점을 확인하세요.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**배포 담당자는 채점 모델을 바꾸기 전에 같은 답에 대한 두 모델의 판정을 문항별로 수동 판정과 대조하세요.**

같은 답 36개에서 세 모델이 정답으로 본 수는 33개, 29개, 20개였습니다. 점수만 떨어졌다면 배포를 되돌리기 전에 저장한 답을 다시 채점하세요. 각 모델의 반복 채점에서는 인용 원문과 지시문, 실제 커넥터를 고정합니다. 기록이 빠졌다면 원인 판단을 보류하세요. 새 구성에서만 필수 절차를 잘못 안내하는 오류가 재현되면 총점이 회복돼도 배포를 멈추세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 평가 세트 | 사용자 말투의 질문, 답할 수 없는 질문 포함. 질문마다 기준 답, 근거 절, 필수 표현 |
| 결정론적 검사 | 근거 ID와 필수 표현, 답할 수 없는 질문의 거절을 규칙으로. 추가 모델 호출 없음. 품질 점수가 아니라 통과 기준으로 씀 |
| judge rubric | 기준 답 대조(correctness)와 인용 절 대조(attribution)를 나눔. 근거를 못 보는 judge는 근거 있는 덧붙임도 감점함 |
| judge 검증 | 직접 붙인 라벨과 대조, 같은 답 반복 채점, 다른 judge 모델과 비교 |
| 채점 모델 | 바꾸면 수동 라벨과 비교해 기준선을 다시 설정. `ai.prompt`의 `connector-id`와 단계 출력의 `metadata.usage.connectorId` 대조 |
| 구성 비교 | 같은 답을 다시 채점한 결과와 답을 다시 만든 결과를 구분. 36개에서 한 문제는 약 2.8%p |
| 비용 | 모델별 입력·출력·캐시와 단가로 산정. 이 실험의 `ai.prompt`는 단계 실행 기록에서 집계 |
| 회귀 알림 | 점수 문서를 쌓고 ES\|QL rule로. 흔들림을 잰 뒤 기준값을 정하고 연속이나 평균으로 판단 |
