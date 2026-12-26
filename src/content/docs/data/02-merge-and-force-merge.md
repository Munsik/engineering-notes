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

야간 작업으로 로그 인덱스의 세그먼트를 샤드마다 하나로 합치자는 제안이 나왔습니다. 새 로그는 이미 다음 인덱스로 넘어가지만 어제 빠진 기록은 여전히 이전 인덱스에 씁니다. 이때도 강제 병합(force merge)을 예약해도 될까요?

:::note[기준과 전제]
2026년 12월 21일에 확인했습니다. [기존 실험](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge)은 Elastic Cloud Hosted 9.5.5, [새 실험](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets)은 자체 관리형 Elasticsearch 9.6.0 Basic입니다. [강제 병합 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)는 Elastic Stack의 정식 기능이며 [Elastic Cloud Serverless에서는 사용할 수 없습니다](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed). 보안이 켜져 있으면 대상 인덱스에 `maintenance` 권한이 필요합니다. 실험에서 별도로 쓴 [쓰기 차단 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-add-block)에는 `manage` 권한이 필요합니다.
:::

[핵심 판단](#key-takeaway)

## Merge가 하는 일

[샤드 안에 쌓인 세그먼트](../01-segments/)를 더 큰 세그먼트로 다시 쓰는 작업이 병합입니다. [자동 병합](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)으로 검색할 세그먼트 수가 줄고 삭제 문서의 공간을 회수할 수도 있습니다. 아직 보존해야 하는 [변경 이력](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention)이 남을 수 있어 삭제 건수만으로 회수할 바이트를 계산할 수는 없습니다.

## Merge policy는 두 가지다

병합 정책은 어떤 세그먼트를 함께 쓸지 정합니다. [정책 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)에서 `index.merge.policy.type`이 기본값 `unset`이면 **Stack 9.0부터 9.6까지**에서는 `@timestamp`가 판정 기준입니다. 같은 문서에 있는 데이터 스트림과 인덱스 모드 기준을 이 실험에 적용하면 안 됩니다. 설정을 바꿔도 샤드가 다음에 시작될 때 적용됩니다.

[9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java)의 소스에서 엔진을 구성할 때 매핑을 조회합니다. [9.5.5의 판정 코드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java)와 [9.6.0의 판정 코드](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java)는 이름만 보지 않습니다. `@timestamp`가 날짜 필드이고 범위 검색에 쓰이는 인덱스 구조가 있어야 합니다(`hasPoints()` 또는 `hasDocValuesSkipper()`). 첫 문서를 넣을 때 매핑이 생겼다면 현재 매핑만 보고 처음 선택된 정책을 단정하지 마세요.

| 자동 병합 정책 | 선택 방식 | 기본 크기 설정 |
| --- | --- | --- |
| `tiered` (TieredMergePolicy) | 이웃하지 않은 세그먼트도 선택 가능. 갱신과 삭제가 잦을 때 검토 | 5GB |
| `time_based` (LogByteSizeMergePolicy) | 이웃한 세그먼트만 선택. 주로 시간순으로 추가할 때 검토 | 100GB |

[9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)와 [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)의 `MergePolicyConfig`에서 확인한 자동 병합 기본값입니다. 강제 병합의 결과 크기를 제한하거나 특정 세그먼트가 곧 병합된다고 보장하는 수치가 아닙니다.

### 같은 문서가 몇 번 병합됐나

[기존 적재 코드](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js)는 합성 로그 100만 건을 2,000건씩 넣었습니다. 주기적 새로 고침 간격은 1초, 기본 샤드는 하나이며 복제본은 없었습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)와 [두 번째 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run2.json)의 `merges.total_docs`는 병합에 들어간 문서를 누적한 값입니다. 같은 문서도 다시 병합되면 또 셉니다.

| 생성 시 매핑 | 1회차 누적 문서 | 2회차 누적 문서 | 검색 가능한 세그먼트 수(1회 / 2회) |
| --- | ---: | ---: | ---: |
| `@timestamp` | 796,000 | 775,188 | 19 / 21 |
| `ts` | 2,458,193 | 1,822,110 | 5 / 10 |

[두 회차](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/D_policy.csv)에서 `ts` 쪽은 검색할 세그먼트가 적었지만 누적 문서 수는 `@timestamp` 쪽의 3.09배와 2.35배였습니다. 회차 간 배율 차이는 약 0.74입니다. 처리 시간이나 물리적 쓰기량의 배수가 아닙니다. 정책명은 설정과 코드에서 추론했습니다. 동적 매핑 사례는 다른 필드의 구조도 달라져 이 비율에서 뺐습니다.

## Merge가 indexing을 늦추는 조건

[병합 스케줄러](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)는 작은 작업을 우선하고 디스크 입출력 속도를 조절합니다. 병합이 계속 밀리면 해당 샤드의 색인도 제한합니다. [노드의 디스크 기준](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)을 계산할 때는 작업에 필요한 예상 임시 공간도 들어갑니다. 기준을 넘으면 새 병합이 기다리지만 이미 시작한 병합은 계속됩니다.

