---
title: "Elasticsearch shard에서 Lucene segment가 만들어지고 사라지는 과정"
description: "새 문서가 검색되는 시점과 이전 버전의 공간이 회수되는 시점은 다릅니다. ID 조회와 검색이 다르면 refresh를, 용량이 줄지 않으면 병합과 파일 참조를 확인합니다."
related:
  - data/02-merge-and-force-merge
  - data/04-shards-and-bulk
  - operations/04-disk-full
sidebar:
  label: 01. Segment 생명주기
  order: 1
tags: [modeling, performance, storage]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

문서 한 건을 썼습니다. ID로 읽으면 나오는데 검색 결과에는 없습니다. 이번엔 검색에 나오지만 옛 문서가 차지하던 디스크 공간이 줄지 않습니다. 두 경우 모두 기다리면 될까요?

:::note[기준과 전제]
2026년 12월 28일에 공식 문서와 12월 21일의 시험 기록을 대조했습니다. [자체 관리형 Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order)에서 주기 갱신을 끄고 작업 순서를 비교했습니다. 대량 적재와 반복 덮어쓰기 수치는 별도의 [Elastic Cloud Hosted 9.5.5 실험](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge)에서 가져왔습니다. index마다 primary shard 하나를 두고 replica를 두지 않았습니다. replica 한 개를 둔 조건은 따로 표시했습니다.
:::

