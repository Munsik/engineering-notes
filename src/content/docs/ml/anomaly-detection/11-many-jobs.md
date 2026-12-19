---
title: "Elasticsearch ML job 수백 개를 운영할 때의 용량 한계"
description: "노드당 job 수와 가용 메모리, 동시에 열 수 있는 job 수를 따로 확인합니다. 여러 job으로 나눈 경우와 한 job에 partition을 둔 경우의 사용량도 비교합니다."
related:
  - ml/anomaly-detection/03-memory-and-scale
  - ml/anomaly-detection/01-job-design
  - change/08-major-upgrade
sidebar:
  label: 11. job이 많을 때
  order: 11
---

재시작 직후 일부 이상 탐지 작업이 열리지 않습니다. 노드에 여유 메모리가 보여도 한 번에 여는 작업 수나 배치 조건이 걸림돌일 수 있습니다. 증설 전에 어느 제한이 먼저 작동했는지 확인해 봅니다. [모델 메모리 산정](../03-memory-and-scale/)은 배치 가능성을 확인하는 첫 단계입니다.

:::note[기준]
- Elasticsearch와 Kibana 9.x 기준입니다. 노드별 작업 수, 업그레이드 모드와 동기화 API의 조건은 2026년 12월 19일에 다시 확인했습니다.
- 기존 실측은 Elastic Cloud Hosted 9.5.5에서 했습니다. ML 전용 node는 32GB 1대이고, ML autoscaling이 켜져 있습니다. 실험 전부터 다른 job 13개가 열려 있었습니다.
- 실험 스크립트는 [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs)에, 데이터 생성기는 [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop)에 있습니다.
- 측정 범위는 node 1대, job 600개까지입니다. 그보다 큰 규모는 확인하지 못했습니다.

