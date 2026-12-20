---
title: "Elasticsearch force merge 실행 조건과 디스크 여유 공간"
description: "쓰기 작업이 끝난 index에서만 force merge를 검토합니다. segment 하나로 합칠 때는 shard 크기의 최대 세 배까지 일시적으로 공간이 필요할 수 있습니다."
related:
  - data/01-segments
  - operations/04-disk-full
  - data/05-tiers-and-retention
sidebar:
  label: 02. Merge와 force merge
  order: 2
---

야간 작업으로 segment를 하나까지 합치자는 제안이 나왔습니다. 대상 index에는 늦게 도착한 로그가 계속 들어옵니다. 쓰기가 끝난 index에서 얻은 공간 절감 효과를 여기에도 기대해도 될까요?

segment가 무엇이고 왜 쌓이는지는 [01. Segment 생명주기](../01-segments/)에서 다뤘습니다.

:::note[정정 · 2026년 12월 19일]
이전 글에서 실험 F의 디스크 기준을 낮췄다고 설명했습니다. [실험 설정](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console)은 허용 사용률을 95%에서 99%로 높이고 여유 공간 상한도 바꿉니다. 운영 노드에 적용할 권장값이 아닙니다. 삭제 비율만으로 병합 대상이 정해진다는 설명과 다음 스냅샷에 항상 전체 용량이 추가된다는 설명도 고쳤습니다.
:::

