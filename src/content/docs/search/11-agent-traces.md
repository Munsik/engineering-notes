---
title: "Elastic Agent Builder에서 tool 알림이 놓치는 오류와 chat span 추적"
description: "9.6.0 실험에서 tool 실행 오류는 tool span에, 잘못된 인자는 chat span에만 남았습니다. 두 종류의 span을 감시하고 trace가 없는 요청 거부는 호출 측 로그로 확인합니다."
related:
  - search/10-rag-evaluation
  - search/09-agents-in-production
  - detection/01-trustworthy-alerting
sidebar:
  label: 11. Agent trace 관측과 알림
  order: 11
---

에이전트가 자료를 찾지 못했다고 답했고 HTTP 상태는 200입니다. 검색 결과가 비었을까요, 도구를 호출하기 전에 인자 검증에서 막혔을까요? [고정 질문 평가](../10-rag-evaluation/)와 별도로 요청 한 건의 실행 기록을 따라가 봅니다.

:::note[정정 · 2026년 12월 19일]
매분 동작을 실행하면 시간당 60번 발송된다고 설명했습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. [실행 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)으로 확인한 범위는 경보 생성과 유지, 복구까지입니다. 토큰 합계와 실제 청구액도 구분하고, 서로 다른 시간 범위에서 집계한 요청 수의 차이를 특정 모델 탓으로 돌린 설명을 바로잡았습니다.
:::

