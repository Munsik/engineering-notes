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
---

벌크 요청을 키웠는데 한 노드의 대기열만 길어집니다. 요청을 더 크게 보낼지, 쓰기가 몰리는 shard를 먼저 찾을지 결정하려면 요청 한 건이 어떻게 나뉘는지 알아야 합니다.

:::note[기준]
- Elasticsearch 9.5.5 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다. self-managed와 Elastic Cloud Hosted를 기준으로 썼습니다.
- Elastic Cloud Serverless는 Elastic이 sharding을 직접 관리하고 자동으로 조정합니다. custom routing도 쓸 수 없습니다([Differences from other Elasticsearch offerings](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings)). 이 글의 shard 수 결정은 Serverless에는 해당하지 않습니다.
- [기존 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/data/shards-and-bulk)은 단일 노드 9.5.5(vCPU 1개, JVM heap 1GB)에서 진행했습니다. 분산 성능은 2026년 12월 20일 Elastic Cloud Hosted 9.6.0의 hot 노드 3대에서 별도로 측정했습니다.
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

`cluster.max_shards_per_node`는 shard를 새로 만드는 요청만 막습니다. 노드 하나에 실제로 몇 개가 올라가는지는 제한하지 않습니다. 노드별 배치를 제한하려면 `cluster.routing.allocation.total_shards_per_node`나 index 설정 `index.routing.allocation.total_shards_per_node`를 씁니다(같은 문서).

### 크기 기준

공식 가이드의 출발점은 다음과 같습니다([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)).

- shard 하나를 10GB에서 50GB 사이로 둡니다.
- shard 하나의 문서 수를 2억 건 아래로 둡니다. Lucene의 하드 한도는 shard당 2,147,483,519건이고, 삭제 표시된 문서도 이 수에 포함됩니다.
- ILM을 쓰면 rollover의 `max_primary_shard_size`를 50GB, `min_primary_shard_size`를 10GB로 잡습니다.

가이드는 이 범위를 출발점으로 안내합니다. 실제 하드웨어와 데이터로 벤치마크해서 정하라는 뜻입니다.

### 기본 rollover 조건

관리 방식에 따라 기본 rollover 조건이 다릅니다. 9.5.5에서 직접 확인한 값입니다.

| 관리 방식 | 기본 rollover 조건 | 확인한 곳 |
| --- | --- | --- |
| ILM 내장 `logs` 정책 | `max_age: 30d`, `max_primary_shard_size: 50gb` | `GET _ilm/policy/logs` |
| data stream lifecycle | `max_age=auto`, `max_primary_shard_size=50gb`, `min_docs=1`, `max_primary_shard_docs=200000000` | [`cluster.lifecycle.default.rollover`](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/cluster/metadata/DataStreamLifecycle.java#L94-L97) 기본값 |

ILM의 `max_age`만 쓰면 문서가 몇 건뿐인 data stream도 기간마다 새 index가 생겨 작은 shard가 쌓입니다. 공식 가이드도 보관 정책이 허락하면 `max_age` 대신 `max_primary_shard_size`를 쓰라고 권합니다.

## Bulk와 shard의 관계

bulk 요청 하나는 coordinating 노드에서 대상 shard별로 쪼개져 각 shard의 primary로 갑니다(Elasticsearch 9.5.5 소스 `BulkOperation.java`의 `groupRequestsByShards`).

```mermaid
flowchart LR
    C["클라이언트<br/>_bulk 1,000건"] --> CO["coordinating 노드<br/>문서마다 대상 shard 계산"]
    CO --> S0["shard 0<br/>약 50건"]
    CO --> S1["shard 1<br/>약 50건"]
    CO --> SD["..."]
    CO --> S19["shard 19<br/>약 50건"]
```

그래서 shard가 많을수록 같은 bulk가 더 잘게 쪼개집니다. 쪼개진 요청마다 shard 수준의 처리 비용(쓰기 thread 배정, translog 기록과 fsync, 응답 취합)이 따로 듭니다.
노드 통계의 `indices.bulk.total_operations`가 이 shard 단위 bulk 요청 수입니다. 클라이언트 요청 수로 나누면 요청 하나가 shard 요청 몇 개로 나뉘는지 볼 수 있습니다.

### 실측: bulk 크기 x primary shard 수

primary 1개, 5개, 20개 조건에 같은 회차의 합성 문서를 순서대로 보냈습니다. 한 클라이언트, replica 0개, `refresh_interval: 30s`, 자동 생성 ID입니다. 회차마다 생성 시드가 다릅니다. 1건씩 보낼 때는 총 5,000건, 10건씩은 30,000건, 나머지는 100,000건입니다.
표는 모든 열이 1회차 / 2회차입니다. 노드 재시작 직후의 2회차도 포함했습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/run.py)는 각 조건의 마지막 요청 본문 길이를 1,024로 나눕니다. ASCII로 직렬화한 작업 행과 개행까지 포함한 크기입니다.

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

