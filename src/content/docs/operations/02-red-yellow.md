---
title: "Elasticsearch가 RED나 YELLOW일 때 미할당 shard를 진단하는 법"
description: "primary shard와 replica 중 무엇이 비었는지 확인하고, 읽기와 쓰기에 미치는 영향과 다음 노드 정비를 미룰 조건을 판단합니다."
related:
  - operations/04-disk-full
  - operations/08-recoverability
  - operations/07-unstable-cluster
sidebar:
  label: 02. RED와 YELLOW
  order: 2
tags: [incidents, storage]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

클러스터가 노란색인데 검색은 됩니다. 다음 노드를 정비해도 될까요? 먼저 어느 index에서 복사본이 빠졌는지, 정비할 노드를 멈춰도 읽을 수 있는 복사본이 남는지 확인하세요.

:::note[기준]
자체 관리형 Elasticsearch 9.x를 기준으로 2026년 12월 28일에 공식 문서와 기존 로컬 9.6.0 Basic 쓰기 기록을 대조했습니다. [조회 명령 모음](https://github.com/Munsik/engineering-notes/blob/789e830295f922699e0b88c979d1d49175657193/labs/operations/red-yellow.console)은 Kibana Dev Tools용입니다. [Elastic Cloud Hosted](https://www.elastic.co/docs/deploy-manage/stack-settings)는 일부 설정을 제한합니다. 아래의 노드 재시작은 별도 로컬 시험입니다.
:::

[핵심 판단](#key-takeaway)

## RED와 YELLOW

| 상태 | 뜻 | 영향 |
| --- | --- | --- |
| YELLOW | primary shard는 모두 할당됐지만 일부 replica는 미할당 | 조회가 돼도 쓰기 조건에 따라 요청이 실패할 수 있습니다. 남은 복사본이 하나라면 그 노드를 멈출 때 조회도 중단될 수 있습니다. |
| RED | 하나 이상의 primary shard가 미할당 | 해당 shard로 가는 쓰기는 실패할 수 있고 검색은 실패하거나 일부 결과만 반환할 수 있습니다. |

[클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)를 본 뒤 [해당 index의 shard 상태](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)를 확인하세요.

### 같은 YELLOW에서 쓰기 결과가 달라진 이유

매회 새 노드 한 대에서 primary shard 하나와 replica 하나를 요청했습니다. 활성 shard 복사본은 primary shard 하나뿐이었습니다. 같은 ID와 본문으로 합성 문서 한 건을 두 번 쓰면서 [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)의 `wait_for_active_shards`만 `all`에서 `1`로 바꿨습니다. 두 회차 모두 제한 시간은 2초였고 요청 순서도 같았습니다.

| 쓰기 전 기다릴 복사본 | 두 회차의 HTTP 상태 | 각 요청 직후 문서 수 |
| --- | --- | --- |
| 전체(`all`) | 503 / 503 | 0 / 0 |
| 하나(`1`, 이 index의 기본값) | 201 / 201 | 1 / 1 |

두 회차 모두 `all`은 활성 복사본 두 개가 필요한데 하나뿐이어서 `unavailable_shards_exception`으로 실패했습니다. `1`로 쓴 뒤에는 `_shards`에 전체 2, 성공 1, 실패 0이 기록됐습니다. **실패가 0이어도 문서는 primary shard에만 저장됐습니다.**

이 옵션은 쓰기를 시작하기 전에 필요한 활성 복사본 수를 정합니다. 조건을 통과한 뒤에도 복제는 실패할 수 있습니다. 운영에서는 요청에 지정한 값과 index의 `index.write.wait_for_active_shards`를 대조하고 응답에서 성공한 복사본 수를 확인하세요. 2초는 요청에 설정한 제한 시간입니다. 처리 시간을 비교하지 않았습니다.

두 회차 모두 index 상태가 YELLOW인 직후 [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)의 `shards_availability`는 GREEN이었고 replica를 생성 중이라는 설명이 있었습니다. 순차 조회라 차이가 얼마나 지속됐는지는 알 수 없습니다. 정비 전에는 실제 활성 복사본의 수와 위치를 확인하세요. [두 회차 기록](https://github.com/Munsik/engineering-notes/tree/789e830295f922699e0b88c979d1d49175657193/labs/operations/yellow-write)에는 기동 확인 뒤 회차마다 요청과 응답 19쌍이 있습니다.

### 같은 노드가 내려갔는데 색이 다른 이유

별도 로컬 9.6.0 클러스터에 마스터 노드 하나와 데이터 노드 A, B를 띄웠습니다. 두 index 모두 primary shard 하나에 문서 800건씩 넣었습니다. 한쪽에는 replica 하나를 뒀고, 다른 쪽은 replica 없이 B에 고정했습니다. replica 수와 배치 조건이 함께 달랐습니다.

같은 클러스터에서 두 번에 걸쳐 새 할당을 `primaries`로 제한하고 B를 정상 종료한 뒤 다시 기동했습니다. 매번 B가 돌아온 다음에 제한을 해제했습니다.

| B가 내려간 동안 | 상태와 활성 복사본 | `_count` 응답 |
| --- | --- | --- |
| replica 1개 요청 | YELLOW, primary shard 1개만 활성 | 200, 800건 |
| replica 없음, B에 고정 | RED, 활성 복사본 0개 | 503, 조회 실패 |

두 차례 모두 [index별 상태](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)를 보면 **미할당 shard는 양쪽에 하나씩**이었습니다. primary shard가 활성인 쪽만 `_count` 결과가 800건이었습니다. 다른 쪽의 503을 0건으로 집계하면 안 됩니다.

B가 다시 합류한 뒤 두 index 모두 `_count` 결과가 800건이었지만, replica를 요청한 쪽은 여전히 YELLOW였고 활성 복사본도 하나였습니다. 할당 제한을 해제한 뒤에야 활성 복사본이 두 개로 돌아왔습니다. B는 기존 디스크로 복귀했습니다. 디스크를 영구히 잃은 경우의 복구는 시험하지 않았습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

[핵심 판단](#key-takeaway)

검색이 200을 반환해도 전체 건수인지 확인해야 합니다. [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 shard 실패 시 부분 결과를 돌려줄 수 있습니다. 전수 대조에서는 `allow_partial_search_results=false`와 `track_total_hits: true`를 사용하고, `timed_out`, `_shards.failed`, `hits.total.relation`을 확인하세요. 실패한 조회는 누락 건수 계산에서 제외하고 복구 후 같은 조건으로 다시 실행하세요.

## 읽는 순서

[9.6.0 단일 노드에서 진행한 별도 시험](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness)에서는 미할당 shard를 하나씩 만들었습니다. 두 회차 모두 replica가 빠졌을 때는 검색이 200으로 끝났고 실패한 shard는 없었습니다. 새 빈 index의 primary shard가 빠졌을 때는 부분 결과를 허용하면 200과 `_shards.failed: 1`이 함께 왔고 금지하면 503이 왔습니다.

부분 결과를 허용한 두 검색 모두 `size: 0`이어서 문서 목록이 비어 있었습니다. `hits.total.value`는 모두 1이고 `relation`도 `eq`였지만 실패한 shard 수는 0과 1이었습니다. 빈 index여서 빠진 문서는 없었습니다. 실제 데이터가 있는 index에서 일부 shard 조회에 실패했다면 응답의 건수만으로 누락 여부를 판단할 수 없습니다.

```mermaid
flowchart TD
    A["health RED 또는 YELLOW"] --> B["1. GET _health_report/shards_availability<br/>가용성 지표와 설명"]
    B --> C["2. GET _cat/shards?h=index,shard,prirep,state,unassigned.reason<br/>미할당 shard 목록"]
    C --> D["3. GET _cluster/allocation/explain<br/>현재 할당을 막는 조건"]
    D --> E{"원인"}
    E -- "노드 이탈, 재시작 중" --> F["노드 복귀와 replica 할당 지연 확인"]
    E -- "디스크 watermark" --> G["04. 디스크 부족"]
    E -- "할당 규칙(tier, 속성, exclude)" --> H["규칙과 노드 속성 확인"]
    E -- "재시도 초과" --> I["원인 해결 후 reroute?retry_failed"]
    E -- "유효한 복사본 없음" --> J["노드 복구 또는 snapshot 복원"]
```

```console
GET _cluster/health?level=indices&filter_path=status,indices.*.status,indices.*.unassigned_shards
GET _health_report/shards_availability
GET _cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason&s=state
GET _cluster/allocation/explain
{
  "index": "logs-app-default",
  "shard": 0,
  "primary": false
}
```

[shard 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)에서 미할당 행의 index 이름과 shard 번호를 복사합니다. `prirep`이 `r`이면 위처럼 `primary: false`, `p`이면 `true`를 씁니다. `logs-app-default`와 번호 0은 예시이므로 실제 행의 값을 넣으세요.

`unassigned.reason`은 **미할당 상태가 된 계기**입니다. **지금 할당을 막는 조건**은 [할당 설명 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)의 노드별 결정에서 찾으세요. 앞선 단일 노드 쓰기 시험에서 두 회차 모두 shard 목록의 사유는 `REPLICA_ADDED`였습니다. 할당 설명에서는 유일한 노드가 이미 primary shard를 가지고 있어 `same_shard`가 `NO`였습니다.

대상을 지정하지 않으면 미할당 shard 하나를 설명합니다. 쓰기 시험에서 replica를 추가하기 전에는 미할당 shard가 없어 두 회차 모두 HTTP 400과 `There are no unassigned shards in this cluster`가 왔습니다. 다른 400 응답에도 이 해석을 적용하지 마세요. [진단 예시](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)처럼 대상 shard를 지정하면 다른 shard의 원인을 혼동할 위험이 줄어듭니다.

## 원인별 조치

[노드별 결정과 설명](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)을 함께 읽습니다. 한 노드에서 거절했다고 해서 모든 노드가 같은 이유로 거절한 것은 아닙니다. 아래 표에서 `NODE_LEFT`는 과거에 일어난 사건이고 나머지는 할당 여부를 판단하는 규칙의 이름입니다.

| 관측 | 먼저 확인할 것 |
| --- | --- |
| `NODE_LEFT` | 노드 복귀 여부와 [replica 재할당 지연](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)을 확인합니다. `index.unassigned.node_left.delayed_timeout`의 기본값 1분은 복구 완료 기한이 아닙니다. |
| `disk_threshold` | [디스크 할당 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)의 기본 하한은 사용률 85%입니다. 실제 설정과 여유 공간 상한을 확인하세요. 하한은 새 index의 primary shard에는 적용되지 않고 replica에는 적용됩니다. [디스크 부족 대응](../04-disk-full/) |
| `filter`, `data_tier` | index의 할당 필터와 노드 속성, [선호 데이터 티어](https://www.elastic.co/docs/reference/elasticsearch/index-settings/data-tier-allocation)와 노드 역할을 대조합니다. |
| `same_shard` | 해당 노드에 이미 같은 shard의 복사본이 있는지 봅니다. `cluster.routing.allocation.same_shard.host`가 true라면 같은 호스트의 다른 노드도 확인합니다. |
| `max_retry` | `index.allocation.max_retries`의 기본값은 연속 5회입니다. 실패 원인을 고친 뒤 [재시도](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)가 필요하면 `POST _cluster/reroute?retry_failed=true`로 실패한 shard에 한 차례 더 할당을 시도합니다. |
| `shards_limit` | [노드당 shard 한도](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node)를 index와 클러스터 양쪽에서 확인합니다. |
| `throttling` | 동시 복구 제한에 걸렸다면 [진행 중인 복구](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery)를 여러 번 조회해 실제로 진전이 있는지 확인합니다. |

[rolling restart](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures) 후에도 replica가 돌아오지 않으면 [현재 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 `cluster.routing.allocation.enable`을 확인합니다. `primaries`는 새 할당을 primary shard로 제한하며 `none`은 새 할당을 막습니다. 재시작한 노드에 남은 primary shard의 할당 ID가 클러스터 상태에 기록된 해당 shard의 활성 할당 ID 중 하나와 일치하면 로컬에서 복구할 수 있습니다. 작업 전 값을 복원하세요. [설정에 `null`을 넣으면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings) 해당 단계의 재정의를 지웁니다. 기존에 별도 값이 있었다면 그 값을 복원해야 합니다.

<span id="남은-복사본이-없을-때"></span>

<span id="유효한-사본을-찾을-수-없을-때"></span>

## 유효한 복사본을 찾을 수 없을 때

`no_valid_shard_copy`가 보이면 먼저 정상 복사본을 보유한 노드가 돌아올 수 있는지 확인합니다. 데이터 디렉터리가 남아 있어도 재합류 뒤 실제 할당과 문서 조회를 확인할 때까지 복구가 끝났다고 판단하지 마세요.

노드 복구가 어렵다면 [스냅샷에서 복원](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)할 수 있는 index와 원본에서 다시 수집할 수 있는 범위를 확인합니다. [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 시작과 종료 사이에 shard별로 서로 다른 시점을 담을 수 있습니다. 종료 시각만 보고 누락 범위를 정하지 말고 원본의 문서 ID와 대조하세요.

[강제 할당](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)은 데이터 손실을 승인해야 하는 최후의 수단입니다. `allocate_stale_primary`는 오래된 복사본에 없는 변경을 잃을 수 있고, `allocate_empty_primary`는 해당 shard의 기존 데이터를 전부 잃습니다. 두 명령 모두 `accept_data_loss: true`가 필요하며 나중에 정상 복사본이 돌아와도 삭제되거나 덮어써질 수 있습니다.

## 판단 기준

단일 노드 쓰기 시험에서 replica 설정을 1에서 0으로 낮추자 두 회차 모두 YELLOW에서 GREEN으로 바뀌었습니다. 활성 복사본은 여전히 하나였고 문서 수도 한 건이었습니다. [이전 로컬 9.6.0 시험 두 회차](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)에서도 변경 전후 같은 한 건을 검색했습니다. 정비 대상 노드에 유일한 복사본이 있다면 상태가 녹색이어도 그 노드를 멈출 때 읽기가 중단될 수 있습니다.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**replica만 미할당이면 primary shard로 읽을 수 있습니다. 그래도 다음 노드 정비는 일단 미루세요.**

먼저 `_cat/shards`에서 미할당 행의 `prirep`을 확인하세요. `r`은 replica, `p`는 primary shard입니다. primary shard가 빠지면 검색이 실패하거나 일부 결과만 돌아올 수 있습니다.

할당 설명에서 찾은 제약을 해소하고 필요한 복사본이 다시 활성화됐는지 확인하세요. 정비할 노드를 멈춰도 각 shard에 읽을 수 있는 복사본이 남고 쓰기 조건도 충족돼야 합니다. 마스터 후보 노드라면 [현재 투표 구성의 과반](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums)도 유지해야 합니다. 이 조건을 확인하고 클러스터가 안정된 뒤에만 정비를 진행하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| RED, 원인 모름 | 재시작하기 전에 health report와 allocation explain 결과를 저장 |
| 노드 재시작 중 YELLOW | 노드 복귀와 활성 복사본 수를 확인하고 미할당이 남으면 할당 설명 조회 |
| 작업 뒤 YELLOW가 안 풀림 | `cluster.routing.allocation.enable` 확인 |
| replica가 없는 index가 RED | 노드 복귀 가능성과 복원할 스냅샷, 다시 수집할 범위 확인 |

## 참고 문서

- [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)
- [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)
- [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)
- [Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)
