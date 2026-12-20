---
title: "Kibana 알림 중지 방법 비교와 maintenance window 종료 후 동작"
description: "알림 한 건과 정책 전체 중 어느 범위를 멈출지 먼저 정합니다. 점검 중 발생한 alert가 종료 후에도 지속될 때 다시 통지되는지 시험합니다."
related:
  - detection/02-universal-alerting
  - change/02-change-process
  - detection/01-trustworthy-alerting
sidebar:
  label: 03. 알림을 잠시 멈출 때
  order: 3
---

배포 중인 서비스만 한 시간 동안 조용히 하고 싶습니다. 같은 공간의 다른 서비스에서 장애가 나면 통지가 올까요? 점검이 끝나도 계속 열려 있는 경보가 어떻게 처리되는지도 방법을 고르는 기준입니다.

:::note[기준]
- Elastic Cloud Hosted 9.6.0에서 2026년 12월 14일에 실측했습니다. [02의 두 번째 실험](../02-universal-alerting/#두-번째-실험)과 같은 rule과 action policy를 썼고, maintenance window 실험은 09:22부터, alert snooze가 새로 열린 alert까지 멈추는지와 Indefinitely, Unsnooze가 남기는 기록은 11:33부터, window 안에서 닫힌 alert의 회복 알림을 `group_hash` scope로 멈추는지는 14:27부터 따로 돌렸습니다. 본문 시각은 UTC입니다. 공식 문서는 같은 날 다시 확인했습니다.
- Universal Alerting과 maintenance window의 Universal Alerting 적용은 Elastic Stack 9.6부터 GA입니다([Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)).
- Classic rule에는 connector를 붙이지 않았습니다. 그래서 Classic 쪽은 알림이 갔는지는 보지 못했고, 기록에 무엇이 남는지만 봤습니다.
- 실험 코드와 결과는 [`labs/detection/silencing/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing)에 있습니다.

점검 구간(Maintenance Windows)은 Platinum과 Enterprise에 표시됩니다. Universal Alerting에서 실제로 통지를 보내는 권한과 구별하세요. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
:::

[핵심 판단](#key-takeaway)

## 다섯 가지 방법

[Reduce notification noise](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise) 문서는 Universal Alerting에서 알림을 줄이는 방법으로 acknowledge, snooze, resolve, action policy snooze, maintenance window를 듭니다. 문서 기준으로 dispatcher는 멈춘 alert를 policy를 보기 전에 걸러 냅니다. 실측에서 확인한 범위와 끝나는 방식은 이렇습니다.

| 방법 | 멈추는 대상 | 끝나는 방식 | `.alert-actions`에 남는 것 |
| --- | --- | --- | --- |
| acknowledge | alert 하나 | 사람이 unack할 때까지. 만료 없음 | `ack`, `unack` 각 1건. 건너뛴 실행마다 `suppress`(reason `ack`) |
| resolve | alert 하나를 닫음 | 바로 닫힘. 조건이 계속 맞으면 다음 실행에 새 alert | `deactivate` 1건, `suppress`(reason `deactivate`) |
| alert snooze | 같은 series(`group_hash`)의 alert. snooze 뒤 새로 열린 alert 포함 | 정한 시각에 저절로 풀리거나 Unsnooze로 풂. Indefinitely는 Unsnooze해야 풀림 | `snooze` 1건(`expiry`에 끝나는 시각, Indefinitely면 null). 건너뛴 실행마다 `suppress`(reason `snooze`). 저절로 풀릴 때는 기록 없음, Unsnooze하면 `unsnooze` 1건 |
| action policy snooze | policy 하나. 그 policy로 가는 모든 alert | 정한 시각에 저절로 풀림 | 없음. event log에도 없음 |
| maintenance window | V2 적용 여부와 scope KQL을 확인. 생략 시 아래 결과 참고 | 일정이 끝나면 풀림 | 건너뛴 실행마다 `suppress`(reason `maintenance_window:<id>`) |

event log(`.kibana-event-log-*`)의 `alerting_v2` 기록에는 ack, snooze, maintenance window로 건너뛴 내역이 없었습니다. 멈춤의 흔적을 찾을 곳은 `.alert-actions`입니다. policy snooze만은 어디에도 남지 않아서, policy 자체의 `snoozed_until`을 봐야 합니다([잊은 멈춤 찾기](#잊은-멈춤-찾기)).

## 실험 구성

rule `notes-96-ua2-main`은 다섯 서비스의 p95가 2,000ms를 넘으면 alert를 엽니다. 08:31부터 08:56까지 다섯 서비스 모두 기준을 넘었고, `delta`는 08:38에 수집이 끊겨 08:40에 닫혔습니다. 같은 routing tag에 action policy 네 개를 걸었고, 그중 이 글에서 보는 것은 둘입니다.

- `rep1`: Alert 단위, Every evaluation. 매 실행마다 보내므로 몇 분이 비었는지가 바로 보입니다.
- `pst3`: Alert 단위, On status change + repeat at interval 3분. 운영에서 많이 쓸 설정입니다.

workflow는 받은 payload를 index에 쓰게 해서, 알림이 간 시각을 초 단위로 셌습니다. 각 멈춤은 다른 서비스에 걸었습니다.

| 시각 | 한 일 | 대상 |
| --- | --- | --- |
| 08:38:20 | acknowledge | `alpha` alert |
| 08:38:30 | resolve | `beta` alert |
| 08:41에서 08:45 | maintenance window(scope KQL로 `gamma`만) | `gamma` |
| 08:42:02 | unack | `alpha` alert |
| 08:44:22 | alert snooze, 6분 | `eps` alert |
| 08:47:16 | action policy snooze, 08:51까지 | `rep1` policy |

<span id="무엇이-멈추고-언제-다시-알리나"></span>

## 중지 범위와 알림 재개 시점

workflow가 받은 알림의 시각(분)입니다. `i`는 inactive 알림입니다.

| 서비스 | 멈춤 | `rep1` Every evaluation | `pst3` repeat 3분 |
| --- | --- | --- | --- |
| `alpha` | ack 08:38, unack 08:42 | 31에서 37, 42에서 46, 51에서 56, 57i | 31, 35, 42, 46, 50, 54, 57i |
| `beta` | resolve 08:38 | 31에서 37, 39에서 46, 51에서 56, 57i | 31, 35, 39, 43, 46, 50, 54, 57i |
| `gamma` | maintenance window 08:41에서 08:45 | 31에서 40, 45, 46, 51에서 56, 57i | 31, 35, 39, 45, 49, 53, 57i |
| `eps` | alert snooze 08:44에서 08:50 | 31에서 43, 51에서 56, 57i | 31, 35, 39, 43, 50, 54, 57i |

`rep1`의 47분에서 50분은 모든 서비스가 비어 있습니다. 이 구간은 policy snooze입니다.

### acknowledge

`alpha`는 ack한 08:38부터 08:41까지 두 policy 모두 받지 못했습니다. `pst3`는 39분에 보낼 차례였는데 건너뛰었습니다. 08:42:02에 unack하자 그 분 실행에서 두 policy가 바로 보냈습니다. `pst3`는 3분 간격을 다시 세지 않고 밀린 알림을 바로 보냈습니다. `.alert-actions`에는 ack로 건너뛴 기록이 4건(38분에서 41분) 남았습니다.

ack는 alert의 episode를 바꾸지 않았습니다. `.rule-events`에서 `alpha`는 처음부터 끝까지 같은 alert였습니다. ack에는 끝나는 시각이 없어서, unack하지 않으면 그 alert가 닫힐 때까지 알림이 가지 않습니다.

### resolve

`beta`는 08:38:30에 resolve(API의 `_deactivate`)했습니다. `.rule-events`에는 rule 실행 주기와 상관없이 08:38:33에 inactive(recovered) event가 바로 들어갔습니다. 이때 inactive 알림은 어느 policy로도 가지 않았습니다. 조건은 계속 맞았기 때문에 08:39 실행에서 새 alert가 열렸고, `pst3`도 새 alert로 보고 39분에 바로 보냈습니다. 문서도 resolve한 뒤 조건이 계속 맞으면 새 alert가 시작된다고 적고 있습니다.

resolve는 알림을 멈추는 방법이라기보다 alert를 끊는 방법입니다. 문제가 계속되는 동안 resolve하면 1분 뒤에 새 alert로 다시 알립니다. 받는 쪽에서는 닫힘 알림 없이 새 alert가 하나 더 생긴 것으로 보입니다.

### alert snooze

`eps`는 Alerts 화면에서 snooze했습니다. 대화 상자의 선택지는 Indefinitely, 1h, 8h, 24h, Custom이었고 Custom으로 6분을 줬습니다.

![Universal Alerting alert의 Snooze notifications 대화 상자. Indefinitely, 1h, 8h, 24h, Custom 중 Custom이 선택되어 있고, Duration 6 Minutes 아래에 Alert will unsnooze on Dec 14, 2026 at 8:50 AM이 보입니다.](../../../assets/detection/ua-alert-snooze.jpg)

`.alert-actions`에는 08:44:23에 `snooze` 기록이 남았고 `expiry`는 08:50:11.334였습니다. 44분에서 50분까지 7번의 실행이 snooze로 건너뛰었습니다. `pst3`는 47분에 보낼 차례였는데 건너뛰고, snooze가 풀린 뒤인 50분 실행에서 바로 보냈습니다. 시각이 되어 저절로 풀릴 때는 `unsnooze` 같은 기록이 따로 남지 않았습니다.

snooze 중인 alert는 Alerts 화면에서 Snooze 버튼 자리에 Unsnooze 버튼이 보였고, 위쪽 요약의 Snoozed 숫자가 1이 됐습니다. 목록의 Suppressed 열은 snooze 중에도 비어 있는 표시 그대로였습니다.

이 실험에서는 snooze 동안 `eps`에 새 alert가 열리지 않았습니다. 그래서 새로 열린 alert까지 멈추는지는 rule `notes-96-ua3-main`으로 따로 봤습니다. 서비스 둘(`notes96-snz`, `notes96-ctl`)이 11:33부터 11:38까지 기준을 넘고, 잠시 내려갔다가 11:43부터 11:48까지 다시 넘게 했습니다. action policy는 `rep1`과 같은 Alert 단위, Every evaluation입니다. `notes96-snz`만 11:34:23에 1시간 snooze했고, `notes96-ctl`은 그대로 뒀습니다.

`.rule-events`를 보면 두 서비스 모두 첫 alert가 11:40에 닫혔고, 11:43에 `episode.id`가 다른 새 alert가 열렸습니다. 알림은 이렇게 갔습니다.

| | `notes96-ctl`(멈추지 않음) | `notes96-snz`(11:34 snooze) |
| --- | --- | --- |
| `.alert-actions` | `fire` 16건 | `fire` 1건(11:33), `snooze` 1건, `suppress`(reason `snooze`) 15건 |
| 실제로 간 알림 | active 14건, inactive 2건(11:40, 11:50) | active 1건(11:33) |
| 11:43에 새로 열린 alert | 11:43부터 매 실행 알림 | 알림 없음 |

alert snooze는 alert 하나가 아니라 group(`group_hash`)에 걸립니다. snooze 뒤에 첫 alert가 닫힌 inactive 알림도, 11:43에 새로 열린 alert의 알림과 닫힘 알림도 모두 빠졌습니다. Alerts 화면에서도 `notes96-snz`의 두 alert 모두에 Unsnooze 버튼이 보였습니다. 문서가 같은 `rule_id`와 `group_hash`를 가진 alert를 모두 멈춘다고 적은 그대로입니다.

문제가 끝났다가 다시 시작돼도 snooze가 풀리기 전에는 알림이 오지 않습니다. 그래서 저는 alert snooze를 점검이 끝나는 시각에 맞춰 짧게 겁니다.

### action policy snooze

`rep1` policy를 08:47:16에 08:51까지 snooze했습니다.

```
POST kbn:/api/alerting/v2/action_policies/notes-96-ua2-rep1/_snooze
{"snoozed_until": "2026-12-14T08:51:00.000Z"}
```

`rep1`은 47분에서 50분까지 다섯 서비스 어디에도 보내지 않았고, 51분에 다시 보냈습니다. 같은 시간에 `pst3`와 다른 policy는 평소대로 보냈습니다. 받는 쪽이 여러 policy로 나뉘어 있으면 한 경로만 조용해집니다.

이 snooze는 `.alert-actions`에도 event log에도 기록이 남지 않았습니다. 문서도 dispatcher가 snooze나 disable된 policy를 건너뛴다고만 적고 있습니다. 멈춘 동안 어떤 alert를 못 보냈는지 나중에 셀 방법이 없습니다.

### maintenance window

`gamma`만 멈추도록 scope를 준 maintenance window를 08:41부터 4분 동안 걸었습니다.

```
POST kbn:/api/maintenance_window
{
  "title": "notes-96 gamma maintenance",
  "enabled": true,
  "schedule": {"custom": {"start": "2026-12-14T08:41:00.000Z", "duration": "4m"}},
  "scope": {
    "alerting": {"enabled": true, "query": {"kql": "kibana.alert.rule.tags: \"notes-96\" and kibana.alert.instance.id: \"notes96-gamma\""}},
    "alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-gamma\""}}
  }
}
```

scope는 Classic(`alerting`)과 Universal Alerting(`alerting_v2`)에 따로 줍니다. 두 시스템의 alert 필드가 다르기 때문입니다.

`gamma`는 41분에서 44분까지 받지 못했고, `.alert-actions`에는 `maintenance_window:<id>` reason으로 4건이 남았습니다. 08:45에 window가 끝나자 그 분 실행에서 두 policy가 바로 보냈습니다. `pst3`는 마지막 알림(39분) 뒤 6분 만에 보낸 셈이고, 그 뒤로는 45분을 기준으로 간격을 다시 셌습니다.

같은 시간에 `alpha`, `beta`, `eps`는 평소대로 받았습니다. 문서는 maintenance window 동안 space의 모든 action policy가 멈춘다고 적고 있지만, scope KQL을 준 window는 scope에 맞는 alert만 멈췄습니다. scope를 생략한 경우는 아래 로컬 실험에서 따로 확인했습니다.

## maintenance window 안에서 열리고 닫힌 alert

앞 실험의 `gamma`는 window가 시작되기 전부터 열려 있었습니다. window 안에서 새로 열리는 alert는 어떻게 되는지 보려고 09:22에 window를 하나 더 만들었습니다. 09:25부터 8분 동안 `zeta`와 `theta`를 scope에 넣었습니다.

| 서비스 | alert가 열려 있던 시간 | 받은 알림 |
| --- | --- | --- |
| `zeta` | 09:26에서 09:29, 09:30에 닫힘. 모두 window 안 | active 알림 없음. 09:30에 inactive 알림을 세 policy가 모두 보냄 |
| `theta` | 09:27에서 09:35, 09:36에 닫힘. window가 끝난 뒤에도 열려 있음 | window가 끝난 09:33에 active 알림을 세 policy가 모두 보냄. 09:36에 inactive 알림 |

이번 실험에서 `theta`는 점검 종료 뒤 첫 실행 때 통지됐습니다. 실제 수신 시각은 실행 주기와 전송 지연을 포함해 별도로 확인하세요.

`zeta`는 window 안에서 열리고 닫혔습니다. active 알림은 4번 모두 건너뛰었는데, inactive 알림은 window가 아직 남아 있던 09:30에 나갔습니다. 받은 payload에는 서비스 이름이 없었습니다. Group 단위 policy의 `groupKey`는 `{"data.service.name": null}`이었고, Alert 단위 policy에는 `groupHash`만 있었습니다. 회복 event에는 `data`가 비어 있어서, `data.service.name`으로 쓴 scope KQL에 걸리지 않은 것으로 봅니다. 회복 event에도 `group_hash`는 남아 있으므로, scope KQL에 `group_hash`를 넣어 다시 돌려 봤습니다.

### 회복 알림까지 멈추려면

14:27에 rule 하나에 서비스 세 개를 두고 다시 돌렸습니다. 세 서비스 모두 14:31에 alert가 열렸고, window(14:29에서 14:43) 안인 14:36에 닫혔습니다. window의 scope는 아래처럼 줬습니다. `notes96-mw2`에만 `group_hash` 조건을 더했습니다.

```json
"alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-mw1\" or data.service.name: \"notes96-mw2\" or group_hash: \"<notes96-mw2의 group_hash>\""}}
```

| 서비스 | scope에 걸리는 조건 | 14:31에서 14:35 active 알림 5번 | 14:36 회복 알림 |
| --- | --- | --- | --- |
| `notes96-mw1` | `data.service.name` | 모두 건너뜀 | 나감 |
| `notes96-mw2` | `data.service.name`, `group_hash` | 모두 건너뜀 | 건너뜀. window가 끝난 뒤에도 오지 않음 |
| `notes96-out` | 없음 | 모두 나감 | 나감 |

`.alert-actions`에는 `notes96-mw2`의 `suppress`가 14:31부터 14:36까지 6건 남았습니다. 회복 event의 `data`는 비어 있으니 14:36 건은 `group_hash` 조건에 걸린 것입니다. `notes96-mw1`은 앞 실험의 `zeta`와 같이 active 알림 5건만 `suppress`로 남고, 회복 알림은 `fire`로 나갔습니다.

`group_hash`는 grouping 필드 이름과 값을 `|`로 이어 붙인 문자열의 sha256입니다. `service.name` 하나로 묶은 이 rule에서는 `sha256("service.name|notes96-mw2")`입니다. Kibana 9.6.0 소스(`x-pack/platform/plugins/shared/alerting_v2/server/lib/rule_executor/build_alert_events.ts`의 `buildGroupHash`) 기준입니다. rule id가 들어가지 않으므로, 소스 기준으로는 같은 필드로 묶은 다른 rule의 같은 서비스에도 걸립니다. 직접 계산하기 번거로우면 `.rule-events`에서 그 서비스의 `group_hash`를 읽어 씁니다.

scope를 `data` 필드로만 잡으면, 받는 쪽에는 열린 적 없는 alert의 회복 알림이 점검 중에 하나 옵니다. 점검할 series가 정해져 있으면 scope에 `group_hash`도 같이 넣습니다. 그럴 수 없다면, 회복 알림만으로 장애 티켓을 닫는 workflow가 열린 티켓이 없는 회복 알림을 무시하도록 만들어 둡니다.

Classic Alerting은 동작이 다르다고 문서에 적혀 있습니다. [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) 문서는 Classic rule에서 window 동안 생긴 alert는 window가 끝난 뒤 회복돼도 알리지 않는다고 적고 있습니다. Universal Alerting의 `theta`는 window가 끝나자 바로 알렸습니다. Classic에서 점검 뒤 알림이 오지 않던 것을 전제로 만든 절차가 있다면 옮길 때 다시 봅니다.

## Classic Alerting 쪽 기록

같은 데이터에 걸어 둔 Classic rule(`notes-96-ua2-classic`)의 event log와 alert 문서도 봤습니다.

| 서비스 | event log의 maintenance window id |
| --- | --- |
| `zeta` | 09:26:41 new-instance와 첫 active-instance에는 없음. 09:27:40부터 09:29:39까지 active-instance 3건과 09:30:39 recovered-instance에는 있음 |
| `theta` | 09:27:40 new-instance와 첫 active-instance에는 없음. 09:28:39부터 09:32:39까지 5건에는 있음. window가 끝난 뒤 active-instance 3건과 recovered-instance에는 없음 |

window 안에서 새로 열린 alert는 첫 실행 기록에 window id가 붙지 않았고, 두 번째 실행부터 붙었습니다. 문서에는 이 동작이 없습니다.

Kibana 9.6.0 소스(`x-pack/platform/plugins/shared/alerting/server/task_runner/`)를 보면 한 번의 실행이 이 순서로 돕니다.

1. rule을 돌리고 event log를 씁니다(`rule_type_runner.ts`의 `logAlerts`).
2. scope KQL이 있는 window에 맞는 alert를 찾아 window id를 붙입니다. 이번 실행에서 새로 열린 alert에만 붙입니다(`task_runner.ts`에서 부르는 `getAlertsToUpdateWithMaintenanceWindows`).
3. action을 예약합니다. window id가 붙은 alert는 건너뜁니다(`per_alert_action_scheduler.ts`의 `hasActiveMaintenanceWindow`).

event log를 window id보다 먼저 쓰니 첫 기록에는 id가 없습니다. action은 id가 붙은 뒤에 거르므로, 소스 기준으로는 첫 실행에서도 알림이 나가지 않습니다. connector를 붙여 실제로 보내 보지는 않았습니다.

alert 문서(`.alerts-stack.alerts-default`)의 `kibana.alert.maintenance_window_ids`는 마지막으로 쓴 값을 보여 줬습니다. window 안에서 닫힌 `zeta`에는 window id가 있었고, window가 끝난 뒤 닫힌 `theta`에는 없었습니다. window 앞부터 열려 있던 `gamma`도 없었습니다. alert 문서만 보고 window에 걸렸던 alert를 고르면 빠지는 것이 생깁니다. event log의 실행 기록으로 봅니다.

Classic rule에도 snooze를 걸었습니다(`POST kbn:/api/alerting/rule/{id}/snooze_schedule`, 응답 200). 그런데 공개 API인 `GET kbn:/api/alerting/rule/{id}` 응답에는 snooze 관련 필드가 하나도 없었습니다. `snooze_schedule`, `is_snoozed_until`, `active_snoozes`는 공개 API 문서에 없는 `/internal/alerting/rule/{id}` 응답에서만 보였습니다.

## 잊은 멈춤 찾기

멈춤 다섯 가지 중 끝나는 시각이 없는 것은 acknowledge와 Indefinitely로 준 alert snooze입니다. 시각이 있는 것도 한참 길게 잡으면 사실상 같습니다. 아래는 이번 실험의 기록으로 확인한 방법입니다.

ack와 alert snooze는 `.alert-actions`에서 찾습니다. 처음에는 ack가 unack보다 많거나 snooze의 `expiry`가 아직 지나지 않은 series를 골랐습니다.

```
POST _query
{"query": """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| STATS last_at = MAX(@timestamp),
        acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze"
  BY group_hash, rule_id
| WHERE acks > unacks OR snooze_until > NOW()
| LIMIT 50"""}
```

마지막 `WHERE`를 빼고 실행하면 처음 실험의 두 series가 나왔습니다. `alpha`는 ack 1건, unack 1건이었고, `eps`는 `snooze_until`이 08:50:11.334였습니다. `WHERE`를 넣으면 둘 다 이미 풀려서 결과가 비었습니다. `.alert-actions`의 `actor`는 객체이고, 이번에 본 `actor.type`에는 `user`가 들어 있었습니다.

그런데 이 query는 두 경우를 틀리게 봅니다. `notes-96-ua3-main`으로 확인했습니다.

| 시각 | 한 일 | `.alert-actions` 기록 | 처음 query | 고친 query |
| --- | --- | --- | --- | --- |
| 11:57:15 | `notes96-ctl`을 Indefinitely로 snooze | `snooze`, `expiry` null | 안 나옴(틀림) | 나옴 |
| 12:01:03 | `notes96-ctl` Unsnooze | `unsnooze`, `expiry` null | 안 나옴 | 안 나옴 |
| 12:03:33 | `notes96-snz`(12:34까지 snooze)를 Unsnooze | `unsnooze`, `expiry` null | 12:05에도 나옴(틀림) | 안 나옴 |

Indefinitely는 `expiry`가 null이라 `snooze_until > NOW()`에 걸리지 않습니다. 끝나는 시각이 없어서 가장 잊기 쉬운 snooze를 놓치는 셈입니다. 반대로 정한 시각 전에 Unsnooze하면 `unsnooze` 기록이 생길 뿐 앞의 `expiry`는 그대로라서, 풀린 snooze가 남은 것처럼 보입니다. 그래서 마지막 snooze가 마지막 unsnooze보다 늦고, 그 snooze가 Indefinitely였거나 `expiry`가 아직 지나지 않은 series를 고르게 고쳤습니다.

```
POST _query
{"query": """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| EVAL indef_at = CASE(action_type == "snooze" AND expiry IS NULL, @timestamp, NULL)
| STATS acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze",
        last_snooze = MAX(@timestamp) WHERE action_type == "snooze",
        last_unsnooze = MAX(@timestamp) WHERE action_type == "unsnooze",
        last_indef = MAX(indef_at)
  BY group_hash, rule_id
| EVAL snoozed = last_snooze > COALESCE(last_unsnooze, TO_DATETIME("1970-01-01T00:00:00Z"))
    AND (last_indef == last_snooze OR snooze_until > NOW())
| WHERE acks > unacks OR snoozed
| LIMIT 50"""}
```

두 series를 모두 Unsnooze한 뒤에는 처음 query가 `notes96-snz` 한 건을 돌려줬고, 고친 query는 비어 있었습니다. 이 query를 Universal Alerting rule로 걸어 두면 오래 남은 멈춤을 알림으로 받을 수 있습니다.

action policy snooze는 기록이 없으니 policy 목록을 직접 봅니다.

```
GET kbn:/api/alerting/v2/action_policies?per_page=50
```

snooze한 적이 없는 policy는 `snoozed_until`이 없었고, `rep1`에는 `2026-12-14T08:51:00.000Z`가 있었습니다. 이 값은 snooze가 풀린 뒤에도 그대로 남아 있었습니다. 값이 있다고 지금 멈춘 것이 아니라서, 현재 시각과 비교해야 합니다.

maintenance window는 `GET kbn:/api/maintenance_window/_find`로 봅니다. 한 번만 도는 window는 끝난 뒤 `status`가 `archived`로 바뀌어 있었습니다. window가 도는 동안 Classic Alerts 화면에는 "One or more maintenance windows are running" 배너가 떴습니다.

<span id="scope를-생략하면-알림이-모두-멈출까"></span>

## scope를 생략했을 때의 알림 범위

2026년 12월 18일 다른 정책이 없는 로컬 Kibana 9.6.0에서 `west`와 `east`에 5,000 ms를 계속 넣었습니다. 1분 주기 규칙과 매회 실행하는 정책 하나를 두고 외부 발송 대신 workflow가 쓴 문서를 셌습니다. 두 조건 모두 KQL은 비웠습니다.

| window 설정 | 회차 | fire / notified / suppress | 수신 문서 |
| --- | --- | --- | ---: |
| scope 생략, 120초 | 1, 2 각각 | 4 / 4 / 0 | 4 |
| `scope.alerting_v2.enabled: true`, 90초 | 1, 2 각각 | 2 / 2 / 2 | 2 |

억제율은 해당 구간의 `suppress ÷ (fire + suppress)`입니다. `notified`는 발송 확인이라 분모에서 뺍니다. 각 조건의 두 회차 차이는 0%p였습니다. scope를 생략하면 0%였고 V2를 명시하면 50%였습니다. 하지만 50%를 정책의 성공률로 해석하면 안 됩니다.

V2를 명시한 두 구간에서 시작 약 5초 뒤 발송된 건은 직전 규칙 평가가 시작 **약 5초 전**이었습니다. 구간 안에서 처음 평가한 두 그룹은 시작 약 64초 뒤 모두 억제됐습니다. 평가 시각과 action 시각을 따로 확인하고, 작업 전에 시험 이벤트로 억제 사유와 실제 수신처를 확인하세요. 구간 길이와 평가 시점이 달라 설정만의 효과나 필요한 여유 시간을 추정할 수 없습니다. 첫 번째 생략 구간은 상태 폴링이 종료 후에 시작돼 예약 시각과 이벤트만 대조했습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [alerts.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/alerts.py) · [windows.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/windows.json) · [explicit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/explicit.json) · [window-status.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/window-status.json) · [alerts.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/alerts.json)

## 고르는 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**점검이 끝난 뒤에도 열려 있는 경보가 언제 통지되는지 직접 시험하세요.**

Universal Alerting 실험에서는 점검 중 열린 `theta`가 종료 후 첫 실행인 09:33에도 활성 상태여서 통지가 왔습니다. Classic Alerting은 점검 중 발생한 경보의 회복을 종료 뒤에도 알리지 않습니다. 기존 경보와 새 경보를 따로 시험해 수신 기록이 없는 구간은 직접 인계하세요.

</aside>

아래는 이번 실측을 바탕으로 제가 쓰는 기준입니다.

| 상황 | 고르는 방법 | 이유 |
| --- | --- | --- |
| 배포나 점검처럼 시작과 끝이 정해져 있다 | maintenance window. scope KQL로 대상만 | 종료 후 첫 실행에 `theta` 통지를 확인했습니다. 점검 중 회복한 경보는 `data` 필드만 쓴 경우와 `group_hash`를 포함한 경우를 나눠 시험하세요. |
| 누군가 이미 보고 있다는 것을 알리고 반복 알림만 끄고 싶다 | acknowledge | alert 하나에만 걸립니다. 만료가 없으니 잊은 ack를 찾는 query를 함께 둡니다 |
| 알고 있는 문제라 몇 시간만 조용히 하고 싶다 | alert snooze, 시간을 정해서 | `expiry`가 기록되고 저절로 풀립니다. Indefinitely는 쓰지 않고, 썼다면 위 query로 찾습니다 |
| 받는 쪽(메신저, 티켓 시스템)이 점검 중이다 | action policy snooze | 그 경로만 멈춥니다. 기록이 남지 않으니 언제 왜 멈췄는지 따로 적어 둡니다 |
| 문제가 끝났는데 alert가 열려 있다 | resolve | 조건이 계속 맞으면 1분 뒤 새 alert가 열립니다. 알림을 끄는 용도로 쓰지 않습니다 |
