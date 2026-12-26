---
title: Alerting 설계
description: Kibana alerting rule을 운영에 올릴 때 alert가 오지 않는 상태를 정상이라고 믿을 수 있게 만드는 설계를 다룹니다. 데이터 없음, rule 실행 실패, 알림 경로 실패, 튐과 폭주를 rule 설정과 감시 rule로 나눠 막습니다.
sidebar:
  label: 개요
  order: 0
---

alert는 오지 않을 때가 더 위험합니다. 아무 일도 없어서 조용한 것인지, 데이터가 끊겼거나 rule이 멈춰서 조용한 것인지 겉으로는 구분되지 않기 때문입니다.
이 시리즈는 Kibana alerting으로 만든 rule을 운영에 올릴 때 그 둘을 구분할 수 있게 만드는 방법을 다룹니다. SIEM에서 무엇을 탐지할지 정하고 룰을 비교하는 방법은 [보안 탐지 설계](../security-detection/)에서 다룹니다.

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 글마다 맨 위에 기준 버전과 실측 환경을 따로 적었습니다.
- Kibana에는 지금 쓰는 Classic Alerting과 9.6에서 GA가 된 Universal Alerting이 있습니다. 01은 Classic Alerting 기준이고, 02는 Classic rule을 Universal Alerting으로 옮길 때 달라지는 동작을, 03은 Universal Alerting에서 알림을 잠시 멈추는 방법을 다룹니다. 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서는 Advanced Settings의 Universal Alerting(`alerting:v2:enabled`)이 기본으로 켜져 있었습니다.
- 실측 코드와 결과는 저장소의 [`labs/detection/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection)에 있습니다.
:::

## 구성

| # | 주제 | 다루는 내용 |
| --- | --- | --- |
| 01 | [alert가 없으면 정상이라고 믿을 수 있게](01-trustworthy-alerting/) | 조용함의 다섯 가지 원인, no-data 처리, 늦게 들어오는 데이터, alert delay와 flapping, rule 실행 실패와 알림 경로 실패를 감시하는 rule, 운영 전 검증 절차 |
| 02 | [Universal Alerting으로 옮길 때](02-universal-alerting/) | Classic과 Universal Alerting의 차이, pending과 recovering, 데이터가 끊긴 group의 처리, action policy와 workflow로 알림이 빠지는 경우, signal rule, 옮기는 순서 |
| 03 | [알림을 잠시 멈출 때](03-silencing/) | acknowledge, resolve, alert snooze, action policy snooze, maintenance window가 각각 무엇을 멈추고 언제 다시 알리는지, maintenance window 안에서 열리고 닫힌 alert, 잊은 멈춤 찾기 |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| 수집이 끊기면 threshold rule이 알려 주나 | 기본으로는 알려 주지 않습니다. Custom threshold 룰의 데이터 누락 설정은 9.4.0과 9.2.8 릴리스 노트에 나옵니다. ES query rule은 건수가 줄어드는 조건을 따로 만들어야 합니다. | [01](01-trustworthy-alerting/#데이터가-없을-때) |
| 데이터가 몇 분 늦게 들어오면 | 이벤트 시각, 검색 가능 시각, 그다음 룰 실행 시각을 대조하세요. 조회 범위가 수집 지연보다 길어도 다음 실행 전에 이벤트가 범위에서 빠질 수 있습니다. | [01](01-trustworthy-alerting/#늦게-들어오는-데이터) |
| 순간적인 튐에 alert가 울리지 않게 하려면 | alert delay로 연속 몇 번 조건을 넘어야 alert를 만들게 합니다. | [01](01-trustworthy-alerting/#튐과-반복) |
| rule이 실패해도 아무도 모른다 | rule 실행 결과는 event log에 남습니다. 실패한 실행을 찾는 rule을 따로 둡니다. | [01](01-trustworthy-alerting/#rule-실행-실패) |
| 메신저 연결이 끊긴 것은 어떻게 아나 | 정해진 시각에 반드시 울리는 heartbeat rule을 두고, 받는 쪽에서 안 온 것을 확인합니다. | [01](01-trustworthy-alerting/#알림-경로) |
| Classic rule을 Universal Alerting으로 바로 옮길 수 있나 | 9.6 문서에서 변환 기능은 찾지 못했습니다. ES\|QL로 다시 쓰고, 새 rule을 Classic과 나란히 돌려 비교합니다. | [02](02-universal-alerting/#옮기는-순서) |
| Universal Alerting에서 alert는 열렸는데 알림이 오지 않는다 | alert의 Policy history에서 Failed와 Throttled를 보고, policy에 걸리지 않은 alert는 event log의 `unmatched`를 봅니다. | [02](02-universal-alerting/#알림-action-policy와-workflow) |
| 배포 중 알림을 잠시 멈추려면 무엇을 쓰나 | 점검 대상만 지정하고 다른 서비스의 수신 기록도 확인하세요. Hosted 9.6.0 실험에서 종료 뒤 첫 평가에 theta 알림이 왔습니다. 점검 중 회복한 경보는 범위 조건에 따라 통지 여부가 달랐습니다. | [03](03-silencing/#maintenance-window-안에서-열리고-닫힌-alert) |
| 누가 acknowledge나 snooze를 걸어 둔 채 잊었는지 어떻게 아나 | `.alert-actions`에서 후보를 찾아 현재 상태와 대조하세요. 이번에 조회한 두 로그에서는 action policy 중지 이력을 찾지 못해 정책의 `snoozed_until`을 확인했습니다. | [03](03-silencing/#잊은-멈춤-찾기) |

조용한 당직 시간에 장애를 놓치지 않았는지 확인하려면 무엇이 필요할까요? 대상별 수신처, 점검 전 마지막 평가와 종료 뒤 첫 평가, 수신 여부가 불분명한 건을 인계 표에 남기세요. 누가 미확인 건을 다시 볼지도 정하면 됩니다.