2026년 12월 18일 추가 실측 · [환경·데이터·재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

이상 탐지 작업은 [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표의 Platinum과 Enterprise에 표시됩니다. 이 등급만으로 동시에 열 수 있는 작업 수가 정해지지 않습니다. (2026-12-19)
:::

[핵심 판단](#key-takeaway)

## 한계가 오는 순서

job이 열리려면 ML node에 자리가 있어야 합니다. 자리는 세 가지 설정이 정합니다.

| 설정 | 기본값 | 뜻 |
| --- | --- | --- |
| `xpack.ml.max_open_jobs` | 512 (최대 512) | node 하나에서 동시에 열 수 있는 job 수. anomaly detection job과 data frame analytics job을 합쳐 셉니다 |
| `xpack.ml.max_machine_memory_percent` | 30 | node 메모리 중 ML process가 쓸 수 있는 비율. JVM heap과 별개입니다 |
| `xpack.ml.use_auto_machine_memory_percent` | `false` | `true`면 위 비율 대신 node 크기와 JVM heap을 보고 자동으로 계산합니다. ML 전용 node에서만 켭니다 |
| `xpack.ml.node_concurrent_job_allocations` | 2 | node 하나에서 동시에 `opening` 상태일 수 있는 job 수 |

job 할당에 필요한 메모리와 학습 후 모델 통계를 구분합니다. lab에서 `model_memory_limit`을 16MB로 둔 job은 "Job requires at least [26mb] free memory"라는 메시지를 남겼습니다. 이 할당 예에서 차이는 약 10MB입니다. job이 수백 개면 이 고정비가 쌓입니다.

Elastic Cloud Hosted에서는 이 중 일부를 바꿀 수 없습니다. lab에서 `node_concurrent_job_allocations`를 바꾸려 하자 "Operator privileges are required"로 거부됐고, `max_open_jobs`는 512보다 크게 줄 수 없었습니다. 배포에는 `use_auto_machine_memory_percent: true`, `max_lazy_ml_nodes: 1`, `max_ml_node_size: 65536Mb`가 persistent로 들어가 있었습니다.

## 실측: job을 늘리며 열기

datafeed 없이 `count` detector 하나만 둔 job을 600개 만들고, 25개씩 동시에 열었습니다. ML node의 ML 메모리 한도는 23.8GB였고, 기존 job 13개가 9.6GB를 쓰고 있었습니다.

| 단계 | 열기를 요청한 범위 | 관찰한 할당 결과 | ML 메모리 사용 |
| --- | --- | --- | --- |
| 1 | 1에서 100번 | 약 16초 | 9.9GB |
| 2 | 101에서 300번 | 65초 시점에 모두 붙어 있음(중간 시각은 못 잼) | 17.3GB |
| 3 | 301에서 500번 | 약 56초에 시험 작업 499개 할당, 1개 대기 | 22.4GB |
| 4 | 501에서 600번 | 추가 할당 0개, 누적 대기 101개 | 기록 없음 |

![Stack Management의 Machine Learning Overview. Nodes 영역에 ML node 1대(32GB)의 메모리 사용 막대가, 아래 Anomaly Detection Jobs 영역에 전체 562개, 열린 job 493개가 보입니다.](../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

Stack Management의 **Machine Learning Overview**에서 node별 메모리 사용과 열린 job 수를 한 화면에 볼 수 있습니다. 위 화면은 시험용 job 480개를 열어 둔 상태입니다(기존 job 13개 포함 493개).

3단계에서 기존 13개와 시험 작업 499개를 합해 512개가 찼습니다. 600개 중 101개가 기다린 이유를 설명할 수 있습니다. 병렬로 열었고 기록에는 개수만 남아 있어 어느 ID가 먼저 대기했는지는 모릅니다.

### 자리가 없을 때 남는 메시지

붙지 못한 job의 상태와 메시지는 이랬습니다.

```text
assignment_explanation: persistent task is awaiting node assignment.

Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

3단계 한도 23.8GB와 사용량 22.35GB의 차이는 약 1.45GB입니다. 표시값을 뺀 결과라 실제로 새 작업에 할당할 수 있는 양과는 다릅니다. 메시지의 `[0b]`만 보고 메모리가 소진됐다고 판단하면 노드당 작업 수 한도를 놓칠 수 있습니다. 먼저 노드별 할당 건수와 대기 사유를 확인합니다.

```json
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.name
```

### autoscaling은 메모리로 계산한다

이때 autoscaling 판단을 보면 이유가 메모리로 나옵니다.

```json
GET _autoscaling/capacity
```

```text
[memory_decider] requesting scale up as number of jobs in queues exceeded configured limit ...
required total memory: 35715448832 (current: 34355544064)
```

대기열 때문에 메모리 증설을 요청한 기록입니다. 10분 안에 ML 노드가 추가되지는 않았습니다. 배포의 자동 확장 상한에 도달했는지는 확인하지 못했습니다. 노드 한 대의 메모리만 늘려도 작업 수 상한은 그대로입니다.

예를 들어 각 노드가 512개를 받을 수 있고 다른 작업이 없다면 1,000개를 열기 위한 최소치는 두 대입니다. 한 대 장애까지 고려하면 최소 세 대입니다. 실제 설정이 더 낮거나 메모리가 먼저 부족하면 이 계산으로는 충분하지 않습니다.

<span id="다시-열-때가-처음보다-느렸다"></span>

### 다시 열 때 요청 종료와 할당 완료

480개를 다시 열 때 요청은 49.7초에 끝났고 480개가 모두 할당된 것을 확인한 시점은 132초였습니다. 최초 실행은 단계별로 작업 수가 달랐습니다. 이 결과로 재시작이 몇 배 더 느리다고 계산할 수 없습니다. 작업 계획에는 마지막 할당과 데이터 처리 재개를 따로 확인하는 절차를 둡니다.

<span id="묶을까-나눌까"></span>

## Job 통합과 분리 기준

job 수를 가장 확실하게 줄이려면 같은 분석을 job 하나에 묶습니다. host 50대의 평균 지연을 보는 같은 분석을 두 가지로 만들어 비교했습니다. 데이터는 14일치, 5분 간격, 20만 건입니다.

| 구성 | job 수 | model_bytes 합계 |
| --- | --- | --- |
| host마다 job 하나 (`term` query로 host 하나씩) | 50 | 합계 기록 1,280.8 MB (예시 1개 25.6 MiB) |
| `partition_field_name: host.name` job 하나 | 1 | 28.0 MiB |

9.5.5 요약에서 합계는 `_mb`로 끝나는 필드에 기록됐습니다. 개별 50개의 바이트 값과 환산식은 남아 있지 않습니다. 예시 한 개와 partition 작업만 바이트 단위로 검산할 수 있습니다. 배율은 아래 9.6.0 원본으로 계산합니다.

위 ECH 9.5.5 표는 한 번 잰 기록입니다. 12월 18일에는 9.6.0에서 지연 값을 똑같이 맞춰 ECH와 로컬에서 두 번씩 비교했습니다. host 50대에 각 4,032건, 총 201,600건입니다. 15분 `high_mean` job을 매번 새로 만들고 두 번째에는 순서를 뒤집었습니다.

| 환경 | job 50개 합계(MiB) | partition job 1개(MiB) | 배율 |
| --- | ---: | ---: | ---: |
| ECH 1회 | 1,314.21 | 28.69 | 45.81배 |
| ECH 2회 | 1,314.96 | 28.63 | 45.93배 |
| 로컬 macOS arm64 1·2회 각각 | 2.20 | 2.02 | 1.09배 |

종료한 job 50개의 [`model_bytes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) 합을 partition job 값으로 나눴습니다. 반올림 전 배율의 회차 간 차이는 ECH 0.13배, 로컬 0입니다. 모두 입력 건수가 맞고 상태는 `ok`였습니다. **45배라는 결과는 ECH에서만 재현됐습니다.** 플랫폼과 job 실행 일정이 달라 원인을 하나로 특정할 수 없습니다. 이 값은 종료 시점의 통계입니다. 실제 노드 용량은 대상 환경에서 동시 실행 시의 최대 사용량과 프로세스 비용, 여유 메모리까지 재서 정합니다. [ECH](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-split.json) · [Local](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-ml.json)

묶을 때 잃는 것도 있습니다.

| 같이 묶으면 | 영향 |
| --- | --- |
| bucket span, datafeed, query가 모두 같아야 함 | host마다 수집 주기가 다르면 묶을 수 없음 |
| job 단위로 하던 일(열기, 닫기, snapshot 되돌리기, reset)을 host 하나만 할 수 없음 | host 하나의 모델이 망가져도 job 전체를 되돌려야 함 |
| 메모리 한도가 job 하나에 걸림 | entity가 늘면 한 job이 `hard_limit`에 닿을 수 있음. [03](../03-memory-and-scale/#메모리-상태-읽기) |
| custom rule과 calendar가 job 전체에 걸림 | host별 예외는 filter list와 `scope`로 처리 |

저는 이렇게 나눕니다. 같은 지표를 같은 주기로 보는 entity는 partition으로 묶습니다. bucket span이나 수집 경로가 다르거나, 따로 되돌려야 할 만큼 중요한 대상만 job을 나눕니다. 비교 대상이 "같은 시점의 다른 entity"라면 population 분석(`over_field_name`)이 맞습니다. 차이는 [01의 partition, by, over](../01-job-design/#partition-by-over)에 있습니다.

## job을 코드로 관리할 때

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

job ID와 group은 나중에 바꿀 수 없거나 바꾸기 번거롭습니다. 처음에 규칙을 정합니다.

| 항목 | 규칙 예 | 이유 |
| --- | --- | --- |
| job ID | `<도메인>-<대상>-<지표>` (`mes-host-memory-pct`) | 목록과 결과 index에서 정렬과 검색이 쉬움 |
| group | 담당 팀, 도메인, 중요도를 각각 group으로 (`team-payments`, `domain-mes`, `tier-1`) | health rule, calendar, overall buckets를 group으로 걸 수 있음 |
| `custom_settings` | 담당자, 정의 파일 경로, revision | job만 보고 출처를 알 수 있게 |
| `results_index_name` | 도메인별 전용 index | 결과 index 하나가 너무 커지지 않게. [03](../03-memory-and-scale/) |

group은 job 하나에 여러 개 붙일 수 있습니다. 위처럼 축을 나눠 붙여 두면 "tier-1 job만 health rule로 감시", "domain-mes job에만 정기 점검 calendar"처럼 겹치는 범위를 각각 다룰 수 있습니다.

## 감시는 group으로 건다

job health rule은 대상을 job ID, group, `*`로 지정하고, 제외할 job을 따로 줄 수 있습니다. group으로 지정하면 나중에 그 group에 들어온 job도 자동으로 포함됩니다([06의 health rule](../06-operations/#anomaly-detection-jobs-health-rule)).

job이 수백 개면 rule 하나로 전부 걸지 말고 중요도 group마다 나눕니다. 알림을 받는 사람과 대응 시간이 다르기 때문입니다.

| rule | 대상 | 점검 |
| --- | --- | --- |
| tier-1 job health | group `tier-1` | datafeed 미시작, memory limit, 데이터 지연, job 메시지 에러 모두 |
| 나머지 job health | `*`, 제외 `tier-1` | memory limit, job 메시지 에러 |

저는 노드별로 설정된 작업 수 한도와 현재 할당 수를 비교합니다. 클러스터 전체의 평균만 보면 이미 가득 찬 노드가 가려집니다. 장애 때 옮겨야 할 작업 수와 가용 메모리도 함께 봅니다.

## 업그레이드와 재시작

롤링 업그레이드 중 작업을 계속 실행하면 부하가 생깁니다. 아래는 중지와 재개 시간을 따로 관리하기 위해 업그레이드 모드를 시험한 경우입니다.

아래 요청은 클러스터 전체의 ML 작업에 영향을 줍니다. 격리된 실습 환경에서만 예제를 실행합니다. 모드를 켜고 상태를 확인한 뒤 마지막 요청으로 해제합니다.

```json
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

ECH 9.5.5의 [회차별 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json)에는 전환 요청과 재할당 관측이 따로 남아 있습니다.

| 열린 작업 | 모드 활성화 요청 | 해제 후 재할당을 확인한 대상과 시간 |
| --- | --- | --- |
| 14 | 1.5초 | 전체 14개, 3.6초 |
| 494 · 1회 | 45초 초과로 도구 시간 초과, 완료 시각 미상 | 480개, 96초 |
| 494 · 2회 | 42.9초 | 480개, 124초 |

모드가 켜진 동안 기존 작업의 할당이 보류됐고 새 작업 열기 요청은 거절됐습니다. 494개 중 나머지 14개의 재할당 시각과 데이터 처리 재개 시각은 기록하지 않았습니다.

[API 기본 시간 제한](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)은 30초입니다. 첫 회차의 45초는 호출 도구의 한계입니다. 시간 초과 후에는 상태를 조회하세요. 두 번째 회차의 재할당 관측은 첫 회차보다 28초 늦었습니다. 이 차이를 탐지 중단 시간으로 쓰거나 작업 수에 비례해 외삽할 수 없습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**Job 추가가 막히면 개수와 메모리, 동시 기동 제한을 따로 확인하세요.**

노드에 메모리가 남아도 여러 job을 한꺼번에 여는 단계에서 기다릴 수 있습니다. 순차 기동 결과를 비교한 뒤 분할이나 증설을 결정하세요.

</aside>

- job이 늘면 node당 열린 job 수 512가 메모리보다 먼저 한계가 될 수 있습니다. 자리가 없다는 메시지가 메모리를 말해도 열린 job 수부터 셉니다.
- job 수가 한계라면 ML node를 키우지 말고 대수를 늘립니다. node 1대가 빠져도 job이 다 들어가게 잡습니다.
- 주기와 복구 단위가 같으면 partition 통합을 시험하고, 대상 환경의 메모리와 처리량을 비교합니다.
- API로 만든 작업이 보이지 않으면 권한과 Space, 동기화 예정 목록을 확인합니다.
- group은 팀, 도메인, 중요도를 축으로 여러 개 붙이고, health rule은 중요도 group마다 나눕니다.
- 업그레이드 때 요청 완료와 작업 재할당, 데이터 처리 재개를 따로 기록합니다.

## 참고 문서

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
