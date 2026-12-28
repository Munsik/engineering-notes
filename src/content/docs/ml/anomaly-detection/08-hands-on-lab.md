---
title: "Kibana 샘플 웹 로그로 Elasticsearch 이상 탐지 실습하기"
description: "Kibana 샘플 웹 로그로 탐지기 세 개를 묶은 작업과 개별 작업을 비교합니다. 룰과 캘린더를 따로 시험하고 결과와 통지 기록을 구분합니다."
related:
  - ml/anomaly-detection/04-reading-results
  - ml/anomaly-detection/05-noise-and-exceptions
  - ml/anomaly-detection/07-scenarios
sidebar:
  label: 08. 실습
  order: 8
tags: [anomalies]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

Kibana 샘플 웹 로그에서 특정 구간의 이상을 제외하려고 합니다. 같은 구간에 룰과 캘린더를 각각 적용하면 어느 결과가 사라질까요? 비교할 수 있도록 변경 전 결과부터 저장하세요.

:::note[기준]
Elasticsearch와 Kibana 9.x를 다룹니다. 2026년 12월 27일에 독립된 로컬 9.6.0 체험판 환경 두 곳에서 Web logs를 한 번씩 새로 설치했습니다. 아래 수치는 두 환경의 [실행 계획](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/PLAN.md)과 [원본 기록](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)을 대조한 결과입니다. Lab 5와 8의 별도 합성 시험은 Web logs와 다른 입력을 썼습니다.

