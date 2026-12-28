---
title: "Kibana 기본 이상 탐지 job 12가지의 detector 선택 기준"
description: "Kibana 이상 탐지 설정 12가지를 비교합니다. iowait 16%도 조사해야 할 때 원본 평균과 확정 기록을 대조해 기본 예외를 적용할지 정합니다."
related:
  - ml/anomaly-detection/01-job-design
  - ml/anomaly-detection/08-hands-on-lab
  - ml/anomaly-detection/09-manufacturing-aiops
sidebar:
  label: 07. 실무 시나리오 12가지
  order: 7
tags: [anomalies, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

호스트의 CPU I/O 대기 비율(iowait)이 평소 1%에서 16%로 올랐습니다. 원본에는 값이 있는데 이상 탐지 결과가 비었습니다. 당직자는 조사 기준 점수를 낮춰야 할까요, 아니면 Kibana가 제공하는 작업의 예외를 바꿔야 할까요?

[06의 운영 점검](../06-operations/)에서 해당 시간의 입력과 분석 완료 여부를 먼저 확인하세요. 아래 12가지 구성 중 [호스트 사례](#호스트-자원-지표와-기본-noise-rule)에서 같은 시간에 예외를 켜고 끄면 어떤 결과가 남을지 예상해 보세요. [핵심 판단](#key-takeaway)

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 2026년 12월 20일 Kibana 9.5.5와 9.6.0의 [작업 18개와 datafeed 18개](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)를 버전별로 대조했습니다. 아래 점수 비교에는 별도로 생성한 입력을 썼습니다. 화면은 Kibana 9.5.5에서 [실습](../08-hands-on-lab/)을 돌려 얻었습니다. 배포 형태는 기록하지 않았습니다. 로컬 Elasticsearch 9.6.0 Trial의 합성 입력 실측과 제공 작업의 설정을 구분합니다. 아래 수치는 저장된 두 회차를 재검산한 값입니다.

2026년 12월 23일 [작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)와 [결과 조회 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)를 확인했습니다. [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표에서 이상 탐지와 사전 구성 작업은 모두 Platinum과 Enterprise에 표시됩니다. 자체 구축 Platinum은 기존 고객용입니다. Trial에서 작업을 실행한 결과만으로 운영 환경의 사용 권한을 판단할 수 없습니다. [이상 탐지 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection)는 이 기능을 Elastic Stack과 Serverless의 Elasticsearch·Observability·Security 프로젝트에서 정식 기능(GA)으로 표시합니다. Serverless에서 제공 작업을 실행하지는 않았습니다.

[비교 실험 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/replay)
:::

| # | 시나리오 | 구성 |
| --- | --- | --- |
| 1 | [서비스 전체 요청 급감](#서비스-전체-요청-급감) | detector 1개, split 없음, `low_count` |
| 2 | [응답코드별 이상](#응답코드별-이상) | `count`, `partition` |
| 3 | [APM 서비스 핵심 지표 4종](#apm-서비스-핵심-지표-4종) | detector 4개, `by`와 `partition` 같이, aggregation |
| 4 | [URL을 훑는 스캐닝 IP](#url을-훑는-스캐닝-ip) | population(`over`), `high_distinct_count` |
| 5 | [수집 중단 감시](#수집-중단-감시) | `partition`, Metricbeat는 `low_count`, 로그는 `count`와 `use_null` |
| 6 | [호스트 자원 지표와 기본 noise rule](#호스트-자원-지표와-기본-noise-rule) | `high_mean`, `partition`, custom rule |
| 7 | [호스트별 드문 process](#호스트별-드문-process) | `rare`, `by`와 `partition` 같이 |
| 8 | [평소와 다른 시각의 로그인](#평소와-다른-시각의-로그인) | `time_of_day`, `by`와 `over` 같이 |
| 9 | [DNS tunneling 의심](#dns-tunneling-의심) | `high_info_content`, population, custom rule |
| 10 | [로그 메시지 패턴 급증](#로그-메시지-패턴-급증) | categorization, per-partition categorization |
| 11 | [용량 추세 예측](#용량-추세-예측) | forecast |
| 12 | [같은 목적, job 3개 vs advanced job 1개](#같은-목적-job-3개-vs-advanced-job-1개) | detector 구성을 고르는 예 |

## 서비스 전체 요청 급감

요청이 급감하면 배포 이력과 앞단의 요청 수를 대조하세요. 수집 지연도 같은 모습으로 보일 수 있습니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 전체 요청 수가 평소 패턴보다 낮아지는 순간 |
| detector | `low_count` 1개, split 없음 |
| bucket span 등 | Kibana 샘플 job은 1h, Nginx 제공 job은 15m. 둘 다 `summary_count_field_name`을 `doc_count`로 둔 aggregation 입력 |
| 왜 이렇게 | 감소만 조사할 때 [`low_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)를 씁니다. 샘플의 메모리 한도는 10mb입니다. |
| noise와 주의 | `query_delay`와 delayed data check로 수집 지연을 점검하세요. 계획된 점검은 calendar로 등록합니다. |
| 참고한 제공 job | `low_request_rate`(Kibana 샘플 웹 로그), `low_request_rate_ecs`(Nginx, Apache) |

```json
{ "function": "low_count" }
// analysis_config.summary_count_field_name: "doc_count"
```

![low_request_rate job의 Single Metric Viewer. 12월 26일에 요청이 크게 튀었지만 이상으로 표시되지 않았습니다.](../../../../assets/ml-ad/smv-lowcount-spike.jpg)

실습 화면에서 12월 26일 요청 급증에 이상 표시가 없는 이유는 `low_count`가 감소만 보기 때문입니다. 급증도 조사하려면 `count`를 검토하세요. [04의 탐지기 구분 방법](../04-reading-results/#detector가-여러-개인-job-읽기)으로 전체 요청과 응답코드별 건수를 구분하세요. 이 화면만으로 급증 원인을 알 수는 없습니다.

## 응답코드별 이상

200, 404, 500 같은 응답코드는 평소 건수부터 차이가 큽니다. 하나로 합쳐서 보면 작은 코드가 급증해도 묻혀 버립니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 응답코드별 증가나 감소와 조사할 클라이언트 후보 |
| detector | `count` 1개, `partition_field_name`: 응답코드 |
| influencer | client IP, 응답코드 |
| bucket span 등 | 샘플 job 1h(memory 10mb), Nginx 제공 job 15m(memory 100mb) |
| 왜 이렇게 | `partition`으로 코드별 기준을 따로 둡니다. `count`는 증가와 감소를 모두 분석합니다. |
| noise와 주의 | 낮은 건수를 제외하면 200 응답이 급감한 구간까지 빠질 수 있습니다. 증가만 조사할 때는 `high_count`를 검토하세요. |
| 조사하는 흐름 | 404가 급증한 시간의 influencer에서 IP를 찾고 원본 URL과 요청 순서를 확인하세요. IP만으로 스캐닝을 단정할 수 없습니다. |
| 참고한 제공 job | `response_code_rates`(샘플), `status_code_rate_ecs`(Nginx, Apache) |

```json
{ "function": "count", "partition_field_name": "response.keyword" }
```

## APM 서비스 핵심 지표 4종

지연, 처리량, 실패율, 트랜잭션 수가 같은 시각에 변했는지 서비스별로 비교합니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 서비스와 transaction type별로 네 가지 증상을 한 번에 보고, 같은 시각의 증상을 overall score 하나로 요약 |
| detector | `high_mean`(지연), `mean`(처리량), `high_mean`(실패율), `low_count`(트랜잭션 수). 모두 `by: transaction.type`, `partition: service.name` |
| influencer | `transaction.type`, `service.name` |
| datafeed | composite aggregation(60초 date_histogram + `transaction.type`, `service.name` terms)으로 요약해서 읽음. `summary_count_field_name: doc_count`, chunking off |
| bucket span 등 | 15m, memory 32mb, model plot 켬, 결과 index `custom-apm` |
| 왜 이렇게 | 네 지표가 entity 키도, bucket span도, aggregation 입력도 같아서 한 job에 두는 게 자연스럽습니다. 처리량은 급증도 급감도 의미가 있어 양쪽을 보는 `mean`을 쓰고, 지연과 실패율은 높아지는 쪽만 봅니다. |
| noise와 주의 | 서비스가 늘면 partition 값도 늘어 메모리를 더 씁니다. detector를 하나 더 넣고 싶어도 기존 job에는 못 넣어서 새 job을 만들어야 합니다. |
| 참고한 제공 job | Kibana 9.6.0 태그의 `apm_transaction` 모듈 `apm_tx_metrics` 정의에는 `low_count`를 포함해 detector가 4개이고 9.5.5 정의에는 3개입니다. [APM 이상 탐지 규칙](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-apm-anomaly-rule)에서 이 탐지기를 선택해도 기존 작업은 바뀌지 않습니다. 실제 작업의 detector 목록과 경보 규칙의 **Detector types**를 대조하세요. |

```json
"detectors": [
  { "function": "high_mean", "field_name": "transaction_latency",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "mean", "field_name": "transaction_throughput",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "high_mean", "field_name": "failed_transaction_rate",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "low_count",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" }
]
```

## URL을 훑는 스캐닝 IP

외부 IP가 자주 바뀌면 개별 이력이 짧습니다. URL 가짓수를 다른 클라이언트와 비교해 조사할 IP를 고릅니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 다른 client보다 서로 다른 URL을 유독 많이 요청하는 IP |
| detector | `high_distinct_count(url)`, `over_field_name`: client IP |
| influencer | client IP |
| bucket span 등 | 1h |
| 왜 이렇게 | `over`에 클라이언트 IP를 지정해 집단을 기준으로 각 IP의 URL 가짓수를 봅니다. |
| noise와 주의 | 검색 엔진 crawler나 사내 모니터링 봇은 원래 URL을 많이 훑습니다. datafeed query로 빼거나, filter list를 `over` field(client IP) scope에 연결하세요. population 전용 job이라 forecast는 에러가 납니다. |
| 참고한 제공 job | `url_scanning`(샘플), `source_ip_url_count_ecs`(Nginx, Apache) |

```json
{ "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" }
```

## 수집 중단 감시

로그가 줄었다면 서비스가 한산한지 수집이 끊겼는지 확인해야 합니다. 데이터 소스별 건수와 수집기 상태를 대조하세요.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 데이터 소스(dataset)별 수집량 감소 |
| detector | Metricbeat job은 `low_count` partition `event.dataset`. 로그 job은 `count` partition `event.dataset`에 `use_null: true` |
| bucket span 등 | Metricbeat job 10m(memory 15mb). 로그 job 15m, `results_retention_days` 120 |
| 왜 이렇게 | dataset마다 수집 주기와 양이 달라서 따로 baseline이 필요합니다. `use_null`을 켜면 dataset 값이 빠진 문서도 따로 지켜봅니다. |
| noise와 주의 | Agent 업그레이드나 점검 시간은 calendar로 등록합니다. ingest 지연이 잦다면 `query_delay`를 늘리세요. |
| 참고한 제공 job | `metricbeat_outages_ecs`, `log-entry-rate`(logs_ui_analysis) |

```json
{ "function": "count", "partition_field_name": "event.dataset", "use_null": true }
```

## 호스트 자원 지표와 기본 noise rule

예외 조건의 `actual`은 이 호스트의 구간 평균입니다. 비율 0.25는 25%입니다. 조사 기준인 25점과 단위가 다릅니다. 평균이 정확히 0.25라면 `lt` 조건에 걸리지 않습니다. 이 경계값은 [조건 연산자](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)의 정의로 확인했고 아래의 1시간 단위 Elasticsearch 실험에는 포함되지 않았습니다.

같은 호스트에서 10분마다 값이 하나씩 들어온다고 가정해 보세요. 여섯 번 모두 16%인 경우와 25%, 14%, 14%, 14%, 14%, 15%인 경우의 1시간 평균은 똑같이 16%입니다. 10분씩 나누면 첫 번째는 여섯 구간 모두 예외에 걸리지만 두 번째는 첫 구간만 예외를 벗어납니다. [Elasticsearch 9.6.0에서 같은 입력을 두 번 집계해](https://github.com/Munsik/engineering-notes/blob/0e49559d8b4fa19b767e2fe071e894e707234794/labs/editorial-103/windows-and-buckets/check.py) 구간별 평균을 확인했습니다. 이 평균에 예외 조건을 따로 대입했습니다. 25%에서 실제로 이상 기록이 생길지는 알 수 없습니다. 표본이 빠졌다면 누락분을 확인한 뒤 같은 구간끼리 다시 비교하세요.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 호스트별 iowait가 평소보다 높아지는 구간 |
| detector | `high_mean(system.cpu.iowait.pct)`, partition `host.name` |
| custom rule | `actual`이 0.25보다 작으면 `skip_result` |
| bucket span 등 | 10m, memory 25mb, influencer `host.name` |
| 왜 이렇게 | 호스트마다 부하 수준이 달라서 `partition`을 씁니다. `skip_result`만 지정하면 조건에 맞는 결과를 만들지 않고 모델은 해당 값으로 계속 갱신합니다. |
| noise와 주의 | 0.25라는 기준은 각자 환경의 운영 기준에 맞게 다시 정하세요. |
| 참고한 제공 job | [`high_mean_cpu_iowait_ecs` · 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)(metricbeat_system_ecs) |

```json
{
  "function": "high_mean",
  "field_name": "system.cpu.iowait.pct",
  "partition_field_name": "host.name",
  "custom_rules": [
    { "actions": ["skip_result"],
      "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 0.25 } ] }
  ]
}
```

## 호스트별 드문 process

서버마다 평소에 도는 process 목록이 다릅니다. 다른 서버에서는 흔한 process라도 이 서버에서 처음 보는 거라면 들여다볼 만합니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 호스트마다 드물게 실행된 process |
| detector | `rare` by `process.name`, partition `host.name` |
| 조사에 쓰는 필드(influencer) | 두 작업 모두 `host.name`, `host.id`, `process.name`, `user.name`, `event.module`을 사용합니다. Windows에는 `user.id`도 있습니다. Linux는 9.5.5에서 쓰던 `user.id`를 9.6.0에서 `process.executable`과 `process.args`로 바꿨습니다. |
| 분석 구간과 메모리 한도 | Linux는 45분, Windows는 2시간입니다. 두 작업의 메모리 한도는 각각 `256mb`입니다. |
| 왜 이렇게 | `partition`으로 호스트마다 분석을 따로 하고, 그 안에서 `by`로 process별 출현 이력을 봅니다. 실행 경로와 인자를 확인하려면 Linux 작업의 버전과 필드 목록부터 보세요. |
| [rare 계열 제약](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) | `exclude_frequent`와 함께 쓰지 않습니다. condition rule과 forecast는 지원하지 않습니다. 일반적인 데이터는 학습에 최소 20개 bucket이 필요합니다. 구간이 길수록 드문 사건도 구간 안에 나타나기 쉬워 덜 드물게 보이므로 짧은 구간부터 비교합니다. |
| noise와 주의 | 배포나 패치 시간은 calendar로 등록합니다. 승인된 관리 도구는 filter list를 `by` field(`process.name`) scope에 연결하세요. |
| 참고한 제공 job | `v3_rare_process_by_host_linux_ea`, `v3_rare_process_by_host_windows_ea` |

```json
{ "function": "rare", "by_field_name": "process.name", "partition_field_name": "host.name" }
```

## 평소와 다른 시각의 로그인

야간 로그인이 드문 사용자에게 새벽 3시 접속 기록이 생겼습니다. 계정 탈취를 의심하기 전에 교대 근무나 출장으로 접속 시각이 바뀌었는지 확인하세요.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 사용자별로 평소와 다른 시각에 성공한 로그인 |
| detector | `time_of_day` by `user.name`, over `source.geo.region_iso_code` |
| influencer | `source.ip`, `source.geo.region_iso_code`, `host.name`, `user.name`, `user.id`, `host.id`, `event.module` |
| bucket span 등 | 15m, memory 128mb |
| 주의 | `time_of_day`는 forecast가 안 되고 Kibana 차트에도 안 나옵니다(목록과 표로 확인). 시각 자체를 보는 분석이라 DST 전환에 직접 영향을 받을 수 있습니다. 해외 데이터가 섞인다면 DST calendar를 검토하세요. |
| noise와 주의 | 출장과 교대 이력을 먼저 확인하고, 예외를 시험할 때 제외되는 접속 기록을 대조하세요. |
| 참고한 제공 job | `auth_rare_hour_for_a_user_ea`(security_auth) |

```json
{ "function": "time_of_day", "by_field_name": "user.name", "over_field_name": "source.geo.region_iso_code" }
```

## DNS tunneling 의심

DNS query 이름의 정보량이 높으면 원본 query와 요청한 프로세스를 확인하세요. 이 지표만으로 데이터 유출을 확정할 수 없습니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 다른 도메인(eTLD)보다 정보량이 높은 DNS query |
| detector | `high_info_content(dns.question.name)`, over `dns_question_etld` |
| custom rule | `actual`이 350보다 작으면 `skip_result` |
| influencer | `destination.ip`, `host.name`, `host.id`, `dns_question_etld`, `dns.question.type`, `dns.question.name`, `source.ip` |
| bucket span 등 | 15m, memory 256mb |
| 왜 이렇게 | population 분석으로 도메인끼리 비교하고, 정보량이 일정 수준이 안 되는 결과는 rule로 지웁니다. Elastic Security 문서도 결과를 줄이는 방법으로 DNS tunneling job에 `actual` 조건 rule을 거는 예를 듭니다(문서의 예는 `packetbeat_dns_tunneling` job 이름을 씁니다). |
| 참고한 제공 job | [`dns_tunneling_ea` · 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)(security_network) |

## 로그 메시지 패턴 급증

같은 에러라도 메시지 문자열은 ID나 시각, 숫자 때문에 매번 조금씩 다릅니다. categorization은 메시지에서 변하지 않는 부분을 기준으로 category를 만들고, category별 건수를 분석합니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | dataset별로 특정 메시지 유형이 평소보다 많이 나오는 구간 |
| 설정 | `categorization_field_name: message`. detector는 `count` by `mlcategory`, partition `event.dataset`, `use_null: true` |
| per-partition categorization | `enabled: true`, `stop_on_warn: true`. `mlcategory`를 쓰는 detector는 모두 같은 partition field를 써야 합니다. |
| bucket span 등 | 15m, memory 100mb, `results_retention_days` 120, influencer `event.dataset`, `mlcategory` |
| 왜 이렇게 | dataset마다 메시지 종류가 달라서 category도 dataset별로 따로 만듭니다. `stop_on_warn`을 켜 두면 categorization이 잘 안 되는 dataset만 분석을 멈춰서, 거기에 계속 자원을 쓰지 않습니다. |
| 한국어 로그 | 기본 tokenizer(`ml_standard`)는 영어 로그를 기준으로 만들어졌습니다. 한국어 메시지라면 `categorization_analyzer`를 따로 정의하고 결과를 확인해 보세요. |
| 참고한 제공 job | `log-entry-categories-count`(logs_ui_categories) |

```json
"categorization_field_name": "message",
"per_partition_categorization": { "enabled": true, "stop_on_warn": true },
"detectors": [
  { "function": "count", "by_field_name": "mlcategory",
    "partition_field_name": "event.dataset", "use_null": true }
]
```

## 용량 추세 예측

디스크 사용률이나 트래픽처럼 꾸준히 늘어나는 지표는 이상 탐지와 함께 앞으로의 추세도 궁금해집니다. forecast는 학습된 모델로 앞으로의 값과 범위를 계산해 줍니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 호스트나 서비스별 지표의 앞으로 1~4주 추세 |
| 구성 | forecast가 되는 function(`count`, `mean`, `max` 등)에 `partition` 또는 `by` split. population, `rare`, `freq_rare`, `lat_long`, `time_of_day`, `time_of_week`는 forecast가 안 됩니다. |
| 실행 | 열려 있는 job에 forecast API 호출. `duration` 기본 1d, 결과 보관 `expires_in` 기본 14d, `max_model_memory` 기본 20mb(최대 500mb) |
| 주의 | [예측 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)는 마지막 처리 기록에서 예측을 시작합니다. `max_model_memory`가 작업 메모리 한도의 40% 이상이면 그 아래로 조정됩니다. |
| 설계할 때 | forecast가 필요한 지표는 population detector와 다른 job에 두는 편이 깔끔합니다([01장](../01-job-design/#판단-기준)). |

```json
POST _ml/anomaly_detectors/<job_id>/_forecast
{ "duration": "14d", "expires_in": "30d" }
```

## 같은 목적, job 3개 vs advanced job 1개

Kibana 샘플 웹 로그 module은 세 가지 관점을 job 3개로 나눠서 만듭니다. 같은 detector 3개를 advanced job 하나에 넣을 수도 있습니다([실습 Lab 2](../08-hands-on-lab/#lab-2-advanced-job-하나에-detector-3개)).
어느 쪽이 맞는지는 무엇을 같이 써도 되느냐에 달려 있습니다.

| 관점 | job 3개 (Kibana 샘플 module) | advanced job 1개 (detector 3개) |
| --- | --- | --- |
| 구성 | `low_request_rate`(`low_count`), `response_code_rates`(`count` partition 응답코드), `url_scanning`(`high_distinct_count` over client IP). 모두 1h | 같은 detector 3개를 한 job에. bucket span 1h 공유 |
| 결과 보기 | job마다 swim lane이 따로 나옵니다. | overall score 하나와, detector를 가로지르는 top influencer(client IP, 응답코드)를 봅니다. |
| aggregation | `low_request_rate`만 aggregation 입력(`summary_count_field_name: doc_count`)을 씁니다. | `summary_count_field_name`은 모든 detector에 걸려서 그대로 옮길 수 없습니다. 원본 문서를 읽습니다. |
| forecast | `low_request_rate`와 `response_code_rates`에서 예측합니다. `url_scanning`은 지원하지 않습니다. | 이전 Hosted 요약만으로는 어떤 detector가 예측값을 냈는지 알 수 없습니다. 08편의 별도 로컬 시험에서는 detector 0과 2의 결과만 확인했습니다. 공식 API는 `over_field_name`이 있는 작업의 예측을 지원하지 않으므로 예측할 지표는 분리하세요. |
| model plot | job마다 켜고 끌 수 있습니다. | job 단위로 한 번에 정합니다. |
| alert | rule 3개, 또는 job group 하나로 관리합니다. | rule 하나로 전체를 봅니다. detector마다 다르게 보내고 싶다면 record 결과와 KQL filter를 씁니다. |
| 변경 | 바꿀 job 하나만 다시 만들면 됩니다. | detector 하나만 바꿔도 job 전체를 다시 만들고 학습시켜야 합니다. |

한 화면에서 여러 증상을 보려면 detector를 묶으세요. forecast, aggregation, bucket span, alert 정책 중 하나라도 따로 가져가야 한다면 job을 나누는 게 낫습니다.

## 12가지 설계를 같은 시간축에서 실행한 결과

로컬 9.6.0 Trial의 두 회차는 각각 합성 입력 504시간을 1시간씩 분석했습니다. 매회 새 작업 16개를 닫은 뒤 마지막 24시간에서 잠정 결과를 뺐습니다. 아래는 시작 후 492시간이 지난 2026-12-03 12:00 UTC부터 13:00 직전까지의 최고 [`record_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)입니다. 0~100으로 정규화한 값으로 높을수록 모델이 더 이례적으로 본 기록입니다. 이후 데이터로 다시 조정될 수 있습니다. 두 회차 모두 소수 둘째 자리까지 같았습니다.

| 01 | 02 | 03 | 04 | 05 | 06 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 94.05 | 96.45 | 96.44 | 99.64 | 96.44 | 98.21 |

| 07 | 08 | 09 | 10 | 11 | 12 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 51.39 | 기록 없음 | 99.64 | 96.44 | forecast | 99.64 |

11의 예측값 6개는 시작 후 503~508시간에 해당합니다. 첫 시각은 마지막 입력 구간과 겹칩니다. 마지막 예측은 149.29이고 생성식 `100 + 0.1h`의 값은 150.80입니다.

12에서 99.64점을 낸 것은 URL 가짓수를 본 `detector_index: 2`입니다. 전체 건수 감소를 본 0번과 이를 따로 실행한 `12s0`에는 기록이 없었습니다. 01은 입력을 `service: web`으로 좁혀 94.05점이 나왔습니다. 작업의 최고점만으로 어떤 사건이 잡혔는지 판단하지 마세요. 12의 `model_bytes`는 통합 182,092바이트, 분리 합계 196,642바이트였습니다. 이 입력의 모델 크기만 비교한 값입니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [ml1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml1.json) · [ml2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml2.json)

## 작은 이상까지 걸러 내는 규칙

06의 제공 작업은 10분 단위입니다. 별도 합성 실험은 1시간 단위로 호스트 4대의 `wait`를 한 대당 한 번씩 기록했습니다. 같은 입력 2,016건을 처리한 `06base`와 `06`에서 바뀐 설정은 예외 하나입니다. 492번 구간의 `app0` 값을 바꾸고 두 번째 회차에서는 조건 순서를 뒤집었습니다. 각 조건마다 새 작업 14개를 실행한 저장 기록입니다.

| 합성 입력 | 예외 없음 → 적용, 1회 | 예외 없음 → 적용, 2회 | 나머지 23시간 중 25점 이상, 각 회차 |
| --- | --- | --- | --- |
| 평소 0.01 | 0.03 → 기록 없음 | 0.03 → 기록 없음 | 2 → 0 |
| 약한 변화 0.16 | 88.24 → 기록 없음 | 88.24 → 기록 없음 | 3 → 0 |
| 강한 변화 0.85 | 92.07 → 98.21 | 92.07 → 98.21 | 3 → 0 |

약한 변화에서 조사할 다른 세 시간은 486, 487, 493번입니다. 486번에는 같은 호스트의 값이 0.18로 뛰어 98.18점이 나왔습니다. 0.16도 조사해야 한다면 0.18이 사라진 것을 오탐 감소로 셀 수 있을까요? 저장 파일의 요약 `score`는 기록이 없어도 0입니다. 약한 변화에서는 두 회차 모두 예외를 적용한 작업의 마지막 24시간에 `records.count`가 0이었습니다. [핵심 판단](#key-takeaway)

08에서 평소와 다른 시각에 로그인 한 건을 넣은 약한 변화와 강한 변화 모두 지역 비교 유무와 관계없이 두 회차에 기록이 없었습니다. 사용자 한 명의 21일 이력으로 원인을 분리하기 어렵습니다. 제공 작업의 15분 구간에서의 결과, 실제 알림 수신과 탐지율은 확인하지 않았습니다.

<details>
<summary>492번 구간의 작업 네 개를 저장된 점수로 대조하기</summary>

각 칸은 06 기본, 06 예외 적용, 08 지역별 비교, 08 사용자만 순서입니다. 여기서 `0.00`은 모두 기록이 없어 집계할 때 채운 값입니다. 요약 점수를 해석하기 전에 기록 목록을 확인하세요.

| 조건 | 1회 | 2회 |
| --- | --- | --- |
| 정상 | 0.03 · 0.00 · 0.00 · 0.00 | 0.03 · 0.00 · 0.00 · 0.00 |
| 약한 변화 | 88.24 · 0.00 · 0.00 · 0.00 | 88.24 · 0.00 · 0.00 · 0.00 |
| 강한 변화 | 92.07 · 98.21 · 0.00 · 0.00 | 92.07 · 98.21 · 0.00 · 0.00 |

</details>

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [anomaly1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly1.json) · [anomaly2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**알려진 사건을 놓쳤다면 점수 기준을 낮추기 전에 탐지기의 집계 범위를 확인하세요. 전체 트래픽이 그대로여도 한 대가 멈췄다면 호스트별로 집계하는지 먼저 살펴보세요.**

당직자가 호스트별 평균 iowait 16%도 조사한다면 25% 미만을 제외하는 기본 규칙은 보류하세요. 입력과 분석 완료가 불확실하면 판단을 미루세요. 같은 호스트와 구간의 원본 평균을 예외 조건과 대조하세요. 호스트와 시각, 예외 적용 전후의 확정 기록을 남기세요.

합성 실험의 두 회차 모두 `app0`의 1시간 평균이 16%일 때 예외가 없으면 88.24점이었고, 예외를 적용하면 기록이 없었습니다. 조사 기준을 25점보다 낮춰도 생성되지 않은 기록은 볼 수 없습니다. 알림 수신 시간은 측정하지 않았습니다.

25% 미만을 조사에서 빼기로 정하고 운영 환경과 같은 간격으로 재검사해 필수 사건이 모두 남을 때만 규칙을 재검토하세요. [08 실습](../08-hands-on-lab/)에서는 웹 로그 작업을 합칠 때 탐지기별 결과를 비교합니다.

</aside>

| 결정 | 기준 |
| --- | --- |
| 전체 건수 급감 | `low_count`, split 없음 |
| 값마다 규모가 다른 지표 | `partition` |
| entity 자신의 과거와 다른 것 | `by`. 바깥 단위는 `partition`과 겹쳐 씀 |
| 집단과 다른 entity | `over`(population) |
| 드문 값 | `rare`, 짧은 bucket span |
| 수집이 끊긴 source | `event.dataset`별로 Metricbeat는 `low_count`, 로그는 `count`와 `use_null` |
| 평소와 다른 시각 | `time_of_day` |
| 로그 메시지 패턴 변화 | categorization |
| 용량 추세 | forecast. population, `rare`, `time_of_day` detector는 forecast가 안 됨 |
| 업무상 의미 없는 값 | custom rule |
| detector 묶기 | 같은 화면에서 증상을 같이 보려면 한 job. forecast, aggregation, bucket span, alert 정책이 다르면 나눔 |

## 참고 문서

- [Kibana anomaly detection job wizards (제공 구성 목록)](https://www.elastic.co/docs/reference/machine-learning/supplied-anomaly-detection-configurations)
- [Kibana 제공 job 설정 (data_recognizer modules)](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