:::note[기준]
- 공식 문서 기준으로 trace 설정이 space마다 따로 적용되는 것은 9.5.5부터이고, 대화 제목과 사용자 정보를 남기는 privacy 설정은 9.6에서 추가됐습니다. 공식 문서는 2026년 12월에 다시 확인했습니다([Collect traces](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [Create alerts](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), [Traces overview dashboard](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)).
- 실측은 Elastic Cloud Hosted 9.6.0에서 했습니다. 새로 만든 space의 trace 설정을 기본값 그대로 두었습니다.
- 실험 정의와 결과는 [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces)에 있습니다. 정상 실행은 [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval)의 평가 실행입니다.
:::

[핵심 판단](#key-takeaway)

<span id="결론부터"></span>

## 실패 유형별로 남은 기록과 알림

1. **agent의 실패는 응답 코드로 알 수 없습니다.** tool이 없는 index를 읽어 실패해도 API는 200, agent span은 Ok였고, agent는 "index가 없습니다"라고 답했습니다. 실패를 알려면 응답이 아니라 trace의 span 상태를 봐야 합니다. ([일부러 실패시키기](#일부러-실패시키기))
2. **오류를 기록하는 조건과 경보를 여는 조건을 나눠 보세요.** 없는 index를 조회한 오류 두 건은 tool span에 남았습니다. 공식 예제의 기준은 같은 이름에서 5건 초과입니다. 인자 오류 두 건은 tool span이 생기지 않아 기준을 낮춰도 찾을 수 없었습니다. ([공식 예제 알림을 이 trace에 걸면](#공식-예제-알림을-이-trace에-걸면))
3. **토큰이 급증하면 같은 호출을 반복했는지 확인하세요.** 인자 오류를 낸 대화 한 건은 모델을 13번 호출해 117,721토큰을 사용했습니다. 정상적인 긴 대화도 임계값을 넘을 수 있으니 chat span의 오류와 함께 보세요. ([토큰 사용량 대조](#토큰-사용량-대조))
4. **경보 후보를 고를 때는 성공과 실패를 함께 대조하세요.** 인자 오류 두 대화의 토큰은 48,859개와 117,721개였습니다. 100,000개를 넘는 대화만 찾으면 한 건을 놓칩니다.
5. **경보 상태와 실제 통지 횟수를 따로 확인하세요.** 1시간 조회 구간에서 같은 행이 반복되자 하나의 경보가 이어졌습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. ([Rule 실행과 경보 기록](#rule-실행과-경보-기록))
6. **기본 trace에서 토큰과 지연을 살펴보세요.** 기본 설정에서는 프롬프트가 남지 않고, 직접 만든 agent와 tool은 이름 대신 `custom`으로, id는 hash로 남습니다. 미리 만든 dashboard에도 모델 호출 오류 패널이 없습니다. alert에서 실제 대화로 찾아가 원인을 보려면 이름과 id 기록을 켜야 하고, 내용까지 켜면 data stream 읽기 권한이 곧 대화 열람 권한이 됩니다. 켜기 전에 권한부터 정합니다. ([trace에 남는 것](#trace에-남는-것), [기본 dashboard](#기본-dashboard))

## trace에 남는 것

trace는 space마다 `traces-agent_builder.otel-<space id>` data stream에 쌓입니다. 수집은 기본으로 켜져 있습니다. 대화 한 round가 trace 하나이고, 그 안에 agent 실행, 모델 호출, tool 호출이 span으로 들어갑니다.

| span | `span.name` | 주로 보는 값 |
| --- | --- | --- |
| 대화 round, agent 실행 | `invoke_agent ...` | `status.code`, 실행 시간, agent id |
| 모델 호출 | `chat <모델>` | `attributes.gen_ai.usage.input_tokens`, `output_tokens`, 모델, `status.code` |
| tool 호출 | `execute_tool ...` | `status.code`, `status.message`, 실행 시간 |

span 종류는 `attributes.elastic.inference.span.kind`(`AGENT`, `LLM`, `TOOL`, `CHAIN`)로도 나눌 수 있습니다.

기본 설정에서는 구조만 남습니다. 새 space에서 확인한 값은 이렇습니다.

- 프롬프트와 응답: `attributes.gen_ai.input.messages`가 `"[]"`로 비어 있었습니다. 사용자 질문, 모델 응답, system prompt, tool 인자와 결과는 GenAI Settings의 Advanced privacy settings를 켜야 남습니다.
- 이름: 직접 만든 agent와 tool은 `invoke_agent custom`, `execute_tool custom`으로 남았습니다. tool별로 오류를 나누려면 `agentBuilder:tracing:includeRealNames`를 켜야 합니다.
- id: 대화 id와 agent id는 hash로 남습니다(`custom-46e8...`). 같은 대화끼리 묶는 데는 충분하지만, alert에서 실제 대화를 찾아가려면 `agentBuilder:tracing:includeRealIds`가 필요합니다.

이 기본값은 Kibana 소스 코드(`agent_builder/server/ui_settings.ts`, 9.6.0)의 설정 기본값과도 같습니다. 설정은 space마다 따로 적용됩니다. 한 space에서 내용 기록을 켜도 다른 space는 꺼진 그대로이고, 반대로 이미 켜 둔 space가 있을 수 있으니 space마다 확인합니다. 내용을 켜면 data stream을 읽을 수 있는 사람은 누구나 프롬프트와 응답을 볼 수 있으므로, 켜기 전에 index 권한부터 정합니다.

이 시험에서 Workflows의 `ai.prompt` 채점 호출은 해당 data stream에 나타나지 않았습니다. `ai.agent` 호출은 확인할 수 있었습니다. 두 단계의 사용량을 합치려면 [workflow 실행 기록](../10-rag-evaluation/#비용)을 먼저 확인하고 같은 호출을 두 번 세지 마세요.

<span id="실행-비용-보기"></span>

## 토큰 사용량 대조

3일 조회 조건으로 저장한 집계에는 agent 실행(`invoke_agent`, AGENT) 146건, Claude Haiku 4.5 chat span 352건, Gemini 3.1 Flash-Lite chat span 110건, tool span 184건이 있었습니다. 오류 span은 0건이었습니다.

토큰은 chat span의 `gen_ai.usage`를 더하면 됩니다.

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

위 query는 대화별 분포를 구합니다. [별도 합계 query](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/queries.console)로 chat span 462건의 입력 3,051,226토큰과 출력 65,256토큰을 더하면 3,116,482토큰입니다. 실행 기록의 `ai.agent` 사용량 합계와 일치했습니다. 실제 청구액은 확인하지 않았습니다.

[저장된 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)에는 agent 실행이 146건인데 대화는 150건입니다. 최댓값 117,721토큰은 인자 오류 시험에도 등장합니다. 12월 19일에는 원래 trace 스트림을 조회할 수 없어 대화 ID를 맞춰 볼 수 없었습니다. 중앙값 20,217.5토큰이 정상 대화를 대표하는지 확인할 수 없으므로 임계값을 정할 때는 제외하세요. 같은 시간대의 대화를 성공과 실패로 나눠 다시 집계해야 합니다.

## 일부러 실패시키기

정상 실행에는 오류가 없어서, 실패 세 가지를 일부러 만들었습니다. ES\|QL tool 두 개와 그 tool만 쓰는 agent 하나를 만들고 converse API로 다섯 번 불렀습니다.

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
| 없는 index를 읽는 tool(2번) | 200 | Ok | Error, `status.message: tool_error` | 3개 모두 Ok | 약 19,700씩 |
| 정수 자리에 문자열 `"다섯"`(1번째) | 200 | Ok | 없음 | 6개 중 4개 Error | 48,859 |
| 정수 자리에 문자열 `"다섯"`(2번째) | 500 | Error | 없음 | 13개 중 12개 Error | 117,721 |
| 없는 connector 지정 | 404 | trace 없음 | | | |

세 가지가 trace에 전혀 다르게 찍혔습니다.

1. **tool이 실행 중에 실패하면 tool span이 Error입니다.** agent는 오류를 받아 "index가 없습니다"라고 답했고 agent span은 Ok입니다. Kibana 소스 코드(`agent_builder/server/services/execution/runner/run_tool.ts`, 9.6.0)를 보면, tool이 던진 예외뿐 아니라 tool 결과가 모두 오류 결과일 때도 tool span을 Error로 표시합니다.
2. **모델이 tool 인자를 잘못 만들면 tool span이 아예 없습니다.** 오류는 chat span에 `Failed parsing arguments for notes96_err_typed`로 남았습니다. tool 실행 전에 인자 해석에서 막혔기 때문입니다. 같은 요청인데 한 번은 모델이 몇 번 다시 시도하다 답을 냈고(agent Ok), 한 번은 13번 시도 끝에 500으로 끝났습니다.
3. **요청 자체가 거부되면 trace가 없습니다.** 없는 connector를 지정한 요청은 404였고 span이 하나도 생기지 않았습니다. 이런 실패는 trace가 아니라 호출하는 쪽의 로그에서 봐야 합니다.

## 공식 예제 알림을 이 trace에 걸면

공식 예제 세 개의 조건을 [당시 집계 query](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/queries.console)의 결과에 적용해 보겠습니다. 앞서 공식 예제를 그대로 실행해 오류 두 건을 잡았다고 썼습니다. 당시 조회는 임계값 적용 전의 건수를 보여 줬습니다. 실제로 등록한 두 규칙은 아래와 같이 임계값을 바꿨습니다.

| 예제 | 조건 | 이 trace에서 |
| --- | --- | --- |
| 대화별 토큰 | 대화 하나가 256,000 토큰 초과 | 해당 없음. 최대가 117,721 |
| agent 오류율 | `executions >= 20 AND error_rate > 0.1` | 4회 중 1회 오류로 비율은 0.25이지만 실행 횟수가 20회 미만 |
| tool 실패 | 같은 `span.name`의 오류 수 `failures > 5` | 없는 index를 조회한 오류 2건은 조건 미달. 인자 오류는 tool span이 없어 집계에서도 빠짐 |

문서에도 한계가 적혀 있습니다. agent 오류율은 agent가 처리하고 정상 응답으로 돌려준 오류를 세지 않고, 256,000은 예시 값이며 Agent Builder가 긴 대화를 압축하므로 넘어도 실패는 아닙니다.

공식 예제는 도구가 직접 처리해 결과로 돌려준 오류와 인자 검증 오류를 구분합니다. 이번 9.6.0 실험에서 없는 index를 조회할 때는 `execute_tool`에 Error가 남았습니다. 두 인자 오류는 도구 실행 전에 발생해 tool span이 없었습니다. 서로 다른 단계에서 발생한 오류여서 버전이 바뀌며 동작이 달라졌다고 판단할 수 없습니다.

두 대화의 chat span에는 각각 오류가 4건과 12건 남았습니다. 다음 query는 오류 수도 표시하지만 마지막 줄에서 **토큰 합계만** 비교합니다.

```esql
FROM traces-agent_builder.otel-notes-96
| WHERE `span.name` LIKE "chat *"
| STATS total_tokens = SUM(TO_LONG(attributes.gen_ai.usage.input_tokens) + TO_LONG(attributes.gen_ai.usage.output_tokens)),
        llm_errors = SUM(CASE(status.code == "Error", 1, 0))
    BY attributes.gen_ai.conversation.id
| WHERE total_tokens > 100000
```

마지막 줄을 `WHERE llm_errors > 0`으로 바꾸면 두 대화 모두 남습니다. 이 조건은 다른 모델 오류에도 반응합니다. 인자 오류로 분류하기 전에 오류 메시지를 확인하세요. 이 변형으로 경보를 등록하지는 않았습니다.

<span id="rule이-실제로-어떻게-울리는가"></span>

## Rule 실행과 경보 기록

ECH에 [실제로 등록한 규칙](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/rules.console)은 도구별 `failures > 0`과 대화별 `total_tokens > 100000`입니다. 두 규칙 모두 최근 1시간을 1분마다 조회했고 행별로 경보를 묶었습니다(`groupBy: row`). 통지 동작은 연결하지 않았습니다.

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

공식 문서는 ES\|QL rule에 "이전 실행에서 일치한 것 제외" 옵션이 없어서, check interval이 time window보다 짧으면 같은 행이 여러 번 alert될 수 있다고 적습니다. event log와 alert 문서로 실제 동작을 봤습니다.

- 처음 5번 실행에서 각 rule은 `new-instance` 1번, `active-instance` 5번이었습니다.
- alert 문서는 instance마다 하나였고, `kibana.alert.consecutive_matches`가 5로 올라갔습니다. tool 실패의 instance id는 `execute_tool custom`, 대화별 토큰은 대화 hash였습니다.
- 첫 5회 실행에서 새 경보는 1건이었습니다. 매분 조건이 맞고 매 실행마다 동작을 예약한다면 한 시간에 60번의 실행 기회가 있습니다. 실제 발송 건수는 수신 기록으로 확인해야 합니다.
- alert reason 문구는 일치한 행 수를 셉니다. tool 실패 2건이 한 행으로 묶여 있어서 reason에는 1로 나왔습니다. 실패 건수는 query 결과의 `failures` 값을 action 메시지에 넣어야 보입니다.

12월 19일 ECH 9.6.0에서 [규칙 ID별로 이벤트를 다시 집계했습니다](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/search/agent-traces/results/recheck-9.6.0.json). 15일 00:46부터 01:43 직전까지(UTC) 도구 오류 규칙은 활성 53회, 대화 토큰 규칙은 활성 54회였습니다. 두 규칙 모두 신규와 복구가 각각 한 번이었고, 경보 문서의 시작과 종료 시각은 [당시 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)과 밀리초까지 일치했습니다.

도구의 마지막 오류는 00:39:57에 발생했고 경보는 00:47에 열렸습니다. 경보 문서의 종료 시각은 01:40:05.921이지만 복구 이벤트가 기록된 시각은 01:40:06.908입니다. 경보가 열린 시간은 경보 문서의 시작과 종료 필드로 계산하세요. 두 기록의 차이 987밀리초로는 통지 지연을 알 수 없습니다. 이 실험에는 통지 동작이 없었습니다.

실패마다 대응해야 한다면 원래 이벤트 ID와 수신 기록을 맞춰 보세요. 상태가 바뀔 때만 알리면 이미 열린 경보에 합쳐진 오류를 놓칠 수 있습니다. 반대로 매번 알리면 같은 오류가 반복될 수 있습니다. 조회 구간을 실행 간격보다 짧게 줄이면 사이에 빈틈이 생깁니다.

<span id="미리-만든-대시보드"></span>

## 기본 dashboard

GenAI Settings의 Agent Builder Traces에서 space마다 `[Elastic] Agent Builder Overview` dashboard를 설치할 수 있습니다. dashboard의 조회 범위는 UTC 기준 2026년 12월 14일 12시부터 15일 01시까지였습니다.

![Agent Builder Overview dashboard 위쪽. 입력 토큰 3,255,634, 출력 66,821, LLM 요청 487건과 모델별 토큰 추이가 보입니다.](../../../assets/search/agent-traces-dashboard-tokens.jpg)

[dashboard 집계](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)에서 모델 요청은 487건이었습니다. 대화 150건의 처리 시간은 평균 6.40초, p95 8.05초, 최대 49.40초로 표시됐습니다. 대화별 처리 시간이 남아 있지 않아 p95를 다시 계산할 수 없습니다. 이 값을 운영 임계값으로 쓰려면 같은 구간의 대화별 처리 시간부터 확보하세요. [가상 대화 100건을 집계한 반례](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/trials.md)에서는 대화마다 한 번씩 세면 p95가 9.5초였습니다. 가장 느린 대화의 처리 시간이 20행에 반복된 상태로 119행을 모두 세면 10초였습니다. p95가 달라졌다면 먼저 한 건을 어떤 단위로 셌는지 확인하세요.

앞의 chat span 462건은 조회 기간이 다릅니다. 남은 로그 20건의 trace ID는 4개뿐이라 두 수를 빼서 누락 건수를 구할 수 없습니다.

[별도의 ES\|QL 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation)에서 합성 기록 7건으로 집계 방법을 확인했습니다. 처음 3분간 양쪽 기록은 모두 3건이었지만 A에는 x·y·z, B에는 x·x·z가 있었습니다. 끝 시각을 1분 늘리면 경계에 있던 B의 y가 포함돼 4건이 됩니다. 순서를 바꿔도 같았습니다. 실제 대화의 호출 누락을 측정한 값은 아닙니다. 조사할 때는 시작 시각은 포함하고 끝 시각은 제외한 같은 구간을 정하고, 호출마다 대응하는 ID와 발생 횟수를 비교하세요.

![같은 dashboard의 Agent Execution과 Tool 영역. agent는 custom-로 시작하는 hash로 나오고, tool span 186건 중 오류 2건, 성공률 98.9%가 보입니다.](../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

토큰, 지연, tool 오류는 한눈에 보입니다. 보이지 않는 것도 있습니다.

- **모델 호출 오류와 agent 오류 패널이 없습니다.** 인자 오류 두 번과 500으로 끝난 실행은 dashboard에서 오류로 보이지 않았습니다. agent 최대 실행 시간 48.57초와 토큰 그래프의 튀는 값으로만 짐작할 수 있습니다.
- **agent가 이름 대신 `custom-<hash>`로 나옵니다.** 기본 privacy 설정이기 때문입니다. agent가 여럿이면 hash와 agent를 맞춰 보는 표를 따로 두거나, 이름 기록을 켤지 정합니다.
- **tool 성공률 98.9%는 인자 오류를 모릅니다.** tool span이 생기지 않은 실패는 분모에도 분자에도 없습니다.

dashboard는 사용량과 지연을 보는 데 쓰고, 실패는 위의 tool span과 chat span rule로 따로 잡습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**도구 오류를 감시할 때는 chat span도 함께 보세요.**

도구 오류 두 건은 공식 예제의 5건 초과 조건에 못 미쳤습니다. 인자 오류 두 건에는 tool span 자체가 없어서 임계값을 낮춰도 찾지 못합니다. 먼저 필터를 빼고 오류 수를 세세요. tool span이 없다면 chat span을, trace도 없다면 호출 측의 거부 기록을 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 무엇을 남길지 | 기본은 구조만(토큰, 지연, 모델, 상태). 내용 기록은 space마다 켜고, 켜기 전에 data stream 읽기 권한을 정함 |
| 토큰 사용량 | chat span의 `gen_ai.usage` 합. `ai.agent` 실행은 workflow usage와 같았음. `ai.prompt` 호출은 trace에 없으므로 workflow step 기록에서 셈 |
| 실패 알림 | tool span Error만 보면 인자 오류를 놓침. chat span Error와 대화별 토큰을 같이 봄 |
| 임계값 | 성공과 실패를 구분한 대화 표본에서 오탐과 누락을 확인. 공식 예제 값(256,000, 실행 20건)은 그대로 쓰지 않음 |
| rule 설정 | ES\|QL rule은 이전 일치 제외가 없음. 같은 행은 같은 alert로 이어지므로 알림 횟수는 action frequency로 정함 |
| trace에 없는 실패 | 요청 거부(404 등)는 trace가 생기지 않음. 호출하는 쪽 로그에서 봄 |
| dashboard | 사용량과 지연 확인용. 모델 호출 오류와 agent 오류는 따로 rule로 |
