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
Elasticsearch와 Kibana 9.x 기준입니다. 2026년 12월 20일에 [Kibana 9.5.5와 9.6.0의 작업 정의](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)와 데이터 피드 설정을 다시 확인했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 데이터피드가 읽을 권한과 이상 탐지 작업을 실행할 구독을 따로 확인하세요. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## Bucket span

확정 결과를 기다릴 때는 이벤트가 bucket의 어디에 들어왔는지, datafeed 지연과 rule 주기가 얼마인지도 봅니다. interim 결과를 포함하면 확정 전에 알림을 받을 수 있습니다.
[작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 기본값은 `5m`입니다. 보통 5분에서 1시간 사이를 쓰고, 하루를 나눴을 때 구간이 남지 않는 값을 선택합니다. 하루보다 길면 하루의 정수배를 사용합니다.
어느 정도 해상도로 보고 싶은지, 데이터가 얼마나 자주 들어오는지, 이상이 보통 얼마나 이어지는지, alert가 얼마나 빨리 필요한지를 같이 놓고 정합니다.

같은 종류의 이상을 찾아도 분석 구간은 달라집니다. 아래는 두 버전의 [호스트별 드문 프로세스 작업](../07-scenarios/)을 비교한 결과입니다.

| 용도 | bucket span | 제공 job |
| --- | --- | --- |
| Linux 호스트에서 드물게 실행된 프로세스 | 45m | `v3_rare_process_by_host_linux_ea` |
| Windows 호스트에서 드물게 실행된 프로세스 | 2h | `v3_rare_process_by_host_windows_ea` |

[드문 이벤트를 찾는 함수](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)는 한 구간에 값이 한 번이라도 나타났는지를 봅니다. 구간이 길어지면 값이 등장할 가능성도 커져 드문 사건이 두드러지지 않을 수 있습니다.
공식 문서가 예로 드는 1시간 미만은 권장 출발점입니다. Windows 작업의 2시간 설정처럼 실제 데이터와 탐지 목적에 따라 더 길게 잡기도 합니다.

몇 분간의 급증이 긴 구간의 평균에 묻히는지 보려면 같은 입력을 여러 구간으로 나눠 점수와 지연을 비교하세요.
[구간이 짧고 고유 값이 많을수록](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 자원 사용량도 확인해야 합니다.

[집계 데이터 피드](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)를 쓸 때는 분석 구간과 따로 지정한 조회 주기(`frequency`)가 각각 히스토그램 간격의 정수배여야 합니다. 예를 들어 15분 구간에 5분 간격을 쓰면 3분마다 조회할 수는 없습니다.

<span id="15분-급증을-한-시간으로-묶으면-사라질까"></span>

### 한 시간 구간에서 본 15분 급증

ECH 9.6.0에서 14일 동안 5분마다 지연을 50~60ms로 만들고 한 시간의 첫 세 값만 200, 207, 203ms로 올렸습니다. `high_mean` job을 조건마다 두 번 새로 만들었습니다.

| 분석 구간 | 급증 시작 시각이 포함된 구간의 평균 지연 | 해당 시간의 확정 레코드 수 | 최고 `record_score` |
| --- | ---: | ---: | ---: |
| 5분 | 200ms | 12 | 94.89 |
| 15분 | 203.33ms | 4 | 94.89 |
| 1시간 | 92.08ms | 1 | 92.49 |

[두 회차](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)의 세 지표는 모두 같았습니다. 1시간 구간의 평균은 5분마다 기록한 지연 값 12개의 합을 12로 나눈 값입니다. 평균이 92.08ms로 낮아져도 **최고 점수는 92.49**였습니다. [점수](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)가 높을수록 모델이 예상한 평소 패턴에서 벗어난 정도가 큽니다. 이번에는 평소 변동이 작았고 급증 시작이 구간 경계와 맞았습니다. 점수가 낮아져 놓친 사례가 있다면 시작 시각과 지속 시간, 평소 변동 폭을 각각 바꿔 보세요. 과거 데이터 재생으로는 실시간 경보 지연을 알 수 없습니다.

## 학습에 필요한 데이터 양

| function 종류 | 최소 데이터 |
| --- | --- |
| `mean`, `min`, `max`, `median` 같은 sampled metric | 비어 있지 않은 bucket 8개 또는 2시간 중 큰 쪽 |
| 그 외 non-zero, non-null 값과 count 기반 값 | 비어 있지 않은 bucket 4개 또는 2시간 중 큰 쪽 |
| `count`, `sum` (빈 bucket도 의미가 있는 function) | bucket 8개 또는 2시간 |
| `rare` | 보통 bucket 20개 정도. population이면 더 빨리 될 수 있음 |

[공식 FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)는 모델에 필요한 최소 데이터와 운영을 준비할 때 참고할 경험칙을 구분합니다.
주기성이 있다면 3주를 넘는 데이터로, 없다면 수백 개 구간으로 시작해 보세요. 주간 패턴을 정확히 3주 만에 학습한다는 보장은 없습니다.
예측할 때는 예측하려는 기간 이상의 이력을 확보하는 것이 권장됩니다.

[과거 장애가 있었던 구간과 평소 구간](../06-operations/#alert를-켜기-전에-검증하기)을 모두 재생해 누락과 오탐을 확인한 뒤 경보를 켜세요.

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

실시간 데이터 피드가 해당 구간을 읽은 뒤에 문서가 검색 가능해지면 처음 분석에서 빠질 수 있습니다.

[데이터 피드의 `query_delay`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 실시간 조회를 얼마나 늦출지 정합니다. 기본값은 여러 작업의 부하가 한꺼번에 몰리지 않도록 60~120초 사이에서 임의로 정합니다.

ingest 지연이 일정하게 반복되면 `low_count` 같은 function에서 오탐이 생길 수 있습니다. 데이터가 덜 들어온 bucket을 "건수가 줄었다"고 보기 때문입니다.

실시간 데이터 피드의 [지연 데이터 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)는 마지막 확정 구간을 끝으로 과거 문서 수를 다시 비교합니다. [기본 조회 범위](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 2시간과 분석 구간의 8배 중 긴 쪽입니다. 검사 주기는 15분과 조회 범위 중 짧은 쪽입니다. 분석 구간이 30분이면 기본 설정에서 15분마다 4시간을 확인합니다.

집계 과정에서 데이터를 걸러 내거나, 집계 입력의 `summary_count_field_name`이 `doc_count`가 아니거나, 집계하지 않는데 이 필드를 설정한 경우에는 검사가 부정확할 수 있습니다. 이때는 지연 경고가 없어도 원본과 분석 결과의 구간별 문서 수를 대조하세요.
`Datafeed missed XXXX documents due to ingest latency`가 나타나면 이벤트 시각과 수집 시각의 차이를 먼저 재세요. 시계 오차와 특정 파이프라인의 지연을 확인한 뒤 `query_delay`를 늘려 누락과 탐지 지연을 함께 비교하세요.

:::tip
예를 들어 이벤트 발생부터 수집까지 걸린 시간을 정렬해 95% 지점의 값(P95)을 시험 출발점으로 쓸 수 있습니다. `event.ingested`는 검색이 가능해진 시각까지 보여 주지는 않습니다. 지연 설정을 바꾼 뒤 실제 검색 가능한 시각과 남은 누락도 확인하세요.
:::

## Sparse 데이터와 aggregation 입력

`count`와 `sum`은 빈 bucket의 영향을 크게 받습니다. 데이터가 없는 구간도 "0건"이라는 의미가 있는 값으로 학습하기 때문입니다. 데이터가 원래 띄엄띄엄 들어와서 빈 구간이 중요하지 않다면 `non_zero_count`, `non_null_sum`을 씁니다. 다만 이 둘은 population 분석을 지원하지 않습니다.

기본 function은 높아지는 쪽과 낮아지는 쪽을 모두 봅니다. 한쪽만 궁금하다면 `high_count`, `low_count`, `high_mean`처럼 방향을 정한 function을 쓰세요. 원하지 않는 방향의 결과가 아예 나오지 않습니다.

[집계 데이터 피드](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)에서는 데이터 노드에서 먼저 요약합니다. 다음 조건을 확인하세요.

- 시간 필드에 `max` 집계를 포함한 `date_histogram` 또는 최상위 `composite`를 사용합니다. `composite`의 시간 축은 `date_histogram` 하나로 구성하고 내림차순은 피하세요.
- `time_zone`은 UTC여야 합니다.
- 집계 이름을 대상 필드 이름과 맞추세요. `summary_count_field_name`에는 요약한 원본의 개수가 담긴 필드를 지정합니다. 지연 검사를 함께 쓴다면 위의 `doc_count` 조건도 확인하세요.
- interval은 metric과 sum 계열이면 bucket span의 1/10, count와 rare면 bucket span과 같게 두는 것이 권장값입니다.
- 고유 값이 1,000개를 넘거나 여러 influencer 또는 분할 필드를 쓴다면 `composite`가 권장됩니다.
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
| 학습 기간 | 주기가 있으면 3주를 넘는 이력부터 시험하고 과거 장애와 정상 구간에서 누락·오탐을 확인 |
| 분석할 필요 없는 데이터 | datafeed query에서 `term` filter로 뺌 |
| 늦게 들어오는 데이터 | 수집 지연 분포를 참고해 `query_delay`를 시험하고 검색 가능 시각과 경보 지연을 확인 |
| 방향 | 한쪽만 궁금하면 `high_`, `low_` function |
| aggregation datafeed | `summary_count_field_name`, UTC, 권장 interval을 지킴. cardinality가 1,000을 넘으면 `composite` |

## 참고 문서

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
