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
tags: [anomalies, modeling]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

응답 시간이 15분 동안 치솟았는데 경보가 없었습니다. 일부 로그는 뒤늦게 도착했습니다. 한 시간씩 묶어 분석해서 급증이 희미해졌을까요? datafeed가 읽을 때 정작 느린 요청이 빠졌을까요? 분석 구간을 줄일지, 조회를 늦출지 결정하려면 그때 작업이 읽은 입력부터 확인해야 합니다.

:::note[기준]
자체 관리형과 Elastic Cloud Hosted(ECH)의 Elasticsearch와 Kibana 9.x를 다룹니다. [이상 탐지](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection)는 Elastic Stack에서 정식으로 지원하는 기능(GA)입니다. 2026년 12월 25일에 공식 문서와 저장된 실험 결과를 대조했습니다. 아래 기본 제공 작업은 [Kibana 9.5.5와 9.6.0의 정의](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)를 기준으로 합니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/repeat-96)

단일·다중 지표 이상 탐지는 [자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 자체 관리형 Platinum은 기존 고객용입니다. 구독과 별도로 datafeed가 원본을 읽을 권한도 확인하세요.
:::

### 문서가 두 건이면 평균에도 두 값이 들어갈까?

UTC 00:00부터 00:15 직전까지 두 요청의 응답 시간은 10ms와 90ms입니다. 00:15 정각의 500ms는 다음 구간에 속합니다. 두 번째 요청에서 응답 시간만 빠지면 [평균](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation)은 어떻게 될까요?

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/307b7ae28c110a10a0292dbf62b3c0e5ff2a3859/labs/editorial-103/pairs-and-values) 모두 같은 두 문서가 검색됐지만 평균은 50ms에서 10ms로 낮아졌습니다. 기본 설정에서는 값이 빠진 문서를 평균에서 제외합니다. 90ms를 복원하자 평균도 50ms로 돌아왔습니다. 요청마다 응답 시간 하나를 기대한다면 [`value_count`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation)로 값 수도 확인하세요. 이 비교에서는 검색 집계만 실행했습니다.