write thread pool rejection은 모든 조건에서 0이었습니다. 결과 원본은 [`results/A_bulk_shards.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/A_bulk_shards.csv)에 있습니다.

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

모든 조건에서 오류 없이 20,000건이 저장됐고 primary의 bulk 작업 수는 예상과 일치했습니다. 5,000건 요청의 처리량 순위는 이번에도 바뀌었습니다. 순서별로 한 번씩만 실행해 원인을 특정할 수 없습니다. 초당 문서 수는 20,000을 각 요청의 curl 전송 시간 합계(초)로 나눈 값입니다. 요청 사이의 대기와 마지막 refresh는 제외했습니다. 9.5.5 실험과 입력과 타이머가 달라 버전 간 속도 비교에는 쓸 수 없습니다. [실험 코드와 회차별 관측값](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/bulk)

### ECH에서 세 노드로 쓰기를 나누면

같은 VM에서 노드 수만 늘리면 CPU와 디스크를 공유합니다. [두 컨테이너 실험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/distribution)은 작업 위치만 확인하는 데 썼습니다. 성능 비교는 [ECH 9.6.0의 hot 노드 3대](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech)에서 진행했습니다. 배포 중 shard가 빠진 예열은 폐기하고, 클러스터가 green으로 돌아온 뒤 새 index로 다시 시작했습니다.

primary 1개와 3개를 비교했습니다. 대상 index는 노드당 shard 한 개로 제한하고 복제본 없이 같은 합성 문서 20,000건을 재색인했습니다. `_reindex`에서 동시 슬라이스 3개, 읽기 단위 500건으로 고정하고 양쪽을 한 번씩 예열했습니다. 두 조건을 실행하는 순서는 1→3, 3→1, 3→1, 1→3입니다.

| primary | shard별 저장 건수 | 4회 소요 시간(ms) | 회차별 초당 문서 수의 중앙값 |
| ---: | --- | --- | ---: |
| 1 | 한 대에 20,000 | 198 / 219 / 211 / 170 | 97,898 |
| 3 | 세 대에 6,685 / 6,628 / 6,687 | 202 / 183 / 185 / 197 | 104,815 |

처리량은 문서 수를 재색인 API의 `took`(초)으로 나눠 회차마다 구했습니다. 중앙값만 보면 primary 3개가 7.1% 높습니다. 그런데 네 쌍 모두 먼저 실행한 쪽이 빨랐습니다. primary 1개가 먼저였던 두 번은 모두 같은 노드에서 실행됐습니다. 각 실행이 0.22초도 안 걸려 이 수치만으로 증설 효과를 예측하기 어렵습니다.

별도로 `_bulk` 한 번에 5,000건을 더 보냈습니다. primary의 작업 수는 매번 1개와 3개로 나뉘었습니다. 요청 8개 중 7개가 `took: 0`으로 표시돼 이 값으로 속도를 계산하지 않았습니다. 8개 index 모두 최종 25,000건과 순번 합계 312,487,500을 확인했습니다.

### 같은 노드에서 순서를 바꿔도 차이가 날까

[후속 실험](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/ech/crossover.json)에서는 입력을 10만 건으로 늘렸습니다. 단일 primary를 노드 A, B, C에 차례로 배치하고 같은 노드에서 순서를 바꿔 한 번씩 더 비교했습니다. 매번 새 index를 사용했습니다. primary 3개는 각 노드에 하나씩 배치했습니다.

| 단일 primary 위치 | 실행 순서 | 1개 소요 시간(ms) | 3개 소요 시간(ms) |
| --- | --- | ---: | ---: |
| A | 1→3 | 942 | 912 |
| B | 3→1 | 920 | 872 |
| C | 1→3 | 889 | 904 |
| A | 3→1 | 897 | 856 |
| B | 1→3 | 812 | 947 |
| C | 3→1 | 886 | 912 |

세 노드가 33,436건, 33,183건, 33,381건씩 나눠 처리했습니다. primary 3개가 빨랐던 경우는 6쌍 중 3쌍입니다. 초당 문서 수 중앙값은 1개가 111,984건, 3개가 110,134건이었습니다. 첫 시험과 중앙값의 순서가 뒤집혔습니다.

쓰기 분산은 확인했습니다. 다만 원본을 읽는 시간까지 포함한 1초 미만의 시험이고 노드 한 대가 처리할 수 있는 한계는 측정하지 않았습니다. 운영 용량을 정하려면 실제 문서로 동시 요청을 늘리면서 노드별 CPU와 디스크 대기, 병합, 쓰기 거절을 함께 보세요. 같은 부하를 유지했을 때 처리량과 지연 시간이 목표를 충족하는지 확인하세요.

### 복제본이 있으면 검색 한 건도 빨라질까

같은 노드에 각각 primary가 하나씩 있는 index 두 개를 골라 한쪽에 복제본 두 개를 뒀습니다. 각 index에서 범위 검색과 그룹 집계 48건을 `_msearch`로 묶고 동시 실행을 4개로 제한했습니다. 요청 캐시를 끄고 예열한 뒤 네 쌍을 비교하고, 두 index의 복제본 수를 맞바꿔 같은 시험을 반복했습니다.

복제본이 없으면 한 노드가 384건을 모두 처리했습니다. 두 개를 두면 primary가 126건, 복제본 두 개가 합쳐서 258건을 처리했습니다. 48건 묶음 8회의 소요 시간 중앙값은 37ms에서 34ms로 줄었지만 **개별 검색 384건의 p95는 양쪽 모두 4ms**였습니다. index별 복제본 수를 맞바꾸기 전에는 묶음 중앙값이 0개와 2개에서 각각 40ms와 34ms였고, 바꾼 뒤에는 33.5ms와 34ms였습니다. 어느 index에 사본을 두어도 3ms가 줄어든다고 볼 수는 없습니다.

[shard마다 사본 하나를 선택](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents)하므로 동시 요청을 나눠 받을 수 있습니다. 이미 모든 노드를 쓰고 있다면 사본당 파일시스템 캐시가 줄어들 수 있습니다. [검색 성능 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)에 따라 같은 부하에서 묶음 처리 시간과 개별 지연 시간을 구분하세요.

### 공식 권장과 맞춰 보기

공식 문서는 bulk 크기를 문서 수로 정하지 않고, shard 하나짜리 단일 노드에서 100건부터 두 배씩 늘리며 처리량이 평평해지는 지점을 찾으라고 권합니다. 비슷하면 작은 쪽을 고르고, 동시 요청이 많을 때 메모리 압박이 생기니 요청 하나가 수십 MB를 넘지 않게 하라고 합니다([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
이번에는 크기를 더 촘촘히 바꿔야 처리량이 평평해지는 지점을 알 수 있습니다. 예를 들어 1,000건과 5,000건 사이에서 여러 크기를 시험하고 요청 대기 시간과 거절 건수도 비교합니다.

함께 볼 기본값입니다.

| 항목 | 기본값 | 근거 |
| --- | --- | --- |
| `write` thread pool 크기 | 할당된 processor 수. shard 단위 쓰기와 ingest processor를 처리 | [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) |
| `write` queue 크기 | `max(10000, processor 수 x 750)`. 9.1까지는 10,000 | 같은 문서 |
| `write_coordination` thread pool | 9.1부터. bulk 요청의 coordination을 처리. 크기는 processor 수, queue 10,000. 9.0까지는 이 일도 `write` pool이 했음 | 같은 문서 |
| HTTP 요청 최대 크기 | `http.max_content_length` 100MB | 9.5.5 기본값 확인 |
| indexing pressure 한도 | `indexing_pressure.memory.limit` heap의 10%. 넘으면 429 | 9.5.5 기본값 확인 |

429(TOO_MANY_REQUESTS)를 받으면 잠시 멈췄다가 지수 backoff로 다시 보냅니다. 클라이언트 하나로는 클러스터를 다 쓰지 못하므로 여러 worker로 보내되, 한 shard에 너무 많은 worker가 몰리지 않게 합니다(Tune for indexing speed).

## Multi-tenant 설계

고객사나 사업부(tenant)마다 데이터를 나눠야 할 때 흔히 고르는 방법은 세 가지입니다.

| 방법 | 구조 | 장점 | 비용과 제약 |
| --- | --- | --- | --- |
| tenant별 data stream | `logs-app-tenant042` 처럼 tenant마다 따로 | 보관 기간, 권한, 삭제를 tenant별로 다르게 하기 쉽다 | shard 수가 tenant 수에 비례한다. 작은 shard가 많아진다 |
| 공용 data stream + tenant 필드 | 하나의 data stream에 `tenant.id` 필드 | shard 수가 tenant 수와 무관하다 | tenant별 보관 기간을 다르게 하기 어렵다. 권한은 document level security나 filtered alias로 건다 |
| 공용 + custom routing | 공용 index에 `routing: tenant.id` | 한 tenant의 조회가 shard 하나만 본다 | 큰 tenant가 한 shard에 몰린다. data stream은 template에 `allow_custom_routing`을 켜야 쓸 수 있고, Serverless에서는 쓸 수 없다 |

### 실측: tenant별 data stream 300개 대 공용 data stream

tenant 100개 x dataset 3종(app, access, audit)을 가정했습니다. 같은 30만 건을 두 가지 구조로 넣었습니다. 모두 logsdb, primary 1개, replica 0개입니다.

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

필드 mapping heap 추정치는 `GET _nodes/stats`의 `indices.mappings.total_estimated_overhead_in_bytes`입니다. 결과 원본은 [`results/B_multitenant.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/B_multitenant.csv)에 있습니다.