:::note[기준]
- Elasticsearch 9.5.5(Lucene 10.5.1) 기준입니다. 2026년 11월에 공식 문서를 확인했고, 12월 20일에 강제 병합과 index 통계 API를 실험 원본과 다시 대조했습니다.
- merge policy 세부 설정과 기본값은 현재 공식 문서에 따로 정리돼 있지 않아 Elasticsearch 9.5.5 빌드 commit(`48acba6`)과 Lucene 10.5.1 소스로 확인했습니다. 해당 문장마다 근거 파일을 적었습니다.
- 실측은 [01](../01-segments/)과 같은 환경입니다. Elastic Cloud Hosted 9.5.5, hot node 2대(노드당 RAM 8GB, JVM heap 4GB, vCPU 2), primary 1개, replica 0개 index입니다. 복사본별 병합 정책 실험과 강제 병합 중 용량을 측정한 두 번째 index에는 replica가 1개 있습니다. 실험 코드와 결과는 [`labs/data/segments-and-merge/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/segments-and-merge)에 있습니다.
- `only_expunge_deletes`의 policy별 차이와 merge disk watermark 동작은 로컬 Elasticsearch 9.5.5 단일 노드에서 추가로 확인했습니다.
- force merge는 Elastic Cloud Serverless에서는 쓸 수 없습니다([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
:::

[핵심 판단](#key-takeaway)

## Merge가 하는 일

merge는 segment 여러 개를 읽어서 새 segment 하나로 다시 씁니다. 다시 쓰는 동안 삭제 표시가 붙은 문서는 빼고 씁니다. 새 segment가 열리면 옛 segment는 다음 commit 뒤에 지워집니다([Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)).

얻는 것은 두 가지입니다.

- 검색할 segment 수가 줄어듭니다. query는 segment마다 따로 실행됩니다. 특히 kNN 검색은 segment마다 HNSW graph가 따로 있어서 segment가 적을수록 여러 배 빨라질 수 있습니다([Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)).
- 지운 문서의 공간이 돌아옵니다. update와 delete가 남긴 문서는 merge가 그 segment를 다시 써야 사라집니다. retention lease가 잡고 있는 문서는 예외입니다([01](../01-segments/#삭제와-update) 참고).

대신 데이터를 읽고 다시 쓰는 만큼 디스크 IO와 CPU를 쓰고, 끝날 때까지 새 파일과 옛 파일이 같이 있어서 디스크도 잠시 더 씁니다.

## Merge policy는 두 가지다

Elasticsearch는 index mapping에 따라 merge policy를 둘 중 하나로 고릅니다(소스 `MergePolicyConfig.java`, `IndexShard.java`).

| 구분 | TieredMergePolicy | LogByteSizeMergePolicy |
| --- | --- | --- |
| 적용 조건 | 아래 조건이 아닌 index | mapping에 `@timestamp` 필드가 date 타입으로 있는 index |
| 대표 예 | 상품 카탈로그, 문서 검색, update가 많은 entity index | data stream, 로그, 메트릭, 시간 기반 index |
| 무엇을 합치나 | 크기가 비슷한 segment끼리. 위치는 상관없음 | 바로 옆에 붙은 segment끼리만 |
| merge 결과 상한 | 5GB | 100GB |
| 한 단계에 허용하는 segment 수 | 8개(`segments_per_tier`) | 32개가 모이면 합침(`merge_factor`) |
| 작은 segment 기준 | 16MB 미만은 16MB로 취급(`floor_segment`) | 같음 |
| 삭제 문서 회수 | 전체와 개별 segment의 삭제 비율, 크기와 개수를 함께 고려. `deletes_pct_allowed` 기본값은 20% | 삭제 비율로 대상을 고르지는 않지만 크기 계산에 삭제가 반영됨 |

- 상한은 노드 설정 `indices.merge.policy.max_merged_segment`(기본 5GB)와 `indices.merge.policy.max_time_based_merged_segment`(기본 100GB)입니다. 시간 기반 데이터는 보통 rollover되니 상한이 크게 의미 없고, 상한 때문에 merge가 잘게 쪼개지면 다시 쓰는 양이 늘어난다는 이유로 일부러 높게 잡았다고 소스 주석에 적혀 있습니다. 공식 문서([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge), [Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search))는 자동 merge 상한을 5GB로만 설명합니다. 100GB는 소스 기준입니다.
- 시간 기반 데이터에 LogByteSizeMergePolicy를 쓰는 동작은 8.8.0부터 기본입니다([PR #92684](https://github.com/elastic/elasticsearch/pull/92684), merge factor 32는 [PR #94134](https://github.com/elastic/elasticsearch/pull/94134)).
- 삭제 문서 처리 방식이 다른 이유도 소스에 있습니다. `deletes_pct_allowed`와 `expunge_deletes_allowed`는 TieredMergePolicy에만 적용되고, LogByteSizeMergePolicy에는 같은 설정이 없다는 주석이 붙어 있습니다(`MergePolicyConfig.java`). Lucene에도 같은 문제를 다루는 이슈가 열려 있습니다([lucene#16701](https://github.com/apache/lucene/issues/16701)).
- 바로 옆 segment끼리만 합치는 이유도 소스 주석에 있습니다. 시간 순서로 들어온 데이터는 segment마다 시간 범위가 겹치지 않게 됩니다. 그러면 `@timestamp` range 조건이 segment 하나를 통째로 포함하거나 통째로 건너뛰게 돼서 검색이 빨라집니다. 최근 데이터만 자주 보는 패턴과도 맞습니다.
- `segments_per_tier`와 `floor_segment`는 9.5에서 바뀌었습니다. 9.4까지는 각각 10과 2MB였습니다(9.3, 9.4 브랜치와 9.5.5의 `MergePolicyConfig.java` 비교).
- index 설정 `index.merge.policy.type`(`unset`, `tiered`, `time_based`)으로 policy를 직접 고를 수도 있습니다(소스). 공식 문서에 없는 설정이라 운영에서는 기본 판정에 맡기는 쪽을 권합니다. dynamic 설정이라 운영 중에도 바로 바뀝니다. 삭제 문서가 많이 쌓인 큰 index를 `tiered`로 바꾸면 그동안 미뤄진 삭제 회수 merge가 한꺼번에 몰릴 수 있습니다.

Lucene 수준에서 보면 두 policy 모두 큰 segment를 merge 대상에서 뺍니다.
[TieredMergePolicy](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java#L386-L426)가 상한의 절반(기본 2.5GB)을 넘는 segment를 검토할 때는 전체 삭제 비율과 그 segment의 삭제 비율 중 하나라도 기준 이하이면 후보에서 뺍니다. 두 값이 모두 기준을 넘어도 병합이 보장되지는 않습니다. LogByteSizeMergePolicy는 상한 이상인 segment를 건너뜁니다.

### 판정은 shard가 열릴 때 한 번 한다

`@timestamp`가 있는지는 shard의 engine을 만들 때만 봅니다(소스 `IndexShard.java`의 `newEngineConfig`). engine은 shard copy가 열릴 때 만들어지고, 일부 복구 과정(`rollbackEngineToGlobalCheckpoint`)에서 다시 만들어집니다.
그래서 mapping 없이 index를 만들고 첫 문서의 `@timestamp`가 dynamic mapping으로 date가 된 경우, 그 shard는 다시 열리기 전까지 TieredMergePolicy로 움직입니다. 아래 실측으로 확인했습니다.

data stream은 만들 때부터 `@timestamp` mapping이 있어야 하므로 이 문제가 없습니다. 재시작, relocation, 새 replica 할당으로 새로 열린 copy는 그 시점의 mapping으로 판정하므로, 같은 index라도 copy마다 policy가 다를 수 있습니다.

ECH 9.5.5(data node 2대)에서 확인했습니다. replica 없이 index를 만들고 첫 문서의 `@timestamp`를 dynamic mapping으로 date가 되게 한 뒤, replica를 1로 늘렸습니다. primary는 mapping이 생기기 전에, replica는 생긴 뒤에 열린 셈입니다. 그 상태로 30만 건을 2,000건씩 넣었습니다(`refresh_interval: 1s`). 두 번 돌렸고, 칸마다 "1회차 / 2회차"입니다.

| copy | 열린 시점 | merge 횟수 | merge가 다시 쓴 문서 | 적재 후 segment |
| --- | --- | --- | --- | --- |
| primary | mapping 전 | 5 / 5 | 71.4만 / 69.4만 | 2 / 3 |
| replica | mapping 후 | 1 / 1 | 22.8만 / 22.8만 | 12 / 12 |

primary는 Tiered, replica는 LogByteSize처럼 움직였습니다. copy는 merge를 각자 하므로, 문서가 같아도 copy마다 segment 수와 merge 부하가 다릅니다. 어느 copy가 검색을 받느냐에 따라 응답 시간이 달라질 수 있습니다. 판정은 copy가 열릴 때 하므로, index를 다시 열면(close/open) 모든 copy가 같은 판정을 받습니다.

일반 index에 `@timestamp`를 넣을지는 쓰기 패턴을 보고 정합니다.

- **append-only 시간 기반 index**: index template에 `@timestamp`를 date로 넣어 두면 처음부터 LogByteSize로 움직입니다.
- **update나 delete가 많은 index**: `@timestamp`가 있으면 삭제 문서를 잘 회수하지 못하는 LogByteSize가 적용됩니다. 시간 필드 이름을 `@timestamp`가 아닌 다른 이름으로 두면 Tiered로 움직입니다. Elastic도 이 판정 기준을 data stream 쪽으로 좁히는 방안을 검토하고 있습니다([elasticsearch#159981](https://github.com/elastic/elasticsearch/issues/159981), 2026년 11월 기준 open).

### 실측: 같은 데이터, 다른 policy

[01의 refresh 실험](../01-segments/#refresh_interval에-따른-segment-생성-실측)과 같은 조건(100만 건, `refresh_interval: 1s`, 2,000건씩 bulk)에서 시간 필드만 바꿨습니다. 두 번 돌렸고, 칸마다 "1회차 / 2회차"로 적었습니다.

| index | 시간 필드 | 적용된 policy | merge 횟수 | merge가 다시 쓴 문서 | merge가 다시 쓴 크기 | merge IO throttle | 적재 후 segment |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `refresh-1s` | `@timestamp` (만들 때 mapping) | LogByteSize | 2 / 2 | 79.6만 / 77.5만 | 134MB / 131MB | 22.3초 / 21.7초 | 19 / 21 |
| `policy-ts-field` | `ts` | Tiered | 12 / 10 | 245.8만 / 182.2만 | 405MB / 301MB | 67.0초 / 49.4초 | 5 / 10 |
| `policy-dynamic-ts` | `@timestamp` (dynamic) | Tiered | 12 / 11 | 178.0만 / 169.3만 | 542MB / 517MB | 68.5초 / 67.5초 | 5 / 4 |
| `policy-dynamic-ts`, close/open 후 60만 건 추가 | `@timestamp` (dynamic) | LogByteSize | 1 / 1 | 40.2만 / 40.6만 | 124MB / 125MB | 19.5초 / 19.8초 | 22 / 21 |

`policy-dynamic-ts`는 dynamic mapping이 `message`에 `keyword` 하위 필드까지 만들어서 크기를 다른 index와 바로 비교할 수 없습니다. merge 횟수와 segment 수만 비교합니다. 결과 원본은 [`results/D_policy.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/D_policy.csv)에 있습니다.

