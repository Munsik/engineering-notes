---
title: "Elastic Agent Builder에서 tool 알림이 놓치는 오류와 chat span 추적"
description: "9.6.0 실험에서 인자 오류 두 건은 tool span 없이 chat span에 남았습니다. 도구 실행 오류와 인자 오류를 나눠 살피고, trace가 없으면 호출 측 기록을 확인합니다."
related:
  - search/10-rag-evaluation
  - search/09-agents-in-production
  - detection/01-trustworthy-alerting
sidebar:
  label: 11. Agent trace 관측과 알림
  order: 11
---

에이전트 실행 기록에는 `Ok`가 찍혔는데 필요한 자료가 오지 않았습니다. 검색 결과가 비었을까요, 도구 호출이 실패했을까요? [고정 질문 평가](../10-rag-evaluation/)로 답변의 변화를 봤다면, 이번에는 요청 한 건에서 오류가 처음 기록된 단계를 찾습니다.

:::note[정정 · 2026년 12월 21일]
이전 표에는 세 요청의 HTTP 상태를 200으로 적었습니다. 보관한 기록에는 에이전트 실행 상태 `Ok`가 남았지만 HTTP 상태는 없습니다. 세 요청의 HTTP 상태는 미확인으로 고쳤습니다. 대시보드의 150건은 대화 차례 수로 바로잡았습니다.
:::

:::note[정정 · 2026년 12월 19일]
매분 동작을 실행하면 시간당 60번 발송된다고 설명했습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. [실행 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)으로 확인한 범위는 경보 생성과 유지, 복구까지입니다. 토큰 합계와 실제 청구액도 구분하고, 서로 다른 시간 범위에서 집계한 요청 수의 차이를 특정 모델 탓으로 돌린 설명을 바로잡았습니다.
:::