[측정 코드](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/run.py)에서 한 회차 안의 두 구성은 같은 입력을 사용했습니다. 회차마다 생성 시드를 바꿨고 tenant별 구성을 항상 먼저 실행했습니다. 적재 시간에는 요청 생성과 마지막 refresh가 포함됩니다. 한 tenant 조회는 20회, 전체 집계는 10회 측정한 클라이언트 경과 시간의 중앙값입니다.

- 공용 구성의 초당 적재 건수는 tenant별 구성의 **3.33배와 3.49배**였습니다. 5,000건을 보낼 때 tenant별 구성은 shard 300개에 평균 약 17건씩 보냈습니다. index 생성과 실행 순서의 영향까지 분리한 결과는 아닙니다.
- tenant별 구성의 primary 저장량은 공용의 **1.66배와 1.66배**였습니다. 한 tenant 조회의 중앙값 차이는 0.2ms와 1.1ms였지만, 전체 집계 시간은 각각 15.7배와 19.1배였습니다. 한 tenant 조회는 전용 index를 선택한 방식과 공용 index에서 `tenant.id`를 필터링한 방식을 비교했습니다.
- 두 구성에서 중복을 제거한 mapping 크기는 각각 357바이트 늘었습니다. 반면 data node의 필드별 heap **추정 증가량**은 tenant별 구성이 공용의 100배였습니다. 실제 JVM 사용량이나 안전한 tenant 수를 측정한 값이 아닙니다.

