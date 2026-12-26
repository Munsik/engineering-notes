---
title: "Elasticsearch shard에서 Lucene segment가 만들어지고 사라지는 과정"
description: "refresh는 새 문서를 검색할 수 있게 합니다. 삭제한 문서의 공간은 merge로 segment를 다시 쓰고 이전 파일을 참조하던 작업이 끝나야 회수됩니다."
related:
  - data/02-merge-and-force-merge
  - data/04-shards-and-bulk
  - operations/04-disk-full
sidebar:
  label: 01. Segment 생명주기
  order: 1
---

문서 한 건을 썼습니다. ID로 읽으면 나오는데 검색 결과에는 없습니다. 이번엔 검색에 나오지만 옛 문서가 차지하던 디스크 공간이 줄지 않습니다. 두 경우 모두 기다리면 될까요?

:::note[기준과 전제]
2026년 12월 21일에 [자체 운영 Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order)에서 작업 순서를 비교했습니다. 대량 적재와 덮어쓰기 수치는 별도의 [Elastic Cloud Hosted 9.5.5 실험](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge)에서 가져왔습니다. 실험용 인덱스는 기본 샤드 하나에 복제본이 없습니다. 복제본 한 개를 둔 경우는 따로 표시했습니다.
:::

[핵심 판단](#key-takeaway)

## Shard는 Lucene index다

샤드 안에는 여러 문서를 한 묶음으로 검색할 수 있게 만든 세그먼트(segment)가 있습니다. [Lucene은 새 세그먼트를 검색에 열 때](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) 전체 커밋을 기다릴 필요가 없습니다. 기본 [ID 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get)는 실시간으로 동작하므로 검색에 아직 보이지 않는 문서도 읽을 수 있습니다.

[세그먼트 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments)에서 `search`는 검색에 쓰이는지, `committed`는 디스크에 커밋됐는지를 보여 줍니다. [CAT 출력](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-segments)에서는 검색 열이 `searchable`입니다. 샤드와 사본을 맞춰 두 열을 함께 읽으세요. 하나의 세그먼트가 양쪽에 속할 수 있습니다.

## 문서 하나가 검색되기까지

[refresh](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh)는 최근 변경을 검색에 보이게 합니다. [flush](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-flush)는 Lucene 커밋을 수행하고 새 트랜잭션 로그(translog) 세대를 시작합니다. [기본 내구성 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog)인 `request`에서는 기본 샤드와 할당된 모든 복제본이 translog를 동기화하고 커밋해야 쓰기 성공을 응답합니다. 이때 Lucene 커밋까지 끝났다는 뜻은 아닙니다.

```mermaid
flowchart TD
    A[Write] --> B[Refresh first]
    A --> C[Flush first]
    B --> D[2 hits, 0 committed segments]
    C --> E[0 hits, 1 committed segment]
    D -->|Flush| F[2 hits, 1 committed segment]
    E -->|Refresh| F
```

### 먼저 실행한 작업이 바꾼 것

주기 갱신을 끄고(`refresh_interval: -1`) 두 인덱스에 각각 같은 두 문서를 썼습니다. 한쪽에서는 refresh를, 다른 쪽에서는 flush를 먼저 실행했습니다. 매 단계에서 ID 1을 조회한 뒤 검색 결과와 세그먼트, [기본 샤드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats)를 차례로 읽었습니다. 아래 값은 [첫 회차](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run1.jsonl)와 [두 번째 회차](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run2.jsonl)에서 모두 같았습니다.

| 관측 시점 | 검색 결과 | 검색용 세그먼트 | 커밋된 세그먼트 | Lucene 커밋에 아직 반영되지 않은 작업 |
| --- | ---: | ---: | ---: | ---: |
| 쓰기 직후 | 0 | 0 | 0 | 2 |
| refresh만 실행 | 2 | 1 | 0 | 2 |
| flush만 실행 | 0 | 0 | 1 | 0 |
| 두 작업 모두 실행, 순서 무관 | 2 | 1 | 1 | 0 |

모든 단계에서 ID 1을 읽을 수 있었습니다. 마지막 열은 `translog.uncommitted_operations`입니다. 값이 0이어도 flush만 실행한 쪽의 검색 결과는 0건이었습니다. 반대로 2여도 두 문서가 검색됐습니다. 이 실험에서는 장애 복구 시간이나 기본 설정의 검색 지연을 측정하지 않았습니다.

### refresh와 search idle

[일반 Stack의 기본 주기](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)는 1초입니다. `index.refresh_interval`을 명시하지 않고 샤드가 기본 30초 동안 검색이나 GET을 받지 않으면 백그라운드 갱신을 쉽니다. 반영할 변경이 남아 있다면 다음 검색이 그 샤드의 갱신을 기다립니다. `1s`를 명시하면 이 최적화가 꺼집니다.

- 쓰기 직후 검색에 보여야 한다면 [`refresh=wait_for`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter)를 검토하세요. 다음 갱신을 기다리므로 응답이 늦어질 수 있습니다. 주기를 `-1`로 끄면 다른 동작이 갱신을 일으킬 때까지 계속 기다릴 수 있습니다.
- 검색을 미룰 수 있는 [대량 적재](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)라면 `-1`을 시험하고 끝나면 기존 설정을 복원하세요. Elastic Cloud Serverless의 기본값은 `5s`이고 `-1` 또는 `5s` 이상을 지정할 수 있습니다.

### 버퍼와 커밋

자체 운영 환경에서 [색인 버퍼](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings)는 노드의 샤드가 공유합니다. 기본은 힙의 10%이며 비율로 설정했을 때 기본 하한은 `48mb`입니다. 9.5.5의 [메모리 관리 코드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/indices/IndexingMemoryController.java)는 메모리 압박이 있을 때 샤드를 순환하며 버퍼 쓰기를 요청합니다. [엔진](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/InternalEngine.java)은 대기 중인 세그먼트를 쓰거나 버전 정보에 쓰인 메모리를 회수하기 위해 내부 갱신이나 flush를 할 수 있습니다. 내부 갱신만으로 일반 검색에 보인다고 판단하면 안 됩니다.

[9.6.0 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)에서 translog의 크기 기준은 `10gb`, 시간 기준은 `1m`, 동기화 주기는 `5s`였습니다. [9.5.5의 시간 기준](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/IndexSettings.java)도 1분입니다. 이것만으로 특정 flush가 일어난 원인은 알 수 없습니다. `async`에서는 마지막 동기화 뒤 성공을 응답한 작업도 장애로 잃을 수 있습니다.

작은 파일을 묶는 compound 형식은 9.5.5에서 [새 세그먼트를 쓸 때 기본으로 사용](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/EngineConfig.java)하고 [병합 설정](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java)의 `index.compound_format` 기본값은 `1gb`입니다. 실제 값은 세그먼트별 `compound`를 확인하세요.

<span id="실측-refresh_interval에-따라-segment가-어떻게-생기나"></span>

### refresh_interval에 따른 segment 생성 실측

2026년 11월 25일 Hosted 9.5.5의 hot 노드 두 대에서 실행한 [실험 A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/lab.js)입니다. 노드당 메모리 8GB, 힙 4GB, vCPU 2개였습니다. 같은 시드로 만든 합성 로그 100만 건을 2,000건씩 보냈습니다. 미설정 조건만 시작 전 40초를 기다렸으므로 유휴 상태와 주기 설정이 함께 다릅니다. 아래는 적재를 끝내고 15초를 기다린 뒤 수동 갱신 전에 읽은 값입니다. 각 칸은 [1회차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw_run2.json) 순입니다.

| 주기 | 외부 갱신 누계 | 검색용 세그먼트 | 커밋된 세그먼트 | 병합 누계 | 기본 샤드 용량(MB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 미설정 | 2 / 2 | 0 / 0 | 3 / 3 | 0 / 0 | 159.9 / 160.1 |
| `1s` | 83 / 84 | 19 / 21 | 27 / 27 | 2 / 2 | 218.0 / 216.4 |
| `30s` | 5 / 5 | 4 / 4 | 2 / 2 | 0 / 0 | 161.6 / 161.6 |
| `-1` | 2 / 2 | 0 / 0 | 1 / 1 | 0 / 0 | 148.3 / 148.3 |

[비교표](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/A_refresh.csv)의 `refresh.external_total`은 누계입니다. 적재 전 기준값이 남아 있지 않아 2가 모두 초기화 때 발생했는지 판정할 수 없습니다. `1s`의 용량은 같은 회차의 `30s`보다 각각 35.0%, 33.9% 컸습니다. 반올림 전 바이트로 차이를 구해 `30s` 값으로 나눴습니다. MB는 100만 바이트입니다.

### commit point가 잡고 있는 파일

첫 회차의 `1s` 목록은 45개였습니다. 검색용 19개와 커밋된 27개를 더하면 46개여서 최소 한 개는 겹칩니다. 나중에 flush 후 기록한 값은 19개와 163.2 MB였습니다. 두 번째 회차에는 같은 시점의 기록이 없습니다. 감소량 전부를 flush의 효과로 볼 수 없습니다.

[9.5.5 저장소 통계](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/store/Store.java)의 기본 캐시 주기는 10초입니다. 같은 사본에서 병합과 커밋 상태를 맞춰 다시 읽으세요. [시점 고정 검색(PIT)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time)이 이전 세그먼트를 참조하고 있으면 병합이 끝나도 파일이 남습니다.

<span id="실측-저장-공간은-어디에-쓰이나"></span>

### 저장 공간의 용도별 실측

실험 A에서 주기 갱신을 끈 인덱스의 [첫 회차 분석](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json)에는 저장 필드 105.3 MiB, 역색인 32.0 MiB, doc values 8.1 MiB, points 6.7 MiB, norms 1.0 MiB가 기록됐습니다. 1 MiB는 1,048,576바이트입니다. 다섯 항목의 합 160,450,378바이트 중 저장 필드가 68.8%입니다.

[`_disk_usage`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)는 실험 단계이고 비용이 커서 `run_expensive_tasks=true`가 필요합니다. 함께 압축된 필드별 크기는 추정치입니다. `_source` 추정량을 그대로 절감액으로 쓰지 말고 [같은 데이터를 다시 색인해 비교](../03-storage-footprint/)하세요.

## 삭제와 update

[세그먼트](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)는 한번 기록한 내용을 직접 수정하지 않습니다. [Update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update)도 변경된 문서를 다시 색인합니다. 새 실험에서 ID 1의 값을 1에서 3으로 덮어쓰고 갱신했더니 두 회차 모두 양쪽 인덱스의 기본 샤드에 문서 2건과 삭제 표시 1건이 남았습니다. 문서 수가 그대로여도 새 버전이 차지하는 공간이 생깁니다.

[변경 이력 보존](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention)을 위해 Elasticsearch는 삭제한 문서의 정보를 남길 수 있습니다. 9.5.5의 [내부 필드](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/common/lucene/Lucene.java)는 `__soft_deletes`입니다. 이력을 보존하는 임대 기록(retention lease)의 기본 만료 기간은 12시간입니다. 갱신될 수 있으므로 12시간 뒤 공간이 돌아온다는 약속은 아닙니다.

### 실측: 같은 문서를 반복 update

Hosted 실험 B에서는 20만 건을 적재한 뒤 같은 ID로 다섯 번 덮어썼습니다. [복제본 없음](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update.csv)과 [복제본 한 개](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update_replica1.csv)는 각 한 번씩 실행한 다른 조건입니다. 아래 용량은 기본 샤드만 집계했습니다.

| 시점 | 복제본 없음, 삭제 표시 / MB | 복제본 한 개, 삭제 표시 / MB |
| --- | ---: | ---: |
| 처음 | 0 / 31.6 | 0 / 31.6 |
| 첫 덮어쓰기 | 200,000 / 62.8 | 0 / 91.6 |
| 다섯 번째 | 16,000 / 86.8 | 34,000 / 98.5 |
| `only_expunge_deletes` | 16,000 / 34.1 | 10,000 / 33.1 |
| `expunge_deletes_allowed`를 0으로 바꾸고 재실행 | 0 / 31.5 | 0 / 31.6 |

복제본이 없을 때 첫 덮어쓰기 후 용량은 원본 바이트 기준 약 1.99배였습니다. 이후 삭제 표시가 16,000건으로 같아도 용량은 86.8 MB에서 34.1 MB로 줄었습니다. 두 번째 정리는 첫 번째 정리 뒤에 이어서 실행했습니다. 같은 시작 상태가 아니므로 설정 하나의 효과로 해석하지 마세요. [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)은 쓰기가 끝난 인덱스에서만 검토하고, 실제 적용 조건은 [다음 글](../02-merge-and-force-merge/)에서 확인하세요.

:::note[정정 · 2026년 12월 21일]
16,000을 살아 있는 문서 200,000으로 나누면 8%입니다. 삭제 표시까지 포함한 샤드 전체에서의 비중은 16,000 / 216,000으로 약 7.41%입니다. 둘 다 개별 세그먼트의 삭제 비율이 아닙니다. 당시 세그먼트별 분모가 남아 있지 않아 병합에서 빠진 이유를 확정할 수 없습니다.
:::

[별도의 9.6.0 평가판 실험](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/deletes)에서는 10건 중 2건을 지우고 갱신했을 때 두 번 모두 검색 결과가 8건이고 `docs.deleted`는 4였습니다. 삭제 요청 건수는 요청 기록에서 확인하세요. 이 통계만으로 요청 수나 다음 병합 시점을 추정할 수 없습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**검색 지연과 디스크 회수를 분리해서 진단하세요.**

Refresh 뒤 새 문서가 보여도 이전 segment 파일은 남을 수 있습니다. 공간이 줄지 않으면 운영자는 merge 진행 상황과 이전 파일을 참조하는 작업을 확인하세요.

</aside>

| 먼저 풀 문제 | 확인과 조치 |
| --- | --- |
| ID 조회만 성공 | 같은 인덱스의 갱신 주기와 검색 조건을 확인합니다. 격리된 예제에서 갱신 뒤에도 보이지 않으면 쿼리와 대상 인덱스를 다시 봅니다. |
| 문서 수는 그대로인데 용량 증가 | 샤드 사본을 맞춰 삭제 표시와 병합 전후의 용량을 비교하고 PIT와 이력 보존 상태를 확인합니다. |
