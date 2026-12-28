---
title: "Elasticsearch ML의 model_memory_limit과 노드 용량 산정"
description: "호스트가 바뀌면 전체 기간과 15분 구간별로 고유한 이름을 다시 셉니다. 작업의 메모리 최고치와 적용 한도, 노드 배정 상태를 확인합니다."
related:
  - ml/anomaly-detection/11-many-jobs
  - ml/anomaly-detection/01-job-design
  - operations/01-daily-checks
sidebar:
  label: 03. 메모리와 규모
  order: 3
tags: [anomalies, performance]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

매일 밤 서버를 교체하는 서비스에서 15분마다 호스트별 요청 건수를 분석합니다. 한 구간에 보이는 호스트는 여전히 최대 500대인데, 한 달 치 로그에서 중복을 뺀 호스트 이름은 500개에서 5,000개로 늘었습니다. 기존 메모리 한도를 유지해도 될까요?

먼저 한 달 동안 등장한 이름 5,000개와 한 구간의 최댓값 500개를 구분해 메모리를 다시 추정하세요. 한도를 바꿀지는 호스트가 교체되는 기간을 재생하면서 작업이 실제로 쓴 메모리와 그때의 한도를 대조한 뒤 정합니다.

:::note[정정 · 2026년 12월 19일]
이전 설명은 작업의 대기 옵션만 다뤘습니다. ML 노드가 없는 환경에서는 열기 요청의 성공과 실제 할당을 구분해야 합니다.
:::

:::note[기준]
Elasticsearch와 Kibana 9.x의 자체 구축과 Elastic Cloud Hosted(ECH)를 다룹니다. 도입부는 가상 사례입니다. 2026년 12월 25일에 [Elasticsearch 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch) 실험 기록과 공식 문서를 대조했습니다. Elastic은 [이상 탐지](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection)를 Elastic Stack에서, [ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)을 자체 구축과 ECH에서 정식 지원(GA)으로 표시합니다.

2026년 12월 27일에는 [11장의 로컬 9.6.0 Trial 기록](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/README.md)을 다시 대조했습니다. [12월 18일 환경과 입력](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)은 이전 시험의 기록입니다.