:::note[기준]
- 2026년 12월 21일에 [추적 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces), [경보 규칙](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts), [기본 대시보드](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)의 공식 설명을 다시 확인했습니다. 세 문서는 Stack 9.5부터의 기능을 다루며 일부 개인정보 설정은 9.6부터 적용됩니다. 이 실험에서는 Serverless를 사용하지 않았습니다.
- 실측은 Elastic Cloud Hosted 9.6.0에서 했습니다. 새로 만든 space의 trace 설정을 기본값 그대로 두었습니다. [Kibana API 문서](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder)는 Agent Builder에 Enterprise 구독이 필요하다고 명시합니다. [Hosted의 과금 기준](https://www.elastic.co/docs/deploy-manage/cloud-organization/billing/cloud-hosted-deployment-billing-dimensions)은 실행 횟수와 모델 사용량을 구분합니다. 이 실험의 기록만으로 당시 계약 조건이나 청구액은 확인할 수 없습니다.
- 실험 정의와 결과는 [`labs/search/agent-traces/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/agent-traces)에 있습니다. 정상 실행은 [`labs/search/rag-eval/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/rag-eval)의 평가 실행입니다.
:::

[핵심 판단](#key-takeaway)

<span id="결론부터"></span>

## 실패 유형별로 남은 기록과 알림

1. **에이전트의 실행 상태가 Ok여도 도구 호출은 실패할 수 있습니다.** 없는 index를 조회한 두 요청에서 agent span은 Ok였고 tool span은 Error였습니다. ([일부러 실패시키기](#일부러-실패시키기))
2. **오류를 기록하는 조건과 경보를 여는 조건을 나눠 보세요.** 없는 index를 조회한 오류 두 건은 tool span에 남았습니다. 공식 예제의 기준은 같은 이름에서 5건 초과입니다. 인자 오류 두 건은 tool span이 생기지 않아 기준을 낮춰도 찾을 수 없었습니다. ([공식 예제 알림을 이 trace에 걸면](#공식-예제-알림을-이-trace에-걸면))
3. **토큰이 급증하면 같은 호출을 반복했는지 확인하세요.** 인자 오류를 낸 대화 한 건은 모델을 13번 호출해 117,721토큰을 사용했습니다. 정상적인 긴 대화도 임계값을 넘을 수 있으니 chat span의 오류와 함께 보세요. ([토큰 사용량 대조](#토큰-사용량-대조))
4. **경보 후보를 고를 때는 성공과 실패를 함께 대조하세요.** 인자 오류 두 대화의 토큰은 48,859개와 117,721개였습니다. 100,000개를 넘는 대화만 찾으면 한 건을 놓칩니다.
5. **경보 상태와 실제 통지 횟수를 따로 확인하세요.** 1시간 조회 구간에서 같은 행이 반복되자 규칙마다 경보 한 건이 유지됐습니다. 이 실험에서는 통지 동작을 연결하지 않았습니다. ([Rule 실행과 경보 기록](#rule-실행과-경보-기록))
6. **토큰과 처리 시간은 기본 설정에서 확인할 수 있습니다.** 같은 대화를 묶을 때는 기본 해시로 충분합니다. 실제 대화 ID가 필요하면 먼저 접근 권한을 점검하세요. 도구 이름이나 대화 내용을 함께 수집할 필요는 없습니다. ([trace에 남는 것](#trace에-남는-것), [기본 dashboard](#기본-dashboard))

## trace에 남는 것

[Agent Builder](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)는 기본적으로 대화 한 차례를 하나의 trace로 기록합니다. 이 안에서 에이전트 실행, 모델 호출, 도구 호출에 걸린 시간과 상태를 각각 보여 주는 기록이 span입니다. 이 실험에서는 해당 스페이스의 `traces-agent_builder.otel-notes-96`을 조회했습니다.

| span | `span.name` | 주로 보는 값 |
| --- | --- | --- |
| 대화 한 차례, 에이전트 실행 | `invoke_agent ...` | `attributes.elastic.inference.span.kind`가 `CHAIN`이면 대화 한 차례, `AGENT`이면 에이전트 실행 |
| 모델 호출 | `chat <모델>` | `attributes.gen_ai.usage.input_tokens`, `output_tokens`, 모델, `status.code` |
| tool 호출 | `execute_tool ...` | `status.code`, `status.message`, 실행 시간 |

span 종류는 `attributes.elastic.inference.span.kind`(`AGENT`, `LLM`, `TOOL`, `CHAIN`)로도 나눌 수 있습니다.

새 스페이스에서 기본값으로 무엇을 확인할 수 있을까요? [추적 설정](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces)에서 다음 항목을 따로 제어합니다.

- **대화 내용**은 기본적으로 수집하지 않습니다. 이 실험에서도 `attributes.gen_ai.input.messages`는 `"[]"`였습니다. 사용자 질문, 모델 응답, 시스템 프롬프트는 따로 설정합니다. 도구의 인자와 결과는 설정 하나로 함께 관리합니다.
- **도구 이름**은 기본 제공 도구에만 그대로 남습니다. 직접 만든 도구는 모두 `execute_tool custom`으로 묶입니다. `agentBuilder:tracing:includeRealNames`를 켜면 도구별로 구분할 수 있지만 도구 정의와 설명, 에이전트와 워크플로 이름, 대화 제목까지 기록될 수 있습니다.
- **대화 ID**는 기본적으로 16자리 해시입니다. 실제 UUID를 기록하는 설정은 `agentBuilder:tracing:includeRealIds`입니다. 이 설정은 에이전트와 워크플로의 ID에도 영향을 줍니다. 사용자 ID와 이름은 `agentBuilder:tracing:includeUserData`로 따로 관리합니다.

[9.5.5부터](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/collect-traces) 스페이스별로 설정합니다. 변경 사항은 다음 대화 차례부터 적용되므로 이미 저장한 해시에서 실제 ID를 알아낼 수는 없습니다. 기록한 내용은 해당 데이터 스트림을 읽을 수 있는 사용자에게 보입니다. 먼저 index 읽기 권한을 확인하세요.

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

위 query는 대화별 분포를 구합니다. [별도 합계 query](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console)로 chat span 462건의 입력 3,051,226토큰과 출력 65,256토큰을 더하면 3,116,482토큰입니다. 워크플로의 `ai.agent` 146건과 토큰 합계가 일치했습니다. 호출별 ID가 남아 있지 않아 같은 호출을 빠짐없이 한 번씩 셌는지는 확인할 수 없습니다.

[저장된 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)에서 에이전트 실행은 146건이고 대화 ID로 묶은 토큰 집계는 150행입니다. 최댓값 117,721토큰은 인자 오류 시험에도 등장합니다. 12월 19일에는 원래 trace 스트림을 조회할 수 없어 대화 ID를 맞춰 볼 수 없었습니다. 중앙값 20,217.5토큰이 정상 대화를 대표하는지 확인할 수 없으므로 임계값을 정할 때는 제외하세요. 같은 시간대의 대화를 성공과 실패로 나눠 다시 집계해야 합니다.

## 일부러 실패시키기

앞선 집계에 오류로 표시된 span이 없어 세 가지 실패를 따로 시험했습니다. ES\|QL tool 두 개와 그 tool만 쓰는 agent 하나를 만들고 converse API로 다섯 번 불렀습니다.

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

[실행 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)에서 실패가 발생한 단계에 따라 확인할 기록이 달랐습니다.

1. **없는 index를 조회한 두 건**에서 tool span의 상태는 Error였고 `status.message`는 `tool_error`였습니다. 두 요청의 agent span은 모두 Ok였습니다.
2. **정수 자리에 문자열을 넣은 두 건**은 도구가 실행되기 전에 인자 해석 단계에서 막혔습니다. 두 요청 중 첫 번째는 chat span에 `Failed parsing arguments for notes96_err_typed`가 남았고 agent span의 상태는 Ok였습니다. 두 번째 요청은 모델을 13번 호출한 뒤 HTTP 500으로 끝났습니다.
3. **존재하지 않는 커넥터를 지정한 요청**은 HTTP 404를 반환했습니다. 이 요청의 trace를 찾을 수 없었습니다. 이때는 호출 측의 요청과 응답 로그를 확인하세요.

## 공식 예제 알림을 이 trace에 걸면

공식 예제 세 개의 조건을 [당시 집계 query](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/search/agent-traces/queries.console)의 결과에 적용해 보겠습니다. 앞서 공식 예제를 그대로 실행해 오류 두 건을 잡았다고 썼습니다. 당시 조회는 임계값 적용 전의 건수를 보여 줬습니다. 실제로 등록한 두 규칙은 아래와 같이 임계값을 바꿨습니다.

| 예제 | 조건 | 이 trace에서 |
| --- | --- | --- |
| 대화별 토큰 | 대화 하나가 256,000 토큰 초과 | 해당 없음. 최대가 117,721 |
| agent 오류율 | `executions >= 20 AND error_rate > 0.1` | 4회 중 1회 오류로 비율은 0.25이지만 실행 횟수가 20회 미만 |
| tool 실패 | 같은 `span.name`의 오류 수 `failures > 5` | 없는 index를 조회한 오류 2건은 조건 미달. 인자 오류는 tool span이 없어 집계에서도 빠짐 |

문서에도 한계가 적혀 있습니다. agent 오류율은 agent가 처리하고 정상 응답으로 돌려준 오류를 세지 않고, 256,000은 예시 값이며 Agent Builder가 긴 대화를 압축하므로 넘어도 실패는 아닙니다.

[공식 예제의 주의사항](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/create-alerts)은 `execute_tool`의 Error를 매개변수·스키마 검증 오류로 한정합니다. 그런데 9.6.0 실험 요약에는 없는 index를 조회한 두 건에 `tool_error`가 기록됐고, 문자열 인자 두 건에는 tool span이 없었습니다. 당시 개별 span을 다시 열 수 없어 차이의 원인은 미확인입니다. 같은 오류가 항상 같은 단계에 남는다고 가정하지 마세요.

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
- 경보 문서는 인스턴스마다 하나였고 `kibana.alert.consecutive_matches`가 5로 올라갔습니다. tool 실패의 instance id는 `execute_tool custom`, 대화별 토큰은 대화 hash였습니다.
- 두 규칙에서 새 경보가 각각 하나씩 열렸습니다. 조건이 계속 맞고 매분 동작을 예약한다면 한 시간에 규칙당 60번의 실행 기회가 있습니다. 실제 발송 건수는 수신 기록으로 확인해야 합니다.
- alert reason 문구는 일치한 행 수를 셉니다. tool 실패 2건이 한 행으로 묶여 있어서 reason에는 1로 나왔습니다. 실패 건수는 조회 결과의 `failures`에서 확인하세요. 알림 메시지에 그 값이 표시되는지는 시험하지 않았습니다.

12월 19일 ECH 9.6.0에서 [규칙 ID별로 이벤트를 다시 집계했습니다](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/search/agent-traces/results/recheck-9.6.0.json). 15일 00:46부터 01:43 직전까지(UTC) 도구 오류 규칙은 활성 53회, 대화 토큰 규칙은 활성 54회였습니다. 두 규칙 모두 신규와 복구가 각각 한 번이었고, 경보 문서의 시작과 종료 시각은 [당시 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)과 밀리초까지 일치했습니다.

도구의 마지막 오류는 UTC 00:39:57에 발생했고 경보는 00:47에 열렸습니다. 경보 문서의 종료 시각은 01:40:05.921이지만 복구 이벤트가 기록된 시각은 01:40:06.908입니다. 경보가 열린 시간은 경보 문서의 시작과 종료 필드로 계산하세요. 두 기록의 차이 987밀리초로는 통지 지연을 알 수 없습니다. 이 실험에는 통지 동작이 없었습니다.

실패마다 대응해야 한다면 원래 이벤트 ID와 수신 기록을 맞춰 보세요. 상태가 바뀔 때만 알리면 이미 열린 경보에 합쳐진 오류를 놓칠 수 있습니다. 반대로 매번 알리면 같은 오류가 반복될 수 있습니다. 조회 구간을 실행 간격보다 짧게 줄이면 사이에 빈틈이 생깁니다.

<span id="미리-만든-대시보드"></span>

## 기본 dashboard

[기본 대시보드](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/agent-traces-dashboard)는 스페이스별로 설치합니다. GenAI Settings의 Agent Builder Traces에서 설치한 `[Elastic] Agent Builder Overview`로 2026년 12월 14일 12시부터 15일 01시까지의 기록을 조회했습니다(UTC).

![Agent Builder Overview dashboard 위쪽. 입력 토큰 3,255,634, 출력 66,821, LLM 요청 487건과 모델별 토큰 추이가 보입니다.](../../../assets/search/agent-traces-dashboard-tokens.jpg)

[dashboard 집계](https://github.com/Munsik/engineering-notes/blob/main/labs/search/agent-traces/results/ech-9.6.0.json)에서 모델 요청은 487건이었습니다. 대화 150차례의 처리 시간은 평균 6.40초, p95 8.05초, 최대 49.40초로 표시됐습니다. 한 대화에서 여러 번 주고받으면 차례마다 한 건씩 셉니다. 각 차례의 처리 시간이 남아 있지 않아 p95를 다시 계산할 수 없습니다. 운영 임계값을 정하려면 같은 구간에서 차례별 시간을 확보하세요. [가상 대화 100건을 집계한 반례](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서는 대화마다 한 번씩 세면 p95가 9.5초였습니다. 가장 느린 대화의 처리 시간이 20행에 반복된 상태로 119행을 모두 세면 10초였습니다. p95가 달라졌다면 먼저 한 건을 어떤 단위로 셌는지 확인하세요.

앞의 chat span 462건은 조회 기간이 다릅니다. 남은 로그 20건의 trace ID는 4개뿐이라 두 수를 빼서 누락 건수를 구할 수 없습니다.

[별도의 ES\|QL 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation)에서 합성 기록 7건으로 집계 방법을 확인했습니다. 처음 3분간 양쪽 기록은 모두 3건이었지만 A에는 x·y·z, B에는 x·x·z가 있었습니다. 끝 시각을 1분 늘리면 경계에 있던 B의 y가 포함돼 4건이 됩니다. 순서를 바꿔도 같았습니다. 실제 대화의 호출 누락을 측정한 값은 아닙니다. 조사할 때는 시작 시각은 포함하고 끝 시각은 제외한 같은 구간을 정하고, 호출마다 대응하는 ID와 발생 횟수를 비교하세요.

![같은 dashboard의 Agent Execution과 Tool 영역. agent는 custom-로 시작하는 hash로 나오고, tool span 186건 중 오류 2건, 성공률 98.9%가 보입니다.](../../../assets/search/agent-traces-dashboard-agent-tool.jpg)

토큰, 지연, tool 오류는 한눈에 보입니다. 보이지 않는 것도 있습니다.

- **이 화면에서는 모델과 에이전트의 오류 건수를 읽을 수 없었습니다.** 에이전트의 최대 실행 시간 48.57초나 토큰 사용량만으로는 인자 오류 두 건과 HTTP 500의 원인을 알 수 없습니다.
- **`custom-<hash>`는 직접 만든 에이전트의 익명화된 ID입니다.** 같은 에이전트의 실행을 묶을 수 있습니다. 이름 기록을 켜도 이미 수집한 ID는 바뀌지 않습니다.
- **도구 성공률 98.9%의 분모는 tool span 186건입니다.** 오류 2건을 뺀 184건을 186으로 나눈 값입니다. 도구를 실행하기 전에 인자 검증에서 실패한 두 건은 분모에 들어가지 않습니다.

[별도 집계 시험](https://github.com/Munsik/engineering-notes/tree/92c332d5ee3831033e163d797d6347004583e1fa/labs/editorial-103/windows-and-turns)에서 Elasticsearch 9.6.0에 대화 세 차례를 나타내는 합성 문서 세 건을 넣었습니다. 대화 ID로 묶으면 두 번째 질문이 첫 대화에 이어질 때는 두 그룹, 매번 새 대화일 때는 세 그룹이었습니다. 두 번째 ID를 빼면 두 그룹과 소속을 모르는 한 건이 남았습니다. 두 회차 모두 같았습니다. 대화 차례 수와 함께 ID가 없는 건수도 기록하세요. 이 결과로 과거 대시보드의 고유 대화 수를 복원할 수는 없습니다.

대시보드에 도구 오류가 보이지 않으면 [핵심 판단](#key-takeaway)에 따라 다음 기록을 살펴보세요.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**도구 오류가 보이지 않아도 인자 오류가 없는지 확인한 뒤 조사를 끝내세요.**

도구 오류 두 건은 공식 예제의 5건 초과 조건에 못 미쳤습니다. 인자 오류 두 건은 도구를 호출하기 전에 발생해 tool span이 없었습니다. 두 건 모두 chat span에 오류가 남았습니다. 도구 알림의 임계값을 낮춰도 두 건은 찾을 수 없습니다. 당직자는 같은 시간대의 chat span 오류 메시지를 확인하고, trace가 없으면 호출 측 요청과 응답을 대조하세요. 어느 쪽에도 기록이 없으면 성공 여부를 보류하세요. 규칙을 바꾼 뒤에는 정상 요청과 실패 요청을 다시 넣어 오탐과 누락을 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 무엇을 남길지 | 기본으로 남는 토큰, 지연, 모델, 상태부터 확인. 내용이 꼭 필요하면 먼저 읽기 권한을 확인하고 해당 스페이스에서 필요한 항목만 수집 |
| 토큰 사용량 | chat span의 `gen_ai.usage` 합. `ai.agent` 실행은 workflow usage와 같았음. 이 실험에서 trace에 없었던 `ai.prompt`는 워크플로 단계 기록으로 확인 |
| 실패 알림 | tool span Error만 보면 인자 오류를 놓침. chat span Error와 대화별 토큰을 같이 봄 |
| 임계값 | 성공과 실패를 구분한 대화 표본에서 오탐과 누락을 확인. 공식 예제 값(256,000, 실행 20건)은 그대로 쓰지 않음 |
| 경보 설정 | 같은 행이 반복해서 일치해도 이 실험에서는 경보 하나가 유지됨. 통지 횟수는 동작 설정과 수신 기록으로 따로 확인 |
| trace를 찾을 수 없는 경우 | 없는 커넥터를 지정해 404가 발생한 요청은 호출 측 로그로 확인 |
| dashboard | 사용량과 지연을 확인하고 모델 호출과 에이전트의 오류는 각각 별도 규칙으로 감시 |
