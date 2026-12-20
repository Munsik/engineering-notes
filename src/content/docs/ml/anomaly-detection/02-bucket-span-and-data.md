---
title: "Elasticsearch 이상 탐지에서 bucket span과 datafeed 지연 정하기"
description: "잡으려는 이상이 지속되는 시간과 bucket마다 쌓이는 이벤트 수를 함께 봅니다. 늦게 도착하는 데이터는 실제 지연 분포를 재서 datafeed 설정에 반영합니다."
related:
  - ml/anomaly-detection/01-job-design
  - data/07-time-series
  - ml/anomaly-detection/06-operations
sidebar:
  label: 02. Bucket span과 데이터 준비
  order: 2
---

오류가 몇 분간 몰린 뒤 사라지고 일부 로그는 뒤늦게 도착합니다. 분석 시간 구간(bucket span)을 줄이면 그 짧은 장애를 더 잘 찾을까요? 구간을 나누는 폭과 데이터가 도착할 때까지 기다리는 시간을 따로 시험해야 합니다.

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 제공 job의 bucket span은 GitHub elastic/kibana main 브랜치의 설정을 봤습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 데이터피드가 읽을 권한과 이상 탐지 작업을 실행할 구독을 따로 확인하세요. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## Bucket span

확정 결과를 기다릴 때는 이벤트가 bucket의 어디에 들어왔는지, datafeed 지연과 rule 주기가 얼마인지도 봅니다. interim 결과를 포함하면 확정 전에 알림을 받을 수 있습니다.
API 기본값은 `5m`이고 보통 5분에서 1시간 사이를 씁니다. 주기 패턴이 대개 하루 단위라서, 한 시간이나 하루를 깔끔하게 나누는 값이 가장 잘 맞는다고 공식 문서는 설명합니다([Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)).
어느 정도 해상도로 보고 싶은지, 데이터가 얼마나 자주 들어오는지, 이상이 보통 얼마나 이어지는지, alert가 얼마나 빨리 필요한지를 같이 놓고 정합니다.

Elastic이 제공하는 job들은 용도에 따라 bucket span을 꽤 다르게 잡습니다.

| 용도 | bucket span | 제공 job |
| --- | --- | --- |
| 호스트 인증 시도 급증 | 5m | `suspicious_login_activity_ea` |
| CPU iowait, 수집 중단 | 10m | `high_mean_cpu_iowait_ecs`, `metricbeat_outages_ecs` |
| 웹 응답코드, APM 지표, 로그 건수 | 15m | `status_code_rate_ecs`, `apm_tx_metrics`, `log-entry-rate` |
| 호스트별 드문 process | 45m | `v3_rare_process_by_host_linux_ea` |
| URL 스캐닝 IP(population) | 1h | `source_ip_url_count_ecs`, `url_scanning` |

rare 계열 function은 bucket 안에 한 번이라도 나타났는지를 봅니다. bucket이 길면 웬만한 값은 한 번쯤 나타나기 때문에 덜 드물어 보입니다.
그래서 공식 문서도 rare는 1시간보다 짧게, 보통 분 단위로 잡으라고 합니다.

bucket span이 길면 짧은 spike가 평균에 묻힐 수 있습니다. 몇 분짜리 이상을 잡아야 한다면 bucket span부터 줄여야 합니다.
다만 짧을수록, 그리고 cardinality가 높을수록 자원을 많이 씁니다.

aggregation datafeed를 쓴다면 bucket span이 date histogram의 interval로 나누어떨어져야 합니다.

<span id="15분-급증을-한-시간으로-묶으면-사라질까"></span>

### 한 시간 구간에서 본 15분 급증

ECH 9.6.0에서 14일 동안 5분마다 지연을 50~60ms로 만들고 한 시간의 첫 세 값만 200, 207, 203ms로 올렸습니다. `high_mean` job을 조건마다 두 번 새로 만들었습니다.

| bucket span | 첫 bucket의 평균 지연 | 해당 시간의 확정 record 수 | 최고 record_score |
| --- | ---: | ---: | ---: |
| 5분 | 200ms | 12 | 94.89 |
| 15분 | 203.33ms | 4 | 94.89 |
| 1시간 | 92.08ms | 1 | 92.49 |