[자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 머신러닝 절의 Anomaly detection 항목(Single metric and multi-metric 등)은 Platinum과 Enterprise에 표시됩니다. 자체 구축 Platinum은 기존 고객용입니다.
:::

[핵심 판단](#key-takeaway)

## 메모리 추정

[추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)에 넣을 고유값 수는 필드의 역할에 따라 다릅니다. 호출에는 클러스터 권한 `manage_ml`이 필요합니다.

| 입력 | 계산할 값 |
| --- | --- |
| `overall_cardinality` | detector가 `by_field_name`, `over_field_name`, `partition_field_name`으로 쓰는 각 필드의 분석 기간 전체 고유값 수 |
| `max_bucket_cardinality` | 각 influencer 필드의 bucket별 고유값 수 중 최댓값. influencer에 없는 필드는 이 항목에 넣어도 추정에 영향을 주지 않습니다. |

아래 작업은 `host.name`으로 호스트마다 기준선을 따로 학습하고(`partition_field_name`), 이상에 영향을 준 호스트도 찾습니다(`influencers`). 두 입력을 500으로 시작한 뒤 전체 값만 5,000으로 바꿔 보세요. 같은 호스트가 여러 번 등장하므로 bucket별 고유값 수를 더하면 중복될 수 있습니다.

```http
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "function": "count", "partition_field_name": "host.name" }
    ],
    "influencers": ["host.name"]
  },
  "overall_cardinality": { "host.name": 500 },
  "max_bucket_cardinality": { "host.name": 500 }
}
```

15분당 최대 호스트 수를 500대로 고정하고 전체 호스트 수만 500대에서 5,000대로 늘렸습니다. [9.6.0 두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)에서 추정값은 모두 `26mb`에서 `167mb`로 바뀌었습니다. 여기서 `167mb`는 API가 반환한 `model_memory_estimate`입니다. 모델을 학습하지 않았으므로 실제 최고치가 얼마인지, 이 값으로 한도를 정해도 될지는 알 수 없습니다.

전체 고유값 수를 모를 때는 어떻게 될까요? [별도 9.6.0 시험](https://github.com/Munsik/engineering-notes/tree/582aa64c1163a9871eed52af7c76461bee4e7560/labs/editorial-103/collector-and-cardinality)에서 위 요청의 `overall_cardinality`만 생략하자 두 회차 모두 HTTP 400이 돌아왔습니다. 15분당 최댓값만으로는 호스트별 분할에 필요한 입력을 채울 수 없습니다. 전체 고유값 수를 500으로 다시 지정하자 두 번 모두 `26mb`가 나왔습니다.

[09장의 로그 작업](../09-manufacturing-aiops/#메모리-추정)에서는 반대로 한 bucket의 `trace.id` 고유값 수가 중요합니다. 실제 최댓값을 모르면 가정한 값과 측정값을 구분해 적고, 서비스가 가장 바쁜 구간을 포함해 다시 세세요.

호스트가 일부만 바뀌면 어떻게 셀까요? 첫 15분에는 a와 b가 각각 한 건을 보냅니다. 다음 15분에도 두 건이 들어오지만 누가 보냈는지에 따라 전체 고유값 수가 달라집니다.

| 다음 15분의 호스트 | 두 구간에 등장한 호스트 | 전체 고유값 수 | 구간별 최댓값 |
| --- | --- | ---: | ---: |
| a, b | a, b | 2 | 2 |
| a, c | a, b, c | 3 | 2 |
| c, d | a, b, c, d | 4 | 2 |

가운데 행에서 두 구간의 호스트 수를 더하면 a를 두 번 셉니다. [기존 합성 시험](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking)은 첫 행에서 마지막 행으로 바꿨다가 되돌리는 과정을 두 번 반복했습니다. 가운데 행은 일부 교체를 설명하기 위해 별도로 계산한 예입니다. 네 건을 모두 처리해도 어느 호스트를 학습했는지는 처리 건수로 알 수 없습니다.

## 메모리 상태 읽기

대표 구간을 재생하면서 [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)를 여러 번 저장하세요. 조회에는 클러스터 권한 `monitor_ml`이 필요합니다.

```http
GET _ml/anomaly_detectors/<job_id>/_stats
```

먼저 datafeed와 같은 기간과 조회 조건으로 입력 대상의 `host.name` 목록을 뽑아 예상 목록과 비교하세요. 같은 작업의 재생 전후 `jobs[0].data_counts.processed_record_count` 차이는 그동안 작업에 보낸 예상 레코드 수와 대조합니다. datafeed에서 미리 집계했다면 [작업은 집계된 입력을 받으므로](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation) 예상 레코드 수도 집계 후 단위로 셉니다. 처리 건수가 모자라면 같은 기간의 날짜 오류(`invalid_date_count`)와 시간 순서 오류(`out_of_order_timestamp_count`) 증가분도 확인하세요.

각 응답의 `jobs[0].model_size_stats`에서 서버가 통계를 기록한 시각(`log_time`), 사용량(`model_bytes`), 한도(`model_bytes_memory_limit`), 최고치(`peak_model_bytes`)와 [메모리 상태](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)를 함께 저장하세요. 응답에 한도나 최고치가 없으면 누락으로 기록하세요. 최고치는 모델이 지금까지 사용한 메모리의 최댓값입니다. 재생 전부터 같은 최고치였다면 이번 재생에서 그만큼 썼는지는 알 수 없습니다.

| `memory_status` | 해석과 조치 |
| --- | --- |
| `ok` | 조회한 상태는 정상입니다. 처리 건수와 이전 상태도 확인합니다. |
| `soft_limit` | 공식 경보 문서의 설명은 한도의 60% 초과입니다. 오래 쓰지 않은 모델을 더 적극적으로 정리합니다. 분류 작업에서는 새 분류 예시도 저장하지 않습니다. 반복되면 분할 대상과 최고치를 점검합니다. |
| `hard_limit` | 새 대상을 모델링하지 못합니다. 한도를 올릴 여력이 있는지 확인하거나 작업 범위를 나눕니다. datafeed만 재시작해도 놓친 대상이 복구된다고 가정하지 마세요. |

마지막 상태가 `ok`라면 메모리에 여유가 있을까요? [11장의 호스트별 비교](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/PLAN.md)에서 저장한 통계를 다시 살펴봤습니다. 앞의 `count` 추정과 달리 호스트마다 `high_mean` 작업 하나로 15분 구간별 지연 시간의 평균 상승을 탐지한 시험입니다.

독립된 Linux 환경 두 곳에서 노드 한 대씩 사용했습니다. 각 노드에서 [호스트 50대의 작업](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/split.py)을 두 번 실행했습니다. 두 번째에는 순서를 뒤집었습니다. 작업마다 `16mb`를 요청하고 합성 레코드 4,032건을 처리했습니다. 작업 200개를 각각 닫은 뒤 확인한 상태는 모두 `ok`였습니다. 최고치는 마지막 `model_bytes`와 같았고 표시된 한도 16,777,216바이트보다 컸습니다.

| 1회차 호스트 `h46` | 최고치(바이트) | `model_bytes_exceeded` |
| --- | ---: | ---: |
| [환경 1](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/results/env1/split/stats-unfiltered.json) | 26,906,624 | 0 |
| [환경 2](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/results/env2/split/stats-unfiltered.json) | 25,067,520 | 0 |

사전 예상은 편차 1% 이내였습니다. [네 쌍을 비교](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/analyze.py)했을 때 같은 호스트의 상대 차이가 가장 큰 사례가 위 표입니다. 둘째 행을 분모로 계산하면 7.34%입니다. 한 번 관측한 최고치로 작업 한도를 정하지 마세요.

[경보 문서](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)에서 `model_bytes_exceeded`는 마지막으로 메모리 할당에 실패했을 때 한도를 넘은 양입니다. 최고치가 한도보다 커도 이 값은 0일 수 있습니다. 이 시험은 마지막 상태가 `ok`가 아니면 멈춥니다. 실행 중 상태 변화나 실패율은 알 수 없습니다.

[12월 18일 ECH 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)은 응답을 필터링해 모델 크기 통계에서 `model_bytes`와 `memory_status`만 남겼습니다. 한도와 최고치가 빠져 있어 이 기록으로는 메모리 여유를 판단할 수 없습니다.

[별도 9.6.0 Trial 시험](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades)에서는 `count` 작업에 `16mb`를 요청했습니다. 입력 전부터 한도 16,777,216과 최고치가 표시되리라 예상했지만 두 노드에서 모두 예상과 달랐습니다. 새 노드 두 곳에서 같은 초기 조회를 반복하고 작업마다 합성 레코드 두 건을 한 번에 보낸 뒤 작업을 닫았습니다.

| 조회 시점 | 한도 필드의 응답값 | 최고치 |
| --- | ---: | --- |
| 작업을 연 뒤, 입력 전 | `16` | 응답에 필드 없음 |
| 첫 건 처리 직후 | 조회하지 않음 | 조회하지 않음 |
| 두 건 처리 후 작업을 닫은 뒤 | `16,777,216` | 1회차 23,068,672바이트, 2회차 23,592,960바이트 |

이 실험에서 두 건을 한 번에 보냈습니다. 첫 건 직후의 한도와 최고치는 둘 다 알 수 없습니다. 표의 `16`은 입력 전에만 관측한 값입니다. 한도 표시가 언제 바뀌었는지 알 수 없으므로 입력 전 값을 바이트로 간주해 사용률을 계산하지 마세요. 종료 후 최고치는 두 회차 모두 표시된 한도를 웃돌았고 524,288바이트 차이가 났습니다. 두 작업이 종료 후 보고한 `ok`만으로는 실행 중에도 계속 정상이었는지 알 수 없습니다.

다음 재생에서는 필터를 빼고 호스트 교체 전후에 통계를 저장하세요. 같은 작업에서 한도가 유지된 기간의 사용량과 최고치를 한도와 대조합니다. 한도나 최고치가 빠지면 한도 유지 결정을 보류하세요. 요청값으로 적용 한도를 대신하거나 마지막 사용량을 최고치로 간주하면 메모리에 여유가 있는지 판단하기 어렵습니다. [핵심 판단](#key-takeaway)

## 규모를 키울 때 먼저 볼 설정

[작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)와 [규모별 운영 지침](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)에 따르면 `model_memory_limit`은 모델 분석에 필요한 메모리의 근사 한도입니다. 호스트 교체로 사용량이 늘었다면 먼저 분할 기준과 `model_prune_window`를 살펴보세요. 15분 구간 20개는 5시간이므로 이 예에서 새 작업의 기본 정리 기간은 더 긴 30일입니다. 결과 보관 기간을 줄이면 저장하는 결과가 줄어듭니다. 오래 쓰지 않은 호스트의 모델을 언제 정리할지는 별도 설정입니다.

| 설정 | 기본값과 변경 기준 |
| --- | --- |
| `model_memory_limit` | 기본 `1024mb`. 클러스터의 `xpack.ml.max_model_memory_limit`이 0보다 크고 `1024mb` 미만이면 그 값을 기본으로 씁니다. |
| `model_prune_window` | 9.x 신규 작업은 `30d`와 bucket span 20배 중 긴 쪽입니다. 직접 지정할 때는 bucket span의 배수로 설정합니다. 너무 짧으면 드물게 나타나는 대상의 모델이 정리될 수 있습니다. |
| `results_index_name` | 큰 작업에는 전용 결과 index를 고려하세요. 공유에서 전용으로 옮기려면 복제하거나 새로 만듭니다. |
| `model_plot_config` | 켜면 bucket마다 분할값별로 결과 문서가 한 건씩 쌓입니다. `terms`로 수집 대상을 제한하면 지정한 값만 Single Metric Viewer에서 볼 수 있습니다. 끄면 모델 범위 음영이 사라집니다. |
| `results_retention_days` | 기본은 무기한이며 사전 정의된 로그 구성은 120일입니다. 최신 bucket 결과 시각을 기준으로 계산합니다. |
| `renormalization_window_days` | 점수 재조정 기간은 기본 30일과 bucket span 100배 중 긴 쪽입니다. |
| `model_snapshot_retention_days` | 신규 작업은 최신 스냅샷 기준 기본 10일입니다. `daily_model_snapshot_retention_after_days` 기본값은 1일로, 그보다 오래된 날에는 첫 스냅샷만 남깁니다. |
| `background_persist_interval` | 기본은 3~4시간 사이 임의 값이고 최소 1시간입니다. 수 GB 모델은 저장에 10~20분이 걸릴 수 있습니다. |

자체 구축에서는 먼저 클러스터 상한을 확인하세요. 상한을 생략하면 수동 설정에서는 `0`(제한 없음), 메모리 비율을 자동으로 계산할 때는 현재 클러스터에 배정할 수 있는 가장 큰 한도가 기본값입니다. [자체 구축 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap) 상한을 `64mb`로 두고 작업을 만들었습니다. 한도를 생략한 작업과 `64mb`를 명시한 작업 모두 `64mb`로 생성됐습니다. `65mb` 요청은 HTTP 400으로 거절됐습니다. 상한을 `32mb`로 낮춰도 기존 두 작업은 `64mb`였고, 한도를 생략하고 새로 만든 작업만 `32mb`였습니다. 작업을 열지 않았으므로 노드에 배정될지는 알 수 없습니다.

한도를 올릴 때는 [datafeed를 멈추고 작업을 닫은 뒤](../06-operations/#설정을-바꾸는-순서) 변경하세요. [Kibana 9.5.0](https://www.elastic.co/docs/release-notes/kibana)부터 작업 편집 화면에서 추정값이 현재 값과 다르면 Apply로 반영할 수 있습니다. 현재 모델 사용량보다 낮게 설정하려면 새 작업이 필요합니다. `hard_limit`으로 놓친 대상까지 분석해야 한다면 원본 보존과 가용 용량을 확인하고 한도를 높인 새 작업에서 해당 기간을 재생하세요.

## ML node 구성

가장 큰 작업은 ML 노드 한 대에 들어가야 합니다. 동시에 열 작업을 모두 수용할 총량도 따로 확인하세요. [50대 호스트 비교와 배치 한계](../11-many-jobs/)에서는 여러 작업을 함께 열 때의 제약을 다룹니다.

자체 구축에서 `xpack.ml.use_auto_machine_memory_percent`가 켜져 있으면 고정 비율을 무시합니다. 수동 설정에서 `xpack.ml.max_machine_memory_percent`의 기본값은 30%입니다. 공식 지침의 90% 예시는 RAM 24 GB 이상, JVM heap 2 GB, 다른 소프트웨어가 없는 전용 노드를 전제합니다. ECH에서는 자동 확장을 켜도 확장 가능한 최대 노드 크기를 확인하세요.

[job 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 `allow_lazy_open`과 [클러스터 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 `xpack.ml.max_lazy_ml_nodes`를 함께 봅니다. 자체 구축에서 이 설정으로 배정을 기다리려면 외부에서 ML 노드를 추가할 수 있어야 합니다. 운영자 권한 기능이 켜져 있으면 운영자만 이 클러스터 설정을 바꿀 수 있습니다.

[ML 역할이 없는 9.6.0 노드에서 두 번](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy) 네 가지 조합을 시험했습니다. 두 값이 각각 `false`와 0일 때는 HTTP 429였고 작업은 `closed`였습니다. 작업 옵션만 켜거나 클러스터 값을 1로 두거나 둘 다 바꾼 세 경우는 HTTP 200과 `opened: true`가 왔지만 `node`는 빈 문자열이었습니다. 직후 `GET _ml/anomaly_detectors/<job_id>/_stats`에서 세 작업 모두 `opening`이었습니다. `state`와 `assignment_explanation`을 확인하세요. 한 회차 안에서는 앞서 배정을 기다리던 작업을 그대로 뒀습니다. 실제 노드가 추가되기까지 걸리는 시간이나 기존 ML 노드의 메모리가 부족한 경우는 시험하지 않았습니다.

[열기 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)의 `node`가 비어 있으면 전환을 보류하세요. 통계에 노드가 배정되고 상태가 `opened`로 바뀐 뒤 datafeed를 시작해 처리 건수가 늘어나는지 확인합니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**분할 필드의 고유값 수로 메모리를 추정하고, 실제 최고치와 적용 한도를 비교해 한도를 유지할지 정하세요.**

작업 수가 같아도 호스트가 자주 바뀌면 학습할 대상이 늘 수 있습니다. 15분당 최대 500대로 고정한 시험에서 전체 호스트 수를 500대에서 5,000대로 늘리자 메모리 추정값이 `26mb`에서 `167mb`로 바뀌었습니다.

운영자는 재생 전후에 호스트 목록과 예상·처리 건수를 대조하세요. 실제 적용 한도나 최고치를 확인할 수 없다면 결정을 보류하세요. 대상과 건수가 맞고 `ok`가 유지되며 최고치에도 여유가 있으면 한도를 유지하세요. `hard_limit`이 나타나면 한도를 높이거나 작업을 나눌 수 있는지 검토하고 노드 배정 전에는 전환을 보류하세요.

</aside>

## 참고 문서

- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Estimate job model memory usage (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
