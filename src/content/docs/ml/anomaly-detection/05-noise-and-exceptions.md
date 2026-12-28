---
title: "Elasticsearch 이상 탐지 오탐과 점검 시간 예외 처리"
description: "점검 중 배치 서버의 급증만 숨기려면 예외를 호스트와 승인 시간으로 한정하세요. 같은 시간의 주문 장애와 점검 밖의 배치 서버 장애가 확정 레코드에 남는지 확인합니다."
related:
  - ml/anomaly-detection/04-reading-results
  - detection/03-silencing
  - ml/anomaly-detection/10-operating-loop
sidebar:
  label: 05. Noise와 예외 처리
  order: 5
tags: [anomalies, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

매주 점검 때 배치 서버의 응답 시간이 치솟습니다. 지난번에는 같은 15분 동안 주문 서버도 느려졌습니다. 당직자는 점검 중 배치 서버의 급증만 검토 대상에서 빼려고 합니다. 주문 장애와 점검이 끝난 뒤의 배치 서버 장애는 어떻게 찾을까요? 한 시간 동안 검토할 건수는 줄까요? 작업을 복제해 예외 목록을 바꾸면 원래 작업의 범위는 그대로일까요?

:::note[기준]
[Elasticsearch](https://www.elastic.co/downloads/elasticsearch)와 [Kibana](https://www.elastic.co/downloads/kibana) 9.6.0 기준입니다. 자체 구축과 Elastic Cloud Hosted에서 쓰는 [탐지기 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)과 [점검 일정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)을 다룹니다. 두 기능 모두 Elastic Stack에서 정식 지원됩니다(GA). Serverless는 검증 범위에서 제외했습니다.

2026년 12월 25일에 확인한 [자체 구축](https://www.elastic.co/subscriptions)과 [Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 단일·다중 지표 이상 탐지는 Platinum과 Enterprise에 표시됩니다. 자체 구축 Platinum은 신규 고객에게 판매하지 않습니다.

[2026년 12월 18일 실측 환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96)

:::

[핵심 판단](#key-takeaway)

## Noise 유형별 대응

[04에서 확인한 확정 레코드](../04-reading-results/)를 남기고 발송만 멈추려면 [알림 일시 중지](../../../detection/03-silencing/)를 먼저 검토하세요. 분석 대상이나 결과를 바꾸려면 작업 설정을 내보내고 문제가 생기는 단계를 찾으세요.

| 유형 | 먼저 해 볼 것 | 어디서 |
| --- | --- | --- |
| 애초에 분석할 필요가 없는 데이터(수집기 자신의 로그, health check 요청) | datafeed query에서 `must_not`으로 빼기 | datafeed |
| 한 번만 나타나는 급증 | 첫 급증에 즉시 대응할 필요가 없으면 [Alert delay](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)로 경보가 뜨기까지 필요한 연속 일치 횟수 조정 | alert rule |
| 상승과 하락 중 한 방향만 분석해야 함 | `high_*`, `low_*`처럼 방향을 정한 function | detector(만들 때) |
| 통계적으로 유의해도 업무에 영향이 작은 변동 | custom rule condition으로 `actual`, `typical`, `diff_from_typical`에 하한 두기 | detector rule |
| 특정 호스트나 프로세스에서 반복되는 정상 동작 | 필터 목록(filter list)으로 예외 규칙의 범위 제한 | detector rule |
| 자주 등장하는 대상에 결과가 집중됨 | `exclude_frequent`(`all`, `none`, `by`, `over`). rare 계열에는 쓰지 않습니다. | detector(만들 때) |
| 이상값이 반복돼 다른 결과까지 영향을 받음 | `skip_model_update`로 해당 값을 학습에서 제외 | detector rule |
| 동작이 다른 대상을 하나의 집단으로 분석함 | datafeed query로 작업을 나누거나 `partition`을 같이 쓰기 | 작업 설계 |
| 일회성 점검 중 작업 전체에 같은 예외를 적용해도 됨 | 분석 전에 calendar에 scheduled event 등록 | calendar |
| 경보가 반복해서 켜지고 꺼지거나 잠정 결과 때문에 오탐이 발생함 | 전자는 Flapping Detection을 검토하고 후자는 Include interim results 끄기 | alert rule |

:::caution[결과와 학습을 따로 결정하세요]
`skip_result`만 쓰면 해당 결과를 만들지 않고 모델은 그 값을 학습합니다. `skip_model_update`만 쓰면 그 값을 모델 갱신에서 빼고 평소대로 결과를 계산합니다. 이미 저장한 결과는 두 방법 모두 그대로 둡니다.
:::

[검색 조건만 바꾼 시험](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/editorial-103/vector-and-exclusions)에서는 자체 구축 9.6.0 Basic에 1분 동안의 합성 요청 네 건을 넣었습니다. 점검기 A와 사용자 B가 모두 `/health`를 호출했습니다. 경로를 제외하자 C와 D만 남았습니다. 점검기 표시가 있는 요청만 제외하면 B와 C, 발신자를 모르는 D가 남았습니다. 조건을 풀자 두 회차 모두 네 건이 다시 보였습니다. 발신자 표시를 신뢰할 수 없다면 먼저 원본과 대조하세요. 여기서는 분석에 넣을 문서만 골랐습니다.

## Custom rule

탐지기(detector)마다 예외 규칙(custom rule)을 따로 설정합니다. Kibana에서는 job rule이라고 부릅니다. 실행 중인 작업에서도 [작업 변경 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)나 Kibana로 규칙을 바꿀 수 있습니다.

| 구성 | 내용(9.x API 기준) |
| --- | --- |
| `actions` | `skip_result`(기본값)는 결과를 만들지 않습니다. `skip_model_update`를 같이 주지 않으면 모델은 평소처럼 그 값으로 갱신됩니다.<br/>`skip_model_update`는 그 값을 모델 갱신에 쓰지 않습니다. `skip_result`를 같이 주지 않으면 결과는 평소처럼 나옵니다. 이상값이 반복돼 다른 결과까지 영향을 받을 때 씁니다.<br/>둘 다 주면 둘 다 적용됩니다. |
| `scope` | 필터 목록으로 규칙을 적용할 시계열을 고릅니다. `filter_type`은 `include`(기본) 또는 `exclude`입니다. scope에 쓸 수 있는 field는 그 detector의 `by`, `over`, `partition` field뿐입니다. |
| `conditions` | `applies_to`(`actual`, `typical`, `diff_from_typical`, `time`)를 `gt`, `gte`, `lt`, `lte`로 비교합니다. 조건이 여러 개면 모두 충족해야 합니다. 규칙에는 범위나 조건이 적어도 하나는 있어야 합니다. |
| 함수별 제약 | [작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)는 `lat_long`, `metric`, `rare`, `freq_rare`에 `time` 조건만 허용한다고 설명합니다. [rare 함수 문서](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)는 `rare`와 `freq_rare`에 조건을 추가할 수 없다고 합니다. 두 함수의 `time` 지원은 확인이 필요합니다. 두 함수에는 조건 없이 범위만 지정하세요. |

조건을 정할 때는 경계값과 실제로 제외하려는 구간의 값을 비교하세요.

예를 들어 `actual lt 20`은 실제 값이 20 미만일 때만 맞습니다. 실제 값이 101이면 평소 값이 낮아도 규칙이 적용되지 않습니다. 정확히 20인 값도 남습니다. 이 예는 비교 연산자의 뜻을 설명합니다.

### 예외 전후의 15분 구간 비교

[15분 급증](../02-bucket-span-and-data/) 하나를 숨기면 75점 이상인 레코드는 몇 건 남을지 먼저 예상해 보세요. Elastic Cloud Hosted 9.6.0에서 합성 지연 시간 표본 4,032개를 작업마다 똑같이 넣었습니다. 15분마다 평균 지연 시간의 상승을 찾는 `high_mean` 작업 두 개 중 하나에만 평균(`actual`)이 120ms를 초과하면 [`skip_result`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)를 적용했습니다. 정확히 120ms는 조건에 들지 않습니다.

2026년 12월 16일 18:00 이상 19:00 미만(UTC)의 네 구간에서 확정 레코드의 `record_score`를 비교했습니다. 높은 점수일수록 모델이 더 이례적으로 본 결과입니다. 평균은 입력에서 계산했습니다.

| 구간 시작(UTC) | 평균 지연 시간 | 기본 | 예외 적용 |
| --- | ---: | ---: | ---: |
| 18:00 | 203.33ms | 94.89 | 레코드 없음 |
| 18:15 | 56ms | 25.21 | 94.85 |
| 18:30 | 55ms | 13.12 | 76.02 |
| 18:45 | 54ms | 5.38 | 32.00 |

매회 새 작업으로 두 번 실행한 [기존 결과](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/ech-ml.json)를 다시 세어 보니 두 회차가 같았습니다. 전체 레코드는 4건에서 3건으로 줄었지만 75점 이상은 1건에서 2건으로 늘었습니다. 90점 이상은 양쪽 다 1건인데 시각은 18:00에서 18:15로 바뀌었습니다. 두 기준 모두 반올림 전 점수로 비교했습니다. 90점 이상인 건수만 보면 검토 시각이 바뀐 사실을 놓칩니다.

다른 입력인 [로컬 h12](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/local-ml.json)에서는 [5분 간격 표본](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/anomaly-detection/operating-loop/gen_metrics.py) 11개의 지연 시간을 높였습니다. 표본당 5분으로 환산하면 55분입니다. 두 회차 모두 그 한 시간의 확정 레코드는 기본 작업에서 4건, 예외를 적용한 작업에서 0건이었습니다. 입력 자체가 달라 급증이 이어진 시간의 영향만 분리할 수 없습니다.

2026-12-27에 [로컬 9.6.0 Trial 두 곳](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143)에서 콘솔 예제와 같은 산식으로 만든 입력과 h12 입력을 각각 다시 시험했습니다. 둘째 환경에서는 작업 순서를 뒤집었습니다. 두 환경 모두 콘솔 입력에서 75점 이상은 1건에서 2건으로 늘었고, 90점 이상인 구간은 18:00에서 18:15로 옮겨갔습니다. h12의 확정 레코드는 두 곳 모두 4건에서 0건으로 줄었습니다.

이 두 입력에서 점수가 바뀐 원인을 분리하지 못했습니다. 호스트별로 나누지 않은 이 비교만으로 같은 시간에 다른 서버의 장애가 기록되는지 알 수 없습니다. 실제 경보와 발송 건수도 측정하지 않았습니다. [핵심 판단](#key-takeaway)

### 상황별 rule 예

| 상황 | 규칙 |
| --- | --- |
| CPU iowait가 아주 낮은 수준에서 오르내림 | condition `actual lt 0.25`, `skip_result` ([Kibana 9.6.0 · `high_mean_cpu_iowait_ecs`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)) |
| DNS query의 정보량이 낮은 결과 | condition `actual lt 350`, `skip_result` ([Kibana 9.6.0 · `dns_tunneling_ea`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)) |
| 하우스키핑 process가 가끔 실행됨 | process 이름 filter list를 scope에 연결, `skip_result` (Elastic Security 문서의 예) |
| 건수가 적은 응답코드가 조금 흔들림 | condition `actual lt N`, `skip_result` |
| 부하 테스트 서버가 늘 이상하게 보여 다른 결과까지 흐려짐 | 해당 host filter list를 scope에 연결, `skip_result`와 `skip_model_update` |
| 폐기했거나 장기 정지한 장비의 수집 단절 | 장비 이름 filter list를 scope에 연결, `skip_result`. [09장 H6](../09-manufacturing-aiops/#h6-수집-단절-mes-host-telemetry-gap)의 예 |

다음은 호스트만 제한했을 때의 위험을 확인하는 시험용 예시입니다. 기존 규칙이 없는 시험 작업의 첫 detector가 `host.name`을 `partition_field_name`으로 쓰고, 지연 시간의 15분 평균을 계산한다고 가정합니다. `batch-01`에서만 평균 120ms 초과를 숨깁니다. 이 규칙에는 시각 조건이 없습니다. 점검이 끝난 뒤에도 같은 호스트의 15분 평균이 120ms를 넘으면 예외에 해당합니다. 점검 시간만 승인받았다면 이 규칙을 그대로 쓰지 마세요.

```json
PUT _ml/filters/batch-hosts
{ "items": ["batch-01"] }

POST _ml/anomaly_detectors/<job_id>/_update
{
  "detectors": [{
    "detector_index": 0,
    "custom_rules": [{
      "actions": ["skip_result"],
      "scope": { "host.name": { "filter_id": "batch-hosts", "filter_type": "include" } },
      "conditions": [{ "applies_to": "actual", "operator": "gt", "value": 120 }]
    }]
  }]
}
```

`scope`를 빼면 주문 서버에서도 평균 120ms 초과 결과가 빠집니다. 반대로 조건을 빼면 배치 서버의 작은 값까지 포함됩니다. 호스트가 influencer에만 있으면 이 규칙을 쓸 수 없습니다.

### 두 서버가 동시에 느려졌을 때

[별도 실험](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/editorial-103/restore-and-scope)에서는 자체 구축 Elasticsearch 9.6.0 Trial에서 `host`별로 15분 평균 지연 시간을 분석했습니다. `batch`와 `orders`가 각각 5분마다 보낸 합성 표본 4,032개를 작업마다 똑같이 넣었습니다. 2025년 12월 14일 18:00 이상 18:15 미만(UTC)에 두 서버의 평균은 각각 203.33ms였습니다.

작업마다 8,064개를 처리했습니다. 이 실험에서 쓴 [직접 입력 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-data)는 지원 중단 예정입니다.

예외가 없을 때는 두 서버의 확정 레코드가 하나씩 남았습니다. 120ms를 초과하면 `skip_result`를 적용하자 둘 다 사라졌습니다. 같은 조건에 `batch`만 포함하는 범위를 지정하니 `orders`의 레코드 하나가 남았습니다. 두 회차 모두 결과가 같았고 주문 서버의 점수는 예외가 없을 때와 같은 97.34였습니다. [확정 레코드 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에는 `exclude_interim=true`를 썼습니다. 실제 통지 여부는 확인하지 않았습니다. [핵심 판단](#key-takeaway)

### 점검이 끝난 뒤의 배치 장애

[추가 시험](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143)에서는 2026-12-16 18:00 UTC에 배치 서버 점검과 주문 장애가 겹치고, 20:00에는 배치 서버에만 장애가 발생하도록 입력을 만들었습니다. 예상과 달리 20:00에 주문 서버의 레코드도 남았습니다. 두 환경 모두 이 레코드의 평균은 56.33ms였습니다. 시각만 맞춰 보면 배치 장애가 기록됐다고 잘못 판단할 수 있습니다.

두 번째 장애가 21:00에 발생하도록 바꾸고 [비교할 사건](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/PLAN.md)을 미리 정한 뒤 새 노드 두 곳에서 한 번씩 시험했습니다. 작업마다 호스트별로 4,032건씩 총 8,064건을 처리했습니다. [1회](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/follow1.jsonl)와 [2회](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/follow2.jsonl)에서 호스트와 구간 시작 시각이 원장에 적힌 세 사건과 일치하는 확정 레코드를 대조했습니다. 아래 표의 결과는 두 번 모두 같았습니다.

| 예외 조건 | 18:00 배치 점검 | 18:00 주문 장애 | 21:00 배치 장애 |
| --- | --- | --- | --- |
| 예외 없음 | 남음 | 남음 | 남음 |
| 15분 평균 120ms 초과 | 빠짐 | 빠짐 | 빠짐 |
| 위 조건을 배치 서버로 제한 | 빠짐 | 남음 | 빠짐 |
| 배치 서버의 18:00 이상 18:15 미만으로 제한 | 빠짐 | 남음 | 남음 |

예외를 승인하기 전에 점검 중 다른 호스트의 장애와 점검 밖 같은 호스트의 장애를 모두 확인하세요. 마지막 조건에서 18:00 주문 장애는 97.34점, 21:00 배치 장애는 91.69점이었습니다. 두 회차에서 반올림 전 점수도 일치했습니다. 규칙은 작업을 열기 전에 설정했습니다. 실행 중 규칙 변경이나 실제 통지는 시험하지 않았습니다.

### 작업을 복제할 때 확인할 필터 목록

[10장의 시험](../10-operating-loop/#변경-반영-시점)에서 열린 작업의 필터 목록이나 규칙을 변경한 뒤에도 `h07`의 앞선 이틀 결과는 남았습니다. [로컬 두 회차](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local)에서 12월 27일 02:00과 02:15(KST)의 `h07` 기록은 예외가 없는 작업에만 있었습니다. 변경 직후 처음 영향을 받은 구간은 알 수 없습니다. 과거 구간을 다시 분석하려면 원본을 보존하고 시험 작업을 따로 만드세요.

[필터 목록 하나를 여러 작업이 참조할 수 있습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter). 두 시험 작업에 모두 `batch`만 예외로 둔 상태에서 비교를 시작한다고 가정해 보세요. 앞서 본 15분 동안 두 호스트의 평균은 각각 203.33ms입니다. 두 작업 모두 `host`에 `include`를 쓰고 평균이 120ms를 초과하면 `skip_result`를 적용합니다. 재분석 전에 변경안의 [목록에 실수로 `orders`를 추가](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter)하면 기준 작업에서도 주문 장애가 예외에 들어갈까요?

| 목록 구성 예시 | 기준 작업의 예외 대상 | 변경안의 예외 대상 |
| --- | --- | --- |
| 둘 다 `batch-control` 참조 | `batch`, `orders` | `batch`, `orders` |
| 기준은 `batch-control`, 변경안은 `batch-test` 참조 | `batch` | `batch`, `orders` |

[Elasticsearch 9.6.0 Trial 단일 노드 두 곳](https://github.com/Munsik/engineering-notes/tree/e1a0c2ebab12df489f5a86caf045e8208e8ce30e/labs/editorial-103/index-and-filter)에서 기준 작업 하나와 변경안 두 개를 만들었습니다. 한 번에 한 목록에만 `orders`를 추가하고 작업 설정과 목록을 조회한 뒤 제거했습니다. 두 회차 모두 공용 목록을 바꿀 때만 기준 작업이 참조한 목록에도 `orders`가 들어갔습니다. 제거할 때마다 두 목록 모두 `batch`만 남았습니다. 작업은 열지 않았습니다. 표는 이 설정을 적용할 때의 예외 범위입니다. 실제 반영 시점과 점수 변화는 확인하지 않았습니다.

두 경우 모두 주문 서버까지 예외에 포함하는 변경안은 철회하세요. 첫째 줄에서는 기준 작업의 범위도 바뀌었습니다. 두 작업에서 주문 기록이 모두 빠져도 원래 규칙이 장애를 놓쳤다고 판단할 근거가 없습니다.

변경 전에 [작업 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-jobs)에서 해당 detector의 `custom_rules` → `scope` → `host` 아래 `filter_id`와 `filter_type`을 확인하세요. [필터 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-filters)로 각 ID의 `items`도 함께 저장하세요. 작업 조회에는 클러스터 권한 `monitor_ml`, 필터 조회에는 `manage_ml`이 필요합니다. 목록을 확인할 수 없다면 비교를 보류하세요. [핵심 판단](#key-takeaway)

## Calendar와 scheduled event

배치와 주문 서버를 한 작업에서 분석한다면 점검 시간을 통째로 제외할 때 주문 장애도 가릴 수 있습니다. 일회성 점검이라도 연결한 작업의 모든 detector에 같은 예외를 적용해도 될 때만 분석 전에 calendar에 등록하세요. 이미 분석한 구간은 바뀌지 않습니다. 모델은 매주 반복되는 점검 패턴을 학습할 수 있으므로 먼저 같은 패턴이 계속 이상으로 잡히는지 확인하세요. 길거나 잦은 예외는 학습을 늦추거나 다른 이상을 가릴 수 있습니다.

[일정 추가 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)에서 `skip_result`와 `skip_model_update`는 기본값이 모두 `true`입니다. 개별 이상 레코드를 만들지 않고 모델 갱신을 건너뜁니다. [구간 요약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)은 0점으로 남습니다. 이때 0점은 장애가 없었다는 증거가 아닙니다. 반복 일정을 iCalendar(`.ics`) 파일로 가져오면 첫 회만 등록됩니다.

점검 일정 등록 요청의 응답을 받지 못했다면 다시 보내기 전에 캘린더에서 승인된 일정의 시각과 설명, 이벤트 ID를 확인하세요. [자체 구축 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/64bca689a76b09db6bde3cb919f59162239f684b/labs/editorial-103/calendar-retry-and-direction) 같은 일정을 연속으로 등록했습니다. 두 회차 모두 12월 1일 01:00~03:00(UTC) 일정 하나에 서로 다른 ID 두 개가 생겼습니다. 시험용 ID를 모두 삭제한 뒤 남은 일정은 0건이었습니다. 작업을 연결하지 않아 중복 등록이 점수에 미치는 영향은 알 수 없습니다.

아래 시각은 예시입니다. 시험용 작업 그룹과 아직 분석하지 않은 UTC 구간으로 바꾸세요.

```json
PUT _ml/calendars/planned-maintenance
{ "description": "계획된 점검" }

PUT _ml/calendars/planned-maintenance/jobs/web-jobs

POST _ml/calendars/planned-maintenance/events
{
  "events": [
    { "description": "DB 점검", "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}
```

[09장](../09-manufacturing-aiops/#계획-정지-calendar)의 작업 그룹에 점검 일정을 추가해도 이미 생성한 이상은 남습니다.

점검 일정은 적용할 작업과 기간을, 필터 목록은 참조하는 작업과 항목을 함께 기록하세요.

## DST

DST calendar는 데이터가 생성된 지역의 일광 절약 시간 전환에 맞춰 `force_time_shift` 이벤트를 만듭니다. 시차 전환 규칙이 다른 지역이 섞이면 시간대별로 작업을 나누고 datafeed query로 해당 지역 데이터만 보내는 방법을 검토하세요.

한국은 DST가 없어서 국내 데이터만 본다면 신경 쓸 일이 없습니다. 해외 법인 데이터를 같이 보거나, [평소와 다른 시각의 로그인](../07-scenarios/#평소와-다른-시각의-로그인)처럼 시각 자체를 분석하는 경우에 검토하면 됩니다.

## 모델 복구와 재실행

| 방법 | 언제 쓰나 | 소급 여부와 주의할 점 |
| --- | --- | --- |
| custom rule | 특정 조건의 결과나 모델 갱신 건너뛰기 | 앞으로 나올 결과에만 적용. 과거 anomaly는 남음 |
| calendar event | 미리 아는 이벤트 구간 빼기 | 분석 전에 등록해야 함 |
| model snapshot revert | 일회성 사건의 영향을 받은 모델을 이전 상태로 되돌리기 | [API로 실행하려면 job을 먼저 닫아야 함](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-reverting-model-snapshot). 이후 결과 삭제 옵션 `delete_intervening_results`의 기본값은 false. 그 기간을 다시 입력하려면 삭제가 필요함 |
| job reset | 설정은 그대로 두고 처음부터 다시 학습 | 닫힌 작업에서 실행. 결과와 모델 상태가 지워짐 |
| clone 후 재실행 | 설정을 바꿔서 새로 학습(detector 추가, bucket span 변경 포함) | 학습 기간이 다시 필요함. rule을 다 정한 다음에 돌리기 |

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**한 값만 제외할 때도 같은 구간의 다른 이상이 확정 레코드에 남는지 반드시 확인하세요.**

먼저 두 시험 작업의 필터 ID와 항목을 저장하고 변경안에는 별도 목록을 쓰세요. 공용 목록을 이미 바꿨다면 기준 작업의 목록을 원래대로 복원하세요. 같은 입력을 재분석해 작업·탐지기별로 장애 원장과 호스트, 구간 시작 시각을 맞추고 점수와 누락을 기록하세요.

실습에서 15분 평균이 120ms를 넘는 결과를 모두 숨기자 같은 시각의 주문 장애도 빠졌습니다. 배치 서버의 18:00부터 18:15 직전까지만 이 조건을 적용하자 18:00 주문 장애와 21:00 배치 장애가 모두 남았습니다.

주문 서버까지 예외에 포함하거나 기준 작업이 잡은 장애를 놓치면 변경안을 철회하세요. 원래 범위를 복원할 수 없거나 기준 작업이 장애를 놓쳤거나 점검 밖의 장애를 시험하지 못했다면 채택을 보류하세요.

</aside>

[06장](../06-operations/)에서 이 기록을 경보 실행 이력과 대조하세요. 발송 여부는 별도로 확인합니다.

## 참고 문서

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Add scheduled events to the calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Daylight saving time calendars](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-dst-calendars)
- [Manage seasonal time changes smoothly in Elasticsearch (Elastic Blog)](https://www.elastic.co/blog/daylight-saving-time-calendar-elasticsearch)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
- [Run a job, calendars and scheduled events](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Create a filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter)
- [Add a job to a calendar](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Anomaly detection alerts](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Revert a model snapshot](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)
- [Reset a job](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)