공용 구성을 채택하기 전에 다른 tenant의 문서에 접근할 수 없는지, 보관과 삭제 기한을 각각 지킬 수 있는지 시험하세요. `tenant.id` 값만으로 권한이 분리되지는 않습니다. 격리나 보관 요건을 충족할 수 없다면 규모가 작은 tenant도 분리합니다. 분리 후에는 rollover 전후의 shard 수와 크기를 다시 측정하세요.

## 한 shard나 노드에 쓰기가 몰릴 때

hot spotting은 노드 사이 자원 사용이 고르지 않은 상태입니다. 하드웨어 차이, shard 배치, 특정 index에 몰린 쓰기가 대표 원인입니다([Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)).

### 실측: routing 편중으로 shard 하나만 커지는 경우

primary 4개 index에 `routing: tenant.id`로 20만 건을 넣었습니다. 문서의 70%를 tenant 하나에 몰았습니다. `_cat/shards`와 shard 단위 indexing 통계로 본 결과입니다.

| shard | 문서 수 | 크기 | 누적 indexing 시간 |
| --- | --- | --- | --- |
| 0 | 23,841 | 9.6MB | 855ms |
| 1 | 15,079 | 6.3MB | 497ms |
| 2 | 12,087 | 5.2MB | 468ms |
| 3 | 148,993 | 53.7MB | 5,299ms |

