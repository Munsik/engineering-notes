---
title: "Elasticsearch anomaly score가 바뀌는 이유와 결과 해석"
description: "bucket으로 시점을 찾고 record에서 실제 값과 평소 값을 비교합니다. 더 큰 이상이 관측되면 정규화 과정에서 과거 점수가 달라질 수 있습니다."
related:
  - ml/anomaly-detection/05-noise-and-exceptions
  - ml/anomaly-detection/10-operating-loop
  - ml/anomaly-detection/08-hands-on-lab
sidebar:
  label: 04. 결과 읽는 법
  order: 4
tags: [anomalies, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

야간 경보를 인계받아 보니 anomaly score가 어젯밤보다 낮아졌습니다. 오탐으로 처리해도 될까요? 당시 규칙이 평가한 결과와 지금 화면에 보이는 결과가 같은지부터 확인하세요.

:::note[기준]
Elasticsearch와 Kibana 9.x를 대상으로 2026년 12월 25일 공식 문서를 확인했습니다. [실습](../08-hands-on-lab/) 화면은 Elastic Cloud Hosted(ECH) 9.5.5, [ES|QL 조회](#esql로-결과-조회하기) 화면은 ECH 9.6.0입니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 점수가 저장된 결과를 읽는 실습과 새 점수를 생성하는 작업을 구분하세요. (2026-12-25)
:::

[핵심 판단](#key-takeaway)

## 결과의 세 종류

| 결과 | 뜻 | 주로 어디에 쓰나 |
| --- | --- | --- |
| [구간 점수 `anomaly_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets) | 탐지기(detector)가 여러 개여도 작업의 각 시간 구간(bucket)에 점수 하나를 매깁니다. | 어느 시간대에 이상이 있었는지 찾을 때 |
| [`record_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) | 개별 이상에 매긴 0~100점입니다. `detector_index`로 탐지기를 구분합니다. | `actual`(관측값)과 `typical`(평소 값)이 얼마나 차이 나는지 확인할 때 |
| [`influencer_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-influencers) | 해당 구간에서 IP나 응답 코드 같은 값의 영향을 탐지기 전체에 걸쳐 종합한 0~100점입니다. | 여러 탐지기에서 공통으로 조사할 대상을 고를 때 |

[Kibana Anomaly Explorer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)에서 timeline은 bucket score를, influencer swim lane과 Top influencers는 influencer score를, Anomalies 표는 record score를 씁니다.
그래서 같은 시점인데도 화면마다 숫자가 조금씩 다를 수 있습니다.

[bucket 시작 시각](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)이 결과의 `timestamp`입니다. 11:45 이상 12:00 미만인 15분 구간은 11:45로 표시합니다. 12:00에 발생한 이벤트는 다음 구간에 들어갑니다.

![Anomaly Explorer. 왼쪽에 clientip와 response.keyword별 Top influencers가, 오른쪽에 Overall과 client IP별 swim lane이 보입니다.](../../../../assets/ml-ad/explorer-overview.jpg)

위 화면은 [실습](../08-hands-on-lab/)에서 만든 job입니다. 왼쪽 Top influencers에서 client IP 하나(99점)와 응답코드 404(98점)가 눈에 띄고, 오른쪽 swim lane에서는 그 IP가 딱 한 시간대에만 빨갛게 나옵니다.
Overall에서 시간대를 좁히고 influencer에서 조사할 IP나 응답 코드를 고릅니다.

:::tip[조사 대상 고르기]
bucket score는 그 시간대 전체를 요약한 값이라 "누가"에 대한 답은 주지 않습니다. 원인 후보를 고를 때는 그 bucket의 influencer 결과를 `influencer_score` 순으로 보세요.
같은 IP가 여러 작업에 나타나도 공용 프록시일 수 있습니다. 요청 경로와 오류 시각을 대조하고, 한 작업에서만 잡힌 대상도 조사에 남겨 두세요.
[09장](../09-manufacturing-aiops/#같은-traceid가-여러-job에-나왔는지-확인)에서는 로그와 APM 결과에 같은 `trace.id`가 있는지 비교합니다.
:::

## Score가 정해지는 방식

모델은 먼저 해당 구간의 관측값이 나올 확률을 추정합니다. 이 값은 [점수 계산](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)에 쓰이는 요인 중 하나입니다.
100에 가까운 점수는 이 작업에서 지금까지 관측한 이상 중에서도 두드러진다는 뜻입니다. 이 점수만으로 장애의 피해 규모를 판단할 수 없습니다.

개별 이상의 최초 점수에는 세 가지 요인이 영향을 줄 수 있습니다.

| 요인 | 내용 |
| --- | --- |
| single bucket impact | 해당 구간의 관측값이 나올 확률이 점수에 미친 영향입니다. 짧은 급등이나 급락에서 가장 큰 비중을 차지하는 경우가 많습니다. |
| multi-bucket impact | 현재와 직전 11개 구간을 함께 봅니다. 현재 값이 평소 범위 안이어도 앞선 흐름이 이례적이면 영향이 클 수 있습니다. 이 영향이 단일 구간의 영향보다 뚜렷하게 크면 Kibana가 점 대신 `+`를 표시합니다. |
| anomaly characteristics impact | 이상이 이어진 시간과 크기를 과거 평균과 비교합니다. 기본적으로 오래 지속되는 이상에 짧은 급등보다 높은 점수를 주는 경향이 있습니다. |

![model bounds 안에서 움직이던 시계열에 한 bucket짜리 spike와 길게 이어지는 이상이 함께 나타난 개념도](../../../../assets/ml-ad/spike-vs-sustained.png)

같은 관측값이라도 다음 조건에서는 점수가 낮아질 수 있습니다.

- **High variance**. 매일 자정 배치가 실행되는 시간처럼 평소 변동 폭이 큰 구간에서는 차이가 커도 덜 이례적일 수 있습니다.
- **Incomplete bucket**. 예상보다 표본이 적으면 감점될 수 있습니다. 수집 지연인지 실제 요청이 줄었는지는 수신 기록을 확인합니다.

[개별 결과 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 `anomaly_score_explanation`은 **최초 점수**에 영향을 준 요인을 설명합니다. Kibana의 Anomalies 표에서 해당 행을 펼쳐 Anomaly explanation을 확인하세요. 이 설명만으로 재정규화 뒤 점수가 몇 점 바뀌었는지 알 수는 없습니다.

| field | 내용 |
| --- | --- |
| `anomaly_type` | `spike` 또는 `dip` |
| `anomaly_length` | 이상이 이어진 bucket 수 |
| `single_bucket_impact`, `multi_bucket_impact`, `anomaly_characteristics_impact` | 위 세 요인의 영향 |
| `high_variance_penalty`, `incomplete_bucket_penalty` | 감점 요인이 적용됐는지 여부 |
| `typical_value`, `lower_confidence_bound`, `upper_confidence_bound` | typical 값과 95% 신뢰구간 |

[레코드 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에는 `multi_bucket_impact`라는 이름이 두 곳에 나옵니다. 위 표의 `anomaly_score_explanation.multi_bucket_impact`는 최초 점수에 미친 영향을 나타내는 정수입니다. 레코드 최상위의 `multi_bucket_impact`는 단일 구간(−5)과 여러 구간(+5) 중 어느 쪽 영향이 더 큰지 나타냅니다. 모집단 분석(population analysis) 결과에는 이 최상위 필드가 없습니다.

![Anomalies 표에서 404 응답코드 행을 펼친 모습. actual 101, typical 1.17, record score 98.808이고, 오른쪽 Anomaly explanation에 Single bucket impact와 High variance interval: Yes가 표시됩니다.](../../../../assets/ml-ad/anomaly-explanation.jpg)

이 화면에서 404 응답은 실제 101건, 평소 값은 1.17건입니다. `High variance interval`은 `Yes`입니다. 이 표시만으로 감점 폭을 계산할 수는 없습니다.

## Renormalization

새 데이터가 들어와 과거 점수를 조정하는 과정을 [재정규화](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)라고 합니다. 더 큰 이상이 나타나면 과거 점수가 내려갈 수 있습니다. 조정 기간은 `renormalization_window_days`로 정합니다.
[record 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 `initial_record_score`는 최초 값이고 `record_score`는 조회 시점 값입니다. [bucket 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)에서는 `initial_anomaly_score`와 `anomaly_score`를 비교합니다.

[경보 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)이 bucket, record, influencer 중 무엇을 평가했는지 확인하세요. 작업 ID와 구간 시작 시각을 맞춘 뒤 개별 결과라면 탐지기 번호와 대상 값도 대조합니다. 임시 결과를 포함한 규칙이라면 구간이 확정될 때 해당 이상이 사라질 수도 있습니다.

경보 메시지에 시각과 점수가 있어도 둘이 같은 시점을 가리킨다고 보면 안 됩니다. [Kibana Classic Alerting의 조치 변수](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에서 `context.timestamp`는 이상이 발생한 구간의 시작 시각이고 `context.score`는 통지 조치 시점의 점수입니다. `context.topRecords`에는 최대 세 건만 담깁니다. 목록에 없는 대상도 당시 평가 범위에 들었는지 따로 확인하세요.

규칙 실행 기록에서 평가에 쓴 점수와 그때의 임계값을 찾으세요. 최초·현재 점수나 통지에 적힌 점수만 있고 평가 당시 값과 연결할 수 없다면 임계값 충족 여부는 미확인입니다.

점수가 임계값 이상이어도 당시 규칙의 필터도 확인하세요. 예를 들어 응답 코드별로 분리한 record 중 `partition_field_value: "404"`만 평가하도록 설정했다면 500 응답의 점수가 더 높아도 이 규칙의 대상에서 빠집니다. Kibana Classic Alerting에서는 record와 influencer 규칙에 이 KQL 필터를 적용할 수 있습니다.

[별도 합성 사례](https://github.com/Munsik/engineering-notes/tree/d0e4e16af9b91b70e506a4bf4f7f6635423d29db/labs/editorial-103/membership-and-score)에서 최초 점수를 91점, 현재 점수를 85점으로 고정했습니다. 비교용 임계값은 90점입니다. 실행 당시 점수가 90점이면 조건을 충족하고, 89점이면 미달입니다. 당시 점수가 빠진 사례는 미확인으로 남겼습니다. Elasticsearch 9.6.0에서 저장한 값을 ES|QL로 두 번 조회한 결과가 같았습니다. 이 비교에서는 경보 규칙을 실행하지 않았습니다.

**같은 12건을 다시 센 결과**

ECH 9.6.0에서 [15분 급증](../02-bucket-span-and-data/)을 포함한 합성 지연값 4,032개를 5분 단위로 분석한 두 회차의 [원본](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96/ech-ml.json)을 다시 집계했습니다. [입력과 요청](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96/console.py)에서 `high_mean`으로 `latency_ms`를 봤습니다. 2026년 12월 16일 18:00 이상 19:00 미만(UTC)의 확정 결과를 시간순으로 정렬했습니다.
18:00, 18:05, 18:10의 실제 값은 각각 200, 207, 203ms였습니다. 두 회차 모두 최초 점수는 세 건 다 90.65였고 작업 종료 뒤에는 94.89, 94.89, 85.03이었습니다. 두 건은 오히려 올랐습니다. 점수는 소수 둘째 자리까지 표시했습니다.

[Classic 이상 탐지 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 기본 임계값은 75점입니다. 비교를 위해 90점도 적용했습니다. 두 회차 모두 반올림 전 점수가 75점 이상인 결과는 최초와 종료 뒤에 각각 3/12건이었습니다. 90점 이상인 결과는 3/12건에서 2/12건으로 줄었습니다.

같은 결과에 92점 이상이라는 조건을 적용하면 건수가 오히려 늘어납니다. 두 회차 모두 최초에는 12건 중 하나도 없었지만 작업 종료 뒤에는 18:00과 18:05 두 건이 해당했습니다. 세 기준으로 다시 센 값은 조건에 맞는 record 수입니다. 실제 경보가 몇 번 울렸는지는 이 결과로 알 수 없습니다.

90점 기준에서 빠진 한 건은 18:10 UTC 구간입니다. 관측값은 203ms, 평소 값은 약 56.29ms였습니다. 이 구간의 인계 기록에는 어떻게 적을까요?

- **오탐 재판정 보류.** 규칙 실행 시점의 점수와 임계값이 모두 미확인입니다. 규칙 실행 기록을 찾고 같은 시간대의 요청 기록과 장애 내역에서 지연 원인과 사용자 영향을 확인하세요.
- **통지 수신 여부 미확인.** 발송 내역과 수신 측 기록을 대조하세요. 수신 기록이 없다는 이유로 미수신 건수에 넣지 마세요.

[핵심 판단](#key-takeaway)

같은 원인이 반복되고 영향이 없다고 확인했을 때 [예외 처리](../05-noise-and-exceptions/)를 검토합니다.

## Severity 구간

[Kibana의 심각도 구간](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)은 아래쪽 경곗값을 포함합니다. 예를 들어 50점은 major입니다. 아래 표는 9.5.5와 9.6.0에 적용됩니다. Stack 9.0에서는 0 이상 25 미만이 모두 warning입니다.

[이상 탐지 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)의 기본 임계값은 75입니다. 오른쪽 열은 운영 예시입니다. 실제 영향과 놓쳤을 때의 비용에 따라 조정하세요.

| score | 표기 | 운영에서 이렇게 쓸 수 있습니다 |
| --- | --- | --- |
| 75 이상 100 이하 | critical | 사용자 영향과 당직 호출 조건을 바로 확인 |
| 50 이상 75 미만 | major | 담당자에게 검토 요청 |
| 25 이상 50 미만 | minor | 같은 패턴이 반복되는지 확인 |
| 3 이상 25 미만 | warning | 관련 지표의 변화 확인 |
| 0 이상 3 미만 | low | 같은 시간대에 장애 신고가 있으면 원본 대조 |

여러 작업에서 같은 시각에 낮은 점수가 잇따르면 [overall buckets](../06-operations/#job을-나눴을-때-묶어-보기)로 동시에 나타나는 이상도 같이 보세요.

## Detector가 여러 개인 job 읽기

[Anomaly Explorer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)에서 한 작업의 Overall과 influencer별 행은 각각 구간과 조사 대상의 점수를 보여 줍니다. 같은 시각의 숫자가 다를 때는 화면에 보이는 대상별 점수를 더하지 말고 해당 작업의 구간 점수를 직접 확인하세요.

[Top influencers](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)에서 최댓값과 합계를 구분하세요. 한 번의 큰 이상과 여러 구간에 반복해서 등장하는 대상을 구분하려면 시간대별 결과를 엽니다.

탐지기가 여러 개인 작업에서는 [Anomalies 표](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)가 기본적으로 탐지기와 대상별로 심각도가 가장 높은 이상을 보여 줍니다. 같은 대상에서 더 낮은 점수의 이상도 확인하려면 `Interval`을 `Show all`로 바꾸세요.

![detector 3개짜리 job의 Anomalies 표. Detector 열에 detector_description이 그대로 보여서 어느 detector가 잡았는지 바로 구분됩니다.](../../../../assets/ml-ad/explorer-anomalies.jpg)

이 화면의 Detector 열에는 세 탐지기에 지정한 `detector_description`이 나옵니다. “client IP별 URL 다양성”, “응답코드별 요청 수”, “전체 요청 급감” 중 어떤 조건에서 이상이 잡혔는지 확인하세요.

API에서는 `detector_index`를 작업 설정의 탐지기 목록과 대조하세요. 이 번호만으로 다른 작업의 탐지기까지 식별할 수는 없습니다.

## Kibana에서 보는 곳

| 화면 | 여기서 보는 것 |
| --- | --- |
| Machine Learning → Anomaly Detection → [Anomaly Explorer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) | 작업별 시간대, Top influencers, Anomalies 표. 작업에 적용한 규칙에서 경보가 발생했다면 Alerts 패널에서 시각을 대조합니다. |
| Machine Learning → Anomaly Detection → [Single Metric Viewer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) | 시계열 하나의 실제 값과 model bounds(95% 신뢰구간). 음영은 model plot을 켠 job에서만 보입니다. |
| Anomalies 표에서 행 펼치기 → Anomaly explanation | 이상 유형, 영향을 준 요인, score를 깎은 요인 |
| Anomalies 표 → Actions → [Raw data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) | Discover에서 관련 문서를 찾는 query를 엽니다. 여러 프로젝트를 검색하는 작업이라면 작업의 프로젝트 범위가 자동으로 넘어가지 않으므로 Discover에서 같은 범위를 선택하세요. |

![Single Metric Viewer. 회색 음영이 model bounds이고, 오른쪽 청록색 구간이 forecast입니다.](../../../../assets/ml-ad/smv-forecast.jpg)

## ES|QL로 결과 조회하기

[`.ml-anomalies` 예약 뷰](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)는 bucket, record, influencer 결과를 제공합니다. Serverless와 Stack 9.6 이상에서 정식 지원됩니다. Stack 9.5에서는 [record API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)를 사용하세요. 이 뷰를 cross-cluster search로 직접 조회할 수는 없습니다.

`Unknown index [.ml-anomalies]`가 나오면 클러스터나 프로젝트에 이상 탐지 작업이 존재하는지, `.ml-anomalies*`에 `read` 권한이 있는지 확인하세요. 조회 실패를 이상 0건으로 기록하면 안 됩니다.

```sql
FROM .ml-anomalies
| WHERE job_id == "response_code_rates"
| WHERE is_interim == false
| STATS max_score = MAX(score)
    WHERE result_type == "record"
    BY timestamp = BUCKET(timestamp, 600s)
| WHERE max_score > 0
| SORT max_score DESC NULLS LAST
```

[실습](../08-hands-on-lab/)에서 이 query는 확정된 record의 현재 점수를 10분씩 묶고 최댓값이 양수인 구간만 남깁니다. 같은 구간에 속한 낮은 점수는 보이지 않습니다. 아래 화면은 단일 조회 기록입니다.

첫 행의 점수를 소수 첫째 자리까지 반올림하면 앞의 404 응답과 같은 98.8점입니다. 하지만 여기서 조회한 작업은 `response_code_rates`이고 404 응답을 펼친 화면의 작업은 `lab-weblogs-advanced`입니다. 두 행을 같은 경보의 근거로 합치지 마세요.

![Dev Tools Console에서 `.ml-anomalies` view query를 실행한 화면. 왼쪽이 query, 오른쪽이 결과이고 맨 위 행의 max_score가 약 98.8입니다.](../../../../assets/ml-ad/esql-ml-anomalies-view.jpg)

최댓값이 그대로여도 조사할 기록이 늘 수 있습니다. [Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/e0fa29f9a35e1881437fb5ded15e7da89109c349/labs/editorial-103/window-and-restart) 일반 index에 합성 점수를 넣고 10분씩 묶었습니다. 18:00 UTC의 95점은 그대로 두고 18:05의 점수만 89에서 90으로 바꿨습니다. 두 번 모두 첫 구간의 최댓값은 95점이었지만 90점 이상인 확정 record는 한 건에서 두 건으로 늘었습니다. 18:10의 91점은 다음 구간에 들어갔습니다. 이 비교에서는 이상 탐지 작업이나 경보 규칙을 실행하지 않았습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**점수가 내려갔다는 이유만으로 경보를 오탐으로 바꾸지 마세요.** 당직자는 먼저 해당 규칙의 실행 기록을 찾으세요. 평가 당시 점수나 임계값이 빠져 있으면 점수 조건 충족 여부는 미확인으로 남기세요.

합성 데이터의 18:10 UTC 구간에서 최초 90.65점과 작업 종료 시점의 85.03점은 모두 기본 임계값인 75점 이상입니다. 비교 기준인 90점 이상은 최초 점수뿐입니다. 규칙 실행 당시 점수는 알 수 없습니다.

작업 ID, 구간 시작 시각, 결과 유형을 대조하세요. 개별 이상 기록(record)이라면 탐지기 번호를 확인하고, 대상별로 나눈 작업이라면 대상 값도 맞춰 보세요. 당시 필터와 임시 결과 포함 설정을 확인하고 실행 당시 점수와 임계값을 비교하세요. 인계 기록에는 관측값(203ms)과 평소 값(약 56.29ms)도 남기세요.

통지 메시지의 점수만으로 당시 평가값을 단정하지 마세요. 같은 구간의 요청 기록과 장애 내역에서 원인과 사용자 영향을 확인한 뒤 오탐 여부를 다시 판단하세요. 통지는 발송 내역과 수신 측 기록을 대조하세요. 이 사례처럼 수신 측 증거가 없으면 수신 여부를 미확인으로 남기고 미수신 건수에서 제외하세요.

</aside>

임계값과 비교한 뒤에 표시용 점수를 반올림하세요. Elasticsearch 9.6.0에서 [합성 점수를 ES|QL로 두 번 조회했습니다](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff). 잠정 결과 한 건과 현재 점수가 없는 한 건을 따로 두니 89.996과 90이 남았습니다. 원점수로는 한 건만 90 이상이지만 소수 둘째 자리로 먼저 반올림하면 둘 다 해당합니다. 이 시험은 보고서의 집계 조건만 확인했습니다.

해당 건수가 그대로라면 같은 대상이 남았을까요? [별도 합성 기록 다섯 건](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/editorial-103/means-and-scores)에서 현재 점수가 없는 한 건과 임시 결과 한 건을 따로 뒀습니다. 나머지 세 건의 최초 점수와 현재 점수는 `a` 90→89, `b` 88→90, `c` 92→92였습니다. Elasticsearch 9.6.0 Basic에서 두 번 조회하니 90점 이상은 매번 두 건이었지만 `a·c`에서 `b·c`로 바뀌었습니다. 이 비교는 저장한 값으로 대상을 골랐습니다. 모델이나 경보 규칙은 실행하지 않았습니다.

| 결정 | 기준 |
| --- | --- |
| 언제와 누가 | "언제"는 bucket score, "누가"는 그 bucket의 influencer를 `influencer_score` 순으로 |
| 원인 후보 | 공통 IP가 프록시인지, 실제 요청 경로와 오류 시각이 맞는지 대조 |
| score | job 안에서의 상대적 위치. 변동이 크거나 데이터가 덜 들어온 구간에서는 점수가 낮아질 수 있음 |
| 당시 판단 검토 | 최초 점수, 규칙 실행 당시 점수와 임계값, 현재 점수를 구분. 당시 기록이 없으면 보류 |
| 낮은 score | 여러 job에서 같은 시각에 나오면 overall buckets로 같이 봄 |
| detector가 여러 개 | `detector_description`과 `detector_index`로 구분 |

## 참고 문서

- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
- [Anomaly score explanation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)
- [Get anomaly records (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
