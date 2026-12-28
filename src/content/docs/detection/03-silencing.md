---
title: "Kibana 알림 중지 방법 비교와 maintenance window 종료 후 동작"
description: "같은 서비스의 경보가 다시 열릴 때 acknowledge와 snooze의 차이를 비교합니다. 점검 구간의 적용 범위와 종료 뒤 첫 통지를 확인합니다."
related:
  - detection/02-universal-alerting
  - change/02-change-process
  - detection/01-trustworthy-alerting
sidebar:
  label: 03. 알림을 잠시 멈출 때
  order: 3
tags: [alerts, changes]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

배포 중 지연 경보가 닫혔다가 같은 서비스에서 다시 열렸습니다. 당직자가 앞서 누른 Acknowledge가 이번 경보에도 적용될까요? 점검이 끝나면 다른 서비스의 통지까지 정상인지 확인하고 다음 당직자에게 인계해야 합니다.

:::note[기준]
- 2026년 12월 14일 Elastic Cloud Hosted(ECH) 9.6.0에서 [02의 두 번째 실험](../02-universal-alerting/#두-번째-실험)에 쓴 규칙과 정책으로 시작했습니다. 시각은 UTC입니다. 12월 18일 로컬 실험과는 환경과 입력이 다릅니다.
- 2026년 12월 23일 공식 문서 확인. [Kibana Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)은 Stack 9.5에서 실험 단계였고 [9.6.0부터 정식 출시](https://www.elastic.co/docs/release-notes/kibana)됐습니다. 개요에는 Serverless Observability 프로젝트도 정식 지원으로 표시되지만 여기서는 Serverless에서 시험하지 않았습니다. [점검 구간 관리](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)에는 Kibana의 Maintenance Windows 권한이 필요합니다. 조회는 `Read`, 전체 관리는 `All`입니다.
- 확인 필요. Classic 규칙에는 connector를 연결하지 않아 실제 전달 여부는 확인하지 못했습니다. 규칙을 끄는 방법은 비교에서 제외했습니다.
- [생성 코드](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing)와 [ECH 실험 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json)을 대조했습니다. ECH의 각 실험은 한 번씩만 실행했고 전체 요청과 수신 원문이 남아 있지 않습니다. 12월 26일 서로 독립인 로컬 9.6.0 환경 두 곳(새 컨테이너, 빈 데이터, trial 라이선스)에서 같은 생성기와 ECH의 조작 시각으로 실험 1~4를 한 번씩 반복했습니다. ECH와 비교하면 수신 시각은 최대 1분, 억제 건수는 최대 2건 차이가 났습니다. 로컬에서는 경보 중지를 화면 대신 화면이 부르는 내부 API로 했습니다. 아래 수신 기록은 workflow에 도달한 내역입니다. 당직자가 실제로 읽었는지는 알 수 없습니다. [사전 계획·원 응답·비교표](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)

[자체 운영](https://www.elastic.co/subscriptions)과 [ECH](https://www.elastic.co/subscriptions/cloud)의 구독표에서 Maintenance Windows는 Platinum과 Enterprise에, Elastic Workflows는 Enterprise에 표시됩니다. 자체 운영 Platinum은 기존 고객용입니다. [정책에서 workflow를 호출](https://www.elastic.co/docs/explore-analyze/alerting/esql/notifications-actions)하려면 workflow를 포함한 구독과 역할 권한이 필요합니다. 개별 계약의 제공 범위는 확인이 필요합니다.
:::

[핵심 판단](#key-takeaway)

## 다섯 가지 방법

[알림 줄이기](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise) 문서에서 dispatcher는 정책을 적용하기 전에 알림이 중지된 경보를 걸러 냅니다. 정책 자체를 멈추면 그 경로만 영향을 받습니다. 아래 표의 마지막 열은 ECH에서 관측한 기록입니다.

| 방법 | 멈추는 대상 | 끝나는 방식 | `.alert-actions`에 남는 것 |
| --- | --- | --- | --- |
| acknowledge | alert 하나 | 확인을 해제하거나 해당 경보가 닫힐 때까지. 자동 만료 없음 | `ack`, `unack` 각 1건. 건너뛴 실행마다 `suppress`(reason `ack`) |
| resolve | alert 하나를 닫음 | 바로 닫힘. 조건이 계속 맞으면 다음 실행에 새 alert가 열림. 통지는 정책에 따름 | `deactivate` 1건, `suppress`(reason `deactivate`) |
| alert snooze | 같은 series(`rule_id`와 `group_hash`)의 alert. snooze 뒤 새로 열린 alert 포함 | 정한 시각에 저절로 풀리거나 Unsnooze로 풂. Indefinitely는 Unsnooze해야 풀림 | `snooze` 1건(`expiry`에 끝나는 시각, Indefinitely면 null). 건너뛴 실행마다 `suppress`(reason `snooze`). 저절로 풀릴 때는 기록 없음, Unsnooze하면 `unsnooze` 1건 |
| action policy snooze | policy 하나. 그 policy로 가는 모든 alert | 정한 시각에 저절로 풀림 | 정책 중지 사유의 `suppress` 미관측 |
| maintenance window | [생성 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-maintenance-window)에서 `scope.alerting_v2`를 생략하면 V2는 제외됩니다. 이 항목을 켜고 `query`를 생략하면 해당 공간의 V2 경보 전체가 대상입니다. | 일정 종료 | `suppress`(사유 `maintenance_window:<id>`) |

ECH 요약에는 ack, snooze, 점검 구간으로 건너뛴 횟수가 `.alert-actions`에 남았습니다. 정책 자체를 멈춘 구간에는 해당 사유의 `suppress` 기록을 찾지 못했습니다. [정책 확인 방법](#잊은-멈춤-찾기)을 참고하세요. 위 표의 `reason` 값은 관측한 문구입니다. [9.6.0 소스 주석](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/alerting_v2/server/resources/datastreams/alert_actions.ts)은 이 문구가 바뀔 수 있으니 `action_type`과 `action_subtype`으로 판정하라고 적습니다. ECH 기록에는 `action_subtype`을 수집하지 않았습니다.

## 실험 구성

ECH 실측에서 규칙 `notes-96-ua2-main`은 1분마다 직전 2분간의 서비스별 지연을 평가했습니다. 95백분위수(p95)가 2,000 ms를 초과하면 경보를 열었습니다. 정확히 2,000 ms이면 심각도는 `high`지만 경보 조건인 `> 2000`은 충족하지 않습니다. 08:31부터 08:56까지 네 서비스에서 활성 상태를 관측했습니다. `beta`는 한 번 닫혔다가 다시 열렸습니다. 다섯 번째인 `delta`는 08:38부터 데이터가 없어 08:40에 `no_data`로 닫혔습니다. 같은 routing tag를 쓰는 정책 넷 중 `int3`은 08:46:50에 추가됐습니다. 처음부터 있던 두 정책을 비교합니다.

- `rep1`: Alert 단위, Every evaluation. 매 실행마다 보내므로 몇 분이 비었는지가 바로 보입니다.
- `pst3`: Alert 단위, On status change + repeat at interval 3분. 상태가 바뀌거나 반복 조건을 충족할 때 보냅니다.

workflow가 받은 내용을 색인했습니다. 보존된 분 단위 목록만으로 같은 분에 여러 번 왔는지 구분할 수 없습니다.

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

47~50분에 `rep1` 수신이 없었습니다. `delta`는 이미 닫혔고 `eps`는 개별 snooze도 겹칩니다. 정책 중지의 영향을 볼 때는 `alpha`처럼 당시 활성 상태이고 개별 중지가 풀린 서비스부터 비교합니다.

### acknowledge

`alpha`를 확인 처리한 뒤 08:38~08:41에는 두 정책 모두 수신 기록이 없습니다. `.alert-actions`의 ack 사유 억제는 4건입니다. 억제 기록은 실행마다 경보별로 남으므로 이 수치만으로 정책별로 몇 건을 건너뛰었는지는 알 수 없습니다. 08:42:02에 해제한 뒤 두 정책의 수신 목록에 모두 42분이 있습니다. `pst3`는 마지막 수신이 35분이었고 39분에는 억제됐습니다. 분 단위 기록만으로 42분 알림이 이전 알림의 재전송인지 확인할 수 없습니다.

`.rule-events`에서 `alpha`는 확인 처리와 해제를 거쳐도 같은 경보로 남았습니다. 확인 처리에는 자동 만료 시각이 없습니다. 조사가 끝났는데 경보가 아직 열려 있다면 확인을 해제해야 반복 통지를 다시 받을 수 있습니다.

### resolve

08:38:30에 [Resolve](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-deactivate)로 `beta`를 닫았습니다. 08:38:33에 `.rule-events`에 inactive 이벤트가 남았고, 회복 통지를 받은 정책은 없었습니다. 08:39에 새 경보가 열려 `pst3`로 통지가 왔습니다.

resolve 후 다음 평가에서도 조건이 맞으면 새 경보가 열립니다. 통지 여부는 정책에 달려 있습니다. 이 실험의 평가 주기는 1분입니다. 이전 경보의 종료 통지 없이 새 경보만 받으면 두 경보의 이력을 함께 확인하세요.

### alert snooze

`eps`는 Alerts 화면에서 snooze했습니다. 대화 상자의 선택지는 Indefinitely, 1h, 8h, 24h, Custom이었고 Custom으로 6분을 줬습니다.

![Universal Alerting alert의 Snooze notifications 대화 상자. Indefinitely, 1h, 8h, 24h, Custom 중 Custom이 선택되어 있고, Duration 6 Minutes 아래에 Alert will unsnooze on Dec 14, 2026 at 8:50 AM이 보입니다.](../../../assets/detection/ua-alert-snooze.jpg)

요약에 기록된 `eps` 조작 시각 08:44:22에 설정한 6분을 더하면 08:50:22입니다. 기록된 `expiry`는 그보다 이른 08:50:11.334입니다. 두 시각의 차이를 설명할 요청 원문은 없습니다. 요약에는 snooze 사유의 `suppress`가 총 7건이고 `pst3` 수신 목록에는 43분 다음이 50분입니다. `rep1`은 51분에 재개됐습니다. 개별 action의 초 단위 원문이 없어 50분 실행 전체가 억제됐다거나 첫 통지가 만료 직후였다고 단정할 수 없습니다. 자동 만료 때 `unsnooze` 기록은 없었습니다.

중지 상태를 확인할 때는 설정 시각과 만료 시각, 실제 수신 내역을 함께 남기세요.

이 실험에서는 snooze 동안 `eps`에 새 alert가 열리지 않았습니다. 그래서 새로 열린 alert까지 멈추는지는 rule `notes-96-ua3-main`으로 따로 봤습니다. 서비스 둘(`notes96-snz`, `notes96-ctl`)이 11:33부터 11:38까지 기준을 넘고, 잠시 내려갔다가 11:43부터 11:48까지 다시 넘게 했습니다. action policy는 `rep1`과 같은 Alert 단위, Every evaluation입니다. `notes96-snz`만 11:34:23에 1시간 snooze했고, `notes96-ctl`은 그대로 뒀습니다.

`.rule-events`를 보면 두 서비스 모두 첫 alert가 11:40에 닫혔고, 11:43에 `episode.id`가 다른 새 alert가 열렸습니다. 알림은 이렇게 갔습니다.

| | `notes96-ctl`(멈추지 않음) | `notes96-snz`(11:34 snooze) |
| --- | --- | --- |
| `.alert-actions` | `fire` 16건 | `fire` 1건(11:33), `snooze` 1건, `suppress`(reason `snooze`) 15건 |
| 실제로 간 알림 | active 14건, inactive 2건(11:40, 11:50) | active 1건(11:33) |
| 11:43에 새로 열린 alert | 11:43부터 매 실행 알림 | 알림 없음 |

같은 규칙에서 같은 그룹을 식별하는 키는 `rule_id`와 `group_hash`의 조합입니다. `notes96-snz`에서는 첫 경보의 회복 통지는 물론 11:43에 다시 열린 경보의 시작과 회복 통지도 수신 목록에 없었습니다.

점검 중에도 재발을 알아야 한다면 해당 경보만 확인 처리하세요. 그룹 전체를 중지한다면 점검 종료 시각에 맞춰 만료 시각을 정하세요.

### action policy snooze

08:47:16부터 08:51까지 `rep1`을 멈춘 당시 요청입니다. [정책 snooze API](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-action-policies-id-snooze)는 `snoozed_until`이 현재 또는 과거면 HTTP 400을 반환합니다. 재현할 때는 미래 시각을 지정하세요.

```
POST kbn:/api/alerting/v2/action_policies/notes-96-ua2-rep1/_snooze
{"snoozed_until": "2026-12-14T08:51:00.000Z"}
```

이때 `alpha`의 `pst3` 통지는 50분에 있었지만 `rep1`은 51분에야 다시 들어왔습니다. 특정 경로에서만 수신이 비었는지 같은 경보의 다른 정책과 대조하세요.

정책 중지 사유의 `suppress`만 세면 그동안 보냈을 알림 수를 알 수 없습니다. 중지 구간과 정책별 반복 조건, 실행 기록을 함께 보존하세요.

### maintenance window

08:41부터 4분 동안 `gamma`만 점검 대상으로 지정했습니다.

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

[점검 구간 생성 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-maintenance-window)의 `scope`에서 Classic은 `alerting`, Universal Alerting은 `alerting_v2`로 지정합니다. `scope`를 넣고 `alerting`을 빼면 Classic은 제외됩니다. 위 요청은 두 시스템 모두에서 `gamma`만 고르도록 각 경보의 필드에 맞춰 KQL을 지정했습니다.

ECH에서는 08:41~08:44에 `gamma`의 수신 기록이 없었고, `.alert-actions`에는 `maintenance_window:<id>` 사유로 억제된 기록이 4건 남았습니다. 점검이 끝난 08:45에는 두 정책 모두 수신 기록이 있습니다. `pst3`의 수신 시각은 08:39 다음이 08:45, 08:49, 08:53입니다. 분 단위 기록으로 내부 타이머가 언제 초기화됐는지까지 알 수는 없습니다.

같은 구간에 `beta`는 `rep1`으로 매분 받았습니다. `alpha`에는 ack가, `eps`에는 snooze가 일부 겹쳤습니다. 공식 문서의 공간 전체 설명만 보고 적용 범위를 정하기 어렵습니다. 필터에 맞는 서비스와 맞지 않는 서비스에 같은 조건을 만들고 두 수신 내역을 비교하세요.

로컬에서도 두 회차 모두 점검 중에 `gamma` 통지가 4건씩 억제됐습니다. 다만 1회차에 `rep1`이 [통지를 보낸 시각](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-alert-actions.json#L2445-L2450)은 16:02:59.874였습니다. [점검](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-meta.json#L10)은 16:03:00에 시작됐고, [workflow](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-notify.json#L429-L432)는 1초 뒤인 16:03:01에 실행됐습니다.

[통지를 보내는 dispatcher](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)는 규칙 평가 주기와 별개로 동작합니다. 점검 중에 통지를 받았다면 `.alert-actions`의 `fire` 시각과 workflow 실행 시각을 대조해 점검 전에 보낸 통지인지 확인하세요.

## maintenance window 안에서 열리고 닫힌 alert

`gamma`는 점검 전부터 열려 있었습니다. 두 번째 점검에서는 09:25부터 09:33까지 8분 동안 `zeta`와 `theta`를 대상으로 정하고 구간 안에서 새로 열린 경보를 비교했습니다.

| 서비스 | alert가 열려 있던 시간 | 받은 알림 |
| --- | --- | --- |
| `zeta` | 09:26에서 09:29, 09:30에 닫힘. 모두 window 안 | active 알림 없음. 09:30에 inactive 알림을 세 policy가 모두 보냄 |
| `theta` | 09:27에서 09:35, 09:36에 닫힘. window가 끝난 뒤에도 열려 있음 | window가 끝난 09:33에 active 알림을 세 policy가 모두 보냄. 09:36에 inactive 알림 |

이번 실험에서 `theta`는 점검 종료 뒤 첫 실행 때 통지됐습니다. 실제 수신 시각은 실행 주기와 전송 지연을 포함해 별도로 확인하세요.

`zeta`의 활성 상태 네 건은 억제됐지만 09:30 회복 통지는 세 정책에서 나갔습니다. 요약에는 수신 내용에 서비스 이름이 없다고 기록돼 있습니다. 이름 필터가 회복 시점에 맞지 않았을 가능성을 확인하려고 다른 실험에서는 `group_hash`도 조건에 넣었습니다.

### 회복 알림까지 멈추려면

다음 시험에서는 14:27을 기준 시각으로 정하고 규칙 하나로 서비스 세 개를 평가했습니다. 세 서비스 모두 14:31에 alert가 열렸고, window(14:29에서 14:43) 안인 14:36에 닫혔습니다. window의 scope는 아래처럼 줬습니다. `notes96-mw2`에만 `group_hash` 조건을 더했습니다.

```json
"alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-mw1\" or data.service.name: \"notes96-mw2\" or group_hash: \"<notes96-mw2의 group_hash>\""}}
```

| 서비스 | scope에 걸리는 조건 | 14:31에서 14:35 active 알림 5번 | 14:36 회복 알림 |
| --- | --- | --- | --- |
| `notes96-mw1` | `data.service.name` | 모두 건너뜀 | 나감 |
| `notes96-mw2` | `data.service.name`, `group_hash` | 모두 건너뜀 | 건너뜀. 점검 종료 뒤 14:47까지 수신 기록 없음 |
| `notes96-out` | 없음 | 모두 나감 | 나감 |

`.alert-actions`에서 `notes96-mw2`의 `suppress`는 6건, `notes96-mw1`은 5건이었습니다. 14:36:25에는 서비스 이름만 조건에 넣은 `notes96-mw1`과 점검 대상 밖의 `notes96-out`에서 회복 통지가 들어왔습니다. `notes96-mw2`는 14:47까지 수신이 없었습니다. 로컬 두 번에서도 `notes96-mw2`만 회복 통지가 없었습니다(`suppress` 5건, `notes96-mw1` 4건). 이 설계는 서비스와 필터를 함께 바꿨습니다. 그래서 12월 27일 로컬 9.6.0 두 곳에서 서비스 하나에 window 조건만 번갈아 바꿔 다시 쟀습니다. 여덟 주기 모두 서비스 이름 조건에서는 회복 통지가 나갔고, `group_hash`를 더하면 회복 통지가 없었습니다. 회복 이벤트의 `data`는 매번 비어 있었습니다. 이 시험에서 차이를 가른 것은 `group_hash` 조건이었습니다([실험 5](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)).

점검할 경보의 `group_hash`는 해당 규칙의 `.rule-events`에서 확인합니다. 위 예시의 꺾쇠 부분은 실제 값으로 바꾸세요. 같은 값이 다른 규칙에도 있는지 확인하지 못했다면 해시만으로 범위를 넓히지 마세요.

시작 통지 없이 회복만 들어왔을 때는 연결할 티켓과 경보가 맞는지 확인합니다. 해당 티켓을 찾지 못하면 자동 종료를 보류하고 당직자에게 인계하세요.

[Classic Alerting의 점검 구간](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)에서는 점검 중 시작된 경보가 점검 뒤에 회복돼도 회복 통지를 보내지 않습니다. 점검 전에 시작돼 점검 중이나 이후에 회복한 경우에는 평소대로 통지합니다. `theta`의 09:33 기록은 Universal Alerting의 **활성** 통지입니다. 서로 다른 종류의 통지이므로 이전할 때는 시작과 회복을 각각 시험하세요.

## Classic Alerting 쪽 기록

같은 데이터에 걸어 둔 Classic rule(`notes-96-ua2-classic`)의 event log와 alert 문서도 봤습니다.

| 서비스 | event log의 maintenance window id |
| --- | --- |
| `zeta` | 09:26:41 new-instance와 첫 active-instance에는 없음. 09:27:40부터 09:29:39까지 active-instance 3건과 09:30:39 recovered-instance에는 있음 |
| `theta` | 09:27:40 new-instance와 첫 active-instance에는 없음. 09:28:39부터 09:32:39까지 5건에는 있음. window가 끝난 뒤 active-instance 3건과 recovered-instance에는 없음 |

두 사례 모두 첫 기록에 window ID가 없었습니다. 그렇다면 첫 통지가 나갔을까요?

Classic 규칙에는 connector를 연결하지 않았습니다. 첫 기록만으로 발송 여부를 판정할 수 없습니다. 같은 시간대의 이벤트와 수신 기록을 함께 확인하세요.

alert 문서(`.alerts-stack.alerts-default`)의 `kibana.alert.maintenance_window_ids`는 마지막으로 쓴 값을 보여 줬습니다. window 안에서 닫힌 `zeta`에는 window id가 있었고, window가 끝난 뒤 닫힌 `theta`에는 없었습니다. window 앞부터 열려 있던 `gamma`도 없었습니다. alert 문서만 보고 window에 걸렸던 alert를 고르면 빠지는 것이 생깁니다. event log의 실행 기록으로 봅니다.

[Classic 규칙 snooze](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-rule-id-snooze-schedule) 중에도 규칙은 계속 평가하고 action 실행은 멈춥니다. ECH와 로컬 두 번 모두 예약 요청은 HTTP 200이었지만 [규칙 조회](https://www.elastic.co/docs/api/kibana/operation/operation-get-alerting-rule-id) 응답에서는 snooze 필드를 찾지 못했습니다. 로컬에서 Kibana 화면이 쓰는 내부 조회(`GET kbn:/internal/alerting/rule/<id>`)에는 `snooze_schedule`이 있었습니다. 로컬 조회는 일정이 끝난 뒤였습니다. 일정 중의 응답, 다른 버전의 응답, 실제 전달 여부는 이 기록으로 알 수 없습니다.

## 잊은 멈춤 찾기

확인 처리한 경보와 무기한 중지한 그룹에는 만료 시각이 없습니다. 아래 두 query의 결과는 다시 확인할 후보입니다. 이력 누락과 50행 제한 때문에 결과가 비어도 현재 중지가 모두 풀렸다고 판단할 수 없습니다.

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

`notes-96-ua3-main`에서 이 query는 무기한 중지를 놓치고 이미 해제한 중지를 후보로 남겼습니다.

| 시각 | 한 일 | `.alert-actions` 기록 | 첫 query | 두 번째 query |
| --- | --- | --- | --- | --- |
| 11:57:15 | `notes96-ctl`을 Indefinitely로 snooze | `snooze`, `expiry` null | 안 나옴(틀림) | 나옴 |
| 12:01:03 | `notes96-ctl` Unsnooze | `unsnooze`, `expiry` null | 안 나옴 | 안 나옴 |
| 12:03:33 | `notes96-snz`(12:34까지 snooze)를 Unsnooze | `unsnooze`, `expiry` null | 12:05에도 나옴(틀림) | 안 나옴 |

무기한 snooze는 `expiry`가 null이라 첫 query가 놓칩니다. 반대로 미리 해제해도 과거의 만료 시각은 남습니다. 아래 query는 마지막 중지와 해제 순서를 추가로 확인합니다.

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

두 그룹의 중지를 모두 해제한 뒤 첫 query는 한 행을, 두 번째는 0행을 반환했습니다. 그래도 두 번째 식의 `MAX(expiry)`는 마지막 snooze의 만료 시각과 다를 수 있습니다. 50행 제한과 이력 누락도 있으니 후보별로 마지막 동작과 그때의 만료 시각을 다시 보세요. ack 건수 차이도 닫힌 경보를 제외해 주지 않습니다.

[정책 목록](https://www.elastic.co/docs/api/kibana/operation/operation-get-alerting-v2-action-policies)의 모든 페이지를 확인합니다. 아래 요청은 첫 페이지입니다.

```
GET kbn:/api/alerting/v2/action_policies?per_page=50
```

정책 목록 API 문서의 응답 설명에 따르면 중지 중이 아닐 때는 `snoozed_until`이 생략됩니다. 그런데 ECH 9.6.0 실험 요약에는 만료 뒤에도 `rep1`에 `2026-12-14T08:51:00.000Z`가 남았다고 적혀 있습니다. 로컬 두 번의 응답 원문에서도 만료 11분 뒤 조회에 `rep1`의 `snoozed_until`이 남았고, 중지하지 않은 다른 정책에는 이 필드가 없었습니다. 시각이 있으면 현재 UTC 시각과 비교하세요. 이미 지났다면 그 값만으로 정책이 아직 중지 중이라고 판단하지 마세요.

[점검 구간 조회](https://www.elastic.co/docs/api/kibana/operation/operation-get-maintenance-window-find)는 `GET kbn:/api/maintenance_window/_find`를 사용합니다. ECH와 로컬 두 번 모두 일회성 점검이 끝난 뒤 조회한 `status`는 `archived`였습니다.

### 만료 시각을 앞당긴 경우

Elasticsearch 9.6.0에서 고정 시각과 합성 이력으로 ES|QL을 실행했습니다. 한 규칙의 세 그룹 모두 11:00에 13:00까지 중지하고 11:10에 해제한 뒤, 11:20에 각각 12:00, 12:30, 13:00까지 다시 중지한 이력입니다.

12:30에 두 번째 식이 반환한 후보는 세 그룹입니다. 모두 해제한 첫 중지의 만료 시각 13:00이 최댓값입니다. 인계 기준에서는 종료 시각을 제외하므로 마지막 요청이 13:00까지인 한 그룹만 중지 상태입니다. 마지막 요청별 만료를 조회한 두 회차 모두 이 한 그룹만 남았습니다. Kibana의 실제 통지와 당직자 열람 여부는 확인하지 않았습니다.

[두 회차의 입력과 응답](https://github.com/Munsik/engineering-notes/tree/c35de1f71f6539e941513ad238ddea80c027bb9e/labs/editorial-103/receipt-and-silence)

### 같은 서비스에서 경보가 다시 열린 경우

[확인 처리](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-ack)와 [해제](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-unack)는 경보 ID를 지정합니다. 두 query의 `acks > unacks`는 같은 규칙과 그룹의 이력을 합칩니다. 현재 경보의 확인 여부를 판단하려면 Alerts 화면에서 해당 경보의 상태와 조작 이력을 대조하세요.

09:44 UTC에 인계한다고 가정한 합성 예시입니다. 같은 규칙과 그룹에서 09:33에 경보 A가 열렸고 09:34에 A를 확인 처리했습니다. 아래 네 경우에는 모두 확인 해제 이력이 없습니다. 11:43에 재발한 ECH 실험은 그룹 snooze를 시험했습니다.

| 09:44에 확인한 이력 | 그룹별 조회 | 현재 경보의 확인 여부 |
| --- | --- | --- |
| A가 계속 열려 있음 | 후보 1개 | A 확인 |
| 09:40에 A가 닫히고 09:43에 B가 열림 | 후보 1개 | B에 대한 ack 없음 |
| 09:43:10에 B도 별도로 확인 처리 | 후보 1개 | B 확인 |
| 현재 경보를 식별할 수 없음 | 후보 1개 | 판단 보류 |

세 번째 경우에 B의 확인 처리를 09:43:20에 해제하면 어떻게 될까요? 그룹에는 확인 두 건과 해제 한 건이 남아 여전히 후보로 잡히지만 B는 확인이 풀렸습니다. 조작이 동시에 기록돼 순서를 가릴 수 없거나 이력이 불완전하면 현재 상태를 다시 조회하세요.

B에 대한 확인 처리가 없다면 A의 담당자가 B도 조사한다고 가정하지 마세요. B가 정책상 통지 대상인지, 수신처에 B의 기록이 있는지 대조합니다. ID가 빠졌다면 담당자에게 미확인 건으로 인계하고 경보와 이력이 연결되면 [인계 기준](#key-takeaway)에 따라 다시 판정합니다.

[경보별 합성 이력과 검산 결과](https://github.com/Munsik/engineering-notes/tree/7bba83b5bd66e134b9e69ea1db56a3d220d5fb2b/labs/editorial-103/collector-and-alert)

<span id="scope를-생략하면-알림이-모두-멈출까"></span>

## scope를 생략했을 때의 알림 범위

2026년 12월 18일 다른 정책이 없는 로컬 Kibana 9.6.0에서 `west`와 `east`에 5,000 ms를 계속 넣었습니다. 1분 주기 규칙과 매회 실행하는 정책 하나를 두고 외부 발송 대신 workflow가 쓴 문서를 셌습니다. 두 조건 모두 KQL은 비웠습니다. 같은 실행에서 두 조건의 구간을 번갈아 두 번씩 열었습니다.

| window 설정 | 구간 | fire / notified / suppress | 수신 문서 |
| --- | --- | --- | ---: |
| scope 생략, 120초 | 1, 2 각각 | 4 / 4 / 0 | 4 |
| `scope.alerting_v2.enabled: true`, 90초 | 1, 2 각각 | 2 / 2 / 2 | 2 |

UTC 시작 포함·끝 제외로 action 시각을 골라 `suppress ÷ (fire + suppress)`를 계산했습니다. `notified`는 같은 발송을 다시 세지 않도록 뺍니다. scope 생략은 0/4, V2 명시는 2/4였습니다. 수신 문서의 그룹 키가 `[object Object]`로 저장돼 수신은 합계만 비교했습니다. V2 두 구간에서는 시작 약 5초 전에 시작한 평가의 `fire`가 시작 5.28초와 5.39초 뒤에 기록됐고, 구간 안 평가는 시작 약 55초 뒤 한 번뿐이어서 두 그룹의 `suppress`가 약 64초 뒤에 함께 기록됐습니다. 구간 길이(120초·90초)와 평가 시점이 함께 달라 설정만의 효과는 알 수 없었습니다.

12월 26일 서로 독립인 로컬 9.6.0 환경 두 곳에서 설정 하나만 바꿔 다시 비교했습니다. 같은 데이터·규칙·정책에 두 조건 모두 120초 window를 직전 평가 29~30초 뒤에 열었고, 생략과 V2 명시를 번갈아 두 번씩 열었습니다. 구간마다 평가가 두 번 있었습니다.

| window 설정 | 회차마다 구간 | 구간마다 fire / suppress | 생성 응답의 `scope` |
| --- | --- | --- | --- |
| scope 생략, 120초 | 2 | 4 / 0 | null |
| `scope.alerting_v2.enabled: true`, 120초 | 2 | 0 / 4 | `alerting_v2.enabled: true`, `alerting.enabled: false` |

두 회차의 여덟 구간이 모두 같았습니다. 이 시험에서 scope를 생략한 window는 V2 경보를 하나도 억제하지 않았고, V2를 명시한 window는 구간 안의 평가를 모두 `maintenance_window` 사유로 억제했습니다. 12월 18일의 2/4는 구간 직전 평가의 `fire`가 구간 안에 기록되고 구간 안 평가가 한 번뿐이었던 데서 나온 값으로 봅니다. 작업 전에는 window 생성 응답의 `scope`를 확인하고, 대상 안팎의 평가와 수신을 대조한 뒤 [핵심 판단](#key-takeaway)을 확인하세요.

[12월 18일 환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [alerts.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/alerts.py) · [windows.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/windows.json) · [explicit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/explicit.json) · [window-status.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/window-status.json) · [alerts.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/alerts.json) · [12월 26일 반복](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)

## 고르는 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**점검 중에 시작해 종료 뒤에도 열려 있는 경보를 따로 시험하세요. 첫 평가에서 정책상 보내야 할 통지가 도착하지 않았다면 점검 종료 처리를 보류하세요.**

Universal Alerting에서 `theta`는 점검이 끝난 09:33 첫 평가에서 활성 통지가 나갔습니다. 점검 중에 회복한 `zeta`에서는 활성 통지가 없었습니다. 당직자는 정책과 실행 이력을 수신 기록에 대조하고, 빠진 통지는 담당자를 정해 인계하세요. 수신이 확인되면 점검을 마쳐도 됩니다.

현재 경보의 반복 통지만 멈추려면 Alerts에서 경보 ID를 확인하고 그 경보만 확인 처리하세요. 이전 경보의 확인 이력만으로 새 경보의 담당자를 정할 수 없습니다. ID가 없으면 미확인으로 인계하세요. ECH에서는 11:43에 새 경보가 열려도 그룹을 중지한 동안에는 통지가 오지 않았습니다. 재발 통지도 미뤄도 될 때만 종료 시각을 정해 그룹을 중지하고, 같은 규칙의 그룹과 발송 정책에 중지가 남았는지 확인하세요.

</aside>

수신 기록 두 건이 두 서비스의 통지를 뜻할까요? Elasticsearch 9.6.0에서 [합성 문서를 ES|QL로 두 번 집계하니](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff) A와 B가 한 건씩인 경우와 A만 두 건인 경우 모두 두 줄이었습니다. 후자에 B가 늦게 들어오면 세 줄입니다. 서비스 ID가 빠졌다면 해당 서비스의 수신 여부는 미확인으로 남기세요.

당직 인계에는 규칙, 대상 그룹과 정책, 종료 시각, 점검 전후 수신 내역, 확인이 필요한 경보를 남기세요.

| 상황 | 고르는 방법 | 이유 |
| --- | --- | --- |
| 배포나 점검처럼 시작과 끝이 정해져 있다 | maintenance window. scope KQL로 대상만 | 종료 후 첫 실행에 `theta` 통지를 확인했습니다. 점검 중 회복한 경보는 `data` 필드만 쓴 경우와 `group_hash`를 포함한 경우를 나눠 시험하세요. |
| 누군가 이미 보고 있다는 것을 알리고 반복 알림만 끄고 싶다 | acknowledge | alert 하나에만 걸립니다. 만료가 없으니 그룹별 조회에서 후보를 추려 현재 경보 ID와 대조합니다 |
| 알고 있는 문제라 몇 시간만 조용히 하고 싶다 | alert snooze, 시간을 정해서 | `expiry`가 기록되고 저절로 풀립니다. Indefinitely는 쓰지 않고, 썼다면 위 query로 후보를 찾아 이력을 확인합니다 |
| 받는 쪽(메신저, 티켓 시스템)이 점검 중이다 | action policy snooze | 그 경로만 멈춥니다. 중지 사유를 로그에서 찾기 어려우니 언제 왜 멈췄는지 따로 적어 둡니다 |
| 문제가 끝났는데 경보가 열려 있다 | resolve | 조건이 계속 맞으면 다음 평가에서 새 alert가 열리고 정책에 따라 통지가 갈 수 있습니다. 알림을 끄는 용도로 쓰지 않습니다 |