이전 Elastic Cloud Hosted 9.5.5 실습의 Lab 3·7 원 응답은 남아 있지 않습니다. 여기서는 9.6.0 기록만 수치 비교에 씁니다. Kibana 화면 조작과 실제 통지는 이번 반복 범위에서 제외했습니다. [ES|QL `.ml-anomalies` view](../04-reading-results/#esql로-결과-조회하기)로 조회하는 방법은 04장을 참고하세요.

[자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)에서 이상 탐지 작업과 Lab 6의 이상 탐지 알림 규칙은 Platinum·Enterprise에 포함됩니다. [활성 체험판](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)으로도 ML을 실습할 수 있습니다. 샘플을 볼 권한과 작업을 만들 권한은 따로 확인하세요.

[실습용 Console 명령](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[핵심 판단](#key-takeaway)

## 준비

- 격리된 실습 환경의 Kibana Dev Tools Console에서 실행하세요. [datafeed 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)에는 클러스터의 `manage_ml`과 샘플 index의 `read` 권한이 필요합니다.
- Kibana에서 [샘플 Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)(`kibana_sample_data_logs`)를 추가하세요. 비교가 끝날 때까지 [처음 설치한 샘플](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)을 유지하세요. 설치 날짜에 따라 로그 시각이 달라집니다.
- 샘플에는 미래 시각의 로그도 있습니다. datafeed를 시작할 때 No end time 대신 `end`로 종료 시각을 지정하세요.
- 먼저 Kibana 샘플 작업 3개를 만드세요(Lab 1). 같은 항목을 작업 하나로 분석한 뒤(Lab 2) 결과를 비교하세요(Lab 3).
- 이 페이지의 Dev Tools 요청은 저장소의 [`labs/anomaly-detection/hands-on-lab.console`](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)에 순서대로 모아 두었습니다. 요청을 하나씩 실행하세요. Lab 2의 종료 시각과 Lab 5의 점검 일정은 아래 설명에 맞춰 바꾸세요.

:::note[Elastic Stack 9.6 이상, Elastic Cloud Serverless]
Elastic Stack 9.6 이상과 Serverless에서는 Lab 3의 [버킷·레코드·기여도 결과](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)는 [ES|QL `.ml-anomalies` 뷰](../04-reading-results/#esql로-결과-조회하기)로도 조회할 수 있습니다. `.ml-anomalies*`에 대한 `read` 권한이 필요합니다. 작업 통계는 `_stats`, 여러 작업을 합친 버킷은 `overall_buckets` API로 확인하세요.
:::

## Lab 0. 데이터 확인

```json
GET kibana_sample_data_logs/_search
{
  "size": 0,
  "aggs": {
    "min_t": { "min": { "field": "timestamp" } },
    "max_t": { "max": { "field": "timestamp" } },
    "codes": { "cardinality": { "field": "response.keyword" } },
    "ips":   { "cardinality": { "field": "clientip" } },
    "urls":  { "cardinality": { "field": "url.keyword" } }
  }
}
```

이 집계의 `min_t`와 `max_t`는 index 전체에서 구합니다. Lab 2의 datafeed는 `event.dataset`이 `sample_web_logs`인 문서만 읽습니다. 처리 건수를 비교할 때는 원본에도 같은 필터와 시간 범위를 적용하세요. cardinality 값은 Lab 2에서 메모리를 가늠할 때 씁니다.

두 환경에서 필터에 맞는 문서는 각각 14,074건이었습니다. 전체 index에서 약 61일 동안 응답 코드 3종, 클라이언트 IP 1,001개, URL 448개가 나왔습니다.

[실험 코드](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/run.py)는 이전 설치 시각에 맞춰 격리된 샘플의 `@timestamp`를 14일 앞당겼습니다. 원본에서 `timestamp`를 읽으려던 첫 요청은 HTTP 400으로 중단됐습니다. `@timestamp`를 읽고 숫자와 문자열을 구분하도록 고친 뒤 새 환경 두 곳에서 처음부터 반복했습니다. 직접 실습할 때는 날짜를 옮기지 말고 자신의 `min_t`와 `max_t`를 쓰세요. 요청과 응답은 두 곳에 남아 있습니다([환경 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/requests.json) · [환경 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/requests.json)).

## Lab 1. Kibana 샘플 job 3개 만들기

1. Machine Learning에서 새 작업을 만들고 데이터 뷰 `kibana_sample_data_logs`를 선택하세요.
2. 미리 구성된 작업에서 Kibana sample data web logs를 고르세요. 작업을 만들 때 분석 기간을 Lab 2와 맞출 수 있도록 datafeed의 자동 시작 여부를 확인하세요.
   - `low_request_rate`: `low_count`
   - `response_code_rates`: `count`, partition `response.keyword`
   - `url_scanning`: `high_distinct_count` over `clientip`
   - 작업 3개 모두 1시간 단위로 분석합니다.
3. 작업 세 개와 피드 세 개를 확인하세요. `url_scanning`은 IP별로 서로 다른 `url.keyword`를 셉니다. datafeed를 아직 시작하지 않았다면 Lab 2에서 구한 시작·종료 시각으로 세 작업을 열고 피드를 실행하세요.

두 환경에서는 Kibana 샘플 모듈로 작업을 만들었습니다([환경 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e4-sample-jobs.json) · [환경 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e4-sample-jobs.json)). `low_request_rate`만 `summary_count_field_name: doc_count`를 써서 집계된 1,216행을 처리했습니다. 나머지 둘은 각각 14,074건을 처리했습니다.

## Lab 2. Advanced job 하나에 detector 3개

작업 하나에서 탐지기 3개로 같은 로그를 분석합니다.
첫 번째 탐지기는 응답 코드별로 기준을 따로 잡습니다(`partition`). 두 번째는 각 클라이언트 IP를 전체 집단과 비교하고(`over`), 세 번째는 전체 요청 수의 감소를 살핍니다.

먼저 [모델 메모리 추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)에 넣을 값을 구합니다. Lab 0에 datafeed와 같은 필터를 적용한 뒤 응답 코드와 IP의 전체 기간 고유 개수를 각각 `<codes>`와 `<ips>`에 넣으세요.
두 필드는 모두 influencer이기도 합니다. 같은 데이터를 UTC 기준 1시간씩 나눠 각 시간대의 고유 개수를 구하고, 필드마다 가장 큰 값을 `<hourly_codes>`와 `<hourly_ips>`에 넣으세요. [cardinality 집계](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation)는 근삿값을 반환합니다.

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "1h",
    "detectors": [
      { "function": "count", "partition_field_name": "response.keyword" },
      { "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" },
      { "function": "low_count" }
    ],
    "influencers": ["clientip", "response.keyword"]
  },
  "overall_cardinality":    { "response.keyword": <codes>, "clientip": <ips> },
  "max_bucket_cardinality": { "response.keyword": <hourly_codes>, "clientip": <hourly_ips> }
}
```

두 환경에서 응답 코드와 IP의 전체 고유값 수는 각각 3과 1,001, 시간당 최대는 3과 41이었습니다. 추정값은 `16mb`였습니다. 아래의 `64mb`는 이 실습에 지정한 한도입니다. 자신의 추정값과 노드 여유를 확인한 뒤 작업과 datafeed를 만드세요.

[datafeed 시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)는 `start`를 포함하고 `end`를 제외합니다. Lab 0에서 얻은 밀리초 정수로 아래 두 자리를 채우세요. 시작은 `min_t.value`이고 종료는 `max_t.value`에 1밀리초를 더한 값입니다. 마지막 로그와 시각이 같은 문서를 모두 포함하려는 것입니다.

```json
PUT _ml/anomaly_detectors/lab-weblogs-advanced
{
  "description": "실습: 샘플 module의 세 관점을 detector 3개로 묶은 advanced job",
  "groups": ["lab"],
  "analysis_config": {
    "bucket_span": "1h",
    "detectors": [
      { "detector_description": "응답코드별 요청 수",
        "function": "count", "partition_field_name": "response.keyword" },
      { "detector_description": "client IP별 URL 다양성 (population)",
        "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" },
      { "detector_description": "전체 요청 급감",
        "function": "low_count" }
    ],
    "influencers": ["clientip", "response.keyword"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "timestamp" },
  "model_plot_config": { "enabled": false },
  "results_index_name": "lab-weblogs-advanced"
}

PUT _ml/datafeeds/datafeed-lab-weblogs-advanced
{
  "job_id": "lab-weblogs-advanced",
  "indices": ["kibana_sample_data_logs"],
  "query": { "bool": { "filter": [ { "term": { "event.dataset": "sample_web_logs" } } ] } }
}

POST _ml/anomaly_detectors/lab-weblogs-advanced/_open

POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_start
{ "start": "<min_t.value>", "end": "<max_t.value + 1>" }
```

datafeed가 멈추고 작업이 닫히면 세 샘플 작업과 같은 시간대의 결과를 비교하세요. `low_request_rate`는 집계값을 받으므로 처리한 입력 행 수를 원본 로그 수와 바로 대조할 수 없습니다.

:::tip[추정값과 실제 사용량]
두 환경 모두 작업이 닫힌 뒤 [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)에 처리 건수 14,074, 메모리 상태 `ok`가 표시됐습니다. `model_bytes`와 `peak_model_bytes`가 모두 25,034,752바이트였고 표시 한도는 67,108,864바이트였습니다([환경 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e2-lab2.json) · [환경 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e2-lab2.json)). 추정값은 실제 최고치보다 작았습니다. 종료 시점만으로 실행 중 상태 변화를 알 수는 없습니다.
:::

통합 작업은 ID `lab-weblogs-advanced` 또는 그룹 `lab`으로, 샘플 작업은 각 작업의 ID로 찾으세요. `lab-weblogs-advanced` 설정에서 탐지기 번호를 적어 두세요. 0은 응답 코드별 요청 수, 1은 IP별 URL 다양성, 2는 전체 요청 감소입니다.

## Lab 3. 결과 조회와 비교

```json
# job 상태와 model memory
GET _ml/anomaly_detectors/lab-weblogs-advanced/_stats

# record: detector_index로 어느 detector가 잡았는지 구분 (0, 1, 2)
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/records
{ "record_score": 50, "exclude_interim": true, "sort": "record_score", "desc": true, "page": { "size": 10 } }

# 여러 detector에서 이상에 기여한 값을 찾아 조사 대상을 좁힙니다.
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/influencers
{ "influencer_score": 50, "sort": "influencer_score", "desc": true, "page": { "size": 10 } }

# 비교 1: advanced job 하나의 bucket score
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/buckets
{ "anomaly_score": 50, "exclude_interim": true, "sort": "anomaly_score", "desc": true, "page": { "size": 5 } }

# 비교 2: 샘플 job 3개를 overall buckets로 묶어 보기
GET _ml/anomaly_detectors/low_request_rate,response_code_rates,url_scanning/results/overall_buckets
{ "top_n": 1, "overall_score": 50, "exclude_interim": true }
```

먼저 `_stats`에서 `model_size_stats.memory_status`가 `ok`인지, `data_counts.processed_record_count`가 예상과 맞는지 보세요.

Lab 4와 5에서 레코드가 사라졌는지 확인하려면 [레코드 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)를 한 번 더 하세요. 위 레코드 요청은 50점 이상 중 최대 10건만 보여 줍니다. 각 작업이 닫히면 같은 분석 구간에서 `exclude_interim: true`를 유지하고 `record_score`를 빼세요. `page.from`을 0부터 10씩 늘려 모든 페이지를 저장하세요. 수집한 건수가 응답의 `count`와 맞는지 확인하고, 점수가 50점 아래로 내려간 사례와 레코드 자체가 없어진 사례를 구분하세요.

두 환경에서 Lab 2의 확정 레코드는 각각 118건이었습니다. 점수 조건을 뺀 뒤 12페이지를 모두 저장했습니다([환경 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e3-results.json) · [환경 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e3-results.json)). 두 환경 모두 상위 두 건은 2027-01-16 12:00 UTC에 시작한 한 시간에 나왔습니다.

| 탐지기와 대상 | actual | typical | 레코드 점수 |
| --- | ---: | ---: | ---: |
| 1 · IP 하나의 URL | 88 | 1 | 99.62 |
| 0 · 404 응답 | 101 | 약 1.17 | 98.81 |

탐지기 1의 값은 해당 레코드의 `causes[0]`에서 읽었습니다. 기여도 상위 두 값도 같은 IP와 404였습니다. 두 점수는 반올림하면 각각 99.62점과 98.81점입니다. 이 IP가 404 응답 101건을 모두 받았을까요?

같은 한 시간의 원본 로그에서 해당 IP의 고유 URL 수를 집계한 값은 88이었습니다. 404로 거른 뒤 IP별로 세니 해당 IP가 100건, 다른 IP가 1건이었습니다. 이 결과만으로 스캐닝으로 단정하지 마세요. 전체 요청은 시간당 중앙값 6건보다 많은 124건이었고, 이 구간에는 감소를 찾는 탐지기 2의 레코드가 없었습니다.

샘플 작업 세 개의 [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)는 작업별 최고 버킷 점수 중 상위 `top_n`개의 평균을 씁니다. `top_n`을 1, 2, 3으로 바꾸자 두 환경 모두 50점 이상인 구간이 각각 3개, 2개, 1개였습니다. 평균이 50점 이상이어도 모든 작업이 50점 이상일 필요는 없습니다.

기여도와 버킷은 각각 전체 222건과 1,460건 중 상위 100건씩만 저장했습니다. [04장](../04-reading-results/)을 참고해 Anomaly Explorer에서도 같은 작업과 기간을 선택하세요.

## Lab 4. 필터와 맞춤 규칙

Lab 3에서 조사할 레코드마다 시각·탐지기·대상을 기록하세요. 어느 레코드가 빠질지 먼저 예측하세요. 탐지기 0에서 실제 요청 수가 20건이면 아래 룰에 걸릴까요?

룰 하나를 시험할 때마다 Lab 2의 설정으로 새 작업과 datafeed를 만드세요. ID와 결과 index를 바꾸고 캘린더가 연결되지 않았는지 확인하세요. 아직 작업을 열거나 datafeed를 시작하지 마세요. 아래 예시에서 중지와 닫기 요청은 건너뛰고 `_update`와 `_open`에 새 작업 ID를 쓰세요. `_update`의 `detectors` 배열에는 시험할 탐지기 하나만 남기세요.

```json
# 원래 그런 줄 아는 client를 filter list로 등록
PUT _ml/filters/lab-trusted-clients
{ "description": "알려진 정상 client", "items": ["<정상 IP 1>", "<정상 IP 2>"] }

# datafeed를 멈추고 job을 닫은 뒤 고칩니다
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close

# detector 0(응답코드별 count): 20건 미만이면 결과 생략
# detector 1(population): 정상 client는 결과 생략 (over field scope)
POST _ml/anomaly_detectors/lab-weblogs-advanced/_update
{
  "detectors": [
    { "detector_index": 0,
      "custom_rules": [ { "actions": ["skip_result"],
        "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 20 } ] } ] },
    { "detector_index": 1,
      "custom_rules": [ { "actions": ["skip_result"],
        "scope": { "clientip": { "filter_id": "lab-trusted-clients", "filter_type": "include" } } } ] }
  ]
}

POST _ml/anomaly_detectors/lab-weblogs-advanced/_open
```

작업의 탐지기 설정에서 시험할 탐지기에만 맞춤 룰이 있는지 확인하세요([05장](../05-noise-and-exceptions/#custom-rule) 참고).
[규칙의 동작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)을 확인하세요. 위의 `skip_result`만 쓰면 해당 결과는 생략하지만 모델은 계속 갱신합니다. 같은 시간 범위로 datafeed를 시작해 Lab 3의 결과와 대조하세요. 탐지기 0의 조건은 20건 미만입니다. 정확히 20건이면 이 룰로는 결과를 생략하지 않습니다. 그래도 모델이 이상을 감지해야 레코드가 생깁니다.

## Lab 5. Calendar

캘린더의 영향만 보려면 Lab 2의 맞춤 룰 없는 설정으로 돌아가세요. 새 작업과 datafeed를 만들고 ID와 결과 index를 바꾸세요. Lab 4의 룰을 함께 켜면 결과가 바뀌어도 어느 예외 때문인지 판정할 수 없습니다.

아래 12월 1일은 예시입니다. 9.6.0 재시험 로그는 12월 6일부터여서 예시 날짜와 겹치지 않습니다. 두 UTC 시각을 Lab 3에서 고른 구간에 맞추고 `<calendar-test-job-id>`에 새 작업 ID를 넣으세요. 일정을 먼저 등록한 뒤 작업을 열고 datafeed를 시작하세요.

```json
PUT _ml/calendars/lab-maintenance
{ "description": "실습: 계획된 점검", "job_ids": ["<calendar-test-job-id>"] }

POST _ml/calendars/lab-maintenance/events
{
  "events": [
    { "description": "planned maintenance",
      "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}

GET _ml/calendars/lab-maintenance/events
```

`job_ids`에 그룹 이름 `lab`을 쓰면 그룹의 모든 작업에 일정이 적용됩니다. 비교 기준을 유지하려면 시험할 작업 ID만 넣으세요.
[일정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)에서 `skip_result`와 `skip_model_update`는 모두 기본값이 `true`입니다. 같은 데이터로 다시 분석하고 점검 구간 안팎의 결과를 Lab 3과 비교하세요.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py)에서는 9.6.0 `high_mean` 작업에 한 시간에 한 건씩 168건을 넣었습니다. 시작 후 144시간에 150, 160시간에 100을 넣고 첫 급등만 점검으로 정했습니다. 125 초과 시 결과만 생략하는 룰과 첫 급등 한 시간만 등록한 캘린더를 각각 시험했습니다. 두 주입 시각 중 어느 쪽이 남을까요? 50점 이상만 보면 두 예외의 차이도 알 수 있을까요?

[1회차](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run2.json)의 [확정 레코드](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/recount.py)를 시작 후 경과 시간으로 다시 집계했습니다.

| 조건 | 전체 레코드 시각(시간) | 50점 이상인 시각(시간) |
| --- | --- | --- |
| 예외 없음 | 144, 145, 146, 160 | 144, 160 |
| 룰만 적용 | 145, 146, 160 | 160 |
| 캘린더만 적용 | 160, 161, 162 | 160 |
| 예외 없는 새 작업으로 복귀 | 144, 145, 146, 160 | 144, 160 |

룰과 캘린더를 따로 시험하면 두 주입 시각 중 160시간만 남으리라 예상했습니다. 두 번 모두 예상과 같았습니다. 다른 시각의 변화는 실행 후에 발견했습니다. 캘린더에서는 점검 직후 145·146시간의 레코드가 사라지고 161·162시간에 새로 생겼습니다. 50점 이상만 보면 이 차이를 놓칩니다. 업무상 누락이나 통지 감소를 확인한 것은 아닙니다.

[예외 적용 여부 판단하기](#key-takeaway)

## Lab 6. Alert rule (Kibana UI)

먼저 실행 중인 이상 탐지 작업이 하나 이상 있고 알림 규칙을 만들고 관리할 권한이 있는지 확인하세요. 과거 구간 분석을 마쳐 모든 작업이 닫혔다면 완료한 결과는 비교용으로 보존하고, 실습용 작업이 실행 중일 때 이 단계를 진행하세요. 통지를 보내려면 먼저 실습용 수신처에 맞는 커넥터를 설정하세요.

1. [알림 규칙 설정](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에 따라 Stack Management → Rules에서 Anomaly detection을 고르세요. 대상은 `lab-weblogs-advanced`, Result type은 Bucket, Severity는 75로 시작하세요.
2. Check interval을 버킷 길이와 같은 1시간으로, Alert delay를 2로 설정하세요. Flapping Detection을 켜고 Test를 눌러 선택한 기간의 예상 경보 건수를 확인하세요.
3. Result type이 Record인 규칙을 하나 더 만드세요. Anomaly filter(KQL)에 `partition_field_value: "404"`를 넣고 응답 코드가 404인 레코드만 남는지 확인하세요.
4. Anomaly detection jobs health rule은 이번 실습 작업만 대상으로 지정하세요. Index 커넥터를 시험한다면 전용 index에 쓰고, 실행 기록과 해당 index의 문서를 대조하세요.

Lab 4와 Lab 5의 통지 내역을 비교할 때는 각각의 시험 작업을 지정하세요. 같은 유형의 알림 규칙끼리 조건과 수신처를 맞추세요. Bucket과 Record를 서로 비교하면 예외 외에 경보 기준도 달라집니다.

규칙 설정 화면에 datafeed가 멈췄다는 경고가 보여도 상태 경보가 발생했다고 단정할 수 없습니다. “Datafeed is not started” 상태 검사는 작업이 열려 있는데 datafeed가 실행되지 않을 때 해당합니다. 작업 상태와 과거 분석의 종료 시각을 확인하세요([06장](../06-operations/#anomaly-detection-rule)). Test의 예상 건수만으로 실제 발송 여부를 알 수 없습니다. 규칙 실행 내역과 수신 기록이 없으면 통지 결과는 미확인으로 남기세요.

## Lab 7. Forecast 확인

```json
# 샘플 job: forecast가 만들어짐
POST _ml/anomaly_detectors/low_request_rate/_open
POST _ml/anomaly_detectors/low_request_rate/_forecast
{ "duration": "7d" }

# population 전용 job: 에러
POST _ml/anomaly_detectors/url_scanning/_open
POST _ml/anomaly_detectors/url_scanning/_forecast
{ "duration": "7d" }

# population detector가 섞인 job
POST _ml/anomaly_detectors/lab-weblogs-advanced/_open
POST _ml/anomaly_detectors/lab-weblogs-advanced/_forecast
{ "duration": "7d" }
```

7일 요청을 하나씩 보내고 응답의 `forecast_id` 또는 오류를 보관하세요. 성공하면 완료 여부를 확인한 뒤 해당 ID의 결과 문서를 세세요. 두 9.6.0 환경에서 샘플 작업 두 개는 Lab 2와 같은 기간을 썼고, 통합 작업의 수치는 기간을 조금 넓힌 [별도 재생](#고정한-web-logs로-예측과-복원-반복하기)에서 얻었습니다.

| 작업 | 두 환경에서 각각 확인한 결과 |
| --- | --- |
| `low_request_rate` | 7일 × 24시간으로 168건 |
| `url_scanning` | 집단 분석 예측 거절, HTTP 400 |
| 통합 작업 `e-advanced` | 탐지기 0의 응답 코드 200·404·503마다 168건, 탐지기 2의 168건을 합해 672건. 탐지기 1은 0건 |

[예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)는 `over_field_name`이 있는 작업을 지원 대상에서 제외합니다. 이 버전의 혼합 작업에서 다른 탐지기에 대한 예측이 나왔어도 집단 분석을 예측할 수 있다는 뜻은 아닙니다. 예측할 시계열은 별도 작업으로 분리하세요.

Single Metric Viewer에서 `low_request_rate`를 열고 학습 구간이 끝난 뒤 7일의 예측과 과거 관측값을 구별하세요. 예측 건수로 정확도를 평가할 수는 없습니다. 실제값이 들어오면 같은 시점끼리 비교하세요.

## Lab 8. Snapshot 복구와 reset

실습 작업의 결과를 내보내세요. 피드가 실행 중이면 멈추고 열려 있는 작업을 닫으세요. 아래에서는 [복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)과 [초기화](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) 중 하나만 선택하세요. 복원 예시는 스냅샷 이후의 결과를 지우고 그 구간의 데이터를 다시 받을 수 있게 합니다. 초기화는 모델 상태와 결과를 모두 지웁니다. 이미 멈춘 피드와 닫힌 작업은 중지·닫기 요청을 건너뛰세요.

특정 버킷부터 다시 분석하려면 먼저 [`model_snapshots`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-model-snapshots) 응답을 확인하세요. `timestamp`는 스냅샷을 만든 시각입니다. 마지막으로 처리한 입력 시각(`latest_record_time_stamp`)과 마지막 버킷 결과 시각(`latest_result_time_stamp`)이 모두 대상 버킷 시작 전인지 확인하세요. 이를 확인할 수 없으면 아래 복원 요청은 보류하세요.

```json
GET _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots

POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close

POST _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots/<snapshot_id>/_revert
{ "delete_intervening_results": true }

```

```json
# 설정은 그대로 두고 결과와 모델만 지운 뒤 처음부터 다시 학습
POST _ml/anomaly_detectors/lab-weblogs-advanced/_reset
```

## 고정한 Web logs로 예측과 복원 반복하기

[별도 재생](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)에서는 각 환경에 통합 작업 `e-advanced`를 만들었습니다. 탐지기는 Lab 2와 같고, datafeed는 첫 로그 1밀리초 전부터 마지막 로그 1시간 뒤까지였습니다. Lab 2의 마지막 로그 1밀리초 뒤 종료와 구분하세요. 두 환경에서 각각 14,074건을 처리했습니다([환경 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e1-replay.json) · [환경 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e1-replay.json)).

| 확인 항목 | 환경 1 | 환경 2 |
| --- | ---: | ---: |
| 확정 레코드 | 118 | 118 |
| 3위 점수 | 97.03 | 97.03 |
| 5위 점수 | 91.92 | 77.05 |
| 80점 이상 | 5건 | 4건 |
| 복원 직전 → 직후 → 초기화 뒤 | 118 → 118 → 0 | 118 → 118 → 0 |

세 번째 점수는 97.24162에서 0.005 이내로 예상했지만 두 곳 모두 97.02662였습니다. Lab 2 기간으로 실행한 작업의 3위는 각각 97.02662와 97.24162였습니다. 차이의 원인은 알 수 없습니다.

**복원 직후에도 118건이 남았습니다.** 두 스냅샷 모두 마지막 입력 시각은 2027-02-04 21:45:26 UTC로 마지막 로그보다 749밀리초 이르고, 마지막 결과 시각은 같은 날 20:00 UTC였습니다. 둘 다 1월 16일 조사 구간보다 뒤입니다. 같은 건수만으로 결과가 모두 같다고 볼 수는 없습니다. 재처리 전에 복원 전후의 확정 레코드를 대조하세요. 이 시험은 두 동작을 구분하려고 복원 뒤에 초기화도 실행했습니다.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/1641fc77288ce03dd93e7308c55f7ec593a0eca8/labs/editorial-103/revert-and-context)에서는 전체 192시간 중 168시간까지 처리한 뒤 스냅샷을 만들었습니다. 마지막 24시간의 확정 레코드는 두 번 모두 복원 전 4건, 삭제 옵션을 켠 복원 직후 0건, 재처리 후 4건, 초기화 후 0건이었습니다. 재처리한 네 건의 시각과 점수는 복원 전과 같았습니다.

2026-12-18에 한 클러스터에서 연달아 실행한 [첫 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json)과 [둘째 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)은 [수집 코드](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/hands.py)가 상위 다섯 건만 남겼고 복원 직후 건수도 조회하지 않았습니다. 새 환경의 결과로 그 공백을 채울 수 없습니다.

상위 다섯 건만 볼 때 5위가 80점 이상이라면 조사 대상은 최소 다섯 건입니다. 정확한 건수를 확인하려면 점수 조건을 바꿔 다시 조회하세요.

재시험할 때는 [레코드 조회 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에서 같은 시간 범위와 임시 결과 포함 여부를 고정하고 `record_score`를 80으로 지정해 응답의 `count`를 보관하세요. 이 수치로 통지 건수까지 알 수는 없습니다.

2026-12-18에 남긴 두 기록에서 7일 예측 결과는 통합 작업 672건, `low_count`만 남긴 작업 168건이었습니다. 한 클러스터에서 연달아 실행한 기록이므로 독립 환경의 수에 포함하지 않았습니다.

2026-12-27에는 통합 작업의 탐지기를 하나씩만 남긴 경우도 비교했습니다. `low_count`만 남긴 작업의 7일 예측은 두 환경 모두 168건이었고, 집단 분석만 남긴 작업은 HTTP 400이었습니다. Lab 1의 `low_request_rate`는 미리 집계한 데이터를 읽지만 여기서는 원본 로그를 읽습니다. 두 집단 분석 작업은 같은 데이터 필터를 사용했습니다. 다만 분석 기간이 다르고, 샘플 작업의 기여도 분석 대상은 `clientip`뿐이지만 여기서는 `response.keyword`도 포함했습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[예외 적용 여부 판단하기](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**룰과 캘린더를 함께 켰다면 어느 쪽이 결과를 바꿨는지 단정하지 마세요. 상위 결과만 비교한 경우에도 적용을 보류하세요.**

ML 운영자는 먼저 예외가 없는 기준 작업의 확정 레코드를 모두 저장하세요. 캘린더만의 영향을 보려면 새 작업에 룰 변경 전 설정을 복원하고 캘린더만 적용하세요. 기준 작업을 하나 더 복사해 이번에는 룰만 적용하세요. 로그와 기간은 모두 같아야 합니다. 각 작업을 기준과 대조해 시각·탐지기·대상별로 빠지거나 새로 생긴 레코드를 찾으세요.

합성 시험 두 번 모두 50점 이상인 시각은 룰과 캘린더에서 같았습니다. 전체를 보니 캘린더를 적용한 작업에서는 점검 직후 두 시간의 레코드가 사라지고 다른 두 시간에 새로 생겼습니다. 의도한 사례만 빠지고 새 결과를 설명할 수 있을 때 적용을 다시 검토하세요.

이 기록만으로는 실제 통지 건수가 달라졌는지, 얼마나 달라졌는지 알 수 없습니다. 같은 기간의 알림 규칙 실행 내역과 수신 기록을 대조하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| Lab 1, 2 | 함께 볼 증상은 작업 하나에 모으고 집계 입력이나 예측이 필요한 지표는 분리하세요. |
| Lab 3 | 기여도 점수로 조사 순서를 정하고 원본 로그에서 IP와 응답 코드를 함께 확인하세요. |
| Lab 4 | 정상으로 확인한 IP나 특정 건수 조건에만 룰을 적용하세요. 모델 갱신도 건너뛰려면 `skip_model_update`를 추가하세요. |
| Lab 5 | 점검 일정을 알고 있다면 분석 전에 캘린더에 등록하세요. |
| Lab 6 | 이상 탐지와 작업 상태에 각각 알림 규칙을 설정하세요. |
| Lab 7 | 예측할 시계열은 집단 분석과 별도 작업으로 분리하세요. |
| Lab 8 | 이전 모델로 돌아가려면 스냅샷을 복원하고 처음부터 학습하려면 작업을 초기화하세요. |

## Lab 9. 정리

먼저 실습용 알림 규칙을 끄고 결과와 수신 기록을 보관하세요. 아래 요청은 기본 작업 하나를 정리하는 예입니다. Lab 4·5의 새 작업은 각각 만든 ID로 정리하세요. 피드와 작업이 이미 멈추고 닫혔다면 중지와 닫기 요청은 건너뛰세요. 필터와 캘린더는 이를 참조하는 작업을 모두 확인한 다음 실습 전용일 때만 삭제하세요. 소유 범위가 불확실하면 중단하세요. [필터를 삭제하기 전에](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-delete-filter) 유지할 실습 작업의 룰에서 해당 필터 참조를 제거하세요. 더 이상 쓰지 않을 실습 작업이 참조하고 있다면 그 작업부터 삭제하세요.

```json
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close
DELETE _ml/datafeeds/datafeed-lab-weblogs-advanced
DELETE _ml/anomaly_detectors/lab-weblogs-advanced
DELETE _ml/calendars/lab-maintenance
DELETE _ml/filters/lab-trusted-clients
```

Jobs 목록에서 이번에 만든 샘플 작업 3개를 삭제하세요.
