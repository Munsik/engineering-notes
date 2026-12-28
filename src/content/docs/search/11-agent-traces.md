---
title: "Elastic Agent Builder에서 tool 알림이 놓치는 오류와 chat span 추적"
description: "9.6.0 실험에서 정수 대신 문자열을 보낸 두 요청에 chat span 오류가 남았지만 tool span은 없었습니다. 해당 차례의 오류를 확인하고 trace가 없으면 호출 측 기록을 대조합니다."
related:
  - search/10-rag-evaluation
  - search/09-agents-in-production
  - detection/01-trustworthy-alerting
sidebar:
  label: 11. Agent trace 관측과 알림
  order: 11
tags: [agents, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

에이전트의 실행 상태는 `Ok`인데 요청한 매뉴얼 절이 답변에서 빠졌습니다. 도구 실패 경보도 없습니다. 검색 결과가 비었다고 보고 검색 조건을 바꿔도 될까요? 먼저 해당 질문에서 도구가 실행됐는지 확인하세요. [고정 질문 평가](../10-rag-evaluation/)에서 답변이 달라졌을 때도 같은 순서로 확인합니다.

:::note[정정 · 2026년 12월 21일]
이전 표에는 세 요청의 HTTP 상태를 200으로 적었습니다. 보관한 기록에는 에이전트 실행 상태 `Ok`가 남았지만 HTTP 상태는 없습니다. 세 요청의 HTTP 상태는 미확인으로 고쳤습니다. dashboard의 150건은 대화 차례 수로 바로잡았습니다.
:::

:::note[정정 · 2026년 12월 19일]
매분 동작을 실행하면 시간당 60번 발송된다고 설명했습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. [실행 기록](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json)으로 확인한 범위는 경보 생성과 유지, 복구까지입니다. 토큰 합계와 실제 청구액도 구분하고, 서로 다른 시간 범위에서 집계한 요청 수의 차이를 특정 모델 탓으로 돌린 설명을 바로잡았습니다.
:::

:::note[기준]
- 2026년 12월 24일에 [추적 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [경보 규칙](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), [기본 dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)의 공식 설명을 다시 확인했습니다. 세 문서는 Stack 9.5부터의 기능을 다루며 일부 개인정보 설정은 9.6부터 적용됩니다. 이 실험에서는 Serverless를 사용하지 않았습니다.
- 실측은 Elastic Cloud Hosted 9.6.0에서 했습니다. 새로 만든 space의 trace 설정을 기본값 그대로 두었습니다. [Kibana API 문서](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder)는 Agent Builder에 Enterprise 구독이 필요하다고 명시합니다. [Hosted의 과금 기준](https://www.elastic.co/docs/deploy-manage/cloud-organization/billing/cloud-hosted-deployment-billing-dimensions)은 실행 횟수와 모델 사용량을 구분합니다. 이 실험의 기록만으로 당시 계약 조건이나 청구액은 확인할 수 없습니다.
- 실험 정의와 결과는 [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces)에 있습니다. 정상 실행은 [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval)의 평가 실행입니다.
:::

[핵심 판단](#key-takeaway)

<span id="결론부터"></span>

## 실패 유형별로 남은 기록과 알림

1. **에이전트의 실행 상태가 Ok여도 도구 호출은 실패할 수 있습니다.** 없는 index를 조회한 두 요청에서 agent span은 Ok였고 tool span은 Error였습니다. ([일부러 실패시키기](#일부러-실패시키기))
2. **오류를 기록하는 조건과 경보를 여는 조건을 나눠 보세요.** 없는 index를 조회한 오류 두 건은 tool span에 남았습니다. 공식 예제의 기준은 같은 이름에서 5건 초과입니다. 정수 대신 문자열을 보낸 두 요청은 tool span이 없어 기준을 낮춰도 찾을 수 없었습니다. ([공식 예제 알림을 이 trace에 걸면](#공식-예제-알림을-이-trace에-걸면))
3. **토큰이 급증하면 같은 호출을 반복했는지 확인하세요.** 문자열을 보낸 두 번째 요청에서는 모델을 13번 호출해 117,721토큰을 사용했습니다. 정상적인 긴 대화도 임계값을 넘을 수 있으니 chat span의 오류와 함께 보세요. ([토큰 사용량 대조](#토큰-사용량-대조))
4. **경보 후보를 고를 때는 성공과 실패를 함께 대조하세요.** 문자열을 보낸 두 요청은 각각 48,859토큰과 117,721토큰을 썼습니다. 대화마다 한 요청씩만 집계하면 100,000토큰을 넘는 두 번째 요청만 경보 조건에 맞습니다.
5. **경보 상태와 실제 통지 횟수를 따로 확인하세요.** 1시간 조회 구간에서 같은 행이 반복되자 규칙마다 경보 한 건이 유지됐습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. ([Rule 실행과 경보 기록](#rule-실행과-경보-기록))
6. **토큰과 처리 시간은 기본 설정에서 확인할 수 있습니다.** 같은 대화를 묶을 때는 기본 해시로 충분합니다. 실제 대화 ID가 필요하면 먼저 접근 권한을 점검하세요. 도구 이름이나 대화 내용을 함께 수집할 필요는 없습니다. ([trace에 남는 것](#trace에-남는-것), [기본 dashboard](#기본-dashboard))

## trace에 남는 것

[Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)는 기본적으로 대화 한 차례를 하나의 trace로 기록합니다. 이 안에서 에이전트 실행, 모델 호출, 도구 호출에 걸린 시간과 상태를 각각 보여 주는 기록이 span입니다. 이 실험에서는 해당 space의 `traces-agent_builder.otel-notes-96`을 조회했습니다.

| span | `span.name` | 주로 보는 값 |
| --- | --- | --- |
| 대화 한 차례, 에이전트 실행 | `invoke_agent ...` | `attributes.elastic.inference.span.kind`가 `CHAIN`이면 대화 한 차례, `AGENT`이면 에이전트 실행 |
| 모델 호출 | `chat <모델>` | `attributes.gen_ai.usage.input_tokens`, `output_tokens`, 모델, `status.code` |
| tool 호출 | `execute_tool ...` | `status.code`, `status.message`, 실행 시간 |

[대화 한 차례를 찾을 때](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)는 `span.name LIKE "invoke_agent *"`와 `attributes.elastic.inference.span.kind == "CHAIN"`을 함께 적용하세요. 이름만 보면 에이전트 실행까지, `CHAIN`만 보면 대화 제목을 만드는 작업까지 포함됩니다.

새 space에서 기본값으로 무엇을 확인할 수 있을까요? [추적 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)에서 다음 항목을 따로 제어합니다.

- **대화 내용**은 기본적으로 수집하지 않습니다. 이 실험에서 `attributes.gen_ai.input.messages` 값을 보관한 기록은 없습니다. 사용자 질문, 모델 응답, 시스템 프롬프트는 따로 설정합니다. 도구의 인자와 결과는 설정 하나로 함께 관리합니다.
- **도구 이름**은 기본 제공 도구에만 그대로 남습니다. 직접 만든 도구는 모두 `execute_tool custom`으로 묶입니다. `agentBuilder:tracing:includeRealNames`를 켜면 도구별로 구분할 수 있지만 도구 정의와 설명, 에이전트와 워크플로 이름, 대화 제목까지 기록될 수 있습니다.
- **대화 ID**는 기본적으로 16자리 해시입니다. 실제 UUID를 기록하는 설정은 `agentBuilder:tracing:includeRealIds`입니다. 이 설정은 에이전트와 워크플로의 ID에도 영향을 줍니다. 사용자 ID와 이름은 `agentBuilder:tracing:includeUserData`로 따로 관리합니다.

[9.5.5부터](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) space별로 설정합니다. 변경 사항은 다음 대화 차례부터 적용되므로 이미 기록된 trace는 다시 쓰이지 않아 저장된 해시가 실제 ID로 바뀌지 않습니다. 기록한 내용은 해당 data stream을 읽을 수 있는 사용자에게 보입니다. 해당 data stream에 대한 역할의 `read`와 `view_index_metadata` 권한을 먼저 확인하세요.

이 시험에서 Workflows의 `ai.prompt` 채점 호출은 해당 data stream에 나타나지 않았습니다. `ai.agent` 호출은 확인할 수 있었습니다. 두 단계의 사용량을 합치려면 [workflow 실행 기록](../10-rag-evaluation/#비용)을 먼저 확인하고 같은 호출을 두 번 세지 마세요.

<span id="실행-비용-보기"></span>

## 토큰 사용량 대조

3일 조회 조건으로 저장한 집계에는 agent 실행(`invoke_agent`, AGENT) 146건, Claude Haiku 4.5 chat span 352건, Gemini 3.1 Flash-Lite chat span 110건, tool span 184건이 있었습니다. 오류 span은 0건이었습니다.

[모델 입력에는 이전 대화와 도구 결과도 포함됩니다](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/monitor-usage). 한 번 질문해도 모델을 여러 번 호출할 수 있습니다. 아래 query는 조회 기간에 기록된 chat span의 입력과 출력 토큰을 대화별로 더합니다. 기간 전에 시작한 대화는 앞부분의 호출이 집계에서 빠집니다.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE @timestamp > NOW() - 3 days
| WHERE `span.name` LIKE "chat *"
| STATS input_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens)),
        output_tokens = SUM(TO_LONG(attributes.gen_ai.usage.output_tokens)),
        chats = COUNT(*)
    BY attributes.gen_ai.conversation.id
| EVAL total_tokens = input_tokens + output_tokens
| STATS convs = COUNT(*), max_total = MAX(total_tokens), p50 = PERCENTILE(total_tokens, 50), max_chats = MAX(chats)
```

마지막 줄의 `convs`는 대화 ID로 묶은 행 수입니다. [ID가 없는 행은 하나의 NULL 그룹으로 묶입니다](https://www.elastic.co/docs/reference/query-languages/esql/esql-null-values). 이 그룹을 대화 한 건으로 세지 말고 ID가 없는 chat span 수를 따로 확인하세요.

[별도 합계 query](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console)로 chat span 462건의 입력 3,051,226토큰과 출력 65,256토큰을 더하면 3,116,482토큰입니다. 워크플로의 `ai.agent` 146건과 토큰 합계가 일치했습니다. 호출별 ID가 남아 있지 않아 같은 호출을 빠짐없이 한 번씩 셌는지는 확인할 수 없습니다.

[저장된 요약](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json)에서 에이전트 실행은 146건이고 대화 ID로 묶은 토큰 집계는 150행입니다. 최댓값 117,721토큰은 문자열을 보낸 두 번째 요청에도 등장합니다. 12월 19일에는 원래 trace 스트림을 조회할 수 없어 대화 ID를 맞춰 볼 수 없었습니다. 중앙값 20,217.5토큰이 정상 대화를 대표하는지 확인할 수 없으므로 임계값을 정할 때는 제외하세요. 같은 시간대의 대화를 성공과 실패로 나눠 다시 집계해야 합니다.

## 일부러 실패시키기

앞선 집계에는 오류로 표시된 span이 없었습니다. [실패 시험](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/error-tests.console)에서는 ES\|QL 도구 두 개와 이 도구만 쓰는 에이전트를 만들고 converse API로 다섯 번 요청했습니다. 에이전트에는 지정한 인자를 고치지 말고 도구를 한 번만 호출하라고 지시했습니다.

문자열을 보낸 두 요청은 내용이 같지만, 둘 다 [기존 대화를 이어 가는 `conversation_id`](https://www.elastic.co/docs/api/kibana/operation/operation-post-agent-builder-converse)를 지정하지 않았습니다. 당시 각 요청에 어떤 대화 ID가 기록됐는지는 요약에서 확인할 수 없습니다.

```json
POST kbn:/s/notes-96/api/agent_builder/tools
{"id": "notes96.err_missing_index", "type": "esql",
 "description": "점검용 tool입니다. 사용자가 점검을 요청하면 호출합니다.",
 "configuration": {"query": "FROM notes-96-missing | LIMIT 3", "params": {}}}

POST kbn:/s/notes-96/api/agent_builder/tools
{"id": "notes96.err_typed", "type": "esql",
 "description": "매뉴얼 절 ID를 n개 가져옵니다. n은 정수입니다.",
 "configuration": {"query": "FROM notes-96-sec | LIMIT ?n | KEEP sid",
   "params": {"n": {"type": "integer", "description": "가져올 개수(정수)"}}}}
```

| 실패 | API 응답 | agent span | tool span | chat span | 토큰 |
| --- | --- | --- | --- | --- | --- |
| 없는 index를 읽는 tool(2번) | 미확인 | Ok | Error, `status.message: tool_error` | 3개 모두 Ok | 약 19,700씩 |
| 정수 자리에 문자열 `"다섯"`(1번째) | 미확인 | Ok | 없음 | 6개 중 4개 Error | 48,859 |
| 정수 자리에 문자열 `"다섯"`(2번째) | 500 | Error | 없음 | 13개 중 12개 Error | 117,721 |
| 없는 connector 지정 | 404 | trace 없음 | | | |

[실행 요약](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json)에서 실패가 발생한 단계에 따라 확인할 기록이 달랐습니다.

1. **없는 index를 조회한 두 건**에서 tool span의 상태는 Error였고 `status.message`는 `tool_error`였습니다. 두 요청의 agent span은 모두 Ok였습니다.
2. **문자열을 보낸 두 요청**은 입력이 같았지만 결과가 달랐습니다. 첫 번째는 chat span에 `Failed parsing arguments for notes96_err_typed`가 남았고 agent span은 Ok였습니다. 두 번째는 모델 호출 13회 중 12회에 오류가 기록됐고 HTTP 500으로 끝났습니다. 요약에는 두 번째 요청의 개별 오류 메시지가 없어 첫 번째와 원인이 같은지 알 수 없습니다. 두 요청 모두 tool span이 없어 모델 호출 횟수로 도구 재시도 횟수를 알 수 없습니다.
3. **없는 커넥터를 지정한 요청**은 HTTP 404를 반환했습니다. 이 요청의 trace는 찾지 못했습니다. 호출 측 응답으로 HTTP 오류는 확인했지만 어느 내부 단계까지 실행됐는지는 미확인입니다.

### 한 요청의 오류를 가려내는 순서

같은 대화에서 첫 질문은 인자 오류 한 건으로 끝나고 두 번째 질문은 정상 처리됐다고 가정해 보세요. 두 차례의 대화 ID가 같아 대화별 오류 합계에는 첫 질문의 오류가 남습니다. 반대로 두 번째 질문에서만 오류가 나도 합계는 한 건입니다. 어느 질문에서 오류가 났는지 구분할 수 없다면 두 번째 요청의 판정을 보류하세요.

1. [Agent Chat](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)에서 조사할 답변의 **View Trace**를 엽니다. 원본을 조회한다면 해당 차례의 [`trace_id`](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)로 chat span과 tool span을 모으세요. 다른 차례에서 발생한 오류는 제외합니다.
2. 해당 차례에 인자 해석 오류가 있으면 도구가 요구하는 형식과 호출 측에서 확인한 입력을 대조하세요. 도구가 필요한 절을 반환한 기록이 있다면 [그 절이 모델 입력에 남았는지](../12-context-metrics/) 확인하세요. 기본 설정에서는 도구 결과가 저장되지 않으므로 `Ok`만으로 반환 내용을 판단할 수 없습니다.
3. trace가 보이지 않으면 호출 측 요청과 응답부터 확인하세요. 그다음 실행한 space의 data stream, 읽기 권한과 [수집 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)을 확인하세요. 9.5.5부터 설정을 읽지 못한 차례에는 trace가 남지 않고 Kibana 서버에 오류가 기록됩니다. 과거 404 사례에서 이 문제가 발생했는지는 미확인입니다.

문자열을 보낸 두 요청에서 chat span 오류가 각각 4건과 12건 발생했습니다. 합계 16건으로 영향을 받은 사용자 수를 알 수는 없습니다.

## 공식 예제 알림을 이 trace에 걸면

공식 예제 세 개의 조건을 [당시 집계 query](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console)의 결과와 대조했습니다. 앞서 공식 예제를 그대로 실행해 오류 두 건을 잡았다고 썼습니다. 당시 조회는 임계값 적용 전의 건수를 보여 줬습니다. 등록한 두 규칙은 공식 예제와 임계값이 달랐고, 토큰 규칙은 합산 순서도 달랐습니다.

| 예제 | 조건 | 이 trace에서 |
| --- | --- | --- |
| 대화별 토큰 | 대화 하나가 256,000 토큰 초과 | 해당 없음. 최대가 117,721 |
| agent 오류율 | `executions >= 20 AND error_rate > 0.1` | 4회 중 1회 오류로 비율은 0.25이지만 실행 횟수가 20회 미만 |
| tool 실패 | 같은 `span.name`의 오류 수 `failures > 5` | 없는 index를 조회한 오류 2건은 조건 미달. 문자열을 보낸 두 요청은 tool span이 없어 집계에서 빠짐 |

문서에도 한계가 적혀 있습니다. agent 오류율은 agent가 처리하고 정상 응답으로 돌려준 오류를 세지 않고, 256,000은 예시 값이며 Agent Builder가 긴 대화를 압축하므로 넘어도 실패는 아닙니다.

[공식 예제의 주의사항](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)은 `execute_tool`의 Error를 매개변수·스키마 검증 오류로 한정하지만, 문서는 이 주의사항을 Stack 9.5에 적용되는 내용으로 표시합니다. 9.6.0 실험 요약에는 없는 index를 조회한 두 건에 `tool_error`가 기록됐고, 문자열 인자 두 건에는 tool span이 없었습니다. 9.6에서 어떤 오류에 Error가 기록되는지는 문서에서 확인하지 못했고, 당시 개별 span도 다시 열 수 없습니다. 같은 오류가 항상 같은 단계에 남는다고 가정하지 마세요.

다음 query는 대화별 오류 수도 계산하지만 마지막 줄에서 **토큰 합계만** 비교합니다. [규칙 밖에서 실행할 때](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)는 Kibana 시간 선택기나 `@timestamp` 조건으로 조회 기간을 맞추세요.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE `span.name` LIKE "chat *"
| STATS total_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens) + TO_LONG(attributes.gen_ai.usage.output_tokens)),
        llm_errors = SUM(CASE(status.code == "Error", 1, 0))
    BY attributes.gen_ai.conversation.id
| WHERE total_tokens > 100000
```

마지막 줄을 `WHERE llm_errors > 0`으로 바꾸면 chat span에 오류가 있는 대화 ID마다 한 행이 나옵니다. 예를 들어 같은 대화에서 두 질문에 모두 오류가 나도 결과는 한 행입니다. 다른 모델 오류도 포함되므로 해당 차례의 메시지를 확인한 뒤 인자 오류로 분류하세요. 이 조건으로 경보를 등록하지는 않았습니다.

### 토큰 수가 한쪽만 기록됐다면

임계값을 낮추기 전에 입력과 출력 토큰 수가 모두 기록된 chat span이 몇 건인지 확인하세요. 위 규칙은 호출마다 입력과 출력을 더한 뒤 합산합니다. 출력이 [`NULL`](https://www.elastic.co/docs/reference/query-languages/esql/esql-null-values)이면 그 호출의 입력까지 합계에서 빠집니다. 앞서 사용한 진단 query는 입력과 출력을 따로 합산합니다.

한 대화에 속한 합성 호출 두 건으로 [Elasticsearch 9.6.0 Trial에서 두 계산식을 두 번씩 비교했습니다](https://github.com/Munsik/engineering-notes/blob/5d2d67519cfddb1da47e4d76d30069eb37827629/labs/editorial-103/policies-and-tokens/tokens.py). 첫 호출은 입력 60,000토큰과 출력 10,000토큰, 둘째 호출은 입력 40,000토큰입니다. 둘째 호출의 출력이 빠지자 규칙의 합계는 70,000토큰이었습니다. 입력과 출력을 따로 합산하면 기록된 값만으로도 110,000토큰으로 100,000토큰을 넘었습니다. 둘째 출력을 0으로 기록하면 두 합계가 모두 110,000토큰, 1로 기록하면 모두 110,001토큰이었습니다.

**실제 총량은 알 수 없습니다.** 둘째 출력이 빠진 경우 10만을 넘은 값은 입력과 출력을 따로 더한 관측 합계 110,000토큰뿐입니다. 여기에 빠진 출력만큼 더해야 합니다. 예를 들어 빠진 출력이 5,000토큰이었다면 총량은 115,000토큰입니다. 누락된 출력을 0으로 채우지 마세요. 호출 한 건이 통째로 빠지면 두 합계가 같아도 실제보다 작을 수 있습니다. 이번에는 계산식만 시험했습니다. 과거 호출에도 토큰 수가 빠진 경우가 있었는지는 당시 요약만으로 알 수 없습니다.

<span id="rule이-실제로-어떻게-울리는가"></span>

## Rule 실행과 경보 기록

ECH에 [실제로 등록한 규칙](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/rules.console)은 `span.name`별 `failures > 0`과 대화별 `total_tokens > 100000`입니다. 기본 설정에서는 직접 만든 여러 도구가 한 이름으로 묶입니다. 예를 들어 두 도구에서 각각 3번씩 실패하면 이름이 같을 때만 합계 6건으로 공식 예제의 5건 초과 조건을 만족합니다. 이는 집계 방식의 차이를 보여 주는 가상 사례입니다. 두 규칙 모두 최근 1시간을 1분마다 조회했고 행별로 경보를 묶었습니다(`groupBy: row`). 통지 동작은 연결하지 않았습니다.

[로컬 9.6.0 Basic 노드 두 대에서 순차적으로](https://github.com/Munsik/engineering-notes/tree/8a13c5dca4f4746a3d72ebc6ebce3940782968dc/labs/editorial-103/trace-thresholds) 합성 입력으로 조건을 확인했습니다. 각 회차에 같은 도구 이름으로 오류를 0·2·5·6건씩 넣자 `> 5`는 6건일 때만 한 행을 돌려줬고 `> 0`은 2·5·6건일 때 한 행씩 돌려줬습니다. 20회 중 오류가 2회면 정확히 10%여서 조건에 맞지 않았고 3회면 맞았습니다. 이 시험은 ES|QL 필터만 실행했습니다. 과거 대화나 Kibana 경보를 재현한 결과로 볼 수 없습니다.

```json
POST kbn:/s/notes-96/api/alerting/rule/notes-96-tool-fail
{"rule_type_id": ".es-query", "consumer": "stackAlerts", "name": "notes-96 tool failures per tool",
 "schedule": {"interval": "1m"}, "actions": [],
 "params": {"searchType": "esqlQuery",
   "esqlQuery": {"esql": "FROM traces-agent_builder.otel-notes-96 | WHERE `span.name` LIKE \"execute_tool *\" AND status.code == \"Error\" | STATS failures = COUNT(*) BY `span.name` | WHERE failures > 0"},
   "timeField": "@timestamp", "timeWindowSize": 1, "timeWindowUnit": "h",
   "size": 0, "threshold": [0], "thresholdComparator": ">", "groupBy": "row"}}
```

[ES\|QL 경보 규칙](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)에는 이전 실행과 일치하는 행을 제외하는 옵션이 없습니다. 조회 구간이 겹칠 때 같은 행이 몇 번 집계되는지, 새 경보는 몇 건인지 이벤트 로그와 경보 문서로 확인했습니다.

- 처음 5번 실행에서 각 규칙은 `new-instance` 1번, `active-instance` 5번이었습니다.
- 경보 문서는 인스턴스마다 하나였고 `kibana.alert.consecutive_matches`가 5로 올라갔습니다. tool 실패의 instance id는 `execute_tool custom`, 대화별 토큰은 대화 해시였습니다.
- 두 규칙에서 새 경보가 각각 하나씩 열렸습니다. 조건이 계속 맞고 매분 동작을 예약한다면 한 시간에 규칙당 60번의 실행 기회가 있습니다. 실제 발송 건수는 수신 기록으로 확인해야 합니다.
- alert reason 문구는 일치한 행 수를 셉니다. tool 실패 2건이 한 행으로 묶여 있어서 reason에는 1로 나왔습니다. 실패 건수는 조회 결과의 `failures`에서 확인하세요. 알림 메시지에 그 값이 표시되는지는 시험하지 않았습니다.

12월 19일 ECH 9.6.0에서 [규칙 ID별로 이벤트를 다시 집계했습니다](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/search/agent-traces/results/recheck-9.6.0.json). 15일 00:46부터 01:43 직전까지(UTC) 도구 오류 규칙은 활성 53회, 대화 토큰 규칙은 활성 54회였습니다. 두 규칙 모두 신규와 복구가 각각 한 번이었고, 경보 문서의 시작과 종료 시각은 [당시 기록](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json)과 밀리초까지 일치했습니다.

도구의 마지막 오류는 UTC 00:39:57에 발생했고 경보는 00:47에 열렸습니다. 경보 문서의 종료 시각은 01:40:05.921이지만 복구 이벤트가 기록된 시각은 01:40:06.908입니다. 경보가 열린 시간은 경보 문서의 시작과 종료 필드로 계산하세요. 두 기록의 차이 987밀리초로는 통지 지연을 알 수 없습니다. 이 실험에는 통지 동작이 없었습니다.

실패마다 대응해야 한다면 원래 이벤트 ID와 수신 기록을 맞춰 보세요. 상태가 바뀔 때만 알리면 이미 열린 경보에 합쳐진 오류를 놓칠 수 있습니다. 반대로 매번 알리면 같은 오류가 반복될 수 있습니다. 조회 구간을 실행 간격보다 짧게 줄이면 사이에 빈틈이 생깁니다.

<span id="미리-만든-대시보드"></span>

## 기본 dashboard

[기본 dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)는 space별로 설치합니다. GenAI Settings의 Agent Builder Traces에서 설치한 `[Elastic] Agent Builder Overview`로 2026년 12월 14일 12시부터 15일 01시까지의 기록을 조회했습니다(UTC).

![Agent Builder Overview dashboard 위쪽. 입력 토큰 3,255,634, 출력 66,821, LLM 요청 487건과 모델별 토큰 추이가 보입니다.](../../../assets/search/agent-traces-dashboard-tokens.jpg)

[dashboard 집계](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/search/agent-traces/results/ech-9.6.0.json)에서 모델 요청은 487건이었습니다. 대화 150차례의 처리 시간은 평균 6.40초, p95 8.05초, 최대 49.40초로 표시됐습니다. 한 대화에서 여러 번 주고받으면 차례마다 한 건씩 셉니다. 각 차례의 처리 시간이 남아 있지 않아 p95를 다시 계산할 수 없습니다. 운영 임계값을 정하려면 같은 구간에서 차례별 시간을 확보하세요. [가상 대화 100건을 집계한 반례](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서는 대화마다 한 번씩 세면 p95가 9.5초였습니다. 가장 느린 대화의 처리 시간이 20행에 반복된 상태로 119행을 모두 세면 10초였습니다. p95가 달라졌다면 먼저 한 건을 어떤 단위로 셌는지 확인하세요.

앞의 chat span 462건은 조회 기간이 다릅니다. 남은 로그 20건은 trace ID로 묶으면 4개 그룹뿐이라 두 수를 빼서 누락 건수를 구할 수 없습니다.

[별도의 ES\|QL 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation)에서 합성 기록 7건으로 집계 방법을 확인했습니다. 처음 3분간 양쪽 기록은 모두 3건이었지만 A에는 x·y·z, B에는 x·x·z가 있었습니다. 끝 시각을 1분 늘리면 경계에 있던 B의 y가 포함돼 4건이 됩니다. 순서를 바꿔도 같았습니다. 실제 대화의 호출 누락을 측정한 값은 아닙니다. 조사할 때는 시작 시각은 포함하고 끝 시각은 제외한 같은 구간을 정하고, 호출마다 대응하는 ID와 발생 횟수를 비교하세요.

![같은 dashboard의 Agent Execution과 Tool 영역. agent는 custom-로 시작하는 hash로 나오고, tool span 186건 중 오류 2건, 성공률 98.9%가 보입니다.](../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

토큰, 지연, tool 오류는 한눈에 보입니다. 보이지 않는 것도 있습니다.

- **이 화면에서는 모델과 에이전트의 오류 건수를 읽을 수 없었습니다.** 에이전트의 최대 실행 시간 48.57초나 토큰 사용량만으로는 문자열을 보낸 두 번째 요청에서 HTTP 500이 발생한 원인을 알 수 없습니다.
- **`custom-<hash>`는 직접 만든 에이전트의 익명화된 ID입니다.** 같은 에이전트의 실행을 묶을 수 있습니다. 이름 기록을 켜도 이미 수집한 ID는 바뀌지 않습니다.
- **도구 성공률 98.9%의 분모는 tool span 186건입니다.** 오류 2건을 뺀 184건을 186으로 나눈 값입니다. 문자열을 보낸 두 요청에는 tool span이 없어 분모에서 빠집니다.

[별도 집계 시험](https://github.com/Munsik/engineering-notes/tree/92c332d5ee3831033e163d797d6347004583e1fa/labs/editorial-103/windows-and-turns)에서 Elasticsearch 9.6.0에 대화 세 차례를 나타내는 합성 문서 세 건을 넣었습니다. 대화 ID로 묶으면 두 번째 질문이 첫 대화에 이어질 때는 두 그룹, 매번 새 대화일 때는 세 그룹이었습니다. 두 번째 ID를 빼면 두 그룹과 소속을 모르는 한 건이 남았습니다. 두 회차 모두 같았습니다. 대화 차례 수와 함께 ID가 없는 건수도 기록하세요. 이 결과로 과거 dashboard의 고유 대화 수를 복원할 수는 없습니다.

dashboard에 도구 오류가 보이지 않으면 [핵심 판단](#key-takeaway)에 따라 다음 기록을 살펴보세요.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**도구 실패 경보가 없으면 해당 질문의 trace에서 도구 호출 전 오류부터 확인하세요.**

도구 오류 두 건은 공식 예제의 5건 초과 조건에 못 미쳤습니다. 인자로 문자열을 보낸 두 요청에는 chat span 오류가 있고 tool span이 없어 임계값을 낮춰도 찾을 수 없습니다. 당직자는 해당 차례의 `trace_id`로 chat span과 tool span을 모으세요. 같은 대화라도 다른 차례의 오류는 제외하세요. trace가 없으면 호출 측 요청과 응답부터 대조하세요. 차례를 특정할 수 없으면 원인 판정을 보류하세요. 필요한 절을 도구가 반환했다면 그 절이 모델에 전달됐는지 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 무엇을 남길지 | 기본으로 남는 토큰, 지연, 모델, 상태부터 확인. 내용이 꼭 필요하면 먼저 읽기 권한을 확인하고 해당 space에서 필요한 항목만 수집 |
| 토큰 사용량 | chat span의 `gen_ai.usage` 합. `ai.agent` 실행은 workflow usage와 같았음. 이 실험에서 trace에 없었던 `ai.prompt`는 워크플로 단계 기록으로 확인 |
| 실패 알림 | 대화별 토큰으로 조사 대상을 좁히면 적은 토큰을 쓴 실패가 빠짐. 규칙을 바꾼 뒤 정상과 실패 요청을 다시 넣어 오탐과 누락을 확인 |
| 임계값 | 성공과 실패를 구분한 대화 표본에서 오탐과 누락을 확인. 공식 예제 값(256,000, 실행 20건)은 그대로 쓰지 않음 |
| 경보 설정 | 같은 행이 반복해서 일치해도 이 실험에서는 경보 하나가 유지됨. 통지 횟수는 동작 설정과 수신 기록으로 따로 확인 |
| trace를 찾을 수 없는 경우 | 없는 커넥터를 지정해 404가 발생한 요청은 호출 측 로그로 확인 |
| dashboard | 사용량과 지연을 확인하고 모델 호출과 에이전트의 오류는 각각 별도 규칙으로 감시 |
