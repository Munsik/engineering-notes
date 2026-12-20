---
title: "Kibana Classic에서 Universal Alerting으로 옮길 때 알림 누락 점검"
description: "같은 조건으로 기존 rule과 새 rule을 함께 실행합니다. 데이터가 끊기거나 복구되는 시점에 상태 전이와 action policy의 실제 전송 결과를 대조합니다."
related:
  - detection/01-trustworthy-alerting
  - detection/03-silencing
  - change/02-change-process
sidebar:
  label: 02. Universal Alerting으로 옮길 때
  order: 2
---

Classic 룰과 Universal Alerting 룰이 같은 사건을 열었는데 한쪽에서만 메시지가 왔습니다. 9.6.0 시험 환경에서 룰이 만든 경보와 알림 동작을 정하는 정책(action policy)을 따로 대조했습니다.

:::note[기준]
- Elastic Cloud Hosted 9.6.0에서 2026년 12월 14일에 서로 다른 두 실험을 했습니다. 첫 실험은 Classic과 나란히 돌린 비교이고, [두 번째 실험](#두-번째-실험)은 08:29부터 frequency, severity 조건, `resolve`, 감시 rule을 본 것입니다. 본문과 캡처의 시각은 UTC입니다. 2026년 12월 20일에 설정 조건과 정책별 실행 이력을 공식 문서와 다시 대조했습니다.
- Universal Alerting은 Elastic Stack 9.6부터 GA입니다. 9.5에서는 experimental이었고 9.6에서 크게 바뀌었습니다. 9.5에서 만든 설정은 9.6 문서 기준으로 다시 확인해야 합니다.
- Elastic Stack에서 Universal Alerting으로 알림을 보내려면 Enterprise license가 필요합니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)). rule과 rule event만 쓰는 것은 이 조건과 별개입니다.
- Classic Alerting 쪽 설계는 [01. 조용한 실패 막기](../01-trustworthy-alerting/)에 있습니다. 첫 실험의 코드와 결과는 [`labs/detection/universal-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/universal-alerting)에, 두 번째 실험은 [`labs/detection/silencing/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing)에 있습니다.
- 로컬 Kibana 9.6.0 환경에서 상태별 이벤트와 로컬 Workflow 수신 건수도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

<span id="무엇이-달라지나"></span>

