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
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서와 설정 reference는 2026년 11월에 다시 확인했습니다.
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

| 단계 | 연 job | 모두 붙을 때까지 | ML 메모리 사용 |
| --- | --- | --- | --- |
| 1 | 1에서 100번 | 약 16초 | 9.9GB |
| 2 | 101에서 300번 | 65초 시점에 모두 붙어 있음(중간 시각은 못 잼) | 17.3GB |
| 3 | 301에서 500번 | 499번까지 약 56초, 500번은 붙지 않음 | 22.4GB |
| 4 | 501에서 600번 | 붙지 않음 | 22.4GB |

![Stack Management의 Machine Learning Overview. Nodes 영역에 ML node 1대(32GB)의 메모리 사용 막대가, 아래 Anomaly Detection Jobs 영역에 전체 562개, 열린 job 493개가 보입니다.](../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

Stack Management의 **Machine Learning Overview**에서 node별 메모리 사용과 열린 job 수를 한 화면에 볼 수 있습니다. 위 화면은 시험용 job 480개를 열어 둔 상태입니다(기존 job 13개 포함 493개).

3단계에서 node의 열린 job이 기존 13개를 합쳐 정확히 512개가 됐고, 그 뒤 job은 모두 `opening` 상태로 남았습니다. 메모리는 1.4GB 남아 있었으니, 먼저 닿은 한계는 메모리가 아니라 node당 job 수였습니다.

### 자리가 없을 때 남는 메시지

붙지 못한 job의 상태와 메시지는 이랬습니다.

```text
assignment_explanation: persistent task is awaiting node assignment.

Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

메시지는 메모리가 0이라고 말하지만 실제로는 1.4GB가 남아 있었습니다. 이 메시지의 여유 메모리는 job 수 한도에 닿은 node를 빼고 계산합니다. 남은 ML node 가운데 여유 메모리가 가장 큰 값을 보여 주는데, 남은 node가 없으면 0이 됩니다(Elasticsearch 9.5.5 소스 `JobNodeSelector.java`의 `currentCapacityAndMaxFreeMemory`). 이 audit 메시지는 lazy node를 기다리는 할당 상태에서만 남습니다(`AbstractJobPersistentTasksExecutor.java`). ML autoscaling을 켠 ECH가 이 경우입니다. lazy node가 없는 cluster에서는 `assignment_explanation`에 node별 이유가 나오고, 한도에 닿은 node는 `This node is full`로 표시됩니다(`JobNodeSelector.java`). 이 메시지만 보고 `model_memory_limit`을 줄이거나 메모리를 늘려도 job은 열리지 않습니다. 열린 job 수부터 셉니다.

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

판단 이유에는 대기 중인 job 수가 나오지만, 요청하는 값은 메모리입니다. 기다리는 job이 필요로 하는 메모리를 더해 node 크기나 전체 메모리를 요청합니다. node 크기가 커지는 방향으로 늘면 node당 512개 한도는 그대로라 job 수 문제는 풀리지 않습니다. job 수가 한계라면 ML node 수가 늘어야 합니다. lab에서는 10분 넘게 기다려도 node가 늘지 않았습니다. 배포의 ML autoscaling 최대 크기에 이미 닿았는지는 확인하지 못했습니다.

job이 수백 개가 될 환경이라면 ML node 크기를 키우기보다 여러 대로 나누는 편이 맞습니다. node 1대에 job 512개가 상한이므로, 1,000개를 열려면 node가 최소 2대 필요합니다. 장애에 대비해 한 대를 잃어도 나머지에 다 들어가게 하려면 3대가 필요합니다.

### 다시 열 때가 처음보다 느렸다

모든 job을 닫았다가 480개를 다시 열자 모두 붙는 데 132초가 걸렸습니다. 처음 40초 동안은 초당 1개 정도였고, 그 뒤 초당 5개 정도로 빨라졌습니다. 처음 열 때보다 느린 이유는 확인하지 못했습니다. 재시작 계획에는 "job 수백 개가 다시 붙는 데 몇 분"을 넣어 두는 게 안전합니다.

<span id="묶을까-나눌까"></span>

## Job 통합과 분리 기준

job 수를 가장 확실하게 줄이려면 같은 분석을 job 하나에 묶습니다. host 50대의 평균 지연을 보는 같은 분석을 두 가지로 만들어 비교했습니다. 데이터는 14일치, 5분 간격, 20만 건입니다.

| 구성 | job 수 | model_bytes 합계 |
| --- | --- | --- |
| host마다 job 하나 (`term` query로 host 하나씩) | 50 | 1,280.8MB (job 하나 25.6MB) |
| `partition_field_name: host.name` job 하나 | 1 | 28.0MB |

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

job이 수백 개면 Kibana에서 손으로 만들 수 없습니다. 정의를 파일로 두고 API로 배포합니다. 이때 놓치기 쉬운 것이 Kibana 쪽입니다.

### API로 만든 job은 Kibana에 바로 보이지 않는다

Elasticsearch API로 만든 job은 Kibana saved object가 없어서 Machine Learning 화면에 보이지 않습니다. lab에서는 더 큰 문제가 있었습니다. API로 만든 job을 대상으로 anomaly detection rule을 만들자, rule이 실행될 때마다 이렇게 실패했습니다.

```text
No known job with id 'lab-loop-latency'
```

Kibana의 sync API를 부르자 job 602개의 saved object가 만들어졌고, 그다음 실행부터 rule이 정상 동작했습니다.

```bash
curl -X GET "${KIBANA_URL}/api/ml/saved_objects/sync" \
  -H "Authorization: ApiKey ${API_KEY}" -H "kbn-xsrf: true"
```

공식 문서는 이 sync가 Kibana가 시작될 때와 그 뒤 주기적으로 자동으로 돈다고 설명합니다. 다만 주기를 기다리는 동안 rule이 실패하므로, 배포 스크립트에서 job을 만든 직후에 직접 부르는 게 안전합니다. space를 나눠 쓴다면 `/s/<space_id>/api/ml/saved_objects/sync`로 해당 space에서 부르거나, `update_jobs_spaces` API로 job이 보일 space를 정합니다.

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

열린 job 수가 node 한도에 가까워지는 것은 health rule이 보지 않습니다. 열린 job 수를 정기적으로 세서 node 수 × 512의 80%쯤에서 알리게 해 둡니다. 숫자는 예시입니다.

## 업그레이드와 재시작

job이 많을수록 재시작 시간이 길어집니다. 공식 업그레이드 준비 문서는 ML job을 업그레이드 전에 닫았다가 끝난 뒤 여는 것을 선택 사항으로 둡니다. job이 rolling upgrade 중에도 돌 수는 있지만 클러스터 부담이 커지기 때문입니다.

job을 하나씩 닫고 여는 대신 upgrade mode를 쓸 수 있습니다. 켜면 모든 job과 datafeed의 task가 멈추고, 새 job을 열 수 없습니다.

```json
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

lab에서 열린 job 수를 바꿔 가며 쟀습니다.

| 열린 job | 켜는 요청이 끝나기까지 | 끈 뒤 모든 job이 다시 붙기까지 |
| --- | --- | --- |
| 14 | 1.5초 | 약 4초 |
| 494 | 42.9초 | 96초, 다시 측정했을 때 124초 |

켜져 있는 동안 job은 `opened` 상태 그대로지만 node에서 빠집니다. assignment explanation에 "persistent task cannot be assigned while upgrade mode is enabled."가 남고, ML 메모리 사용은 0이 됩니다. job을 열려고 하면 "Cannot perform cluster:admin/xpack/ml/job/open action while upgrade mode is enabled"로 거부됩니다.

두 가지를 챙깁니다. 켜는 요청의 기본 timeout은 30초라, job이 수백 개면 시간 안에 끝나지 않을 수 있습니다. timeout을 넉넉히 줍니다. 그리고 끈 뒤 job이 다시 붙는 2분 남짓 동안은 탐지가 멈춰 있습니다. 이 구간은 alert가 오지 않아도 정상이 아닙니다. maintenance window와 작업 공지에 이 시간을 넣어 둡니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**Job 추가가 막히면 개수와 메모리, 동시 기동 제한을 따로 확인하세요.**

노드에 메모리가 남아도 여러 job을 한꺼번에 여는 단계에서 기다릴 수 있습니다. 순차 기동 결과를 비교한 뒤 분할이나 증설을 결정하세요.

</aside>

- job이 늘면 node당 열린 job 수 512가 메모리보다 먼저 한계가 될 수 있습니다. 자리가 없다는 메시지가 메모리를 말해도 열린 job 수부터 셉니다.
- job 수가 한계라면 ML node를 키우지 말고 대수를 늘립니다. node 1대가 빠져도 job이 다 들어가게 잡습니다.
- 같은 지표를 같은 주기로 보는 entity는 partition job 하나로 묶습니다. 절감 폭은 배포 환경에서 따로 측정합니다.
- API로 만든 job은 만든 직후 Kibana saved object sync를 부릅니다. 안 부르면 anomaly detection rule이 job을 찾지 못합니다.
- group은 팀, 도메인, 중요도를 축으로 여러 개 붙이고, health rule은 중요도 group마다 나눕니다.
- upgrade mode를 켜고 끄는 데 job 수에 비례해 시간이 걸립니다. timeout을 넉넉히 주고, 탐지가 멈추는 시간을 작업 계획에 넣습니다.

## 참고 문서

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