값 수도 두 개라면 누락이 없을까요? [별도 집계 시험](https://github.com/Munsik/engineering-notes/tree/c49414adecd1342cb7a145c587493da91423ca7a/labs/editorial-103/ownership-and-expansion)에서는 요청 a에 10ms와 90ms를 함께 넣고 b에서 응답 시간을 뺐습니다. 자체 관리형 9.6.0 Basic에서 두 번 모두 문서 두 건, 값 두 개, 평균 50ms로 그대로였습니다. 요청 ID별로 값을 세자 a는 두 개, b는 0개였습니다. 90ms를 b로 돌려놓자 두 요청에 각각 한 값씩 남았습니다. 분석 구간을 바꾸기 전에 측정값이 올바른 요청에 붙었는지 확인하세요.

[핵심 판단](#key-takeaway)

## Bucket span

분석 구간(`bucket_span`)은 모델이 관측값을 묶는 시간 단위입니다. [datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 `frequency`는 실시간 조회 주기이고 `query_delay`는 현재 시각에서 얼마나 뒤처진 시점까지 읽을지 정합니다. 15분씩 묶고 5분마다 조회해도 5분마다 15분치 결과가 확정되지는 않습니다. [잠정 결과를 경보에 포함](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)하면 먼저 알 수 있지만 구간이 끝나면 이상이 사라질 수도 있습니다.

[작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 기본값은 `5m`입니다. 보통 5분에서 1시간 사이를 쓰고, 하루를 나눴을 때 구간이 남지 않는 값을 선택합니다. 하루보다 길면 하루의 정수배를 사용합니다.
얼마나 짧은 변화를 구별해야 하는지, 데이터가 얼마나 자주 들어오는지, 이상이 얼마나 이어지는지, 언제까지 경보를 받아야 하는지 함께 고려하세요.

같은 종류의 이상을 찾아도 분석 구간은 달라집니다. 아래는 두 버전의 [호스트별 드문 프로세스 작업](../07-scenarios/)을 비교한 결과입니다.

| 용도 | bucket span | 기본 제공 작업 |
| --- | --- | --- |
| Linux 호스트에서 드물게 실행된 프로세스 | 45m | `v3_rare_process_by_host_linux_ea` |
| Windows 호스트에서 드물게 실행된 프로세스 | 2h | `v3_rare_process_by_host_windows_ea` |

[드문 이벤트를 찾는 함수](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)는 한 구간에 값이 한 번이라도 나타났는지를 봅니다. 구간이 길어지면 그 값이 나타날 가능성도 커져 드문 사건이 두드러지지 않을 수 있습니다.
공식 문서는 드문 이벤트를 찾을 때 1시간 미만 같은 짧은 구간을 권장하고, 알맞은 구간은 데이터 특성에 따라 다르다고 설명합니다. Windows 작업의 2시간 설정처럼 더 길게 잡은 기본 제공 작업도 있습니다.

몇 분간의 급증이 긴 구간의 평균에 묻히는지 보려면 같은 입력을 여러 구간으로 나눠 점수를 비교하세요. 작업을 만들면 `analysis_config`의 `bucket_span`은 바꿀 수 없으므로 후보별로 새 작업을 만드세요. 경보가 제때 울리는지는 실시간으로 따로 확인합니다.
[구간이 짧고 고유 값이 많을수록](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 자원 사용량도 확인해야 합니다.

[집계 datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)를 쓸 때는 분석 구간과 따로 지정한 조회 주기(`frequency`)가 각각 히스토그램 간격의 정수배여야 합니다. 예를 들어 15분 구간에 5분 간격을 쓰면 `frequency`를 3분으로 지정할 수는 없습니다.

<span id="15분-급증을-한-시간으로-묶으면-사라질까"></span>

### 한 시간 구간에서 본 15분 급증

ECH 9.6.0에서 14일 동안 5분마다 합성한 응답 시간 4,032개를 작업마다 재생했습니다. 평소 값은 50~60ms입니다. 2026년 12월 16일 18시부터 19시 직전까지(UTC) 첫 세 값만 200, 207, 203ms로 올렸습니다. datafeed의 `frequency` 설정은 5분으로 고정하고 구간별로 `high_mean` 작업을 두 번씩 새로 만들었습니다. 각 구간의 최초 점수와 조회 시점 점수에 같은 기준을 적용하면 어느 구간이 남을까요? 아래는 해당 한 시간에 반환된 레코드입니다.

| 분석 구간 | 급증 시작 시각이 포함된 구간의 평균 지연 | 확정 레코드 수 | 최초 점수의 최댓값 | 조회 시 점수의 최댓값 |
| --- | ---: | ---: | ---: | ---: |
| 5분 | 200ms | 12 | 90.65 | 94.89 |
| 15분 | 203.33ms | 4 | 90.65 | 94.89 |
| 1시간 | 92.08ms | 1 | 92.49 | 92.49 |

[두 회차](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/repeat-96/ech-ml.json)에서 표에 표시한 값은 모두 같았습니다. 1시간 평균은 1,105ms를 12로 나눈 92.08ms입니다. [확정 레코드](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)는 `is_interim: false`인 이상 탐지 결과입니다. 12건과 1건 모두 같은 급증이 있었던 한 시간의 결과입니다. 건수로 장애 수나 알림 수를 셀 수 없습니다.

작업별로 그 한 시간의 레코드에서 구간 처리 당시 점수(`initial_record_score`)와 조회 시점 점수(`record_score`)의 최댓값을 각각 구했습니다. 확정된 레코드도 이후 데이터를 반영해 [점수가 다시 조정될 수 있습니다](../04-reading-results/#renormalization). 0~100으로 정규화한 값이 높을수록 모델이 보기에는 더 이례적입니다. [구간 전체 점수](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)는 여러 레코드를 종합합니다.

최고점이 90 이상인 작업을 검토한다면 어느 시점이든 세 후보 모두 남습니다. 93 이상이면 최초 점수로는 모두 탈락하지만 조회 시점에는 5분과 15분 구간이 남습니다. 90점과 93점은 결과를 본 뒤 후보를 비교하려고 정한 기준입니다. [경보 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)이 구간 점수를 평가했다면 레코드 최고점으로 판정을 재현할 수 없습니다. 레코드 기준이어도 규칙이 실행됐을 때 읽은 점수가 없으면 당시 기준을 충족했는지 알 수 없습니다.

이번에는 평소 변동이 작고 급증이 구간 경계에서 시작했습니다. 시작 시각을 옮겨 두 구간에 걸치게 한 뒤 다시 비교하세요. 과거 재생으로 실시간 경보 지연을 알 수는 없습니다.

[핵심 판단](#key-takeaway)

[구간 경계만 바꾼 합성 집계](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows)에서도 차이가 났습니다. 0분부터 5분 간격으로 10, 10, 100, 100, 100, 10ms를 기록했습니다. 15분씩 묶으면 평균은 40ms와 70ms입니다. 경계를 10분 옮기면 10분 이상 25분 미만에 높은 값 세 개가 모여 평균이 100ms가 됩니다. 두 번 모두 원래 경계로 돌아가면 최대 평균도 70ms로 돌아왔습니다. 이 비교는 Elasticsearch 집계만 실행했습니다. 이상 탐지 점수의 변화를 알려면 작업을 따로 실행해야 합니다.

## 학습에 필요한 데이터 양

| 함수 유형 | 학습에 필요한 데이터 |
| --- | --- |
| `mean`, `min`, `max`, `median` 같은 표본 지표 | 비어 있지 않은 구간 8개 또는 2시간 중 큰 쪽 |
| 그 밖에 0이나 결측값을 제외하는 지표와 건수 기반 지표 | 비어 있지 않은 구간 4개 또는 2시간 중 큰 쪽 |
| `count`, `sum` (빈 구간도 의미가 있는 함수) | 구간 8개 또는 2시간 중 큰 쪽 |
| `rare` | 보통 약 20개 구간. 집단 분석은 구간별 참여자 수에 따라 더 빨리 학습할 수 있음 |

[공식 FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)는 모델에 필요한 최소 데이터와 운영을 준비할 때 참고할 경험칙을 구분합니다.
주기성이 있다면 3주를 넘는 데이터로, 없다면 수백 개 구간으로 시작해 보세요. 주간 패턴을 정확히 3주 만에 학습한다는 보장은 없습니다.
예측할 때는 예측하려는 기간 이상의 이력을 확보하는 것이 권장됩니다.

[과거 장애가 있었던 구간과 평소 구간](../06-operations/#alert를-켜기-전에-검증하기)을 모두 재생해 누락과 오탐을 확인한 뒤 경보를 켜세요.

## Datafeed에서 미리 걸러 내기

성공한 인증만 분석한다고 가정합니다. 아래는 `event.outcome`과 `process.name`이 정확히 일치하는 값을 검색할 수 있는 `keyword` 필드일 때의 예시입니다. [term query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query)는 색인된 용어와 정확히 일치하는 값을 찾습니다. 제외한 프로세스에서 발생한 인증도 조사 대상이라면 `must_not` 조건을 빼세요.

```json
{
  "query": {
    "bool": {
      "filter": [{ "term": { "event.outcome": "success" } }],
      "must_not": [{ "terms": { "process.name": ["elastic-agent", "metricbeat", "filebeat"] } }]
    }
  }
}
```

비율(0~1) 값을 정수 %로 바꾸는 것처럼 계산이 필요한 필드는 datafeed의 `runtime_mappings`로 만들 수 있습니다. 원본 index를 바꿀 필요가 없습니다. [09장 사용률 변환](../09-manufacturing-aiops/#사용률-변환)이 이 방식으로 사용자 지정 규칙의 임계값을 읽기 쉽게 만듭니다.

## 늦게 들어오는 데이터

실시간 datafeed가 해당 구간을 읽은 뒤에 문서가 검색 가능해지면 처음 분석에서 빠질 수 있습니다.

[datafeed의 `query_delay`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 실시간 조회를 얼마나 늦출지 정합니다. 기본값은 60~120초 사이에서 임의로 정합니다. 같은 노드에서 여러 작업이 실행될 때 조회 성능을 높이기 위해서입니다.

수집 지연이 반복되면 `low_count` 같은 함수는 아직 도착하지 않은 요청 때문에 실제로 건수가 줄었다고 잘못 판단할 수 있습니다.

실시간 datafeed의 [지연 데이터 검사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)는 마지막 확정 구간을 끝으로 과거 문서 수를 다시 비교합니다. [기본 조회 범위](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)는 2시간과 분석 구간의 8배 중 긴 쪽입니다. 검사 주기는 15분과 조회 범위 중 짧은 쪽입니다. 분석 구간이 30분이면 기본 설정에서 15분마다 4시간을 확인합니다.

Kibana에 지연 주석이 보이면 해당 구간을 기록하세요. 이 검사는 누락을 알려 주지만 빠진 문서를 확정된 분석에 자동으로 반영하지 않습니다. `query_delay`를 늘린 뒤에는 새로 조회한 구간에서 누락이 줄었는지 확인하세요. 이미 확정된 구간은 따로 대조하세요.

집계에서 데이터를 걸러 내거나 집계 없이 `summary_count_field_name`을 지정하면 검사 결과를 신뢰하기 어렵습니다. 집계 입력에서 지연 검사를 쓰려면 이 필드를 `doc_count`로 지정하세요. 다른 필드명을 쓴다면 지연 검사를 꺼야 합니다. 경고가 없어도 원본과 집계 결과를 같은 단위로 환산해 대조하세요.

## 조회 뒤에 검색된 문서 확인하기

두 구간을 따로 조회할 때 경계에 놓인 요청은 어느 쪽에 넣어야 할까요?

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/c3d8ba51e07101dec75a62efbb0d68c45b135a2c/labs/editorial-103/sample-boundaries) 연속된 1분 구간 두 개를 [범위 query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query)로 조회했습니다. 요청 x, y, z는 각각 경계 1밀리초 전, 경계 시각, 1밀리초 후에 발생했습니다. 시작을 포함하고 끝을 제외하면(`gte`, `lt`) 첫 구간에는 x, 다음 구간에는 y와 z가 들어갔습니다. 첫 구간의 끝만 포함하자(`lte`) y가 양쪽에 잡혀 합계가 3건에서 4건으로 늘었습니다. 지연을 의심하기 전에 조회 조건과 요청 ID를 확인하세요. 이 비교에서는 datafeed를 실행하지 않았습니다.

1. 원본 문서 한 건이 입력 한 건인 작업에서 datafeed와 같은 index, 필터와 시간 필드를 사용하세요. 같은 구간의 시작은 포함하고 끝은 제외해 원본을 다시 세고 [확정 구간의 `event_count`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)와 비교합니다. 이 값은 작업이 처리한 입력 건수입니다. 이상 레코드 수와는 다릅니다.
2. 예를 들어 원본이 120건인데 확정 입력이 100건이면 차이는 20건입니다. 이 차이만으로 지연이 원인이라고 단정할 수 없습니다. 반대로 양쪽이 모두 100건이어도 느린 요청 하나가 다른 요청으로 대체됐다면 평균은 달라질 수 있습니다. 조회 당시 요청 ID와 응답 시간 기록을 대조하세요. 이 기록이 없다면 건수만 확인한 것으로 남기세요. 시계 오차와 필터를 확인하고 누락된 문서가 해당 조회 뒤에 검색 가능해졌는지 확인하세요. [`event.ingested`](https://www.elastic.co/docs/reference/ecs/ecs-event)는 중앙 저장소 도착 시각입니다. 검색 가능 시각은 별도 검색 기록으로 확인해야 합니다.
3. 늦게 도착한 것이 확인되면 분석 구간과 조회 주기를 유지하고 `query_delay`만 늘려 시험하세요. 이벤트 발생부터 수집까지 걸린 시간의 95백분위수(P95)는 시험 후보입니다. 수집 시각이 없으면 이 값을 계산할 수 없습니다. 수집 직후에 검색이 된다는 보장도 없습니다. 누락이 줄어도 장애 시작부터 실제 경보까지 걸린 시간이 허용치를 넘으면 변경을 보류하고 수집 경로를 점검하세요. 검색 기록이 없다면 다음 실시간 시험에서 조회 시각과 문서가 처음 검색된 시각을 함께 남기세요.

## Sparse 데이터와 aggregation 입력

`count`와 `sum`은 빈 구간의 영향을 크게 받습니다. 데이터가 없는 구간도 "0건"이라는 의미가 있는 값으로 학습하기 때문입니다. 데이터가 원래 띄엄띄엄 들어와서 빈 구간이 중요하지 않다면 [`non_zero_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions), [`non_null_sum`](https://www.elastic.co/docs/reference/machine-learning/ml-sum-functions)을 씁니다. 다만 두 함수 모두 집단 분석을 지원하지 않습니다.

`count`와 `mean`은 높아지는 쪽과 낮아지는 쪽을 모두 봅니다. 한쪽만 궁금하다면 `high_count`, `low_count`, `high_mean`처럼 방향을 정한 함수를 쓰세요. 예를 들어 건수 감소를 찾아야 한다면 `high_count`만으로는 부족합니다.

[집계 datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)에서는 Elasticsearch가 클러스터에 계산을 나눠 먼저 요약합니다. 다음 조건을 확인하세요.

- 시간 필드에 `max` 집계를 포함한 `date_histogram` 또는 최상위 `composite`를 사용합니다. `composite`의 시간 축은 `date_histogram` 하나로 구성하고 오름차순으로 정렬하세요. 길이가 일정하지 않은 월 단위 간격은 지원하지 않습니다.
- 분석에 쓸 influencer와 분할 필드를 집계에 포함하세요. `composite`를 쓰지 않는다면 `terms`의 `size`가 고유 값을 모두 담을 수 있는지 확인하세요.
- `time_zone`은 UTC여야 합니다.
- 집계 이름을 대상 필드 이름과 맞추세요. `summary_count_field_name`에는 요약한 원본의 개수가 담긴 필드를 지정합니다. [함수 제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)에 따라 `metric` 함수에는 `summary_count_field_name`을 쓸 수 없습니다. 지연 검사를 함께 쓴다면 위의 `doc_count` 조건도 확인하세요.
- 지표와 합계 계열은 분석 구간의 1/10, 건수와 희귀도 계열은 분석 구간과 같은 길이를 집계 간격으로 권장합니다.
- 고유 값이 1,000개를 넘거나 여러 influencer 또는 분할 필드를 쓴다면 `composite`가 권장됩니다.
- [Datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)에서 집계가 없으면 `chunking_config.mode`를 `auto`로 권장합니다. 집계가 있으면 `manual`로 두고 `time_span`을 바꿔 가며 한 번의 검색이 다루는 기간을 조정하세요. `off`는 기간을 나누지 않습니다. 기존 작업은 저장된 설정부터 확인하세요.

APM 지표 index를 `composite` 집계로 읽는 예는 [09장 A2 핵심 MES 트랜잭션](../09-manufacturing-aiops/#a2-핵심-mes-트랜잭션-mes-apm-key-tx)에 있습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**급증을 놓쳤다면 datafeed가 느린 요청의 응답 시간을 읽었는지부터 확인하세요.**

원본 한 건이 입력 한 건인 작업이라면 같은 조건으로 센 원본 건수와 확정 구간의 `event_count`를 대조하세요. 건수가 같아도 조회 당시 요청 ID와 응답 시간 기록이 없으면 입력이 온전했는지 판단을 보류하세요. 조회 뒤에 검색 가능해진 문서가 빠졌다면 분석 구간과 조회 주기를 고정하고 `query_delay`만 늘려 보세요. 경보 시한을 넘기면 변경을 보류합니다.

입력이 온전한데 짧은 급증이 평균에 묻혔다면 더 짧은 구간을 시험하세요. 합성한 15분 급증은 처음 채점했을 때 세 후보 모두 최고점이 93점 미만이었습니다. 나중에 조회하니 5분과 15분 구간만 93점을 넘었습니다. 규칙의 실행 시각과 당시 평가한 결과 유형·점수·임계값이 없으면 경보 조건을 충족했는지 판단을 보류하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| bucket span | 하루를 나누는 값이나 하루의 정수배. 급증이 경계에 걸쳐도 검토 기준을 충족하는지 비교 |
| 학습 기간 | 주기가 있으면 3주를 넘는 이력부터 시험하고 과거 장애와 정상 구간에서 누락·오탐을 확인 |
| 분석할 필요 없는 데이터 | datafeed에서 포함할 값은 `filter`, 제외할 값은 `must_not`으로 지정 |
| 늦게 들어오는 데이터 | 수집 지연 분포를 참고해 `query_delay`를 시험하고 검색 가능 시각과 경보 지연을 확인 |
| 방향 | 증가나 감소만 보려면 해당 방향을 지원하는 `high_` 또는 `low_` 계열 함수 선택 |
| 집계 datafeed | 요약 건수 필드와 UTC 설정, 집계 간격 확인. 고유 값이 1,000개를 넘으면 `composite` 권장 |

후보별로 구간, 조회 지연, 누락 건수, 최초·조회 시 최고점, 실제 경보 시각과 채택 이유를 남기세요. 다음으로 [작업별 메모리와 노드 여유](../03-memory-and-scale/)를 확인합니다.

## 참고 문서

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
