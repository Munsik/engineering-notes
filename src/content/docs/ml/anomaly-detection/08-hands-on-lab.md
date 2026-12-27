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
---

Kibana 샘플 웹 로그에서 특정 구간의 이상을 제외하려고 합니다. 같은 구간에 룰과 캘린더를 각각 적용하면 어느 결과가 사라질까요? 비교할 수 있도록 변경 전 결과부터 저장하세요.

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. 원래 실습 결과와 화면은 Elastic Cloud Hosted 9.5.5에서 얻었습니다. 아래에서 수정한 종료 시각과 예외별 비교 절차는 당시 환경에서 다시 실행하지 않았습니다. 샘플 데이터는 추가한 날짜를 기준으로 시각이 정해지기 때문에, 설치 시점에 따라 날짜가 다를 수 있습니다. 9.6에 들어간 기능은 9.6.0(2026년 12월 출시) 공식 문서 기준으로 적었습니다. [ES|QL `.ml-anomalies` view](../04-reading-results/#esql로-결과-조회하기)는 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 이 실습의 작업 결과로 확인했습니다.

2026년 12월 23일에 데이터 피드의 시간 경계와 예외 설정, 예측 제약을 공식 문서와 다시 대조했습니다.
- 그보다 앞선 2026년 12월 18일에는 로컬 Elasticsearch 9.6.0 체험판 환경에서 Web logs 예측과 스냅샷 복원을 한 클러스터에서 연달아 두 차례 확인했습니다.
- 2026-12-27에는 서로 독립인 9.6.0 환경 두 곳에 샘플을 새로 설치해 같은 확인과 Lab 2·3·7의 요청을 한 번씩 반복하고 응답 전체를 보존했습니다([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)).

샘플 데이터를 볼 수 있어도 ML 작업을 실행할 수 있는지는 따로 확인해야 합니다. 자체 구축과 Elastic Cloud Hosted에서 이상 탐지 작업과 Lab 6의 이상 탐지 알림 규칙에는 Platinum 또는 Enterprise가 필요합니다. Lab 5의 별도 합성 실험은 활성 체험판에서 실행했습니다. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-24)

