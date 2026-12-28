---
title: "Elasticsearch ML 이상 탐지 job의 detector와 partition 설계"
description: "같은 기준선으로 비교할 대상과 각자 학습할 대상을 먼저 나눕니다. job을 만든 뒤 분석 함수, 분할 필드, bucket span을 바꾸려면 새 job이 필요합니다."
related:
  - ml/anomaly-detection/02-bucket-span-and-data
  - ml/anomaly-detection/03-memory-and-scale
  - ml/anomaly-detection/07-scenarios
sidebar:
  label: 01. Job 설계
  order: 1
tags: [anomalies]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

한 시간 동안 민수의 다운로드가 평소 10건에서 40건으로 늘고, 수진의 다운로드는 70건에서 40건으로 줄었다고 가정해 보세요. 두 사람의 합계는 여전히 80건입니다. 이번 시간의 건수도 둘 다 40건입니다.

민수의 급증을 찾으려면 사용자별로 과거 같은 시간대와 비교하세요. 다운로드 한 건이 문서 한 건이라면 [`high_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)에 `partition_field_name`을 `user.id`로 지정해 각자의 기준선을 만들 수 있습니다. 동료보다 유독 많이 받은 사람을 찾으려면 비슷한 일을 하는 사용자로 범위를 좁히고 `over_field_name`을 `user.id`로 지정하세요. 두 사람의 이번 건수만으로는 동료들의 평소 다운로드 수준을 알 수 없습니다.

:::note[기준]
자체 관리형 Elastic Stack과 Elastic Cloud Hosted의 9.6.0을 기준으로 합니다. Serverless는 다루지 않습니다. 지연·오류 기록은 Hosted에서, 다운로드 비교와 예측 기록은 로컬 Trial에서 얻었습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

구독표에서 이상 탐지와 시계열 예측은 Platinum과 Enterprise 항목입니다. 자체 구축 Platinum은 신규 고객에게 판매하지 않습니다. 작업 생성 권한과 ML 용량도 따로 확인하세요. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-26)
:::

[핵심 판단](#key-takeaway)

## 이 문제에 맞는 도구인가

공식 문서는 anomaly detection에 맞는 데이터의 조건으로 세 가지를 듭니다. 시계열 데이터여야 하고, 시스템이나 업무의 상태를 보여 주는 핵심 지표여야 하며, Elasticsearch에 있어서 datafeed로 실시간으로 읽을 수 있으면 가장 좋습니다([Getting started](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)).

먼저 고정 임계값 규칙이나 SLO로 같은 문제를 더 간단히 풀 수 있는지 살펴보세요.

| 상황 | 더 적합한 방법 | 이유 |
| --- | --- | --- |
| 경보 기준을 숫자로 정할 수 있다(디스크 사용률 90% 이상, 인증서 만료 7일 전) | 임계값 규칙 | 기준이 분명하면 학습이 필요 없고, 왜 울렸는지 설명하기도 쉽습니다. |
| 계약이나 규정에 판정 기준값이 명시돼 있다 | 임계값 규칙 | 명시된 값과 관측값을 직접 비교합니다. [anomaly score](../04-reading-results/#score가-정해지는-방식)는 과거 이상에 따라 달라져 기준값 초과 여부를 알려 주지 않습니다. |
| 사용자 영향 기준의 목표(가용성, 응답 시간)를 관리하고 싶다 | SLO | 목표 대비 error budget이 얼마나 빨리 줄어드는지(burn rate)로 판단하는 게 맞습니다. |
| 시간대와 요일에 따라 정상 값이 달라 고정값을 정할 수 없다 | anomaly detection | [학습에 쓴 기간](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)에 반복되는 패턴이 있는지 확인하세요. |
| entity가 많아서 사람이 entity마다 기준을 정할 수 없다(호스트 수백 대, 설비, 사용자) | anomaly detection | `partition`으로 entity마다, `over`로 집단 대비로 봅니다. |
| 드문 프로세스나 로그 유형을 찾고 싶다 | 이상 탐지 | 프로세스 이름처럼 이미 구분되는 값에는 [`rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)를 씁니다. 로그 본문만 있다면 [메시지 분류](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)로 유형을 묶은 뒤 드문 유형을 찾습니다. |
| 이제 막 수집을 시작해 과거 데이터가 부족하다 | 우선 임계값 규칙으로 감시 | 주기가 있다면 [3주를 넘는 데이터](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)로 시작해 [과거 사례를 검증](../02-bucket-span-and-data/#학습에-필요한-데이터-양)합니다. |
| 특정 사건이 한 번이라도 나오면 바로 알아야 한다(특정 에러 코드, 특정 계정 로그인) | 조건 rule | 한 건 발생 자체가 사건이라면 확률 모델이 필요 없습니다. |

기준이 명확한 사건에는 조건 규칙을 쓰고 평소와 다른 변화를 찾을 때는 이상 탐지를 함께 쓸 수 있습니다.
[09장](../09-manufacturing-aiops/)도 업무상 의미 없는 낮은 사용률은 custom rule로 걸러 내고, 그 위에서 평소와 다른 변화만 anomaly detection으로 봅니다.

첫 작업은 핵심 지표 하나로 시작하세요. 결과를 보고 다른 지표를 함께 볼지, 사용자별로 나눌지 결정하세요.

## 구성 요소

Anomaly detection은 시계열을 일정한 시간 단위(bucket)로 잘라 요약한 다음, 그 값이 과거 패턴에서 얼마나 벗어났는지를 확률로 따집니다.
학습 기간에 평일 기록밖에 없다면 주말까지 같은 패턴이 반복된다고 가정하지 마세요. 주말 기록도 확보한 뒤 과거 사건이 어떻게 나타나는지 확인하세요.

| 구성 요소 | 하는 일 | 알아 둘 점 |
| --- | --- | --- |
| datafeed | Elasticsearch에서 데이터를 읽어 작업에 넘깁니다. `query`로 대상을 고르고 `frequency`, `query_delay`, `aggregations`를 설정합니다. | [작업 하나에 datafeed를 최대 하나까지](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) 연결할 수 있습니다. |
| bucket span | 데이터를 요약하고 모델링하는 시간 단위입니다. [생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 기본값은 `5m`입니다. | 입력 간격과 필요한 경보 시점에 맞추세요. datafeed에서 날짜 히스토그램을 쓰면 `bucket_span`은 그 집계 간격의 정수배여야 합니다. |
| [detector](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | 분석 함수와 분할 기준을 정합니다. 평균을 구할 때는 `field_name`에 측정값 필드를 지정합니다. | `high_count`는 이벤트를 세므로 `field_name`을 생략합니다. |
| [influencer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) | 이상이 나타났을 때 조사할 필드입니다. 여러 탐지기에 공통으로 영향을 준 값을 찾는 데 씁니다. | 사용자 ID를 여기에만 넣어도 사용자별 기준선이 생기지는 않습니다. |
| 모델 | 과거 패턴을 학습한 기준선입니다. | 작업을 열어 둔 시간과 실제로 학습한 기간을 구분하세요. 처리한 데이터의 시각을 확인하세요. |

:::caution[작업을 새로 만들어야 하는 경우]
[작업을 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)할 때 정한 `bucket_span`과 분석 함수, 분할 필드는 나중에 바꿀 수 없습니다. 이 중 하나를 바꾸려면 작업을 복제하거나 새로 만들고 같은 과거 데이터로 다시 학습하세요.
[수정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)로 기존 detector의 설명과 `custom_rules`를 바꿀 수 있습니다. 이때는 0부터 시작하는 `detector_index`로 대상을 지정합니다.
예를 들어 지연 시간 대신 오류 수를 분석하려면 작업을 새로 만듭니다. 지연 시간을 계속 분석하면서 점검 시간만 예외로 처리하려면 기존 규칙이나 캘린더부터 확인하세요.
:::

## Job 유형과 wizard

Kibana에서 [작업 유형](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)을 고를 때는 어떤 기준으로 비교할지 먼저 정하세요. 저장할 설정은 `analysis_config.detectors`에서 확인합니다.

| 작업 유형 | 확인할 설정 | 사용할 때 |
| --- | --- | --- |
| Single metric | detector 한 개 | 지표 하나의 급증이나 급락을 찾을 때 |
| Multi-metric | 여러 지표를 함께 분석할 수 있습니다. 필드로 나누면 값마다 독립된 기준선이 생깁니다. | 같은 서비스의 지연과 오류를 함께 볼 때 |
| Population | `over_field_name`에 비교할 대상의 식별자를 지정합니다. | 비슷한 일을 하는 사용자 중 다운로드가 유난히 많은 사람을 찾을 때 |
| Advanced | detector별로 `by`, `over`, `partition`을 정하고 JSON을 확인합니다. | 응답 코드별로 건수를 세면서 유독 많은 종류의 URL을 요청한 IP를 찾을 때 |
| Categorization | 메시지를 범주로 묶고 `count`나 `rare`로 분석합니다. | 반복되는 로그의 빈도나 드문 패턴을 찾을 때 |
| Rare, Geo | 드문 값에는 `rare` 또는 `freq_rare`, 위치에는 `lat_long`을 씁니다. | 드문 값이나 평소와 다른 위치를 찾을 때 |

![Kibana 9.5.5에서 data view를 고른 뒤 나오는 job 유형 선택 화면. 위쪽에는 데이터에 맞는 preconfigured job이, 아래에는 wizard 7종이 보입니다.](../../../../assets/ml-ad/kibana-job-wizards.jpg)

각 마법사가 생성하는 필드는 버전별로 확인해야 합니다. [작업 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 각 detector의 함수와 분할 필드를 대조하세요.

<span id="detector를-1개-둘까-여러-개-둘까"></span>

## Detector 수를 정하는 기준

같은 요청의 지연 시간과 오류 여부를 원본에서 읽고 둘 다 15분 단위로 분석한다면 한 작업에 detector 두 개를 둘 수 있습니다. 오류 수만 5분 단위로 봐야 한다면 작업을 나누세요. 미리 집계한 값을 쓴다면 각 값이 몇 건을 대표하는지도 확인하세요. 일부 요청에 지연 시간이 빠지면 평균 지연 시간의 분모는 측정한 요청 수이고, 전체 요청의 오류율은 모든 요청을 분모로 씁니다.

![job 안에 detector 3개가 있고, 결과가 bucket, record, influencer 세 층으로 나오는 구조를 그린 개념도](../../../../assets/ml-ad/job-detector-structure.png)

### 같이 쓰는 것, 따로 쓰는 것

| 구분 | 항목 | 실제로 의미하는 것 |
| --- | --- | --- |
| job 단위 | datafeed(indices, query, aggregation, runtime field) | detector마다 다른 index나 다른 query 조건을 줄 수 없습니다. |
| job 단위 | `bucket_span` | detector마다 시간 해상도를 다르게 할 수 없습니다. |
| job 단위 | [`summary_count_field_name`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | 집계값이 대표하는 원본 관측 수를 담은 필드의 이름입니다. 모든 detector가 이 필드를 공유하며 `metric` 함수와 함께 쓸 수 없습니다. |
| job 단위 | `influencers` | 조사할 필드 목록은 공유합니다. [결과](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)에는 해당 구간의 이상에 통계적으로 유의한 영향을 준 값만 나옵니다. |
| job 단위 | `model_memory_limit`, 결과 index, model snapshot, calendar | 메모리 한도 하나를 detector들이 나눠 씁니다. calendar event도 job 안의 모든 detector에 걸립니다. |
| job 단위 | forecast | [공식 제약](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)에 따르면 `over_field_name`을 쓰는 작업과 `rare`, `time_of_day` 등의 함수가 있는 작업은 예측을 지원하지 않습니다. |
| detector마다 | `function`, `field_name`, `by`, `over`, `partition` | detector마다 다른 질문을 던질 수 있습니다. |
| detector마다 | `custom_rules`, `exclude_frequent`, `use_null` | 함수별 제약을 확인하세요. [`rare`와 `freq_rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)에서 관측값 조건은 쓸 수 없습니다. 시간 조건은 아래의 작업 생성 결과를 확인하세요. Elastic은 두 함수에 `exclude_frequent`를 함께 쓰지 않도록 권합니다. |

### 두 방식 비교

| 관점 | detector 1개짜리 job 여러 개 | detector 여러 개를 가진 job 1개 |
| --- | --- | --- |
| 결과 보기 | 여러 작업을 함께 보려면 [overall buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)로 작업별 점수를 결합합니다([06](../06-operations/#job을-나눴을-때-묶어-보기)). | [bucket 점수](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)로 이상 구간을 찾고 Anomaly Explorer에서 어떤 detector가 반응했는지 확인합니다. |
| 원인 찾기 | influencer가 job 안에서만 집계됩니다. | 한 작업에서 여러 detector에 공통으로 영향을 준 값을 조사할 수 있습니다. |
| 규모와 관리 | job 수만큼 관리할 대상이 늘어납니다. | 여러 지표의 datafeed와 캘린더를 한 번에 관리합니다. |
| 유연성 | 작업마다 bucket span, datafeed, 집계 방식과 캘린더를 따로 정합니다. | detector들이 이 설정을 공유합니다. |
| 변경 | 분석 함수를 바꿀 작업만 새로 학습합니다. | 탐지기 하나의 함수를 바꿔도 작업 전체를 새로 학습합니다. |
| 장애 영향 | 작업 하나를 중지해도 다른 작업은 별도로 관리합니다. ML 노드 장애는 여러 작업에 영향을 줄 수 있습니다. | 작업을 중지하면 모든 detector가 멈춥니다. [메모리 한도를 넘어](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) `hard_limit`에 이르면 새 대상의 모델을 만들지 않습니다. |

:::note[예측 결과에 어떤 지표가 들어갔는지 확인하려면]
용량 계획에 쓸 지표는 집단 분석과 별도 작업으로 분리하세요. [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)는 `over_field_name`이 있는 작업을 지원하지 않습니다. [실습](../08-hands-on-lab/)의 Elastic Cloud Hosted 9.5.5 혼합 작업은 예측이 끝났지만 당시 detector별 예측 문서 원본은 확인하지 못했습니다.

**672건으로 어느 시계열을 예측했는지 알 수 있을까요?** 로컬 9.6.0 Trial의 [첫 번째 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json)과 [두 번째 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)에서 각 작업은 같은 Web logs 샘플 14,074건을 읽었습니다. 예측 요청은 한 시간 단위로 7일입니다. 두 번 모두 집단 분석 단독은 HTTP 400, `low_count` 단독은 예측 문서 168건, 혼합 작업은 672건이었습니다.

혼합 작업은 응답 코드별 요청 수(0), 집단과 비교한 IP별 URL 종류 수(1), 전체 요청 수의 급감(2)을 분석했습니다. 이 기록의 `detector_index`는 이상 탐지 결과에 붙은 번호입니다. 예측 문서는 합계만 남았습니다. 네 시계열에 168건씩 있어도, 167건, 169건, 168건, 168건으로 나뉘어도 합계는 672건입니다. 둘 다 계산 예시입니다.

**24건이면 다음 날 하루를 모두 예측했을까요?** [별도 실험](https://github.com/Munsik/engineering-notes/tree/7f87c7f4f926fbdfa737292faea6613674696ec4/labs/editorial-103/forecast-and-limits)에서는 자체 관리형 9.6.0 노드 두 대에서 한 번씩 가상 호스트 두 개의 168시간치 관측값 336건으로 24시간 예측을 요청했습니다. 두 번 모두 혼합 작업의 예측 문서 24건은 전체 평균(detector 0)에서만 나왔습니다. 집단 분석(detector 1)은 0건이었고 집단 분석 단독 작업은 HTTP 400을 반환했습니다.

혼합 작업과 평균 단독 작업 모두 마지막 입력 시각인 2026년 1월 7일 23시부터 8일 22시까지 예측했습니다(UTC). 8일에 필요한 24개 구간 중 23개만 있고 23시가 빠졌습니다. 이 실험으로 앞선 672건의 구성을 복원할 수는 없습니다.

작업을 분리한 뒤에도 같은 `forecast_id`의 예측 문서를 detector와 시계열별로 나누세요. 필요한 시각 목록과 실제 `timestamp`를 대조하고, 빠지거나 중복된 구간이 있으면 용량 계획에 반영하기 전에 확인하세요.

[예측 기간만 바꿔 다시 시험했습니다](https://github.com/Munsik/engineering-notes/tree/b7b9c79ae4aa55d10c129bb453689c947e81e0a3/labs/editorial-103/window-and-forecast). 자체 관리형 9.6.0 Trial에서 같은 336건으로 전체 평균만 학습한 작업을 둘로 나눠 각각 24시간과 25시간을 요청했습니다. 두 회차 모두 25시간을 요청했을 때만 8일 23시까지 채웠습니다. 예측은 [마지막으로 처리한 기록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)에서 시작합니다. 필요한 마지막 시각과 대조해 기간을 정하세요. 이 시험은 예측 오차를 측정하지 않았습니다.

3주 뒤에 예측값과 실측값을 대조하려면 예측 기간(`duration`)과 결과 보관 기간(`expires_in`)을 따로 정하세요. 작업을 연 상태에서 예측을 요청하고 요청 조건과 `forecast_id`를 기록하세요.

[보관 기간만 바꾼 시험](https://github.com/Munsik/engineering-notes/tree/c230d7dda3e3ad494ca220bfab5011669dbc700b/labs/editorial-103/payload-and-expiry)에서는 같은 336건으로 평균을 학습한 두 작업에 모두 24시간 예측을 요청했습니다. 자체 관리형 9.6.0 Trial에서 두 번 모두 작업마다 시간별 예측값이 24개 나왔습니다. 결과의 만료 예정 시각은 기본 설정에서 생성 14일 뒤, `expires_in`을 `30d`로 지정했을 때는 30일 뒤였습니다. 3주 뒤 검토 일정에 맞는 쪽은 후자입니다. 실제 삭제 시각은 확인하지 않았습니다.

개인과 집단 중 어떤 기준으로 비교할지는 [핵심 판단](#key-takeaway)에서 확인하세요.
:::

**한 번의 급증에서 나온 이상 기록 두 건** ECH 9.6.0에서 14일치 합성 데이터 4,032건을 15분 단위로 분석했습니다. 급증 구간의 5분 간격 표본 세 개에서 지연 시간은 200, 207, 203ms였고 오류는 매번 26건이었습니다. `high_mean`으로 지연만 분석한 작업에는 평균 203.33ms인 기록 한 건이 남았습니다. 오류도 분석한 작업에는 지연(detector 0)과 표본당 평균 오류 26건(detector 1)이 각각 기록됐습니다. 해당 한 시간의 확정 기록은 두 차례 모두 각각 4건과 5건이었습니다.

record 수가 많을 때는 같은 시각에 어떤 지표가 함께 반응했는지 먼저 보세요. 이 합성 데이터에서 두 지표가 함께 급증한 사건은 한 번입니다. 장애 건수를 셀 때는 같은 대상과 시간의 결과를 묶고, 원인 분석에는 detector별 값을 남깁니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

### 판단 기준

| 상황 | 권장 |
| --- | --- |
| 같은 서비스나 호스트의 지표에 같은 입력과 bucket span을 쓸 수 있을 때 | 한 job에 detector 여러 개. [APM 시나리오](../07-scenarios/#apm-서비스-핵심-지표-4종)가 좋은 예입니다. |
| 지표마다 맞는 bucket span이 다를 때(예: rare는 짧게, 추세성 지표는 길게) | job을 나눕니다. |
| 한 detector만 집계 입력이 필요하거나 집계값마다 필요한 건수 필드가 다를 때 | 원본을 함께 읽을 수 없다면 작업을 나누고 각 작업의 건수 필드를 확인하세요. |
| 예측할 지표와 population 분석 대상이 모두 있을 때 | 예측할 지표는 별도 작업으로 분리합니다. 예측 완료 상태만으로는 필요한 시계열이 포함됐는지 알 수 없습니다. |
| 지표마다 별도 query가 필요할 때 | 작업을 나눕니다. index만 다르다면 [한 datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)의 `indices`에 여러 index를 지정할 수 있습니다. |
| alert를 받는 팀이나 심각도 기준이 다를 때 | job을 나누거나 job group으로 묶어 관리합니다. |
| 분할 필드의 고유 값이 많을 때 | 동료 간 비교가 목적이면 집단 분석을 검토하세요. 개인별 기준선이 필요하면 사용자 그룹별로 작업을 나눌 수 있습니다. |

여러 영역의 job을 이 기준으로 나누고 group으로 다시 묶은 예는 [09장 결정 기록](../09-manufacturing-aiops/#결정-기록)에 있습니다.

:::tip
[중복 detector](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)는 작업 생성 오류를 일으킵니다. `function`, `field_name`, `by_field_name`, `over_field_name`, `partition_field_name` 조합을 비교하세요.
`detector_description`에는 조사할 지표를 적으세요. [이상 record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)의 `detector_index`를 해당 작업의 detector 목록과 대조하면 어느 detector가 결과를 냈는지 확인할 수 있습니다. 번호는 0부터 시작합니다.
:::

## partition, by, over

[detector 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에서 독립된 기준선을 둘 단위와 그 안에서 구분할 값을 정하세요.

| 설정 | 역할 | 예 | 주의할 점 |
| --- | --- | --- | --- |
| `partition_field_name` | 분석 자체를 나눕니다. 값마다 완전히 독립된 baseline을 가집니다. | 응답코드별 건수, host별 CPU iowait | [고유 값이 많으면](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) 필요한 메모리가 늘어납니다. |
| `by_field_name` | 분석할 값을 구분합니다. `over` 없이 `high_count`에 쓰면 값별로 과거 건수와 비교합니다. | 사용자별로 나눈 뒤 `file.extension`을 지정하면 민수가 받은 PDF 건수를 민수의 평소 PDF 다운로드 건수와 비교합니다. | 함수에 따라 `over`도 필요합니다. |
| `over_field_name` | 집단의 과거 행동에서 학습한 기준선과 각 대상을 비교합니다. | 다른 client보다 URL을 유독 많이 훑는 IP, 다른 고객보다 구매액이 큰 고객 | 집단 분석은 예측을 지원하지 않습니다. cardinality가 10보다 작으면 잘 맞지 않을 수 있습니다. |

![왼쪽은 호스트별 기준선, 오른쪽은 한 구간의 클라이언트별 관측값을 보여 줍니다. 집단의 기준선은 시간에 걸쳐 학습합니다.](../../../../assets/ml-ad/partition-vs-over.png)

오른쪽 막대는 한 구간의 관측값입니다. `over`는 그 구간의 순위만으로 이상을 판정하지 않습니다. [시간에 걸쳐 학습한 집단의 패턴](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)과 client-17의 값을 비교합니다.

[`rare`와 `freq_rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)에서는 `by`로 드문 값을, `over`로 비교할 대상을 지정합니다. 두 함수 모두 `by`가 필요합니다. `rare`는 `over`를 생략하면 시간에 걸쳐 드물게 나타나는 값을 찾습니다. `freq_rare`에는 `over`도 필수입니다.

예를 들어 `by`를 응답 코드, `over`를 클라이언트 IP로 정하세요. 집단에서 드문 코드 한 종류가 한 구간에 같은 IP에서 20번 나왔다면 `rare`는 한 종류를, `freq_rare`는 20회를 셉니다. 이 숫자만으로 anomaly score를 알 수는 없습니다.

[드문 값의 학습](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)에는 일반적인 데이터에서 최소 20개 구간이 필요합니다. 15분씩 20개면 5시간입니다. [집단 분석에서는 구간별 참여자 수에 따라 더 빨리 학습할 수도 있습니다](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting). 5시간 뒤에 경보가 나온다는 뜻은 아닙니다. 특정 코드가 처음 나타날 때부터 대응해야 한다면 그 코드를 직접 확인하는 규칙을 두세요.

[희귀 함수 안내](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)는 조건이 있는 규칙을 지원하지 않는다고 설명하지만, [작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 `applies_to`에는 시간 조건을 허용하는 예외가 있습니다. [자체 관리형 9.6.0 Trial에서 확인했습니다](https://github.com/Munsik/engineering-notes/tree/f72ed2c811cf76d6b420bf588a6972df3c677563/labs/editorial-103/rules-and-short-files). 같은 5분 구간에 응답 코드를 `by`, IP를 `over`로 두고 `skip_result` 규칙을 추가했습니다. `actual > 1`이면 `count` 작업만 생성됐고 `rare`와 `freq_rare`는 HTTP 400을 반환했습니다. 추가 시험 두 번에서 `time > 1`로 바꾸자 세 작업 모두 생성됐습니다. 이 값은 조건의 허용 여부를 확인하기 위한 예시입니다. 실제로 결과가 제외되는지는 시험하지 않았습니다.

[집단 분석](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)은 집단 안의 행동이 대체로 비슷한 경우에 적합합니다. 행동이 크게 다른 사용자를 한데 묶으면 효과가 떨어질 수 있습니다. 이때는 datafeed의 query로 비교 대상을 좁히거나 `partition`으로 집단을 나누세요.

[`use_null`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 기본값은 `false`입니다. `true`로 바꾸면 `by`나 `partition` 값이 없는 데이터도 별도 시계열로 분석합니다.

[`by`, `count`, `over`](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)라는 필드 이름은 `by_field_name`과 `over_field_name`에 쓸 수 없습니다. [Kibana 마법사](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)는 분할 필드의 고유 값이 1,000개를 넘으면 메모리 사용량을 경고합니다. `over`의 고유 값이 10개 미만이면 비교 대상으로 적절한지 확인하라는 안내가 나옵니다.

## Influencer

[Elastic의 권장 사항](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)은 보통 세 개 이내에서 시작하는 것입니다. 필드가 늘면 해석할 결과가 많아지고 분석 부하도 조금 늘어납니다.

처음 예에서 `high_count`로 전체 다운로드를 세고 `user.id`를 [`influencers`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)에만 넣으면 분석 대상은 여전히 전체 80건입니다. 민수의 다운로드가 10건에서 40건으로 늘어난 시점을 찾으려면 detector의 `partition_field_name`에 `user.id`를 지정하세요.

[합성 다운로드 기록](https://github.com/Munsik/engineering-notes/tree/ec7ed0cbb70c20b4269c04e19328614ac64eb23f/labs/editorial-103/counters-and-partitions)으로 두 설정을 비교했습니다. 14일 동안 매시간 A는 10건, B는 70건을 받았고 다음 한 시간에는 각각 40건을 받았습니다. 두 작업 모두 `user.id`를 조사 필드로 두고 한쪽만 사용자별로 나눴습니다.

급증한 시간까지만 입력하자 두 작업 모두 26,960건을 처리했지만 해당 시간의 확정 이상 기록은 없었습니다. 평소와 같은 한 시간을 덧붙이고 datafeed 종료 시각도 한 시간 늦춰 27,040건을 처리하자 두 작업 모두 급증한 시간의 확정 버킷에 80건을 집계했습니다. 전체를 분석한 작업에는 이상 기록이 없었고, 사용자별로 나눈 작업에만 A의 기록 한 건이 남았습니다. 실제 값은 40건, 모델의 평소 값은 약 10.01건이었습니다.

두 조건을 각각 두 번 확인했습니다. 마지막 시간에 이상 기록이 없으면 먼저 그 시간의 확정 버킷이 있는지 확인하세요. 관측값과 종료 시각을 함께 바꿨으므로, 종료 시각만 늦춰도 같은 결과가 나올지는 알 수 없습니다.

[조사할 필드](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)가 detector에 없어도 됩니다. datafeed의 query를 쓰면 해당 필드와 detector 필드가 같은 문서에 있어야 합니다. 집계를 쓰면 조사할 필드를 집계 결과에 포함하세요. 서로 다른 index에서 두 필드를 가져올 때는 양쪽의 시간 필드 이름도 같아야 합니다.
필요하면 datafeed의 [`runtime_mappings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)로 조사할 필드를 만들 수 있습니다.

서로 다른 job의 결과를 같은 influencer 값(`trace.id`)으로 이어서 원인을 좇는 설계는 [09장 Influencer와 상관 분석](../09-manufacturing-aiops/#influencer와-상관-분석)에 정리했습니다.

[Influencer 결과](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)는 특정 값이 있는 데이터를 빼고 다시 평가해 그 값이 이상에 얼마나 기여했는지 보여 줍니다. 예를 들어 한 호스트의 요청을 빼니 지연이 줄었다면 그 호스트의 요청부터 조사하세요. 요청이 몰렸는지, 그 호스트가 호출한 서비스에서 응답이 늦었는지는 요청 기록을 봐야 구분할 수 있습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**한 고객의 사용량이 급증했는지는 그 고객의 과거 사용량을 기준으로 판단하세요.**

운영자는 해당 시간의 확정 버킷을 먼저 확인하세요. 없으면 판단을 미룹니다. 고객별로 나눈 작업의 이상 기록에서 실제 값(`actual`)과 평소 값(`typical`)을 대조하세요. 다운로드 예시에서는 A가 40건을 받았고 평소 값은 약 10.01건이었습니다. 다른 고객의 사용량이 그만큼 줄면 전체 합계는 그대로입니다. 비슷한 일을 하는 사람들 중 유독 많이 쓴 사람을 찾을 때는 집단을 기준으로 삼으세요. 예측도 필요하면 대상 지표를 별도 작업으로 분리하고 시계열별 시작과 끝을 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 도구 고르기 | 정상 범위를 숫자로 정할 수 있거나 규정이 있으면 임계값 rule, 사용자 영향 목표는 SLO, 시간대와 entity마다 정상이 다르면 anomaly detection |
| 시작 | 핵심 지표 하나로 single metric job부터 |
| 작업을 다시 만드는 기준 | 분석 구간, 함수, 분할 필드나 influencer를 바꾸면 다시 학습. 설명과 예외 규칙은 기존 detector에서 수정 |
| detector 묶기 | 같은 서비스의 지표에 입력과 분석 구간을 공유할 수 있으면 한 작업. bucket span, datafeed, aggregation, forecast, alert 정책이 다르면 나눔 |
| 나누는 방식 | 독립된 기준선은 `partition`, 분석할 값의 구분은 `by`, 집단과 비교할 대상은 `over` |
| influencer | 보통 세 개 이내에서 시작해 조사에 필요한 필드를 추가하고 메모리와 결과 건수를 비교 |
| detector 설명 | 결과를 구분하기 쉽도록 생성 시 `detector_description`에 지표 이름을 적는 것을 권장 |

## 참고 문서

- [Job types](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Performing population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