[핵심 판단](#key-takeaway)

## Shard는 Lucene index다

shard 안에서 문서를 묶어 저장하는 단위가 segment입니다. [Lucene은 새 segment를 검색에 열 때](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) 전체 커밋을 기다릴 필요가 없습니다. 기본 [ID 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get)는 실시간으로 동작하므로 일반 검색에 아직 보이지 않는 문서도 읽을 수 있습니다.

[segment API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)에서 `search`는 검색에 쓰이는지, `committed`는 디스크에 커밋됐는지를 보여 줍니다. [CAT 출력](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-segments)에서는 검색 열이 `searchable`입니다. shard와 복사본을 맞춰 두 열을 함께 읽으세요. 하나의 segment가 양쪽에 속할 수도, 어느 쪽에도 속하지 않을 수도 있습니다.

보안이 켜진 환경에서는 대상 index의 ID 조회에 `read`, segment와 통계 조회에 `monitor` 권한이 필요합니다. CAT에는 클러스터 `monitor`도 필요합니다. 아래 격리 시험은 보안을 끄고 진행했습니다.

## 문서 하나가 검색되기까지

[refresh](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh)는 최근 변경을 검색에 보이게 합니다. [flush](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-flush)는 Lucene 커밋을 수행하고 새 트랜잭션 로그(translog) 세대를 시작합니다. [기본 내구성 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog)인 `request`에서는 primary shard와 할당된 모든 replica가 translog를 동기화하고 커밋해야 쓰기 성공을 응답합니다. 이때 Lucene 커밋까지 끝났다는 뜻은 아닙니다.

명시적으로 refresh나 flush를 요청하려면 대상 index의 `maintenance` 권한이 필요합니다. 다음 그림은 주기 갱신을 끈 시험에서 같은 문서 두 건을 쓴 뒤 관찰한 순서입니다.

```mermaid
flowchart TD
    A["두 문서 쓰기"] --> B["refresh 먼저"]
    A --> C["flush 먼저"]
    B --> D["검색 2건, 커밋 0개"]
    C --> E["검색 0건, 커밋 1개"]
    D -->|flush| F["검색 2건, 커밋 1개"]
    E -->|refresh| F
```

### 먼저 실행한 작업이 바꾼 것

두 index에 `refresh_interval: -1`을 설정하고 ID 1과 2에 각각 정수 1과 2를 썼습니다. 한쪽은 refresh, 다른 쪽은 flush부터 실행했습니다. 각 단계에서 ID 1 조회, 검색, segment 조회, [primary shard 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats) 조회를 차례로 했습니다. 이 값들은 서로 다른 시점에 읽었고 GET 자체가 내부 상태에 영향을 줄 수 있습니다.

[첫 회차](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run1.jsonl)와 [둘째 회차](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run2.jsonl)는 매번 새 노드에서 버전과 구독 조회를 포함해 요청과 응답을 50쌍씩 기록했습니다. 예비 두 회차는 설정 조회 결과가 비어 있어 제외했습니다. 조회에서 `flat_settings=true`를 뺀 뒤 두 회차를 새로 진행했습니다. 아래 수치는 두 회차에서 같았습니다.

검색 요청은 `size=0`이므로 일치한 문서 수는 `hits.total.value`에서 읽었습니다. 두 회차 모두 `relation`이 `eq`였습니다. 미커밋 작업 수는 primary shard의 `translog.uncommitted_operations`입니다. 커밋은 아래 표에서 Lucene 커밋을 뜻합니다.

| 관측 시점 | 검색 건수 / 미커밋 작업 수 | segment 수, 검색용 / 커밋 |
| --- | ---: | ---: |
| 쓰기 직후 | 0 / 2 | 0 / 0 |
| refresh만 실행 | 2 / 2 | 1 / 0 |
| flush만 실행 | 0 / 0 | 0 / 1 |
| 두 작업 모두 실행, 순서 무관 | 2 / 0 | 1 / 1 |
| ID 1 교체 후 refresh | 2 / 1 | 2 / 1 |

쓰기 직후 검색용과 커밋된 segment 수가 모두 0이었지만 목록은 비어 있지 않았습니다. 문서 두 건을 담은 segment 하나가 있었고 `search`와 `committed`는 모두 false였습니다.

모든 단계에서 ID 1을 읽을 수 있었습니다. flush만 실행한 쪽은 미커밋 작업이 0건이어도 검색 결과가 0건이었습니다. 반대로 refresh만 실행한 쪽은 미커밋 작업이 2건이어도 두 문서가 모두 검색됐습니다. 커밋 여부만으로 검색 가능 여부를 판단하면 두 경우 모두 놓칩니다. 기본 설정에서 문서가 검색될 때까지 걸리는 시간이나 장애 복구 시간은 측정하지 않았습니다.

### refresh와 search idle

[일반 Stack의 기본 주기](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)는 1초입니다. `index.refresh_interval`을 명시하지 않고 shard가 기본 30초 동안 검색이나 GET을 받지 않으면 백그라운드 갱신을 쉽니다. 반영할 변경이 남아 있다면 다음 검색이 그 shard의 갱신을 기다립니다. `1s`를 명시하면 이 최적화가 꺼집니다.

- 쓰기 응답을 받자마자 검색해야 한다면 [`refresh=wait_for`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter)를 검토하세요. 보통 다음 갱신까지 응답을 기다립니다. 주기가 `-1`이면 다른 동작이 갱신을 일으킬 때까지 대기가 끝나지 않을 수 있습니다. shard의 대기 한도에 도달한 상태에서 새 요청이 강제로 갱신을 일으키면 응답에 `forced_refresh: true`가 표시됩니다.
- 검색을 미룰 수 있는 [대량 적재](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)라면 `-1`을 시험하고 끝나면 기존 설정을 복원하세요. Elastic Cloud Serverless의 기본값은 `5s`이고 `-1` 또는 `5s` 이상을 지정할 수 있습니다.

### 버퍼와 커밋

자체 운영 환경에서 [색인 버퍼](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings)는 노드의 shard가 공유합니다. 기본은 heap의 10%이며 비율로 설정했을 때 기본 하한은 `48mb`입니다. 9.5.5의 [메모리 관리 코드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/indices/IndexingMemoryController.java)는 메모리 압박이 있을 때 shard를 순환하며 버퍼 쓰기를 요청합니다. [엔진](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/InternalEngine.java)은 대기 중인 segment를 쓰거나 버전 정보에 쓰인 메모리를 회수하기 위해 내부 갱신이나 flush를 할 수 있습니다. 내부 갱신만으로 일반 검색에 보인다고 판단하면 안 됩니다.

[9.6.0 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)에서 네 index의 기본값을 확인했습니다. translog의 flush 크기 기준은 `10gb`, 시간 기준은 `1m`, 동기화 주기는 `5s`였습니다. [9.5.5의 시간 기준](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/IndexSettings.java)도 1분입니다. 이 값만으로 특정 flush의 원인을 알 수 없습니다. 두 회차의 기본 내구성은 `request`였습니다. `async`로 바꾸면 마지막 동기화 뒤 성공을 응답한 작업도 장애로 잃을 수 있습니다.

작은 파일을 묶는 compound 형식은 9.5.5에서 [새 segment를 쓸 때 기본으로 사용](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/EngineConfig.java)하고 [병합 설정](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)의 `index.compound_format` 기본값은 `1gb`입니다. 실제 값은 segment별 `compound`를 확인하세요.

<span id="실측-refresh_interval에-따라-segment가-어떻게-생기나"></span>

### refresh_interval에 따른 segment 생성 실측

2026년 11월 25일 Hosted 9.5.5의 hot 노드 두 대에서 진행한 [실험 A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/lab.js)입니다. 노드당 메모리 8GB, heap 4GB, vCPU 2개였습니다. 각 조건에서 같은 시드로 만든 합성 로그 100만 건을 2,000건씩 보냈습니다. 주기를 지정하지 않은 조건만 적재 전에 40초를 기다렸으므로 유휴 상태도 달랐습니다.

아래는 [첫 회차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json)와 [둘째 회차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw_run2.json)의 저장된 요약입니다. 적재를 마치고 15초 기다린 뒤 수동 갱신 전에 읽은 값입니다. MB는 100만 바이트입니다.

100만 건을 보냈다고 해서 표를 읽은 시점의 문서 통계까지 모두 100만 건이었던 것은 아닙니다. 수동 갱신 전 primary shard의 `docs.count`는 주기 미설정에서 968,000건과 972,000건, `-1`에서 741,901건과 744,000건이었습니다. `1s`와 `30s`에서는 두 회차 모두 100만 건이었습니다. 수동 갱신 뒤에는 네 조건 모두 100만 건으로 집계됐습니다. 갱신 전 통계만으로 누락을 판단하거나 문서당 저장 비용을 비교하지 마세요.

| 주기와 회차 | segment 수, 검색용 / 커밋 | primary shard 용량(MB) |
| --- | ---: | ---: |
| 미설정 1회차 | 0 / 3 | 159.9 |
| 미설정 2회차 | 0 / 3 | 160.1 |
| `1s` 1회차 | 19 / 27 | 218.0 |
| `1s` 2회차 | 21 / 27 | 216.4 |
| `30s` 1회차 | 4 / 2 | 161.6 |
| `30s` 2회차 | 4 / 2 | 161.6 |
| `-1` 1회차 | 0 / 1 | 148.3 |
| `-1` 2회차 | 0 / 1 | 148.3 |

[비교표](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/A_refresh.csv)의 외부 갱신 누계(`refresh.external_total`)는 두 회차 모두 미설정과 `-1`에서 2회, `30s`에서 5회였습니다. `1s`에서는 각각 83회와 84회였습니다. 병합 누계는 두 회차 모두 `1s`에서만 2회이고 나머지는 0회였습니다. 적재 전 값이 없어 외부 갱신 2회가 모두 초기화 때 일어났는지는 알 수 없습니다.

primary shard 용량은 `1s`가 `30s`보다 첫 회차에 35.0%, 둘째 회차에 33.9% 컸습니다. 반올림 전 바이트 차이를 각 회차의 `30s` 값으로 나눴습니다. 적재 직후의 이 차이를 장기 보관 비용에 그대로 적용할 수 없습니다.

### commit point가 잡고 있는 파일

첫 회차의 `1s` 목록에는 segment 45개가 있었습니다. 검색용 19개와 커밋된 27개를 더하면 46개이므로 적어도 하나는 양쪽에 속합니다. 이후 flush 뒤에는 목록에 19개가 남았고 primary shard 용량은 163.2 MB였습니다. 둘째 회차에는 같은 시점의 기록이 없어 감소량을 반복 확인할 수 없습니다. 용량 감소 전부를 flush의 효과로 볼 수도 없습니다.

[9.5.5 저장소 통계](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/store/Store.java)의 기본 캐시 주기는 10초입니다. 같은 복사본에서 병합과 커밋 상태를 맞춰 다시 읽으세요. [시점 고정 검색(PIT)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time)이 이전 segment를 참조하고 있으면 병합이 끝나도 파일이 남습니다.

이 비교에서 PIT를 열고 닫아 회수량을 재지는 않았습니다. PIT가 열려 있다는 사실만으로 이번 용량 차이의 원인을 확정할 수 없습니다.

<span id="실측-저장-공간은-어디에-쓰이나"></span>

### 저장 공간의 용도별 실측

실험 A에서 주기 갱신을 끈 index의 [첫 회차 분석](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json)에는 저장 필드 105.3 MiB, 역색인 32.0 MiB, doc values 8.1 MiB, points 6.7 MiB, norms 1.0 MiB가 기록됐습니다. 1 MiB는 1,048,576바이트입니다. 다섯 항목의 합 160,450,378바이트 중 저장 필드가 68.8%입니다.

[`_disk_usage`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)는 실험 기능이며 비용이 커서 `run_expensive_tasks=true`가 필요합니다. 기본적으로 분석 전에 flush가 일어납니다. 앞의 9.6.0 순서 시험에서도 index마다 마지막에만 이 요청을 보냈습니다. 함께 압축된 필드별 크기는 추정치입니다. `_source` 추정량을 절감액으로 잡기 전에 [같은 데이터를 다시 색인해 비교](../03-storage-footprint/)하세요.

## 삭제와 update

[segment](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)는 기록된 내용을 제자리에서 수정하지 않습니다. [Update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update)도 내용이 바뀐 문서를 다시 색인합니다. 위 9.6.0 시험에서는 `PUT`으로 ID 1의 값을 1에서 3으로 교체하면서 `refresh=true`를 지정했습니다. 두 회차의 두 경로 모두 GET은 값 3을 돌려줬습니다. primary shard의 현재 문서는 2건 그대로였고 삭제 표시는 1건이었습니다. 교체로 검색용 segment는 1개에서 2개가 됐지만 파일이 언제 회수되는지는 측정하지 않았습니다.

[변경 이력 보존](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention)을 위해 Elasticsearch는 삭제한 문서의 정보를 남길 수 있습니다. 9.5.5의 [내부 필드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/common/lucene/Lucene.java)는 `__soft_deletes`입니다. 이력을 보존하는 임대 기록(retention lease)의 기본 만료 기간은 12시간입니다. 갱신될 수 있으므로 12시간 뒤 공간이 돌아온다는 약속은 아닙니다.

### 실측: 같은 문서를 반복 update

Hosted 9.5.5 실험 B에서는 20만 건을 적재한 뒤 같은 ID로 다섯 번 덮어썼습니다. [replica 없음](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update.csv)과 [replica 한 개](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update_replica1.csv)는 각각 한 번씩 실행한 다른 조건입니다. 표의 삭제 표시와 용량은 모두 primary shard 기준입니다. 두 조건의 차이만으로 replica의 영향을 분리할 수 없습니다.

| 시점 | replica 없음, 삭제 표시 / MB | replica 한 개, 삭제 표시 / MB |
| --- | ---: | ---: |
| 처음 | 0 / 31.6 | 0 / 31.6 |
| 첫 덮어쓰기 | 200,000 / 62.8 | 0 / 91.6 |
| 다섯 번째 | 16,000 / 86.8 | 34,000 / 98.5 |
| `only_expunge_deletes` | 16,000 / 34.1 | 10,000 / 33.1 |
| `expunge_deletes_allowed`를 0으로 바꾸고 재실행 | 0 / 31.5 | 0 / 31.6 |

replica가 없을 때 첫 덮어쓰기 후 용량은 원본 바이트 기준 약 1.99배였습니다. 이후 삭제 표시가 16,000건으로 같아도 용량은 86.8 MB에서 34.1 MB로 줄었습니다. 두 번째 정리는 첫 번째 정리 뒤에 이어서 실행했습니다. 같은 시작 상태가 아니므로 설정 하나의 효과로 해석하지 마세요. [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)은 쓰기가 끝난 index에서만 검토하고, 실제 적용 조건은 [다음 글](../02-merge-and-force-merge/)에서 확인하세요.

:::note[정정 · 2026년 12월 21일]
16,000을 살아 있는 문서 200,000으로 나누면 8%입니다. 삭제 표시까지 포함한 shard 전체에서의 비중은 16,000 / 216,000으로 약 7.41%입니다. 둘 다 개별 segment의 삭제 비율이 아닙니다. 당시 segment별 분모가 남아 있지 않아 병합에서 빠진 이유를 확정할 수 없습니다.
:::

[별도의 9.6.0 평가판 실험](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/deletes)에서는 10건 중 2건을 지우고 갱신했을 때 두 회차 모두 `_count`는 8건, primary shard의 `docs.deleted`는 4였습니다. 삭제 요청 건수는 요청 기록에서 확인하세요. 이 통계만으로 요청 수나 다음 병합 시점을 추정할 수 없습니다.

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**새 문서가 검색되는 시점과 이전 버전의 공간이 회수되는 시점은 따로 조사하세요.**

ID 조회만 성공하면 같은 index의 갱신 주기와 검색 조건부터 확인하세요. 격리 환경에서 refresh 뒤에도 검색되지 않으면 query와 대상 index를 다시 확인하세요.

새 문서가 검색돼도 병합이 끝나지 않았거나 이전 파일을 참조하는 시점 고정 검색(PIT)이 있으면 공간이 바로 돌아오지 않을 수 있습니다. 같은 shard 복사본에서 병합 전후 용량과 삭제 표시를 비교하고 PIT와 변경 이력 보존 상태를 확인하세요. 삭제 표시만으로 회수 시점을 예상하거나 쓰기 중인 index를 강제로 병합하지 마세요.

</aside>

| 먼저 풀 문제 | 확인과 조치 |
| --- | --- |
| ID 조회만 성공 | 대상 index, ID와 검색 시각을 기록합니다. 같은 조건에서 refresh 전후의 일치 건수를 비교합니다. flush 성공으로 검색 여부를 판정하지 않습니다. |
| 문서 수는 그대로인데 용량 증가 | 같은 복사본에서 용량을 읽은 시각과 병합·커밋 상태를 함께 기록합니다. `docs.deleted`만 보고 삭제 요청 수나 공간이 돌아올 시점을 정하지 않습니다. |
