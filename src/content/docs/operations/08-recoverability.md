---
title: "Elasticsearch 노드 장애에 대비한 replica와 snapshot 설계"
description: "노드 장애에 대비해 복사본을 나눠 배치하고, 잘못된 삭제에 대비해 스냅샷을 복원합니다. 주문 ID와 금액을 원장과 대조해 복구 범위를 정합니다."
related:
  - operations/02-red-yellow
  - change/07-cluster-config
  - change/08-major-upgrade
sidebar:
  label: 08. 장애 대비와 복구
  order: 8
tags: [incidents, storage]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

주문 A가 삭제됐습니다. replica에도 삭제가 반영됐습니다. 어제 백업을 복원했더니 현재 주문과 건수가 같습니다. 복원본으로 바꿔도 오늘 받은 주문이 남을까요? [읽을 복사본이 없다면](../02-red-yellow/#남은-복사본이-없을-때) 먼저 복구에 쓸 원본을 찾으세요.

:::note[기준과 전제]
직접 운영하는 Elasticsearch 9.x에서 장애 영역을 고려한 shard 배치와 스냅샷 수명 주기 관리(SLM)를 다룹니다. 2026년 12월 28일 공식 문서를 대조했습니다. [Hosted와 ECE](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness)는 영역 배치를 플랫폼이 맡습니다. [Hosted의 기본 정책](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)인 `cloud-snapshot-policy`와 연결된 `found-snapshots` 저장소는 그대로 두세요.

[자체 운영 구독표](https://www.elastic.co/subscriptions)에서 스냅샷·복원 API와 SLM은 Basic에 포함됩니다. 여러 클러스터 간 복제(CCR)와 머신 러닝(ML) 이상 탐지는 Platinum 또는 Enterprise에 표시됩니다. 신규 자체 운영 고객에게는 Platinum을 판매하지 않습니다. CCR에 참여하는 클러스터는 모두 CCR을 지원하는 같은 유형의 라이선스가 필요합니다. 각 작업에 필요한 권한도 따로 확인하세요. [조회 예시](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/recoverability.console) · [9.6.0 Basic 실험](https://github.com/Munsik/engineering-notes/tree/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap)
:::

[핵심 판단](#key-takeaway)

## 복구 목표부터 정한다

주문 원장과 대조해 어디까지 되살릴 수 있어야 하는지 정합니다. 복구 시점 목표(RPO)는 감수할 수 있는 데이터 손실을 시간으로 나타냅니다. 허용치가 15분이라면 사고 전 15분보다 더 오래된 주문까지 누락될 때 목표를 벗어납니다. 백업 예약 간격만 보지 말고 마지막으로 복원할 수 있는 주문과 이후 재처리할 수 있는 기록을 확인합니다.

복구 시간 목표(RTO)는 업무가 중단된 뒤 다시 사용할 수 있어야 하는 시한입니다. 예를 들어 한 시간 안에 주문을 받아야 한다면 복원, 누락 주문 대조, 전환과 실제 주문 확인까지 한 시간 안에 끝나야 합니다. 두 수치는 설명용 예시입니다.

| 장애 | 먼저 확인할 것 | 남는 위험 |
| --- | --- | --- |
| 데이터 노드 한 대 중단 | 다른 노드의 [동기화된 복사본](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents)과 마스터 선출 가능 여부 | 승격 중 재시도와 남은 노드의 부하 |
| 랙 또는 가용 영역 상실 | [복사본 위치와 투표 과반](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters), 남은 처리 용량 | 일부 shard가 한 영역에만 있을 수 있음 |
| 잘못된 삭제 | 삭제 전 [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)과 이후 정상 주문 원장 | 복원본으로 덮으면 새 주문이 빠질 수 있음 |
| 데이터센터 상실 | 별도 클러스터의 [CCR 팔로워](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication)와 독립된 백업 | 팔로워는 읽기 전용이므로 지연과 쓰기 전환 절차 확인 |

## 최소 구성

[장애에 대비한 구성](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience)은 마스터 후보가 최소 세 대이고 필요한 역할마다 최소 두 대가 있습니다. 일반 shard는 primary shard와 replica를 합쳐 최소 두 복사본을 둡니다. 검색 가능한 스냅샷 index는 이 복사본 수 권고의 예외입니다.

[데이터 노드 두 대에 투표 전용 노드를 더하는 구성](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)에서는 세 대 모두 마스터 선출에 참여합니다. 두 데이터 노드는 각각 마스터가 될 수 있어야 합니다. 독립된 세 번째 노드는 투표에 참여하지만 마스터가 될 수 없습니다. 이 노드로 클라이언트 요청을 보내지 마세요. 두 대만으로는 어느 한 대가 멈춰도 선출이 가능하다고 보장할 수 없습니다.

<span id="복제본을-두지-않을-때의-비용과-위험"></span>

### replica를 두지 않을 때의 비용과 위험

replica가 없으면 해당 shard의 유일한 디스크를 잃었을 때 원본 재적재나 복원이 필요합니다. 다시 넣을 수 있고 그동안 조회 공백을 감수할 때만 고려하세요. replica를 하나 두면 shard 복사본이 하나 더 생기고 [쓰기 작업이 전달](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents)됩니다. 복사본 수만으로 디스크 점유량이나 처리 비용이 정확히 두 배라고 계산할 수는 없습니다.

## 가용 영역과 랙에 나눠 두기

같은 전원이나 스위치에 의존하는 노드를 묶어 장애 영역을 정합니다. 다음은 두 영역에 복사본을 하나씩 두는 [강제 인식 설정](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness) 예시입니다. 각 노드에 실제 영역을 표시하고 마스터 후보 모두에 같은 배치 규칙을 적용합니다.

```yaml
node.attr.zone: zone-a
cluster.routing.allocation.awareness.attributes: zone
cluster.routing.allocation.awareness.force.zone.values: zone-a,zone-b
```

두 번째 영역에서는 `zone-b`로 표시합니다. 한 영역을 잃으면 위 설정은 남은 영역에 두 번째 복사본을 만들지 않습니다. primary shard가 모두 살아 있어도 replica가 비면 [yellow](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-health)입니다. 남은 영역이 전체 요청을 감당할 수 있는지 따로 확인하세요.

[마스터 후보를 두 영역에 2대와 1대로 나누면](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters) 두 대가 있는 쪽을 잃을 때 과반이 사라집니다. 어느 영역을 잃어도 선출하려면 한 대씩 배치하고 독립된 세 번째 위치에 투표 전용 노드를 둡니다. 거리가 먼 데이터센터는 별도 클러스터로 운영합니다.

## 스냅샷으로 되돌릴 수 있는 범위

[스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 Elasticsearch가 지원하는 클러스터 백업 방식입니다. 노드의 데이터 디렉터리를 복사하면 클러스터 전체의 일관성을 보장할 수 없습니다. 스냅샷도 모든 shard를 같은 순간에 찍지는 않습니다. shard마다 시작과 종료 사이의 서로 다른 시점이 담길 수 있어 주문과 결제 기록을 함께 대조해야 합니다.

### SLM으로 주기와 보관을 정한다

클러스터와 함께 사라지지 않을 저장소를 등록합니다. [공유 파일 시스템](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/shared-file-system-repository)을 쓰면 마스터와 데이터 노드 모두 같은 위치에 마운트하고 `path.repo`를 설정합니다. 다음은 [정책 예시](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots)입니다. 이름이 겹치지 않는 시험 환경에서만 사용하세요.

```console
PUT _slm/policy/orders-daily
{
  "schedule": "0 30 1 * * ?",
  "name": "<orders-{now/d}>",
  "repository": "backup-repo",
  "config": { "indices": ["orders-test"], "include_global_state": false },
  "retention": { "expire_after": "30d", "min_count": 5, "max_count": 50 }
}
GET _slm/stats
```

이 정책은 매일 01:30 UTC에 `orders-test`의 스냅샷을 만들도록 예약합니다. [보관 규칙](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-put-lifecycle)은 이 정책으로 만든 스냅샷 중 30일이 지난 것을 정리 대상으로 삼되 최소 5개는 남기고, 50개를 넘으면 만료 전에도 오래된 것부터 정리합니다. 보관 작업 일정은 생성 일정과 별개입니다. 노드 시계를 맞추고 실패 이력을 확인하세요. 스냅샷이 유일한 복구 수단이라면 하루 한 번으로는 15분 손실 목표를 지키기 어렵습니다.

### 저장소와 복원 연습

[저장소 검증](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-verify-repository)은 흔한 구성 오류를 찾습니다. 검증에 성공해도 [스냅샷 상태](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-get), 대상 index 포함 여부와 버전 호환성을 확인해야 합니다. [다른 이름으로 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)하면 두 index를 함께 둘 공간이 필요합니다. 격리 환경에서 아래 `SNAPSHOT_NAME`을 확인한 이름으로 바꾸세요.

```console
POST _snapshot/backup-repo/_verify
GET _snapshot/backup-repo/_all
POST _snapshot/backup-repo/SNAPSHOT_NAME/_restore?wait_for_completion=true
{
  "indices": "orders-test",
  "include_global_state": false,
  "include_aliases": false,
  "rename_pattern": "(.+)",
  "rename_replacement": "restored-$1"
}
GET _cluster/health/orders-test,restored-orders-test
```

[완료 대기](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-restore)를 지정하면 primary shard의 복구 시도가 끝날 때까지 기다립니다. 실패한 시도도 끝난 것으로 셉니다. 복원 응답에서 `snapshot.shards.total`이 예상한 수와 같고 `snapshot.shards.failed`가 0인지 확인한 뒤 복원본에서 실제 업무와 같은 조회를 실행하세요. 검색 응답에서는 `_shards.failed`와 `timed_out`을 확인합니다. 위 예시는 별칭과 전역 상태를 복원하지 않으므로 서비스 전환은 따로 연습해야 합니다.

### 건수가 같은 두 주문 목록

2026년 12월 20일에 복원본과 현재 주문을 두 번 비교했습니다. 매회 Elasticsearch 9.6.0 Basic 노드 한 대를 새로 띄우고 primary shard 하나에 replica를 두지 않았습니다. 따라서 도입에서 설명한 replica로의 삭제 전파는 시험하지 않았습니다.

가상 주문 A와 B를 넣고 [SLM 정책을 수동 실행](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-execute-lifecycle)했습니다. 위의 일일 예약과는 별도 정책입니다. 최대 60회 안에 스냅샷 상태가 `SUCCESS`가 되지 않으면 중단하는 조건을 뒀습니다. 성공을 확인한 뒤에만 C를 추가하고 A를 삭제했습니다. 스냅샷은 다른 이름의 index로 복원했습니다. 전환하면 어느 주문을 잃을까요?

| 주문 ID와 금액 | [1회차](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run1.jsonl) | [2회차](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run2.jsonl) |
| --- | --- | --- |
| 백업 전 | A 10, B 20 | A 10, B 20 |
| C 추가와 A 삭제 후 현재 index | B 20, C 30 | B 20, C 30 |
| 복원본 | A 10, B 20 | A 10, B 20 |

복원본으로 전환하면 A가 다시 보이는 대신 백업 뒤 들어온 C가 빠집니다. 현재 index와 복원본은 모두 두 건이고 공통 주문은 B뿐입니다. 두 회차의 단계별 건수 차이는 0건입니다.

입력 순서대로라면 복원본에는 백업 당시 주문인 A와 B만 있어야 합니다. 실행 뒤 회차마다 저장한 요청과 응답 18쌍에서 금액순 조회 결과를 찾아 주문 ID와 금액을 대조했습니다. 두 index를 함께 조회한 상태는 green이었고 복원과 검색에서 실패한 shard는 없었습니다. 저장한 검색 응답에서는 `timed_out`을 제외해 시간 초과 여부는 확인할 수 없습니다.

임시 저장소는 시험 컨테이너와 함께 사라지므로 운영 백업에 쓰지 마세요. 별칭이 없는 index를 사용했고, 위 예시의 별칭 제외 옵션이나 예약 실행, 보관 정책은 시험하지 않았습니다. A만 다시 넣는 작업이나 서비스 전환도 수행하지 않았으므로 업무 재개 시간은 알 수 없습니다.

[핵심 판단](#key-takeaway)

## rolling restart

[rolling restart](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures) 전에는 디스크 사용량을 실제 low watermark 아래로 낮춥니다. 기본값은 85%이지만 [여유 공간 상한과 개별 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)도 확인합니다. 기본적으로 데이터 노드가 떠나고 1분이 지나면 다른 노드로 복제 작업이 시작될 수 있습니다. 곧 돌아올 노드라면 새 할당을 primary shard로 제한해 불필요한 복제를 줄입니다.

아래 예시는 기존 할당 설정이 없을 때만 씁니다. [설정 우선순위](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-settings)에 따라 임시 설정이 영구 설정을 덮을 수 있습니다. 먼저 기존 값을 기록하고 각 단계의 결과를 확인한 뒤 다음 요청을 실행하세요.

```console
GET _cluster/settings?include_defaults=true&flat_settings=true
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": "primaries" } }
```

1. 가능하면 급하지 않은 적재를 중단하고 `POST _flush`를 실행합니다. ML 작업은 다른 노드가 감당할 수 있으면 계속 실행할 수 있습니다. 잠시 멈추려면 `POST _ml/set_upgrade_mode?enabled=true`를 사용합니다.
2. 노드 한 대만 재시작합니다. `GET _cat/nodes?v`에서 재합류를 확인한 뒤 할당 설정을 원래대로 돌립니다. 아래 `null`은 이전에 영구 설정이 없을 때만 씁니다.

```console
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": null } }
GET _cat/health?v
GET _cat/recovery?v&active_only=true
```

설정이 복구되고 상태가 green이며 필요한 복사본이 모두 활성화된 뒤 다음 노드로 넘어갑니다. 이번에 ML 업그레이드 모드를 켰다면 작업을 모두 마친 뒤 `POST _ml/set_upgrade_mode?enabled=false`로 해제합니다. 작업은 마지막으로 자동 저장한 모델 상태에서 재개합니다.

### 복구 속도

| 설정 | 기본값 | 적용 범위 |
| --- | --- | --- |
| [`indices.recovery.max_bytes_per_sec`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings) | 40 MiB/s | 노드별 송수신 복구 트래픽. 전용 cold·frozen 노드는 메모리에 따라 다름 |
| [`cluster.routing.allocation.node_concurrent_recoveries`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) | 2 | 수신과 송신에 각각 적용. 방향별 설정이 있으면 해당 값 우선 |
| `cluster.routing.allocation.node_initial_primaries_recoveries` | 4 | 재시작 후 로컬 디스크에서 동시에 복구하는 primary shard 수 |

동시 복구 수는 기본값을 유지하는 것이 권장됩니다. 처리량 제한을 높이기 전에는 디스크와 네트워크 여유를 확인하세요. 검색과 적재가 느려지면 원래 값으로 돌립니다.

<span id="노드는-돌아왔는데-사본은-하나인-경우"></span>

### 노드는 돌아왔는데 복사본은 하나인 경우

스냅샷 실험과 별도로 [과거 9.6.0 기록](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/local-restart.json)에서 replica가 하나인 `protected` index를 확인했습니다. [실행 코드](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/restart.py)는 같은 장비에서 마스터 한 대와 데이터 노드 두 대를 실행합니다. 같은 클러스터에서 데이터 노드 한 대를 두 차례 재시작했습니다. 매번 노드가 다시 세 대가 되고 별도 index인 `single`이 green이 된 뒤, 할당 제한을 풀기 전에 `protected`를 확인했습니다.

[두 회차](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96) 모두 중단 전, 중단 중, 재합류 후 할당 제한을 풀기 전, 할당 복구 후의 노드 수는 3 → 2 → 3 → 3이었습니다. 활성 복사본은 2 → 1 → 1 → 2였고, 미할당 shard는 0 → 1 → 1 → 0이었습니다. 단계마다 문서가 800건으로 같아 회차 간 차이는 0건이었습니다.

재합류한 노드가 보일 때도 `protected`의 복사본 두 개 중 하나만 활성 상태였습니다. 50%는 활성 복사본의 비율입니다. 문서 절반이 사라졌다는 뜻이 아닙니다. 다음 노드를 재시작하기 전에 필요한 복사본이 모두 활성화됐는지, 서로 다른 장애 영역에 배치됐는지 확인하세요. 이 실험은 영역 장애를 재현하지 않았습니다.

## 노드를 영구히 뺄 때

[영구 제거 절차](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes)는 재시작과 다릅니다. 남은 노드의 용량과 할당 규칙을 먼저 확인합니다. 다른 제외 설정이 없는 데이터 전용 노드 예시입니다.

```console
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": "data-4" } }
GET _cat/allocation/data-4?v
```

[해당 노드의 행](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cat-allocation)에서 shard가 0개이고 이동이 끝났는지 확인한 뒤 종료합니다. 행이 없으면 노드 이름과 연결부터 확인하세요. 종료 후 위 요청의 `"data-4"`를 `null`로 바꿔 제외 설정을 해제합니다.

마스터 후보는 한 대씩 제거하고 투표 구성이 바뀔 시간을 둡니다. 절반 이상을 동시에 빼야 한다면 먼저 `POST _cluster/voting_config_exclusions?node_names=NODE_NAME`에 대상 이름을 쉼표로 구분해 넣고 성공을 기다립니다. 실패하면 중단합니다. 대상이 모두 떠난 뒤 다른 작업의 제외 항목이 없는지 확인하세요. `DELETE _cluster/voting_config_exclusions`는 목록 전체를 비웁니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**삭제가 반영된 replica에서는 지운 주문을 되살릴 수 없습니다.** replica가 가동 중이어도 주문이 남아 있는지는 따로 확인해야 합니다. 읽을 수 있는 복사본에서 주문 ID를 조회하세요. 삭제 이유는 삭제 로그와 승인 기록에서 확인하세요.

승인된 삭제라면 주문을 되살리지 마세요. 이유를 모르면 복구를 보류하세요. 실수로 지웠다면 삭제 전 스냅샷을 별도 이름으로 복원하고 주문 ID와 금액을 원장과 대조하세요.

두 회차 모두 현재 주문은 B와 C, 복원본은 A와 B였습니다. 현재 index를 복원본으로 교체하면 새 주문 C가 빠집니다. 잘못 지운 A만 복구하고 A의 금액이 원장과 일치하고 B와 C도 그대로인지 확인하세요.

복구 시점이 너무 오래됐다면 백업 주기를, 업무 재개가 늦다면 복구 절차를 검토하세요. rolling restart를 진행할 때는 원래 할당 설정을 복원하고 필요한 복사본이 모두 지정된 영역에서 활성화될 때까지 다음 노드를 내리지 마세요.

</aside>

| 결정 | 남길 근거 |
| --- | --- |
| 주문 한 건 복구 | 삭제 의도, 원래 금액, 원장에 남은 후속 주문 |
| 복원 index로 전환 | 주문과 결제 대조 결과, 첫 거래 성공까지 걸린 시간 |
| 다음 노드 재시작 | 원래 할당 설정, 활성 복사본 수와 영역별 위치 |
