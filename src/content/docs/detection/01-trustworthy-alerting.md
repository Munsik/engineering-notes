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
tags: [alerts, incidents, audit]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

오류 로그가 발생했는데 당직자에게 연락이 오지 않았습니다. 해당 로그가 검색되는지, 룰이 그 시각에 실행됐는지, 통지 요청을 수신처가 받았는지 차례로 확인하면 다시 시험할 구간이 좁아집니다.

:::note[기준]
- Kibana Classic Alerting 기준입니다. 2026년 12월 25일에 데이터 누락, 룰 실행 권한, 커넥터 조건을 공식 문서와 대조했습니다. [Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)은 Stack 9.5에서 실험 기능이었고 9.6에서 정식 출시됐습니다. Universal Alerting으로 옮기는 절차는 [02](../02-universal-alerting/)에 있습니다.
- Elastic Cloud Hosted 9.5.5에서 2026년 11월 30일에 합성 입력으로 한 번 시험했습니다. 시작은 07:17:31 UTC입니다. T+는 시작 후 경과한 분을 나타내며, 캡처 화면은 KST입니다.
- 실험 코드와 결과는 [`labs/detection/trustworthy-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/trustworthy-alerting)에 있습니다.
- Elastic Security 탐지 룰은 검증 대상에서 제외했습니다. 운영 환경에서는 [룰 유형](https://www.elastic.co/docs/api/kibana/operation/operation-getruletypes)과 [커넥터 유형](https://www.elastic.co/docs/api/kibana/operation/operation-get-actions-connector-types)별로 `minimum_license_required`와 `enabled_in_license`를 확인하세요. [ECH 구독표](https://www.elastic.co/subscriptions/cloud)에서 Index는 Standard부터, Webhook은 Gold부터 표시됩니다. [자체 관리형 Basic](https://www.elastic.co/subscriptions)은 Index를 포함하지만 Webhook은 포함하지 않습니다. 라이선스가 허용해도 Kibana 설정에서 커넥터 유형을 끌 수 있으므로 `enabled_in_config`도 확인하세요.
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
  D -. "④ 설정이 알림을 누름<br/>delay, flapping, snooze" .-> X1
  E -. "⑤ 알림 경로 실패" .-> X1
```

| # | 원인 | 겉으로 보이는 것 | 막는 곳 |
| --- | --- | --- | --- |
| 1 | 데이터가 끊김 | 설정에 따라 경보가 닫히거나 열린 채로 남고, 데이터 누락 경보가 생기기도 함 | no-data 설정과 대상별 건수 감시 |
| 2 | 데이터가 늦게 들어옴 | rule이 실행될 때는 아직 값이 없음 | rule의 시간 범위, 수집 지연 감시 |
| 3 | rule 실행 실패 | rule 목록에는 Failed로 나오지만 알림은 없음 | event log 감시 rule |
| 4 | 경보 생성이 늦어지거나 알림이 억제됨 | 연속 조건을 기다리는 동안 경보가 없거나, 열려 있어도 알림이 오지 않음 | 연속 조건, flapping, snooze와 [점검 시간](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) 확인 |
| 5 | 알림 경로 실패 | alert와 action 실행은 있지만 받는 쪽에 없음 | event log 감시 rule, heartbeat rule |

## 실험 구성

세 호스트의 응답 시간(`latency_ms`)을 15초 간격으로 40분 동안 생성하도록 설정했습니다. 다음은 생성 계획입니다. 시간 구간은 시작을 포함하고 끝은 제외합니다. 당시 요약에 남은 마지막 쓰기는 T+39.6입니다.

| 시간 | 상황 |
| --- | --- |
| T+0에서 6 | 세 host 모두 정상(50ms 안팎) |
| T+6에서 8 | host-a가 400ms로 튐 |
| T+9에서 15 | host-b 수집 끊김 |
| T+12에서 18 | host-c 전송을 4분 지연. 400 ms는 T+12부터 T+16 직전까지이고 이후에는 50 ms 이상 60 ms 미만 |
| T+20에서 32 | host-a가 1분마다 400ms와 정상을 오감 |
| T+34에서 40 | host-a가 400ms로 계속 높음 |
| T+40 이후 | 수집기가 멈춰 모든 host의 데이터가 끊김 |

네 개의 custom threshold 규칙은 1분마다 호스트별 최근 1분의 평균 `latency_ms`가 200을 넘는지 확인하도록 설정했습니다. 아래 두 ES query 규칙은 데이터 누락과 실행 실패를 확인하는 별도 조건입니다.

설정한 주기와 실제 실행 시각을 대조하세요. [Classic Alerting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-alerting-production-considerations)은 반복되는 규칙 확인과 알림을 보낼 때 생기는 작업이 다릅니다. 수집 지연이 작아도 실행이 늦다면 [Task Manager](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-task-manager-scaling-considerations)의 작업 적체와 실행 지연을 확인하세요. 운영에서는 `.kibana_task_manager` index의 replica가 최소 한 개 필요합니다.

| rule | 종류 | 다른 설정 |
| --- | --- | --- |
| `lab-ct-recover` | custom threshold | 데이터가 없으면 active alert를 recover(`noDataBehavior: recover`) |
| `lab-ct-nodata` | custom threshold | 데이터가 없으면 no data alert(`alertOnNoData`) |
| `lab-ct-delay3` | custom threshold | recover + alert delay 3번 연속(`alert_delay.active: 3`) |
| `lab-ct-flapping` | custom threshold | recover + rule별 flapping(최근 10번 중 3번 바뀌면) |
| `lab-es-gap-host-b` | ES query | host-b 문서가 최근 2분에 1건 미만이면 alert. 일부러 깨진 webhook을 action으로 붙임 |
| `lab-esql-missing-index` | ES query(ES\|QL) | 없는 index를 조회해 실행이 계속 실패 |

Index 커넥터가 `lab-alert-notifications`에 쓴 문서를 수신 기록으로 사용했습니다. Webhook 성공 여부와 담당자의 열람 여부는 여기서 알 수 없습니다. 아래는 실험 후 Alerts 화면입니다.

![Observability Alerts 화면. lab-5-2 태그의 custom threshold alert 15건이 보이고, 수집기가 멈춘 뒤 lab-ct-nodata의 host-a, host-b, host-c alert 3건이 Active로 남아 있습니다.](../../../assets/detection/alerts-table-lab.jpg)

## 데이터가 없을 때

### 실측

host-b 수집이 끊긴 T+9에서 15, 그리고 수집기가 멈춘 T+40 이후의 알림 기록입니다.

| rule | host-b 끊김(T+9에서 15) | 전체 수집 중단(T+40 이후) |
| --- | --- | --- |
| `lab-ct-recover` | 알림 없음 | T+44.0에 host-a **recovered** |
| `lab-ct-nodata` | T+10.1에 host-b no data, T+16.1에 recovered | T+41.1에 host-a, host-b, host-c 모두 no data |
| `lab-es-gap-host-b` | 07:28:58 UTC에 active, 07:34:00 UTC에 recovered | 07:59:57 UTC에 active |
| `lab-ct-delay3` | 알림 없음 | T+41.1에 host-a recovered |

`lab-ct-recover`는 입력이 멈춘 뒤 host-a의 경보를 닫았습니다. Index 커넥터가 `recovered`를 기록했지만 host-a에서 새로 들어온 정상값은 없었습니다.

### 정해야 하는 것

대상별로 데이터가 없을 때 경보를 열지, 유지할지, 닫을지 정하세요. 처음부터 보고하지 않은 호스트를 찾으려면 예상 호스트 목록이 필요합니다.

| 상황 | 권하는 설정 |
| --- | --- |
| host나 서비스가 고정돼 있고, 데이터가 끊기면 그 자체가 장애 | no data alert(custom threshold `alertOnNoData`) |
| auto scaling처럼 대상이 자주 생기고 없어짐 | `recover`나 do nothing. 대신 전체 수집 건수를 감시하는 rule을 따로 둠 |
| ES query, index threshold 룰 | 대상별 필터를 걸고 건수가 기준 미만인지 따로 확인합니다. [상위 그룹만 검사](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-index-threshold)하면 누락된 대상이 결과에 없을 수 있습니다 |

[Custom threshold 룰의 데이터 누락 설정](https://www.elastic.co/docs/solutions/observability/incident-management/create-custom-threshold-rule)은 활성 경보 회복, 누락 알림, 기존 상태 유지 중에서 선택합니다. [Observability 릴리스 노트](https://www.elastic.co/docs/release-notes/observability)는 9.4.0과 9.2.8에 이 선택지를 기록합니다. 그룹별로 `Do nothing`을 쓴다면 패치 버전도 확인하세요. 9.4.7과 9.5.4에서 데이터가 끊겨도 그룹의 활성 경보가 유지되도록 수정했습니다.

그룹을 지정하지 않으면 Elasticsearch 조회 실패로도 누락 경보가 열릴 수 있습니다. 수집 중단으로 판단하기 전에 실행 기록을 확인하세요. 그룹별 누락 알림을 켜면 이전에 관측한 그룹이 사라졌을 때 알립니다. 자동으로 증감하는 환경에서는 폐기된 호스트까지 경보로 잡힐 수 있습니다. 대상을 폐기한 사실을 확인한 뒤 Alerts에서 Mark as untracked로 정리하세요.

`lab-ct-nodata`의 no data alert는 같은 rule의 threshold alert와 같은 alert로 이어집니다. T+40 이후 host-a는 400ms alert가 active인 채로 no data로 바뀌었고, 수집이 돌아오지 않는 한 계속 열려 있었습니다. 캡처에서 Active로 남은 세 건이 이 alert입니다.

## 늦게 들어오는 데이터

### 실측

host-c는 6분 동안 전송을 4분씩 늦췄습니다. 400 ms를 넣은 구간은 앞의 4분입니다. 아래 값은 도착한 뒤 이벤트 시각별로 다시 구한 1분 평균입니다.

| 분(UTC) | host-c 1분 평균(ms) |
| --- | --- |
| 07:29 | 140 |
| 07:30 | 400 |
| 07:31 | 400 |
| 07:32 | 400 |
| 07:33 | 313 |

host-c의 400 ms 표본으로 열린 임계값 경보는 없었습니다. rule이 "최근 1분"을 볼 때는 데이터가 아직 없었고, 4분 뒤 데이터가 들어왔을 때는 그 1분이 이미 지나 있었습니다. `lab-ct-nodata`만 T+13.1에 host-c no data를 냈습니다. "값이 높다"가 아니라 "값이 없다"는 알림입니다.

### 정해야 하는 것

이벤트 시각 기준으로 1분만 조회하면 4분 뒤에 도착한 값은 빠집니다. 조회 범위를 정할 때는 검색이 가능해진 뒤 다음 룰이 실행될 때까지 걸리는 시간도 포함하세요.

[문서 ID로 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get)한 결과만으로 룰이 그 문서를 검색할 수 있었다고 판단하지 마세요. [자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/07f4f57c2e2744aea50cc2f1294e35722654b701/labs/editorial-103/visibility-and-rollover) 자동 refresh를 끄고 같은 ID를 조회했습니다. GET으로는 문서가 보였지만 검색 결과는 0건이었습니다. refresh 뒤에는 검색으로도 1건을 찾았습니다. 룰의 실제 실행 시각과 같은 대상에서 해당 ID를 검색으로 처음 확인한 시각을 기록하세요. 실행 뒤에 처음 찾았다면 실행 당시에도 검색됐는지는 미확인으로 남기세요.

- [`event.ingested`](https://www.elastic.co/docs/reference/ecs/ecs-event)와 `@timestamp`가 모두 있으면 중앙 저장소 도착까지의 지연을 계산합니다. 아래 query는 최근 한 시간에 발생해 이미 검색되는 문서만 셉니다. 정확히 한 시간 전은 제외하고 현재 시각은 포함합니다. 미도착 문서와 `event.ingested` 누락은 분모에서 빠집니다. 종료 시각을 빼면 시계가 앞서서 미래로 기록된 이벤트까지 들어옵니다.

```sql
FROM logs-*
| WHERE @timestamp > NOW() - 1 hour AND @timestamp <= NOW() AND event.ingested IS NOT NULL
| EVAL delay_s = DATE_DIFF("second", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(delay_s, 50), p99 = PERCENTILE(delay_s, 99), worst = MAX(delay_s) BY data_stream.dataset
| SORT p99 DESC
```

- p99는 관측 지연의 99번째 백분위수입니다. 모든 입력이 발생 50초 뒤 검색된다고 가정해 봅시다. 발생 후 60초에 처음 확인하면서 최근 55초만 조회하면 p99보다 긴 범위여도 이 이벤트를 놓칩니다. [실행 간격](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)과 지연을 함께 대조하고, 범위를 늘리면 평균과 반복 알림이 어떻게 달라지는지 시험하세요.
- 지연이 길고 들쭉날쭉한 소스(배치 전송, 폐쇄망의 파일 반입)는 실시간 threshold rule로 보지 않습니다. 대신 수집 지연 자체를 감시하는 rule을 둡니다.

### 같은 이벤트를 두 번 조회하는 경우

[Elasticsearch 9.6.0에서 두 번](https://github.com/Munsik/engineering-notes/tree/92c332d5ee3831033e163d797d6347004583e1fa/labs/editorial-103/windows-and-turns) 합성 문서 60건을 조회했습니다. 0초부터 59초까지 매초 한 건씩 발생하고 50초 뒤부터 검색할 수 있다고 가정했습니다. 두 시각을 정수 필드에 넣고, 0·60·120·180초에 검색 가능한 문서 중 발생 시각이 조회 시작보다 늦고 종료 시각 이하인 문서만 골랐습니다.

두 회차 모두 조회 폭이 55초일 때 6~10초에 발생한 5건만 잡혔습니다. 폭만 111초로 늘리면 60건을 모두 찾지만, 10초에 발생한 문서는 60초와 120초에 모두 잡혀 합계가 61건입니다. 실제로 실행한 것은 검색 query입니다. 통지가 두 번 갔는지는 룰 실행과 수신 기록을 대조해야 합니다.

## 튐과 반복

### 실측: alert delay

T+6부터 T+8 직전까지의 짧은 상승 구간에서 Index 커넥터의 active 기록은 `lab-ct-recover` 07:24:31, `lab-ct-nodata` 07:24:34, `lab-ct-flapping` 07:24:40 UTC입니다. `lab-ct-delay3`의 수신 기록은 없었습니다.
T+34부터 계속 높아진 구간에서 `lab-ct-delay3`은 T+37.1에 알렸습니다. 문제가 시작되고 약 3분 뒤입니다.

경보 지연(`alert_delay.active`)은 조건을 연속으로 몇 번 충족해야 경보를 만들지 정합니다. 세 번을 요구하면 첫 위반을 확인한 뒤 두 번 더 확인해야 합니다. 실제 경과 시간은 실행 이력으로 재세요.

### 실측: flapping

T+20에서 32 동안 host-a는 1분마다 400ms와 정상을 오갔습니다. 12분 동안 상태가 열 번 넘게 바뀔 상황입니다.

| rule | 이 구간의 알림 수 | 그 뒤 |
| --- | --- | --- |
| `lab-ct-recover`, `lab-ct-nodata` | 각 3번(active, recovered, active) | T+34부터 지속적으로 높아졌을 때 새 active 기록 없음 |
| `lab-ct-flapping` | 3번 | T+34.2에 recovered, T+35.2에 다시 active |
| `lab-ct-delay3` | 0번 | 연속 3회 충족에 따른 active 기록 없음 |

실험 공간의 flapping 감지 기준은 최근 20회 실행 중 상태 변경 4회였습니다. 경보가 짧은 간격으로 열리고 닫히기를 반복하면 [회복 처리를 미뤄](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts) 통지량을 줄일 수 있습니다.
T+34에 높은 값이 이어지기 시작했을 때 `lab-ct-recover`와 `lab-ct-nodata`의 새 active 기록은 없었습니다. 직전 active 뒤 recovered가 없었다는 사실은 수신 기록으로 확인할 수 있습니다. 실행별 flapping 판정 이력은 남아 있지 않습니다.

[Flapping 설정](https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules)에서 `lab-ct-flapping`은 확인 범위를 20회에서 10회로, 상태 변경 기준을 4회에서 3회로 함께 바꿨습니다. T+35.2에 새 active 기록이 있지만 어느 설정이 차이를 만들었는지는 이 비교만으로 알 수 없습니다.

### 정해야 하는 것

| 지표 성격 | 설정 |
| --- | --- |
| 짧은 튐이 흔하고 지속될 때만 의미 있음 | alert delay 2에서 3 |
| 반복 재시작처럼 상태 변화 자체가 중요한 경우 | 같은 실행 범위에서 변경 기준을 낮추면 flapping으로 분류되기 쉽습니다. 전환 횟수를 별도로 세고 설정을 하나씩 바꿔 누락과 통지량을 대조하세요 |
| 대부분의 rule | space 기본 flapping 유지, 대신 알림 빈도는 "상태가 바뀔 때"와 일정 주기 요약을 같이 씀 |

flapping 상태가 계속되는 alert는 그 자체로 확인할 대상입니다. Alerts 화면에서 flapping 상태인 alert를 주기적으로 확인합니다.

## rule 실행 실패

### 실측

`lab-esql-missing-index`는 없는 index를 조회하도록 만들어, 실험 내내 실행이 실패했습니다. rule 목록에는 Failed로 나오지만 alert와 알림은 한 건도 없습니다.

![Rules 화면에서 lab-로 검색한 결과. lab-esql-missing-index만 Last response가 Failed, Success rate 0%이고 나머지는 Succeeded입니다. 위에 Error found in 1 rule 배너가 보입니다.](../../../assets/detection/rules-list-failed.jpg)

실패 이유는 rule 실행 기록인 event log(`.kibana-event-log-*`)에 남습니다.

```text
verification_exception: Unknown index [lab-missing-index]
```

이 시험에서 `lab-esql-missing-index`는 07:19부터 08:10 UTC까지 실행 실패가 34건이었습니다. 조회 실패 구간에는 조건을 평가하지 못했으므로 서비스 상태 판단을 보류합니다.

### 감시 rule

event log를 조회하는 ES|QL rule을 하나 두면 실패한 rule을 알림으로 받을 수 있습니다.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY rule.name
| KEEP rule.name, failures
```

5분마다 최근 15분을 조회하고 행마다 경보를 만들었습니다(`groupBy: row`). 요약에서 `lab-esql-missing-index`의 실패 경보를 확인했습니다. 같은 이름의 룰은 한 행으로 합쳐질 수 있고 같은 실패가 여러 조회 범위에 들어갈 수도 있으므로, 원본의 룰 식별자와 실행 시각을 함께 확인하세요.

- event log index는 Kibana 문서에서 technical preview로 표시돼 있습니다([Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)). field 구조가 바뀔 수 있으므로 업그레이드 뒤에는 이 감시 rule이 그대로 도는지 확인합니다.
- 룰을 편집한 뒤 감시 룰이 `.kibana-event-log-*`를 계속 읽을 수 있는지 확인하세요. [Kibana에서 룰을 저장](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup)하면 Hosted와 자체 관리형에서는 저장 당시 사용자의 권한이 Elasticsearch API 키에 반영됩니다. Serverless는 당시 역할에 맞춘 Elastic Cloud API 키를 사용합니다. 이 시험에서는 Serverless의 이벤트 로그 접근을 확인하지 않았습니다.
- 실패한 룰이 많으면 감시 알림도 늘 수 있습니다. 먼저 원인이 같은 실패를 모아서 처리한 뒤 알림을 켜세요.

## 알림 경로

### 실측

`lab-es-gap-host-b`에는 Index와 Webhook 커넥터를 모두 연결했습니다. 수신 index에는 07:28:58 UTC에 active가 기록됐습니다. Webhook은 존재하지 않는 테스트 주소로 보내도록 설정했습니다.

```text
error calling webhook, request failed: [ENOTFOUND] getaddrinfo ENOTFOUND lab-unreachable.invalid
```

07:19부터 08:10 UTC까지 `lab-es-gap-host-b`의 실행 성공은 34건, Webhook 실행 실패는 6건이었습니다. 저장된 집계에는 개별 실행을 연결할 키가 없습니다. 몇 건이 재시도였는지, 어느 알림이 도착하지 않았는지는 이 합계만으로 판정할 수 없습니다.

한 사건을 메일과 Webhook 양쪽으로 보내야 한다면 수신 기록 두 건이면 충분할까요? [자체 관리형 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/e67fbe457b3685ec73444ee441538ada60b309d6/labs/editorial-103/identity-and-receipts) 합성 수신 기록을 조회했습니다. 사건 X에 경로별 한 건씩 넣은 복사본과 메일만 두 건 넣은 복사본은 모두 합계가 두 건입니다. 후자에서는 Webhook 수신을 확인할 수 없습니다. 여기에 Webhook 기록 한 건을 더한 복사본은 세 건이지만 두 경로 모두 수신이 확인됩니다. 메일이 두 번 기록된 이유는 별도로 조사하세요. 실제 통지를 보내거나 과거 실패를 재현한 시험은 아닙니다.

### 감시 rule과 heartbeat

action 실패도 같은 방식으로 감시합니다.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "actions" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY kibana.action.name
| KEEP kibana.action.name, failures
```

별도 수동 시험에서 Webhook 호출을 실패시키자 감시 룰이 `lab-broken-webhook`의 경보를 만들었습니다. 이 경보가 외부에 전달됐는지는 확인하지 못했습니다.

여기에 빈틈이 하나 남습니다. 감시 rule의 알림도 같은 메신저 connector로 나간다면, 메신저 연결이 끊긴 사실도 그 메신저로는 알 수 없습니다. 그래서 받는 쪽에서 확인하는 heartbeat를 둡니다.

- 운영 로그와 별개로 매일 식별자가 다른 시험 이벤트를 보내세요. 최근 하루의 로그가 0건이면 전송 조건도 거짓이 될 수 있어, 운영 로그 건수에 의존하면 수집 중단과 통지 경로 장애가 구분되지 않습니다.
- 운영 담당자는 수신처에서 기한 내 같은 ID가 도착했는지 확인하세요. 도착하지 않으면 시험 입력, 룰 실행, 커넥터 결과 순으로 추적하세요.
- 감시 rule의 알림은 가능하면 운영 알림과 다른 경로(메일과 메신저처럼)로 보냅니다.

## 운영 전 검증

운영에 적용하기 전에 별도 테스트 환경에서 아래 조건을 하나씩 시험하세요. 표에는 기대 결과를 적었습니다.

| 확인 | 방법 | 기대 결과 |
| --- | --- | --- |
| 조건이 맞으면 알림 | 테스트 index에 기준을 넘는 문서를 씀 | 정해진 경로로 알림 도착 |
| 데이터가 끊기면 | 테스트 대상의 수집을 멈춤 | 정한 no data 동작대로. recover라면 그 사실을 운영자가 알고 있음 |
| 데이터가 늦으면 | 룰 실행 직전과 직후에 동일한 지연 입력을 보냄 | 두 경우 모두 어느 실행이 값을 평가했는지 확인하고 누락된 경우를 기록 |
| rule이 실패하면 | 일부러 틀린 query의 rule을 하나 둠 | 실행 실패 감시 rule이 알림 |
| 알림 경로가 끊기면 | 격리된 테스트 커넥터에서만 발송 실패를 재현 | 다른 경로로 실패 알림을 수신 |
| heartbeat | 다음 날 정해진 시각 | 받는 쪽에 도착 |

정기 점검으로는 한 달에 한 번 다음을 봅니다. 한 번도 알림을 보내지 않은 룰(조건이 현실과 맞지 않거나 데이터가 없을 가능성), flapping 상태가 오래 이어진 alert, 꺼 둔 rule과 snooze 상태로 잊힌 rule입니다.

## 연속 두 번을 기다리는 실제 시간

로컬 Kibana 9.6.0에서 서비스별 2분 p95가 2,000ms를 넘는지 1분마다 확인했습니다. 두 그룹에 각각 153초간 5,000ms, 이어 160초간 100ms 표본을 약 10초 간격으로 보냈습니다. 생성기의 요청과 중간 조회에 걸린 시간 때문에 실제 고부하 표본은 16개와 14개, 정상 표본은 각각 16개였습니다. 최초 고부하 표본 시각부터 event log의 `new-instance`까지, 한 번만 요구한 룰은 58.69 / 37.38초, 연속 두 번은 115.83 / 119.65초였습니다. 네 경보 모두 복구됐습니다.

두 룰의 관측 차이는 57.14 / 82.27초였습니다. 같은 클러스터에서 다른 작업도 돌았고 두 룰의 실행 시각도 달랐습니다. 지연 예산이 작으면 예약 실행 간격과 실제 실행 이력을 함께 보고 연속 횟수를 조정하세요. 짧은 스파이크의 오탐 감소나 외부 통지 지연까지 잰 값은 아닙니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## 연속 평가를 한 번 더 기다리는 비용

9.6.0에서 두 Classic 룰을 동시에 실행했습니다. 1분마다 최근 2분의 서비스별 p95가 2,000ms를 넘는지 봅니다. 매회 새 서비스에 10초 간격으로 5,000ms 14건과 100ms 20건을 보냈습니다. 첫 이상 문서의 예정 시각부터 Kibana가 `new-instance`를 기록하기까지 걸린 시간입니다. 최대 송신 시차는 예정 시각과 실제 요청 시작 시각의 차이를 절댓값으로 비교한 결과입니다.

| 측정값 | 1회 | 2회 |
| --- | ---: | ---: |
| 연속 1회 (초) | 31.561 | 32.501 |
| 연속 2회 (초) | 88.897 | 88.757 |
| 추가 지연 (초) | 57.336 | 56.256 |
| 최대 송신 시차 (ms) | 5 | 5 |

연속 조건을 한 번 늘렸을 때 관측한 차이는 두 서비스에서 1.080초만큼 달랐습니다. 두 룰의 실행 시각이 달라 추가 지연을 60초로 고정할 수 없습니다. 외부 통지 시간은 포함하지 않았습니다. 수신이 늦었다면 [핵심 판단](#key-takeaway)에 따라 경보가 열린 뒤의 기록까지 대조하세요.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**통지가 빠지면 마지막으로 확인된 처리 단계부터 추적하세요.**

지금 이벤트만 보인다면 먼저 수집 담당자와 검색 가능 시각을 확인하고 룰 담당자와 실제 실행 시각을 대조하세요. 지금 검색된다는 사실만으로 당시 경보가 열렸다고 볼 수 없습니다. 실행 이력이 없으면 룰 담당자가, 경보가 열렸지만 수신 기록이 없으면 통지 담당자가 다음 단계를 확인합니다.

실험에서 룰 실행은 34번 성공했고 Webhook 호출은 6번 실패했습니다. 같은 통지를 여러 번 시도했는지 알 수 없어 누락된 통지 수는 미확인입니다. 해당 사건의 필수 경로마다 수신 기록을 확인해야 전달 성공으로 판정할 수 있습니다.

</aside>

| 결정 | 기준 |
| --- | --- |
| no data 동작 | 대상이 고정이면 알림, 자주 바뀌면 recover나 do nothing과 별도 건수 감시 |
| ES query 계열 rule | 건수 미만 rule을 따로 둠 |
| 시간 범위 | 검색 가능 시각과 다음 실행 시각을 함께 보고 지연 입력이 실제로 평가되는지 확인 |
| alert delay | 지속돼야 의미 있는 지표만. 늦어지는 시간을 감안 |
| flapping | 상태 전환 자체가 중요하면 전환 횟수를 따로 세고, 관측 범위와 기준 횟수를 한 번에 하나씩 조정 |
| rule 실행 실패 | event log ES\|QL 감시 rule |
| action 실패 | event log ES\|QL 감시 rule, 다른 경로로 알림 |
| 알림 경로 전체 | 매일 heartbeat를 받는 쪽에서 확인 |
