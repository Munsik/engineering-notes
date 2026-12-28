---
title: "Elasticsearch ML 작업 수백 개를 운영할 때의 용량 한계"
description: "ML 노드 한 대에서 작업 600개 중 101개가 대기한 이유를 확인합니다. 업그레이드 뒤에는 작업 배정과 실시간 처리 재개를 따로 점검합니다."
related:
  - ml/anomaly-detection/03-memory-and-scale
  - ml/anomaly-detection/01-job-design
  - change/08-major-upgrade
sidebar:
  label: 11. 작업이 많을 때
  order: 11
tags: [anomalies, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

재시작 뒤 이상 탐지 작업이 열리지 않으면 시작 시간을 나눠야 할까요, ML 노드를 늘려야 할까요? 먼저 [작업별 메모리 추정치](../03-memory-and-scale/)와 노드마다 더 받을 수 있는 작업 수를 확인하세요. 작업이 다시 열리면 실시간 입력을 처리하는지도 확인해야 합니다. [핵심 판단](#key-takeaway)

:::note[기준]
- Elastic Stack 9.x의 정식 이상 탐지 기능을 기준으로 합니다. 2026년 12월 25일에 ML 설정과 작업 통계, 업그레이드 모드, datafeed와 동기화 API를 확인했습니다. 노드별 한도와 운영 권한은 자체 관리형과 Elastic Cloud Hosted를 다룹니다.
- 첫 실험은 Elastic Cloud Hosted 9.5.5에서 했습니다. ML 전용 노드는 32 GB 한 대였고, ML autoscaling이 켜져 있었습니다. 실험 전부터 다른 작업 13개가 열려 있었습니다.
- 실험 스크립트는 [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs)에, 데이터 생성기는 [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop)에 있습니다.
- 9.5.5의 할당 시험은 ML 노드 한 대에서 시험 작업 600개까지 한 번 진행했습니다. 당시 콘솔 요청별 응답은 남아 있지 않습니다. 아래 9.6.0 비교는 호스트별 작업과 통합 작업의 종료 시점 통계를 다룹니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

[자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud)의 구독표에서 이상 탐지 기능은 Platinum과 Enterprise에 표시됩니다. 자체 관리형 구독표의 각주 18에 따르면 기존 Platinum 고객만 계약을 확장하거나 갱신할 수 있습니다. 신규 고객은 자체 관리형 Platinum에 가입할 수 없습니다. 이상 탐지 결과에 기반한 알림 규칙도 두 배포에서 Platinum 또는 Enterprise가 필요합니다(자체 관리형 각주 5, Hosted 각주 4). 실제로 노드에 배정할 수 있는 작업 수는 아래 한도로 확인하세요.
:::

## 작업이 대기할 때 확인할 세 가지 한도

[ML 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)에서 `xpack.ml.max_open_jobs`는 클러스터 전체에 적용되는 동적 설정입니다. 노드별 설정값이 다르면 가장 낮은 값이 모든 노드의 상한이 됩니다. 작업 수는 각 노드에서 따로 셉니다.

| 설정 | 기본값 | 뜻 |
| --- | --- | --- |
| `xpack.ml.max_open_jobs` | 512 (범위 1~512) | 노드 한 대에서 동시에 실행할 수 있는 이상 탐지 작업과 데이터 프레임 분석 작업의 합계 |
| `xpack.ml.max_machine_memory_percent` | 30 (범위 5~200) | JVM과 별도로 실행되는 ML 프로세스에 허용하는 메모리 비율입니다. 노드의 전체 메모리를 기준으로 계산합니다 |
| `xpack.ml.use_auto_machine_memory_percent` | `false` | `true`이면 고정 비율 대신 노드 크기와 JVM heap을 기준으로 계산합니다. ML 전용 노드에서만 사용하세요 |
| `xpack.ml.node_concurrent_job_allocations` | 2 | 한 노드에서 동시에 `opening` 상태일 수 있는 작업 수 |

작업 수가 상한에 못 미쳐도 새 작업을 포함한 예상 메모리가 한도를 넘으면 배정되지 않습니다. 두 한도에 모두 여유가 있고 이미 여러 작업이 열리는 중이라면, 먼저 열리는 작업이 `opened`로 바뀔 때 대기열이 줄어드는지 확인하세요. 동시 시작 한도를 바꿨을 때의 효과는 확인이 필요합니다. 대기용 노드가 없는 로컬 9.6.0 두 곳에서는 작업 다섯 개를 동시에 열면 열리는 중인 작업이 기본 한도 2개를 넘은 요청이 기다리지 않고 HTTP 429로 거부됐습니다([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local)).

[9.5.5 할당 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)에 `model_memory_limit`을 `16mb`로 요청한 작업에 최소 `26mb`가 필요하다는 메시지가 남았습니다. 두 값의 차이인 10 MiB를 모든 작업의 고정 비용으로 계산할 근거는 없습니다.

[운영자 권한 기능](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)이 켜져 있으면 운영자만 `node_concurrent_job_allocations`를 바꿀 수 있습니다. 시험한 Elastic Cloud Hosted(ECH) 9.5.5 배포에서는 이 권한이 없어 변경 요청이 거부됐습니다. `max_open_jobs`를 600으로 높이는 요청은 최대값 512를 넘어 거부됐습니다. 로컬 9.6.0 두 곳에서도 `must be <= 512`로 거부됐습니다.

당시 설정은 `use_auto_machine_memory_percent: true`, `max_lazy_ml_nodes: 1`, `max_ml_node_size: 65536Mb`였습니다. 운영자 권한 기능이 켜져 있으면 이 세 설정도 운영자만 바꿀 수 있습니다. [Elastic Cloud에서는 이 기능이 켜져 있어](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/operator-privileges) 배포 관리자도 이런 설정에 접근할 수 없습니다. 이 배포에서 누가 언제 설정했는지는 확인이 필요합니다. [`max_lazy_ml_nodes`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)의 기본값은 0입니다. 이미 ML 노드 한 대가 있어 설정값 1을 충족했습니다. 이 설정만으로 두 번째 노드를 요청하지는 않습니다.

## 한 노드에 작업 600개를 요청한 결과

datafeed 없이 `count` detector 하나만 둔 작업 600개에 대해 네 차례에 나눠 열기를 요청했습니다. ML 메모리 한도는 23.8 GB였고 기존 작업 13개가 9.6 GB를 쓰고 있었습니다.

| 단계 | 열기를 요청한 범위 | 관찰한 할당 결과 | ML 메모리 사용 |
| --- | --- | --- | --- |
| 1 | 1에서 100번 | 약 16초 | 9.93 GB |
| 2 | 101에서 300번 | 65초에 전부 할당된 상태를 확인, 중간 기록 없음 | 17.3 GB |
| 3 | 301에서 500번 | 약 56초에 시험 작업 499개 할당, 1개 대기 | 22.35 GB |
| 4 | 501에서 600번 | 추가 할당 0개, 누적 대기 101개 | 기록 없음 |

![Machine Learning Overview. Nodes 영역에 ML 노드 1대(32GB)의 메모리 사용 막대가, 아래 Anomaly Detection Jobs 영역에 전체 562개, 열린 작업 493개가 보입니다.](../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

**Machine Learning Overview**에서 노드별 메모리 사용과 열린 작업 수를 한 화면에 볼 수 있습니다. 위 화면에서 열린 작업은 493개입니다. 실험 전부터 열린 13개를 빼면 480개지만 촬영 시각은 기록하지 않았습니다.

3단계에서 기존 13개와 시험 작업 499개를 합해 512개가 찼습니다. 9.5.5 요약의 600개 중 101개가 기다린 개수와 맞습니다. 로컬 9.6.0 두 곳에서 상한을 12로 낮추고 기존 작업 3개를 연 뒤 시험 작업을 하나씩 열자 9개까지 배정됐습니다. 나머지 6개는 `This node is full`과 함께 상한 12를 이유로 거부됐습니다. 기록에는 개수만 남아 있어 어느 ID가 먼저 대기했는지는 모릅니다.

### 자리가 없을 때 남는 메시지

할당 대기 중 [당시 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)에 남은 메시지입니다.

```text
Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

3단계 한도 23.8 GB와 사용량 22.35 GB의 차이는 약 1.45 GB입니다. 표시값을 뺀 결과라 실제로 새 작업에 할당할 수 있는 양과는 다릅니다. 메시지의 `[0b]`만 보고 메모리가 소진됐다고 판단하면 노드당 작업 수 한도를 놓칠 수 있습니다. 먼저 노드별 할당 건수와 대기 사유를 확인합니다.

[`monitor_ml` 권한으로 이상 탐지 작업의 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)를 조회하세요. `opening`인 작업은 노드 배정 여부와 `assignment_explanation`을 함께 보세요. 이미 노드가 배정됐는데도 `opening`에 머무르면 배포 버전과 작업 메시지를 확인하세요. [Elasticsearch 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)의 9.2.8과 9.3.0에는 작업 상태를 `opened`로 바꾸는 시도를 반복하도록 수정한 기록이 있습니다(#139668). 상태만 보고 동시 시작 한도나 이 결함을 원인으로 지목할 수는 없습니다.

```http
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.id,jobs.node.name,jobs.assignment_explanation

GET _ml/data_frame/analytics/_stats?from=0&size=100&filter_path=count,data_frame_analytics.id,data_frame_analytics.state,data_frame_analytics.node.id,data_frame_analytics.assignment_explanation
```

[Data frame analytics 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-data-frame-analytics-stats)는 한 번에 100개씩 조회하는 예입니다. `count`가 100을 넘으면 `from`을 100씩 늘려 나머지도 확인하세요. 두 API에서 모든 페이지를 읽고 같은 노드에 배정된 작업을 종류별로 세고, 배정 대기 중인 작업은 따로 기록하세요. 조회 중에 배정이 바뀌면 같은 시점의 합계로 볼 수 없습니다.

[자체 관리형 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/5e814413bea8e9a95dfbc5060e506b846d96b1c6/labs/editorial-103/page-and-position) 데이터 프레임 분석 작업 `a`와 `b`를 등록만 하고 한 페이지에 하나씩 조회했습니다. `from=0`을 두 번 요청하면 `a`만 두 번 보였고, `from=1`에서 `b`가 나왔습니다. `count`는 2였지만 두 작업 모두 `stopped`여서 배정된 작업은 0개였습니다. 새 노드에서 반복해도 같았습니다. 먼저 작업 ID가 빠지거나 겹치지 않았는지 대조한 뒤 노드별로 세세요.

<span id="autoscaling은-메모리로-계산한다"></span>

### 자동 확장 요청과 노드 추가

[ECH 9.5.5 요약](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)의 `autoscaling_capacity`에는 대기열이 한도를 넘었을 때 요청한 메모리가 나옵니다.

```text
[memory_decider] requesting scale up as number of jobs in queues exceeded configured limit ...
required total memory: 35715448832 (current: 34355544064)
```

대기열 때문에 메모리 증설을 요청한 기록입니다. 이 한 번의 관찰에서는 10분 안에 ML 노드가 추가되지 않았습니다. 배포의 자동 확장 상한에 도달했는지는 확인하지 못했습니다. 노드 한 대의 메모리만 늘려도 작업 수 상한은 그대로입니다.

클러스터 평균을 보면 한 노드에 작업이 몰린 것을 놓칠 수 있습니다. 노드당 한도가 512개이고 다른 작업이 없다면 1,000개를 여는 데 최소 두 대가 필요합니다. 한 대 장애까지 고려하면 최소 세 대입니다. 이는 작업 수만 따진 최솟값입니다. [자체 관리형 ML 전용 노드](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)에서도 장애 때 옮겨 올 작업을 포함해 노드마다 예상 메모리를 계산하세요. 이 시험에서는 노드를 직접 추가했을 때와 비교하지 않았습니다.

<span id="다시-열-때가-처음보다-느렸다"></span>

### 다시 열 때 요청 종료와 할당 완료

한 번 측정한 기록에서 480개의 열기 요청이 끝난 시점은 49.7초였습니다. 113초에 384개, 132초에 480개가 배정된 상태를 확인했습니다. 마지막 작업이 배정된 정확한 시각은 모릅니다. 처음에는 단계마다 작업 수가 달라 다시 열 때 몇 배가 더 걸렸는지도 계산할 수 없습니다. [핵심 판단](#key-takeaway)

<span id="묶을까-나눌까"></span>

## 호스트별로 나눌 때와 한 작업으로 묶을 때

호스트 50대의 평균 지연을 호스트별 작업 50개와 통합 작업 1개로 비교했습니다. 9.5.5에서 사용한 데이터는 14일간 5분 간격으로 기록한 201,600건입니다.

| 구성 | 작업 수 | model_bytes 합계 |
| --- | --- | --- |
| host마다 작업 하나 (`term` query로 host 하나씩) | 50 | 합계 기록 1,280.8 MB (예시 1개 25.6 MiB) |
| `partition_field_name: host.name` 작업 하나 | 1 | 28.0 MiB |

9.5.5 요약에서 합계는 `_mb`로 끝나는 필드에 기록됐습니다. 개별 50개의 바이트 값과 환산식은 남아 있지 않습니다. 예시 한 개와 partition 작업만 바이트 단위로 검산할 수 있습니다. 아래 배율은 9.6.0 기록에서 계산했습니다.

ECH 9.5.5에서는 한 번 비교했습니다. 12월 18일에는 9.6.0에서 같은 지연 값을 입력해 ECH 배포 하나와 로컬 macOS 노드 하나에서 각각 연달아 두 번씩 비교했습니다. 12월 27일에는 같은 코드를 서로 독립인 로컬 Linux 컨테이너 두 곳에서 두 번씩 다시 실행했습니다. 호스트 50대에 각 4,032건, 총 201,600건입니다. 매번 15분 `high_mean` 작업을 새로 만들고 두 번째에는 실행 순서를 뒤집었습니다.

[9.6.0 실험 설정](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)에서 호스트별 작업은 각각 [모델 메모리 한도](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)를 `16mb`로 두고 `service.name`을 influencer로 지정했습니다. 통합 작업은 `256mb`로 설정하고 `host.name`도 influencer에 넣었습니다. ECH에서는 일부 작업이 겹쳤고 로컬에서는 앞선 작업이 끝난 뒤 다음 작업을 시작했습니다.

| 환경 | 작업 50개 합계(MiB) | partition 작업 1개(MiB) | 배율 |
| --- | ---: | ---: | ---: |
| ECH 1회 | 1,314.21 | 28.69 | 45.81배 |
| ECH 2회 | 1,314.96 | 28.63 | 45.93배 |
| 로컬 macOS arm64 1·2회 각각 | 2.20 | 2.02 | 1.09배 |
| 로컬 Linux 컨테이너 A 1회 / 2회 | 1,198.29 / 1,194.88 | 25.88 / 25.88 | 46.31 / 46.18배 |
| 로컬 Linux 컨테이너 B 1회 / 2회 | 1,196.41 / 1,194.38 | 25.87 / 25.84 | 46.25 / 46.23배 |

호스트별 작업 50개의 [`model_bytes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)를 더해 통합 작업의 값으로 나눴습니다. 반올림 전 배율의 회차 간 차이는 ECH에서 0.13배, 같은 macOS 노드의 두 회차에서 0입니다. Linux 컨테이너에서는 합계 차이가 0.33% 이내였지만 작업별 `model_bytes`는 회차와 환경 사이에 최대 7.34% 달랐습니다. 두 환경의 모든 작업이 예상 건수를 처리했고 종료 시 `memory_status`는 `ok`였습니다.

[ECH 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-split.json)에서 두 회차의 호스트별 작업 100개 모두 `model_bytes`가 요청한 [`16mb`(16 MiB)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/api-conventions)보다 컸습니다. [로컬 원본](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-ml.json)에서는 100개 중 하나도 없었습니다. 당시 응답에 `model_bytes_memory_limit`과 `peak_model_bytes`가 없어 실제 한도 초과 여부와 차이의 원인은 확인하지 못했습니다. 두 실험 모두 통계를 조회할 때 `filter_path`에 이 두 필드를 넣지 않았습니다. [Linux 컨테이너 재실행](https://github.com/Munsik/engineering-notes/tree/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local)에서는 네 회차 모두 호스트별 작업 50개가 16 MiB보다 컸습니다. 필드를 거르지 않은 통계에서 한도는 16 MiB로 표시됐고, `model_bytes_exceeded`는 0, `memory_status`는 `ok`였습니다. 같은 로컬이어도 macOS tar 노드와 Linux 컨테이너의 값이 달랐습니다. OS 때문인지 빌드 때문인지는 이 비교로 나눌 수 없습니다.

이 배율을 노드 증설이나 감축에 바로 쓰지 마세요. 작업 수와 설정이 함께 바뀌었고 종료 시점의 통계만 남아 있습니다. 대상 환경에서 같은 부하를 주고 실제 적용된 한도, 동시 실행 중 최대 사용량, 프로세스 비용과 여유 메모리를 확인하세요.

통합하기 전에 호스트별 복구와 예외 처리가 가능한지 확인하세요.

| 같이 묶으면 | 영향 |
| --- | --- |
| 같은 bucket span과 datafeed를 공유 | 수집 주기가 다르면 같은 구간에서 각 호스트의 데이터가 충분한지 먼저 확인 |
| 열기, 닫기, snapshot 복원, 초기화는 작업 단위로 실행 | 호스트 하나만 이전 snapshot으로 되돌려야 한다면 작업을 분리 |
| 메모리 한도가 작업 하나에 걸림 | entity가 늘면 한 작업이 `hard_limit`에 닿을 수 있음. [03](../03-memory-and-scale/#메모리-상태-읽기) |
| [예외 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)은 detector별로, [캘린더](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)는 작업이나 그룹별로 설정 | 호스트별 예외에는 분할 필드의 `scope`와 필터 목록을 사용 |

같은 지표를 같은 시간 단위로 보고 복구도 함께 할 수 있다면 partition 통합을 시험하세요. 호스트별로 따로 복구해야 한다면 작업을 나누세요. 한 호스트의 행동을 [일정 기간 학습한 집단의 패턴](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)과 비교하려면 [01의 집단 분석](../01-job-design/#partition-by-over)을 검토하세요.

[한도만 바꾼 별도 시험](https://github.com/Munsik/engineering-notes/tree/7f87c7f4f926fbdfa737292faea6613674696ec4/labs/editorial-103/forecast-and-limits)에서는 자체 관리형 9.6.0의 평균 작업에 같은 합성 입력 336건을 주고 다시 연 직후 통계를 읽었습니다. 두 회차 모두 설정한 16 MiB와 32 MiB가 각 작업의 한도로 표시됐습니다. 16 MiB 작업의 `model_bytes`는 24,510,464바이트와 24,641,536바이트였습니다. 두 번 모두 표시 한도보다 컸지만 `model_bytes_exceeded`는 0이고 `memory_status`는 `ok`였습니다. 현재량과 한도의 차이만으로 `hard_limit`을 판정하지 마세요. 이 관측으로 과거 ECH 작업의 적용 한도를 알 수는 없습니다.

작업을 다시 연 뒤에는 같은 응답에서 현재량, 최고치, 한도, 초과량과 상태를 함께 기록하세요. 없는 필드는 미확인으로 남깁니다.

```http
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.model_size_stats.model_bytes,jobs.model_size_stats.model_bytes_memory_limit,jobs.model_size_stats.peak_model_bytes,jobs.model_size_stats.model_bytes_exceeded,jobs.model_size_stats.memory_status
```

## 작업을 코드로 관리할 때

작업 수가 늘어 API로 정의를 배포한다면 Kibana에서 같은 작업을 사용할 수 있는지도 확인합니다.

<span id="api로-만든-job은-kibana에-바로-보이지-않는다"></span>

### API로 만든 작업이 보이지 않을 때

ECH 9.5.5에서 API로 만든 작업을 선택한 이상 탐지 규칙에 다음 오류가 남았습니다.

```text
No known job with id 'lab-loop-latency'
```

동기화 기록에는 생성된 이상 탐지 작업 객체가 602개로 나옵니다. 이 수는 실패한 규칙의 개수가 아닙니다. [동기화 API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)는 Kibana 시작 시와 이후 주기적으로 실행됩니다. 먼저 해당 Space의 권한과 작업의 공개 범위를 확인합니다. Kibana의 Machine Learning 기능에 `All` 권한이 있으면 기본 Space에서 변경 예정 목록을 아래처럼 확인할 수 있습니다.

```bash
curl -X GET "${KIBANA_URL}/api/ml/saved_objects/sync?simulate=true" \
  -H "Authorization: ApiKey ${API_KEY}" -H "kbn-xsrf: true"
```

`simulate=true`는 변경을 적용하지 않습니다. 누락된 객체를 즉시 만들어야 한다면 목록과 범위를 확인한 뒤 이 매개변수를 빼고 실행합니다. 이후 같은 Space에서 작업이 보이는지, 규칙의 다음 실행이 성공하는지 확인합니다.

### 이름과 group 규칙

작업 ID는 생성 전에 정하고 담당 팀과 중요도는 [나중에 수정할 수 있는 그룹](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)에 기록하세요.

| 항목 | 규칙 예 | 이유 |
| --- | --- | --- |
| 작업 ID | `<도메인>-<대상>-<지표>` (`mes-host-memory-pct`) | 목록과 결과 index에서 정렬과 검색이 쉬움 |
| 그룹 | 담당 팀, 도메인, 중요도별로 구분 (`team-payments`, `domain-mes`, `tier-1`) | 점검 규칙과 캘린더를 그룹별로 지정 |
| `custom_settings` | 담당자, 정의 파일 경로, revision | 작업만 보고 출처를 알 수 있게 |
| `results_index_name` | 도메인별 전용 index | 결과 index 하나가 너무 커지지 않게. [03](../03-memory-and-scale/) |

한 작업을 여러 그룹에 넣을 수 있습니다. 예를 들어 같은 작업에 `tier-1`의 상태 점검 규칙과 `domain-mes`의 정기 점검 캘린더를 적용합니다.

## 중요도에 따라 알림 나누기

Kibana Classic Alerting의 [작업 상태 점검 규칙](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)은 작업 ID, 그룹 또는 `*`로 대상을 정하고 특정 작업을 제외할 수 있습니다. 그룹에 작업을 추가하면 다음 점검부터 포함됩니다. [운영 예시](../06-operations/#anomaly-detection-jobs-health-rule)처럼 담당자와 대응 시간이 다르면 규칙을 나누세요.

| 규칙 | 대상 | 점검 항목 |
| --- | --- | --- |
| 주요 작업 | 그룹 `tier-1` | 열린 작업의 datafeed가 시작되지 않은 경우, 모델 메모리 한도 도달, 데이터 지연, 작업 오류 메시지 |
| 기타 작업 | `*`에서 `tier-1`에 속한 작업 ID를 제외 | 모델 메모리 한도 도달, 작업 오류 메시지 |

그룹 구성이 바뀌면 두 번째 규칙의 제외 목록도 확인하세요. 메모리 점검은 `soft_limit`과 `hard_limit` 모두에 반응합니다. 오류 메시지 점검은 규칙을 만든 뒤 발생한 오류만 찾습니다. 재시작 후에 규칙을 만들었다면 그 이전 오류는 작업 메시지에서 직접 확인하세요.

## 업그레이드와 재시작

[업그레이드 준비 문서](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)는 클러스터 부하를 줄이려면 업그레이드 전에 ML 작업을 닫고 완료 후 다시 열도록 권장합니다. rolling upgrade 중에도 작업을 계속 실행할 수 있습니다. 이 실험에서는 작업을 일시 중단하는 업그레이드 모드를 시험했습니다.

[업그레이드 모드 전환](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)에는 `manage_ml` 권한이 필요합니다. 모드를 켜면 클러스터 전체의 ML 작업과 datafeed가 일시 중단되고 새로 시작할 수도 없습니다. 격리된 실습 환경에서 먼저 [ML 정보 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-info)에 `GET _ml/info?filter_path=upgrade_mode`를 요청하세요. 이미 켜져 있으면 실습을 중단하세요. 아래 요청은 하나씩 실행하고 이 실습에서 켠 경우에만 마지막 요청으로 해제하세요.

```http
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

ECH 9.5.5의 [요약 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)에는 회차마다 전환 요청과 재할당 관측이 따로 적혀 있습니다. 요청별 응답은 없습니다.

| 열린 작업 | 모드 활성화 요청 | 해제 후 재할당을 확인한 대상과 시간 |
| --- | --- | --- |
| 14 | 1.5초 | 전체 14개, 3.6초 |
| 494 · 1회 | 45초 초과로 도구 시간 초과, 완료 시각 미상 | 480개, 96초 |
| 494 · 2회 | 42.9초 | 480개, 124초 |

2회차에서 494개 모두 124초 안에 처리를 재개했는지는 **미확인**입니다. 124초는 480개의 재할당을 확인한 시점입니다. 나머지 14개가 실패했다는 근거도 없습니다. 앞서 600개를 요청한 시험은 datafeed 없이 진행했으므로 그 기록으로 빈칸을 채울 수 없습니다.

[API의 기본 시간 제한](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)은 30초입니다. 1회차의 45초는 호출 도구의 제한입니다. 시간 초과 뒤에는 모드 상태를 다시 조회하세요. 2회차에서 480개의 재할당을 확인한 시점은 1회차보다 28초 늦었습니다. 탐지가 얼마나 중단됐는지는 알 수 없습니다.

### 실시간 처리 재개 확인

다음은 운영 점검 예시입니다. 변경 전에 실시간 처리를 계속해야 하는 작업을 정하고 [datafeed 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeeds)에서 작업 ID와 datafeed ID를 짝지어 두세요. `monitor_ml` 권한으로 변경 전후에 [작업 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats)와 [datafeed 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats)를 조회하고 시각을 기록하세요. 마지막 요청의 `mes-host-memory-pct`는 대상 작업 ID로 바꾸세요.

```http
GET _ml/datafeeds?filter_path=datafeeds.job_id,datafeeds.datafeed_id

GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.id,jobs.assignment_explanation

GET _ml/datafeeds/_stats?filter_path=datafeeds.datafeed_id,datafeeds.state,datafeeds.running_state.real_time_configured,datafeeds.running_state.real_time_running

GET _ml/anomaly_detectors/mes-host-memory-pct/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=5&filter_path=buckets.timestamp,buckets.event_count,buckets.is_interim
```

| 확인한 기록 | 운영 판단 |
| --- | --- |
| 작업이 `opened` | 입력을 받을 준비가 됐습니다. 연결된 datafeed를 확인하세요 |
| datafeed가 `started`이고 `real_time_configured`는 `true`, `real_time_running`은 `false` | 과거 데이터 처리가 끝나지 않았습니다. 실시간 전환 여부를 다시 조회하세요 |
| 두 값 모두 `true` | 변경 뒤 실제 입력이 있었던 구간을 골라 [확정 버킷](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)의 시각과 `event_count`를 대조하세요 |

작업 ID마다 마감 시각도 정하세요. 예를 들어 두 작업을 복구해야 하는데 같은 작업의 확인 기록만 두 번 들어오면 나머지 하나는 미확인입니다. 마감 뒤 도착한 기록은 도착 시각과 함께 추가하고, 마감 때 알 수 있었던 결과는 남겨 두세요. 하나의 작업이 여러 호스트를 처리한다면 버킷 전체 건수만으로 어느 호스트의 입력이 돌아왔는지는 알 수 없습니다.

최근 확정 버킷 5개에 10:00 구간이 없다는 이유로 작업을 다시 시작하지 마세요. [자체 관리형 Elasticsearch 9.6.0 Trial에서 두 조건을 각각 두 번 시험했습니다](https://github.com/Munsik/engineering-notes/blob/baaa30ce954b06035dc1e0de2c60be06f0eaeab5/labs/editorial-103/receipts-and-buckets/check.py). 2026년 1월 1일 10:00 UTC부터 15분 간격으로 여섯 구간에 합성 문서 13건을 넣었습니다. datafeed 종료 시각을 11:30으로 설정하자 `count` 작업은 13건을 모두 처리했지만 확정 버킷은 5개였습니다.

11:30에 한 건을 더 넣고 종료 시각을 11:45로 늦추자 확정 버킷이 6개였습니다. 최근 5개는 10:15부터 11:15까지여서 10:00은 빠졌습니다. [버킷 조회 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets)에 10:00의 시작 시각을 밀리초로 지정하니 두 조건 모두 확정된 4건이 나왔습니다. 입력과 종료 시각을 함께 바꿨으므로 어느 쪽이 차이를 만들었는지는 알 수 없습니다. 아래 요청에서 작업 ID와 시각을 확인할 대상으로 바꾸세요.

```http
GET _ml/anomaly_detectors/mes-host-memory-pct/results/buckets/1767261600000?filter_path=buckets.timestamp,buckets.event_count,buckets.is_interim
```

해당 구간의 확정값이 없으면 복구 판정을 보류하세요. datafeed의 query와 집계 조건에 맞춰 예상한 입력 건수를 `event_count`와 대조하세요. 건수가 같아도 누락과 중복이 겹칠 수 있습니다. 예를 들어 a·b·c·d가 들어와야 하는데 a·b·c·c가 들어와도 4건입니다. 누락이 없었는지까지 확인하려면 원본과 처리 내역을 ID별로 대조하세요. 처리한 ID가 남아 있지 않다면 개별 입력의 누락 여부는 미확인입니다.

종료 시각을 지정한 일괄 처리 작업은 실시간 복구 대상에서 빼세요. 대상 중 해당 구간의 입력을 처리한 작업만 복구로 집계하세요. 입력이 없거나 응답이 빠진 작업은 미확인으로 남기고, 실패가 확인된 작업과 구분하세요. 버킷 시각과 처리 재개를 처음 확인한 시각은 따로 기록합니다. 경보까지 점검하려면 [운영 체크리스트](../06-operations/)로 이어가세요. [핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**실시간 이상 탐지 작업은 재배정 뒤 새 입력을 처리했는지 확인한 다음에 복구로 집계하세요.**

작업이 대기하면 노드별로 세 가지를 따로 확인하세요. 이상 탐지와 데이터 프레임 분석 작업을 합쳐 빈자리를 계산하고, 새 작업에 쓸 메모리가 충분한지, 노드의 동시 시작 한도에 걸렸는지 확인합니다. 기존 13개가 계속 실행되면 한도 512개 중 499자리만 남습니다. 600개를 나눠 열어도 101개는 기다립니다. 빈자리와 메모리가 충분하고 동시 시작 한도에 걸렸다면 시작 시간을 나눠 시험하세요.

업그레이드 시험에서 124초에 확인한 것은 494개 중 480개의 재할당입니다. 작업별로 datafeed가 실시간으로 전환됐는지, 변경 뒤 입력이 확정 버킷에 반영됐는지 확인하세요. 근거가 빠진 작업의 복구 여부는 미확인으로 남기세요.

</aside>

## 참고 문서

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
