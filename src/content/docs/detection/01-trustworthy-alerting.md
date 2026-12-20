---
title: "Kibana alert가 오지 않을 때 데이터·rule·connector 점검하기"
description: "데이터 도착, rule 실행, connector 전송을 따로 확인합니다. 수집 중단과 rule 실패를 각각 감시해야 정상 상태와 알림 경로 장애를 구분할 수 있습니다."
related:
  - ingest/06-flow-dashboard
  - detection/02-universal-alerting
  - ml/anomaly-detection/06-operations
sidebar:
  label: 01. 조용한 실패 막기
  order: 1
---

오류 로그가 발생했는데 당직자에게 연락이 오지 않았습니다. 해당 로그가 검색되는지, 룰이 그 시각에 실행됐는지, 통지 요청을 수신처가 받았는지 차례로 확인하면 다시 시험할 구간이 좁아집니다.

:::note[기준]
- Kibana 9.x의 Classic Alerting(지금의 rule, connector, action) 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 9.6에서 GA가 된 Universal Alerting으로 옮길 때 달라지는 점은 [02](../02-universal-alerting/)에 있습니다.
- 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. 시간은 실험 시작 후 분(T+분)으로 적었습니다. 캡처 화면의 시각은 KST입니다.
- 실험 코드와 결과는 [`labs/detection/trustworthy-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/trustworthy-alerting)에 있습니다.
- Elastic Security의 detection rule은 같은 alerting framework 위에서 돌지만 설정 방법이 달라 다루지 않습니다. 실행 실패 감시는 detection rule에도 그대로 씁니다.
- 로컬 Kibana 9.6.0 환경에서 연속 조건에 따른 최초 경보 지연도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## 조용함의 다섯 가지 원인

```mermaid
flowchart LR
  A["수집"] --> B["index"]
  B --> C["rule 실행"]
  C --> D["alert 생성"]
  D --> E["action 실행"]
  E --> F["메신저, 메일, 티켓"]
  A -. "① 데이터가 끊김" .-> X1(("조용함"))
  B -. "② 데이터가 늦게 들어옴" .-> X1
  C -. "③ rule 실행 실패" .-> X1
  D -. "④ 설정이 알림을 누름<br/>delay, flapping, 정지" .-> X1
  E -. "⑤ 알림 경로 실패" .-> X1
```

| # | 원인 | 겉으로 보이는 것 | 막는 곳 |
| --- | --- | --- | --- |
| 1 | 데이터가 끊김 | threshold를 넘는 값이 없으니 alert가 없음 | rule의 no-data 설정, 건수 감시 rule |
| 2 | 데이터가 늦게 들어옴 | rule이 실행될 때는 아직 값이 없음 | rule의 시간 범위, 수집 지연 감시 |
| 3 | rule 실행 실패 | rule 목록에는 Failed로 나오지만 알림은 없음 | event log 감시 rule |
| 4 | 설정이 알림을 누름 | alert는 있지만 새 알림이 나가지 않음 | alert delay, flapping 설정을 의도대로. rule snooze, alert 단위 snooze(Stack 9.5+), maintenance window, untracked 처리가 걸려 있지 않은지 확인 |
| 5 | 알림 경로 실패 | alert와 action 실행은 있지만 받는 쪽에 없음 | event log 감시 rule, heartbeat rule |

## 실험 구성

40분 동안 host 세 대의 응답 시간(`latency_ms`)을 15초마다 썼고, 그 사이에 장애 상황을 차례로 넣었습니다.

| 시간 | 상황 |
| --- | --- |
| T+0에서 6 | 세 host 모두 정상(50ms 안팎) |
| T+6에서 8 | host-a가 400ms로 튐 |
| T+9에서 15 | host-b 수집 끊김 |
| T+12에서 18 | host-c 데이터가 4분씩 늦게 들어옴. 이때 값은 400ms |
| T+20에서 32 | host-a가 1분마다 400ms와 정상을 오감 |
| T+34에서 40 | host-a가 400ms로 계속 높음 |
| T+40 이후 | 수집기가 멈춰 모든 host의 데이터가 끊김 |

네 개의 custom threshold 규칙은 1분마다 호스트별 최근 1분의 평균 `latency_ms`가 200을 넘는지 확인하도록 설정했습니다. 아래 두 ES query 규칙은 데이터 누락과 실행 실패를 확인하는 별도 조건입니다.

설정한 주기와 실제 실행 시각을 대조하세요. [Classic Alerting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-alerting-production-considerations)은 반복되는 규칙 확인과 알림을 보낼 때 생기는 작업이 다릅니다. 수집 지연이 작아도 실행이 늦다면 [Task Manager](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-task-manager-scaling-considerations)의 작업 적체와 실행 지연을 확인하세요. 운영에서는 `.kibana_task_manager` index의 복제본이 최소 한 개 필요합니다.

| rule | 종류 | 다른 설정 |
| --- | --- | --- |
| `lab-ct-recover` | custom threshold | 데이터가 없으면 active alert를 recover(`noDataBehavior: recover`) |
| `lab-ct-nodata` | custom threshold | 데이터가 없으면 no data alert(`alertOnNoData`) |
| `lab-ct-delay3` | custom threshold | recover + alert delay 3번 연속(`alert_delay.active: 3`) |
| `lab-ct-flapping` | custom threshold | recover + rule별 flapping(최근 10번 중 3번 바뀌면) |
| `lab-es-gap-host-b` | ES query | host-b 문서가 최근 2분에 1건 미만이면 alert. 일부러 깨진 webhook을 action으로 붙임 |
| `lab-esql-missing-index` | ES query(ES\|QL) | 없는 index를 조회해 실행이 계속 실패 |

알림은 index connector로 `lab-alert-notifications` index에 남겨 "받는 쪽에 무엇이 도착했는지"를 기록했습니다. 아래 캡처는 실험이 끝난 뒤의 Alerts 화면입니다.

![Observability Alerts 화면. lab-5-2 태그의 custom threshold alert 15건이 보이고, 수집기가 멈춘 뒤 lab-ct-nodata의 host-a, host-b, host-c alert 3건이 Active로 남아 있습니다.](../../../assets/detection/alerts-table-lab.jpg)

## 데이터가 없을 때

### 실측

host-b 수집이 끊긴 T+9에서 15, 그리고 수집기가 멈춘 T+40 이후의 알림 기록입니다.

| rule | host-b 끊김(T+9에서 15) | 전체 수집 중단(T+40 이후) |
| --- | --- | --- |
| `lab-ct-recover` | 알림 없음 | T+44.0에 host-a **recovered** |
| `lab-ct-nodata` | T+10.1에 host-b no data, T+16.1에 recovered | T+41.1에 host-a, host-b, host-c 모두 no data |
| `lab-es-gap-host-b` | T+11.5에 active, T+16.5에 recovered | T+42.4에 active |
| `lab-ct-delay3` | 알림 없음 | T+41.1에 host-a recovered |

`recover`로 둔 rule은 수집이 끊기자 진행 중이던 host-a alert를 "회복"으로 닫았습니다. 받는 사람에게는 문제가 해결됐다는 알림이 갔습니다. 실제로는 볼 데이터가 사라졌을 뿐입니다.

### 정해야 하는 것

rule마다 "데이터가 없으면 어떻게 할지"를 따로 정합니다. 기본값을 그대로 두면 데이터가 끊겼을 때 대부분 조용하거나 회복으로 처리됩니다.

| 상황 | 권하는 설정 |
| --- | --- |
| host나 서비스가 고정돼 있고, 데이터가 끊기면 그 자체가 장애 | no data alert(custom threshold `alertOnNoData`) |
| auto scaling처럼 대상이 자주 생기고 없어짐 | `recover`나 do nothing. 대신 전체 수집 건수를 감시하는 rule을 따로 둠 |
| ES query, index threshold rule | no data 옵션이 없으므로 "건수가 N 미만" rule을 따로 만듦 |

custom threshold rule의 no data 동작은 Stack 9.4부터 recover, 알림, do nothing 중에서 고릅니다([Create a custom threshold rule](https://www.elastic.co/docs/solutions/observability/incident-management/create-custom-threshold-rule#observability-create-custom-threshold-alert-rule-trigger-no-data-alerts-optional)). group by를 쓰면 한 번이라도 보였던 group이 사라질 때 그 group의 no data alert가 생깁니다. 문서도 대상이 자주 바뀌는 환경에는 권하지 않습니다. 없어진 host는 Alerts 화면에서 Mark as untracked로 정리합니다.

`lab-ct-nodata`의 no data alert는 같은 rule의 threshold alert와 같은 alert로 이어집니다. T+40 이후 host-a는 400ms alert가 active인 채로 no data로 바뀌었고, 수집이 돌아오지 않는 한 계속 열려 있었습니다. 캡처에서 Active로 남은 세 건이 이 alert입니다.

## 늦게 들어오는 데이터

### 실측

host-c는 T+12에서 18 사이 데이터를 4분씩 늦게 썼습니다. 그동안 값은 400ms였습니다. 실험이 끝난 뒤 index를 보면 host-c의 1분 평균은 분명히 400ms였습니다.

| 분(UTC) | host-c 1분 평균(ms) |
| --- | --- |
| 07:29 | 140 |
| 07:30 | 400 |
| 07:31 | 400 |
| 07:32 | 400 |
| 07:33 | 313 |

하지만 host-c의 400ms로 생긴 threshold alert는 어느 rule에서도 0건이었습니다. rule이 "최근 1분"을 볼 때는 데이터가 아직 없었고, 4분 뒤 데이터가 들어왔을 때는 그 1분이 이미 지나 있었습니다. `lab-ct-nodata`만 T+13.1에 host-c no data를 냈습니다. "값이 높다"가 아니라 "값이 없다"는 알림입니다.

### 정해야 하는 것

rule이 보는 시간 범위는 수집 지연보다 길어야 합니다. 1분 범위에 4분 지연이면 그 값은 영영 평가되지 않습니다.

- 수집 지연을 먼저 잽니다. 대부분의 Elastic integration은 `event.ingested`를 남깁니다. `@timestamp`와 `event.ingested`의 차이로 지연 분포를 봅니다.

```sql
FROM logs-*
| WHERE @timestamp > NOW() - 1 hour AND event.ingested IS NOT NULL
| EVAL delay_s = DATE_DIFF("second", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(delay_s, 50), p99 = PERCENTILE(delay_s, 99), worst = MAX(delay_s) BY data_stream.dataset
| SORT p99 DESC
```

- rule의 시간 범위를 지연의 p99보다 길게 잡습니다. 실행 주기는 그대로 두고 범위만 늘리면 같은 값을 여러 번 보게 되므로, 알림 빈도는 "상태가 바뀔 때만"으로 둡니다.
- 지연이 길고 들쭉날쭉한 소스(배치 전송, 폐쇄망의 파일 반입)는 실시간 threshold rule로 보지 않습니다. 대신 수집 지연 자체를 감시하는 rule을 둡니다.

## 튐과 반복

### 실측: alert delay

T+6에서 8의 짧은 튐(1분 평균으로는 2번)에서 `lab-ct-recover`, `lab-ct-nodata`, `lab-ct-flapping`은 T+7.0에 알렸고, `lab-ct-delay3`은 알리지 않았습니다.
T+34부터 계속 높아진 구간에서 `lab-ct-delay3`은 T+37.1에 알렸습니다. 문제가 시작되고 약 3분 뒤입니다.

alert delay(`alert_delay.active`)는 조건이 연속 몇 번 맞아야 alert를 만들지 정합니다. 짧은 튐을 거르는 대신 진짜 장애도 그만큼 늦게 압니다. 1분 주기에 3번이면 최소 2분이 늦어집니다. 몇 번으로 할지는 "이 지표가 몇 분 높으면 사람이 봐야 하는가"로 정합니다.

### 실측: flapping

T+20에서 32 동안 host-a는 1분마다 400ms와 정상을 오갔습니다. 12분 동안 상태가 열 번 넘게 바뀔 상황입니다.

| rule | 이 구간의 알림 수 | 그 뒤 |
| --- | --- | --- |
| `lab-ct-recover`, `lab-ct-nodata` | 각 3번(active, recovered, active) | 그 뒤 flapping으로 표시되고 active로 유지. T+34부터 진짜로 높아졌을 때 새 알림 없음 |
| `lab-ct-flapping` | 3번 | T+34.2에 recovered, T+35.2에 다시 active |
| `lab-ct-delay3` | 0번 | 연속 3번을 넘은 적이 없음 |

flapping 감지는 기본으로 켜져 있습니다. 이 lab space의 설정은 "최근 20번 실행 중 4번 이상 상태가 바뀌면 flapping"이었습니다. flapping 상태의 alert는 회복되지 않고 active로 남으므로 알림 폭주를 막습니다.
대가가 있습니다. `lab-ct-recover`와 `lab-ct-nodata`는 T+34부터 시작된 진짜 장애에 새 알림을 보내지 않았습니다. alert가 이미 active였기 때문입니다. 받는 사람 입장에서는 몇 분 전에 온 알림 이후 조용했습니다.

rule별 flapping 설정은 Stack 9.3부터 쓸 수 있습니다(이전에는 space 전체 설정만). `lab-ct-flapping`처럼 최근 10번 중 3번으로 줄이자 flapping 판정이 일찍 풀려 T+35.2에 새 알림이 나갔습니다.

### 정해야 하는 것

| 지표 성격 | 설정 |
| --- | --- |
| 짧은 튐이 흔하고 지속될 때만 의미 있음 | alert delay 2에서 3 |
| 오르내림 자체가 문제의 신호(재시작 반복 등) | flapping을 rule에서 끄거나 기준을 낮춰, 오르내림이 보이게 함 |
| 대부분의 rule | space 기본 flapping 유지, 대신 알림 빈도는 "상태가 바뀔 때"와 일정 주기 요약을 같이 씀 |

flapping 상태가 계속되는 alert는 그 자체로 확인할 대상입니다. Alerts 화면에서 flapping 필터로 주기적으로 봅니다.

## rule 실행 실패

### 실측

`lab-esql-missing-index`는 없는 index를 조회하도록 만들어, 실험 내내 실행이 실패했습니다. rule 목록에는 Failed로 나오지만 alert와 알림은 한 건도 없습니다.

![Rules 화면에서 lab-로 검색한 결과. lab-esql-missing-index만 Last response가 Failed, Success rate 0%이고 나머지는 Succeeded입니다. 위에 Error found in 1 rule 배너가 보입니다.](../../../assets/detection/rules-list-failed.jpg)

실패 이유는 rule 실행 기록인 event log(`.kibana-event-log-*`)에 남습니다.

```text
verification_exception: Unknown index [lab-missing-index]
```

이 lab은 여러 사람이 데모용 rule을 켜 두는 공용 환경입니다. 지난 24시간 동안 실행된 rule 2,162개 중 186개가 한 번 이상 실패했고, 가장 흔한 이유는 rule이 조회하는 index나 field가 없는 ES|QL `verification_exception`이었습니다. 데이터가 들어오지 않는 환경에 rule을 일괄로 켜면 흔히 생기는 상태입니다.

### 감시 rule

event log를 조회하는 ES|QL rule을 하나 두면 실패한 rule을 알림으로 받을 수 있습니다.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY rule.name
| KEEP rule.name, failures
```

5분마다 실행하고, 시간 범위 15분, 행마다 alert(`groupBy: row`)를 만들도록 했습니다. lab에서 이 rule은 `lab-esql-missing-index`를 포함해 실패 중인 rule마다 alert를 만들었습니다.

- event log index는 Kibana 문서에서 technical preview로 표시돼 있습니다([Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)). field 구조가 바뀔 수 있으므로 업그레이드 뒤에는 이 감시 rule이 그대로 도는지 확인합니다.
- 이 rule을 만든 사용자에게 `.kibana-event-log-*`를 읽을 권한이 있어야 합니다. rule은 저장한 사용자의 권한으로 만든 API key로 돕니다.
- 실패한 rule이 수백 개면 alert도 수백 개가 됩니다. 처음 켤 때는 실패 중인 rule을 먼저 정리하거나, `rule.name` 대신 실패 이유로 묶습니다.

## 알림 경로

### 실측

`lab-es-gap-host-b`에는 index connector와 함께, 존재하지 않는 주소로 보내는 webhook을 붙였습니다. alert가 생긴 T+11.5에 index connector는 성공했고 webhook은 실패했습니다.

```text
error calling webhook, request failed: [ENOTFOUND] getaddrinfo ENOTFOUND lab-unreachable.invalid
```

rule 실행은 성공이라 rule 목록에는 Succeeded로 나왔습니다(위 캡처의 `lab-es-gap-host-b`). action 실패는 rule 상태에 드러나지 않고 event log에만 남았습니다. 실험 동안 webhook 실패가 6건 기록됐습니다. 재시도가 포함된 수입니다.

### 감시 rule과 heartbeat

action 실패도 같은 방식으로 감시합니다.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "actions" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY kibana.action.name
| KEEP kibana.action.name, failures
```

webhook을 한 번 직접 실행해 실패를 만들자 이 rule이 `lab-broken-webhook`에 대한 alert를 만들었습니다.

여기에 빈틈이 하나 남습니다. 감시 rule의 알림도 같은 메신저 connector로 나간다면, 메신저 연결이 끊긴 사실도 그 메신저로는 알 수 없습니다. 그래서 받는 쪽에서 확인하는 heartbeat를 둡니다.

- 매일 정해진 시각에 반드시 알림을 보내는 rule을 만듭니다. 예를 들어 "최근 1일 수집 건수가 0보다 크면"처럼 항상 참인 조건에, 알림 빈도를 하루 한 번으로 둡니다.
- 운영 담당자가 그 알림이 왔는지 매일 확인합니다. 메신저 쪽에 정해진 시각까지 메시지가 없으면 알리는 기능이 있으면 그것을 씁니다.
- 감시 rule의 알림은 가능하면 운영 알림과 다른 경로(메일과 메신저처럼)로 보냅니다.

## 운영 전 검증

rule을 운영에 올리기 전에 위 다섯 가지를 실제로 일으켜 봅니다.

| 확인 | 방법 | 기대 결과 |
| --- | --- | --- |
| 조건이 맞으면 알림 | 테스트 index에 기준을 넘는 문서를 씀 | 정해진 경로로 알림 도착 |
| 데이터가 끊기면 | 테스트 대상의 수집을 멈춤 | 정한 no data 동작대로. recover라면 그 사실을 운영자가 알고 있음 |
| 데이터가 늦으면 | 수집 지연 p99를 잼 | rule의 시간 범위가 p99보다 김 |
| rule이 실패하면 | 일부러 틀린 query의 rule을 하나 둠 | 실행 실패 감시 rule이 알림 |
| 알림 경로가 끊기면 | connector 주소를 잠시 틀리게 함 | action 실패 감시 rule이 다른 경로로 알림 |
| heartbeat | 다음 날 정해진 시각 | 받는 쪽에 도착 |

정기 점검으로는 한 달에 한 번 다음을 봅니다. 한 번도 알림을 보내지 않은 rule(조건이 현실과 맞지 않거나 데이터가 없을 가능성), flapping 상태가 오래 이어진 alert, 꺼 둔 rule과 snooze 상태로 잊힌 rule입니다.

## 연속 두 번을 기다리는 실제 시간

로컬 Kibana 9.6.0에서 서비스별 2분 p95가 2,000ms를 넘는지 1분마다 확인했습니다. 두 그룹에 각각 153초간 5,000ms, 이어 160초간 100ms 표본을 약 10초 간격으로 보냈습니다. 실행 지연으로 실제 고부하 표본은 16개와 14개, 정상 표본은 각각 16개였습니다. 최초 고부하 표본 시각부터 event log의 `new-instance`까지, 한 번만 요구한 룰은 58.69 / 37.38초, 연속 두 번은 115.83 / 119.65초였습니다. 네 경보 모두 복구됐습니다.

두 룰의 관측 차이는 57.14 / 82.27초였습니다. 같은 클러스터에서 다른 작업도 돌았고 두 룰의 실행 시각도 달랐습니다. 지연 예산이 작으면 예약 실행 간격과 실제 실행 이력을 함께 보고 연속 횟수를 조정하세요. 짧은 스파이크의 오탐 감소나 외부 통지 지연까지 잰 값은 아닙니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## 연속 평가를 한 번 더 기다리는 비용

9.6.0에서 두 Classic 룰을 동시에 실행했습니다. 1분마다 최근 2분의 서비스별 p95가 2,000ms를 넘는지 봅니다. 매회 새 서비스에 10초 간격으로 5,000ms 14건과 100ms 20건을 보냈습니다. 첫 이상 문서의 예정 시각부터 Kibana가 `new-instance`를 기록하기까지 걸린 시간입니다. 송신 시차는 실제 요청 시작과 예정 시각 간 차이의 최댓값입니다.

| 측정값 | 1회 | 2회 |
| --- | ---: | ---: |
| 연속 1회 (초) | 31.561 | 32.501 |
| 연속 2회 (초) | 88.897 | 88.757 |
| 추가 지연 (초) | 57.336 | 56.256 |
| 최대 송신 시차 (ms) | 5 | 5 |

추가 지연은 두 회차 사이에 1.080초 달라졌습니다. 평가 시각이 정확히 정렬되지 않아 한 주기인 60초와도 다릅니다. 짧은 장애에 빨리 대응해야 한다면 연속 횟수를 낮춰 보고 일시적인 잡음에 경보가 늘어나는지도 확인하세요. 외부 통지 시간은 포함하지 않았습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**통지가 빠지면 마지막으로 확인한 기록을 기준으로 다음 조사 담당자를 정하세요.**

최근 이벤트가 보이면 같은 시각의 룰 실행 기록을 찾으세요. 실행 기록이 없으면 룰 담당자에게, 경보는 열렸지만 수신 기록이 없으면 통지 담당자에게 넘기세요. 마지막으로 확인한 시각과 확인하지 못한 구간을 함께 적으세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| no data 동작 | 대상이 고정이면 알림, 자주 바뀌면 recover나 do nothing과 별도 건수 감시 |
| ES query 계열 rule | 건수 미만 rule을 따로 둠 |
| 시간 범위 | 수집 지연 p99보다 길게 |
| alert delay | 지속돼야 의미 있는 지표만. 늦어지는 시간을 감안 |
| flapping | 기본 유지. 오르내림이 신호인 rule은 rule별로 끄거나 낮춤 |
| rule 실행 실패 | event log ES\|QL 감시 rule |
| action 실패 | event log ES\|QL 감시 rule, 다른 경로로 알림 |
| 알림 경로 전체 | 매일 heartbeat를 받는 쪽에서 확인 |