`GET my-index-000001/_stats/merge,indexing?level=shards`로 [같은 샤드 복사본의 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)를 두 번 읽으세요. `merges.current`는 진행 중인 수입니다. 0보다 크다고 밀린 것은 아닙니다. `merges.total_throttled_time_in_millis`는 병합이, `indexing.throttle_time_in_millis`는 색인이 제한된 누적 시간입니다. 후자도 늘고 처리량이 떨어지면 디스크 여유와 병합 대기를 확인하세요. 샤드가 이동해 통계가 초기화되면 새 기준점을 잡습니다.

[과거 실험의 설정 예시](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/expunge-by-policy.console)에서는 허용 디스크 사용률을 99%로 **올리고** 여유 공간 상한도 바꿨습니다. 두 효과를 분리할 수 없습니다. 운영에서는 기준을 완화하기 전에 [공간을 확보하세요](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage).

## Force merge

### 하면 안 되는 때

어제 기록을 계속 보충한다면 야간 작업을 미루세요. [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)으로 아주 큰 세그먼트가 생기면 이후 갱신과 삭제로 남은 이전 버전이 일반 병합에서 오래 정리되지 않을 수 있습니다. 데이터 스트림 이름으로 요청하면 쓰기 인덱스까지 포함한 백킹 인덱스가 대상입니다. 쓰기가 끝난 인덱스를 이름으로 지정하세요.

`max_num_segments=1`이면 샤드 크기의 **최대 세 배에 해당하는 여유 공간**이 필요할 수 있습니다. 50GB 샤드 하나라면 150GB를 예산으로 잡는 예입니다. 같은 노드에서 동시에 처리할 다른 샤드와 쓰기 작업의 공간은 별도입니다. [요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) 도중 연결이 끊겨도 작업은 계속되고 비동기 작업도 취소할 수 없습니다.

### 해도 되는 때

쓰기 경로가 닫히고 여유 공간도 충분할 때, 오래 검색할 인덱스 사본에서 먼저 비교하세요. 예를 들어 [근사 최근접 이웃 검색(kNN)](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)은 세그먼트별로 벡터 그래프를 탐색할 수 있어 세그먼트 수가 영향을 줍니다. 평균만 좋아져도 충분한지, 느린 요청까지 줄어야 하는지 먼저 정하세요.

인덱스 수명 주기 관리(ILM)를 쓴다면 정책부터 읽으세요. [`forcemerge`](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)는 hot 또는 warm 단계에서 쓸 수 있고 hot에서는 `rollover`도 필요합니다. 이동 중인 샤드는 건너뛸 수 있으니 [세그먼트 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)로 결과를 확인하세요.