## Universal Alerting의 변경 사항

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
- `resolve`는 [두 번째 실험](#두-번째-실험)에서 봤습니다. 08:38에 수집이 끊긴 `delta`는 08:40:32 실행에서 `status: no_data` 기록 한 건과 함께 바로 inactive가 됐고, 그 뒤로 rule event가 없었습니다. `on_status_change` 계열 policy는 이 닫힘을 inactive 알림으로 보냈습니다. `ignore`가 `status: recovered`로 닫는 것과 달리 `no_data`가 남으므로, 정상 회복과 수집 단절로 닫힌 것을 나중에 구분할 수 있습니다.

`keep_last`가 거짓 회복은 막지만, 수집이 끊겼다는 사실을 따로 알려 주지는 않습니다. alert 상태가 active에 머물러 있고 status 변화가 없으니, 아래 알림 절의 `on_status_change` policy는 이 alert에 대해 더 이상 아무것도 보내지 않았습니다. 수집 단절을 알아야 하는 서비스라면 `no_data` 기록을 따로 봅니다. 실측에서 조회한 필드(`type`, `status`)로 만든 query입니다.

```esql
FROM .rule-events
| WHERE type == "alert" AND status == "no_data"
| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash
```

이 query로 rule을 하나 더 만들어 두 번째 실험에서 돌려 봤습니다. 끊겼다는 사실은 알려 주지만, 끊긴 상태가 이어지는 동안 alert가 열려 있지는 않았습니다. 결과는 [rule event를 읽는 감시 rule](#rule-event를-읽는-감시-rule)에 있습니다.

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

## 두 번째 실험

첫 실험에서 다루지 못한 네 가지를 같은 날 08:29부터 다시 돌렸습니다. `resolve`, 열린 alert를 다시 알리는 frequency, severity로 고른 policy, `.rule-events`를 읽는 rule입니다. 같은 실험에서 한 ack, snooze, maintenance window는 [03. 알림을 잠시 멈출 때](../03-silencing/)에 따로 정리했습니다.

| 항목 | 설정 |
| --- | --- |
| 서비스 | 다섯 개. 08:31부터 08:55까지 p95가 2,000ms를 넘음. `gamma`는 4,000ms도 넘어 critical. `delta`는 08:38에 수집이 끊김 |
| rule | `notes-96-ua2-main`. 첫 실험과 같은 조건(p95 > 2,000ms), pending 0, recovering 0, `no_data: resolve`, routing tag `notes-96-ua2` |
| action policy | 같은 routing tag에 policy 네 개. 모두 같은 workflow를 호출하고, workflow는 받은 payload를 index에 씀 |
| 감시 rule | `.rule-events`를 읽는 rule 두 개. routing tag 없음 |

| policy | UI의 Notify per, Frequency | API의 `grouping.mode`, `throttle.strategy` |
| --- | --- | --- |
| `rep1` | Alert, Every evaluation | `per_alert`, `every_time` |
| `pst3` | Alert, On status change + repeat at interval 3분 | `per_alert`, `per_status_interval` |
| `int3` | Group(`data.service.name`), At most once every 3분. 08:46:50에 만듦 | `per_field`, `time_interval` |
| `crit` | Alert, On status change. match 조건 `severity: "critical"` | `per_alert`, `on_status_change` |

### 다시 알리기

workflow가 받은 알림의 시각(분)입니다. `i`가 붙은 것은 inactive 알림이고 나머지는 active 알림입니다. 47분에서 50분은 `rep1`을 snooze한 구간이라 비어 있습니다. `beta`는 08:38에 사람이 alert를 닫았고 08:39에 새 alert가 열렸습니다.

| policy | `delta`(08:38에 수집 끊김) | `beta` |
| --- | --- | --- |
| `rep1` Every evaluation | 31부터 39까지 매분, 40i | 31부터 37까지, 39부터 46까지, 51부터 56까지 매분, 57i |
| `pst3` repeat 3분 | 31, 35, 39, 40i | 31, 35, 39, 43, 46, 50, 54, 57i |

- `pst3`의 반복 간격은 3분으로 설정했습니다. `beta`의 active 알림은 08:43과 08:46에 이어 08:50과 08:54에 기록됐습니다. 분 단위로 보면 간격이 3분, 4분, 4분입니다. 초 단위 실행 시각이 없어 간격이 달라진 원인을 이 표에서 읽을 수는 없습니다.
- `delta`는 `pst3`에서 08:39에 active, 08:40에 inactive로 기록됐습니다. 상태가 바뀌자 3분이 지나기 전에 알림이 왔습니다. `rep1`에서는 active가 기록된 분이 9개, inactive가 기록된 분이 1개였습니다.
- [공식 문서](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)는 Alert에도 `At most once every…`를 제시합니다. 이 실험의 ECH 9.6.0에서는 `per_alert`와 `time_interval`을 함께 지정하자 HTTP 400이 돌아왔습니다. 서비스별 제한은 Group으로 설정했습니다. 개별 alert를 주기적으로 다시 알릴 때는 `On status change + repeat at interval`로 시험하세요.

**같은 분에 같은 알림이 두 번 왔을까요?** [수신 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json)에서 `rep1`의 서비스별 수신 분을 세면 19 + 22 + 19 + 10 + 20 = 90입니다. `notified`는 97건입니다. [수집 query](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/08-results.console)는 수신 시각을 [`VALUES`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/values)로 모아 같은 값을 하나로 합칩니다. 저장한 표에는 분까지만 남았고 발송 집계에는 종료 시각이 없습니다. 차이 7건을 중복으로 셀 수 없습니다.

[가상 수신 기록 두 개](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/notifications.py)를 만들어 보니 같은 구간에 호출마다 한 번씩 받았다고 가정해도 08:54에 4건을 받은 경우와 8건을 받은 경우 모두 위 숫자가 나왔습니다. 중복을 판정하려면 시작과 종료 시각을 맞추고 정책, 실행 ID, alert ID와 상태를 수신처의 개별 기록에 연결하세요. 같은 alert의 회복 알림은 새 상태 전환입니다. [두 차례의 추가 집계](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md)에서도 가상의 수신 기록 7건을 1분씩 옮기자 두 합계는 그대로였습니다. 메시지를 실제로 보내지는 않았습니다.

### Group으로 묶은 회복 알림

`int3`는 `data.service.name`별로 묶어 3분에 한 번까지 보내도록 설정했습니다. `alpha`, `beta`, `gamma`는 46, 50, 54분에 active 알림이 기록됐습니다. 08:50까지 알림을 잠시 멈춘 `eps`는 50, 54분에 기록됐습니다.

08:57에 네 서비스의 룰이 회복됐습니다. `int3`의 분 단위 표에는 inactive 표시가 하나 있습니다. [그룹 정책](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)은 같은 필드 값을 가진 alert를 묶어 워크플로를 호출할 수 있습니다. 개별 수신 본문이 없어 여기서 어떤 alert가 한 묶음이었는지는 확인할 수 없습니다.

서비스마다 복구 티켓을 닫아야 한다면 수신 본문에서 alert별로 원래 사건과 연결할 키가 남는지 시험하세요. 연결되지 않는 티켓은 자동으로 닫지 말고 개별 alert 단위로 회복 알림을 받아 다시 대조하세요.

### severity로 고른 policy

`crit`는 `gamma`가 08:31에 열릴 때 한 번 보냈고, 08:57에 회복될 때는 보내지 않았습니다. 그 사이 `.alert-actions`에는 이 policy로 throttled `suppress`가 23건 남았습니다. 회복 event에는 severity가 없어 `severity: "critical"` 조건에 걸리지 않습니다. [Action policy reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)도 회복 중에는 severity가 없어서 severity로 고른 policy는 열린 alert에만 적용된다고 적고 있습니다. critical만 다른 곳으로 보내는 policy를 두면 닫힘은 그 경로로 오지 않으니, 회복을 받는 policy를 하나 더 둡니다.

### rule event를 읽는 감시 rule

`.rule-events`를 query하는 `kind: alert` rule 두 개를 1분마다 돌렸습니다. 하나는 앞 절의 `no_data` 기록을, 하나는 오래 열린 alert를 봅니다.

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua2-meta-nodata
{
  "kind": "alert",
  "metadata": { "name": "notes-96 ua2 no_data watch", "tags": ["notes-96"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "5m" },
  "query": {
    "base": "FROM .rule-events | WHERE rule.id == \"notes-96-ua2-main\" AND status == \"no_data\" | STATS no_data_events = COUNT(*) BY group_hash",
    "breach": { "segment": "WHERE no_data_events > 0" }
  },
  "grouping": { "fields": ["group_hash"] },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "ignore" }
}
```

오래 열린 alert 감시 rule은 lookback 10분에 `type == "alert" AND episode.status == "active"`인 기록을 `group_hash`별로 세고, 8건 이상이면 조건을 만족하게 했습니다.

| 감시 rule | 원래 alert | 감시 alert |
| --- | --- | --- |
| `no_data` 감시 | `delta`, 08:40:32에 `no_data` 한 건 | 08:41:27 pending, 08:42:28 active, 08:46:30 recovering, 08:47:29 inactive |
| 오래 열린 alert 감시 | 네 서비스, 08:31에 열려 08:57에 닫힘 | 08:38:39 pending, 08:39:38 active, 08:59:38 recovering, 09:00:40 inactive |

- `state_transition`을 생략하면 pending 1, recovering 1로 동작했습니다.
- `kind: alert` rule은 `recovery`와 `no_data`를 생략할 수 없었습니다. 둘 없이 만들면 400(`Alert rules must set both recovery and no_data.`)입니다.
- `no_data` 감시 alert는 `delta`가 계속 데이터를 보내지 않는데도 7분 만에 닫혔습니다. `resolve`도 첫 실험의 `keep_last`도 `no_data`를 한 번만 남기므로, lookback 5분이 지나면 조건이 풀립니다. 이 rule은 끊겼다는 사실을 한 번 알리는 용도로 씁니다. 받는 쪽에서는 open 알림이 오면 사람이 볼 일을 만들고, 감시 alert가 닫힌 것을 수집이 돌아온 것으로 읽지 않습니다.
- 감시 alert는 `group_hash`로 묶입니다. 이번 실측에서 `.rule-events`의 `data.*`는 ES|QL로 읽히지 않아 서비스 이름으로 묶을 수 없었습니다. 알림을 받은 쪽은 hash로 원래 alert를 찾아야 합니다.
- `beta`는 08:38에 사람이 닫고 새 alert가 열렸는데, 오래 열린 alert 감시에서는 한 alert로 이어졌습니다. `group_hash`로 세면 episode가 바뀐 것은 구분되지 않습니다.
- 감시 룰도 어느 정책이 받을지 정하고 라우팅 태그를 확인합니다. 매칭되지 않은 기록이 있다면 먼저 룰 ID로 나눠 봅니다. 같은 시간대의 다른 룰도 함께 집계될 수 있습니다.

### event log와 `.alert-actions`의 건수

08:29 UTC부터 집계한 [두 번째 실험의 저장 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json)에서 `alert_actions_counts_since_0829`를 정책별로 더했습니다.

| 기록 | 정책별 건수 | 합계와 해석 |
| --- | --- | --- |
| `fire` | 1 + 19 + 36 + 97 | 153건, alert 단위 |
| `notified` | 1 + 16 + 36 + 97 | 150건, workflow 호출 단위 |
| `suppress` 중 throttled | 23 + 32 + 74 | 129건, ack 등 다른 억제 사유 제외 |

차이는 모두 `int3`에서 나왔습니다. `fire` 19건과 `notified` 16건입니다. 네 alert를 한 번에 보냈다면 차이가 3건이 되지만, 두 개씩 세 번 묶어도 차이는 같습니다. 3건이 누락됐다고 판단하거나 특정 회복 알림에 차이를 귀속하려면 개별 수신 기록이 필요합니다.

[실행 이력](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)은 정책별 dispatcher 실행 단위입니다. 같은 구간의 실행별 원본과 `unmatched` 합계는 요약에 없어 두 기록의 비율을 계산하지 않았습니다. [별도 로컬 시험](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)에서는 `unmatched` 10건이 모두 `notes-96-ua-ignore`에서 나왔습니다. [억제 사유 확인](../03-silencing/)으로 이어집니다.

## 옮기는 순서

아래는 이번 실측을 바탕으로 제가 쓰는 순서입니다.

1. Classic rule 목록을 rule type별로 나눕니다. ES|QL로 옮길 수 있는 rule, 알림 없이 기록만 하는 rule(signal 후보), Classic에 남길 rule(Anomaly Detection rule처럼 rule type 고유의 기능에 기대는 것)로 나눕니다.
2. workflow와 connector를 먼저 만들고 수동 실행으로 받는 쪽까지 확인합니다. 그다음 action policy, 마지막에 rule을 만듭니다. 수신 경로가 준비되기 전에 룰을 켜면 첫 알림을 놓칠 수 있습니다.
3. 새 rule을 Classic rule과 나란히 돌립니다. `.rule-events`와 Classic의 `.alerts-*`를 같은 시간 범위로 놓고 alert가 열리고 닫히는 시각을 비교합니다. alert delay 숫자는 위 표처럼 하나 차이가 납니다.
4. Policy history나 event log에서 Failed와 `unmatched`가 없는지 봅니다. 문제가 생긴 상태를 한 번은 일부러 만들어 open 알림까지 받아 봅니다. 회복 알림만 보고 통과시키면 이번 실측의 문제를 놓칩니다.
5. 오래 열린 alert를 다시 알려야 하면 Notify per Alert에서 `On status change + repeat at interval`을 시험합니다. 설정한 간격과 실제 수신 간격을 비교합니다. critical만 따로 보내는 policy를 두면 회복 알림은 그 경로로 오지 않으니 회복을 받는 policy를 함께 둡니다([다시 알리기](#다시-알리기), [severity로 고른 policy](#severity로-고른-policy)).
6. 확인이 끝난 Classic rule을 끕니다.

rule, action policy, workflow는 API key로 실행됩니다([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)). 만든 사람의 권한이 바뀌거나 key가 무효가 되면 Failed의 `missing_api_key`로 나타납니다. Classic rule의 API key 관리는 [변경 관리 05](../../change/05-kibana-objects/#rule과-api-key)에 있습니다. 이번 실험에서도 rule과 policy를 만들 때 Kibana가 내부 API key를 만들었습니다.

Universal Alerting을 켜면 Observability의 Alerts 화면이 두 시스템의 alert를 함께 보여 주는 새 화면으로 바뀝니다. Classic만 보던 예전 화면이 필요하면 space 설정 `alerting:v1:showV1ObservabilityAlertsTable`을 켭니다([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)).

## 상태 변화와 수신 건수가 달랐습니다

9.6.0에서 1분 주기와 2분 조회 범위로 고부하와 정상 구간을 두 서비스에 차례로 만들었습니다. 그룹별 `breached / recovered` 이벤트는 두 번 모두 keep_last 4/2, ignore 4/1, signal 4/0이었습니다. keep_last에만 라우팅 태그를 붙였습니다.

`on_status_change`인데도 그룹마다 첫 두 breached와 두 recovered에 각각 발송 기록이 남았습니다. 나머지 두 번은 억제됐습니다. 그룹별 `fire` 4건과 `notified` 4건은 같은 발송의 두 단계입니다. Workflow가 로컬 index에 쓴 영수증은 총 8건으로, 그룹 ID가 없어 전체 수만 대조했습니다. 상태 전환 한 번에 한 건이라고 가정하지 말고 실제 수신 기록을 확인하세요. 중복 대응 비용이 크면 그룹과 사건 단위로 중복을 걸러 내세요. 외부 메일 전송과 반복 발송의 내부 원인은 확인하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## 같은 그룹에 네 번 통지된 이유

9.6.0에서 두 룰에 같은 서비스별 p95 입력과 `keep_last`, `per_alert`, `on_status_change`를 적용했습니다. pending과 recovering 횟수만 바꿨습니다. 아래는 각 회차에 **Workflow가 실제로 받은 상태**를 원인 이벤트 시각 순으로 정렬한 결과입니다.

| pending / recovering | 1회 | 2회 |
| --- | --- | --- |
| 1 / 1 | pending → active → recovering → inactive | pending → active → recovering → inactive |
| 0 / 0 | active → inactive | active → inactive |

그룹 ID는 4개였고 Workflow가 저장한 문서는 12건이었습니다. `payload.id`가 같아도 상태는 바뀌었습니다. 룰과 그룹별로 이벤트 시각을 `fire`와 연결하고 그룹 ID와 상태를 `notified` 및 수신 문서와 대조하니 각 전환에 한 건씩 대응했습니다. 이 실험에서는 중복 재시도 없이도 4건이 설명됩니다. 이전 실험의 내부 원인까지 확정할 수는 없습니다.

수신량이 많으면 [상태 전환](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)과 전송 재시도를 분리해 보세요. 담당자 호출이 목적이라면 Workflow에서 active만 전달하고 복구는 별도 처리하세요. 발송 건수가 줄어도 장애 탐지가 더 정확하다는 뜻은 아닙니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**새 룰로 전환하기 전에 같은 사건으로 두 룰을 나란히 실행하세요.**

같은 입력에 상태 전환 설정을 다르게 적용한 두 룰에서 그룹별 수신 기록이 각각 네 건과 두 건이었습니다. 수집이 끊겼다가 복구되는 구간까지 같은 시간 범위로 놓고, 룰의 상태 전환마다 수신처에 어떤 기록이 남았는지 대조하세요. 필요한 통지를 확인할 수 없다면 기존 룰을 유지하세요.

</aside>

| 질문 | 기준 |
| --- | --- |
| alert delay를 어떻게 옮기나 | Classic `alert_delay.active: N`은 Universal `pending.count: N-1`과 같은 시점에 alert를 엽니다 |
| 닫힐 때 흔들리면 | recovering count보다 recovery 조건(`recovery.strategy: condition`)으로 여유를 둡니다 |
| 수집이 끊길 수 있는 데이터면 | `keep_last`로 거짓 회복을 막고, `no_data` 기록을 따로 봅니다 |
| 끊기면 닫혀도 되는 데이터면 | `resolve`. 큐 길이처럼 비면 정상인 경우. 닫힐 때 `no_data`가 남아 회복과 구분됩니다 |
| 알릴 필요가 없는 조건이면 | `kind: signal` |
| 알림이 왜 안 왔나 | alert의 Policy history에서 Failed, Throttled를 보고, policy에 걸리지 않았으면 event log의 `unmatched`를 봅니다 |
| 오래 열린 alert를 다시 알리려면 | Alert 단위로 `On status change + repeat at interval`을 설정하고 반복 알림과 회복 알림을 각각 대조합니다 |
| critical만 따로 보내면 | 회복 event에는 severity가 없어 그 policy로는 닫힘이 오지 않습니다. 회복을 받는 policy를 함께 둡니다 |
| 수집 단절을 알리려면 | `.rule-events`의 `no_data`를 읽는 rule. 한 번 알리고 lookback이 지나면 닫힙니다 |
| 옮긴 뒤 무엇을 확인하나 | open 알림까지 실제로 받는지. 회복 알림만으로는 부족합니다 |
