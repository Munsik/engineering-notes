---
title: "Elasticsearch shard 수와 크기, bulk 요청량 산정하기"
description: "예상 데이터 양과 목표 shard 크기로 primary 수를 잡고 실제 문서로 bulk 크기를 늘리며 처리량을 잽니다. 쓰기가 특정 shard에 몰리는지도 확인합니다."
related:
  - data/01-segments
  - ingest/07-collector-sizing
  - operations/05-slow-cluster
sidebar:
  label: 04. Shard와 bulk
  order: 4
tags: [performance, ingest]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

bulk 요청을 키우자 한 노드에서만 쓰기 대기열이 길어졌습니다. 요청 크기를 다시 바꾸기 전에 같은 시간 동안 각 노드의 primary shard가 몇 건씩 처리했는지 비교하세요. 문서가 한 shard에 몰렸는지, 쓰기가 많은 shard 여러 개가 한 노드에 모였는지에 따라 다음 조치가 달라집니다.

:::note[기준]
- 자체 관리형 Elasticsearch 9.5.5와 9.6.0, Elastic Cloud Hosted(ECH) 9.6.0에서 얻은 결과입니다. 2026년 12월 25일에 shard 배치, bulk 크기, tenant별 접근 제어 관련 문서를 다시 확인했습니다.
- Elastic Cloud Serverless는 Elastic이 sharding을 직접 관리하고 자동으로 조정합니다. custom routing과 ILM은 지원하지 않으며, data stream의 수명 주기는 data stream lifecycle로 관리합니다([Differences from other Elasticsearch offerings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)). 이 글의 shard 수 결정은 Serverless에는 해당하지 않습니다.
- [기존 실험](https://github.com/Munsik/engineering-notes/tree/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk)은 단일 노드 9.5.5(vCPU 1개, JVM heap 1GB)에서 진행했습니다. 분산 성능은 2026년 12월 20일 Elastic Cloud Hosted 9.6.0의 hot 노드 3대에서 별도로 측정했습니다.
:::

[핵심 판단](#key-takeaway)

## Shard가 비용이 되는 지점

쓰기 요청이 한 노드에 몰려 다른 노드가 놀고 있다면 primary를 늘려 그 노드의 CPU와 디스크도 쓸 수 있습니다. 새 primary가 실제로 다른 노드에 배치되고, 문서가 여러 primary로 나뉘며, 동시에 충분한 요청이 들어와야 이 여력이 처리량 증가로 이어집니다. 한 노드 안에서 primary 수만 바꾸는 실험으로는 이 효과를 알 수 없습니다([shard 배치](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards), [병렬 색인](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).

shard 하나는 Lucene index 하나입니다([01](../01-segments/#shard는-lucene-index다)). shard마다 segment, mapping, 통계가 따로 있어서, 같은 데이터라도 shard가 많으면 관리 비용이 늘어납니다.

| 비용 | 내용 | 근거 |
| --- | --- | --- |
| 검색 | 검색은 shard마다 thread 하나로 실행됩니다. shard가 많으면 search thread pool을 빨리 소모합니다 | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| heap | index, shard, segment, 매핑된 필드마다 heap을 씁니다. segment마다 필드 이름 복사본도 들고 있습니다 | 같은 문서 |
| master | master-eligible 노드는 heap 1GB당 index 3,000개 미만으로 관리하라고 권합니다 | 같은 문서 |
| 클러스터 한도 | `cluster.max_shards_per_node` 기본 1,000. 한도는 이 값에 frozen이 아닌 data node 수를 곱한 값입니다. frozen은 따로 `cluster.max_shards_per_node.frozen` 기본 3,000 | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |

열린 index의 primary와 replica는 미할당 상태라도 클러스터 한도에 포함됩니다. 한도에 걸리면 새 index 생성, snapshot 복원, 닫힌 index 다시 열기가 실패할 수 있습니다. 노드별 [배치 한도](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node)는 전체 index에 `cluster.routing.allocation.total_shards_per_node`, 특정 index에 `index.routing.allocation.total_shards_per_node`를 씁니다. 배치할 노드가 부족하면 shard가 [미할당 상태](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)로 남습니다.

### 크기 기준

[Elastic의 shard 크기 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)은 첫 시험에 다음 값을 권장합니다.

- shard 하나를 10GB에서 50GB 사이로 둡니다.
- shard 하나의 문서 수를 2억 건 아래로 둡니다. Lucene의 하드 한도는 shard당 2,147,483,519건이고, 삭제 표시된 문서도 이 수에 포함됩니다.
- ILM에서는 `max_primary_shard_size: 50gb`부터 시험하세요. `max_age`도 쓴다면 작은 shard가 늘지 않도록 `min_primary_shard_size: 10gb`를 함께 검토하세요. 두 크기 조건 모두 가장 큰 primary shard를 봅니다.

실제 데이터와 운영 환경을 대표하는 장비로 처리량과 복구 시간을 측정한 뒤 목표 크기를 조정하세요.

### 기본 rollover 조건

자체 관리형과 ECH에서는 [`GET _data_stream/<name>`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-stream)의 `indices` 배열에서 마지막 항목을 보세요. 이 항목의 `index_name`과 `managed_by`가 현재 쓰기 index와 관리 방식을 알려 줍니다. `next_generation_managed_by`는 다음 index에 적용됩니다. 9.5.5 실험 당시 내장 `logs` ILM 정책을 조회한 응답은 남아 있지 않아 그 정책의 rollover 값은 적지 않았습니다.

| 현재 관리 방식 | 확인 방법 |
| --- | --- |
| Index Lifecycle Management(ILM) | [`GET <write-index>/_ilm/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)에서 hot 단계의 `phase_execution.phase_definition.actions.rollover`를 보세요. 정책을 수정한 뒤에도 [이전 단계 정의](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle)가 남아 있을 수 있습니다. |
| Data stream lifecycle | [`GET _data_stream/<name>/_lifecycle?include_defaults=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-lifecycle)로 `rollover`를 확인하세요. [문서상 기본값](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)은 문서가 한 건 이상이고, 가장 큰 primary가 50GB에 이르거나 한 primary에 2억 건이 쌓이거나 보관 기간에 따라 정한 index 나이(`max_age=auto`)에 도달하면 조건을 충족합니다. 기본값은 바뀔 수 있습니다. |
| Unmanaged | 두 방식 모두 이 index를 관리하지 않습니다. 자동 rollover를 따로 설정했는지 확인하세요. |

[ILM rollover](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-rollover)는 `max_*` 중 하나 이상과 `min_*` 전부를 만족해야 합니다. 기본적으로 빈 index는 건너뛰며, shard 하나에 2억 건이 쌓이면 별도로 지정하지 않아도 rollover 조건이 됩니다.

앞의 두 크기 조건에 `max_age: 7d`를 더하고 각 shard에 문서가 2억 건 미만이라고 가정하세요. index를 만든 지 7일이 지나도 primary 두 개가 9GB와 2GB라면 기다립니다. 10GB와 1GB라면 합계는 같아도 조건을 충족합니다. 다음 단계의 `min_age`는 rollover 시점부터 계산합니다. 삭제 기한이 있다면 유입량이 적을 때에도 최소 크기에 제때 도달하는지 확인한 뒤 [오래된 데이터를 어디에 둘지](../05-tiers-and-retention/) 결정하세요.

## Bulk와 shard의 관계

bulk 요청 하나는 coordinating 노드에서 대상 shard별로 쪼개져 각 shard의 primary로 갑니다.

```mermaid
flowchart LR
    C["클라이언트<br/>_bulk 1,000건"] --> CO["coordinating 노드<br/>문서마다 대상 shard 계산"]
    CO --> S0["shard 0<br/>약 50건"]
    CO --> S1["shard 1<br/>약 50건"]
    CO --> SD["..."]
    CO --> S19["shard 19<br/>약 50건"]
```

요청이 실제로 도달한 shard마다 쓰기 작업이 생깁니다. 그림은 문서가 고르게 분산된 예입니다. 기본 [translog 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog)에서는 primary와 할당된 replica가 translog를 디스크에 동기화한 뒤 성공을 응답합니다.

이 단일 노드 실험에서는 replica와 다른 쓰기가 없는 구간에 `indices.bulk.total_operations`의 증가분을 클라이언트 요청 수로 나눴습니다. 다른 쓰기가 섞이면 이 비율로 특정 요청의 분산 정도를 판정할 수 없습니다.

### 실측: bulk 크기 x primary shard 수

primary 1개, 5개, 20개 조건에 같은 회차의 합성 문서를 순서대로 보냈습니다. 한 클라이언트, replica 0개, `refresh_interval: 30s`, 자동 생성 ID입니다. 회차마다 생성 시드가 다릅니다. 1건씩 보낼 때는 총 5,000건, 10건씩은 30,000건, 나머지는 100,000건입니다.
표는 모든 열이 1회차 / 2회차입니다. 노드 재시작 직후의 2회차도 포함했습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk/run.py)는 각 조건의 마지막 요청 본문 길이를 1,024로 나눕니다. ASCII로 직렬화한 작업 행과 개행까지 포함한 크기입니다.

초당 적재 문서 수:

| 요청당 문서 수 | 마지막 요청(KiB) | primary 1 | primary 5 | primary 20 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8 / 0.8 | 328 / 235 | 468 / 389 | 502 / 539 |
| 10 | 7.7 / 7.7 | 3,343 / 2,244 | 2,220 / 2,297 | 1,529 / 1,682 |
| 100 | 76.4 / 75.5 | 18,446 / 11,618 | 10,831 / 12,748 | 4,650 / 5,723 |
| 1,000 | 758.1 / 756.5 | 29,600 / 24,778 | 26,225 / 25,314 | 18,430 / 20,733 |
| 5,000 | 3,787.5 / 3,784.0 | 30,731 / 27,355 | 30,301 / 28,912 | 27,032 / 27,907 |

문서 1,000건당 Elasticsearch CPU 시간(ms)입니다. 괄호는 노드의 bulk 작업 수 증가분을 클라이언트 요청 수로 나눈 값입니다.

| bulk 크기 | primary 1 | primary 5 | primary 20 |
| --- | --- | --- | --- |
| 1 | 1,904.0 (1.00) / 3,210.0 (1.00) | 1,028.0 (1.00) / 1,594.0 (1.00) | 968.0 (1.00) / 940.0 (1.00) |
| 10 | 165.3 (1.00) / 337.3 (1.00) | 207.0 (4.46) / 239.7 (4.47) | 301.3 (8.05) / 295.7 (8.03) |
| 100 | 35.7 (1.00) / 69.3 (1.00) | 55.1 (5.00) / 50.4 (5.00) | 105.7 (19.87) / 94.7 (19.88) |
| 1,000 | 25.4 (1.00) / 33.7 (1.00) | 31.3 (5.00) / 32.5 (5.00) | 40.2 (20.00) / 41.0 (20.00) |
| 5,000 | 26.6 (1.00) / 30.7 (1.00) | 29.4 (5.00) / 29.9 (5.00) | 32.4 (20.00) / 33.1 (20.00) |

모든 조건에서 `write` 풀의 거절 건수는 0이었습니다. `write_coordination`의 거절 건수는 기록하지 않았습니다. 결과 원본은 [`results/A_bulk_shards.csv`](https://github.com/Munsik/engineering-notes/blob/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk/results/A_bulk_shards.csv)에 있습니다.

- **1건씩 보낼 때와 1,000건씩 보낼 때의 처리량 차이는 36.7~105.4배였습니다.** 같은 회차와 primary 수로 비교했습니다. 총 문서 수와 실행 시간이 달라 요청당 고정 비용을 따로 계산할 수는 없습니다.
- 100건을 primary 20개로 보냈을 때 요청당 shard 작업은 평균 19.87회와 19.88회였습니다. 작업 하나에 평균 약 5건이 돌아갔지만 각 shard가 정확히 5건씩 받았다는 뜻은 아닙니다.
- **5,000건에서는 순위가 바뀌었습니다.** primary 1개를 기준으로 20개의 초당 처리량은 1회차에 12.0% 낮았고 2회차에 2.0% 높았습니다. 매번 primary 1개를 먼저 실행했으므로 재시작과 순서의 영향을 분리할 수 없습니다.
- 재시작 영향이 의심돼 primary 1개만 다시 잰 3회차는 표의 순서대로 초당 292 / 2,714 / 16,135 / 29,902 / 31,572건이었습니다. 같은 회차의 대조군이 없어 위 비교에는 사용하지 않았습니다.

### 9.6.0에서 실행 순서를 뒤집으면

2026년 12월 20일 Rancher Desktop에서 Elasticsearch 9.6.0 Basic 노드를 한 회차에 한 대씩 새로 띄웠습니다. 매번 별도 index에 예열용 3,000건을 적재한 뒤, 설정마다 같은 합성 문서 20,000건을 넣었습니다. 한 번에 1,000건을 보내면 요청은 20회입니다. 각 요청이 primary 20개에 모두 도달하면 shard 작업은 400회가 될 것으로 예상했습니다. 2회차는 아래 표의 역순입니다.

| primary 수 | 요청당 문서 | shard 작업 수(두 회차 동일) | 초당 문서 1회 | 초당 문서 2회 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1,000 | 20 | 29,174 | 45,389 |
| 20 | 1,000 | 400 | 18,958 | 20,442 |
| 20 | 5,000 | 80 | 38,551 | 24,059 |
| 1 | 5,000 | 4 | 55,197 | 23,007 |

모든 조건에서 오류 없이 20,000건이 저장됐고 primary의 bulk 작업 수는 예상과 일치했습니다. 5,000건 요청의 처리량 순위는 이번에도 바뀌었습니다. 순서별로 한 번씩만 실행해 원인을 특정할 수 없습니다. 초당 문서 수는 20,000을 각 요청의 curl 전송 시간 합계(초)로 나눈 값입니다. 요청 사이의 대기와 마지막 refresh는 제외했습니다. 9.5.5 실험과는 입력과 시간 측정 방식이 달라 버전 간 속도 비교에는 쓸 수 없습니다. [실험 코드와 회차별 관측값](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/bulk)

### ECH에서 세 노드로 쓰기를 나누면

[두 컨테이너 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/distribution)에서는 노드 두 대가 VM의 vCPU 2개와 저장장치를 공유했습니다. primary를 1개에서 2개로 늘리자 두 노드가 쓰기를 나눠 받았지만 처리량 순위는 회차마다 바뀌었습니다. 독립 서버를 추가한 효과는 이 실험으로 알 수 없습니다.

[별도 ECH 9.6.0 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech)에서는 hot 노드 3대를 유지한 채 primary 수를 바꿨습니다. 배포 중 shard에 접근하지 못한 예열은 제외하고 클러스터가 green으로 돌아온 뒤 새 index로 다시 시작했습니다.

primary 1개와 3개를 비교했습니다. 대상 index는 노드당 shard 한 개로 제한하고 replica 없이 같은 합성 문서 20,000건을 재색인했습니다. `_reindex`에서 동시 슬라이스 3개, 읽기 단위 500건으로 고정하고 양쪽을 한 번씩 예열했습니다. 두 조건을 실행하는 순서는 1→3, 3→1, 3→1, 1→3입니다.

| primary | shard별 저장 건수 | 4회 소요 시간(ms) | 회차별 초당 문서 수의 중앙값 |
| ---: | --- | --- | ---: |
| 1 | 한 대에 20,000 | 198 / 219 / 211 / 170 | 97,898 |
| 3 | 세 대에 6,685 / 6,628 / 6,687 | 202 / 183 / 185 / 197 | 104,815 |

재색인한 문서 수를 각 요청의 `took` 값(초로 환산)으로 나눴습니다. **네 쌍 모두 먼저 실행한 구성이 더 빨랐습니다.** primary 3개의 처리량 중앙값이 7.1% 높았지만, primary 1개를 먼저 시험한 두 번은 모두 같은 노드를 썼습니다. 각 실행은 0.22초도 걸리지 않았습니다. 이 차이가 노드를 추가했을 때도 나타날지는 알 수 없습니다.

별도로 `_bulk` 한 번에 5,000건을 더 보냈습니다. primary의 작업 수는 매번 1개와 3개로 나뉘었습니다. 요청 8개 중 7개가 `took: 0`으로 표시돼 이 값으로 속도를 계산하지 않았습니다. 8개 index 모두 최종 25,000건과 순번 합계 312,487,500을 확인했습니다.

### 같은 노드에서 실행 순서를 바꾼 결과

[후속 실험](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech/crossover.json)에서는 입력을 10만 건으로 늘렸습니다. 단일 primary를 노드 A, B, C에 차례로 배치하고 같은 노드에서 순서를 바꿔 한 번씩 더 비교했습니다. 매번 새 index를 사용했습니다. primary 3개는 각 노드에 하나씩 배치했습니다.

| 단일 primary 위치 | 실행 순서 | 1개 소요 시간(ms) | 3개 소요 시간(ms) |
| --- | --- | ---: | ---: |
| A | 1→3 | 942 | 912 |
| B | 3→1 | 920 | 872 |
| C | 1→3 | 889 | 904 |
| A | 3→1 | 897 | 856 |
| B | 1→3 | 812 | 947 |
| C | 3→1 | 886 | 912 |

primary 3개가 각각 33,436건, 33,183건, 33,381건을 처리했습니다. shard와 노드의 대응은 세 가지 배치가 두 번씩 쓰였습니다. 단일 primary를 A에 두면 두 번 모두 3개가 빨랐고, C에 두면 두 번 모두 1개가 빨랐습니다. B에서는 한 번씩 빨랐습니다.

여섯 쌍 중 세 쌍에서만 3개가 더 빨랐습니다. 초당 처리량 중앙값은 1개가 111,984건, 3개가 110,134건으로 첫 시험과 순위가 바뀌었습니다.

이 시험에서 확인한 것은 쓰기 분산입니다. 원본 읽기를 포함한 재색인이 매번 1초 안에 끝났고 노드별 CPU는 구간 전후의 순간값만 남았습니다. 노드 성능 차이나 병합이 원인이었는지, 한 노드가 지속적으로 몇 건까지 처리하는지는 알 수 없습니다.

운영 용량을 정할 때는 대표 문서와 요청 크기를 고정하고 동시 요청 수를 단계별로 늘리세요. 각 단계에서 같은 시간 동안 성공한 문서 수, 지연, 거절 건수, 노드별 CPU와 디스크 대기, 병합을 비교하세요. 목표 부하에서 처리량이 늘어도 지연이나 오류가 허용치를 넘으면 증설 효과 판단을 보류하세요. [핵심 판단](#key-takeaway)

### Replica와 개별 검색 지연

같은 노드에 각각 primary가 하나씩 있는 index 두 개를 골라 한쪽에 replica 두 개를 뒀습니다. 각 index에서 범위 검색과 그룹 집계 48건을 `_msearch`로 묶고 동시 실행을 4개로 제한했습니다. 요청 캐시를 끄고 예열한 뒤 네 쌍을 비교하고, 두 index의 replica 수를 맞바꿔 같은 시험을 반복했습니다.

replica가 없으면 한 노드가 384건을 모두 처리했습니다. 두 개를 두면 primary가 126건, replica 두 개가 합쳐서 258건을 처리했습니다. 48건 묶음 8회의 소요 시간 중앙값은 37ms에서 34ms로 줄었지만 **개별 검색 384건의 p95는 양쪽 모두 4ms**였습니다. index별 replica 수를 맞바꾸기 전에는 묶음 중앙값이 0개와 2개에서 각각 40ms와 34ms였고, 바꾼 뒤에는 33.5ms와 34ms였습니다. 어느 index에 복사본을 두어도 3ms가 줄어든다고 볼 수는 없습니다.

[shard마다 복사본 하나를 선택](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents)하므로 동시 요청을 나눠 받을 수 있습니다. 이미 모든 노드를 쓰고 있다면 복사본당 파일시스템 캐시가 줄어들 수 있습니다. [검색 성능 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)에 따라 같은 부하에서 묶음 처리 시간과 개별 지연 시간을 구분하세요.

### 공식 권장과 맞춰 보기

[Elastic의 색인 성능 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)에 따라 단일 노드의 shard 하나에 먼저 100건을 보내세요. 요청당 문서 수를 두 배씩 늘리다가 처리량 차이가 작아지면 두 요청 중 작은 쪽을 고르세요. 동시 요청이 많으면 메모리 부담이 커지므로 요청 하나의 크기는 수십 MB 이내로 유지하세요.

이번 시험만으로는 어느 크기부터 처리량 증가가 둔해지는지 알기 어렵습니다. 1,000건과 5,000건 사이의 여러 크기에서 처리량, 요청 지연 시간, 거절 건수를 함께 비교하세요.

다음은 자체 관리형과 ECH에서 비교할 기본값입니다. 스레드 풀 크기를 계산할 때는 [`GET _nodes/os`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info)의 `os.allocated_processors`를 사용하세요. `node.processors`를 설정하면 JVM에 보이는 `available_processors`와 다를 수 있습니다.

| 항목 | 기본값 | 근거 |
| --- | --- | --- |
| `write` thread pool 크기 | 할당된 processor 수. shard 단위 쓰기와 ingest processor를 처리 | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `write` queue 크기 | `max(10000, processor 수 x 750)`. 9.1까지는 10,000 | 같은 문서 |
| `write_coordination` thread pool | 9.1부터. bulk 요청의 coordination을 처리. 크기는 processor 수, queue 10,000. 9.0까지는 이 일도 `write` pool이 했음 | 같은 문서 |
| HTTP 요청 본문 한도 | `http.max_content_length`는 압축 전 본문 기준으로 `100mb`입니다. 한도를 넘으면 요청당 문서 수를 줄이세요. | [HTTP 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings) |
| 색인 작업의 메모리 한도 | `indexing_pressure.memory.limit` 기본값은 heap의 10%입니다. 노드에서 처리 중인 조정·primary·replica 작업의 바이트 합계가 한도에 이르면 새 조정·primary 작업을 거절합니다. 새 replica 작업은 처리 중인 replica 작업만 합산해 한도의 1.5배와 비교합니다. | [Indexing pressure](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-pressure-settings) |

HTTP 200을 받아도 [Bulk 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)의 `errors`가 `true`이면 실패한 작업이 있습니다. `items`는 요청한 작업 순서대로 돌아옵니다. 예를 들어 같은 index에 A, B, C를 `create`로 보냈는데 두 번째 항목만 [409](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create)라면 B와 같은 ID가 이미 있습니다. 기존 문서가 이번에 보낸 내용과 같은지는 알 수 없습니다. 적재 담당자는 B의 원문과 저장된 문서를 대조한 뒤 중복인지 ID 충돌인지 판단하세요.

[자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/5887aeb18e2809af14e3e919a5596d9f726f864f/labs/editorial-103/bulk-and-deletes). 일반 index에 기본 라우팅으로 A, B, C의 금액을 각각 10, 20, 30으로 보냈습니다. B에 미리 저장한 금액만 20과 90으로 바꿔 비교했습니다. 두 조건 모두 HTTP 200에 항목별 상태는 201, 409, 201이었고 문서는 세 건이었습니다. B를 읽어 보니 각각 20과 90이 남았습니다. 금액이 다르면 B의 재전송을 멈추고 원본의 거래 ID부터 확인하세요.

일부만 429로 거절됐다면 성공한 항목은 제외하고 거절된 항목만 [무작위 지수 백오프](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)로 다시 보냅니다. 동시 요청을 늘릴 때는 쓰기가 몰린 shard를 맡은 노드의 대기열과 거절 건수도 확인하세요.

## Multi-tenant 설계

**정정 · 2026-12-21** 공용 데이터의 문서 접근을 필터 별칭으로 제한하라는 권고를 철회합니다. [별칭 검색 실험](https://github.com/Munsik/engineering-notes/tree/4082cfa8d1cd5db7f245c0f2c23eb53931a65f6e/labs/editorial-103/visibility)에서 같은 관리자가 같은 조건으로 검색했을 때 index에는 A와 B가 각각 2건씩, 별칭에는 A만 2건 보였습니다. 두 번 모두 검색 범위만 확인했습니다. 테넌트별 접근 권한은 별도로 검증하세요.

여러 고객사나 사업부(tenant)의 데이터를 저장할 때는 먼저 고객별로 읽기 권한과 보관 기한이 어떻게 다른지 확인하세요. 그다음 아래 세 가지 구조를 비교하세요.

| 방법 | 구조 | 장점 | 비용과 제약 |
| --- | --- | --- | --- |
| tenant별 data stream | `logs-app-tenant042` 처럼 tenant마다 따로 | 보관 기간, 권한, 삭제를 tenant별로 다르게 하기 쉽다 | shard 수가 tenant 수에 비례한다. 작은 shard가 많아진다 |
| 공용 data stream + tenant 필드 | 공용 data stream의 각 문서에 `tenant.id` 저장 | tenant가 늘어도 별도 shard를 만들 필요가 없다 | tenant별 보관 조건을 적용하기 어렵다. [필터를 건 alias](https://www.elastic.co/docs/deploy-manage/security/limitations)는 문서 접근을 안전하게 제한하지 못한다. |
| 공용 + custom routing | 각 문서의 `tenant.id` 값을 routing에 전달 | 기본 분할 방식에서 같은 routing 값으로 검색하면 대상 index마다 shard 하나를 조회한다 | 큰 tenant의 쓰기가 몰릴 수 있다. data stream 생성 시 template에 [`allow_custom_routing`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)이 필요하다. Serverless에서는 지원하지 않는다. |

### 실측: tenant별 data stream 300개 대 공용 data stream

tenant 100곳에서 각각 app, access, audit 세 종류의 로그가 들어온다고 가정했습니다. 같은 30만 건을 두 구성에 각각 적재했습니다. 두 구성 모두 각 index에 logsdb 모드를 적용하고 primary 1개, replica 0개로 설정했습니다.

- tenant별: `mt-tenant-042-app` 같은 data stream 300개
- 공용: `mt-shared-app` 같은 data stream 3개, 문서에 `tenant.id`

| 항목 | tenant별 (300개) | 공용 (3개) |
| --- | --- | --- |
| 늘어난 shard | 300 | 3 |
| 늘어난 segment | 653 / 657 | 4 / 4 |
| cluster state 크기 (metadata, routing table JSON) | 약 800KB 증가 | 약 8KB 증가 |
| data node의 필드 mapping heap 추정치 | 17.2MB | 0.17MB |
| 저장 크기 (primary) | 64.06 / 64.03 MB | 38.53 / 38.54 MB |
| 초당 적재 문서 수 | 4,285 / 4,853 | 14,285 / 16,961 |
| 문서 1천 건당 CPU | 191.0 / 152.5 ms | 47.6 / 38.0 ms |
| bulk 하나가 나뉜 shard 요청 수 | 300 | 3 |
| tenant 하나 조회 (log level 집계) | 14.5 / 8.4ms | 14.3 / 7.3ms |
| 전체 tenant 집계 (`mt-*`, 시간 범위 + tenant terms) | 245.4 / 187.0 ms | 15.6 / 9.8 ms |

필드 mapping heap 추정치는 `GET _nodes/stats`의 `indices.mappings.total_estimated_overhead_in_bytes`입니다. 결과 원본은 [`results/B_multitenant.csv`](https://github.com/Munsik/engineering-notes/blob/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk/results/B_multitenant.csv)에 있습니다.

[측정 코드](https://github.com/Munsik/engineering-notes/blob/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk/run.py)에서 한 회차 안의 두 구성은 같은 입력을 사용했습니다. 회차마다 생성 시드를 바꿨고 tenant별 구성을 항상 먼저 실행했습니다. 적재 시간에는 요청 생성과 마지막 refresh가 포함됩니다. 한 tenant 조회는 20회, 전체 집계는 10회 측정한 클라이언트 경과 시간의 중앙값입니다.

- 공용 구성의 초당 적재 건수는 tenant별 구성의 **3.33배와 3.49배**였습니다. 5,000건을 보낼 때 tenant별 구성은 shard 300개에 평균 약 17건씩 보냈습니다. index 생성과 실행 순서의 영향까지 분리한 결과는 아닙니다.
- 두 회차 모두 tenant별 구성의 primary 저장량은 공용의 **1.66배**였습니다. 한 tenant 조회의 중앙값 차이는 0.2ms와 1.1ms였지만, 전체 집계 시간은 각각 15.7배와 19.1배였습니다. 한 tenant 조회는 전용 index를 선택한 방식과 공용 index에서 `tenant.id`를 필터링한 방식을 비교했습니다.
- 두 구성에서 중복을 제거한 mapping 크기는 각각 357바이트 늘었습니다. 반면 data node의 필드별 heap **추정 증가량**은 tenant별 구성이 공용의 100배였습니다. 실제 JVM 사용량이나 안전한 tenant 수를 측정한 값이 아닙니다.

<span id="공용-데이터-스트림으로-전환하기-전에"></span>

### 공용 data stream으로 전환하기 전에

위 시험은 처리량과 저장 비용을 비교했습니다. 공용 구성이 각 고객의 접근 권한과 보관·삭제 기한을 지키는지는 별도로 확인해야 합니다.

문서 수준 보안(DLS)을 사용할 계획이라면 [라이선스 적용 단위](https://www.elastic.co/docs/deploy-manage/license)에 맞춰 구독을 확인하세요.

- **자체 관리형**은 대상 클러스터의 라이선스를 확인하세요. [Platinum과 Enterprise](https://www.elastic.co/pricing/self-managed)에 DLS가 포함됩니다. [자체 관리형 Platinum](https://www.elastic.co/subscriptions)은 기존 고객만 갱신하거나 확장할 수 있습니다.
- **Elastic Cloud Hosted**에서는 [Platinum과 Enterprise](https://www.elastic.co/subscriptions/cloud)에 DLS가 포함됩니다. 배포가 속한 조직의 [Billing → Overview → Subscription level](https://www.elastic.co/docs/deploy-manage/cloud-organization/billing/manage-subscription)에서 현재 등급을 확인하세요.

[DLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)는 읽기 전용 계정에 적용하고 쓰기 권한은 별도로 관리하세요. 같은 index에 대한 여러 역할의 조회 조건은 OR로 결합됩니다. 한 역할이라도 모든 문서의 조회를 허용하면 그 계정은 전체 문서를 읽을 수 있습니다.

전환 전에 A와 B의 시험 문서를 각각 두 건씩 넣고 각 고객의 실제 역할 조합을 부여한 읽기 전용 계정으로 같은 검색을 실행하세요. A 계정에서는 A 두 건만, B 계정에서는 B 두 건만 나와야 합니다. 다른 고객의 문서가 보이거나 보관·삭제 기한을 지킬 수 없다면 고객별로 분리하고 rollover 전후의 shard 수와 크기를 다시 측정하세요.

[자체 관리형 9.6.0 Trial에서 두 번 확인했습니다](https://github.com/Munsik/engineering-notes/tree/368e4b1be414ebf05c3e0bf93bbe98cba033243e/labs/editorial-103/routing-and-restore). 공용 일반 index를 전체 검색하자 A 계정에는 a1·a2, B 계정에는 b1·b2만 보였습니다. A에 전체 읽기 역할을 추가하자 네 건이 모두 보였고 그 역할을 제거하자 다시 a1·a2만 남았습니다. 건수만 확인하면 두 계정에 허용한 문서가 서로 뒤바뀌어도 놓칩니다. 전환 기록에 계정별로 허용한 ID와 실제로 보인 ID를 함께 남기세요.

## 한 shard나 노드에 쓰기가 몰릴 때

hot spotting은 노드 사이 자원 사용이 고르지 않은 상태입니다. 하드웨어 차이, shard 배치, 작업 부하가 대표 원인입니다([Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)).

### 실측: routing 편중으로 shard 하나만 커지는 경우

단일 노드에서 primary 4개에 합성 문서 20만 건을 넣었습니다. 생성기는 각 문서에 70% 확률로 `tenant-000`을 지정하고, 나머지는 원래의 tenant 값을 씁니다. 원래 값도 `tenant-000`일 수 있습니다. 이 값을 routing에 전달했습니다. 아래는 이 조건을 한 번 실행한 결과입니다.

| shard | 문서 수 | 크기 | 누적 indexing 시간 |
| --- | --- | --- | --- |
| 0 | 23,841 | 9.6MB | 855ms |
| 1 | 15,079 | 6.3MB | 497ms |
| 2 | 12,087 | 5.2MB | 468ms |
| 3 | 148,993 | 53.7MB | 5,299ms |

shard 3에 문서의 74.5%(148,993/200,000)와 누적 색인 시간의 74.4%(5,299/7,119 ms)가 몰렸습니다. 한 노드에서 얻은 결과라 다중 노드의 CPU나 쓰기 대기열 편중은 확인할 수 없습니다. routing을 따로 분할하지 않으면 primary를 늘려도 같은 routing 값의 문서가 여러 shard로 나뉘지 않습니다.
`index.routing_partition_size`로 routing 값 하나를 여러 shard에 나눌 수 있지만, index를 만들 때만 정할 수 있고 join 필드와 같이 쓸 수 없으며, 같은 routing 값으로 검색할 때 조회하는 shard가 늘어납니다([_routing field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)). 분할 크기는 1보다 크고 primary 수보다 작아야 하며, mapping에서 `_routing`을 필수로 지정해야 합니다. 반면 routing이 선택 사항인 index에서 기존 문서의 routing 값을 생략하면 같은 ID가 다른 shard에도 저장될 수 있습니다. 큰 tenant의 쓰기가 계속 몰린다면 별도 index로 옮기는 방안도 시험하세요. 결과 원본은 [`results/C_skew.json`](https://github.com/Munsik/engineering-notes/blob/fb4d743f42290dba00b881de37f5b7c481f545d8/labs/data/shards-and-bulk/results/C_skew.json)에 있습니다.

### 재시도 뒤 같은 ID가 두 건이면

[자체 관리형 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/368e4b1be414ebf05c3e0bf93bbe98cba033243e/labs/editorial-103/routing-and-restore)에서 primary shard가 4개인 일반 index에 ID 42를 `routing=tenant-000`으로 썼습니다. 두 번의 독립 시험에서 첫 쓰기는 shard 3으로 갔습니다. routing이 선택 사항일 때 같은 내용을 routing 없이 쓰자 shard 2에도 한 건이 생겼습니다. 처음 값으로 다시 써도 두 건이 남았습니다.

`_routing.required`를 켜자 routing을 빠뜨린 요청은 HTTP 400으로 거절됐고 올바른 값으로 재시도한 뒤에도 한 건만 보였습니다. 이 설정은 값의 누락만 막습니다. 적재 담당자는 최초 요청과 재시도의 routing 값을 대조하고 이미 생긴 중복 문서는 원장과 맞춰 정리하세요. 두 값이 같은 shard로 향하면 이 중복은 재현되지 않습니다.

그렇다면 routing 값을 잘못 보내면 어떻게 될까요? [별도 시험](https://github.com/Munsik/engineering-notes/tree/1529192e3647b7408def5ec0ba0f0e2ff0a3f4d6/labs/editorial-103/routing-and-identity)에서는 routing을 필수로 두고 같은 합성 요청을 `_create/42`로 다시 보냈습니다. 원래 값인 `tenant-000`과, 값은 다르지만 같은 shard로 가는 `tenant-001`은 모두 409로 거절됐지만, 다른 shard로 가는 `tenant-002`는 201로 성공했습니다. 최초 값으로 검색하면 한 건, 전체 shard를 검색하면 두 건이었습니다. 원장과 대조해 `tenant-002`로 쓴 중복 문서를 지우자 전체에서도 한 건만 남았습니다. 노드를 새로 띄워 한 번 더 시험해도 결과는 같았습니다. 따라서 409만으로 routing 값이 맞았다고 판단하지 마세요.

### 진단 순서

[Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)의 점검 순서를 바탕으로 필요한 열과 필드를 추렸습니다. 9.1부터는 bulk 조정 단계의 거절도 확인하도록 `write_coordination`을 함께 봅니다. 아래 요청은 primary 구분을 추가한 예시이며 이 형태로 재실행하지 않았습니다.

```mermaid
flowchart TD
    A["특정 노드만<br/>CPU, queue가 높다"] --> B["1. 노드 자원 비교<br/>_cat/nodes"]
    B --> C{"하드웨어나 heap이<br/>노드마다 다른가?"}
    C -- 예 --> H["하드웨어, JVM 설정부터 맞춘다"]
    C -- 아니오 --> D["2. write queue와 rejection<br/>_cat/thread_pool/write"]
    D --> E["3. shard 배치와 크기<br/>_cat/allocation, _cat/shards"]
    E --> F["4. 어떤 shard가 쓰기를 받나<br/>_stats/indexing?level=shards"]
    F --> G{"원인"}
    G -- "쓰기 많은 index의 shard가<br/>일부 노드에만" --> G1["노드별 여유와 배치 제약 확인<br/>primary 분산 시험"]
    G -- "routing 편중" --> G2["큰 tenant 분리,<br/>routing 재설계"]
    G -- "shard 크기 편차" --> G3["rollover 조건을<br/>크기 기준으로"]
```

```console
GET _cat/nodes?v&s=name&h=name,node.role,heap.percent,cpu,disk.used_percent,available_processors
GET _cat/thread_pool/write,write_coordination,search?v&s=n,nn&h=n,nn,q,a,r,c
GET _cat/allocation?v&s=node&h=node,shards,disk.percent,disk.indices
GET _cat/shards?v&h=index,shard,prirep,docs,store,node&s=store:desc
GET _stats/indexing?level=shards&filter_path=indices.*.shards.*.routing.node,indices.*.shards.*.routing.primary,indices.*.shards.*.indexing.index_total
```

[`queue`와 `active`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool)는 조회 시점의 값입니다. `rejected`와 `completed`는 같은 노드에서 일정 간격으로 두 번 읽고 증가분을 비교하세요. `routing.primary`가 `true`인 shard의 `index_total` 증가분을 노드별로 더하세요. 노드가 재시작하거나 [shard가 다른 노드로 이동](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)했다면 새 기준값부터 다시 측정하세요.

### 클러스터의 shard 생성 한도

- index나 data stream을 만들거나 rollover할 때 `this action would add [x] shards, but this cluster currently has [y]/[z] maximum normal shards open` 오류가 납니다. 한도를 올리는 것은 임시 조치이고, 노드를 늘리거나 shard 수를 줄이는 것이 근본 해결입니다([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)).
- [`GET _health_report/shards_capacity`](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-shards-capacity-issues)에서 `details.data`와 `details.frozen`을 따로 보세요. 각각 `max_shards_in_cluster`에서 `current_used_shards`를 빼고 새 primary와 replica가 모두 들어갈지 확인하세요. [`_cluster/stats`의 `indices.shards.total`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats)은 할당된 shard만 세므로 미할당 shard가 있으면 여유를 과대평가할 수 있습니다.
- `GET _cat/count/<index>`로 문서 수를 확인하세요. [빈 index](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)도 쓰기 대상인지, 보관 의무가 남았는지 확인한 뒤 정리하세요. 문서가 적다는 이유만으로 삭제하지 마세요.
- 쓰기가 끝난 index는 shrink로 shard 수를 줄이거나, 짧은 기간의 index를 reindex로 합칩니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**primary shard 수를 늘려도 쓰기가 고르게 나뉜다는 보장은 없습니다. 노드별로 실제 처리한 건수를 비교하세요.**

Elastic Cloud Hosted 실험에서 primary shard가 1개일 때는 한 노드가 2만 건을 모두 썼습니다. 3개일 때는 세 노드가 나눠 썼습니다. 같은 시간 구간에 shard별 색인 건수가 얼마나 늘었는지 확인하고 각 primary shard가 어느 노드에 있었는지 대조하세요. 특정 노드에 몰리면 배치와 라우팅을, 고르게 분산되면 노드별 CPU와 디스크 대기를 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| primary shard 수 | 예상 데이터양과 목표 크기로 시작하세요. 쓰기가 몰리면 여유가 있는 노드로 분산해 지속 처리량과 복구 시간을 비교하세요. |
| shard 크기 | 보관 요건이 허용하면 `max_primary_shard_size: 50gb`에서 시작하세요. 기간 기준만 적용하면 작은 shard가 늘어날 수 있습니다. |
| bulk 크기 | 같은 입력에서 요청 크기만 바꾸세요. 처리량이 비슷하면 더 작은 요청을 선택하세요. |
| bulk와 shard 수 | shard별 색인 건수와 노드별 쓰기 거절 건수를 확인하세요. 요청 크기와 동시 요청 수는 따로 조정하세요. |
| multi-tenant | 고객별 읽기 권한과 보관·삭제 기한을 지킬 수 있는지 시험하세요. 요건을 충족하지 못하면 고객별로 분리하세요. |
| 한 shard로만 쓰기가 몰릴 때 | routing 값의 분포부터 확인하세요. 기본 분할 방식은 같은 routing 값의 문서를 한 shard로 보냅니다. |

## 참고 문서

- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
- [Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)
- [Total number of shards for an index on a single node exceeded](https://www.elastic.co/docs/troubleshoot/elasticsearch/increase-shard-limit)
- [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)
- [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)
- [_routing field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)
- [Differences from other Elasticsearch offerings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)
- Elasticsearch 9.5.5 소스: [`BulkOperation.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/action/bulk/BulkOperation.java)
