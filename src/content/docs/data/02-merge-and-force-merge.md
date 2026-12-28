---
title: "Elasticsearch force merge 실행 조건과 디스크 여유 공간"
description: "늦게 도착한 로그까지 모두 기록한 뒤 shard별 임시 공간과 검색 지연 목표를 기준으로 force merge 여부를 정합니다."
related:
  - data/01-segments
  - operations/04-disk-full
  - data/05-tiers-and-retention
sidebar:
  label: 02. Merge와 force merge
  order: 2
tags: [storage, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

밤마다 전날 로그를 담은 index의 segment를 shard당 하나로 합치자는 제안이 나왔습니다. 새 로그는 rollover 이후 다음 index로 넘어갔지만, 누락된 로그는 여전히 전날 index에 씁니다. 이때 강제 병합(force merge)을 예약해도 될까요?

:::note[기준과 전제]
2026년 12월 28일 공식 문서와 보관 자료를 대조했습니다. [정책과 검색 지연 비교](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge)는 Elastic Cloud Hosted 9.5.5, [목표 segment 수 비교](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets)는 자체 구축 Elasticsearch 9.6.0 Basic에서 진행했습니다. [강제 병합 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)는 Elastic Stack의 정식 기능이며 [Elastic Cloud Serverless에서는 사용할 수 없습니다](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed). 보안이 켜져 있으면 대상 index에 `maintenance` 권한이 필요합니다. 별도로 쓴 [쓰기 차단 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-add-block)에는 `manage` 권한이 필요합니다. 로컬 시험에서는 보안을 껐으므로 권한 요건은 API 문서를 따랐습니다.
:::

[핵심 판단](#key-takeaway)

## Merge가 하는 일

Elasticsearch는 [shard 안의 segment](../01-segments/)를 더 큰 segment로 다시 씁니다. [자동 병합](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)으로 검색할 segment 수가 줄고 삭제 문서가 차지하던 공간도 일부 회수할 수 있습니다. 보존해야 하는 [변경 이력](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention)이 남을 수 있어 삭제 건수만으로 회수할 바이트를 계산할 수는 없습니다.

## Merge policy는 두 가지다

병합 정책은 함께 다시 쓸 segment를 고릅니다. [설정 문서](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)에서 `index.merge.policy.type`이 기본값 `unset`이면 Stack 9.0~9.6에서는 `@timestamp`가 판정 기준입니다. 문서에 함께 나온 data stream과 index 모드 기준은 이번 두 실험의 버전에 해당하지 않습니다. 설정을 바꾸면 다음에 shard를 시작할 때 반영됩니다.

[9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java)의 엔진 구성 코드는 그 시점의 mapping을 조회합니다. [9.5.5의 판정 코드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java)와 [9.6.0의 판정 코드](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java)에서 `@timestamp`는 날짜 필드여야 하고 범위 검색을 지원하는 구조도 있어야 합니다(`hasPoints()` 또는 `hasDocValuesSkipper()`). 첫 문서를 넣을 때 mapping이 생겼다면 현재 mapping만으로 처음 선택된 정책을 알 수 없습니다.

| 자동 병합 정책 | 선택 방식 | 기본 크기 설정 |
| --- | --- | --- |
| `tiered` (TieredMergePolicy) | 이웃하지 않은 segment도 선택 가능. 갱신과 삭제가 잦을 때 검토 | 5 GB |
| `time_based` (LogByteSizeMergePolicy) | 이웃한 segment만 선택. 주로 시간순으로 추가할 때 검토 | 100 GB |

[9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)의 `MergePolicyConfig`에서 확인한 자동 병합 기본값입니다. 이 값으로 강제 병합 후의 크기나 특정 segment의 병합 시점을 예측할 수 없습니다.

<span id="같은-문서가-몇-번-병합됐나"></span>

### 병합에 참여한 누적 문서 수

[기존 적재 코드](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js)로 합성 로그 100만 건을 2,000건씩 넣었습니다. refresh 간격은 1초, primary shard는 하나이며 replica는 없었습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)와 [두 번째 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run2.json)의 `merges.total_docs`는 병합에 들어간 문서를 누적한 값입니다. 같은 문서도 다시 병합되면 또 셉니다.

| 생성 시 mapping | 1회차 누적 문서 | 2회차 누적 문서 | 검색 가능한 segment 수(1회 / 2회) |
| --- | ---: | ---: | ---: |
| `@timestamp` | 796,000 | 775,188 | 19 / 21 |
| `ts` | 2,458,193 | 1,822,110 | 5 / 10 |

[두 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/D_policy.csv)에서 `ts` 쪽은 검색할 segment가 적었지만 병합에 참여한 누적 문서 수는 `@timestamp` 쪽의 3.09배와 2.35배였습니다. 회차 간 배율 차이는 약 0.74입니다. 이 값으로 처리 시간이나 물리적 쓰기량의 배수를 알 수 없습니다. 정책명은 설정과 코드에서 추론했습니다. 동적 mapping 사례는 다른 필드의 구조도 달라져 이 비교에서 뺐습니다.

## Merge가 indexing을 늦추는 조건

[병합 스케줄러](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)는 작은 작업을 우선하고 디스크 입출력 속도를 조절합니다. 병합이 계속 밀리면 해당 shard의 색인도 제한합니다. [노드의 디스크 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)을 계산할 때는 작업에 필요한 예상 임시 공간도 들어갑니다. 기준을 넘으면 새 병합이 기다리지만 이미 시작한 병합은 계속됩니다.

`GET my-index-000001/_stats/merge,indexing?level=shards`로 [shard 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)를 두 번 읽으세요. 두 번 모두 같은 primary나 같은 replica를 비교해야 합니다. 조회에는 index의 `monitor` 권한이 필요합니다. `merges.current`는 진행 중인 수입니다. 이 값만으로 병합이 밀렸는지 알 수 없습니다. `merges.total_throttled_time_in_millis`는 병합이, `indexing.throttle_time_in_millis`는 색인이 제한된 누적 시간입니다. 후자도 늘고 처리량이 떨어지면 디스크 여유와 병합 대기를 확인하세요. shard 이동으로 통계가 초기화되면 새 기준점을 잡습니다.

[과거 실험의 설정 예시](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/expunge-by-policy.console)에서는 허용 디스크 사용률을 99%로 **올리고** 여유 공간 상한도 바꿨습니다. 두 효과를 분리할 수 없습니다. 운영에서는 기준을 완화하기 전에 [공간을 확보하세요](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage).

## Force merge

### 하면 안 되는 때

전날 index에 누락된 로그를 계속 쓴다면 야간 작업을 미루세요. [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)으로 아주 큰 segment가 생기면 이후 갱신과 삭제로 남은 이전 버전이 자동 병합에서 오래 정리되지 않을 수 있습니다. data stream을 지정하면 현재 쓰는 index까지 포함됩니다. 늦게 들어온 데이터와 재시도 대기열을 확인한 뒤 쓰기가 끝난 backing index만 이름으로 지정하세요.

`max_num_segments=1`이면 shard 크기의 최대 세 배에 해당하는 여유 공간이 필요할 수 있습니다. 예를 들어 50 GB shard 하나라면 해당 노드에 최대 150 GB의 여유 공간을 잡습니다. 같은 노드에서 동시에 처리할 다른 shard와 쓰기 작업의 공간은 별도입니다. [요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) 도중 연결이 끊겨도 병합은 이어집니다. `wait_for_completion=false`로 받은 작업 ID가 있으면 재요청 전에 진행 상태부터 확인하세요. 시작한 비동기 작업은 취소할 수 없습니다.

<span id="해도-되는-때"></span>

### 실행 전 확인할 조건

쓰기가 끝나고 여유 공간도 충분하면 오래 검색할 index의 복사본에서 먼저 비교하세요. 예를 들어 [근사 최근접 이웃 검색(kNN)](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)은 segment별로 벡터 그래프를 탐색할 수 있어 segment 수가 영향을 줍니다. 느린 요청까지 줄여야 한다면 검색 지연의 99번째 백분위수(p99)를 어디까지 낮출지, 검색 품질은 어느 수준까지 유지해야 할지 미리 정하세요.

index 수명 주기 관리(ILM)를 쓴다면 정책부터 읽으세요. [`forcemerge`](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)는 hot 또는 warm 단계에서 쓸 수 있고 hot에서는 `rollover`도 필요합니다. 이동 중인 shard는 병합을 건너뛸 수 있습니다. [segment API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)로 shard별 결과를 확인하세요. 조회에는 index의 `monitor` 권한이 필요합니다.

[자체 구축 구독표](https://www.elastic.co/subscriptions)에서 일반 스냅샷과 [검색 가능한 스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)을 구분하세요. 후자는 Enterprise 라이선스가 필요합니다. [`searchable_snapshot`](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)은 기본적으로 전환 직전의 데이터 계층에서 shard마다 segment 하나로 병합합니다. 9.2부터 기본 설정에서는 replica가 없는 복제 index에서 병합합니다. 앞선 ILM 작업이 이미 병합했다면 이 단계는 건너뜁니다. 일부 shard가 병합되지 않아도 다음 작업이 진행될 수 있으므로 완료 상태와 shard별 결과를 따로 확인하세요.

<span id="실측-force-merge-전후"></span>

### Force merge 전후의 실측값

#### 진행 중 디스크 사용량

[기존 Hosted 측정](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)은 노드 두 대에서 진행했습니다. 노드당 메모리 8 GB, JVM heap 4 GB, 가상 CPU 2개였습니다. [표본](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_peak_samples.csv)에서 primary shard의 `store` 최댓값을 시작 크기로 나눴습니다. 1 MB는 100만 바이트입니다.

| 대상 index | 시작 → 관측 최대 | 최대 / 시작 | 표본 수와 간격 |
| --- | --- | ---: | --- |
| [replica 없음](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json) | 478.3 → 1,416.5 MB | 2.96 | 51 · 278–315 ms |
| [다른 index, replica 하나](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) | 161.6 → 397.9 MB | 2.46 | 12 · 237–293 ms |

각 index를 한 번씩 관측했습니다. 2.96배는 시작 크기까지 포함한 primary shard의 관측 최대 크기입니다. 첫 행의 표시값으로 계산하면 증가분은 938.2 MB입니다. 표본 사이에 더 큰 정점이 있었을 수 있습니다. 이 두 표본으로 replica의 영향이나 노드에 필요한 최소 여유 공간을 정하지 마세요.

#### snapshot 증분

[스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 저장소에 있는 segment를 재사용합니다. [기존 세 건의 기록](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_snapshot.csv)에서 병합 전과 변경 없이 다시 찍었을 때는 두 번 모두 새로 복사한 파일이 없었습니다. 병합 후에는 파일 4개, 161.7 MB 전체가 새로 복사됐습니다. [별도 로컬 시험](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/editorial-103/snapshots) 두 회차에서는 이미 하나로 합친 뒤 같은 요청을 반복하자 다음 스냅샷의 증분이 모두 0바이트였습니다. 추가 복사량은 [스냅샷 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-status)의 `stats.incremental.size_in_bytes`로 확인합니다. 완료된 스냅샷은 shard마다 저장소를 읽으므로 필요한 스냅샷만 지정하세요. 조회에는 클러스터의 `monitor_snapshot` 권한이 필요합니다. 청구액을 알려면 보존 기간과 요금도 필요합니다.

#### 줄어든 용량

[기존 기록](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)에서 삭제 표시가 없던 두 index의 크기는 163.2 MB에서 161.7 MB로, 478.3 MB에서 471.5 MB로 줄었습니다. 시작 크기 대비 감소율은 각각 약 0.9%, 1.4%입니다. 반대로 [벡터 실험](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) 첫 회차에서는 49.2 MB에서 50.9 MB로 늘었습니다. segment 수만으로 절감량을 예측하지 마세요.

### 병합 직후 통계가 그대로라면

[로컬 비교](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets)에서는 매회 새 노드를 띄웠습니다. `max_num_segments`는 목표 상한입니다. 먼저 2로, 다음에는 1로 설정해 각 조건을 별도 index에서 확인했습니다. 각각 primary shard 하나에 replica 없이 정수 1부터 6까지 한 건씩 넣고 매번 refresh했습니다. 두 조건 모두 쓰기를 차단하고 flush한 뒤 병합했습니다. 아래 요청은 목표가 2인 시험용 index에서 사용한 절차입니다.

```console
POST target-2/_forcemerge?max_num_segments=2
GET target-2/_segments
GET target-2/_stats/docs,store,merge
```

[1회차](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run2.jsonl)에서 같은 결과가 나왔습니다. **목표를 2로 둔 index에서는 두 회차 모두 검색 가능한 segment가 6개에서 2개로 줄었습니다.** 목표가 1인 별도 index는 두 회차 모두 6개에서 1개로 줄었습니다. `.si` 파일 이름도 [segment 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)과 일치했습니다. 두 조건 모두 원래 정수 여섯 개가 그대로 검색됐습니다. 각 개수의 회차 간 차이는 0입니다.

그런데 primary shard의 `store.size_in_bytes`는 병합 전과 직후에 모두 24,964바이트였습니다. 이 값만 보고 병합을 다시 실행하지 마세요. 응답의 `_shards.failed`, shard별 segment 수와 검색 결과를 대조하세요. 실패한 shard가 있거나 검색한 문서가 예상과 다르면 완료 판단을 보류하세요. 용량은 나중에 통계를 다시 읽어 비교하세요. 이 시험에서는 이후의 크기와 검색 속도를 측정하지 않았습니다.

### 평균이 낮아져도 p99는 높아질 수 있다

[기존 kNN 코드](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js)는 384차원 합성 벡터 3만 건을 넣었습니다. `segments_per_tier`를 64로 설정하고 750건마다 refresh해 segment 40개를 만들었습니다. 예열 후 같은 query 200개를 실행했습니다(`k=10`, `num_candidates=100`). [회차별 요약](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json)의 평균은 서버가 응답한 `took`의 합을 200으로 나눠 소수 첫째 자리로 반올림한 값입니다. 이 코드에서 p99는 작은 값부터 정렬한 199번째 값입니다. 두 값 모두 낮을수록 빠릅니다.

| 회차 | 평균, 40개 → 1개 | p99, 40개 → 1개 | 병합 후 재조회 평균 / p99 |
| --- | --- | --- | --- |
| 1 | 3.4 → 3.1 ms | 7 → 8 ms | 3.1 / 6 ms |
| 2 | 4.2 → 3.1 ms | 8 → 6 ms | 3.0 / 7 ms |

[표시된 평균](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/E_knn.csv)은 0.3 ms와 1.1 ms 줄었습니다. p99는 첫 회차에 1 ms 늘고 두 번째에 2 ms 줄었습니다. 두 회차에서 모두 병합 전을 먼저 쟀고 query별 원본은 남아 있지 않아 백분위수를 다시 계산할 수 없습니다. 대형 index에서의 효과와 검색 품질도 확인하지 못했습니다. 운영에 적용하기 전에는 같은 query와 후보 수로 목표 백분위수와 정답 문서가 검색되는 비율을 함께 비교하세요.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**아직 쓰는 index는 강제 병합을 미루세요. 누락된 로그를 보충하거나 쓰기를 재개한 경우도 마찬가지입니다.**

쓰기 이력과 재시도 대기열부터 확인하세요. 쓰기가 끝났어도 해당 노드에 임시 공간이 부족하거나 ILM이 이미 병합을 맡고 있다면 수동 작업을 예약하지 마세요.

보관한 kNN 시험 요약을 보면, segment 40개로 시작한 첫 회차에서 평균 지연은 3.4 ms에서 3.1 ms로 줄었지만 p99는 7 ms에서 8 ms로 늘었습니다. p99 개선이 목표라면 이 결과로는 보류합니다. 같은 데이터의 복사본에서 목표 지연 시간과 검색 품질을 충족하고 스냅샷 증분도 감당할 수 있을 때만 진행하세요.

</aside>

```mermaid
flowchart TD
    A{"늦은 쓰기까지 끝났나?"} -- 아니오 --> B["보류하고 쓰기 경로 확인"]
    A -- 예 --> C{"노드에 여유 공간이 있나?"}
    C -- 아니오 --> D["먼저 공간 확보"]
    C -- 예 --> E{"ILM이 이미 처리하나?"}
    E -- 예 --> F["중복 실행 없이 shard별 결과 확인"]
    E -- 아니오 --> G["복사본에서 지연·검색 품질·스냅샷 증분 비교"]
```
