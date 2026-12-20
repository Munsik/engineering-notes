---
title: "Kibana 기본 이상 탐지 job 12가지의 detector 선택 기준"
description: "기본 job을 적용하기 전에 각 detector가 세는 값과 비교 대상을 확인합니다. 12개 시나리오에서 필드를 나눈 이유와 오탐 처리 방법을 비교합니다."
related:
  - ml/anomaly-detection/01-job-design
  - ml/anomaly-detection/08-hands-on-lab
  - ml/anomaly-detection/09-manufacturing-aiops
sidebar:
  label: 07. 실무 시나리오 12가지
  order: 7
---

서비스 전체 요청량은 일정한데 특정 호스트에서만 요청이 끊겼습니다. Kibana의 기본 이상 탐지 설정 중 어느 것이 이 변화를 볼 수 있을까요? 탐지기(detector)가 세는 값과 대상을 먼저 읽어 봅니다. [제조 현장 설계 예시](../09-manufacturing-aiops/)에서는 기본 설정으로 부족한 신호를 따로 설계합니다.

:::note[기준]
Elasticsearch, Kibana 9.x 기준입니다. 2026년 12월 20일 Kibana 9.5.5와 9.6.0의 [작업 18개와 데이터 피드 18개](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md)를 버전별로 대조했습니다. 아래 점수 비교에는 별도로 생성한 입력을 썼습니다. 화면은 Elastic Cloud Hosted 9.5.5에서 [실습](../08-hands-on-lab/)을 돌려 얻었습니다. 9.6에 들어간 기능은 9.6.0(2026년 12월 출시) 공식 문서 기준으로 적었고, `low_count` detector는 2026년 12월 14일 Elastic Cloud Hosted 9.6.0의 Kibana module 정의로 확인했습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 합성 데이터로 구성한 12개 탐지·예측 시나리오도 두 차례 확인했습니다.

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 아래에서 참조하는 사전 구성 작업도 두 등급에 포함됩니다. (2026-12-19)

[비교 실험 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/replay)
:::