세 지표 모두 회차 간 차이는 0이었습니다. 1시간 평균은 12개 값의 합을 12로 나눕니다. 평균은 크게 낮아졌지만 **이상 점수는 여전히 90을 넘었습니다.** 평소 변동이 작은 데이터이고 급증이 bucket 경계에 맞았습니다. 짧은 이상을 놓친다면 실제 지속 시간, 시작 시각, 평시 변동 폭을 바꿔 다시 보세요. 과거 데이터를 재생해 얻은 점수라 실시간 알림 지연은 알 수 없습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

## 학습에 필요한 데이터 양

| function 종류 | 최소 데이터 |
| --- | --- |
| `mean`, `min`, `max`, `median` 같은 sampled metric | 비어 있지 않은 bucket 8개 또는 2시간 중 큰 쪽 |
| 그 외 non-zero, non-null 값과 count 기반 값 | 비어 있지 않은 bucket 4개 또는 2시간 중 큰 쪽 |
| `count`, `sum` (빈 bucket도 의미가 있는 function) | bucket 8개 또는 2시간 |
| `rare` | 보통 bucket 20개 정도. population이면 더 빨리 될 수 있음 |

이건 결과가 나오기 시작하는 최소 조건일 뿐입니다.
공식 문서가 말하는 경험칙은 주기성이 있는 데이터라면 3주 이상, 없다면 bucket 수백 개입니다. 주간 패턴을 배우려면 적어도 3주는 지나야 한다는 얘기입니다.
forecast까지 쓸 생각이라면 예측하려는 기간만큼의 과거 데이터도 있어야 합니다.

