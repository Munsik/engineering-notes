---
title: "Elasticsearch 디스크 부족과 flood-stage 읽기 전용 차단 해제"
description: "먼저 디스크 여유 공간을 확보하고 shard 이동을 확인합니다. 사용량이 high watermark 아래로 내려가면 Elasticsearch가 쓰기 차단을 자동으로 해제합니다."
related:
  - operations/02-red-yellow
  - data/02-merge-and-force-merge
  - data/05-tiers-and-retention
sidebar:
  label: 04. 디스크 부족
  order: 4
---

쓰기가 `read-only-allow-delete` 차단으로 실패합니다. 파일을 일부 지운 직후 다시 써도 될까요? 디스크 여유 공간과 shard 이동, 실제 쓰기 차단 해제 시각을 따로 확인해야 합니다.

:::note[기준]
- Elasticsearch 9.x 기준입니다. 공식 문서와 known issues는 2026년 11월에 다시 확인했습니다.
- 명령 모음은 [`labs/operations/disk-full.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/disk-full.console)에 있고, 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 실행해 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## watermark 단계

| 단계 | 기본값(퍼센트 / 남은 공간 상한) | 동작 |
| --- | --- | --- |
| low | 85% / 200GB | 그 노드에 replica를 새로 할당하지 않음(새 index의 primary는 예외) |
| high | 90% / 150GB | 그 노드에서 shard를 다른 노드로 옮김 |
| flood-stage | 95% / 100GB | 그 노드에 shard가 있는 모든 index에 쓰기 차단(read-only-allow-delete) |

근거: [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors). 같은 문서에 따르면 쓰기 차단은 디스크 사용률이 high watermark 아래로 내려가면 자동으로 풀립니다. Elastic Cloud 콘솔의 75% 빨간 표시는 시각 표시일 뿐 Elasticsearch 동작과는 관계없습니다.

### 큰 디스크에서는 남은 공간이 기준이 된다

퍼센트로 정한 watermark에는 필요한 여유 공간의 상한(max headroom)을 둘 수 있습니다. 기본값은 low 200GB, high 150GB, flood-stage 100GB이고, dedicated frozen 노드의 flood-stage는 20GB입니다. 디스크가 크면 퍼센트보다 이 상한에 먼저 닿습니다. 예를 들어 10TB 디스크의 flood-stage는 95%(남은 공간 500GB)가 아니라 남은 공간 100GB(사용률 약 99%)에서 걸립니다([Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings#disk-based-shard-allocation)).

각 watermark의 기본 여유 공간 상한은 해당 watermark를 직접 설정하지 않았을 때만 적용됩니다. 같은 10TB 디스크라도 flood-stage에 `95%`를 명시하고 상한을 따로 설정하지 않으면 필요한 여유 공간은 약 500GB가 됩니다. 작은 디스크에서 5%가 원래 상한보다 작았다면 같은 비율을 명시해도 기준은 달라지지 않습니다.

flood-stage는 그 노드에 shard가 하나라도 있는 index 전체를 막습니다. 노드 하나의 디스크가 차면 여러 index의 쓰기가 한꺼번에 멈추는 이유입니다.

## read-only 풀기

```mermaid
flowchart TD
    A["쓰기 실패:<br/>read-only-allow-delete"] --> B["1. 어느 노드가 찼나<br/>GET _cat/allocation"]
    B --> C["2. 공간 확보<br/>오래된 index 삭제, replica 축소, 노드나 디스크 추가"]
    C --> D{"high watermark(90%)<br/>아래로 내려갔나?"}
    D -- 예 --> E["차단 자동 해제 확인"]
    D -- 아니오 --> C
    E --> F["3. 재발 방지<br/>ILM, 크기 기준 rollover, frozen"]
```

```console
GET _cat/allocation?v&s=disk.percent:desc
GET _cat/indices?v&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb
GET _health_report/disk
```

공간을 만드는 방법입니다([Fix data node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk), [Decrease disk usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node)).

| 방법 | 효과 | 주의 |
| --- | --- | --- |
| 오래된 index, data stream backing index 삭제 | 즉시 | 보관 정책 확인. data stream의 write index는 지울 수 없음 |
| replica 줄이기 | 즉시, 해당 index 크기만큼 | 그 index는 노드 하나만 잃어도 데이터를 잃음. 임시 조치 |
| 노드 추가, 디스크 증설 | 근본 해결 | 시간이 걸림 |
| 일시적으로 watermark 상향 | 시간 확보 | 디스크가 정말 가득 차면 노드가 멈춤. 공간 확보 뒤 반드시 되돌림 |

```console
PUT logs-app-2026.10.*/_settings
{ "index.number_of_replicas": 0 }

PUT _cluster/settings
{
  "persistent": {
    "cluster.routing.allocation.disk.watermark.high": "93%",
    "cluster.routing.allocation.disk.watermark.flood_stage": "97%"
  }
}
```

임시 조치 전에는 기존 설정을 기록하세요. 공간을 확보한 뒤에는 원래 있던 값과 여유 공간 상한을 복원합니다. 원래 직접 설정한 값이 없던 항목만 `null`로 지웁니다. 임시 기준을 그대로 두면 다음 장애 때 대응할 시간이 줄어들 수 있습니다. [사용률이 high watermark 아래로 내려간 뒤](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) 자동으로 차단이 풀렸는지 실제 쓰기로 확인합니다.

`cluster.routing.allocation.disk.threshold_enabled: false`는 disk decider를 끄고 기존 read-only 차단까지 지웁니다(같은 문서). 디스크 보호 장치 전체를 끄는 것이라 긴급 조치로도 권하지 않습니다.
master 전용 노드나 기타 노드의 디스크가 차는 경우는 [Fix master node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk), [Fix other node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk)를 따릅니다.

## 디스크가 이유 없이 늘 때

`_cat/allocation`의 `disk.indices`(shard 데이터)보다 `disk.used`(디스크 전체 사용)가 훨씬 크면, shard 데이터가 아닌 무엇인가가 디스크를 쓰고 있습니다.

| 원인 | 확인 |
| --- | --- |
| 같은 디스크의 로그, heap dump, 다른 프로그램 | data 디렉터리 밖의 사용량도 `du -sh`로 확인하세요. [Heap dump 기본 경로](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)는 버전에 따라 logs 또는 data 디렉터리입니다. 실제 JVM의 `-XX:HeapDumpPath`도 확인하세요. |
| translog가 정리되지 않음 | `GET _stats/translog?level=shards`의 `uncommitted_size_in_bytes` |
| 진행 중이거나 실패한 recovery의 임시 파일 | `GET _cat/recovery?active_only=true` |
| force merge 중 임시 증가 | [데이터 설계 02](../../data/02-merge-and-force-merge/) |

9.5.0에서 9.5.2를 쓰고 있다면 known issue를 먼저 확인합니다. primary를 가진 노드가 indexing pressure 한도를 넘는 순간 처리 중이던 bulk의 일부가 replica로 복제되지 않아 primary와 replica 내용이 어긋날 수 있습니다. 이 상태에서는 translog가 정리되지 않아 디스크를 과도하게 쓰고, recovery가 매우 오래 걸릴 수 있습니다. 9.5.3에서 수정됐고, 9.5 계열 사용자는 9.5.3 이상으로 빨리 올리라고 권합니다([Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues), [elastic/elasticsearch#158212](https://github.com/elastic/elasticsearch/issues/158212)). 영향 여부를 판단하는 방법과 우회 방법은 issue에 있습니다.

## 재발 방지

| 방법 | 내용 |
| --- | --- |
| 보관 기간 자동화 | ILM이나 data stream lifecycle의 삭제 단계 |
| 크기 기준 rollover | `max_primary_shard_size: 50gb`. 기간만으로 rollover하면 shard가 커져 노드 하나의 디스크를 한꺼번에 씀 |
| 오래된 데이터 이동 | frozen tier([데이터 설계 05](../../data/05-tiers-and-retention/)) |
| 저장 크기 축소 | logsdb([데이터 설계 03](../../data/03-storage-footprint/)) |
| 추세 감시 | 01의 매월 점검. 85%에 닿기 전에 증설 |
| ILM 오류 감시 | `GET */_ilm/explain?only_errors=true`. ILM이 멈추면 삭제도 rollover도 멈춤 |

sizing 단계에서 디스크를 85%까지 쓸 수 있다고 보지 않습니다. 노드 하나를 잃었을 때 나머지 노드가 그 shard를 받아야 하므로, 평소 사용률은 그만큼 낮아야 합니다.

<span id="공간을-확보하고-몇-초-뒤에-다시-쓸-수-있었나"></span>

## 공간 확보 후 쓰기 재개 시간

2026년 12월 18일 Rancher Desktop의 Elasticsearch 9.6.0 노드 3대 중 한 대에 replica 없는 index를 고정했습니다. 데이터 경로를 256 MiB tmpfs로 제한하고 247 MiB 파일을 썼습니다. 호스트 디스크는 채우지 않았습니다. [flood stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)는 95%, high는 90%, 디스크 통계 갱신 주기는 10초로 설정했습니다.

| 회차 | 차단 관측 시 사용률 | 파일 생성 후 차단까지 | 파일 삭제 후 자동 해제까지 | 쓰기 HTTP 상태 |
| --- | --- | --- | --- | --- |
| 1 | 96.55% | 7.33초 | 9.93초 | 201 → 429 → 200 |
| 2 | 96.57% | 9.88초 | 9.92초 | 200 → 429 → 200 |

사용률은 100 × (1 − 사용 가능 바이트 ÷ 전체 바이트)입니다. 0.5초 간격으로 차단 설정이 처음 나타나고 사라진 시점을 확인했습니다. 같은 ID를 써서 최초 생성만 201입니다. 차단까지 걸린 시간은 두 번에 2.55초 차이가 났습니다. 공간을 비워도 다음 통계 갱신 전에는 쓰기가 계속 막힐 수 있습니다.

두 번 모두 429의 원인은 `cluster_block_exception`이었습니다. 재시도 횟수를 늘리기 전에 공간을 확보하고, 계속 막히면 해당 index의 모든 shard가 놓인 노드의 여유 공간과 차단 설정을 확인하세요. 이 실험은 용량에 따른 차단 동작만 봅니다. 실제 디스크 I/O와 shard 이동 시간은 포함하지 않았습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/water.json)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**디스크가 가득 찼다면 쓰기 차단을 수동으로 풀지 말고 먼저 공간을 확보하세요.**

다른 노드에도 여유가 없으면 샤드를 옮기기 어렵습니다. 샤드 이동을 확인하고, 해당 노드의 사용률이 high watermark 아래로 내려가면 쓰기를 다시 시험하세요. 그때도 실패하면 남은 차단 설정을 조사하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| read-only 오류 | 공간 확보로 90% 아래로. 차단은 자동 해제 |
| 시간이 급함 | replica 임시 축소, watermark 임시 상향. 공간 확보 뒤 되돌림 |
| `disk.used`가 `disk.indices`보다 큼 | data 디렉터리 밖, translog, recovery 확인. 9.5.0에서 9.5.2면 known issue 먼저 |
| 반복됨 | 크기 기준 rollover, 보관 자동화, 증설 시점 계산 |

## 참고 문서

- [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)
- [Cluster-level shard allocation and routing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)
- [Fix data node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk)
- [Decrease disk usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node)
- [Fix master node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk)
- [Fix other node out of disk](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
- [elastic/elasticsearch#158212](https://github.com/elastic/elasticsearch/issues/158212)
