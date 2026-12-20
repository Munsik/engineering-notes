---
title: "Elasticsearch RED·YELLOW 상태와 unassigned shard 진단"
description: "RED는 할당되지 않은 primary가 있고 YELLOW는 primary가 모두 할당됐지만 일부 replica가 비어 있는 상태입니다. allocation explain으로 할당을 막는 조건을 확인합니다."
related:
  - operations/04-disk-full
  - operations/08-recoverability
  - operations/07-unstable-cluster
sidebar:
  label: 02. RED와 YELLOW
  order: 2
---

클러스터가 노란색인데 검색은 됩니다. 다음 노드를 정비해도 될까요? 할당되지 않은 shard가 어느 index에 속하는지, 읽을 수 있는 사본이 어디에 남는지 확인해야 합니다.

:::note[기준]
- Elasticsearch 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 명령 모음은 [`labs/operations/red-yellow.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/red-yellow.console)에 있고, 2026년 11월 30일 Elastic Cloud Hosted 9.5.5 lab에서 실행해 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## RED와 YELLOW

| 상태 | 뜻 | 영향 |
| --- | --- | --- |
| YELLOW | 모든 primary는 할당됐고, 일부 replica가 할당되지 않음 | 검색과 쓰기는 됨. 노드 하나를 더 잃으면 데이터를 잃을 수 있음 |
| RED | 일부 primary가 할당되지 않음 | 그 shard의 데이터는 검색되지 않고, 그 shard로 가는 쓰기는 실패 |

근거: [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status).

### 같은 노드가 내려갔는데 색이 다른 이유

로컬 9.6.0에서 master 1개와 data 노드 A, B를 띄웠습니다. index마다 primary 1개에 800건씩 넣고 한쪽만 replica 1개를 뒀습니다. replica가 없는 쪽은 B에 고정했습니다. B를 정상 종료하고 다시 띄우는 시험을 두 번 했습니다.

| B가 내려간 동안 | 활성 primary / 전체 활성 사본 | 미할당 | 상태 | `_count` |
| --- | ---: | ---: | --- | --- |
| replica 1 | 1 / 1 | 1 | yellow | 200, 800건 |
| replica 0, B에 고정 | 0 / 0 | 1 | red | 503, 조회 실패 |

두 회차의 상태와 건수가 같았습니다. **미할당 수가 둘 다 1**이어도 결과가 다릅니다. [index별 health](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)에서 활성 primary부터 확인하세요. 503은 0건으로 집계하면 안 됩니다. 재합류와 할당 복원 뒤에는 모두 800건이었습니다. 같은 디스크로 돌아온 경우라 영구 유실을 검증하지는 못했습니다. [원본 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

검색이 200을 반환해도 전체 건수인지 확인해야 합니다. [검색 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)는 shard 실패 시 부분 결과를 돌려줄 수 있습니다. 전수 대조에서는 `allow_partial_search_results=false`와 `track_total_hits: true`를 사용하고, `timed_out`, `_shards.failed`, `hits.total.relation`을 확인하세요. 실패한 조회는 누락 건수 계산에서 제외하고 복구 후 같은 조건으로 다시 실행하세요.

## 읽는 순서

[9.6.0 단일 노드에서 두 차례](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) 미할당 샤드를 하나씩 만들었습니다. 복제본일 때는 검색이 200으로 끝났고 실패한 샤드는 없었습니다. 새 빈 인덱스의 기본 샤드일 때는 부분 결과를 허용하면 200과 `_shards.failed: 1`이 함께 왔고, 금지하면 503이 왔습니다. 두 성공 응답 모두 한 건을 반환했습니다. 이 실험에서는 누락된 문서가 없었어도 조회하지 못한 샤드가 있었습니다.

```mermaid
flowchart TD
    A["health RED 또는 YELLOW"] --> B["1. GET _health_report/shards_availability<br/>어떤 index가, 왜"]
    B --> C["2. GET _cat/shards?h=index,shard,prirep,state,unassigned.reason<br/>할당되지 않은 shard 목록"]
    C --> D["3. GET _cluster/allocation/explain<br/>그 shard를 어디에도 둘 수 없는 이유"]
    D --> E{"원인"}
    E -- "노드 이탈, 재시작 중" --> F["기다림(delayed_timeout 기본 1분)<br/>노드 복귀 확인"]
    E -- "디스크 watermark" --> G["04. 디스크 부족"]
    E -- "할당 규칙(tier, 속성, exclude)" --> H["규칙과 노드 속성 확인"]
    E -- "재시도 초과" --> I["원인 해결 후 reroute?retry_failed"]
    E -- "복사본 없음" --> J["노드 복구 또는 snapshot 복원"]
```

```console
GET _health_report/shards_availability
GET _cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason&s=state
GET _cluster/allocation/explain
{
  "index": "logs-app-default",
  "shard": 0,
  "primary": true
}
```

[샤드 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards)에서 미할당 행의 `index`, `shard`, `prirep`을 먼저 읽으세요. 위 예시처럼 primary를 조사할 때는 `primary: true`, replica를 조사할 때는 `false`를 씁니다.

allocation explain을 index 없이 부르면 할당되지 않은 shard 하나를 골라 설명합니다. 할당되지 않은 shard가 없으면 `There are no unassigned shards in this cluster`와 함께 400이 돌아옵니다. 이 응답은 미할당 shard가 없다는 뜻입니다. 클러스터의 다른 문제까지 배제할 수는 없습니다. 할당된 shard의 위치가 궁금하면 위처럼 body에 shard를 지정합니다. 출력이 길면 노드별 결정만 봅니다([Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)).

```console
GET _cluster/allocation/explain?filter_path=index,shard,primary,current_state,unassigned_info,can_allocate,allocate_explanation,node_allocation_decisions.node_name,node_allocation_decisions.deciders.*
```

## 원인별 조치

| allocation explain에 보이는 것 | 원인 | 조치 |
| --- | --- | --- |
| `NODE_LEFT`, 노드가 목록에 없음 | 노드가 빠짐 | 노드를 살림. 재시작 중이면 `index.unassigned.node_left.delayed_timeout`(기본 1분) 동안 replica 재할당을 미룸 |
| `disk_threshold` decider | 디스크 low watermark(85%) 초과 노드에는 할당하지 않음 | [04](../04-disk-full/) |
| `filter` decider, `data_tier` | tier 선호나 노드 속성 조건에 맞는 노드가 없음 | index의 `_tier_preference`, `index.routing.allocation.*`와 노드 속성 비교 |
| `same_shard` | primary와 replica를 같은 노드에 둘 수 없음 | replica 수가 노드 수 이상. replica를 줄이거나 노드 추가 |
| `max_retry` | 할당이 5번 실패해 재시도를 멈춤 | 원인을 고친 뒤 `POST _cluster/reroute?retry_failed=true` |
| `shards_limit` | `total_shards_per_node` 한도 | 한도 조정 또는 노드 추가 |
| `cluster.routing.allocation.enable`가 `none`이나 `primaries` | 작업 중 할당을 끄고 되돌리지 않음 | `null`로 되돌림 |
| `throttling` | 동시 recovery 수 제한으로 순서를 기다리는 중 | 문제 아님. `GET _cat/recovery?active_only=true`로 진행 확인 |

`max_retry`의 기준인 `index.allocation.max_retries` 기본값 5와 `node_left.delayed_timeout` 기본값 1분은 로컬 9.5.5에서도 확인했습니다. 근거: [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards), [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples), [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures).

rolling restart 뒤에 `cluster.routing.allocation.enable`을 되돌리지 않아 YELLOW가 계속되는 경우가 흔합니다. 작업 뒤에는 항상 `GET _cluster/settings`로 확인합니다.

## 남은 복사본이 없을 때

primary를 가진 노드를 잃고 replica도 없으면 선택지는 아래 순서입니다(공식 문서 기준).

1. **노드를 복구한다.** 데이터 디렉터리가 남아 있으면 노드가 돌아오는 순간 shard가 다시 할당됩니다. 가장 먼저 시도합니다.
2. **snapshot에서 그 index를 복원한다.** 마지막 snapshot 이후에 들어온 데이터는 잃습니다([Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)).
3. **빈 primary를 할당한다(`allocate_empty_primary`).** 그 shard의 데이터를 모두 버리는 조치입니다. 다시 수집할 수 있는 데이터일 때만 씁니다.

`allocate_stale_primary`는 오래된 복사본을 primary로 올려 그 뒤의 변경을 잃습니다. 두 명령 모두 `accept_data_loss: true`를 요구할 만큼 위험합니다([Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)). 노드를 복구할 가능성이 남아 있으면 쓰지 않습니다.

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
| 노드 재시작 중 YELLOW | 1분 기다리고, 노드 복귀 뒤에도 계속되면 allocation explain |
| 작업 뒤 YELLOW가 안 풀림 | `cluster.routing.allocation.enable` 확인 |
| replica 0 index가 RED | 노드 복구 → snapshot 복원 → 재수집 순서 |

## 참고 문서

- [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)
- [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)
- [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)
- [Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)