| # | 시나리오 | 구성 |
| --- | --- | --- |
| 1 | [서비스 전체 요청 급감](#서비스-전체-요청-급감) | detector 1개, split 없음, `low_count` |
| 2 | [응답코드별 이상](#응답코드별-이상) | `count`, `partition` |
| 3 | [APM 서비스 핵심 지표 4종](#apm-서비스-핵심-지표-4종) | detector 4개, `by`와 `partition` 같이, aggregation |
| 4 | [URL을 훑는 스캐닝 IP](#url을-훑는-스캐닝-ip) | population(`over`), `high_distinct_count` |
| 5 | [수집 중단 감시](#수집-중단-감시) | `low_count`, `partition`, `use_null` |
| 6 | [호스트 자원 지표와 기본 noise rule](#호스트-자원-지표와-기본-noise-rule) | `high_mean`, `partition`, custom rule |
| 7 | [호스트별 드문 process](#호스트별-드문-process) | `rare`, `by`와 `partition` 같이 |
| 8 | [평소와 다른 시각의 로그인](#평소와-다른-시각의-로그인) | `time_of_day`, `by`와 `over` 같이 |
| 9 | [DNS tunneling 의심](#dns-tunneling-의심) | `high_info_content`, population, custom rule |
| 10 | [로그 메시지 패턴 급증](#로그-메시지-패턴-급증) | categorization, per-partition categorization |
| 11 | [용량 추세 예측](#용량-추세-예측) | forecast |
| 12 | [같은 목적, job 3개 vs advanced job 1개](#같은-목적-job-3개-vs-advanced-job-1개) | detector 구성을 고르는 예 |

[핵심 판단](#key-takeaway)

## 서비스 전체 요청 급감

웹 서비스 전체 요청이 평소보다 확 줄었다면 장애나 배포 실패, 앞단 네트워크 문제일 가능성이 큽니다. 보통 가장 먼저 만드는 KPI job입니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 전체 요청 수가 평소 패턴보다 낮아지는 순간 |
| detector | `low_count` 1개, split 없음 |
| bucket span 등 | Kibana 샘플 job은 1h, Nginx 제공 job은 15m. 둘 다 `summary_count_field_name`을 `doc_count`로 둔 aggregation 입력 |
| 왜 이렇게 | 늘어나는 건 관심 밖이고 줄어드는 것만 문제라서 낮은 쪽만 보는 `low_count`를 씁니다. 시계열이 하나뿐이라 메모리도 적게 들고(제공 job은 10mb) 결과를 읽기도 쉽습니다. |
| noise와 주의 | ingest 지연이 일정하게 생기면 `low_count`가 오탐을 냅니다. `query_delay`와 delayed data check부터 확인하세요. 계획된 점검은 calendar로 등록합니다. |
| 참고한 제공 job | `low_request_rate`(Kibana 샘플 웹 로그), `low_request_rate_ecs`(Nginx, Apache) |

```json
{ "function": "low_count" }
// analysis_config.summary_count_field_name: "doc_count"
```

![low_request_rate job의 Single Metric Viewer. 12월 26일에 요청이 크게 튀었지만 이상으로 표시되지 않았습니다.](../../../../assets/ml-ad/smv-lowcount-spike.jpg)

실습 데이터로 돌려 보면 방향을 정한 function이 어떻게 동작하는지 바로 보입니다. 12월 26일에 스캐닝 때문에 요청이 평소의 몇 배로 튀었는데도, 이 job은 아무것도 표시하지 않습니다. `low_count`는 줄어드는 쪽만 보기 때문입니다. 같은 시각을 양쪽 다 보는 `count` detector는 높은 score로 잡아냈습니다([04장](../04-reading-results/#detector가-여러-개인-job-읽기) 표 참고).

## 응답코드별 이상

200, 404, 500 같은 응답코드는 평소 건수부터 차이가 큽니다. 하나로 합쳐서 보면 작은 코드가 급증해도 묻혀 버립니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 응답코드별로 평소와 다른 증가나 감소, 그리고 그 원인 client |
| detector | `count` 1개, `partition_field_name`: 응답코드 |
| influencer | client IP, 응답코드 |
| bucket span 등 | 샘플 job 1h(memory 10mb), Nginx 제공 job 15m(memory 100mb) |
| 왜 이렇게 | 코드마다 규모가 다르니 `partition`으로 완전히 따로 baseline을 둡니다. `count`는 양쪽을 다 보기 때문에 200이 줄어드는 것과 404가 늘어나는 것을 모두 잡습니다. |
| noise와 주의 | 건수가 아주 적은 코드는 조금만 흔들려도 score가 납니다. `actual`이 N보다 작으면 `skip_result`하는 condition rule을 두세요. 늘어나는 쪽만 보고 싶다면 `high_count`를 씁니다. |
| 조사하는 흐름 | 404가 급증한 구간을 누르면 influencer에 특정 client IP가 보여서, 스캐닝인지 바로 판단할 수 있습니다(Kibana 튜토리얼의 예). |
| 참고한 제공 job | `response_code_rates`(샘플), `status_code_rate_ecs`(Nginx, Apache) |

```json
{ "function": "count", "partition_field_name": "response.keyword" }
```

## APM 서비스 핵심 지표 4종

한 서비스의 지연, 처리량, 실패율, 트랜잭션 수는 같은 장애가 서로 다른 모습으로 드러난 것입니다. Elastic APM이 제공하는 job은 이 네 지표를 detector 4개로 한 job에 묶어 둡니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 서비스와 transaction type별로 네 가지 증상을 한 번에 보고, 같은 시각의 증상을 overall score 하나로 요약 |
| detector | `high_mean`(지연), `mean`(처리량), `high_mean`(실패율), `low_count`(트랜잭션 수). 모두 `by: transaction.type`, `partition: service.name` |
| influencer | `transaction.type`, `service.name` |
| datafeed | composite aggregation(60초 date_histogram + `transaction.type`, `service.name` terms)으로 요약해서 읽음. `summary_count_field_name: doc_count`, chunking off |
| bucket span 등 | 15m, memory 32mb, model plot 켬, 결과 index `custom-apm` |
| 왜 이렇게 | 네 지표가 entity 키도, bucket span도, aggregation 입력도 같아서 한 job에 두는 게 자연스럽습니다. 처리량은 급증도 급감도 의미가 있어 양쪽을 보는 `mean`을 쓰고, 지연과 실패율은 높아지는 쪽만 봅니다. |
| noise와 주의 | 서비스가 늘면 partition 수만큼 메모리가 늘어납니다. detector를 하나 더 넣고 싶어도 기존 job에는 못 넣어서 새 job을 만들어야 합니다. |
| 참고한 제공 job | `apm_tx_metrics`(apm_transaction module). `low_count` detector는 Elastic Stack 9.6부터 새로 만든 APM job에 들어갑니다. 그 전에 만든 job에는 detector가 3개이고, 넣으려면 job을 지우고 다시 만들어야 합니다. close만 해 두면 그 환경의 APM job이 남아 있어 새 job이 만들어지지 않습니다. 다시 만든 뒤에는 기존 APM anomaly rule마다 **Detector types**에서 low transaction count를 골라 저장해야 급감 알림이 옵니다. Elastic Cloud Hosted 9.6.0에서 `apm_transaction` module의 `apm_tx_metrics`에는 `low_count`를 포함해 detector가 4개였고, 업그레이드 전에 만든 lab의 APM job은 3개 그대로였습니다. |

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

외부 IP는 수도 많고 대부분 잠깐 왔다 가기 때문에 IP마다 baseline을 만들기 어렵습니다. 같은 시간대의 다른 IP들과 비교하는 편이 낫습니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 다른 client보다 서로 다른 URL을 유독 많이 요청하는 IP |
| detector | `high_distinct_count(url)`, `over_field_name`: client IP |
| influencer | client IP |
| bucket span 등 | 1h |
| 왜 이렇게 | population 분석은 entity가 많아도 하나씩 분석하는 것보다 자원을 덜 쓰고, 처음 보는 IP도 같은 시간대의 다른 IP와 비교할 수 있습니다. |
| noise와 주의 | 검색 엔진 crawler나 사내 모니터링 봇은 원래 URL을 많이 훑습니다. datafeed query로 빼거나, filter list를 `over` field(client IP) scope에 연결하세요. population 전용 job이라 forecast는 에러가 납니다. |
| 참고한 제공 job | `url_scanning`(샘플), `source_ip_url_count_ecs`(Nginx, Apache) |

```json
{ "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" }
```

## 수집 중단 감시

로그나 메트릭 수집이 소리 없이 멈추면 다른 감시가 전부 무력해집니다. dataset별로 건수가 평소보다 줄었는지 봅니다.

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

CPU iowait처럼 값이 원래 아주 작은 지표는, 통계적으로는 크게 변했어도 실제로는 아무 영향이 없는 경우가 많습니다. Elastic이 제공하는 job은 이런 noise를 custom rule로 미리 막아 둡니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 호스트별 iowait가 평소보다 높아지는 구간 |
| detector | `high_mean(system.cpu.iowait.pct)`, partition `host.name` |
| custom rule | `actual`이 0.25보다 작으면 `skip_result` |
| bucket span 등 | 10m, memory 25mb, influencer `host.name` |
| 왜 이렇게 | 호스트마다 부하 수준이 달라서 `partition`을 씁니다. rule은 의미 있는 수준 아래의 결과만 지우고, 모델 학습에는 그대로 반영합니다(`skip_result`만 줬기 때문). |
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
| [rare 계열 제약](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) | `exclude_frequent`와 함께 쓰지 않습니다. condition rule과 forecast는 지원하지 않습니다. 일반적인 데이터는 학습에 최소 20개 bucket이 필요합니다. 긴 구간에서는 드문 사건도 매 구간에 나타날 수 있어 짧은 구간부터 비교합니다. |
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
| noise와 주의 | 교대 근무자나 출장자는 filter list를 `by` field(`user.name`) scope에 연결합니다. |
| 참고한 제공 job | `auth_rare_hour_for_a_user_ea`(security_auth) |

```json
{ "function": "time_of_day", "by_field_name": "user.name", "over_field_name": "source.geo.region_iso_code" }
```

## DNS tunneling 의심

DNS 질의 이름에 데이터를 실어서 빼돌리면, 질의 문자열의 정보량(무작위성)이 평소보다 커집니다.

| 항목 | 내용 |
| --- | --- |
| 보려는 것 | 다른 도메인(eTLD)보다 정보량이 높은 DNS 질의 |
| detector | `high_info_content(dns.question.name)`, over `dns_question_etld` |
| custom rule | `actual`이 350보다 작으면 `skip_result` |
| influencer | `destination.ip`, `host.name`, `host.id`, `dns_question_etld`, `dns.question.type`, `dns.question.name`, `source.ip` |
| bucket span 등 | 15m, memory 256mb |
| 왜 이렇게 | population 분석으로 도메인끼리 비교하고, 정보량이 일정 수준이 안 되는 결과는 rule로 지웁니다. Elastic Security 문서도 결과를 줄이는 방법으로 DNS tunneling job에 `actual` 조건 rule을 거는 예를 듭니다(문서의 예는 이전 이름인 `packetbeat_dns_tunneling` job 기준). |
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
| 주의 | job당 동시에 3개까지 돌릴 수 있습니다. 메모리 상태가 정상일 때만 돌고, 학습 초반의 forecast는 잘 맞지 않습니다. 예측하려는 기간만큼의 과거 데이터가 있어야 합니다. |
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
| forecast | `low_request_rate`와 `response_code_rates`는 forecast가 됩니다. `url_scanning`은 에러가 납니다. | 9.5.5에서 해 보면 에러 없이 끝나고, population detector를 뺀 나머지 두 detector의 forecast만 만들어집니다. |
| model plot | job마다 켜고 끌 수 있습니다. | job 단위로 한 번에 정합니다. |
| alert | rule 3개, 또는 job group 하나로 관리합니다. | rule 하나로 전체를 봅니다. detector마다 다르게 보내고 싶다면 record 결과와 KQL filter를 씁니다. |
| 변경 | 바꿀 job 하나만 다시 만들면 됩니다. | detector 하나만 바꿔도 job 전체를 다시 만들고 학습시켜야 합니다. |

같은 화면에서 증상을 같이 보는 게 목적이라면 detector를 묶으세요. forecast, aggregation, bucket span, alert 정책 중 하나라도 따로 가져가야 한다면 job을 나누는 게 낫습니다.
Elastic이 샘플 module을 job 3개로 나눈 것도, job마다 맞는 입력 방식(aggregation)과 forecast를 살리려는 선택으로 보입니다.

## 12가지 설계를 같은 시간축에서 실행한 결과

로컬 9.6.0 Trial에서 합성 데이터 504시간을 1시간 버킷으로 두 번 재생했습니다. 매회 새 job 16개를 닫은 뒤 마지막 24시간의 확정 record를 읽었습니다. 아래는 시작 후 492시간째 주입한 사건의 최대 `record_score`입니다. record가 없으면 표에서만 0으로 표시합니다. 두 회차의 소수 둘째 자리 값이 같았습니다.

| 01 | 02 | 03 | 04 | 05 | 06 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 94.05 | 96.45 | 96.44 | 99.64 | 96.44 | 98.21 |

| 07 | 08 | 09 | 10 | 11 | 12 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 51.39 | 0 | 99.64 | 96.44 | forecast | 99.64 |

25 이상을 조사 대상으로 잡으면 06은 `actual < 0.25`를 제외했을 때 나머지 23시간 중 기준을 넘긴 시간이 3개에서 0개로 줄었습니다. 작은 변화도 중요하면 이 규칙이 놓치는 사례를 먼저 확인하세요. 08은 평소와 다른 시간에 로그인 한 건을 넣어도 두 번 모두 record가 없었습니다. 낮은 점수만 보고 안전하다고 판단하지 말고 사용자별 이력과 비교 집단을 바꿔 보세요.

11은 선형 용량 추세에 대해 두 번 모두 6개 예측치를 냈습니다. 마지막 시점(h=508)의 예측은 149.29, 생성식 `100 + 0.1h`는 150.80입니다. 12는 같은 혼합 입력에서 통합 `model_bytes`가 182,092로 분리 합계 196,642보다 7.4% 작았지만 분리한 전체 low_count도 0이었습니다. 01처럼 서비스로 좁힌 결과와 구별하세요. 단순화한 필드로 검증한 결과이며 실제 공격 탐지율이나 패키지 기본 성능으로 해석할 수 없습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [ml1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml1.json) · [ml2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml2.json)

## 작은 이상까지 걸러 내는 규칙

9.6.0에서 배경 부하는 고정하고 492시간째 입력을 바꿨습니다. 정상, 약한 변화, 강한 변화마다 새 job 14개를 두 번 실행했습니다. 아래는 각 시간의 최고 확정 점수입니다. 왼쪽부터 **06 기본 / 06 예외 적용 / 08 지역별 비교 / 08 사용자만** 순서입니다. 결과가 없는 경우 0으로 표시했습니다.

| 조건 | 1회 | 2회 |
| --- | --- | --- |
| 정상 | 0.03 · 0.00 · 0.00 · 0.00 | 0.03 · 0.00 · 0.00 · 0.00 |
| 약한 변화 | 88.24 · 0.00 · 0.00 · 0.00 | 88.24 · 0.00 · 0.00 · 0.00 |
| 강한 변화 | 92.07 · 98.21 · 0.00 · 0.00 | 92.07 · 98.21 · 0.00 · 0.00 |

호스트 대기 비율이 0.16인 약한 사건은 원래 88.24점이었지만 `actual < 0.25` 예외를 적용하니 사라졌습니다. 나머지 23시간 중 25점을 넘거나 같은 시간도 3개에서 0개로 줄었습니다. 반면 0.85인 강한 사건은 예외 후에도 98.21점이었습니다. 억제하려는 잡음과 놓치면 안 되는 작은 사건을 함께 넣어 임계값을 정하세요.

평소와 다른 시각의 로그인 한 건은 지역 비교를 없애도 두 번 모두 잡히지 않았습니다. 사용자 한 명의 21일 이력과 1시간 버킷으로는 미탐 원인을 분리할 수 없습니다. 15분 기본 예시의 성능으로 일반화하지 마세요.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [anomaly1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly1.json) · [anomaly2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**기본 job이 알려진 사건을 놓쳤다면 임계값을 낮추기 전에 detector의 집계 범위를 확인하세요.**

전체 오류 건수가 평소와 같아도 한 서비스에 장애가 날 수 있습니다. 임계값은 그대로 두고 알려진 장애를 다시 넣어 보세요. 전체 합계에 묻힌다면 서비스별로 나눠 같은 시간대를 비교하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 전체 건수 급감 | `low_count`, split 없음 |
| 값마다 규모가 다른 지표 | `partition` |
| entity 자신의 과거와 다른 것 | `by`. 바깥 단위는 `partition`과 겹쳐 씀 |
| 집단과 다른 entity | `over`(population) |
| 드문 값 | `rare`, 짧은 bucket span |
| 수집이 끊긴 source | `low_count`, `partition`, `use_null` |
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