shard 3 하나가 문서의 75%, indexing 시간의 74%를 차지했습니다. 노드가 여러 대라면 shard 3이 있는 노드만 write queue가 쌓이고 CPU가 높게 나옵니다. shard 수를 늘려도 같은 routing 값은 같은 shard로 가므로 풀리지 않습니다.
`index.routing_partition_size`로 routing 값 하나를 여러 shard에 나눌 수 있지만, index를 만들 때만 정할 수 있고 join 필드와 같이 쓸 수 없으며, 요청마다 검색할 shard가 늘어납니다([_routing field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field)). 큰 tenant는 routing에서 빼거나 별도 index로 옮기는 편이 단순합니다. 결과 원본은 [`results/C_skew.json`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/shards-and-bulk/results/C_skew.json)에 있습니다.

### 진단 순서

아래 순서는 제가 쓰는 방법입니다. 요청은 공식 Hot spotting 문서의 요청에서 열과 필드만 줄였고, 로컬 9.5.5에서 그대로 실행되는 것을 확인했습니다. 9.1 이후에는 bulk coordination 단계의 거부를 보려면 `write_coordination` pool도 같이 봅니다.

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
GET _stats/indexing?level=shards&filter_path=indices.*.shards.*.routing.node,indices.*.shards.*.indexing.index_total
```

노드 통계는 노드가 뜬 뒤 누적값입니다. 몇 분 간격으로 두 번 받아 차이를 봐야 지금 몰리는 곳이 보입니다(Hot spotting 문서).

### 노드당 shard 한도에 가까워질 때의 징후

- index나 data stream을 만들거나 rollover할 때 `this action would add [x] shards, but this cluster currently has [y]/[z] maximum normal shards open` 오류가 납니다. 한도를 올리는 것은 임시 조치이고, 노드를 늘리거나 shard 수를 줄이는 것이 근본 해결입니다([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)).
- `GET _cluster/stats?filter_path=indices.shards.total`로 전체 shard 수를 보고, 문서가 거의 없는 index는 `GET _cat/count/<index>`로 찾아 지웁니다.
- 쓰기가 끝난 index는 shrink로 shard 수를 줄이거나, 짧은 기간의 index를 reindex로 합칩니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**기본 샤드 수를 늘려도 쓰기가 고르게 나뉜다는 보장은 없습니다. 노드별로 실제 처리한 건수를 비교하세요.**

Elastic Cloud Hosted 실험에서 기본 샤드가 1개일 때는 한 노드가 2만 건을 모두 썼습니다. 3개일 때는 세 노드가 나눠 썼습니다. 같은 시간 구간에 샤드별 색인 건수가 얼마나 늘었는지 확인하고 각 기본 샤드가 어느 노드에 있었는지 대조하세요. 특정 노드에 몰리면 배치와 라우팅을, 고르게 분산되면 노드별 CPU와 디스크 대기를 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| primary shard 수 | 목표 크기와 예상 데이터양으로 시작하고, 쓰기가 몰리면 여유 노드에 분산한 뒤 지속 처리량과 복구 시간을 비교 |
| shard 크기 | rollover를 `max_primary_shard_size: 50gb` 기준으로. `max_age`만 쓰지 않는다 |
| bulk 크기 | 같은 입력에서 크기만 바꾸고 처리량이 비슷하면 더 작은 요청을 선택 |
| bulk와 shard 수 | shard별 건수와 쓰기 거절을 확인하고 bulk 크기와 동시 요청 수를 따로 조정 |
| multi-tenant | 조회 권한과 보관 기한을 지킬 수 있으면 공용 구성을 시험하고, 요건이 다르면 분리 |
| 한 shard로만 쓰기가 몰릴 때 | routing을 쓰는지부터 본다. shard 수를 늘려도 같은 routing 값은 풀리지 않는다 |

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
