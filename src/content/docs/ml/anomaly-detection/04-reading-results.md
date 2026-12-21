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
---

야간 당직 때 확인한 이상 점수가 다음 날 낮아졌습니다. 어제의 대응을 오탐으로 기록할까요? 먼저 어떤 기록이 있어야 당시 판단을 재현할 수 있을지 생각해 보세요.

:::note[기준]
Elasticsearch와 Kibana 9.x를 대상으로 2026년 12월 21일 공식 문서를 확인했습니다. [실습](../08-hands-on-lab/) 화면은 Elastic Cloud Hosted(ECH) 9.5.5, [ES|QL 조회](#esql로-결과-조회하기) 화면은 ECH 9.6.0입니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 점수가 저장된 결과를 읽는 실습과 새 점수를 생성하는 작업을 구분하세요. (2026-12-21)
:::

[핵심 판단](#key-takeaway)

## 결과의 세 종류

| 결과 | 뜻 | 주로 어디에 쓰나 |
| --- | --- | --- |
| bucket `anomaly_score` | 그 bucket 안의 record들이 얼마나 이상한지를 통계적으로 모아 정규화한 값입니다. detector가 여러 개면 전부 합쳐 하나로 요약합니다. | 전체 요약과 alert. "16:05에 시스템이 평소와 달랐다"를 알려 줍니다. |
| `record_score` | detector 하나, entity 하나가 얼마나 이상한지를 0~100으로 바꾼 값입니다. `detector_index`, `actual`, `typical`이 함께 남습니다. | 어떤 detector에서 무엇이 얼마나 벗어났는지 볼 때 |
| `influencer_score` | 그 entity가 이상에 얼마나 기여했는지입니다. 특정 detector에 묶이지 않습니다. | 여러 detector에서 공통으로 조사할 대상을 고를 때. 실제 장애 원인은 요청 기록과 대조합니다. |

Kibana Anomaly Explorer에서 timeline은 bucket score를, influencer swim lane과 Top influencers는 influencer score를, Anomalies 표는 record score를 씁니다.
그래서 같은 시점인데도 화면마다 숫자가 조금씩 다를 수 있습니다.

[bucket 시작 시각](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)이 결과의 `timestamp`입니다. 11:45 이상 12:00 미만인 15분 구간은 11:45로 표시합니다. 12:00에 발생한 이벤트는 다음 구간에 들어갑니다.

![Anomaly Explorer. 왼쪽에 clientip와 response.keyword별 Top influencers가, 오른쪽에 Overall과 client IP별 swim lane이 보입니다.](../../../../assets/ml-ad/explorer-overview.jpg)

위 화면은 [실습](../08-hands-on-lab/)에서 만든 job입니다. 왼쪽 Top influencers에서 client IP 하나(99점)와 응답코드 404(98점)가 눈에 띄고, 오른쪽 swim lane에서는 그 IP가 딱 한 시간대에만 빨갛게 나옵니다.
"언제"는 Overall 줄이, "누가"는 influencer가 알려 주는 셈입니다.

:::tip[조사 대상 고르기]
bucket score는 그 시간대 전체를 요약한 값이라 "누가"에 대한 답은 주지 않습니다. 원인 후보를 고를 때는 그 bucket의 influencer 결과를 `influencer_score` 순으로 보세요.
같은 IP가 여러 작업에 나타나도 공용 프록시일 수 있습니다. 요청 경로와 오류 시각을 대조하고, 한 작업에서만 잡힌 대상도 조사에 남겨 두세요.
[09장](../09-manufacturing-aiops/#같은-traceid가-여러-job에-나왔는지-확인)에서는 로그와 APM 결과에 같은 `trace.id`가 있는지 비교합니다.
:::

## Score가 정해지는 방식

모델은 먼저 관측값이 나올 확률을 계산하고, 확률이 낮을수록 score를 높게 줍니다.
score는 절대값이 아닙니다. 그 job이 지금까지 본 이상들 사이에서의 상대적인 위치이고, 100에 가까울수록 지금까지 본 것 중 가장 큰 이상이라는 뜻입니다.

처음 매겨지는 score에는 세 가지가 영향을 줍니다.

| 요인 | 내용 |
| --- | --- |
| single bucket impact | 해당 구간의 관측값이 나올 확률이 점수에 미친 영향입니다. 짧은 급등이나 급락에서 가장 큰 비중을 차지하는 경우가 많습니다. |
| multi-bucket impact | 현재 bucket과 직전 11개, 모두 12개 bucket을 같이 봅니다. 지금 값이 정상 범위 안이어도 직전 구간이 이상했다면 높게 나옵니다. Kibana에서는 점 대신 `+` 모양으로 표시됩니다. |
| anomaly characteristics impact | 이상이 얼마나 길고 큰지를 과거 평균과 비교합니다. 기본적으로 오래 이어지는 이상을 짧은 spike보다 높게 칩니다. 짧은 이상은 데이터 오류인 경우가 많기 때문입니다. |

![model bounds 안에서 움직이던 시계열에 한 bucket짜리 spike와 길게 이어지는 이상이 함께 나타난 개념도](../../../../assets/ml-ad/spike-vs-sustained.png)

score를 깎는 요인도 두 가지 있습니다.

- **high variance**: 원래 변동이 큰 시간대(매일 자정에 도는 배치 같은)는 model bounds가 넓어서 score가 낮아집니다.
- **incomplete bucket**. 예상보다 표본이 적으면 감점될 수 있습니다. 수집 지연인지 실제 요청이 줄었는지는 수신 기록을 확인합니다.

이 요인들은 record 결과의 `anomaly_score_explanation` field와, Kibana Anomalies 표에서 행을 펼치면 나오는 Anomaly explanation에서 볼 수 있습니다.

| field | 내용 |
| --- | --- |
| `anomaly_type` | `spike` 또는 `dip` |
| `anomaly_length` | 이상이 이어진 bucket 수 |
| `single_bucket_impact`, `multi_bucket_impact`, `anomaly_characteristics_impact` | 위 세 요인의 영향 |
| `high_variance_penalty`, `incomplete_bucket_penalty` | score를 깎는 요인이 적용됐는지 여부 |
| `typical_value`, `lower_confidence_bound`, `upper_confidence_bound` | typical 값과 95% 신뢰구간 |

![Anomalies 표에서 404 응답코드 행을 펼친 모습. actual 101, typical 1.17, record score 98.8이고, 오른쪽 Anomaly explanation에 Single bucket impact와 High variance interval: Yes가 표시됩니다.](../../../../assets/ml-ad/anomaly-explanation.jpg)

이 화면에서 404 응답은 실제 101건, 평소 값은 1.17건입니다. `High variance interval`은 `Yes`입니다. 이 표시만으로 감점 폭을 계산할 수는 없습니다.

## Renormalization

새 데이터가 들어와 과거 점수를 조정하는 과정을 [재정규화](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)라고 합니다. 더 큰 이상이 나타나면 과거 점수가 내려갈 수 있습니다. 조정 기간은 `renormalization_window_days`로 정합니다.
[record 결과](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 `initial_record_score`는 최초 값이고 `record_score`는 조회 시점 값입니다. bucket에서는 `initial_anomaly_score`와 `anomaly_score`를 비교합니다.

경보를 검토할 때는 작업 ID, 결과 종류, 구간 시작 시각, 탐지기 번호와 대상 값을 먼저 맞춥니다. [규칙 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에서 임시 결과를 포함했다면 구간 확정 뒤 결과가 사라질 수도 있습니다. 당시 임계값과 실행 시점의 점수를 남기지 않았다면 최초 점수만으로 규칙의 판단을 복원할 수 없습니다.

**같은 12건을 다시 센 결과**

ECH 9.6.0에서 [15분 급증](../02-bucket-span-and-data/)을 포함한 합성 지연값 4,032개를 5분 단위로 분석한 두 회차의 [원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)을 다시 집계했습니다. [입력과 요청](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/console.py)에서 `high_mean`으로 `latency_ms`를 봤습니다. 2026년 12월 16일 18:00 이상 19:00 미만(UTC)의 확정 결과를 시간순으로 정렬했습니다.
18:00, 18:05, 18:10의 실제 값은 각각 200, 207, 203ms였습니다. 두 회차 모두 최초 점수는 세 건 다 90.65였고 작업 종료 뒤에는 94.89, 94.89, 85.03이었습니다. 두 건은 오히려 올랐습니다. 점수는 소수 둘째 자리까지 표시했습니다.

반올림 전 점수가 90 이상인 결과는 최초 3/12건에서 종료 뒤 2/12건으로 줄었습니다. 75 이상이면 두 시점 모두 3/12건입니다. 두 회차의 건수 차이는 0건입니다. 실제 통지 수와 전달 여부는 확인하지 않았습니다. [핵심 판단](#key-takeaway)

대응 기록에는 최초·경보 당시·현재 점수와 실제 값, 평소 값을 함께 남기세요. 기록이 빠졌다면 오탐 판정을 보류하세요. 같은 원인이 반복되고 영향이 없다고 확인했을 때 [예외 처리](../05-noise-and-exceptions/)를 검토합니다.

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

score가 낮은 이상도 여러 job에서 같은 시각에 함께 나오면 의미가 있습니다. job 하나의 높은 score만 보지 말고, [overall buckets](../06-operations/#job을-나눴을-때-묶어-보기)로 동시에 나타나는 이상도 같이 보세요.

## Detector가 여러 개인 job 읽기

overall swim lane은 job 전체의 bucket score이고, influencer swim lane은 influencer score입니다. 서로 다른 결과에서 나온 값이라 같은 시간대라도 색과 숫자가 다를 수 있습니다. influencer swim lane을 더한다고 overall 값이 되지는 않습니다.

Top influencers에서 최댓값과 합계를 구분하세요. 한 번의 큰 이상과 여러 구간에 반복해서 등장하는 대상을 구분하려면 시간대별 결과를 엽니다.

탐지기가 여러 개인 작업에서는 [Anomalies 표](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)가 기본적으로 탐지기와 대상별로 심각도가 가장 높은 이상을 보여 줍니다. 같은 대상에서 더 낮은 점수의 이상도 확인하려면 `Interval`을 `Show all`로 바꾸세요.

![detector 3개짜리 job의 Anomalies 표. Detector 열에 detector_description이 그대로 보여서 어느 detector가 잡았는지 바로 구분됩니다.](../../../../assets/ml-ad/explorer-anomalies.jpg)

Detector 열에는 detector마다 적어 둔 `detector_description`("client IP별 URL 다양성", "응답코드별 요청 수", "전체 요청 급감")이 그대로 나옵니다. description이 없으면 이 자리에 function과 field 이름만 나와서, detector가 많을수록 알아보기 어렵습니다.

API로 볼 때는 record 결과의 `detector_index`로 detector를 구분합니다. `detector_index`는 `analysis_config`에 넣은 순서대로 0부터 매겨집니다.

## Kibana에서 보는 곳

| 화면 | 여기서 보는 것 |
| --- | --- |
| Machine Learning → Anomaly Detection → Anomaly Explorer | 여러 job의 전체 흐름. timeline swim lane, influencer swim lane, Top influencers, Anomalies 표, alert rule이 있다면 Alerts 패널 |
| Machine Learning → Anomaly Detection → Single Metric Viewer | 시계열 하나의 실제 값과 model bounds(95% 신뢰구간). 음영은 model plot을 켠 job에서만 보입니다. |
| Anomalies 표에서 행 펼치기 → Anomaly explanation | 이상 유형, 영향을 준 요인, score를 깎은 요인 |
| Anomalies 표 → Actions → Raw data | 그 구간의 원본 문서를 Discover에서 엽니다. |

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

[실습](../08-hands-on-lab/) 화면에서 이 쿼리는 확정된 record의 현재 점수를 10분씩 묶고 최댓값이 양수인 구간만 남깁니다. 같은 구간에 속한 낮은 점수는 보이지 않습니다. 첫 행만 보고 개별 경보를 재구성할 수 없습니다. 실습 화면은 단일 조회 기록입니다.

![Dev Tools Console에서 `.ml-anomalies` view query를 실행한 화면. 왼쪽이 query, 오른쪽이 결과이고 맨 위 행의 max_score가 98.8입니다.](../../../../assets/ml-ad/esql-ml-anomalies-view.jpg)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**나중에 낮아진 점수만으로 당시 대응을 오판으로 분류하지 마세요.**

더 큰 이상이 나타나면 과거 점수가 조정될 수 있습니다. 경보를 조사할 때 점수를 저장해 두고, 재검토할 때 해당 bucket의 실제 값과 평소 값을 함께 대조하세요.

</aside>

임계값과 비교한 뒤에 표시용 점수를 반올림하세요. Elasticsearch 9.6.0에서 [합성 점수를 ES|QL로 두 번 조회했습니다](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff). 잠정 결과 한 건과 현재 점수가 없는 한 건을 따로 두니 89.996과 90이 남았습니다. 원점수로는 한 건만 90 이상이지만 소수 둘째 자리로 먼저 반올림하면 둘 다 해당합니다. 이 시험은 보고서의 집계 조건만 확인했습니다.

| 결정 | 기준 |
| --- | --- |
| 언제와 누가 | "언제"는 bucket score, "누가"는 그 bucket의 influencer를 `influencer_score` 순으로 |
| 원인 후보 | 공통 IP가 프록시인지, 실제 요청 경로와 오류 시각이 맞는지 대조 |
| score | job 안에서의 상대적 위치. 변동이 큰 시간대와 덜 들어온 bucket은 낮게 나옴 |
| 당시 판단 검토 | 최초 점수, 규칙 실행 당시 점수와 임계값, 현재 점수를 구분. 당시 기록이 없으면 보류 |
| 낮은 score | 여러 job에서 같은 시각에 나오면 overall buckets로 같이 봄 |
| detector가 여러 개 | `detector_description`과 `detector_index`로 구분 |

## 참고 문서

- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
- [Anomaly score explanation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)
- [Get anomaly records (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