[실습용 Console 명령](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[핵심 판단](#key-takeaway)

## 준비

- 격리된 실습 환경의 Kibana Dev Tools Console에서 실행하세요. [데이터 피드 생성](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed)에는 클러스터의 `manage_ml`과 샘플 인덱스의 `read` 권한이 필요합니다.
- 데이터는 [Kibana 샘플 Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)(`kibana_sample_data_logs`)입니다. Kibana 홈의 샘플 데이터 화면에서 추가하세요. 아래 필드 이름(`timestamp`, `clientip`, `url.keyword`, `response.keyword`, `event.dataset`)은 Kibana가 제공하는 샘플 작업 설정과 같습니다. 비교를 마칠 때까지 [한 번 설치한 Web logs](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)를 그대로 사용하세요. 한 클러스터에서 두 번 분석한 9.6.0 재실험에서는 각 작업이 매회 14,074건을 처리했습니다. 이 재실험의 데이터 피드는 `min_t.value`보다 1밀리초 앞에서 시작했고 종료 시각은 `max_t.value`보다 1시간 뒤였습니다. Lab 2의 종료 시각 절차와는 다릅니다. 다시 설치하면 건수가 같아도 시각이 달라질 수 있습니다. 2026-12-27 새 환경 두 곳에 다시 설치하자 건수와 범위는 같았고 시각은 정확히 14일 늦었습니다.
- 샘플에는 미래 시각의 로그도 있습니다. 데이터 피드를 시작할 때 No end time 대신 `end`로 종료 시각을 지정하세요.
- 먼저 Kibana 샘플 작업 3개를 만드세요(Lab 1). 같은 항목을 작업 하나로 분석한 뒤(Lab 2) 결과를 비교하세요(Lab 3).
- 이 페이지의 Dev Tools 요청은 저장소의 [`labs/anomaly-detection/hands-on-lab.console`](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)에 순서대로 모아 두었습니다. 요청을 하나씩 실행하세요. Lab 2의 종료 시각과 Lab 5의 점검 일정은 아래 설명에 맞춰 바꾸세요.

:::note[Elastic Stack 9.6 이상, Elastic Cloud Serverless]
Lab 3의 결과 조회 API 대신 [ES|QL `.ml-anomalies` view](../04-reading-results/#esql로-결과-조회하기)를 쓸 수 있습니다.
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

이 집계의 `min_t`와 `max_t`는 인덱스 전체에서 구합니다. Lab 2의 데이터 피드는 `event.dataset`이 `sample_web_logs`인 문서만 읽습니다. 처리 건수를 비교할 때는 원본에도 같은 필터와 시간 범위를 적용하세요. cardinality 값은 Lab 2에서 메모리를 가늠할 때 씁니다.
9.6.0 재실험에서 이 집계는 약 두 달간의 로그에서 응답 코드 3종, 클라이언트 IP 1,001개, URL 448개를 반환했습니다.

## Lab 1. Kibana 샘플 job 3개 만들기

1. Stack Management → Anomaly Detection Jobs에서 Create job을 누르고, 데이터 뷰에서 Kibana Sample Data Logs를 고르세요.
2. Use preconfigured jobs에서 Kibana sample data web logs를 고르세요. 기본값 그대로 Create Jobs를 누르면 작업 3개와 데이터 피드 3개가 만들어집니다.
   - `low_request_rate`: `low_count`
   - `response_code_rates`: `count`, partition `response.keyword`
   - `url_scanning`: `high_distinct_count` over `clientip`
   - 작업 3개 모두 1시간 단위로 분석합니다.
3. Jobs 목록에서 각 작업을 펼쳐 JSON 탭에서 탐지기와 데이터 피드 설정을 확인하세요. `low_request_rate`만 집계 입력(`summary_count_field_name: doc_count`)을 씁니다.

![Create job 화면. 위에 Kibana sample data web logs preconfigured job이, 아래에 wizard 7종이 있습니다.](../../../../assets/ml-ad/kibana-job-wizards.jpg)

## Lab 2. Advanced job 하나에 detector 3개

작업 하나에서 탐지기 3개로 같은 로그를 분석합니다.
첫 번째 탐지기는 응답 코드별로 기준을 따로 잡습니다(`partition`). 두 번째는 각 클라이언트 IP를 전체 집단과 비교하고(`over`), 세 번째는 전체 요청 수의 감소를 살핍니다.

먼저 [모델 메모리 추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)에 넣을 값을 구합니다. Lab 0에 데이터 피드와 같은 필터를 적용한 뒤 응답 코드와 IP의 전체 기간 고유 개수를 각각 `<codes>`와 `<ips>`에 넣으세요.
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

작업과 데이터 피드를 만드세요. `model_memory_limit`은 추정값보다 여유 있게 잡으세요.

[데이터 피드 시작 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)는 `start`를 포함하고 `end`를 제외합니다. Lab 0에서 얻은 밀리초 정수로 아래 두 자리를 채우세요. 시작은 `min_t.value`이고 종료는 `max_t.value`에 1밀리초를 더한 값입니다. 마지막 로그와 시각이 같은 문서를 모두 포함하려는 것입니다.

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

데이터 피드가 멈추고 작업이 닫히면 세 샘플 작업과 같은 시간대의 결과를 비교하세요. `low_request_rate`는 집계값을 받으므로 처리한 입력 행 수를 원본 로그 수와 바로 대조할 수 없습니다.

:::tip[추정값과 실제 사용량]
9.6.0 재시험에서 통합 작업이 닫힌 뒤 [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)의 `model_bytes`는 1회차 25,690,112바이트, 2회차 25,165,824바이트였습니다. 수집 코드가 `model_bytes`만 저장해서 `peak_model_bytes`는 알 수 없습니다. 한도를 정할 때는 추정 요청과 응답, 실행 중 최고치와 메모리 상태를 같은 작업에서 기록하세요.
:::

`groups:(lab)`으로 검색하면 `lab` 그룹의 작업이 보입니다. 샘플 작업이 이 그룹에 없다면 각각의 ID로 찾으세요.

![Jobs 목록을 groups:(lab)으로 거른 모습. lab-weblogs-advanced와 샘플 job 3개가 보입니다.](../../../../assets/ml-ad/jobs-list.jpg)

`lab-weblogs-advanced`를 펼치고 Job config 탭에서 탐지기 3개가 데이터를 어떻게 나눠 보는지 확인하세요.

![lab-weblogs-advanced의 Job config 탭. Detectors에 count partition, high_distinct_count over clientip, low_count가 detector description과 함께 나옵니다.](../../../../assets/ml-ad/job-config.jpg)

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

한 번 실행한 기존 실습(Elastic Cloud Hosted 9.5.5)에서 두 탐지기가 같은 1시간 버킷에 높은 점수를 매겼습니다. 이 절의 9.5.5 값(아래 표, 기여도, 탐지기 2, overall buckets 구간 수)은 원 응답이 저장소에 없습니다. 9.6.0 재실험에서도 탐지기 1과 0이 2027-01-16 12:00(UTC) 버킷에서 99.62점과 98.81점을 받았지만 actual과 typical은 저장하지 않았습니다. 2026-12-27 독립 환경 두 곳에서 샘플 시각을 2026-12-18 설치와 같게 맞추고 다시 분석했을 때는 두 레코드의 actual이 88과 101, typical이 1과 약 1.17이었습니다. 같은 시간의 원본 로그에서도 그 IP의 고유 URL은 88개, 404는 101건이었습니다. 9.5.5 표와 같은 숫자지만 같은 샘플을 9.6.0에서 분석한 결과이며 9.5.5 원 응답을 대신하지 않습니다.

| detector | entity | actual | typical | record score |
| --- | --- | --- | --- | --- |
| 1 (client IP별 URL 다양성) | client IP 하나 | URL 88개 | 1개 | 99 |
| 0 (응답코드별 요청 수) | 404 | 101건 | 약 1.2건 | 98 |

9.5.5에서는 기여도 상위에 같은 IP(100점)와 404(99점)가 보였습니다. 두 환경에서는 각각 99.62점과 98.81점이었습니다. 이 IP가 404 응답 101건을 모두 받았을까요? 두 환경에서 해당 시간의 원본 로그를 IP와 응답코드로 함께 집계하니 100건이 이 IP였고 1건은 다른 IP였습니다. 이렇게 원본을 확인하기 전에는 스캐닝으로 단정하지 마세요.
이때 전체 요청 수도 크게 늘었습니다. 두 환경에서 그 시간 요청은 124건으로 시간당 중앙값 6건보다 훨씬 많았습니다. 9.5.5에서는 감소만 찾는 탐지기 2(`low_count`)에 결과가 없었고, 두 환경에서도 이 버킷에는 탐지기 2 레코드가 없었습니다. 탐지기 2의 최고 점수는 다른 버킷(2027-01-05 12:00)에 있었습니다.

[Overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)는 여기서 작업별 최고 점수 중 상위 `top_n`개의 평균을 씁니다. 9.5.5 한 번의 실행에서 1, 2, 3으로 바꾸자 50점 이상인 구간이 각각 3개, 2개, 1개였습니다. 2026-12-27 두 환경에서 Kibana 샘플 작업 세 개를 같은 구간으로 돌렸을 때도 3개, 2개, 1개였습니다. 평균이 50점이어도 각 작업이 모두 50점을 넘었다는 뜻은 아닙니다.

Kibana Anomaly Explorer에서 `lab-weblogs-advanced`를 열어 보면 같은 내용이 화면으로 보입니다([04장](../04-reading-results/)에 캡처를 넣어 두었습니다).

## Lab 4. 필터와 맞춤 규칙

Lab 3에서 조사할 레코드마다 시각·탐지기·대상을 기록하세요. 어느 레코드가 빠질지 먼저 예측하세요. 탐지기 0에서 실제 요청 수가 20건이면 아래 룰에 걸릴까요?

룰 하나를 시험할 때마다 Lab 2의 설정으로 새 작업과 데이터 피드를 만드세요. ID와 결과 인덱스를 바꾸고 캘린더가 연결되지 않았는지 확인하세요. 아직 작업을 열거나 데이터 피드를 시작하지 마세요. 아래 예시에서 중지와 닫기 요청은 건너뛰고 `_update`와 `_open`에 새 작업 ID를 쓰세요. `_update`의 `detectors` 배열에는 시험할 탐지기 하나만 남기세요.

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

Kibana의 Anomalies 표에서 Actions → Configure job rules를 열어 해당 탐지기에만 룰이 있는지 확인하세요([05장](../05-noise-and-exceptions/#custom-rule) 참고).
[규칙의 동작](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)을 확인하세요. 위의 `skip_result`만 쓰면 해당 결과는 생략하지만 모델은 계속 갱신합니다. 같은 시간 범위로 데이터 피드를 시작해 Lab 3의 결과와 대조하세요. 탐지기 0의 조건은 20건 미만입니다. 정확히 20건이면 이 룰로는 결과를 생략하지 않습니다. 그래도 모델이 이상을 감지해야 레코드가 생깁니다.

## Lab 5. Calendar

캘린더만 시험하려면 먼저 룰 설정을 원래대로 되돌리세요. Lab 4의 작업을 이어 쓰면 두 예외 중 어느 쪽이 결과를 바꿨는지 구분할 수 없습니다. Lab 2의 맞춤 룰 없는 설정으로 작업과 데이터 피드를 새로 만들고 ID와 결과 인덱스를 바꾸세요.

아래 12월 1일은 예시입니다. 9.6.0 재시험 로그는 12월 6일부터여서 예시 날짜와 겹치지 않습니다. 두 UTC 시각을 Lab 3에서 고른 구간에 맞추고 `<calendar-test-job-id>`에 새 작업 ID를 넣으세요. 일정을 먼저 등록한 뒤 작업을 열고 데이터 피드를 시작하세요.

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

[별도 합성 실험](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py)에서는 Elasticsearch 9.6.0의 `high_mean` 작업에 한 시간에 한 건씩 168건을 넣었습니다. 시작 후 144시간과 160시간에 값이 각각 150과 100으로 튀었습니다. 첫 번째만 점검으로 간주했습니다. 125를 초과하면 결과를 생략하는 룰과 첫 급등 한 시간만 넣은 캘린더를 따로 시험했습니다. Lab 3의 50점 기준으로 보면 두 예외의 차이가 드러날까요?

[1회차](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run2.json)의 [확정 레코드](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/recount.py)를 시작 후 경과 시간으로 다시 집계했습니다.

| 조건 | 전체 레코드 시각(시간) | 50점 이상인 시각(시간) |
| --- | --- | --- |
| 예외 없음 | 144, 145, 146, 160 | 144, 160 |
| 룰만 적용 | 145, 146, 160 | 160 |
| 캘린더만 적용 | 160, 161, 162 | 160 |

두 번 모두 50점 이상만 보면 점검 시간만 빠진 것처럼 보입니다. 전체를 보면 캘린더를 적용했을 때 점검 뒤 145시간과 146시간의 레코드도 사라지고 161시간과 162시간에 새로 생겼습니다. 이 차이가 업무상 누락인지는 별도 확인이 필요합니다. 실제 통지는 시험하지 않았습니다.

[예외 적용 여부 판단하기](#key-takeaway)

## Lab 6. Alert rule (Kibana UI)

1. Jobs 목록에서 `lab-weblogs-advanced` 행의 메뉴 → Create alert rule을 누르거나, Stack Management → Rules → Create rule에서 Anomaly detection을 고릅니다. Result type은 Bucket, Severity는 75로 시작합니다.
2. Check interval을 버킷 길이와 같은 1시간으로, Alert delay를 2로 설정하세요. Flapping Detection을 켜고 Test를 눌러 선택한 기간의 예상 경보 건수를 확인하세요.
3. Result type이 Record인 규칙을 하나 더 만드세요. Anomaly filter(KQL)에 `partition_field_value: "404"`를 넣고 응답 코드가 404인 레코드만 남는지 확인하세요.
4. Anomaly detection jobs health rule은 이번 실습 작업만 대상으로 지정하세요. Index 커넥터를 시험한다면 전용 인덱스에 쓰고, 실행 기록과 해당 인덱스의 문서를 대조하세요.

Lab 4와 Lab 5의 통지 내역을 비교할 때는 각각의 시험 작업을 지정하세요. 같은 유형의 알림 규칙끼리 조건과 수신처를 맞추세요. Bucket과 Record를 서로 비교하면 예외 외에 경보 기준도 달라집니다.

과거 구간의 분석을 마친 작업에는 “The datafeed is not started” 경고가 보일 수 있습니다([06장](../06-operations/#anomaly-detection-rule)). Test의 예상 건수만으로 실제 발송 여부를 알 수 없습니다. 규칙 실행 내역과 수신 기록이 없으면 통지 결과는 미확인으로 남기세요.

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

한 번 실행한 9.5.5 실습의 결과입니다. 원 응답은 저장소에 없습니다. 2026-12-27 독립 환경 두 곳에서 Kibana 샘플 작업으로 반복했을 때도 `low_request_rate`는 168건, `url_scanning`은 같은 400 오류였습니다. 같은 두 환경에서 통합 작업의 예측 672건은 탐지기 0의 응답코드 3개마다 168건과 탐지기 2의 168건이었고, population 탐지기 1에는 없었습니다. [9.6.0 재실험](#고정한-web-logs로-예측과-복원-반복하기)은 샘플 작업 대신 Lab 2 설정과 그 설정에서 탐지기 하나만 남긴 작업을 썼고, 두 회차 모두 같은 건수와 오류가 나왔습니다.

| job | 결과 |
| --- | --- |
| `low_request_rate` | 정상. 7일 × 24시간 = 168개 forecast |
| `url_scanning` | `Forecast is not supported for population analysis` 에러 |
| `lab-weblogs-advanced` | 예측 672건. 탐지기별 내역은 미확인 |

[예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)는 `over_field_name`이 있는 작업의 예측을 지원하지 않는다고 명시합니다. 혼합 작업에서 결과를 받았어도 어떤 탐지기가 포함됐는지 총건수로 판정할 수 없습니다. 예측할 시계열은 별도 작업으로 분리하세요.
Single Metric Viewer에서 Forecast 버튼을 눌러 예측 결과를 확인하세요.

![low_request_rate의 Single Metric Viewer. 회색 음영의 model bounds 오른쪽으로 청록색 forecast가 일주일 동안 이어집니다.](../../../../assets/ml-ad/smv-forecast.jpg)

## Lab 8. Snapshot 복구와 reset

실습 작업을 닫고 결과를 내보낸 뒤 [복원](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)과 [초기화](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) 중 하나만 고르세요. 예제의 복원 요청은 스냅샷 이후 결과를 지워 그 구간의 데이터를 다시 받을 수 있게 합니다. 초기화는 모델 상태와 결과를 모두 지웁니다.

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

2026-12-18에는 Kibana 9.6.0에 샘플을 한 번 설치하고 같은 클러스터에서 연달아 같은 로그 14,074건을 두 번 분석했습니다. 로그 시각은 UTC 기준 2026-12-06부터 2027-02-04까지입니다. 매번 작업을 새로 만들었습니다. 탐지기 3개를 묶어 1시간 단위로 분석한 작업은 두 번 모두 레코드 118건을 남겼고 최고 점수는 99.62였습니다.

두 실험에서 스냅샷을 한 개씩 만든 날짜는 2026년 12월 18일입니다. 그런데 두 번 모두 복원 전 최고 점수를 받은 레코드의 버킷 시작 시각은 2027년 1월 16일 12시(UTC)였습니다. 샘플에는 미래 시각의 로그도 있습니다. 보관한 스냅샷 목록에는 ID와 생성 시각만 있어 이 스냅샷으로 해당 버킷 이전의 모델로 돌아갈 수 있는지 판단할 수 없습니다.

2026-12-27 독립 환경 두 곳에서 샘플 시각을 2026-12-18 설치와 같게 맞추고 [반복](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)했습니다. 두 번 모두 레코드 118건과 1·2위 점수(99.62, 98.81)는 같았습니다. 3위(탐지기 2, 2027-01-05 12:00)는 2026-12-18의 97.24점과 달리 두 번 모두 97.03점이었고, 5위는 91.92점과 77.05점으로 달랐습니다. 같은 입력과 이미지에서도 낮은 순위의 점수는 회차마다 달라질 수 있습니다. 이번에는 스냅샷 응답 전체를 보존했습니다. 마지막 레코드 시각이 마지막 로그와 같아, 복원 직전과 직후 모두 118건이었고 초기화 뒤 0건이었습니다.

**레코드 0건은 초기화 뒤에 확인한 값입니다.** 두 번 모두 복원 직후에는 건수를 조회하지 않아 복원으로 몇 건이 사라졌는지 모릅니다. 다시 실습할 때는 복원 직전과 직후에 Lab 3의 레코드 조회에서 점수 조건을 빼고 같은 구간을 조회하세요. 한 페이지가 10건이므로 `page.from`을 10씩 늘려 확정 레코드를 모두 대조한 뒤 데이터를 다시 넣으세요.

[별도 합성 실험](https://github.com/Munsik/engineering-notes/tree/1641fc77288ce03dd93e7308c55f7ec593a0eca8/labs/editorial-103/revert-and-context)에서는 Elasticsearch 9.6.0 체험판에서 192시간 중 처음 168시간을 분석한 뒤 스냅샷을 만들었습니다. 마지막 24시간의 확정 레코드는 두 번 모두 복원 전 4건, 삭제 옵션을 켠 복원 직후 0건, 같은 데이터를 다시 처리한 뒤 4건, 초기화 뒤 0건이었습니다. 재처리한 네 건의 시각과 점수도 복원 전과 같았습니다. 이 결과로 앞선 Web logs 실습의 복원 직후 건수를 알 수는 없습니다.

[1회차](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json) 모두 [조회 코드](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/hands.py)가 통합 작업의 레코드를 점수 내림차순으로 다섯 건만 저장했습니다. 80점 이상을 조사한다면 118건 중 몇 건을 확인해야 할까요?

첫 회에는 정확히 **4건**입니다. 4위는 94.70점, 5위는 77.05점이므로 그 뒤에 80점 이상이 있을 수 없습니다. 둘째 회에는 5위가 84.74점이어서 **최소 5건**입니다. 나머지 113건의 점수가 없어 정확한 건수는 모릅니다. 2026-12-27 두 환경에서 `record_score: 80`으로 센 건수는 5건과 4건이었습니다. 두 회차의 5위는 시각과 탐지기 번호가 같지만 대상까지 같은지, 왜 점수가 달라졌는지는 알 수 없습니다.

재시험할 때는 [레코드 조회 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)에서 같은 시간 범위와 임시 결과 포함 여부를 고정하고 `record_score`를 80으로 지정해 응답의 `count`를 보관하세요. 이 수치로 통지 건수까지 알 수는 없습니다.

7일 예측 결과 문서는 2026-12-18 두 회차와 2026-12-27 두 환경 모두 low_count 단독 168건, 통합 672건이었고 population 단독은 HTTP 400이었습니다. 결과 수는 시계열과 시점별 행의 합입니다. 많아도 예측이 정확하다는 뜻은 아닙니다. 예측이 필요하면 대상 시계열을 분리하고 실제값과 비교하세요. 샘플을 재설치하면 날짜가 달라집니다. UI와 캘린더 설정은 반복 범위에서 제외했습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[예외 적용 여부 판단하기](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**상위 결과만 비교했다면 예외 적용을 보류하세요.** 합성 실험 두 번 모두 50점 이상인 시각은 룰과 캘린더에서 같았습니다. 캘린더를 쓴 작업에서는 점검이 끝난 직후 두 시간의 레코드도 사라졌습니다.

ML 운영자는 같은 로그와 구간에서 예외 없는 작업의 확정 레코드를 모두 저장하세요. 새 작업에 룰과 캘린더를 각각 따로 적용해 시각·탐지기·대상별로 빠지거나 새로 생긴 사례를 기록하세요. 실습의 룰은 결과만 생략하고 캘린더는 기본적으로 모델 갱신도 건너뜁니다.

의도한 사례만 빠지고 새 결과까지 설명할 수 있을 때 다시 검토하세요. 실제 통지 여부는 알림 규칙 실행 내역과 수신 기록을 맞춰 확인하세요.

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

실습용 알림 규칙을 먼저 끄세요. 결과와 수신 기록을 보관한 뒤 실습에서 만든 규칙, 작업과 데이터 피드를 각각의 ID로 정리하세요. 아래 예시의 캘린더와 필터도 실습에서 만들었고 다른 작업에서 쓰지 않는지 확인하세요. 소유 범위가 불확실하면 삭제를 중단하세요.

```json
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close
DELETE _ml/datafeeds/datafeed-lab-weblogs-advanced
DELETE _ml/anomaly_detectors/lab-weblogs-advanced
DELETE _ml/calendars/lab-maintenance
DELETE _ml/filters/lab-trusted-clients
```

Jobs 목록에서 이번에 만든 샘플 작업 3개를 삭제하세요. 필터를 참조하는 실습 작업부터 지워야 필터를 삭제할 수 있습니다.
