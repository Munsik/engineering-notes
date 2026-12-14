---
title: "Classic Alerting에서 Universal Alerting으로 옮길 때: 알림이 조용히 빠지는 곳"
description: Stack 9.6에서 GA가 된 Kibana Universal Alerting으로 rule을 옮길 때 Classic Alerting과 무엇이 다르게 동작하는지 정리합니다. Elastic Cloud Hosted 9.6.0에서 같은 조건의 Classic rule과 Universal Alerting rule을 나란히 돌려 상태 전이, 데이터가 끊긴 서비스의 처리, action policy와 workflow의 알림 결과를 실측했습니다.
sidebar:
  label: 02. Universal Alerting으로 옮길 때
  order: 2
---

Stack 9.6에서 Universal Alerting이 GA가 됐습니다. Elastic Cloud Hosted 9.6.0에서는 기본으로 켜져 있고, Observability의 Alerting 메뉴가 새 화면으로 바뀝니다. 기존 Classic rule은 그대로 돕니다.
옮기는 일은 rule을 다시 쓰는 것보다 알림 경로를 다시 설계하는 일에 가깝습니다. Universal Alerting에서는 rule이 알림을 보내지 않고, action policy가 workflow를 호출해 알림을 보냅니다. 이 연결이 하나라도 어긋나면 alert는 화면에 열려 있는데 받는 쪽에는 아무것도 오지 않습니다.
아래는 같은 데이터에 Classic rule과 Universal Alerting rule을 나란히 걸어 두고, 어디서 동작이 달라지고 어디서 알림이 빠지는지 확인한 결과입니다.