- `policy-ts-field`와 `refresh-1s`만 비교하면 문서 100만 건을 색인하는 동안 병합에 포함된 누적 문서 수가 1회차 2,458,193 대 796,000, 2회차 1,822,110 대 775,188이었습니다. 같은 문서가 여러 병합에 들어갈 수 있습니다. 이 두 회차에서 Tiered 쪽의 병합 문서 수는 각각 3.09배와 2.35배였습니다.
- LogByteSize는 작은 segment를 32개 가까이 모았다가 한 번에 합칩니다. 적재 중 segment 수가 40개까지 올라갔다가 13개로 떨어지는 패턴이 나왔습니다. 검색할 segment가 많아지는 대신 쓰기 비용이 적습니다.
- dynamic `@timestamp` index는 Tiered처럼 움직였습니다. merge 11회에서 12회로 `ts` index와 같은 양상입니다. close/open으로 shard를 다시 연 뒤에는 60만 건을 더 넣는 동안 merge가 한 번만 일어나고 segment가 51개에서 52개까지 쌓였습니다. 두 회차 모두 LogByteSize로 바뀌었습니다.

## Merge가 indexing을 늦추는 조건

merge는 백그라운드 작업이지만 밀리면 indexing을 직접 늦춥니다. 구조는 이렇습니다([Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge), [Merge resource limits settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)).

