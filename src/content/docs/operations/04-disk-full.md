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

로그를 쓰던 인덱스에서 HTTP 429와 함께 `cluster_block_exception`이 돌아왔습니다. 오류에 `flood-stage`와 `read-only-allow-delete`가 보입니다. 공간을 비운 직후에도 같은 요청이 실패한다면, 디스크 사용률과 인덱스 차단 설정 중 무엇을 확인해야 할까요?

:::note[적용 범위]
- 직접 운영하는 Elasticsearch 9.x 기준입니다. 2026년 12월 20일 [공식 문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)를 확인하고 9.6.0 Basic에서 [두 번 실험했습니다](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release). Serverless에는 이 노드 관리 절차를 적용하지 않습니다.
- [조회 명령 모음](https://github.com/Munsik/engineering-notes/blob/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/disk-full.console)에서 `water`를 대상 인덱스 이름으로 바꾸세요. 클러스터와 해당 인덱스에 대한 모니터링 권한, 설정 조회 권한을 먼저 확인하세요.
:::

[핵심 판단](#key-takeaway)

## watermark 단계

[디스크 할당 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)에서 watermark는 사용량에 따라 샤드 배치나 쓰기를 제한하는 임계값입니다. 일반 데이터 노드의 기본값은 다음과 같습니다.

| 단계 | 사용률 / 필요한 여유 공간의 상한 | 임계값을 넘으면 |
| --- | --- | --- |
| low | 85% / 200GB | 새 샤드 할당을 제한합니다. 새 인덱스의 기본 샤드는 예외지만 복제본에는 적용됩니다. |
| high | 90% / 150GB | 기존 샤드도 다른 노드로 옮기려고 합니다. 같은 데이터 티어에 할당 조건을 만족하는 노드가 없으면 이동하지 못합니다. |
| flood-stage | 95% / 100GB | 이 노드에 샤드가 하나라도 있는 인덱스는 전체 쓰기가 차단됩니다. |

[차단 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) 이름의 `allow_delete`는 인덱스 전체 삭제를 허용한다는 뜻입니다. 개별 문서 삭제는 일시적으로 공간을 더 쓸 수 있어 차단됩니다.

### 큰 디스크에서는 남은 공간이 기준이 된다

비율 기준에서 필요한 여유 공간은 비율로 계산한 값과 상한(max headroom) 중 작은 쪽입니다. [기본 상한](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)은 해당 임계값을 직접 지정하지 않았을 때만 적용됩니다. 전용 frozen 노드의 flood-stage 상한 기본값은 20GB입니다.

예를 들어 일반 데이터 노드의 디스크가 10TB라면 5%는 약 500GB입니다. 기본 설정에서는 상한이 100GB라서 사용률이 약 99%를 넘어야 차단됩니다. 반대로 flood-stage를 `95%`로 직접 지정하고 상한을 생략하면 약 500GB를 남겨야 합니다. [클러스터 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 직접 지정한 값과 기본값을 함께 확인하세요. 바이트로 정한 임계값은 남은 공간을 뜻합니다.

## read-only 풀기

```mermaid
flowchart TD
    A["오류에서 flood-stage 확인"] --> B["해당 인덱스의 샤드와 노드별 여유 공간 확인"]
    B --> C["공간 확보 후 샤드 이동 점검"]
    C --> D{"관련 노드 모두<br/>실제 high 기준 아래인가?"}
    D -- 예 --> E["차단 설정 확인 후 쓰기 시험"]
    D -- 아니오 --> C
```

```console
GET _cluster/settings?include_defaults=true&flat_settings=true
GET _cat/allocation?v&s=disk.percent:desc
GET _cat/indices?v&h=index,pri,rep,store.size,creation.date.string&s=store.size:desc&bytes=gb
GET _health_report/disk
GET _cat/shards/water?v
GET water/_settings?flat_settings=true
GET _cat/recovery?v&active_only=true
```

[샤드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)에서 찾은 노드를 [디스크 사용량](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)과 대조합니다. [인덱스 크기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-indices)는 삭제 후보를 찾는 데 쓰고, [디스크 상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)로 영향 범위를 봅니다. [진행 중인 복구](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery)가 없는데도 샤드가 남으면 [할당 설명 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)에 해당 인덱스와 샤드 번호, 기본 샤드 여부를 지정해 이동을 막은 조건을 확인하세요.

| 선택지 | 먼저 확인할 사항 |
| --- | --- |
| [용량 증설](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-data-node-out-of-disk) | 증설에 걸리는 시간과 대상 티어를 확인합니다. |
| [보관 기한이 지난 인덱스 삭제](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete) | 삭제 승인과 복구 요건을 확인합니다. 데이터 스트림의 현재 쓰기 인덱스는 먼저 롤오버해 쓰기 대상을 바꿔야 합니다. |
| [복제본 임시 축소](https://www.elastic.co/docs/troubleshoot/elasticsearch/decrease-disk-usage-data-node) | 해당 노드에 줄일 복제본이 있는지 봅니다. 이미 미할당인 복제본을 줄여도 공간은 늘지 않습니다. [복제본이 0개](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)면 유일한 사본을 잃을 수 있습니다. |

[임계값 임시 상향](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)으로 디스크 용량이 늘지는 않습니다. 임시 변경 전에 복제본 수와 임계값, 상한을 기록하고 증설 후 원래 값으로 복원하세요. 디스크 사용률이 실제 high 기준 아래로 내려가면 차단이 자동으로 풀립니다. [인덱스 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)에서 `index.blocks.read_only_allow_delete`가 사라졌는지 확인하고 허용된 시험 문서로 쓰기를 확인하세요. 전용 [마스터 노드](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-master-node-out-of-disk)와 [다른 역할의 노드](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-other-node-out-of-disk)는 각각의 공간 확보 절차를 따르세요.

## 디스크가 이유 없이 늘 때

[`disk.used`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation)에는 운영체제와 다른 프로그램, translog(최근 작업 기록)가 포함됩니다. `disk.indices`는 샤드 저장 공간만 집계하며 translog를 제외하고 하드 링크 파일을 중복 계산할 수 있습니다. 두 값의 차이만으로 누수나 원인을 확정할 수 없습니다.

- 같은 디스크의 로그와 [JVM 힙 덤프 경로](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)를 확인하세요. 데이터 디렉터리에서 파일을 직접 지우면 안 됩니다.
- [샤드별 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)에서 `GET _stats/translog?level=shards`의 `size_in_bytes`와 `uncommitted_size_in_bytes` 추세를 따로 봅니다. [강제 병합](../../data/02-merge-and-force-merge/)이 진행 중인지도 확인하세요.
- [9.5.0부터 9.5.2까지 알려진 결함](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)도 있습니다. 기본 샤드가 있는 노드에서 색인 압력 한도를 넘는 순간 처리 중인 벌크 요청 일부가 복제되지 않으면 사본이 서로 달라져 translog 정리가 막힐 수 있습니다. 이때 검색에 보이더라도 성공 응답을 받지 못한 항목은 사라질 수 있습니다. 9.5 계열은 수정 버전인 9.5.3 이상으로 올리세요.

## 재발 방지

- [ILM 롤오버](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)의 `max_primary_shard_size: 50gb`는 가장 큰 기본 샤드를 기준으로 쓰기 대상을 바꾸는 예입니다. 노드 용량의 상한은 아닙니다. [삭제 단계](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-delete)를 보관 정책에 맞추고 [ILM 오류](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)는 `GET */_ilm/explain?only_errors=true`로 확인하세요.
- [직접 운영하는 환경의 구독표](https://www.elastic.co/subscriptions)에서 ILM은 Basic에 포함됩니다. [frozen 티어](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)에 일부만 마운트하는 searchable snapshots는 Enterprise와 스냅샷 저장소가 필요합니다. [티어 선택 기준](../../data/05-tiers-and-retention/)도 확인하세요.
- 노드 하나가 빠져도 같은 티어의 다른 노드가 그 샤드를 받을 여유가 있는지 계산하세요.

<span id="공간을-확보하고-몇-초-뒤에-다시-쓸-수-있었나"></span>

## 공간 확보 후 쓰기 재개 시간

2026년 12월 18일 Rancher Desktop의 Elasticsearch 9.6.0 노드 3대 중 한 대에 replica 없는 index를 고정했습니다. 데이터 경로를 256 MiB tmpfs로 제한하고 247 MiB 파일을 썼습니다. 호스트 디스크는 채우지 않았습니다. [flood stage](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)는 95%, high는 90%, 디스크 통계 갱신 주기는 10초로 설정했습니다.

| 회차 | 차단 관측 시 사용률 | 파일 생성 후 차단까지 | 파일 삭제 후 자동 해제까지 | 쓰기 HTTP 상태 |
| --- | --- | --- | --- | --- |
| 1 | 96.55% | 7.33초 | 9.93초 | 201 → 429 → 200 |
| 2 | 96.57% | 9.88초 | 9.92초 | 200 → 429 → 200 |

사용률은 100 × (1 − 사용 가능 바이트 ÷ 전체 바이트)입니다. 0.5초 간격으로 차단 설정이 처음 나타나고 사라진 시점을 확인했습니다. 같은 ID를 써서 최초 생성만 201입니다. 차단까지 걸린 시간은 두 번에 2.55초 차이가 났습니다. 공간을 비워도 다음 통계 갱신 전에는 쓰기가 계속 막힐 수 있습니다.

두 번 모두 429의 원인은 `cluster_block_exception`이었습니다. 재시도 횟수를 늘리기 전에 공간을 확보하고, 계속 막히면 해당 index의 모든 shard가 놓인 노드의 여유 공간과 차단 설정을 확인하세요. 이 실험은 용량에 따른 차단 동작만 봅니다. 실제 디스크 I/O와 shard 이동 시간은 포함하지 않았습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) · [disk.py](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/disk.py) · [water.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/water.json)

### 공간을 비운 직후의 쓰기

2026년 12월 20일 [새 실험과 원본 응답](https://github.com/Munsik/engineering-notes/tree/d219c56e5eabba872079a85abb73240f242b7e2c/labs/operations/flood-release)에서는 회차마다 Elasticsearch 9.6.0 Basic 노드 한 대를 새로 띄웠습니다. 기본 샤드 하나, 복제본 0개, 256 MiB 메모리 파일 시스템에 247 MiB 시험 파일, 통계 갱신 주기 10초로 맞췄습니다. 같은 ID와 본문으로 쓰고 차단 중에는 그 문서의 삭제도 시도했습니다.

| 회차 | 차단 후 사용률 | 차단 관측까지 | 즉시 재시도 후 해제 관측까지 | 생성 → 차단 중 쓰기 → 파일 삭제 직후 쓰기 → 해제 후 쓰기 |
| --- | --- | --- | --- | --- |
| 1 | 96.56% | 8.253초 | 10.058초 | 201 → 429 → 429 → 200 |
| 2 | 96.56% | 7.645초 | 9.503초 | 201 → 429 → 429 → 200 |

두 번 모두 차단 중 문서 삭제도 429로 실패했습니다. 시험 파일을 지운 직후에도 쓰기는 실패했고 차단 설정이 사라진 뒤에야 성공했습니다. 차단과 해제 관측 시간의 회차 간 차이는 각각 0.608초와 0.555초입니다. 조회 사이에 0.5초씩 기다렸고 요청 처리 시간도 포함됩니다. 앞선 실험과 해제 시간 측정 시작점이 다릅니다. 이 결과로 운영 환경에서 기다릴 시간을 정할 수는 없습니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**디스크가 가득 찼다면 쓰기 차단을 수동으로 풀지 말고 먼저 공간을 확보하세요.**

다른 노드에도 여유가 없으면 샤드를 옮기기 어렵습니다. 샤드 이동을 확인하고, 해당 노드의 사용률이 high watermark 아래로 내려가면 쓰기를 다시 시험하세요. 그때도 실패하면 남은 차단 설정을 조사하세요.

</aside>

차단이 계속되면 실패 응답의 차단 사유를 다시 읽으세요. 다른 종류의 차단이면 이 복구 절차를 중단하고 해당 설정부터 조사하세요.