:::note[기준]
- Elastic Cloud Hosted 9.6.0에서 2026년 12월 14일에 실측했습니다. 본문과 캡처의 시각은 UTC입니다. 공식 문서는 같은 날 다시 확인했습니다.
- Universal Alerting은 Elastic Stack 9.6부터 GA입니다. 9.5에서는 experimental이었고 9.6에서 크게 바뀌었습니다. 9.5에서 만든 설정은 9.6 문서 기준으로 다시 확인해야 합니다.
- Elastic Stack에서 Universal Alerting으로 알림을 보내려면 Enterprise license가 필요합니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)). rule과 rule event만 쓰는 것은 이 조건과 별개입니다.
- Classic Alerting 쪽 설계는 [01. 조용한 실패 막기](../01-trustworthy-alerting/)에 있습니다. 실험 코드와 결과는 [`labs/detection/universal-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/universal-alerting)에 있습니다.
:::

## 무엇이 달라지나

Universal Alerting은 다섯 가지로 나뉩니다. 사람이 만드는 것은 rule, action policy, workflow이고, rule event와 alert는 Kibana가 rule 결과로 만듭니다([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)).

```mermaid
flowchart LR
  R["rule<br/>ES|QL, 1분마다"] --> E[".rule-events<br/>매 실행 결과를 append"]
  E -->|"kind: alert"| A["alert<br/>pending, active, recovering, inactive"]
  E -->|"kind: signal"| S["기록만 남김<br/>Alerts 화면에 없음"]
  A --> P["action policy<br/>eligibility, scope, frequency"]
  P --> W["workflow"]
  W --> C["메신저, 메일, 티켓"]
```

| 항목 | Classic Alerting | Universal Alerting |
| --- | --- | --- |
| rule 정의 | rule type을 고르고 parameter를 채움 | ES\|QL query. 문서 기준 Threshold Alert rule builder도 있음 |
| 결과 저장 | `.alerts-*` 문서를 제자리에서 갱신 | `.rule-events`에 실행마다 새 문서를 추가. 덮어쓰지 않음 |
| 알림 | rule마다 action을 붙임 | action policy가 routing tag로 rule을 고르고 workflow를 호출 |
| alert를 열기 전 지연 | alert delay(`alert_delay.active`) | pending 상태(`state_transition.pending.count`) |
| 닫기 전 지연 | 없음. `alert_delay`에는 `active`만 있음 | recovering 상태(`state_transition.recovering.count`) |
| 데이터가 끊긴 group | rule type마다 다름 | `no_data.strategy`: `keep_last`, `resolve`, `ignore`(기본값) |
| 알리지 않고 남기기 | 없음 | `kind: signal` |
| severity | rule type마다 다름 | query 결과의 `severity` column |

Classic rule을 Universal Alerting rule로 바꿔 주는 기능은 9.6 문서에서 찾지 못했습니다. rule을 만드는 경로는 ES|QL 편집기, rule builder, Discover의 query, Agent Builder입니다([Create a rule](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/create-a-rule)). 옮길 rule마다 ES|QL로 다시 씁니다.

## 실험 구성

서비스 세 개의 응답 시간을 10초마다 쓰고, 그중 둘에 문제를 넣었습니다. T0는 07:08입니다.

| 서비스 | 상황 | 시각 |
| --- | --- | --- |
| `checkout` | p95가 2,000ms를 넘음. 07:15부터 4분은 4,000ms도 넘음 | 07:11부터 07:23 |
| `inventory` | p95가 2,000ms를 넘다가 07:20에 수집이 끊김 | 07:11부터 07:20, 이후 데이터 없음 |
| `payment` | 정상 | 계속 |

rule 네 개는 모두 1분마다 실행되고, 최근 2분의 `latency_ms` p95를 `service.name`별로 계산해 2,000ms를 넘으면 조건을 만족한 것으로 봅니다. 07:13에 만들었습니다.

| rule | 종류 | 다른 설정 |
| --- | --- | --- |
| `notes-96-ua-keep` | Universal, `kind: alert` | pending 1, recovering 1, `no_data: keep_last`, routing tag `notes-96-route` |
| `notes-96-ua-ignore` | Universal, `kind: alert` | pending 0, recovering 0, `no_data: ignore`, routing tag 없음 |
| `notes-96-ua-signal` | Universal, `kind: signal` | 기록만 |
| `notes-96-classic-esql` | Classic ES query(ES\|QL) | `alert_delay.active: 2`, action 없음 |

Universal Alerting rule의 query는 아래와 같습니다. `severity` column을 query에서 만들면 alert의 severity가 됩니다([Severity](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-a-rule)).

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua-keep
{
  "kind": "alert",
  "metadata": { "name": "notes-96 latency keep_last", "tags": ["notes-96"], "routing_tags": ["notes-96-route"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "2m" },
  "query": {
    "base": "FROM notes-96-ua-lat | STATS p95_latency_ms = PERCENTILE(latency_ms, 95), docs = COUNT(*) BY service.name | EVAL severity = CASE(p95_latency_ms >= 4000, \"critical\", p95_latency_ms >= 2000, \"high\", \"low\")",
    "breach": { "segment": "WHERE p95_latency_ms > 2000" }
  },
  "grouping": { "fields": ["service.name"] },
  "state_transition": { "pending": { "count": 1 }, "recovering": { "count": 1 } },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "keep_last" }
}
```

알림은 action policy 하나가 `notes-96-route` routing tag가 붙은 rule의 alert를 받아 workflow를 호출하게 했습니다. workflow는 받은 payload를 `notes-96-ua-notify` index에 그대로 쓰는 것으로, 받는 쪽에 무엇이 도착했는지 기록하는 용도입니다.

```json
PUT kbn:/api/alerting/v2/action_policies/notes-96-ua-policy
{
  "name": "notes-96 ua policy",
  "destinations": [{ "type": "workflow", "id": "workflow-notes96-ua-notify" }],
  "matcher": { "tags": ["notes-96-route"] },
  "grouping": { "mode": "per_alert" },
  "throttle": { "strategy": "on_status_change" }
}
```

workflow는 rule과 policy보다 3분 늦은 07:16에 만들어졌습니다. 처음 보낸 생성 요청이 9.6에서 bulk API로 바뀐 `POST /api/workflows`로 가서 400으로 실패했고, 단건 API(`POST /api/workflows/workflow`)로 다시 만들었기 때문입니다. action policy는 아직 없는 workflow ID를 가리킨 채로 저장됐습니다. 의도한 순서는 아니었지만, 운영에서 workflow를 지우거나 ID를 바꿨을 때와 같은 상황이라 결과를 그대로 기록했습니다.

## 상태 전이: pending과 recovering

`.rule-events`에서 `checkout` group의 실행 결과를 시간 순으로 모은 결과입니다. `episode.status`가 alert의 상태입니다.

| 시각 | `notes-96-ua-keep`(pending 1, recovering 1) | `notes-96-ua-ignore`(0, 0) | Classic(`alert_delay.active: 2`) |
| --- | --- | --- | --- |
| 07:13 | pending | active | 조건 만족, alert 없음 |
| 07:14 | active | active | alert 시작(07:14:27) |
| 07:15에서 07:24 | active | active | active |
| 07:25 | recovering | inactive | recovered(07:25:27) |
| 07:26 | inactive | | |

- Classic의 `alert_delay.active: 2`와 Universal의 `pending.count: 1`은 같은 결과를 냅니다. 둘 다 조건을 두 번 연속 만족한 두 번째 실행에서 alert를 엽니다. 숫자가 하나 차이 나므로 옮길 때 그대로 복사하지 않습니다.
- `recovering.count: 1`은 조건이 처음 풀린 실행을 recovering으로 두고, 다음 실행에서 inactive로 닫습니다. Classic에는 닫기 전 지연이 없어서 조건이 풀린 첫 실행에서 recovered가 됩니다.
- `pending.count: 0`, `recovering.count: 0`이면 pending과 recovering 없이 바로 active와 inactive로 갑니다.

[recovery 문서](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery)는 recovering 지연이 flapping을 줄이지는 못한다고 적고 있습니다. recovering 중에 조건을 다시 만족하면 active로 돌아가기 때문입니다. 값이 기준선 근처에서 오가는 rule은 recovery 조건을 따로 두어 기준선보다 충분히 내려와야 닫히게 합니다(`recovery.strategy: condition`).

severity는 같은 alert 안에서 바뀝니다. `checkout` alert는 high 6번, critical 6번 기록됐고 episode는 하나였습니다. alert 화면의 Alert series에서 Lifecycle과 Severity 막대로 그 변화를 볼 수 있습니다.

![Universal Alerting alert 상세의 Overview 탭. Trend에 checkout의 p95가 2,000ms 기준선 위에 있다가 07:25에 끝나고, Alert series의 Lifecycle 막대가 pending, active, recovering 순으로, Severity 막대가 high에서 critical로 갔다가 다시 high로 바뀝니다.](../../../assets/detection/ua-alert-overview.jpg)

## 데이터가 끊긴 서비스

`inventory`는 조건을 만족하던 중에 데이터가 끊겼습니다. 같은 상황을 세 rule이 다르게 처리했습니다.

| rule | 07:21까지 | 07:22 이후 |
| --- | --- | --- |
| `notes-96-ua-ignore`(`no_data: ignore`) | active | 07:22에 inactive, `status: recovered` |
| `notes-96-ua-keep`(`no_data: keep_last`) | active | 07:22에 `status: no_data` 1건, alert는 active 그대로. 이후 rule event 없음 |
| Classic | active | 07:22:27에 recovered |

- `ignore`는 기본값입니다. 데이터가 없어 조건을 만족하지 않는 것을 회복으로 봅니다. Classic ES query rule도 같습니다. 수집이 끊긴 서비스가 정상이 된 것처럼 닫힙니다.
- `keep_last`는 group이 사라지면 presence query로 데이터가 있는지 다시 보고, 없으면 마지막 상태를 유지합니다([No-data handling](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)). 실측에서 `inventory` alert는 07:22의 `no_data` 기록 한 건 뒤로 새 rule event가 없었고, 실험이 끝날 때까지 Alerts 화면에 Active로 남았습니다.
- `resolve`는 데이터가 없으면 recovering을 거치지 않고 바로 닫습니다. 이번에는 실측하지 않았습니다.

`keep_last`가 거짓 회복은 막지만, 수집이 끊겼다는 사실을 따로 알려 주지는 않습니다. alert 상태가 active에 머물러 있고 status 변화가 없으니, 아래 알림 절의 `on_status_change` policy는 이 alert에 대해 더 이상 아무것도 보내지 않았습니다. 수집 단절을 알아야 하는 서비스라면 `no_data` 기록을 따로 봅니다. 실측에서 조회한 필드(`type`, `status`)로 만든 query입니다.

```esql
FROM .rule-events
| WHERE type == "alert" AND status == "no_data"
| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash
```

이 query를 주기적으로 볼지, 이 query로 rule을 하나 더 만들지는 정하지 않았습니다. `.rule-events`를 rule의 입력으로 쓰는 것은 문서가 안내하는 방식이지만([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)), 이번에 rule로 만들어 확인하지는 않았습니다(확인 필요).

## 알림: action policy와 workflow

받는 쪽 index에 남은 알림은 두 건뿐이었습니다.

| 시각 | alert | payload의 `alert_status` |
| --- | --- | --- |
| 07:25:29 | `notes-96-ua-keep`의 `checkout` | `recovering` |
| 07:26:30 | `notes-96-ua-keep`의 `checkout` | `inactive` |

`checkout`이 문제를 일으킨 12분 동안 "문제가 생겼다"는 알림은 한 번도 오지 않았고, 끝났다는 알림만 두 번 왔습니다. `inventory`에 대해서는 아무것도 오지 않았습니다. alert 상세의 Policy history 탭에 이유가 남아 있습니다.

![Universal Alerting alert 상세의 Policy history 탭. 07:13:31과 07:14:26에 Failed와 workflow_not_found가, 07:15:26과 07:16:28에 Throttled가 보입니다.](../../../assets/detection/ua-policy-history.jpg)

| 시각 | outcome | 그때 alert 상태 |
| --- | --- | --- |
| 07:13:31 | Failed, `workflow_not_found` | pending |
| 07:14:26 | Failed, `workflow_not_found` | active |
| 07:15:26에서 07:24:27, 10번 | Throttled | active |
| 07:25:27 | Dispatched | recovering |
| 07:26:27 | Dispatched | inactive |

- 실패한 호출은 다시 시도되지 않았습니다. workflow가 07:16에 생긴 뒤에도 active 알림은 나가지 않았습니다.
- `on_status_change`는 status가 바뀔 때만 workflow를 호출합니다. 07:15부터는 status가 그대로라 Throttled였고, 다음 호출은 07:25에 recovering으로 바뀐 뒤였습니다. 실측에서는 pending, active, recovering, inactive로 바뀔 때마다 한 번씩 호출을 시도했습니다.
- severity가 high에서 critical로 바뀐 것은 새 알림을 만들지 않았습니다. 문서도 이미 적용된 policy는 severity 변화로 다시 호출되지 않는다고 적고 있습니다. 다른 policy의 scope에 새로 들어가면 그 policy는 호출됩니다([About action policies](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)).
- `inventory`도 07:13:31과 07:14:26에 같은 이유로 Failed였고, 07:22:30까지 Throttled가 이어진 뒤로는 기록이 없습니다. `keep_last`로 active에 머문 alert는 status가 바뀌지 않으니 policy가 다시 호출될 일이 없습니다.
- recovering과 inactive 알림 payload의 `alerts[].data`는 비어 있었습니다. 회복 알림에 p95 같은 값을 넣어 보내려면 workflow 쪽에서 따로 조회해야 합니다.

Failed의 이유는 `workflow_not_found` 말고도 `missing_api_key`, `workflow_disabled`, `schedule_error`, `license_not_supported`가 있습니다([Review action policy execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)). Execution history 화면은 최근 24시간만 보여 줍니다. 더 길게 보거나 감시 rule을 만들려면 event log를 봅니다. 이번 실측에서는 아래 형태의 query로 `dispatch_failed`, `throttled`, `dispatched`, `unmatched` 기록을 확인했습니다.

```esql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting_v2" AND @timestamp > NOW() - 1 hour
| STATS n = COUNT(*), first_seen = MIN(@timestamp), last_seen = MAX(@timestamp) BY event.action
```

`unmatched`는 07:13:31부터 07:25:32까지 13건이었습니다. routing tag가 없는 `notes-96-ua-ignore`의 alert가 열려 있던 구간과 같습니다. 어떤 policy에도 걸리지 않은 alert는 Execution history에 나오지 않고 이 기록으로만 남습니다. 옮긴 rule에 routing tag를 빠뜨리면 이렇게 조용히 지나갑니다.

## 알리지 않고 남기는 rule

`kind: signal` rule은 조건을 만족한 행을 `.rule-events`에 `type: signal`로 남기기만 합니다. 실측에서 `checkout` 12건, `inventory` 9건이 남았고, episode와 severity는 없었습니다. Alerts 화면에 나오지 않고 action policy의 대상도 아닙니다.

Classic에서는 "알림은 필요 없고 기록만 보고 싶은" 조건도 action 없는 rule로 만들어 alert 화면을 채우곤 했습니다. 옮길 때 이런 rule은 signal로 바꾸면 Alerts 화면과 알림 경로가 깨끗해집니다. 조건을 만족한 기록은 Discover나 dashboard에서 ES|QL로 봅니다.

## 옮기는 순서

아래는 이번 실측을 바탕으로 제가 쓰는 순서입니다.

1. Classic rule 목록을 rule type별로 나눕니다. ES|QL로 옮길 수 있는 rule, 알림 없이 기록만 하는 rule(signal 후보), Classic에 남길 rule(Anomaly Detection rule처럼 rule type 고유의 기능에 기대는 것)로 나눕니다.
2. workflow와 connector를 먼저 만들고 수동 실행으로 받는 쪽까지 확인합니다. 그다음 action policy, 마지막에 rule을 만듭니다. 순서가 바뀌면 실측처럼 첫 알림이 빠집니다.
3. 새 rule을 Classic rule과 나란히 돌립니다. `.rule-events`와 Classic의 `.alerts-*`를 같은 시간 범위로 놓고 alert가 열리고 닫히는 시각을 비교합니다. alert delay 숫자는 위 표처럼 하나 차이가 납니다.
4. Policy history나 event log에서 Failed와 `unmatched`가 없는지 봅니다. 문제가 생긴 상태를 한 번은 일부러 만들어 open 알림까지 받아 봅니다. 회복 알림만 보고 통과시키면 이번 실측의 문제를 놓칩니다.
5. 오래 열려 있는 alert를 다시 알려야 하면 frequency를 `On status change + repeat at interval`이나 `At most once every…`로 바꿉니다([Action policy reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)). severity가 올라갈 때 알려야 하면 `severity: "critical"` scope의 policy를 따로 둡니다. 둘 다 이번에는 문서 기준으로만 적었습니다.
6. 확인이 끝난 Classic rule을 끕니다.

rule, action policy, workflow는 API key로 실행됩니다([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)). 만든 사람의 권한이 바뀌거나 key가 무효가 되면 Failed의 `missing_api_key`로 나타납니다. Classic rule의 API key 관리는 [변경 관리 05](../../change/05-kibana-objects/#rule과-api-key)에 있습니다. 이번 실험에서도 rule과 policy를 만들 때 Kibana가 내부 API key를 만들었습니다.

Universal Alerting을 켜면 Observability의 Alerts 화면이 두 시스템의 alert를 함께 보여 주는 새 화면으로 바뀝니다. Classic만 보던 예전 화면이 필요하면 space 설정 `alerting:v1:showV1ObservabilityAlertsTable`을 켭니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)).

## 판단 기준 요약

| 질문 | 기준 |
| --- | --- |
| alert delay를 어떻게 옮기나 | Classic `alert_delay.active: N`은 Universal `pending.count: N-1`과 같은 시점에 alert를 엽니다 |
| 닫힐 때 흔들리면 | recovering count보다 recovery 조건(`recovery.strategy: condition`)으로 여유를 둡니다 |
| 수집이 끊길 수 있는 데이터면 | `keep_last`로 거짓 회복을 막고, `no_data` 기록을 따로 봅니다 |
| 끊기면 닫혀도 되는 데이터면 | `resolve`(문서 기준). 큐 길이처럼 비면 정상인 경우 |
| 알릴 필요가 없는 조건이면 | `kind: signal` |
| 알림이 왜 안 왔나 | alert의 Policy history에서 Failed, Throttled를 보고, policy에 걸리지 않았으면 event log의 `unmatched`를 봅니다 |
| 오래 열린 alert를 다시 알리려면 | `on_status_change`는 다시 알리지 않습니다. repeat interval이나 `At most once every…`를 씁니다 |
| 옮긴 뒤 무엇을 확인하나 | open 알림까지 실제로 받는지. 회복 알림만으로는 부족합니다 |