```mermaid
flowchart TD
    A["shard가<br/>merge 요청"] --> B{"노드 merge pool에<br/>빈 thread?"}
    B -- 없음 --> Q["대기열"]
    B -- 있음 --> D{"디스크 사용량 + 예상 임시 공간이<br/>merge disk watermark 아래?"}
    D -- 아니오 --> Q
    D -- 예 --> R["실행<br/>(작은 merge부터, IO 자동 throttle)"]
    Q --> T{"실행 중 + 대기 merge가<br/>max_merge_count 초과,<br/>IO throttle도 풀림?"}
    T -- 예 --> X["그 shard의<br/>indexing throttle"]
```

| 제한 | 범위 | 설정과 기본값 |
| --- | --- | --- |
| 노드 전체에서 동시에 도는 merge 수 | 노드 | merge thread pool. 기본 최대 크기는 할당된 processor 수 |
| shard 하나가 동시에 돌리는 merge 수 | shard | `index.merge.scheduler.max_thread_count`. 9.5.5와 9.6.0에서는 JVM이 인식하는 프로세서 수를 2로 나눈 뒤 소수점을 버립니다. 최솟값은 1입니다 |
| shard 하나의 실행 중 + 대기 merge 한도 | shard | `index.merge.scheduler.max_merge_count`. `max_thread_count + 5` |
| merge를 시작하지 않는 디스크 기준 | 노드 | `indices.merge.disk.watermark.high`. 기본값은 flood stage watermark(95%)와 같고 max headroom 100GB. 5초마다 확인 |