학습 초반의 결과는 믿기 어렵습니다. alert는 학습 기간이 충분히 지난 뒤, [과거 데이터로 검증](../06-operations/#alert를-켜기-전에-검증하기)을 마치고 켜세요.

## Datafeed에서 미리 걸러 내기

분석할 필요가 없는 데이터는 datafeed query에서 빼는 게 가장 깔끔합니다.
모델에 아예 들어가지 않으니 메모리도 아끼고 noise도 안 생깁니다.

Elastic Security의 인증 job이 이렇게 합니다. query에서 Elastic Agent나 Beats 같은 수집기 자신의 process는 `must_not`으로 빼고, 성공한 인증 이벤트만 `filter`로 고릅니다.
조건은 `match`보다 `term` filter처럼 단순하고 빠른 것으로 씁니다.

대략 아래와 같은 형태입니다. 값은 설명하려고 넣은 것이고, 실제 제공 job의 조건과는 다릅니다.

```json
"query": {
  "bool": {
    "filter": [ { "term": { "event.outcome": "success" } } ],
    "must_not": [ { "terms": { "process.name": ["elastic-agent", "metricbeat", "filebeat"] } } ]
  }
}
```

비율(0~1) 값을 정수 %로 바꾸는 것처럼 계산이 필요한 field는 datafeed의 `runtime_mappings`로 만들 수 있습니다. 원본 index를 건드리지 않아도 됩니다. [09장 사용률 변환](../09-manufacturing-aiops/#사용률-변환)이 이렇게 해서 custom rule 임계값을 읽기 쉽게 만듭니다.

## 늦게 들어오는 데이터

datafeed가 이미 지나간 시간대에 뒤늦게 색인된 문서는 분석되지 않습니다.

`query_delay`를 늘리면 늦게 색인되는 데이터를 기다렸다가 읽습니다. 기본값은 60~120초 사이의 임의 값인데, 같은 node의 여러 job이 한꺼번에 조회하지 않도록 일부러 흩어 놓은 것입니다.

ingest 지연이 일정하게 반복되면 `low_count` 같은 function에서 오탐이 생길 수 있습니다. 데이터가 덜 들어온 bucket을 "건수가 줄었다"고 보기 때문입니다.

delayed data check는 기본적으로 2시간과 bucket span 8배 중 더 긴 범위를 다시 훑어봅니다. 빠진 문서가 있으면 annotation을 남기고 `Datafeed missed XXXX documents due to ingest latency`라는 메시지를 기록합니다.
이 메시지가 보이면 이벤트 시각과 수집 시각의 차이를 먼저 재세요. 늦게 들어온 문서가 있다면 `query_delay`를 늘린 뒤 누락과 탐지 지연을 함께 비교하세요. 시계가 어긋났거나 특정 pipeline에서만 지연된다면 그 원인부터 확인합니다.

:::tip
`query_delay`는 실제 ingest 지연의 상위 백분위(예: P95)에 여유를 조금 더한 값으로 잡으면 무난하다고 봅니다. 지연 분포는 문서의 시간 field와 `event.ingested`의 차이로 볼 수 있습니다.
:::

## Sparse 데이터와 aggregation 입력

`count`와 `sum`은 빈 bucket의 영향을 크게 받습니다. 데이터가 없는 구간도 "0건"이라는 의미가 있는 값으로 학습하기 때문입니다. 데이터가 원래 띄엄띄엄 들어와서 빈 구간이 중요하지 않다면 `non_zero_count`, `non_null_sum`을 씁니다. 다만 이 둘은 population 분석을 지원하지 않습니다.

기본 function은 높아지는 쪽과 낮아지는 쪽을 모두 봅니다. 한쪽만 궁금하다면 `high_count`, `low_count`, `high_mean`처럼 방향을 정한 function을 쓰세요. 원하지 않는 방향의 결과가 아예 나오지 않습니다.

aggregation datafeed를 쓰면 data node가 데이터를 먼저 요약해서 넘기기 때문에 ML node의 부담이 줄어듭니다. 대신 지켜야 할 조건이 있습니다.

- `date_histogram` 또는 `composite` aggregation이 있어야 하고, 그 안에 시간 field의 `max` aggregation이 들어가야 합니다.
- `time_zone`은 UTC여야 합니다.
- aggregation 이름과 field 이름을 맞추고, job에 `summary_count_field_name`을 설정합니다.
- interval은 metric과 sum 계열이면 bucket span의 1/10, count와 rare면 bucket span과 같게 두는 것이 권장값입니다.
- field cardinality가 1,000을 넘으면 `composite` aggregation을 씁니다.
- [Datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)에서 집계가 없으면 `chunking_config.mode`를 `auto`로 권장합니다. 집계가 있으면 `manual`로 두고 `time_span`을 바꿔 가며 한 번의 검색이 다루는 기간을 조정하세요. `off`는 기간을 나누지 않습니다. 기존 작업은 저장된 설정부터 확인하세요.

APM metric index를 `composite` aggregation으로 읽는 실제 예는 [09장 A2 핵심 MES 트랜잭션](../09-manufacturing-aiops/#a2-핵심-mes-트랜잭션-mes-apm-key-tx)에 있습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**찾으려는 이상이 지속되는 시간에 맞춰 bucket span을 시험하세요.**

구간이 짧아도 이벤트가 늦게 도착하면 빈 구간이 생깁니다. 실제 도착 지연과 구간별 건수를 확인하고 늦은 데이터가 원인이면 datafeed 지연 설정부터 조정하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| bucket span | 분석 시간 단위. 보통 5분에서 1시간, 한 시간이나 하루를 깔끔하게 나누는 값. rare는 짧게, 짧은 spike를 잡으려면 줄임 |
| 학습 기간 | 주기성이 있으면 3주 이상. 그전에는 alert를 켜지 않음 |
| 분석할 필요 없는 데이터 | datafeed query에서 `term` filter로 뺌 |
| 늦게 들어오는 데이터 | `query_delay`를 실제 ingest 지연의 상위 백분위에 여유를 더한 값으로 |
| 방향 | 한쪽만 궁금하면 `high_`, `low_` function |
| aggregation datafeed | `summary_count_field_name`, UTC, 권장 interval을 지킴. cardinality가 1,000을 넘으면 `composite` |

## 참고 문서

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
