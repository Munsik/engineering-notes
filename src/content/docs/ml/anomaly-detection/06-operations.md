---
title: "Elasticsearch ML 경보가 없을 때 job과 datafeed 점검하기"
description: "실시간 분석을 재개해도 과거 입력이 빠질 수 있습니다. 원본과 확정 버킷을 대조한 뒤 재분석할지, 규칙 실행과 알림 수신을 점검할지 결정합니다."
related:
  - detection/01-trustworthy-alerting
  - ml/anomaly-detection/03-memory-and-scale
  - ml/anomaly-detection/10-operating-loop
sidebar:
  label: 06. 운영 체크리스트
  order: 6
tags: [anomalies, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

교대 직전, 주문 서버에서 900ms가 걸린 요청 한 건을 발견했습니다. 당직자에게는 알림이 오지 않았습니다. 중단됐던 datafeed는 다시 실행 중이고, 요청이 발생한 5분 동안 원본과 확정 버킷에는 똑같이 두 건이 잡힙니다. 그중 한 건이 이 요청인지 어떻게 확인할까요?

빈 결과만으로는 정상이라고 판단할 수 없습니다. 먼저 당시 job에 보낸 입력에서 요청 ID와 응답 시간을 확인하세요. 처리 여부가 불분명하고 이 요청의 누락이 장애 판단을 바꿀 수 있다면 별도 job으로 그 구간을 다시 분석합니다. 처리한 사실을 확인한 뒤에는 경보 규칙이 어떤 결과를 평가했는지 확인합니다.

:::note[기준]
Elasticsearch와 Kibana 9.x의 실시간 이상 탐지 job과 Kibana Classic Alerting을 다룹니다. 2026년 12월 25일에 공식 문서와 [자체 구축](https://www.elastic.co/subscriptions) 및 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표를 확인했습니다. 이상 탐지 기반 경보 규칙은 Platinum과 Enterprise에서 제공합니다. 자체 구축 Platinum은 기존 고객만 갱신하거나 확장할 수 있습니다. 알림에 쓸 커넥터의 구독 조건과 권한은 따로 확인하세요.

[경보 설정 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)는 Stack과 Serverless의 Elasticsearch, Observability, Security 프로젝트를 다룹니다. [Elastic의 기능 표시 기준](https://www.elastic.co/docs/get-started/versioning-availability)에서 별도 단계 표시가 없으면 정식 출시(GA)로 봅니다. Serverless에서는 프로젝트별 요금제를 확인하세요. [Observability](https://www.elastic.co/docs/solutions/observability/observability-serverless-feature-tiers)는 Complete에서, [Security](https://www.elastic.co/docs/solutions/security/security-serverless-feature-tiers)는 Security Analytics Essentials와 Complete에서 머신 러닝을 제공합니다. 이 표만으로 아래 두 규칙의 설정 화면과 동작까지 확인할 수는 없습니다.

경보 실행 사례는 2026년 12월 26일 [사전 계획](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/PLAN.md)에 따라 새로 만든 [로컬 환경 두 곳](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local)에서 확인했습니다. 두 환경 모두 Elasticsearch와 Kibana 9.6.0 Trial입니다. 합성 데이터를 썼고 외부 통지 동작은 연결하지 않았습니다. 이전 [Elastic Cloud Hosted 실습](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested)은 수기 요약만 남아 별도로 표시했습니다.
:::

[핵심 판단](#key-takeaway)

## 새 경보가 없을 때 확인할 기록

먼저 조사할 시간대와 구간, 그때 요청이 있었어야 할 서버를 적으세요. job은 데이터를 일정한 시간 구간(버킷)으로 나눠 분석하고, datafeed는 원본을 조회해 job에 보냅니다. 아래 요청에 실제 ID를 넣고 마지막 요청의 시작·종료 시각을 조사할 구간으로 바꾸세요. 마지막 두 요청은 각각 최신 확정 버킷과 지정한 구간의 확정 버킷을 조회합니다. 예상한 버킷이 12개보다 많으면 `size`도 조정하세요.

```json
GET _ml/anomaly_detectors/<job_id>/_stats
GET _ml/datafeeds/<datafeed_id>/_stats
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12&start=1704067200000&end=1704070800000
```

[5분 버킷 시험](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools)의 목표는 2024년 1월 1일 00:00부터 01:00 직전까지 매 구간 한 건씩 확인하는 것이었습니다(UTC). 최신 12개의 시작 시각은 00:05부터 01:00까지였습니다. 마지막 요청으로 범위를 지정하니 00:00부터 00:55까지 나왔습니다.

| job에 보낸 입력 | 00:15 | 00:20 | 한 시간 합계 |
| --- | --- | --- | --- |
| 매 구간 한 건씩 | 1건 | 1건 | 12건 |
| 한 건의 시각을 00:15에서 00:20으로 변경 | 0건 | 2건 | 12건 |

자체 구축 Elasticsearch 9.6.0 Trial에서 두 번 모두 같은 결과가 나왔습니다. 합성 입력을 job에 직접 보냈습니다. 빈 버킷은 입력 시각을 옮긴 결과였고, 이 시험으로 datafeed의 수집 상태는 알 수 없습니다.

인계표에서 00:15 행이 빠졌다면 어떻게 적을까요? 표의 두 번째 사례에서 그 행을 빼도 합계는 12건입니다. 조회 결과에 `event_count: 0`이 있으면 0건으로 적고, 행 자체를 찾지 못했다면 미확인으로 남기세요. `size=12`로 한 번에 볼 수 있는 버킷은 최대 12개입니다. 구간이 더 길면 나눠 조회하고 job ID와 시작 시각별로 빠지거나 중복된 행을 확인하세요.

[두 번째 사례를 새 작업에서 두 번 재현했습니다](https://github.com/Munsik/engineering-notes/tree/ee45ee6eb223811174e7309b184627f8afebb492/labs/editorial-103/bucket-and-source). 같은 한 시간을 최신순으로 조회하면서 [반환할 버킷 수](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)를 12개에서 8개로 줄였습니다. 응답의 `count`는 계속 12였지만 가장 이른 행이 00:20이라 00:15의 0건은 보이지 않았습니다. 12개로 되돌리자 두 번 모두 0건인 행이 다시 보였습니다. 이 비교에는 지원 중단이 예고된 [직접 입력 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-data)를 사용했습니다.

1. [job 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)와 [datafeed 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats)에서 각각 `state`를 확인하세요. 실시간 분석이 예정된 시간에 datafeed가 `stopped`라면 중단 사유를 확인합니다. 과거 분석이 지정한 `end`에 도달했다면 정지는 예상한 결과입니다. `started`일 때 보이는 `running_state.search_interval`은 최근 조회 범위입니다. 이 값만으로 이전 구간의 처리를 확인할 수는 없습니다.
2. datafeed와 같은 시간 필드와 필터로 원본을 조회하세요. 각 구간의 건수를 [확정 버킷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 `timestamp`와 `event_count`에 맞춰 봅니다. job의 `data_counts.latest_record_timestamp`는 가장 최근 입력의 시각입니다. [집계 입력](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)이라면 `summary_count_field_name`이 가리키는 필드에서 각 행이 나타내는 원본 건수를 확인하세요.
3. 주문 서버의 요청 ID와 응답 시간을 원본에서 찾으세요. 당시 job에 전달한 입력을 요청별로 보관했다면 같은 ID의 값과 대조합니다. 지금 조회한 원본과 버킷 건수만 남았다면 해당 요청의 처리 여부는 **미확인**으로 인계하세요.
4. `query_delay`와 조회 주기가 지난 뒤에도 예상한 입력이 비거나 `model_size_stats.memory_status`가 `hard_limit`이면 [장애와 복구](#장애와-복구)에서 재분석 여부를 판단하세요. 원본 요청 기록에서도 해당 서버의 요청이 없었다면 0건이 맞을 수 있습니다. 예정된 요청 자체가 끊겼는지는 서비스 담당자와 확인하세요.
5. 해당 서버의 처리 내역이 맞으면 규칙이 선택한 결과 유형과 필터, 당시 점수와 임계값을 대조하세요. 조건에 맞았다면 규칙 실행의 성공 여부와 연속 일치 횟수를 봅니다. 경보가 열렸다면 커넥터 실행과 수신처 기록을 확인하세요. 인계할 때는 구간, job ID, 마지막 확정 버킷, 점수와 임계값, 실행 시각, 경보 생성과 알림 수신 여부를 적고 근거가 없는 항목은 미확인으로 남깁니다.

처음의 주문 요청을 놓고 두 경우를 가정해 보겠습니다. 00:20 UTC부터 5분 동안 A(100ms)와 B(900ms)를 처리하면 평균은 500ms입니다. 같은 구간에 B 대신 C(100ms)가 들어가면 평균은 100ms입니다. 건수는 둘 다 두 건이지만 평균은 400ms 차이가 납니다. 이 계산으로 실제 job의 anomaly score를 알 수는 없습니다.

[5분 구간을 나눈 검색 시험](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery)에서 합성 문서 B는 첫 구간이 끝나기 1ms 전에 발생했고 다음 구간이 시작할 때 도착했습니다. 각 구간의 시작은 포함하고 끝은 제외했습니다. 발생 시각으로 나누면 A·B와 C, 도착 시각으로 나누면 A와 B·C였습니다. 자체 관리형 Elasticsearch 9.6.0 Basic에서 두 번 모두 같았습니다. 첫 구간의 한 건 차이를 유실로 판단하기 전에 같은 ID를 다음 구간에서 찾아보세요. 이 시험에서는 datafeed를 실행하지 않았습니다.

## Alert를 켜기 전에 검증하기

과거 장애를 놓치지 않으면서 당직자가 감당할 수 있는 알림 양을 정하려면, 학습 초기와 그 이후를 나눠 같은 기준으로 비교하세요.

### 1. 성공 기준을 먼저 적기

사건 목록과 평가 기준을 미리 정해 두면 설정을 바꾼 뒤에도 같은 조건에서 비교할 수 있습니다.

| 기준 | 적을 내용 |
| --- | --- |
| 꼭 잡아야 할 사건 | 과거 장애나 보안 사건 중 이 job이 잡았어야 하는 것. 날짜와 구간까지 |
| 받을 수 있는 알림 양 | 받는 팀이 하루나 일주일에 실제로 확인할 수 있는 건수 |
| 얼마나 빨리 알아야 하는지 | 확정 결과를 기다린다면 [버킷](../02-bucket-span-and-data/#bucket-span)이 끝날 때까지 남은 시간과 수집·조회·규칙 실행 지연을 고려합니다. 임시 결과는 더 이르지만 사라질 수 있습니다. |

### 2. 과거 데이터로 돌려 보기

새 job에서 [datafeed를 시작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)하면 `start`부터 `end` 직전까지 분석합니다. 종료 시 [datafeed가 멈추고 job이 닫힙니다](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs).
`start`는 사건 구간보다 충분히 앞에 둡니다. 이 예에서는 주간 패턴을 여러 번 볼 수 있게 8월 1일부터 평가 시작일인 23일 직전까지 22일을 학습에 씁니다. 이 기간에 학습이 끝난다는 보장은 없습니다([02](../02-bucket-span-and-data/#학습에-필요한-데이터-양)).

```json
POST _ml/anomaly_detectors/<job_id>/_open

POST _ml/datafeeds/datafeed-<job_id>/_start
{ "start": "2026-08-01T00:00:00+09:00", "end": "2026-11-01T00:00:00+09:00" }
```

학습 초반 구간의 결과는 평가에서 뺍니다. 그리고 과거 데이터로 돌린 결과는 실시간 결과와 완전히 같지는 않습니다. 실시간에서는 늦게 들어오는 데이터([02](../02-bucket-span-and-data/#늦게-들어오는-데이터))와 확정 전 결과(interim)가 더해지기 때문입니다.

### 3. 알려진 사건과 맞춰 보기

Single Metric Viewer에서 사건 구간을 드래그하고 설명을 달아 [주석](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)으로 남기세요. Anomaly Explorer의 시간축 아래에도 주석이 나타납니다.

아래 요청은 최초 점수가 높은 순서로 확정 레코드를 최대 20개만 보여 줍니다. 서버별로 분석한 job이라면 해당 분할 필드로 범위를 좁혀 다시 조회하세요. 규칙 실행 시각과 상위 influencer는 실행 기록과 Anomaly Explorer에서 따로 확인합니다.

- 사건 구간에 이상이 나왔는가
- 최초 점수와 현재 점수는 어떻게 다른가? [재정규화](../04-reading-results/#renormalization)로 점수가 바뀔 수 있습니다. 규칙이 평가한 값은 당시 기록으로 확인하세요.
- 사건이 시작된 시각과 실제로 경보가 열린 시각은 얼마나 차이 나는가?
- 장애 조사에서 확인한 서버가 상위 influencer에 있었는가?

```json
GET .ml-anomalies-*/_search
{
  "size": 20,
  "sort": [{ "initial_record_score": "desc" }],
  "_source": ["timestamp", "detector_index", "partition_field_value", "by_field_value",
              "over_field_value", "actual", "typical", "initial_record_score", "record_score"],
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "record" } },
        { "term": { "is_interim": false } },
        { "range": { "timestamp": { "gte": "2026-10-12T21:00:00+09:00", "lt": "2026-10-13T03:00:00+09:00" } } }
      ]
    }
  }
}
```

<span id="4-알림-양-세기"></span>

### 4. 임계값을 넘긴 버킷 수 세기

규칙 생성 화면의 Test로 선택한 기간의 예상 경보 수를 확인합니다. 주별로 기준을 충족한 결과 수를 보려면 결과 index를 직접 집계하세요.
아래는 최초 점수 75 이상인 확정 버킷을 세는 예입니다. Record나 Influencer를 선택했다면 `result_type`과 점수 필드를 바꾸세요. 그러면 같은 버킷의 여러 결과가 각각 집계될 수 있습니다.

```json
GET .ml-anomalies-*/_search
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "bucket" } },
        { "term": { "is_interim": false } },
        { "range": { "initial_anomaly_score": { "gte": 75 } } },
        { "range": { "timestamp": { "gte": "2026-08-23T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } }
      ]
    }
  },
  "aggs": {
    "per_week": { "date_histogram": { "field": "timestamp", "calendar_interval": "week", "time_zone": "Asia/Seoul" } }
  }
}
```

예시의 평가 기간은 서울 시각 8월 23일 0시부터 11월 1일 0시 직전까지입니다. 첫 주와 마지막 주는 일부 날짜만 포함합니다. 이 집계는 최초 점수가 75 이상인 확정 버킷 수입니다. 규칙이 평가한 점수나 실행 간격에 따라 새 경보 수가 달라지므로 실제 경보 수의 상한으로 쓰지 마세요.

### 5. 판단하고 고치기

| 결과 | 먼저 볼 것 |
| --- | --- |
| 사건을 못 잡았다 | function 방향과 split이 맞는지, 사건이 bucket span보다 짧지 않았는지([01](../01-job-design/#판단-기준), [02](../02-bucket-span-and-data/#bucket-span)). [실습](../08-hands-on-lab/)의 `low_request_rate`처럼, 줄어드는 쪽만 보는 `low_count`는 요청이 크게 튄 구간을 표시하지 않습니다. |
| 사건은 잡았지만 알림이 너무 많다 | [잡음의 원인](../05-noise-and-exceptions/#noise-유형별-대응)을 구분한 뒤 Severity와 Alert delay를 조정합니다. |
| 사건은 잡았지만 점수가 낮다 | 같은 시각의 다른 job 점수도 확인합니다. 여러 job을 묶어 볼 때는 개별 기준과 비교해 놓치는 사건이 있는지 확인하세요([묶어 보기](#job을-나눴을-때-묶어-보기)). |
| 학습 초반에만 오탐이 몰린다 | 초기 입력의 공백과 구성 변경을 확인하고 학습 후에도 오탐이 이어지는지 봅니다. |

detector나 bucket span을 바꿀 때는 job을 복제하고 같은 기간을 다시 분석하세요. 기존 결과와 비교하려면 [모델 복구와 재실행](../05-noise-and-exceptions/#모델-복구와-재실행) 전에 보존할 범위를 정합니다.

기존 job의 [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)은 닫힌 job의 모델 상태와 결과를 모두 지웁니다. 이력을 보존하려면 복사본에서 검증하세요. 검증이 끝나면 대상 job을 열고 datafeed를 `end` 없이 시작한 뒤 아래 규칙을 설정합니다.

## Alert 설계

Kibana의 Stack Management → Rules에서 [두 가지 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)을 함께 설정하세요. **Anomaly detection**은 이상 탐지 결과를, **Anomaly detection jobs health**는 분석을 방해하는 문제를 감시합니다.
경보를 조사하고 조치를 결정하는 과정은 [09장 Alert에서 Workflow로](../09-manufacturing-aiops/#alert에서-workflow로-ai-분석과-사람의-판단)를 참고하세요.

### Anomaly detection rule

| 항목 | 권장 |
| --- | --- |
| Result type | 전체 요약은 Bucket, 조사할 대상과 단서는 Record나 Influencer로 확인합니다. |
| Anomaly filter(KQL) | Stack 9.3 이상과 Serverless에서 Record와 Influencer에만 적용됩니다. Record의 특정 partition만 보려면 `partition_field_value: "404"`처럼 입력합니다. |
| Severity | 기본값은 75입니다. 학습 이후의 경보 건수를 보면서 조정하세요. |
| Check interval | Alert delay를 쓴다면 bucket span과 같은 간격부터 [시험](#96에서-바뀐-결과-평가-방식)합니다. |
| Lookback interval | 기본값은 bucket span과 datafeed query delay로 계산됩니다. 기본값보다 줄이면 이상을 놓칠 수 있습니다. |
| Number of latest buckets | 일치한 결과에서 최고 점수를 찾을 때 최근 몇 개의 버킷을 볼지 지정합니다. |
| Alert delay | 규칙의 실행 결과가 연속 N회 일치해야 경보를 엽니다. 한 번에 여러 버킷이 일치해도 한 번으로 셉니다. |
| Flapping Detection | 경보 상태가 자주 바뀔 때 반복되는 알림을 줄입니다. |
| Include interim results | `frequency`가 bucket span보다 짧으면 마지막 버킷의 임시 결과가 먼저 나오고 이후 확정 결과로 바뀝니다. 빠른 통지가 필요하면 켜고 확정 결과만 받으려면 끄세요. |
| 메시지 변수 | `context.topInfluencers`, `context.topRecords`, `context.anomalyExplorerUrl`을 넣어 두면 받는 사람이 바로 조사를 시작할 수 있습니다. |

과거 분석이 지정한 종료 시각에 도달하면 datafeed가 멈출 수 있습니다. 실시간 감시 중에 멈췄다면 중단 사유부터 조사하세요.

<span id="96에서-바뀐-결과-평가-방식"></span>

### 9.6.0에서 확인한 결과 평가 방식

[Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)부터 이상 탐지 규칙은 결과에 `event.ingested`가 있으면 이 필드를 조회에 사용합니다. [규칙의 고급 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에 따르면 `timestamp`는 이상이 발생한 버킷의 시작 시각이고 `event.ingested`는 결과가 색인된 시각입니다. 후자가 있으면 지난 실행 이후 색인된 결과를 평가합니다. 이 필드가 없는 예전 결과에는 lookback interval을 적용합니다.

[실험 A](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local)에서 5분 버킷을 쓰는 작업에 합성 표본 780건을 넣고 급증 표본 15건을 추가했습니다. 네 규칙 모두 조회 범위를 6시간으로 설정하고 임시 결과는 제외했습니다. [1회](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/run1)와 [2회](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/run2)의 버킷 기록과 규칙 실행 이력을 대조했습니다. 먼저 1분마다 기준 50점으로 확인한 rule1과 rule2를 보세요.

- rule1은 Kibana가 작업을 인식하기 전에 두 회차에서 각각 9번 실패했습니다. 두 규칙 모두 처음 성공한 실행에서 과거 이상으로 경보가 열렸고 다음 실행에서 복구 상태로 바뀌었습니다.
- 두 번째 급증(spike2)의 임시 점수는 35.0점에서 55.9점으로 올랐습니다. 첫 임시 결과부터 확정 직전까지 약 4분 동안 두 규칙은 각각 네 번 실행됐고 새 경보는 없었습니다.
- spike2의 확정 결과가 기록된 뒤 rule1의 첫 새 경보는 1회차에 13.746초, 2회차에 14.239초 뒤에 열렸습니다. 확정 버킷의 `event.ingested`와 이벤트 로그의 `new-instance` 시각을 비교했습니다.
- 재정규화로 점수가 바뀐 확정 버킷은 회차별로 8개와 9개였습니다. 저장한 관측에서 이 버킷들의 `event.ingested`는 바뀌지 않았습니다. 임시 결과가 다시 기록될 때는 이 시각이 바뀌기도 했습니다.

[검산 요약](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/summary.json)은 새 경보가 있는 규칙 실행의 `execute` 시각을 사용해 rule1의 시간을 13.8초와 14.2초로 표시합니다. 새 경보 자체의 시각과 실행 기록의 시각은 조금 다릅니다. 어느 쪽도 수신처에 도착한 시각은 아닙니다.

`recovered`는 해당 경보의 상태입니다. 서비스가 복구됐는지는 장애가 발생한 경로에서 요청이 다시 성공했는지 확인하세요.

같은 작업에서 rule3과 rule4는 25점 이상인 결과에 연속 두 번 일치해야 경보를 열도록 했습니다. 세 번째 급증(spike3)의 두 결과가 기록된 전후를 비교했습니다.

| 규칙 | 실행 간격 | 두 회차의 새 경보 | 새 경보 뒤 다음 실행 |
| --- | --- | --- | --- |
| rule3 | 1분 | 없음 | 해당 없음 |
| rule4 | 5분 | 각 1건 | 1회차 `recovered`, 2회차 `active` |

2회차에서 rule4가 새 경보를 연 뒤 다음 실행 전까지 35.7점짜리 확정 결과가 하나 더 기록됐습니다. 1회차의 같은 구간에는 25점 이상인 새 결과가 없었습니다. 버킷 길이와 실행 간격이 같더라도 결과가 기록된 시각과 실행 순서를 대조하세요.

[이전 Hosted 9.6.0 요약](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json)에는 1분 규칙이 다른 구간에서 경보를 연 사례가 있습니다. 로컬 두 회차에서는 같은 현상을 확인하지 못했습니다. 과거 규칙 실행 로그 원본이 없고 입력 시각도 달라 실행 간격만으로 경보 여부를 예측할 수 없습니다.

실습에서 Elasticsearch API로 만든 job이 Kibana에 동기화되기 전에는 규칙이 `No known job with id`로 실패했습니다. [11장](../11-many-jobs/)을 따라 해당 Space에서 job이 보이는지 확인하세요.

### Anomaly detection jobs health rule

| 점검 | 알려 주는 상황 |
| --- | --- |
| Datafeed is not started | job은 열려 있는데 datafeed가 시작되지 않았을 때 |
| Model memory limit reached | 메모리 상태가 `soft_limit`(한도의 60% 초과)나 `hard_limit`(한도 초과)이 됐을 때. 분류 작업은 `soft_limit`부터 새 범주 예시를 저장하지 않습니다. |
| Data delay has occurred | 지정한 기간에 누락된 문서가 기준에 도달했을 때. [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana)부터 문서 수 또는 비율을 기준으로 선택할 수 있습니다. |
| Errors in job messages | job 메시지에 에러가 찍혔을 때. rule을 만든 뒤에 생긴 에러만 봅니다. |

job 그룹이나 `*`로 대상을 정하면 이후에 추가한 job도 다음 점검부터 포함됩니다. 다만 job이 닫혀 있으면 Datafeed is not started 조건에 해당하지 않습니다. 예정된 실시간 job이 실제로 열려 있는지도 확인하세요.

## Job을 나눴을 때 묶어 보기

[전체 버킷 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)로 여러 job의 점수를 함께 조회합니다.
기본 집계 구간은 대상 job 중 가장 긴 버킷 길이입니다. 이 구간에서 job별 최고 점수 중 상위 `top_n`개를 평균한 값이 `overall_score`입니다. `bucket_span`을 더 길게 지정하면 그 안의 기본 구간별 `overall_score` 중 최댓값이 반환됩니다. 긴 구간 전체에서 job별 최고점을 다시 모아 평균하면 서로 다른 시각의 급증이 섞일 수 있습니다.

`top_n`이 1이면 최댓값입니다. job 수와 같으면 모든 job의 점수를 평균합니다. 예를 들어 90점과 10점의 평균은 50점입니다. 평균이 50점 이상이어도 각 job이 모두 50점 이상이라는 뜻은 아닙니다.
[실습](../08-hands-on-lab/#lab-3-결과-조회와-비교)의 같은 작업 세 개에 같은 시간 범위를 지정하고 `top_n`만 1, 2, 3으로 바꿔 보세요. 각 응답에서 `overall_score`가 50 이상인 구간의 시작 시각과 개별 점수를 기록하세요. 작업마다 기준을 넘었는지는 이 내역으로 판단하세요.

```json
GET _ml/anomaly_detectors/web-jobs/results/overall_buckets
{ "top_n": 2, "overall_score": 50, "exclude_interim": true }
```

job에는 `groups`를 붙여 두세요. calendar 연결, health rule 대상, overall buckets 조회를 group 단위로 할 수 있습니다.

job과 detector의 `description`에는 무엇을 왜 감시하는지 적어 두세요.

## Datafeed 운영

| 설정 | 내용 |
| --- | --- |
| `query_delay` | 기본값은 60~120초 사이에서 무작위로 정합니다. 대기 시간을 늘리면 늦게 도착하는 문서를 더 읽을 수 있지만 분석 결과도 늦어집니다. |
| `frequency` | 실시간으로 조회하는 주기. 기본은 bucket span(짧을 때)이나 그 일부입니다. aggregation을 쓰면 interval로 나누어떨어져야 합니다. |
| `delayed_data_check_config` | 실시간 datafeed에서 늦게 도착한 문서를 찾습니다. 기본 `check_window`는 2시간과 bucket span 8배 중 큰 값입니다. |
| `max_empty_searches` | 초기 학습을 포함해 데이터를 한 번도 못 본 실시간 datafeed는 지정한 횟수만큼 빈 조회가 이어지면 멈추고 job도 닫힙니다. 기본은 미설정입니다. |
| `chunking_config` | 긴 구간을 나눠 조회합니다. [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 집계가 없으면 `auto`, 집계가 있으면 `manual`과 `time_span`을 권장합니다. |
| `runtime_mappings` | datafeed 안에서만 쓰는 계산 field. influencer용 field를 만들 때 편합니다. |
| 권한 | 보안 기능을 켜면 [미리보기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-preview-datafeed)는 호출자의 자격 증명을, 실제 실행은 마지막으로 만들거나 수정한 사용자의 역할을 사용합니다. 별도 인증 헤더를 지정했다면 그 자격 증명을 확인하세요. 미리보기 성공만으로 실행 권한을 판단하지 마세요. |

[지연 데이터 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)는 최근 확정 버킷과 지금 다시 조회한 문서 수의 차이를 알려 줍니다. 지연 주석이 있어도 해당 문서가 과거 분석에 반영됐는지는 별도로 확인하세요. 집계에서 데이터를 걸러 내거나 집계 없이 `summary_count_field_name`을 설정하면 검사 결과를 신뢰하기 어렵습니다. 집계 입력에서 이 검사를 쓰려면 `summary_count_field_name`을 `doc_count`로 지정하세요. 다른 필드명을 지정했다면 지연 데이터 검사를 꺼야 합니다.

## 설정을 바꾸는 순서

아래는 [job의 메모리 한도](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)를 바꾸는 예입니다. `2gb`는 예시 값입니다. 배정할 노드의 여유 메모리와 클러스터 상한을 먼저 확인하세요. `_preview`에서는 입력 형식을 확인하고, 재개 후 job 통계와 첫 확정 버킷으로 실제 처리 여부를 확인합니다.

[05의 custom rule](../05-noise-and-exceptions/#custom-rule)이나 필터 목록, 캘린더 이벤트를 변경했다면 적용 대상과 시각을 남기세요. [10의 변경 기록](../10-operating-loop/#변경-반영-시점)만으로는 최초 적용 구간을 알 수 없습니다. 변경 전후의 확정 레코드를 따로 확인하세요.

```json
POST _ml/datafeeds/datafeed-<job_id>/_stop
POST _ml/anomaly_detectors/<job_id>/_close

POST _ml/anomaly_detectors/<job_id>/_update
{ "analysis_limits": { "model_memory_limit": "2gb" } }

POST _ml/datafeeds/datafeed-<job_id>/_preview

POST _ml/anomaly_detectors/<job_id>/_open
POST _ml/datafeeds/datafeed-<job_id>/_start
```

## 장애와 복구

`memory_status`가 `hard_limit`이면 일부 입력을 처리하지 못한 상태입니다. [메모리와 규모](../03-memory-and-scale/#메모리-상태-읽기)에서 한도와 cardinality를 점검하세요. datafeed가 멈춘 이유와 원본 지연은 별도로 확인합니다.

job이 `failed` 상태라면 job ID, 노드, 실패 시각과 메시지를 기록하세요. [장애 대응 절차](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)에 따라 datafeed를 강제로 중지하고 job을 강제로 닫은 뒤 job을 열고 datafeed를 시작합니다. [강제 종료](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-close-job)는 버퍼 처리와 모델 스냅샷 저장을 건너뜁니다. 정기 변경 때는 위의 일반 종료 절차를 쓰세요.
실패가 반복되면 재시도를 멈추고 해당 노드 로그에서 job ID가 포함된 예외를 찾으세요.

중단 중에 색인된 문서를 찾았다면 job이 사용하는 시간 필드를 확인하세요. 중지된 datafeed의 [시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)에서 `start`를 마지막으로 처리한 레코드의 시각보다 앞당겨도 그 레코드의 시각에서 1ms 뒤부터 조회합니다.

예를 들어 마지막 레코드의 시각이 00:20:00.000 UTC이고 `start`를 00:15 UTC로 지정했다면 조회는 00:20:00.001 UTC부터 시작합니다. 중단 중에 도착한 세 문서를 이 기준으로 나눠 보겠습니다.

| 문서의 시간 필드(UTC) | 재개 시 조회 범위 |
| --- | --- |
| 00:19:59.999 | 시작 전이므로 제외 |
| 00:20:00.000 | 마지막 레코드와 같은 밀리초이므로 다른 요청 ID여도 제외 |
| 00:20:00.001 | 시작 시각에 해당하므로 조회 대상 |

마지막 문서도 필터를 통과하고 조회 시점에 검색할 수 있어야 합니다. 표는 API 문서에 따라 시각을 계산한 예입니다. 실제 처리 여부는 재개 후 따로 확인하세요.

[자체 관리형 Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/c5ffa1047b3c7a591ffa37d64ce4c331b3eeceb2/labs/editorial-103/identity-and-restart) 5분 단위로 건수를 세는 job을 두 번 새로 만들었습니다. 첫 입력 시각을 T라고 하겠습니다. 한 건을 처리하고 멈춘 뒤 T보다 1ms 이른 문서, T와 같은 문서, 1ms와 2ms 늦은 문서를 하나씩 추가했습니다. 시작을 T보다 1ms 앞에 두고 종료를 T보다 2ms 뒤로 지정했습니다. 종료 시각은 포함하지 않습니다. 두 번 모두 처리 건수는 누적 1건에서 2건으로 늘었고 마지막 입력 시각은 T보다 1ms 늦었습니다. 이 통계만으로 개별 요청 ID를 확인할 수는 없습니다.

조회에서 빠진 문서가 장애 판단을 바꿀 수 있다면 원본을 보존하고 별도 job에서 사건 전 학습 구간부터 다시 분석하세요. 원래 job과 비교한 뒤 두 결과를 구분해서 인계합니다. [모델 스냅샷 복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)도 기본값으로는 그 구간의 입력을 다시 받지 않습니다. `delete_intervening_results: true`로 복원하면 스냅샷 이후의 결과를 지워 재입력이 가능합니다. 기존 결과를 지우기 전에 [복원 범위](../05-noise-and-exceptions/#모델-복구와-재실행)를 확인하세요.

운영 중에도 탐지 품질은 [Alert를 켜기 전에 검증하기](#alert를-켜기-전에-검증하기)와 같은 방식으로 다시 점검합니다. 새로 생긴 장애를 사건 목록에 더해 가면 됩니다.

## 알아 둘 제약사항

[이상 탐지 제약사항](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)과 [job 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 사용하는 함수와 입력 조건을 확인하세요.

| 구분 | 내용 |
| --- | --- |
| split field 이름 | `by`, `count`, `over`라는 이름의 field는 `by_field_name`이나 `over_field_name`에 쓸 수 없습니다. |
| 배열 field | 분석할 때 쉼표로 이은 문자열 하나로 바뀝니다. 정렬과 중복 제거는 aggregatable field에만 적용되고, `_source`에서 읽는 non-aggregatable 배열은 그대로 이어 붙입니다. 큰 배열은 자원을 많이 쓰니 datafeed query로 걸러 내세요. |
| 시간 field | runtime field면 성능이 크게 떨어집니다. 색인된 field를 쓰세요. |
| forecast | 열린 job마다 동시에 3개까지 실행합니다. 닫힌 job에 요청하면 오류가 납니다. 공식 API는 `over_field_name`을 쓰는 작업의 예측을 지원하지 않습니다. `lat_long`, `rare`, `freq_rare`, `time_of_day`, `time_of_week`도 forecast를 만들 수 없습니다. population detector가 섞인 job은 [01장](../01-job-design/#판단-기준) 참고. |
| Kibana 차트 | `freq_rare`, `time_of_day`, `time_of_week`는 Single Metric Viewer와 Anomaly Explorer에 차트가 안 나와서 목록과 표로 봅니다. `lat_long`은 차트 대신 Anomaly Explorer에 지도가 나옵니다. `info_content` 계열과 `varp` 계열은 model plot을 켜야 차트가 나옵니다. |
| frozen tier, rollup | frozen tier 데이터로는 Kibana wizard에서 job을 만들 수 없어 API를 써야 합니다. rollup index와 rollup index를 포함한 data view는 Kibana의 job과 datafeed에 쓸 수 없습니다. |
| categorization | 기본 tokenizer(`ml_standard`)와 사전은 영어 로그를 기준으로 만들어졌습니다. 한국어 로그라면 `categorization_analyzer`를 따로 정의하고 결과를 확인해 보세요. |
| `multivariate_by_fields` | API 문서에 내부용으로 적혀 있어 쓰지 않습니다. |

## 도입 단계별 확인 항목

| 단계 | 확인할 것 |
| --- | --- |
| 1. 데이터 | 시간 field가 색인돼 있는지, ingest 지연 분포, split field cardinality, 학습에 쓸 기간, datafeed에서 뺄 데이터 |
| 2. Job 설계 | job과 detector를 나누는 기준([01](../01-job-design/#판단-기준)), function과 split, bucket span, influencer, estimate API로 메모리 가늠 |
| 3. 학습 | 최소 데이터 양, 주기성이 있으면 3주를 넘는 이력부터 시험, 학습 중에는 alert 끄기 |
| 4. 결과 검토 | [과거 데이터로 검증](#alert를-켜기-전에-검증하기)할 때 알려진 사건과 대조하고, 임계값을 넘은 이상 건수, 최대 메모리 사용량과 잡음 유형을 확인 |
| 5. 튜닝 | datafeed query, filter list, custom rule, calendar, 방향을 정한 function, `exclude_frequent` 적용 후 다시 평가. detector를 바꿔야 하면 clone |
| 6. Alert | severity, Alert delay, check interval, job health rule을 함께 설정 |
| 7. 운영 | 메모리 상태 점검, 결과와 snapshot retention, 이벤트와 DST calendar 갱신, 설정 변경 이력 관리 |

<span id="한-번의-급증이-연속-조건을-통과할까"></span>

## 한 번의 급증과 연속 조건

[실험 B](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local)에서는 회차마다 같은 24시간 분량의 합성 입력 1,440건을 작업 두 개에 보냈습니다. 응답 시간이 15분간 900ms로 치솟았습니다. 두 작업 모두 5분 버킷에 `high_mean`을 사용했습니다. 각 작업에 실행 간격 1분, 조회 범위 6시간, 확정 버킷 점수 25 이상인 규칙 두 개를 등록했습니다. 필요한 연속 일치 횟수만 1회와 2회로 달리했습니다.

두 회차 모두 작업마다 확정 버킷 세 개가 54.0점, 33.8점, 33.8점으로 기준을 넘었습니다. 규칙마다 첫 결과가 기록된 뒤 세 번씩 성공적으로 실행됐습니다. 표의 시간은 작업별로 이 세 결과 중 첫 `event.ingested`부터 해당 규칙의 첫 `new-instance`까지입니다.

| 작업 | 연속 1회 조건, 1회차 | 연속 1회 조건, 2회차 | 연속 2회 조건, 두 회차 |
| --- | --- | --- | --- |
| `timed-1` | 42.015초 뒤 | 40.988초 뒤 | 새 경보 없음 |
| `timed-2` | 45.029초 뒤 | 45.036초 뒤 | 새 경보 없음 |

실행 성공과 조건 일치는 다릅니다. 기록에는 매 실행에서 읽은 버킷 목록이 없습니다. 첫 이상부터 대응해야 한다면 1회 조건으로 경보량을 먼저 시험하세요. 과거 입력을 한꺼번에 분석했으므로 실제 장애부터 알림 수신까지의 시간은 알 수 없습니다.

[실행기](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/run.py)는 Bulk 요청 본문과 항목별 응답을 저장하지 않았습니다. 실험 B의 입력 표본, 버킷과 실행 기록은 별도 파일에 있습니다.

아래는 이전에 한 클러스터에서 실행한 별도 사례입니다. 각 작업의 첫 `event.ingested`부터 1회 일치 규칙이 경보를 열기까지 `timed-1`은 41.23초, `timed-2`는 47.26초가 걸렸습니다. 한 클러스터의 작업 두 개이므로 위 두 환경의 결과와 합치지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [당시 코드](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay/results/timing.json)

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**빈 결과만으로는 정상이라고 보고할 수 없습니다. 장애 구간의 입력 처리를 확인할 때까지 정상 판정을 보류하세요.**

datafeed가 다시 실행 중이어도 당직자는 먼저 구간별 원본 건수와 확정 버킷의 처리 건수를 대조하세요. 실습에서는 한 시간 합계가 두 작업 모두 12건이었지만 한쪽은 00:15에 0건, 00:20에 2건이었습니다. 건수가 맞아도 당시 입력에서 900ms 요청의 ID와 응답 시간을 확인하세요.

처리 증거가 없으면 그 구간은 미확인으로 인계하세요. 누락이 장애 판단을 바꿀 수 있으면 별도 작업으로 다시 분석하세요.

처리가 확인되고 해당 점수가 기준을 충족했다면 규칙이 몇 번 연속으로 일치했는지 확인하세요. 경보가 열렸다면 수신처 기록까지 대조하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 경보를 켜기 전 | 성공 기준을 정하고 과거 장애를 탐지했는지와 알림이 얼마나 올지 확인 |
| 경보 규칙 | Anomaly detection과 Anomaly detection jobs health를 함께 설정 |
| job을 나눴을 때 | overall buckets API와 `top_n`으로 묶어 봄. job에는 `groups` |
| 설정 변경 순서 | 메모리 한도 변경 전 일반 종료, 재개 후 job 통계와 확정 버킷 확인 |
| 장애 | `failed` 상태에서 강제 중지·종료 후 재개하고, 중단된 구간의 처리 여부를 별도 확인 |
| 과거 입력 재분석 | 기존 결과를 보존하려면 별도 job 사용. 복원이나 초기화 전에는 삭제할 범위를 확인 |
| 운영 중 품질 | 같은 검증 방법으로 새 장애를 사건 목록에 더해 다시 점검 |

## 참고 문서

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