**shard별 기본값을 계산할 때는 패치 버전까지 확인하세요.** [9.4.4](https://github.com/elastic/elasticsearch/blob/v9.4.4/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51)와 [9.5.0](https://github.com/elastic/elasticsearch/blob/v9.5.0/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51)은 Elasticsearch에 할당된 프로세서 수를, [9.4.5](https://github.com/elastic/elasticsearch/blob/v9.4.5/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51), [9.5.1](https://github.com/elastic/elasticsearch/blob/v9.5.1/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51), [9.5.5](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51), [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51)은 JVM이 인식하는 수를 씁니다. 예를 들어 JVM이 8개를 인식하고 Elasticsearch에 4개를 할당했다면 shard 하나의 동시 병합 한도는 각각 2개와 4개입니다. 노드 전체에서 동시에 실행할 수 있는 수는 별도로 스레드 풀의 제한을 받습니다.

- 노드의 모든 shard가 merge thread pool 하나를 나눠 씁니다. 작은 merge가 큰 merge보다 먼저 실행됩니다.
- 이미 시작한 merge는 디스크 기준을 넘어도 중단되지 않습니다. 새 merge만 시작을 미룹니다.
- 대기 merge가 한도를 넘고 디스크 IO 제한도 이미 풀린 상태라면, 그 shard의 indexing을 throttle합니다. 소스 주석 기준으로 shard당 indexing thread를 1개로 줄이는 방식입니다(`Engine.java`의 `IndexThrottle`).
- 디스크 IO 자동 throttle은 초당 20MB에서 시작해 merge 부하에 따라 5MB에서 10GB 사이로 조절됩니다(소스 `ThreadPoolMergeExecutorService.java`).

이번 실험 노드는 vCPU 2개라 merge thread pool 최대 크기가 2였습니다(`GET _cat/thread_pool/merge,force_merge?v`로 확인).

### merge 상태를 보는 곳

Kibana Index Management에서 index를 열고 Statistics 탭을 보면 `merges` 항목이 있습니다. 위 `policy-ts-field` index의 화면입니다.

![Index Management의 Statistics 탭. merges 항목에 total 12, total_docs 2458193, total_throttled_time_in_millis 67020이 보이고, 아래에 refresh와 flush 통계가 이어집니다.](../../../assets/data/index-stats-merges.jpg)

| 필드 | 의미 | 볼 때 |
| --- | --- | --- |
| `merges.current` | 지금 실행 중인 merge 수 | 계속 0보다 크면 merge가 밀리고 있음 |
| `merges.total_docs` | 지금까지 merge가 다시 쓴 문서 수 | `indexing.index_total`과 비교하면 쓰기 증폭을 가늠 |
| `merges.total_throttled_time_in_millis` | merge가 IO 제한에 걸린 시간 | 디스크 IO가 merge를 따라가지 못하는지 |
| `merges.total_auto_throttle_in_bytes` | 현재 merge IO 제한 속도(초당 바이트) | 낮은 값에 머물면 merge 부하가 적은 상태 |
| `indexing.throttle_time_in_millis` | indexing이 merge 때문에 throttle된 시간 | 0이 아니면 merge가 indexing을 막은 적이 있음 |

같은 값은 `GET <index>/_stats/merge,indexing`으로도 볼 수 있습니다. 노드 단위로는 `GET _cat/thread_pool/merge?v&h=node_name,active,queue`를 봅니다.

## Force merge

force merge는 merge policy를 건너뛰고 지정한 segment 수까지 강제로 합칩니다. 끝나면 기본으로 flush도 합니다(`flush` 파라미터 기본값 `true`).

```console
POST my-index-000001/_forcemerge?max_num_segments=1
```

### 해도 되는 때

공식 문서가 권하는 경우는 더 이상 쓰기가 없는 index입니다([Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)).

- **rollover가 끝난 data stream backing index**: 쓰기가 멈춘 뒤 segment 1개로 합치면, 경우에 따라 더 단순하고 효율적인 자료 구조로 검색할 수 있습니다.
- **searchable snapshot으로 넘기기 전**: ILM `searchable_snapshot` action은 기본으로 force merge를 먼저 합니다(`force_merge_index` 기본값 `true`). searchable snapshot 성능이 force merge 여부에 달려 있기 때문입니다. 9.2부터는 replica 0개짜리 clone을 만들어 그 위에서 force merge합니다(`force_merge_on_clone` 기본값 `true`). replica마다 같은 merge를 반복하지 않기 위해서입니다([Searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)). 이 force merge는 searchable snapshot action이 있는 phase의 직전 tier(hot이나 warm)에서 실행됩니다. 아래에서 다루는 "최대 세 배" 여유 공간도 그 tier 노드에 필요합니다([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).
- **대량 적재가 끝난 kNN index**: segment 수가 kNN 검색 속도를 직접 좌우합니다. 공식 문서는 force merge 말고도 적재 중 `refresh_interval: -1`로 처음부터 큰 segment를 만드는 방법, `index.merge.policy.max_merged_segment`를 10GB에서 20GB로 올리는 방법을 같이 제시합니다([Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)). 9.5부터 GA인 `vectordb_document` index mode는 merge를 내부 병렬로, IO 제한 없이 돌리는 설정을 기본으로 넣어 줍니다(같은 문서).

384차원 벡터 30,000건을 넣고 `index.merge.policy.segments_per_tier: 64`로 segment 40개를 만들었습니다. 예열 후 같은 질의 200개(`k: 10`, `num_candidates: 100`)를 실행했습니다. [회차별 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw_run3.json)에서 병합 전과 한 segment로 병합한 직후의 평균 `took`은 각각 3.4→3.1ms, 4.2→3.1ms였습니다. 표시된 평균의 차이는 0.3ms와 1.1ms입니다. 병합 후 같은 질의를 한 번 더 실행한 평균은 각각 3.1ms와 3.0ms였습니다.
[표](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/E_knn.csv)에서 첫 회차 p99는 7ms에서 8ms로 늘었고 두 번째에는 8ms에서 6ms로 줄었습니다. 약 50MB 규모에서 병합 전을 항상 먼저 측정했습니다. 캐시 상주 여부를 측정하지 않아 차이를 메모리 효과로 단정할 수 없습니다. 운영에서는 같은 후보 수로 검색 품질과 꼬리 지연 시간을 함께 확인하세요.

ILM `forcemerge` action은 hot과 warm phase에서 쓸 수 있고, hot phase에서는 `rollover` action이 같이 있어야 합니다. `index_codec: best_compression`을 주면 ILM이 index를 닫았다가 다시 연 뒤 force merge하므로 그동안 읽기와 쓰기가 모두 안 됩니다([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).

### 하면 안 되는 때

쓰기가 계속 들어오는 index에는 하지 않습니다. 공식 문서가 드는 이유는 두 가지입니다(Force merge API).

- 강제 병합으로 5GB가 넘는 segment가 만들어질 수 있습니다. 일반 병합에서 큰 segment가 제외되면 이후 갱신과 삭제로 생긴 이전 버전이 남아 디스크 사용량과 검색 부담이 커질 수 있습니다.
- [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 저장소에 이미 있는 segment를 재사용합니다. 병합으로 새로 쓴 파일이 많으면 다음 스냅샷에서 전송할 양도 커질 수 있습니다.

기본 상한은 TieredMergePolicy에서 5GB, 시간 기반 LogByteSizeMergePolicy에서 100GB입니다. rollover가 끝났더라도 이전 index에 늦은 쓰기가 들어오는지, 수명 주기 정책에 강제 병합 단계가 있는지 따로 확인하세요.

비용도 큽니다.

- `max_num_segments=1`이면 [강제 병합 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)는 shard 크기의 최대 세 배에 해당하는 **여유 공간**이 필요할 수 있다고 설명합니다.
- force merge task는 취소할 수 없습니다. 연결이 끊겨도 백그라운드에서 계속 돕니다.
- shard마다 노드의 `force_merge` thread pool에서 실행합니다. 기본 크기는 `max(1, 할당된 processor 수 / 8)`이고, vCPU 2개인 이번 실험 노드는 1이었습니다. `thread_pool.force_merge.size`로 늘릴 수 있지만, 공식 문서는 고급 설정이니 상태를 보면서 조금씩 늘리라고 안내합니다([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).

### 실측: force merge 전후

#### 진행 중 디스크 사용량

primary 1개, segment 22개인 index에 replica는 없었습니다. `index.store.stats_refresh_interval: 0s`로 설정하고 index를 다시 연 뒤 `max_num_segments=1`로 강제 병합했습니다. [측정 코드](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/lab.js)는 작업 상태를 조회한 뒤 150ms를 기다립니다. [표본 51개](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/C_peak_samples.csv)의 **실제 간격은 278~315ms**였습니다. 표의 시각은 클라이언트에서 잰 경과 시간이고, 1MB는 100만 바이트입니다.

| 시점 | `store.size` | 원래 크기 대비 |
| --- | --- | --- |
| 시작 전 (segment 22개) | 478.3MB | 1.00배 |
| 13.7초 | 948.0MB | 1.98배 |
| 14.3초 (관측 최댓값) | 1,416.5MB | 2.96배 |
| 끝난 뒤 (segment 1개) | 471.5MB | 0.99배 |

[첫 번째 index](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw.json)의 저장 크기는 14,298ms에 1,416.5MB까지 올랐다가 바로 다음 표본인 14,588ms에 506.6MB로 줄었습니다. 마지막 segment가 compound 형식인 것은 확인했습니다. 병합 중 파일별 크기는 기록하지 않아 어떤 파일 때문에 사용량이 늘었는지, 단계마다 얼마나 걸렸는지는 알 수 없습니다.

[replica가 1개인 다른 index](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw_run3.json)에는 두 복사본을 합쳐 segment가 6개 있었습니다. 표본 12개의 간격은 237~293ms였습니다. 2,659ms에 primary는 161.6MB에서 397.9MB까지 늘었습니다. 이때 [두 복사본의 합계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)는 720.9MB였고 마지막 표본에서는 322.9MB였습니다. 이 기록으로 각 복사본이 병합을 시작한 시각까지 알 수는 없습니다. 복사본이 있는 노드마다 여유 공간을 확인하세요.

두 조건은 한 번씩 측정했고 시작 크기와 segment 수도 다릅니다. replica를 추가한 효과만 따로 비교할 수 없습니다. 두 기록에서 모두 마지막 대기 시간을 뺐는지 확인할 수 없어 병합 소요 시간에 관한 설명을 삭제했습니다. 수정한 측정 코드는 완료를 확인한 시각과 마지막 크기를 읽기 전 5초의 대기를 구분합니다.

2.46배와 2.96배는 [기존 primary 크기 대비 관찰한 최대 크기](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/C_forcemerge.csv)입니다. 예를 들어 시작 시점 478.3MB에서 1,416.5MB까지 늘었다면 관측된 증가분은 938.2MB입니다. 표본 사이의 더 높은 값은 놓칠 수 있으므로 이 차이를 작업에 필요한 최소 여유 공간으로 쓰지 마세요.

#### snapshot 증분

segment 19개, 163MB인 index를 force merge 전후로 snapshot했습니다. repository는 Elastic Cloud Hosted 기본 `found-snapshots`입니다.

| snapshot | 새로 올린 파일 | 새로 올린 크기 | 전체 크기 |
| --- | --- | --- | --- |
| 1. force merge 전 | 0개 | 0MB | 163.2MB |
| 2. 변경 없이 한 번 더 | 0개 | 0MB | 163.2MB |
| 3. force merge 후 | 4개 | 161.7MB | 161.7MB |

기존 ECH 실험의 세 번째 스냅샷에서는 161.7MB 전체가 새 파일이었습니다. 이 결과만으로 매일 그만큼 저장소가 늘어난다고 계산할 수는 없습니다. [9.6.0 로컬 저장소에서 두 번 시험](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/snapshots/)했습니다. 쓰기를 차단하고 segment 4개를 1개로 합치자 다음 스냅샷에 새 파일이 생겼습니다. 그대로 다시 한 개까지 병합을 요청하자 두 회차 모두 추가 전송량은 0바이트였습니다. 저장 비용을 추정할 때는 스냅샷 상태의 `stats.incremental.size_in_bytes`와 보존 기간을 확인하세요.

#### 줄어든 용량

삭제 문서가 없는 두 index에서 `store.size`는 각각 163.2MB에서 161.7MB로 약 0.9%, 478.3MB에서 471.5MB로 약 1.4% 줄었습니다. 두 사례의 절감 폭은 작았습니다. 이 글에서 용량을 비교하기 전에 강제 병합한 이유는 segment 수를 맞추기 위해서입니다.

### 지운 문서만 정리하기: only_expunge_deletes

`only_expunge_deletes=true`는 삭제 문서가 있는 segment만 다시 씁니다. 어떤 segment를 고르는지는 merge policy마다 다릅니다(소스 `MergePolicyConfig.java`, Lucene `LogMergePolicy.java`).

- **TieredMergePolicy**: 삭제 비율이 `index.merge.policy.expunge_deletes_allowed`(기본 10%) 이하인 segment는 건너뜁니다. segment를 1개로 합치지 않습니다.
- **LogByteSizeMergePolicy**(`@timestamp` index): 이 기준이 없습니다. 삭제 문서가 한 건이라도 있는 segment를 모두 다시 쓰고, 그런 segment가 나란히 있으면 한 번에 최대 `merge_factor`(32)개까지 하나로 합칩니다. merge 크기 상한도 보지 않습니다.

로컬 9.5.5 단일 노드에서 segment 4개(각각 문서 2%를 삭제)로 확인했습니다. `ts` index는 segment 4개와 삭제 문서가 그대로 남았고, `@timestamp` index는 segment 1개로 합쳐지면서 삭제 문서가 모두 사라졌습니다(실측). 재현 요청은 [`labs/data/segments-and-merge/expunge-by-policy.console`](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console)에 있습니다.

[01의 update 실측](../01-segments/#실측-같은-문서를-반복-update)에서 8%는 샤드의 삭제 표시 16,000건을 살아 있는 문서 200,000건으로 나눈 값입니다. 개별 세그먼트의 비율은 알 수 없습니다. 기준을 0으로 낮춘 뒤 삭제 표시는 사라졌지만 앞선 병합과 설정 변경의 효과를 분리할 수 없습니다.
`only_expunge_deletes`도 강제 병합입니다. [디스크 사용량 지침](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage)에 따라 쓰기가 끝난 index에서만 검토하세요. 쓰기가 계속되면 먼저 자연 병합 진행 상황과 디스크 여유를 확인하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**쓰기가 끝난 index에서만 force merge의 이득을 따져 보세요.**

첫 kNN 시험에서 평균은 3.4ms에서 3.1ms로 줄었지만 p99는 7ms에서 8ms로 늘었습니다. 쓰기가 끝났는지와 병합할 노드의 여유 공간부터 확인하세요. 쓰기가 재개되거나 디스크가 부족하면 미루고, 읽기 전용이라도 목표 지연 시간이 개선되는지 검증하세요.

</aside>

```mermaid
flowchart TD
    S["force merge를<br/>할까?"] --> W{"아직 쓰기나<br/>update가 들어오나?"}
    W -- 예 --> N1["강제 병합 보류<br/>자연 병합과 디스크 확인"]
    W -- 아니오 --> SS{"searchable snapshot으로<br/>넘길 예정인가?"}
    SS -- 예 --> I1["ILM searchable_snapshot의<br/>기본 force merge에 맡긴다"]
    SS -- 아니오 --> G{"오래 두고 자주 검색하나?<br/>(warm 보관, kNN index)"}
    G -- 아니오 --> N2["하지 않아도 된다"]
    G -- 예 --> D{"노드 여유 디스크 ≥<br/>shard 크기 x 3 x<br/>force_merge pool 크기?"}
    D -- 예 --> F["읽기 전용에서 비용과 효과를 비교<br/>필요할 때만 실행"]
    D -- 아니오 --> N3["디스크부터 확보"]
```

| 상황 | 권장 |
| --- | --- |
| 로그, 메트릭 data stream | ILM에서 rollover 뒤 warm phase `forcemerge`, 또는 searchable snapshot action의 기본 force merge. hot phase에서 수동으로 하지 않는다 |
| 업데이트가 잦은 index | 쓰기 중에는 자연 병합과 삭제 문서 추이를 확인하고, 쓰기가 끝난 뒤에만 강제 병합을 검토 |
| 처음 대량 적재 후 검색만 하는 index(kNN 포함) | 검색이 없어도 될 때만 새로 고침을 끄고 원본을 다시 적재할 수 있을 때만 일시적으로 복제본을 0으로 설정. [적재 후 설정 복구](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)와 사본 할당을 확인한 뒤 필요할 때만 병합 |
| 디스크 사용률이 이미 높은 노드 | force merge 전에 여유 공간부터 계산. merge는 flood stage 근처에서 새로 시작하지 않으므로 merge가 밀리기 시작하면 indexing도 같이 느려진다 |
| merge 때문에 indexing이 느린지 의심될 때 | `indexing.throttle_time_in_millis`, `merges.current`, `merges.total_throttled_time_in_millis`를 같이 본다. refresh 주기를 늘리고 bulk 크기를 조정하는 것부터 해 본다 |

디스크 사용률과 여유 공간의 방향을 구분하세요. 로컬 9.5.5에서 새 병합에 필요한 여유 공간이 부족해지자 `_forcemerge` 요청이 대기했고 5초마다 경고가 남았습니다. [실험 F의 설정 예시](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console)는 허용하는 **사용률**을 95%에서 99%로 올리고 여유 공간 상한도 바꿉니다. 두 설정을 함께 완화했으므로 어느 하나의 효과를 분리할 수 없습니다. 운영 노드에서 이 값을 따라 하면 디스크가 가득 찰 위험이 커집니다. 쓰기를 마치고 여유 공간을 확보한 뒤 병합하세요.

한 노드의 `force_merge` 스레드 풀 크기는 동시 작업 수의 상한입니다. 가장 큰 shard 크기의 3배에 풀 크기를 곱하면 모든 작업이 가장 큰 shard를 처리한다고 가정한 보수적인 공간 예산을 얻습니다. 예를 들어 풀 크기 2, shard 50GB라면 300GB입니다. 실제 추가 사용량은 동시 작업 수와 segment 구성에 따라 달라집니다. 다른 쓰기에 필요한 공간은 따로 남겨 두세요.

## 참고 문서

- [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)
- [Merge resource limits settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)
- [Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)
- [ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)
- [ILM searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
- Elasticsearch PR, 이슈: [PR #92684](https://github.com/elastic/elasticsearch/pull/92684), [PR #94134](https://github.com/elastic/elasticsearch/pull/94134), [elasticsearch#159981](https://github.com/elastic/elasticsearch/issues/159981)
- Lucene 이슈: [lucene#16701](https://github.com/apache/lucene/issues/16701)
- Elasticsearch 9.5.5 소스: [`MergePolicyConfig.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java), [`IndexShard.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java), [`ThreadPoolMergeScheduler.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/ThreadPoolMergeScheduler.java), [`ThreadPoolMergeExecutorService.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/ThreadPoolMergeExecutorService.java), [`Engine.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/Engine.java)
- Lucene 10.5.1 소스: [`TieredMergePolicy.java`](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java), [`LogMergePolicy.java`](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/LogMergePolicy.java)
