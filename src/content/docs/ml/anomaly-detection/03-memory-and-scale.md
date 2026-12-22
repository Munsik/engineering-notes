---
title: "Elasticsearch ML의 model_memory_limit과 노드 용량 산정"
description: "job 수와 함께 split 필드의 고유값 수를 확인합니다. 모델 메모리를 추정한 뒤 실제 사용량과 pruning 여부를 보고 ML 노드 용량을 정합니다."
related:
  - ml/anomaly-detection/11-many-jobs
  - ml/anomaly-detection/01-job-design
  - operations/01-daily-checks
sidebar:
  label: 03. 메모리와 규모
  order: 3
---

서비스를 하나 더 연 뒤에도 15분 구간마다 보이는 호스트는 최대 500대입니다. 그런데 호스트가 계속 교체돼 한 달 동안 서로 다른 호스트가 5,000대까지 늘었다면, 호스트별로 학습하는 이상 탐지 작업의 메모리 한도를 그대로 둬도 될까요?

:::note[정정 · 2026년 12월 19일]
이전 설명은 작업의 대기 옵션만 다뤘습니다. ML 노드가 없는 환경에서는 열기 요청의 성공과 실제 할당을 구분해야 합니다.
:::

:::note[기준]
Elasticsearch와 Kibana 9.x의 자체 구축과 Elastic Cloud Hosted(ECH)를 다룹니다. 2026년 12월 22일에 공식 문서와 9.6.0 합성 실험 기록을 대조했습니다. 위 한 달은 설명을 위한 가정입니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

