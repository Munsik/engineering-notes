---
title: "Elasticsearch가 RED나 YELLOW일 때 미할당 샤드를 진단하는 법"
description: "기본 샤드와 복제본 중 무엇이 비었는지 확인하고, 읽기와 쓰기에 미치는 영향과 다음 노드 정비를 미룰 조건을 판단합니다."
related:
  - operations/04-disk-full
  - operations/08-recoverability
  - operations/07-unstable-cluster
sidebar:
  label: 02. RED와 YELLOW
  order: 2
---

클러스터가 노란색인데 검색은 됩니다. 다음 노드를 정비해도 될까요? 먼저 어느 인덱스에서 사본이 빠졌는지, 정비할 노드를 멈춰도 읽을 수 있는 사본이 남는지 확인하세요.

:::note[기준]
자체 관리형 Elasticsearch 9.x를 기준으로 2026년 12월 20일에 공식 문서와 로컬 9.6.0 Basic 결과를 대조했습니다. [조회 명령 모음](https://github.com/Munsik/engineering-notes/blob/789e830295f922699e0b88c979d1d49175657193/labs/operations/red-yellow.console)은 Kibana Dev Tools용입니다. [Elastic Cloud Hosted](https://www.elastic.co/docs/deploy-manage/stack-settings)는 일부 설정을 제한합니다. 아래 노드 재시작은 로컬 실험입니다.
:::

[핵심 판단](#key-takeaway)

## RED와 YELLOW

| 상태 | 뜻 | 영향 |
| --- | --- | --- |
| YELLOW | 기본 샤드(primary)는 모두 할당됐지만 일부 복제본(replica)은 미할당 | 조회가 돼도 쓰기 조건에 따라 요청이 실패할 수 있습니다. 남은 사본이 하나라면 그 노드를 멈출 때 조회도 중단될 수 있습니다. |
| RED | 하나 이상의 기본 샤드가 미할당 | 해당 샤드로 가는 쓰기는 실패할 수 있고 검색은 실패하거나 일부 결과만 반환할 수 있습니다. |

[클러스터 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health)를 본 뒤 [해당 인덱스의 샤드 상태](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)를 확인하세요.

### 같은 YELLOW에서 쓰기 결과가 달라진 이유

기본 샤드 하나와 복제본 하나를 요청한 단일 노드에서, 같은 ID와 내용으로 문서 한 건을 두 번 쓰려고 했습니다. [색인 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)의 `wait_for_active_shards`만 바꿨습니다. 제한 시간은 2초였습니다.

| 쓰기 전 기다릴 사본 | 두 회차의 HTTP 상태 | 각 요청 직후 문서 수 |
| --- | --- | --- |
| 전체(`all`) | 503 / 503 | 0 / 0 |
| 하나(`1`, 이 인덱스의 기본값) | 201 / 201 | 1 / 1 |

두 회차 모두 성공 응답의 `_shards`는 전체 2, 성공 1, 실패 0이었습니다. **실패가 0이어도 복제본까지 저장됐다는 뜻은 아닙니다.** 이 옵션은 쓰기를 시작할 때 필요한 활성 사본 수를 정합니다. 운영에서는 애플리케이션의 요청값과 인덱스의 `index.write.wait_for_active_shards`를 함께 확인하세요.

두 번 모두 인덱스가 YELLOW인 직후 [상태 보고서](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)의 `shards_availability`는 복제본을 생성 중이라고 설명하면서 GREEN을 표시했습니다. 연달아 조회한 값이라 이 차이가 얼마나 지속되는지는 알 수 없습니다. 정비 전에는 실제 활성 사본 수와 위치를 확인하세요. [격리한 두 노드에서 각각 확인한 요청과 응답](https://github.com/Munsik/engineering-notes/tree/789e830295f922699e0b88c979d1d49175657193/labs/operations/yellow-write)

### 같은 노드가 내려갔는데 색이 다른 이유

로컬 9.6.0에서 마스터 노드 하나와 데이터 노드 A, B를 띄웠습니다. 인덱스 두 개에 기본 샤드를 하나씩 두고 각각 800건을 넣었습니다. 한쪽은 복제본 하나를 두고 다른 쪽은 복제본 없이 B에 고정했습니다. 같은 클러스터에서 매회 할당을 `primaries`로 제한하고 B를 정상 종료한 뒤 다시 기동했습니다. B가 돌아온 뒤 제한을 해제하는 절차까지 두 번 반복했습니다. 복제본 수와 노드 고정 조건이 함께 달랐습니다.

| B가 내려간 동안 | 활성 기본 샤드 / 전체 활성 사본 | 미할당 | 상태 | `_count` |
| --- | ---: | ---: | --- | --- |
| 복제본 1개 | 1 / 1 | 1 | yellow | 200, 800건 |
| 복제본 0개, B에 고정 | 0 / 0 | 1 | red | 503, 조회 실패 |

두 회차의 상태와 건수가 같았습니다. **미할당 수가 둘 다 1**이어도 결과가 다릅니다. [인덱스별 상태](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)에서 활성 기본 샤드부터 확인하세요. 503은 0건으로 집계하면 안 됩니다. 재합류와 할당 복원 뒤에는 모두 800건이었습니다. 같은 디스크로 돌아온 경우라 영구 유실을 검증하지는 못했습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

검색이 200을 반환해도 전체 건수인지 확인해야 합니다. [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 샤드 실패 시 부분 결과를 돌려줄 수 있습니다. 전수 대조에서는 `allow_partial_search_results=false`와 `track_total_hits: true`를 사용하고, `timed_out`, `_shards.failed`, `hits.total.relation`을 확인하세요. 실패한 조회는 누락 건수 계산에서 제외하고 복구 후 같은 조건으로 다시 실행하세요.

## 읽는 순서

[9.6.0 단일 노드에서 두 차례](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) 미할당 샤드를 하나씩 만들었습니다. 복제본일 때는 검색이 200으로 끝났고 실패한 샤드는 없었습니다. 새 빈 인덱스의 기본 샤드일 때는 부분 결과를 허용하면 200과 `_shards.failed: 1`이 함께 왔고, 금지하면 503이 왔습니다. 두 검색 모두 `size: 0`으로 실행해 문서 목록은 비어 있었습니다. 200 응답에서 `hits.total.value`는 둘 다 1이고 `relation`도 `eq`였지만, 실패한 샤드 수는 각각 0과 1이었습니다. 이 실험에서는 누락된 문서가 없었어도 조회하지 못한 샤드가 있었습니다.

```mermaid
flowchart TD
    A["health RED 또는 YELLOW"] --> B["1. GET _health_report/shards_availability<br/>가용성 지표와 설명"]
    B --> C["2. GET _cat/shards?h=index,shard,prirep,state,unassigned.reason<br/>미할당 샤드 목록"]
    C --> D["3. GET _cluster/allocation/explain<br/>현재 할당을 막는 조건"]
    D --> E{"원인"}
    E -- "노드 이탈, 재시작 중" --> F["노드 복귀와 복제본 할당 지연 확인"]
    E -- "디스크 watermark" --> G["04. 디스크 부족"]
    E -- "할당 규칙(tier, 속성, exclude)" --> H["규칙과 노드 속성 확인"]
    E -- "재시도 초과" --> I["원인 해결 후 reroute?retry_failed"]
    E -- "유효한 사본 없음" --> J["노드 복구 또는 snapshot 복원"]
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

[샤드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)에서 미할당 행의 인덱스 이름과 샤드 번호를 복사합니다. `prirep`이 `r`이면 위처럼 `primary: false`, `p`이면 `true`를 씁니다. `logs-app-default`와 번호 0은 예시이므로 실제 행의 값을 넣으세요.

`unassigned.reason`은 **왜 미할당 상태가 됐는지**를 보여 줍니다. **지금 왜 할당할 수 없는지**는 [할당 설명 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain)의 노드별 결정을 읽어야 합니다. 두 회차 모두 복제본이 추가됐다는 `REPLICA_ADDED`가 기록됐고, 유일한 노드에 이미 기본 샤드가 있어 `same_shard`가 `NO`였습니다.

대상을 지정하지 않으면 미할당 샤드 하나를 설명합니다. 두 실험에서 미할당 샤드가 없을 때는 HTTP 400과 함께 `There are no unassigned shards in this cluster`가 왔습니다. 다른 400 응답에도 이 해석을 적용하지 마세요. [진단 예시](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)처럼 대상 샤드를 지정하면 다른 샤드의 원인을 혼동할 위험이 줄어듭니다.

## 원인별 조치

[노드별 결정과 설명](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)을 함께 읽습니다. 한 노드에서 거절했다고 해서 모든 노드가 같은 이유로 거절한 것은 아닙니다.

| 관측 | 먼저 확인할 것 |
| --- | --- |
| `NODE_LEFT` | 노드 복귀 여부와 [복제본 재할당 지연](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)을 확인합니다. `index.unassigned.node_left.delayed_timeout`의 기본값 1분은 복구 완료 기한이 아닙니다. |
| `disk_threshold` | [디스크 할당 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)의 기본 하한은 사용률 85%입니다. 실제 설정과 여유 공간 상한을 확인하세요. 하한은 새 인덱스의 기본 샤드에는 적용되지 않고 복제본에는 적용됩니다. [디스크 부족 대응](../04-disk-full/) |
| `filter`, `data_tier` | 인덱스의 할당 필터와 노드 속성, [선호 데이터 티어](https://www.elastic.co/docs/reference/elasticsearch/index-settings/data-tier-allocation)와 노드 역할을 대조합니다. |
| `same_shard` | 해당 노드에 이미 같은 샤드의 사본이 있습니다. 다른 노드가 할당 조건에 맞는지 확인합니다. |
| `max_retry` | `index.allocation.max_retries`의 기본값은 연속 5회입니다. 실패 원인을 고친 뒤 [재시도](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)가 필요하면 `POST _cluster/reroute?retry_failed=true`로 실패한 샤드에 한 차례 더 할당을 시도합니다. |
| `shards_limit` | [노드당 샤드 한도](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node)를 인덱스와 클러스터 양쪽에서 확인합니다. |
| `throttling` | 동시 복구 제한에 걸렸다면 [진행 중인 복구](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery)를 여러 번 조회해 실제로 진전이 있는지 확인합니다. |

[순차 재시작](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures) 후에도 복제본이 돌아오지 않으면 [현재 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 `cluster.routing.allocation.enable`을 확인합니다. `primaries`는 새 할당을 기본 샤드로 제한하며 `none`은 새 할당을 막습니다. 재시작한 노드에서 로컬 기본 샤드를 복구할 때는 예외가 있습니다. 작업 전 값을 복원하세요. [설정에 `null`을 넣으면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings) 해당 단계의 재정의를 지웁니다. 기존에 별도 값이 있었다면 그 값을 복원해야 합니다.

<span id="남은-복사본이-없을-때"></span>

## 유효한 사본을 찾을 수 없을 때

`no_valid_shard_copy`가 보이면 먼저 정상 사본을 보유한 노드가 돌아올 수 있는지 확인합니다. 데이터 디렉터리가 남아 있어도 재합류 뒤 실제 할당과 문서 조회를 확인할 때까지 복구가 끝났다고 판단하지 마세요.

노드 복구가 어렵다면 [스냅샷에서 복원](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)할 수 있는 인덱스와 원본에서 다시 수집할 수 있는 범위를 확인합니다. [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 시작과 종료 사이에 샤드별로 서로 다른 시점을 담을 수 있습니다. 종료 시각만 보고 누락 범위를 정하지 말고 원본의 문서 ID와 대조하세요.

[강제 할당](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)은 데이터 손실을 승인해야 하는 최후의 수단입니다. `allocate_stale_primary`는 오래된 사본에 없는 변경을 잃을 수 있고, `allocate_empty_primary`는 해당 샤드의 기존 데이터를 전부 잃습니다. 두 명령 모두 `accept_data_loss: true`가 필요하며 나중에 정상 사본이 돌아와도 삭제되거나 덮어써질 수 있습니다.

## 판단 기준

단일 노드에서 replica 1개를 요청하자 상태가 노란색이어도 문서를 읽었습니다. replica 설정을 0으로 줄이면 녹색이 됐지만 사본은 늘지 않았습니다. 색상만으로 정비 중 가용성을 보장할 수 없습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**미할당 건수만으로는 조회 영향을 알 수 없습니다. 먼저 shard의 종류를 확인하세요.**

`_cat/shards`의 `prirep` 값이 `p`인 미할당 행은 해당 데이터의 조회 실패로 이어질 수 있습니다. `r`만 미할당이면 primary로 조회할 수 있지만 다음 장애에 취약합니다. 추가 정비는 allocation explain에 표시된 제약이 해소되고 shard가 다시 할당될 때까지 미루세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| RED, 원인 모름 | 재시작하기 전에 health report와 allocation explain 결과를 저장 |
| 노드 재시작 중 YELLOW | 노드 복귀와 활성 사본 수를 확인하고 미할당이 남으면 할당 설명 조회 |
| 작업 뒤 YELLOW가 안 풀림 | `cluster.routing.allocation.enable` 확인 |
| replica 0 index가 RED | 노드 복구 가능성, 스냅샷과 재수집할 범위 확인 |

## 참고 문서

- [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)
- [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)
- [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)
- [Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)