[자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 일반 스냅샷과 [검색 가능한 스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)을 구분하세요. 후자는 Enterprise 라이선스가 필요합니다. [`searchable_snapshot`](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)은 기본적으로 직전 단계에서 하나로 병합합니다. 9.2부터 기본 동작은 복제본 없는 복제 인덱스에서 병합하는 것입니다. 앞선 ILM 작업이 이미 병합했다면 이 단계는 건너뜁니다. 수동 작업을 중복 예약하지 마세요.

### 실측: force merge 전후

#### 진행 중 디스크 사용량

[기존 Hosted 측정](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)은 노드 두 대에서 진행했습니다. 노드당 메모리 8GB, 힙 4GB, 가상 CPU 2개였습니다. [표본](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_peak_samples.csv)에서 기본 샤드의 `store` 최댓값을 시작 크기로 나눴습니다. 1MB는 100만 바이트입니다.

| 인덱스 | 시작 → 관측 최대 | 최대 / 시작 | 표본 수와 간격 |
| --- | --- | ---: | --- |
| [복제본 없음](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json) | 478.3 → 1,416.5 MB | 2.96 | 51 · 278–315 ms |
| [다른 인덱스, 복제본 하나](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) | 161.6 → 397.9 MB | 2.46 | 12 · 237–293 ms |

각각 한 번 측정했습니다. 두 배수는 기본 샤드의 총크기 비율입니다. 첫 사례에서 표시값의 차이는 938.2MB입니다. 표본 사이의 정점은 놓칠 수 있고 노드의 여유 공간과도 다른 지표입니다. 두 조건의 차이를 복제본 효과나 작업에 필요한 최소 여유 공간으로 해석하지 마세요.

#### snapshot 증분

[스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)은 저장소에 있는 세그먼트를 재사용합니다. [기존 세 번의 기록](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_snapshot.csv)에서 병합 전과 변경 없이 다시 찍었을 때는 두 번 모두 새로 복사한 파일이 없었습니다. 병합 후에는 파일 4개, 161.7MB 전체가 새로 복사됐습니다. [별도 로컬 시험](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/editorial-103/snapshots) 두 회차에서는 이미 하나로 합친 뒤 같은 요청을 반복하자 다음 스냅샷의 증분이 모두 0바이트였습니다. 완료된 [스냅샷 상태](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-status)의 `stats.incremental.size_in_bytes`로 실제 추가 전송량을 확인하세요. 청구액을 알려면 보존 기간과 요금도 필요합니다.

#### 줄어든 용량

[기존 기록](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json)에서 삭제 표시가 없던 두 인덱스의 크기는 163.2MB에서 161.7MB로, 478.3MB에서 471.5MB로 줄었습니다. 시작 크기 대비 감소율은 각각 약 0.9%, 1.4%입니다. 반대로 [벡터 실험](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) 첫 회차에서는 49.2MB에서 50.9MB로 늘었습니다. 세그먼트 개수로 절감량을 예측하지 마세요.

### 병합 직후 통계가 그대로라면

[새 실험](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets)에서 매회 새 노드에 같은 정수 여섯 개를 인덱스마다 한 건씩 넣고 매번 새로 고쳤습니다. 기본 샤드는 하나, 복제본은 없습니다. 두 인덱스 모두 쓰기를 차단하고 flush한 뒤 각각 목표를 2와 1로 정했습니다. 다음은 첫 번째 인덱스에 보낸 병합 요청과 확인 절차입니다.

```console
POST target-2/_forcemerge?max_num_segments=2
GET target-2/_segments
GET target-2/_stats/docs,store,merge
```

[1회차](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run2.jsonl)에서 같은 결과가 나왔습니다. **목표가 2인 인덱스는 두 회차 모두 검색 가능한 세그먼트가 6개에서 2개로 줄었습니다.** 목표가 1인 별도 인덱스는 두 회차 모두 6개에서 1개로 줄었습니다. `.si` 파일 이름도 [세그먼트 목록](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)과 일치했습니다. 두 조건 모두 원래 정수 여섯 개가 그대로 검색됐습니다. 각 개수의 회차 간 차이는 0입니다.

그런데 기본 샤드의 `store.size_in_bytes`는 병합 전과 직후에 모두 24,964바이트였습니다. 이 값만으로 실패라고 판단해 다시 실행하지 마세요. 먼저 샤드별 세그먼트와 검색 결과를 확인하고, 용량은 통계를 나중에 다시 읽어 비교하세요. 이 실험에서는 나중의 크기와 검색 속도를 측정하지 않았습니다.

### 평균이 낮아져도 p99는 높아질 수 있다

[기존 kNN 코드](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js)는 384차원 합성 벡터 3만 건을 넣었습니다. `segments_per_tier`를 64로 설정하고 750건마다 새로 고쳐 세그먼트 40개를 만들었습니다. 예열 후 같은 질의 200개를 실행했습니다(`k=10`, `num_candidates=100`). [회차별 요약](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json)의 평균은 서버가 응답한 `took`의 합을 200으로 나눠 소수 첫째 자리로 반올림한 값입니다. 이 코드에서 p99는 작은 값부터 정렬한 199번째 값입니다. 두 값 모두 낮을수록 빠릅니다.

| 회차 | 평균, 40개 → 1개 | p99, 40개 → 1개 | 병합 후 재조회 평균 / p99 |
| --- | --- | --- | --- |
| 1 | 3.4 → 3.1 ms | 7 → 8 ms | 3.1 / 6 ms |
| 2 | 4.2 → 3.1 ms | 8 → 6 ms | 3.0 / 7 ms |

[표시된 평균](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/E_knn.csv)은 0.3ms와 1.1ms 줄었지만 첫 회차 p99는 오히려 1ms 늘었습니다. 병합 전을 항상 먼저 쟀고 질의별 원본은 남아 있지 않아 백분위수를 다시 계산할 수 없습니다. 대형 인덱스에서의 효과와 검색 품질도 확인하지 못했습니다. 운영에 적용하기 전에는 같은 질의와 후보 수로 목표 백분위수와 정답 문서가 검색되는 비율을 함께 비교하세요.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**쓰기가 끝난 index에서만 force merge의 이득을 따져 보세요.**

첫 kNN 시험에서 평균은 3.4ms에서 3.1ms로 줄었지만 p99는 7ms에서 8ms로 늘었습니다. 쓰기가 끝났는지와 병합할 노드의 여유 공간부터 확인하세요. 쓰기가 재개되거나 디스크가 부족하면 미루고, 읽기 전용이라도 목표 지연 시간이 개선되는지 검증하세요.

</aside>

```mermaid
flowchart TD
    A{"늦은 쓰기까지 끝났나?"} -- 아니오 --> B["보류하고 쓰기 경로 확인"]
    A -- 예 --> C{"노드에 여유 공간이 있나?"}
    C -- 아니오 --> D["먼저 공간 확보"]
    C -- 예 --> E{"ILM이 이미 처리하나?"}
    E -- 예 --> F["중복 실행 없이 샤드별 결과 확인"]
    E -- 아니오 --> G["사본에서 목표 지연과 스냅샷 증분 비교"]
```