[자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 Machine learning anomaly detection은 Platinum과 Enterprise에 표시됩니다. 자체 구축 Platinum은 기존 고객용입니다.
:::

[핵심 판단](#key-takeaway)

## 메모리 추정

[추정 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)에 넣을 고유값 수는 필드의 역할에 따라 다릅니다. 호출에는 클러스터 권한 `manage_ml`이 필요합니다.

| 입력 | 계산할 값 |
| --- | --- |
| `overall_cardinality` | detector가 `by_field_name`, `over_field_name`, `partition_field_name`으로 쓰는 각 필드의 분석 기간 전체 고유값 수 |
| `max_bucket_cardinality` | 각 influencer 필드의 bucket별 고유값 수 중 최댓값. influencer에 없는 필드는 이 항목에 넣어도 추정에 영향을 주지 않습니다. |

아래 작업은 `host.name`으로 호스트마다 기준선을 따로 학습하고(`partition_field_name`), 이상에 영향을 준 호스트도 찾습니다(`influencers`). 두 입력을 500으로 시작한 뒤 전체 값만 5,000으로 바꿔 보세요. 같은 호스트가 여러 번 등장하므로 bucket별 고유값 수를 더하면 중복될 수 있습니다.

```json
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

위 요청에서 bucket당 최대 host 수는 500으로 고정하고 전체 host 수만 500에서 5,000으로 바꿨습니다. [9.6.0 두 회차](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)에서 추정값은 모두 `26mb`에서 `167mb`로 바뀌었습니다. 이 시험은 모델을 학습하지 않았습니다. 5,000대의 실제 사용량이 추정값보다 큰지 작은지는 알 수 없습니다.

[09장의 로그 작업](../09-manufacturing-aiops/#메모리-추정)에서는 반대로 한 bucket의 `trace.id` 고유값 수가 중요합니다. 실제 최댓값을 모르면 가정한 값과 측정값을 구분해 적고, 서비스가 가장 바쁜 구간을 포함해 다시 세세요.

[별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking)에서 15분씩 두 구간에 호스트 두 대씩 기록했습니다. 두 구간에 모두 a와 b가 있으면 전체는 두 대입니다. 두 번째 구간만 c와 d로 바꾸면 전체는 네 대가 됩니다. 두 번 모두 원래대로 돌리면 다시 두 대였습니다. 세 경우 모두 문서는 네 건이었습니다. 건수만 대조하면 호스트 교체를 놓칩니다. 이 시험에서는 호스트 목록만 확인했고 각 호스트의 모델은 만들지 않았습니다.

## 메모리 상태 읽기

대표 구간을 재생하면서 [작업 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)를 여러 번 저장하세요. 조회에는 클러스터 권한 `monitor_ml`이 필요합니다.

```http
GET _ml/anomaly_detectors/<job_id>/_stats
```

같은 작업의 `jobs[0].data_counts.processed_record_count`를 예상 처리 건수와 대조합니다. `jobs[0].model_size_stats`에서는 현재 사용량(`model_bytes`), 한도(`model_bytes_memory_limit`), 최고치(`peak_model_bytes`)의 응답값과 조회 시점을 기록하고 [메모리 상태](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)를 함께 봅니다.

| `memory_status` | 해석과 조치 |
| --- | --- |
| `ok` | 조회한 상태는 정상입니다. 처리 건수와 이전 상태도 확인합니다. |
| `soft_limit` | 공식 경보 문서의 설명은 한도의 60% 초과입니다. 오래 쓰지 않은 모델을 더 적극적으로 정리합니다. 분류 작업에서는 새 분류 예시도 저장하지 않습니다. 반복되면 분할 대상과 최고치를 점검합니다. |
| `hard_limit` | 새 대상을 모델링하지 못합니다. 한도를 올릴 여력이 있는지 확인하거나 작업 범위를 나눕니다. 데이터 피드만 재시작해도 놓친 대상이 복구된다고 가정하지 마세요. |

별도의 ECH 9.6.0 실험에서 15분 단위로 지연 시간의 평균 상승을 탐지하는 `high_mean` 단일 detector 작업에 `16mb`를 설정했습니다. [두 회차 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)에서 ID가 `-15m`으로 끝나는 작업만 골랐습니다.

| 회차 | 처리 건수 | 종료 시점 `model_bytes` | `memory_status` |
| --- | ---: | ---: | --- |
| 1 | 4,032 | 27,312,128 | `ok` |
| 2 | 4,032 | 27,570,176 | `ok` |

두 값의 차이는 258,048바이트입니다. 두 작업 모두 `closed`였고 사용량은 요청한 16 MiB보다 컸습니다. 그런데 당시 통계 요청의 `filter_path`는 모델 크기 통계에서 `model_bytes`와 `memory_status`만 남겼습니다. 따라서 이 응답으로는 실제 적용 한도와 최고치를 확인할 수 없습니다. 실행 중 상태 이력도 없어 한도에 도달했는지, 왜 요청값보다 큰 수치가 나왔는지는 알 수 없습니다.

[별도 9.6.0 Trial 실험](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades)에서 한도를 `16mb`로 설정했습니다. 작업을 열고 입력을 보내기 전에 필터 없이 조회하자 한도 필드는 `16`이었고 최고치는 없었습니다. 같은 필터를 적용하면 두 필드가 모두 빠졌습니다. 필터를 풀어도 최고치는 나오지 않았습니다.

새 노드 두 곳에서 이 순서를 반복하고 합성 기록 두 건씩을 처리한 뒤 작업을 닫았습니다. 한도 필드는 모두 `16,777,216`이었고 최고치는 각각 23,068,672바이트와 23,592,960바이트였습니다. 차이는 524,288바이트이며 두 상태 모두 `ok`였습니다. 입력과 종료 중 언제 표시가 바뀌었는지는 모릅니다. 시작 직후의 숫자만으로 사용률을 계산하거나 종료 시점의 상태로 실행 중의 상태를 추정하지 마세요.

다음 재생에서는 위의 통계 요청을 응답 필터 없이 실행하세요. 같은 작업의 같은 시점에 기록한 사용량과 적용 한도를 비교하세요. 한도나 최고치가 빠졌다면 요청값이나 마지막 사용량으로 빈칸을 채우지 말고 한도 유지 결정을 보류하세요. [핵심 판단](#key-takeaway)

## 규모를 키울 때 먼저 볼 설정

[작업 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)와 [규모별 운영 지침](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)에 따르면 `model_memory_limit`은 모델 분석에 필요한 메모리의 근사 한도입니다. 결과 보관 기간을 줄여도 이미 학습한 모델은 바뀌지 않습니다.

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

한도를 올릴 때는 [데이터 피드를 멈추고 작업을 닫은 뒤](../06-operations/#설정을-바꾸는-순서) 변경하세요. [Kibana 9.5.0](https://www.elastic.co/docs/release-notes/kibana)부터 작업 편집 화면에서 추정값이 현재 값과 다르면 Apply로 반영할 수 있습니다. 현재 모델 사용량보다 낮게 설정하려면 새 작업이 필요합니다. `hard_limit`으로 놓친 대상까지 분석해야 한다면 원본 보존과 가용 용량을 확인하고 한도를 높인 새 작업에서 해당 기간을 재생하세요.

## ML node 구성

가장 큰 작업은 ML 노드 한 대에 들어가야 합니다. 동시에 열 작업을 모두 수용할 총량도 따로 확인하세요. [50대 호스트 비교와 배치 한계](../11-many-jobs/)에서는 여러 작업을 함께 열 때의 제약을 다룹니다.

자체 구축에서 `xpack.ml.use_auto_machine_memory_percent`가 켜져 있으면 고정 비율을 무시합니다. 수동 설정에서 `xpack.ml.max_machine_memory_percent`의 기본값은 30%입니다. 공식 지침의 90% 예시는 RAM 24 GB 이상, JVM heap 2 GB, 다른 소프트웨어가 없는 전용 노드를 전제합니다. ECH에서는 자동 확장을 켜도 확장 가능한 최대 노드 크기를 확인하세요.

[job 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)의 `allow_lazy_open`과 [클러스터 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 `xpack.ml.max_lazy_ml_nodes`를 함께 봅니다.

[ML 역할이 없는 9.6.0 노드에서 두 번](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy) 네 가지 조합을 시험했습니다. 두 값이 각각 `false`와 0일 때는 HTTP 429였고 작업은 `closed`였습니다. 작업 옵션만 켜거나 클러스터 값을 1로 두거나 둘 다 바꾼 세 경우는 HTTP 200과 `opened: true`가 왔지만 `node`는 빈 문자열이었습니다. 직후 `GET _ml/anomaly_detectors/<job_id>/_stats`에서 세 작업 모두 `opening`이었습니다. `state`와 `assignment_explanation`을 확인하세요. 한 회차 안에서는 앞서 배정을 기다리던 작업을 그대로 뒀습니다. 실제 노드가 추가되기까지 걸리는 시간이나 기존 ML 노드의 메모리가 부족한 경우는 시험하지 않았습니다.

[열기 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)의 `node`가 비어 있으면 전환을 보류하세요. 통계에 노드가 배정되고 상태가 `opened`로 바뀐 뒤 데이터 피드를 시작해 처리 건수가 늘어나는지 확인합니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**작업 수만으로 메모리를 정하지 마세요. 먼저 분할 필드의 고유값 수를 확인하세요.**

호스트별로 학습한다면 같은 작업에서도 호스트가 자주 바뀔수록 기억할 대상이 늘 수 있습니다. 15분당 최대 500대로 고정한 시험에서 전체 호스트 수를 500대에서 5,000대로 늘리자 메모리 추정값이 `26mb`에서 `167mb`로 바뀌었습니다.

운영자는 호스트 목록과 예상·처리 건수를 대조하세요. 실제 적용 한도나 최고치를 확인할 수 없다면 결정을 보류하세요. 대상과 건수가 맞고 `ok`가 유지되며 최고치에도 여유가 있으면 한도를 유지하세요. `hard_limit`이 나타나면 한도를 높이거나 작업을 나눌 수 있는지 검토하고 노드 배정 전에는 전환을 보류하세요.

</aside>

## 참고 문서

- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Estimate job model memory usage (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
