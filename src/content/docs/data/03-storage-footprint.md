---
title: "Elasticsearch 로그 저장 용량 비교와 LogsDB 압축 효과"
description: "절감률을 비교할 때는 같은 로그와 기준 설정을 고정합니다. 9.6.0에서 다섯 가지 설정으로 저장 크기와 원문 복원 방식의 차이를 확인했습니다."
related:
  - data/06-mappings-and-fields
  - data/05-tiers-and-retention
  - ingest/07-collector-sizing
sidebar:
  label: 03. 저장 용량 비교
  order: 3
tags: [storage, performance, modeling]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

로그 보관 기간을 두 배로 늘릴 때 LogsDB로 저장 공간을 얼마나 아낄 수 있을까요? 이미 `best_compression`을 쓴다면 현재 설정을 기준으로 절감률을 다시 계산해야 합니다.

저장 공간이 줄어도 `_source`의 배열 순서가 바뀌어 앱이 잘못된 결과를 내면 전환을 보류하세요. 예를 들어 앱이 배열의 첫 값으로 경로를 정한다면 순서만 바뀌어도 다른 경로를 선택할 수 있습니다.

같은 로그를 다섯 가지 설정으로 넣고 저장 크기, 적재 비용, 조회 지연과 검색 결과의 `_source`를 비교했습니다.
저장 공간이 segment 파일 어디에 쓰이는지는 [01. Segment 생명주기](../01-segments/#저장-공간의-용도별-실측)에서, 비교 전에 force merge를 하는 이유는 [02. Merge와 force merge](../02-merge-and-force-merge/#줄어든-용량)에서 다뤘습니다.

:::note[기준]
- Elasticsearch 9.6.0(Lucene 10.5.2) 기준입니다. 9.5.5(Lucene 10.5.1)에서 먼저 잰 결과와 비교했습니다. 공식 문서는 2026년 12월에 다시 확인했습니다.
- 자체 관리형과 Elastic Cloud Hosted에서 [`logsdb`는 8.17부터 정식 지원(GA)](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode)됩니다. 자동 적용 여부는 배포 형태와 업그레이드 이력에 따라 다릅니다. `columnar`, `logsdb_columnar`는 9.5와 9.6에서 tech preview입니다([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)). 9.6에서 바뀐 기본값은 [9.6에서 바뀐 columnar 기본값](#96에서-바뀐-columnar-기본값)에 적었습니다.
- [자체 관리형 구독표](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) 각주 15와 [Elastic Cloud Hosted 구독표](https://www.elastic.co/subscriptions/cloud) 각주 13은 8.17부터 합성 원문(synthetic `_source`)을 Enterprise 기능으로 분류합니다. 자체 관리형 Basic과 Hosted Standard 모두 로그용 LogsDB와 columnar 모드를 지원합니다. 두 모드의 합성 원문은 별도 항목입니다. 용량 비교에는 Trial을 사용했습니다.
- [2026년 12월 27일에 다시 잰 결과](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)는 버전별로 새 Trial 단일 노드 두 대에서 얻었습니다. 각각 CPU 1개와 heap 1 GiB를 배정하고 두 번째 노드에서는 20개 조합의 순서를 뒤집었습니다. [`labs/data/storage-footprint/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint)의 기존 실험은 11월 26일 9.5.5(vCPU 1개)와 12월 14일 9.6.0(vCPU 4개)에 heap 1 GB를 배정했습니다. 서로 다른 머신에서 적재 클라이언트를 함께 실행했으므로 적재와 조회 시간은 같은 실험 안에서만 비교합니다.
- 2026년 12월 27일 [별도 동작 시험](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서는 자체 관리형 9.5.5와 9.6.0을 Basic과 Trial에서 각각 두 번 확인했습니다. 매번 새 단일 노드에 CPU 1개, 메모리 3 GiB, JVM heap 1 GiB를 할당했습니다. Hosted 9.6.0에서 12월 14일에 기록한 예제는 자체 관리형 9.6.0 Trial에서만 다시 실행했습니다.
:::

[핵심 판단](#key-takeaway)

## 절감률은 baseline과 함께 읽는다

공개 자료에 나오는 대표 수치와 그 비교 기준입니다.

| 출처 | 수치 | 무엇과 비교했나 |
| --- | --- | --- |
| [Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream) 문서 | 최대 60%, indexing 성능 10%에서 20% 영향 | 기준 설정은 적혀 있지 않음. 데이터와 버전에 따라 다르다고 명시 |
| [logsdb GA 블로그](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode) (8.17) | 최대 65% | logsdb를 쓰지 않는 최근 버전 |
| [Observability Labs, LogsDB storage evolution](https://www.elastic.co/observability-labs/blog/elasticsearch-logsdb-storage-evolution) | 본문 77% (161.9GB에서 37.5GB), 제목은 최대 75% | nightly benchmark에서 같은 데이터를 logsdb 없이 넣은 index. logsdb 쪽은 Enterprise 라이선스 |
| [General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) 문서의 `index.codec` | 최대 약 28% | `best_compression` 대 `default` codec |

같은 logsdb라도 비교 대상이 `default` codec이면 절감률이 크게 나오고, 이미 `best_compression`을 쓰던 index와 비교하면 작게 나옵니다.
현재 로그를 쓰는 backing index에서 `include_defaults=true`로 [실제 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)을 조회하세요. standard index가 `best_compression`으로 원문을 저장한다면 아래 표에서 `std-bc`를 기준으로 삼으세요.

## 저장 공간을 차지하는 네 가지 구조

로그 문서 하나는 디스크에 여러 번 저장됩니다.

| 구조 | 담는 것 | 쓰는 곳 |
| --- | --- | --- |
| stored fields (`_source`) | 원본 JSON | 검색 결과, GET, reindex, update |
| inverted index | term에서 문서로 가는 index | `term`, `match` 같은 검색 |
| doc values | 필드별 열(column) 저장 | 정렬, 집계, ES\|QL, synthetic `_source` 재구성 |
| points (BKD) | 숫자, 날짜, IP의 범위 index | `range` 검색 |

각 설정이 줄이는 대상이 다릅니다.

- [`index.codec`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)의 기본값은 저장 필드를 LZ4로 압축합니다. `best_compression`은 ZSTD를 씁니다. 기존 index에서 코덱을 바꿔도 이전 segment에는 병합 후에 적용됩니다.
- synthetic `_source`: 원본 JSON을 저장하지 않고, 조회할 때 doc values와 stored field에서 다시 만듭니다([_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field#synthetic-source)).
- `logsdb`는 이번 trial에서 `best_compression`, synthetic `_source`, `host.name`과 `@timestamp` 정렬을 함께 적용했습니다. 구독 조건에 따라 원문이 저장될 수 있고, `host.name`을 정렬에 쓸 수 없으면 기본 정렬에는 `@timestamp`만 남습니다([설정과 예외](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)).
- `logsdb_columnar`에서는 이번 실험의 `keyword` 필드를 기본적으로 색인하지 않고 doc values로 읽었습니다. 일반 객체는 평탄화합니다([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)).

## 실측: 같은 로그, 다섯 가지 설정

### 실험 방법

- 데이터: 공통 생성기 [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/blob/main/labs/_datagen/loggen.py)로 만든 ECS 형태 synthetic 로그입니다. 기본 데이터셋은 필드 20개 안팎, message 평균 67바이트, JSON 기준 문서당 약 760바이트입니다.
- 데이터셋 4종:
  - `base`: host 50개, 30만 건
  - `hicard`: host 후보 5만 개(실제로 나온 host 49,884개), 30만 건
  - `fields200`: `attr.*` 필드 180개 추가, 10만 건
  - `longmsg`: message가 약 1.5KB에서 2.5KB인 stack trace, 10만 건
- mapping: 다섯 설정 모두 같은 명시 mapping을 씁니다. 문자열은 `keyword`, `message`는 `match_only_text`입니다. ECS 로그 template이 `message`를 `match_only_text`로 매핑하는 것과 맞췄습니다.
- 설정 5종: 모두 index template으로 만든 data stream, primary 1개, replica 0개입니다.

| 이름 | 설정 | 실제 적용된 값 |
| --- | --- | --- |
| `std` | `index.mode: standard` | codec `default`, source STORED, 정렬 없음 |
| `std-bc` | `std` + `index.codec: best_compression` | codec `best_compression` |
| `std-syn` | `std` + `index.mapping.source.mode: synthetic` | codec `default`, source synthetic |
| `logsdb` | `index.mode: logsdb` | codec `best_compression`, source SYNTHETIC, 정렬 `host.name` asc, `@timestamp` desc |
| `columnar` | `index.mode: logsdb_columnar` | codec `best_compression`, source SYNTHETIC, 정렬 `host.name` asc, `@timestamp` desc |

- Bulk 요청마다 5,000건을 보낸 뒤 refresh와 flush를 실행하고 primary shard의 크기를 쟀습니다. 쓰기가 끝난 뒤 [강제 병합](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)으로 segment를 하나로 줄여 다시 쟀습니다. 새 실험에서는 병합 전후의 문서 수가 같고 최종 크기가 디스크 분석 결과와 일치하는지 확인했습니다. 쓰기가 계속되는 index에는 이 절차를 적용하지 마세요.

### 크기

기존 9.6.0에서 force merge 뒤 primary 저장 바이트를 병합 직전 문서 수로 나눴습니다. 병합 중 추가 쓰기는 없었습니다. 20개 조합에서 1회차 대비 2회차의 문서당 바이트 차이는 절댓값이 최대 0.21%였습니다. 표는 2회차 결과입니다. 절감률은 같은 데이터셋에서 `1 − 비교 설정의 문서당 바이트 / std의 문서당 바이트`로 구하고 마지막에 반올림했습니다.

| 데이터셋 | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `base` (host 50) | 334.79 | 213.43 (36.2%) | 153.43 (54.2%) | 117.90 (64.8%) | 64.90 (80.6%) |
| `hicard` (host 5만) | 361.16 | 244.49 (32.3%) | 166.88 (53.8%) | 147.74 (59.1%) | 79.43 (78.0%) |
| `fields200` (필드 200개) | 1,950.86 | 1,117.92 (42.7%) | 612.15 (68.6%) | 531.79 (72.7%) | 205.69 (89.5%) |
| `longmsg` (message 2KB) | 641.55 | 375.27 (41.5%) | 402.84 (37.2%) | 247.09 (61.5%) | 190.49 (70.3%) |

[요약 CSV](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/summary.csv)의 반올림된 열을 다시 반올림하면 일부 값이 달라집니다. 두 버전의 [원본 JSONL](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint/results)에서 `store_after_fm`과 `docs`를 사용했습니다.

보관 기간을 두 배로 늘려도 지금 쓰는 용량 안에 들어갈까요? 하루에 들어오는 문서 수와 설정별 문서당 바이트가 일정하면 필요한 primary 용량은 현재의 `2 × 후보 설정의 문서당 바이트 ÷ 현재 설정의 문서당 바이트`배입니다. 절감률이 50% 이상이어야 같은 용량에 들어갑니다.

기존 9.6.0 `base` 2회차에서 LogsDB로 두 배의 기간을 보관한다고 계산했을 때는 `std`로 쓰던 용량의 70.4%, `std-bc`로 쓰던 용량의 110.5%가 필요했습니다. [9.6.0에서 다시 잰 두 회차](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서도 **기본 코덱을 쓰던 용량의 70.35% / 70.44%**, **`best_compression`을 쓰던 용량의 110.36% / 110.18%**가 필요했습니다. 보관 기간을 두 배로 늘려도 현재 용량에 들어가는 쪽은 첫 번째뿐입니다. 반올림 전 primary shard의 크기로 계산했습니다. replica와 병합 중 임시 공간은 따로 잡으세요. 보관 기간을 실제로 늘려 측정하지는 않았습니다.

- **기준 설정에 따라 같은 결과의 의미가 달라집니다.** `base`에서 `std-bc`를 쓰고 있다면 logsdb의 감소율은 44.8%, columnar는 69.6%입니다. 계산의 분모는 334.79가 아니라 213.43바이트에 해당하는 원래 크기입니다.
- host가 50개인 `base`와 후보가 5만 개인 `hicard`에서 logsdb의 절감률은 각각 64.8%와 59.1%였습니다. `std-syn`은 54.2%와 53.8%였습니다. host의 종류가 늘면서 정렬 효과가 줄었을 수 있지만 이 비교만으로 정렬의 기여분을 분리할 수 없습니다.
- `fields200`의 `std-syn`은 68.6% 작았습니다. 필드 수가 같은 다른 데이터도 이만큼 줄어드는지는 원문이 차지하는 비중을 봐야 합니다.
- `longmsg`에서 `std-syn`의 절감률은 37.2%, `std-bc`는 41.5%였습니다. 이 데이터에서는 `message` 원문을 따로 저장하는 비용이 큽니다. 아래의 필드별 추정치를 함께 봅니다.

- 데이터가 달라지면 결론도 뒤집힙니다. 새 9.5.5 실험에서 LogsDB로 보관 기간을 두 배로 늘리면 `base`는 `std-bc` 용량의 110.30% / 110.41%가 필요했습니다. 필드를 180개 더한 `fields200`은 95.18% / 95.15%로 `std-bc`를 쓰던 용량에 들어갔습니다. 각 비율은 같은 데이터셋 안에서 같은 문서로 계산했습니다.
- 기존 9.6.0 2회차에서 병합 전후 크기 차이가 가장 컸던 조합은 `hicard`의 logsdb(46.4 MB에서 44.3 MB)였습니다. 이 두 값으로 병합 도중 필요한 임시 공간을 알 수는 없습니다.

### 9.5.5와 달라진 것

두 버전의 기존 2회차를 비교했습니다. 각 행의 괄호는 해당 버전의 `std` 대비 감소율이고, 마지막 열의 분모는 9.5.5의 `columnar`입니다. 나머지 네 설정에서는 버전 간 차이가 문서당 1바이트 미만이었습니다.

| 데이터셋 | `columnar` 9.5.5 | `columnar` 9.6.0 | 차이 |
| --- | --- | --- | --- |
| `base` | 75.67 (77.4%) | 64.90 (80.6%) | 14.24% 감소 |
| `hicard` | 86.79 (76.0%) | 79.43 (78.0%) | 8.47% 감소 |
| `fields200` | 258.45 (86.8%) | 205.69 (89.5%) | 20.41% 감소 |
| `longmsg` | 199.17 (69.0%) | 190.49 (70.3%) | 4.36% 감소 |

`base`의 `columnar`에서 `_disk_usage`가 추정한 doc values 크기는 16.89 MB에서 13.35 MB로 줄었습니다. 필드별 전체 추정치는 `user.name`이 0.86 MB에서 0.44 MB로, `trace.id`가 5.03 MB에서 4.80 MB로 줄었습니다. 수치는 1 MB를 1,000,000바이트로 계산했습니다. 두 버전에 모두 남아 있는 상위 필드만 비교했습니다.

[새 비교 실험](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서는 총 1,600만 건의 저장을 확인했습니다. 20개 조합에서 병합 후 문서당 바이트의 1회차 대비 2회차 변화율은 절댓값으로 9.5.5에서 최대 0.272%, 9.6.0에서 최대 0.447%였습니다. 기존의 같은 회차와 대조한 차이도 모두 1% 이내였습니다. 고정한 입력에서 얻은 결과로 버전만의 효과를 가릴 수는 없습니다.

[9.6.0 release notes](https://www.elastic.co/docs/release-notes/elasticsearch#elasticsearch-9.6.0-features-enhancements)에는 "Use the columnar doc values format by default in columnar index modes"([#161944](https://github.com/elastic/elasticsearch/pull/161944))가 있습니다. 9.5.0의 columnar는 cardinality에 따라 dictionary와 블록 압축을 고르는 기능이 아직 없어 keyword를 블록 압축으로만 저장했습니다([One field, one copy](https://www.elastic.co/search-labs/blog/columnar-storage-elasticsearch-index-modes)).

9.6.0의 [기본 설정](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/StringColumnOptions.java#L112)에서 사전에 담을 문자열 바이트의 상한은 512 KiB입니다. [채택 조건](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/DictionaryPolicy.java#L61-L87)은 두 가지입니다. 사전이 값의 90% 이상을 설명해야 하고, 사전의 문자열 바이트가 열의 값 바이트 합계의 20% 이하여야 합니다. 값의 종류가 적은 필드에서 절감 폭이 컸다는 관측과 일치하지만, 필드별로 어떤 인코딩을 골랐는지 직접 추적하지는 않았습니다.

[코덱 선택 코드](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/codec/columnar/ColumnarDocValuesFormatSelector.java#L58-L61)는 columnar 모드와 **index를 만든 버전**을 확인합니다. 9.5 때 만든 index를 9.6에서 강제 병합하는 것만으로는 생성 버전 조건을 충족하지 않습니다. data stream이라면 rollover 뒤 새 index를 따로 측정하세요. 업그레이드 전후를 같은 index에서 비교한 실측은 없습니다. 9.6의 columnar는 기술 미리 보기 단계입니다.

### 어디가 줄었나: `_disk_usage`

기존 9.6.0 `base` 2회차에서 force merge 뒤 `POST <index>/_disk_usage?run_expensive_tasks=true`를 실행했습니다. 전체는 저장 크기이고 구조별·필드별 값은 [API의 추정치](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)입니다. 메타데이터 일부가 빠지고 여러 필드를 함께 압축하므로 합계가 전체와 다를 수 있습니다. 단위는 MB입니다. 이 API는 Elastic Stack 7.15부터 실험 단계(experimental)입니다. 자원 소모가 크므로 비교할 backing index 하나만 지정하세요. 작은 index에서는 오차가 클 수 있습니다.

| 설정 | 전체 | stored fields | inverted index | doc values | points | 가장 큰 필드 |
| --- | --- | --- | --- | --- | --- | --- |
| `std` | 100.4 | 63.4 | 16.6 | 15.5 | 4.6 | `_source` 61.3 |
| `std-bc` | 64.0 | 27.0 | 16.6 | 15.5 | 4.6 | `_source` 26.1 |
| `std-syn` | 46.0 | 8.6 | 16.8 | 15.8 | 4.6 | `trace.id` 17.4 |
| `logsdb` | 35.4 | 1.0 | 14.9 | 16.7 | 2.7 | `trace.id` 17.4 |
| `columnar` | 19.5 | 0.0 | 5.8 | 13.4 | 0.0 | `message` 7.6 |

- `best_compression`은 stored fields만 줄였습니다(63.4MB에서 27.0MB).
- synthetic `_source`를 켜면 stored fields가 거의 사라지고, 남은 8.6MB 대부분은 `message._original`(6.4MB)입니다. `match_only_text`의 원문 보관용 필드입니다.
- `_source`가 빠지고 나면 가장 큰 필드는 32자리 hex인 `trace.id`였습니다(필드 합계 17.4MB). 값이 거의 모두 다른 이 필드는 `base`와 `hicard` 모두 `std`, `std-bc`, `std-syn`, `logsdb`에서 17.4MB로 같아, 이번 측정에서는 정렬과 codec을 바꿔도 줄지 않았습니다. logsdb 전환 뒤에도 크기가 기대만큼 줄지 않으면, 이런 고 cardinality keyword 필드가 index와 doc values를 모두 갖고 있는지부터 봅니다.
- `columnar`는 keyword 필드를 색인하지 않아서 inverted index가 5.8MB로 줄었고, points도 0이 됐습니다. `trace.id`는 4.8MB로 줄었습니다.

`longmsg`에서는 `std-syn`의 `message._original`이 24.5MB로 `std-bc`의 `_source` 전체(22.0MB)보다 컸습니다. logsdb는 같은 원문을 11.1MB로 저장했습니다. 원본 표는 [`results/9.6.0/disk_usage_run2.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/disk_usage_run2.csv)에 있습니다.

### 적재 비용

기존 9.6.0 `base`에서 문서 1,000건당 Elasticsearch 프로세스 CPU 시간은 1회차와 2회차에 각각 `std` 64.3/29.3 ms, `std-bc` 36.9/29.0 ms, `std-syn` 29.0/25.8 ms, `logsdb` 53.5/26.7 ms, `columnar` 45.9/27.5 ms였습니다.

`hicard`에서는 `std`와 `logsdb`가 1회차 38.7/33.9 ms에서 2회차 29.3/32.0 ms로 순서가 바뀌었습니다. 설정 순서가 고정됐고 클라이언트도 같은 머신에서 실행했습니다. 예열과 부하의 영향을 분리할 수 없고 CPU 시간만으로 처리량을 알 수 없습니다. 운영 비용을 비교하려면 같은 유입량에서 처리 건수, 거절 건수와 지연을 함께 재세요.

새 9.6.0 실험에서 네 데이터셋마다 `std`와 나머지 네 설정을 비교했습니다. 실행 순서를 뒤집자 CPU 시간은 16쌍 중 4쌍, 초당 처리 건수는 16쌍 중 4쌍에서 동률이 나오거나 순서가 바뀌었습니다. 처리 시간에는 응답을 기록하고 refresh를 마치는 시간도 포함됩니다.

### 조회 지연

[새 9.6.0 실험](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서는 요청 캐시를 끄고 처음 세 번은 예열로 구분했습니다. 표는 이어서 15번 측정한 클라이언트 시간의 중앙값을 1회차와 2회차 순으로 보여 줍니다. 단위는 밀리초이며 JSON 해석 시간을 포함합니다. 서버의 `took`과 개별 요청도 따로 남겼습니다.

| 요청 | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `service.name` term + 건수 (`base`) | 2.90 / 1.71 | 2.72 / 2.10 | 2.11 / 2.01 | 2.62 / 2.39 | 2.30 / 2.45 |
| `@timestamp` range + `host.name` terms 집계 (`base`) | 5.26 / 3.24 | 3.66 / 3.61 | 3.48 / 3.17 | 3.60 / 3.14 | 10.63 / 8.64 |
| 같은 집계 (`hicard`) | 4.59 / 4.11 | 4.41 / 4.00 | 4.02 / 4.25 | 3.79 / 5.16 | 15.28 / 35.38 |
| `_source` 100건 가져오기 (`base`) | 7.82 / 4.73 | 11.85 / 11.33 | 7.77 / 5.76 | 8.18 / 5.91 | 7.60 / 5.26 |

`base`의 원문 100건을 가져올 때 회차별 최솟값과 최댓값은 `std`가 6.13–53.79 / 4.29–5.80 ms, `std-bc`가 9.14–15.57 / 9.25–36.30 ms였습니다. [공식 문서](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)의 10~33%는 ID로 조회한 지연입니다. 여기서는 `log.level: ERROR`로 검색해 최대 100건을 가져왔습니다. 실제 앱이 읽는 필드와 한 번에 가져오는 건수로 비교하세요.

UTC 00시 30분부터 집계했을 때 `base`와 `hicard`는 각각 12만 건이었지만 다른 두 데이터셋은 0건이었습니다. 데이터셋 네 개에 query 네 가지와 대안 네 가지를 적용한 뒤 빈 구간 8쌍을 빼니 `std`와 비교할 수 있는 경우가 56쌍 남았습니다. 이 중 17쌍에서 동률이 나오거나 순서가 바뀌었습니다. 저장 크기가 줄어도 집계가 빨라진다고 단정할 수 없습니다.

기존 [원본 JSONL](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint/results)에는 조회 지연의 중앙값만 남았습니다. 필드 세 개로 시험한 [Elastic Cloud Hosted 9.5.5](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.5.5/logsdb_hicard_ech-9.5.5.json) 기록에는 전체 요청, 생성기와 시드, 개별 표본이 없어 로컬 비교에서 제외했습니다. 부하가 서로 달라 CPU 수나 버전의 영향을 가릴 수 없습니다.

### 돌아오는 `_source`가 다르다

앱이 읽는 키와 값이 모두 남는지 확인하려고 같은 문서를 네 가지 설정의 data stream에 넣고 검색했습니다. `dns.answers`는 `ip`, `links`는 일반 객체 배열이고 `debug`는 `enabled: false`인 객체입니다. 아래는 입력 문서입니다.

```json
{
  "@timestamp": "2026-11-26T10:00:00.000Z",
  "host": { "name": "host-1" },
  "message": "dns lookup ok",
  "dns": { "answers": ["10.0.0.3", "10.0.0.1", "10.0.0.3"] },
  "links": [ { "trace_id": "t1", "span_id": "s1" }, { "trace_id": "t2", "span_id": "s2" } ],
  "service.name": "checkout",
  "debug": { "raw": { "k": "v" } }
}
```

| 항목 | `std` | `std-syn` (keep 없음) | `logsdb` (keep `arrays`) | `logsdb_columnar` |
| --- | --- | --- | --- | --- |
| `dns.answers` IP 배열 | 원본 그대로 | `["10.0.0.1", "10.0.0.3"]`으로 정렬하고 중복 제거 | 원본 순서와 중복 유지 | 최상위 키 `"dns.answers"`에 원본 순서와 중복 유지 |
| `links` 객체 배열 | 원본 그대로 | `{"span_id": [...], "trace_id": [...]}`로 쪼개짐 | 원본 그대로 | `links.trace_id`, `links.span_id` 두 배열로 쪼개짐 |
| 최상위 키 `"service.name"` | 원본 그대로 | `{"service":{"name":"checkout"}}` | `{"service":{"name":"checkout"}}` | 최상위 키 유지 |
| `host` 객체 | 원본 그대로 | 원본 그대로 | 원본 그대로 | 최상위 키 `"host.name"` |
| `enabled: false`인 `debug` | 있음 | 있음 | 있음 | 사라짐 |
| 최상위 키 순서 | 입력 순서 | 알파벳순 | 알파벳순 | 알파벳순 |

기존 [검색 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/fidelity.json)와 [추가 시험의 원본 응답](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)을 구분해 비교했습니다. [9.5.5](https://github.com/Munsik/engineering-notes/blob/424953c457a35a9b16adcba8c38f67cff737b2d4/labs/data/storage-footprint/confirm146/checks/9.5.5-summary.json)와 [9.6.0](https://github.com/Munsik/engineering-notes/blob/424953c457a35a9b16adcba8c38f67cff737b2d4/labs/data/storage-footprint/confirm146/checks/9.6.0-summary.json)의 Trial에서 설정별로 두 번씩 검색한 16건 모두 JSON 값과 최상위 키 순서가 해당 버전의 기존 결과와 같았습니다. 합성 원문이 입력과 항상 같다는 뜻은 아닙니다.

- `logsdb`의 기본값인 `index.mapping.synthetic_source_keep: arrays`에서 이 문서의 IP 순서와 중복, `links`의 짝은 유지됐습니다. 하지만 `service.name` 키는 객체로 바뀌었습니다. [배열 유지 설정](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-synthetic-source)이 모든 객체 구조의 보존을 보장하지는 않습니다.
- standard index에서 [기본 합성 설정](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)을 쓴 `std-syn`에서는 IP 주소가 정렬되고 중복이 사라졌습니다. 합성 원문은 mapping의 필드 이름을 따릅니다. 기본 동적 mapping에서는 점이 객체 경계를 나타내지만 `subobjects`를 끈 객체 안에서는 점이 필드 이름에 남습니다.
- `logsdb_columnar`에서 `links`는 속성별 배열로 나뉘고 `debug`는 사라졌습니다. 두 배열의 길이가 같아도 원래의 짝을 보장하지 않습니다. [Columnar의 원문 보존 범위](https://www.elastic.co/docs/reference/elasticsearch/columnar#columnar-source-fidelity)에 따르면 `synthetic_source_keep`과 `store: true`는 허용되지 않습니다. 짝이 중요하면 전환 전에 한 단계의 `nested` mapping으로 앱의 조회 결과를 시험하세요. 위 표에서는 `nested`를 시험하지 않았습니다.

`_source`를 그대로 읽는 소비자가 있다면 전환 전에 이 차이를 확인해야 합니다. reindex 대상 시스템, `params._source['a.b']`처럼 점 표기로 원본을 읽는 script, 원문 그대로 다른 시스템에 넘기는 연동이 대표적입니다.

[9.6.0 trial의 별도 시험](https://github.com/Munsik/engineering-notes/tree/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b/labs/editorial-103/ids-and-source)에서는 standard index의 두 keyword 필드 `route`와 `tags`에 각각 `["b","a","b"]`를 넣고 GET으로 읽었습니다. 두 회차 모두 stored는 두 배열을 그대로 돌려줬고 synthetic은 둘 다 `["a","b"]`로 바꿨습니다. `route`에만 `synthetic_source_keep: all`을 지정하면 그 필드만 원래대로 돌아옵니다. `tags`의 순서도 쓰는 프로그램이라면 전환을 미루세요. 이 시험에서는 logsdb의 기본 배열 설정을 쓰지 않았습니다.

[소비자별 전환 조건](#key-takeaway)

경로별 지연을 다시 계산할 때는 이름과 시간의 짝도 확인하세요. [자체 관리형 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/9c86b0f0067b5e6ea42123b8637f2a9cf3454768/labs/editorial-103/objects-and-receipts) standard index에 두 구간을 순서대로 넣었습니다. `z`는 10ms, `a`는 90ms였습니다. 기본 설정으로 합성한 원문에는 이름이 `[a, z]`, 시간이 `[10, 90]`으로 남았습니다. 두 배열을 위치로 맞추면 `a`에 10ms를 잘못 배정합니다. 원문을 저장하거나 합성할 때 `hops` 객체에 [`synthetic_source_keep: all`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)을 지정하자 두 번 모두 입력한 짝과 순서가 유지됐습니다. 이 설정의 추가 저장량은 따로 측정하세요.

## 라이선스와 index template에 따라 달라지는 것

적용된 원문 저장 방식과 정렬을 각각 확인하세요. index 생성 요청이 성공해도 원문 저장 방식은 구독에 따라, 정렬은 생성 경로에 따라 달라질 수 있습니다.

<span id="라이선스가-없으면-synthetic-_source가-경고-없이-stored로-바뀐다"></span>

### Basic 시험에서 확인한 원문 저장 방식

먼저 [`GET _license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get)로 상태가 `active`이고 예상한 등급인지 확인하세요. [별도 시험](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서 새 노드 8개의 첫 조회는 모두 404였습니다. 등급과 상태가 확인될 때까지 기다린 뒤 일반 index를 만들었습니다. [이전 노트](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint)의 활성화 전 생성 사례는 재시험하지 않았습니다.

아래는 9.5.5와 9.6.0에서 각 등급을 두 번씩 확인한 결과입니다. 이 비교에 쓴 일반 index 생성 요청 32건은 모두 HTTP 200이었고 `Warning` 헤더가 없었습니다. 표에는 생성 뒤 읽은 `index.mapping.source.mode`를 대문자로 통일해 적었습니다.

| 요청한 설정 | Basic | Trial |
| --- | --- | --- |
| 일반 index 기본값 | `STORED` | `STORED` |
| 일반 index에 `index.mapping.source.mode: synthetic` 지정 | `STORED` | `SYNTHETIC` |
| `index.mode: logsdb` | `STORED` | `SYNTHETIC` |
| `index.mode: logsdb_columnar` | `COLUMNAR_STORED` | `SYNTHETIC` |

[기존 9.6.0 Basic 시험 두 회차](https://github.com/Munsik/engineering-notes/tree/a2fb0439fd4ca3c4fd619920239e9d62b203016e/labs/editorial-103/basic-and-silence)와 추가 시험의 Basic 결과는 같았습니다. 네 설정 모두 GET으로 읽은 `route`가 입력과 같은 `["b","a","b"]`였습니다. 추가 시험의 Trial에서는 합성 원문을 요청한 일반 index에서만 `["a","b"]`가 돌아왔습니다.

두 등급 모두 `logsdb_columnar`에서는 `{"service":{"name":"red"}}`가 `{"service.name":"red"}`로 돌아왔습니다. `route`의 순서가 같더라도 `service` 객체를 찾는 앱이 같은 값을 읽는지 확인할 때까지 전환을 보류하세요.

[`logsdb`](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)는 합성 원문을 쓸 수 없는 구독에서 원래 JSON을 저장합니다. [`logsdb_columnar`](https://www.elastic.co/docs/reference/elasticsearch/columnar)는 합성 원문을 쓸 수 없으면 `columnar_stored`로 동작합니다. 이때 저장하는 것은 색인 시점에 평탄화한 문서입니다. 조회 시점에 합성할 때와 같은 내용이 돌아오므로 객체 배열의 짝이 복원되지는 않습니다. [Hosted 구독표](https://www.elastic.co/subscriptions/cloud)에서도 모드와 해당 모드의 합성 원문을 각각 확인하세요.

9.5.5의 `LogsdbIndexModeSettingsProvider.java`는 `LogsdbLicenseService.java`의 판정에 따라 원문 저장을 선택합니다. 예전 구독의 예외는 시계열 등 특정 용도와 라이선스 시작일에 따라 달라집니다. 일반 로그에 그대로 적용하지 마세요.

[index 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings)로 각 backing index의 모드, 압축 방식, 원문 저장 방식과 정렬 필드를 기록하세요. 아래 `logs-*`는 비교할 스트림 이름으로 바꾸세요.

```console
GET logs-*/_settings/index.mode,index.codec,index.mapping.source.mode,index.sort.field?include_defaults=true&flat_settings=true
```

<span id="hostname-정렬은-data-stream-template으로-줄-때만-붙는다"></span>

<span id="템플릿별-hostname-기본-정렬"></span>

### template별 `host.name` 기본 정렬

[기본 정렬 기준](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-sort-settings)을 실제 쓰기 대상에서 확인하세요. [동작 시험](https://github.com/Munsik/engineering-notes/tree/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146)에서는 정렬을 직접 지정하지 않고 생성 직후 설정과 mapping을 읽었습니다. 9.5.5와 9.6.0 각각 Basic·Trial 두 회차씩, 아래 네 경로마다 8번 모두 같은 결과였습니다.

| 만드는 방법 | 결과 `index.sort.field` |
| --- | --- |
| 일반 index 생성 요청에 `index.mode: logsdb`와 `host.name`의 `keyword` mapping 지정 | `["@timestamp"]` |
| `data_stream`이 없는 template에 `index.mode: logsdb` 지정 | `["@timestamp"]`, `host.name` mapping 없음 |
| `data_stream: {}`가 있는 template에 `index.mode: logsdb` 지정 | `["host.name", "@timestamp"]` |
| 기본 `logs` template에 맞는 새 data stream `logs-footprint-default` | `["host.name", "@timestamp"]` |

네 경로에서 모두 `@timestamp`는 내림차순이었습니다. 두 data stream에는 쓰기 전부터 `host.name`이 `keyword`로 매핑되고 오름차순 정렬이 적용됐습니다. 일반 index에 같은 타입을 직접 지정한 첫 행에서는 이 정렬이 빠졌습니다. 9.5.5의 `ProjectMetadata.java`에서 `retrieveIndexModeFromTemplate`은 data stream template일 때 모드를 읽고 `LogsdbIndexModeSettingsProvider.java`는 이 값을 기본 정렬과 필드 추가에 사용합니다.

일반 index 두 개를 만들어 reindex하면 실제 data stream에서 적용되는 정렬이 빠질 수 있습니다. 다섯 설정의 크기 비교는 모두 data stream template으로 만든 data stream에서 진행했습니다.

## 적용 방법

### 새 data stream

[자동 적용 범위](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream#logsdb-availability)는 같은 `logs-*-*` 이름이라도 다릅니다. Elastic Stack 9.0부터 새 스트림은 기본적으로 `logsdb`를 씁니다. 8.x에서 올렸다면 업그레이드 당시 이 패턴의 스트림이 없었을 때 새 스트림에 자동 적용됩니다. 이미 있었다면 실제 template과 새 backing index의 설정을 확인하세요.

Elasticsearch, Observability, Security Serverless 프로젝트에서는 정식 지원하는 `logsdb`가 이 패턴의 신규·기존 스트림 모두에 [자동 적용됩니다](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream). [Serverless의 `columnar`와 `logsdb_columnar`](https://www.elastic.co/docs/release-notes/cloud-serverless)는 기술 미리보기 단계입니다. [Vector Database 프로젝트](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)에서는 세 모드 모두 사용할 수 없습니다. 이 글의 라이선스 조회와 강제 병합 절차는 자체 관리형 실험에 한정합니다. 다음은 Elastic Stack에서 다른 이름의 스트림에 모드를 지정하는 예입니다.

```console
PUT _index_template/app-logs
{
  "index_patterns": ["app-logs-*"],
  "data_stream": {},
  "priority": 200,
  "template": {
    "settings": {
      "index.mode": "logsdb"
    }
  }
}
```

`logsdb_columnar`를 시험해 보려면 같은 위치에 `"index.mode": "logsdb_columnar"`를 넣습니다. preview 기능이고, 만든 뒤에는 mode를 바꿀 수 없으니 별도 data stream에서 먼저 시험합니다.

### 9.6에서 바뀐 columnar 기본값

9.6에서 새로 만든 [columnar index](https://www.elastic.co/docs/reference/elasticsearch/columnar)에서는 [doc values 저장 형식](#955와-달라진-것) 외에 검색과 잘못된 값 처리도 확인하세요. 용량 비교에서 `message`는 위치와 길이 정규화 정보(norms)를 저장하지 않는 `match_only_text`였습니다. 아래의 `text` 기본값 비교는 별도 시험입니다.

2026년 12월 14일 Elastic Cloud Hosted 9.6.0의 [Dev Tools 기록](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/columnar-96.console)에는 요청과 결과 주석만 남아 있습니다. 아래 수치와 응답은 같은 입력을 자체 관리형 9.6.0 Trial에서 다시 확인한 [1회차](https://github.com/Munsik/engineering-notes/blob/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146/checks/9.6.0-1/complete.json)와 [2회차](https://github.com/Munsik/engineering-notes/blob/4f11b92971f5efc06161c3ea157957d6e0c50e61/labs/data/storage-footprint/confirm146/checks/9.6.0-2/complete.json)에서 가져왔습니다. index별로 조회하고 ES|QL 응답은 JSON으로 받았습니다. 당시 Hosted 응답과 회차별 차이는 확인할 수 없습니다.

- **구문 검색.** `message`가 `text`일 때 `index_options`와 `norms`는 standard에서 `positions`와 `true`, columnar에서 `docs`와 `false`였습니다. 별도 columnar index에 문서 1 “disk full on node a”와 문서 2 “full disk on node b”를 넣었습니다. 두 회차 모두 `message`에서 “disk full”을 찾은 `match_phrase`와 ES|QL `MATCH_PHRASE`는 문서 1만 반환했습니다.
- **색인하지 않은 텍스트.** 같은 두 문장을 `index: false`인 `text` 필드 `raw`에도 넣었습니다. 두 회차 모두 `match_phrase`로 “disk full”을 찾으면 문서 1만, `term`으로 “disk”를 찾으면 두 문서 모두 일치했습니다. 새 응답에서 `raw`의 두 검색 모두 일치한 문서의 점수는 1이었습니다. [공식 문서](https://www.elastic.co/docs/reference/elasticsearch/columnar)에 따르면 `index: false`인 `text`와 `match_only_text`에 대한 전문 검색은 값을 읽고 분석하므로 `search.allow_expensive_queries: false`에서 거절됩니다. 이 제한과 실제 부하에서의 비용은 시험하지 않았습니다.
- **긴 키워드.** `tag`를 `ignore_above: 10`인 `keyword`로 매핑하고 영문 소문자 26자를 넣었습니다. 두 회차 모두 standard에서는 `_ignored`에 `tag`가 남고 `term` 검색은 0건, ES|QL 값은 `null`이었습니다. columnar에서는 검색 결과가 1건이었고 ES|QL로 원래 값을 읽었습니다. mapping에 보이는 `ignore_above`만으로 긴 값이 제외된다고 판단하면 안 됩니다.
- **잘못된 숫자.** `ignore_malformed: true`인 `long` 필드 `n`에 `not-a-number`를 넣자 두 모드 모두 ES|QL에서 `n`이 `null`이었습니다. columnar에서는 `_ignored`에 `n`이 남고 `_source`에서 원래 문자열을 읽을 수 있었습니다. [내부 저장 열](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/doc-values)인 `n._on_failure`는 mapping과 `docvalue_fields`에 보이지 않았고 ES|QL로 이름을 지정하면 두 번 모두 HTTP 400과 `Unknown column` 오류가 돌아왔습니다.

**32,766바이트를 넘는 값은 별도로 확인하세요.** Hosted 주석의 두 33,000바이트 요청은 `index`와 `ignore_above`가 동시에 달랐습니다. 자체 관리형에서 원래 두 요청을 반복한 뒤 두 설정을 따로 바꿨습니다. 매 회차 `index` 생략·`false`·`true`에 각각 `ignore_above` 생략과 10을 조합했습니다. 각 조합에 ASCII 문자 `x`를 32,766·32,767·33,000바이트로 만들어 한 건씩 보냈습니다.

두 회차 총 36건 중 `index: true`에서는 32,766바이트 4건이 저장됐고 더 긴 8건은 모두 길이 제한으로 HTTP 400이었습니다. `index`를 생략하면 실제 값은 `false`였고, 명시적으로 `false`를 지정한 경우까지 합친 24건은 모두 HTTP 201이었습니다. 조합별 저장 건수는 `index: true`일 때 3건 중 1건, 나머지는 3건 중 3건으로 두 회차가 같았습니다. 이 범위에서 `ignore_above`를 바꿔도 결과는 같았습니다.

[Columnar 문서](https://www.elastic.co/docs/reference/elasticsearch/columnar)는 32,766바이트 초과 시 색인이 실패한다고 설명합니다. 이번에 색인하지 않은 필드에서 관측한 성공 응답으로 긴 값의 검색이나 이관 호환성을 보장할 수 없습니다. 운영 입력의 길이 제한은 유지하세요. 9.6 이전에 만든 index의 `ignore_above`와 `ignore_malformed`에는 이전 동작이 유지됩니다.

`vectordb_columnar`는 9.6에 추가된 기술 미리 보기 기능입니다. 벡터·하이브리드 검색용으로 `dense_vector`를 색인하고 `text`에 `index_options: positions`와 `norms: true`를 적용합니다. 문자열은 동적 mapping에서 `.keyword` 하위 필드 없이 색인되는 `text`가 됩니다. 이 모드는 시험하지 않았습니다.

### 기존 data stream, integration data stream

- 8.x에서 9.x로 올린 클러스터는 기존 `logs-*-*` data stream이 자동으로 logsdb가 되지 않습니다([Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream#logsdb-availability)).
- template을 바꾸면 다음 rollover부터 적용됩니다. 이미 만들어진 backing index는 그대로입니다.
- integration data stream은 managed template을 그대로 두고 dataset별 [`@custom` component template](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations)을 사용합니다.

먼저 [`GET _component_template/logs-nginx.access@custom`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-component-template)으로 기존 설정을 확인하세요. 아래 `PUT`은 같은 이름의 template을 덮어쓰므로 없을 때만 이 예제를 사용하세요. 이미 있다면 기존 mapping과 설정을 보존하면서 `index.mode`만 반영하세요. rollover 직후 새 backing index에서 설정과 수집 결과를 확인하세요.

```console
PUT _component_template/logs-nginx.access@custom
{
  "template": {
    "settings": {
      "index.mode": "logsdb"
    }
  }
}

POST logs-nginx.access-default/_rollover
```

전환 전에 확인할 항목입니다.

- `host.name`이 keyword가 아닌 다른 타입으로 이미 매핑돼 있으면 mapping 오류가 날 수 있습니다. 이때는 `host.name`을 정렬 목록에서 빼고 `@timestamp`만으로 정렬할 수 있습니다. [`index.sort.field`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/sorting)를 직접 지정하면 `@timestamp`가 mapping에 있어도 [정렬 목록에 자동으로 추가되지 않습니다](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-sort-settings). segment 안에서 그룹별로 최신 로그부터 정렬하려면 마지막 필드에 `@timestamp`를 넣고 `index.sort.order`에서 해당 필드에 `desc`를 지정하세요.
- [9.6.0 trial 두 회차](https://github.com/Munsik/engineering-notes/tree/acd6b036fee784d923cd377ab7210b1ece3028dd/labs/editorial-103/defaults)에서 logsdb의 기본값은 `ignore_malformed: true`, `ignore_above: 8191`, `ignore_dynamic_beyond_limit: true`였습니다. 정수 필드에 문자열 `unknown`을 넣으면 standard는 400, logsdb는 201이었고 후자는 해당 필드를 `_ignored`에 남겼습니다. 모든 mapping 오류가 허용된다는 뜻은 아닙니다.
- `_source`를 그대로 읽는 소비자가 있는지 위의 표로 점검합니다.

## 판단 기준

[9.6.0 Trial의 별도 시험](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts)에서 `route`와 `tags`에 각각 `b, a, b`를 넣었습니다. 두 필드의 첫 값을 읽는 앱이라면 원문에서 `b, b`를 기대합니다. standard index의 synthetic `_source`에서 읽은 첫 값은 `a, a`였고, `route`에만 `synthetic_source_keep: all`을 설정하면 `b, a`였습니다. 두 필드에 모두 설정해야 두 회차 모두 `b, b`로 돌아왔습니다. 값의 집합만 비교하면 네 설정 모두 같습니다.

배열 순서가 같아도 앱이 찾는 키가 달라질 수 있습니다. [9.6.0 Trial에서 같은 문서를 두 번 비교](https://github.com/Munsik/engineering-notes/tree/6d8116d696bc628930bd8c7a2afa99cd7861e358/labs/editorial-103/keys-and-senders)했습니다. standard index의 synthetic `_source`에 `index.mapping.synthetic_source_keep: arrays`를 적용하면 GET으로 읽은 `route`는 원래의 `["b","a","b"]`였습니다. 하지만 최상위 키 `"service.name"`으로 저장한 `"shop"`은 `{"service":{"name":"shop"}}` 구조로 돌아왔습니다. 두 번 모두 최상위에서 그 키를 그대로 찾는 코드는 값을 읽지 못했습니다.

첫 자리가 비어 있으면 담당자가 미정인 앱을 생각해 보세요. [자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/bae74f4be812fa78e124ebe0a38acf9731c6423d/labs/editorial-103/recovery-and-arrays) standard index의 [keyword 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)에 `[null,"b","c"]`를 넣었습니다. `null_value`는 지정하지 않았습니다. 원문 저장에서는 세 자리가 그대로였지만 기본 설정으로 합성한 `_source`를 GET으로 읽으면 `["b","c"]`가 돌아왔습니다. 이대로라면 앱은 b를 담당자로 읽습니다. 해당 필드에 `synthetic_source_keep: all`을 적용하자 첫 자리의 `null`까지 돌아왔습니다. 위치에 의미가 있다면 값뿐 아니라 빈자리와 배열 길이도 대조하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**배열 순서나 키 구조가 바뀌어 앱이 잘못된 결과를 내면 LogsDB 전환을 보류하고 원문 저장을 유지하세요.**

앱 담당자는 먼저 같은 로그를 현재 설정과 후보 설정에 넣고 각 앱이 읽은 값과 선택한 경로를 기록하세요. 검색 시험에서 `logsdb`는 DNS 응답 순서를 유지했지만 최상위 키 `"service.name"`의 값 `"checkout"`은 `service` 객체 안으로 옮겨 갔습니다. 앱이 두 구조에서 모두 기대한 결과를 내면 키 변경만으로 전환을 막을 이유는 없습니다.

보관 기간을 두 배로 늘리려는 운영자는 실제 `index.codec`과 `_source` 모드를 기록하고 같은 입력과 병합 조건에서 문서당 primary 바이트를 재세요. 하루 문서 수와 설정별 문서당 바이트가 일정하면 후보의 문서당 바이트가 현재의 절반 이하여야 같은 용량에 들어갑니다.

9.6.0 Trial 2회차에서 합성 로그 `base`의 64.8% 절감은 기본 압축 대비 수치입니다. 이미 `best_compression`으로 원문을 저장한다면 `logsdb`의 절감률은 `base`에서 44.8%로 부족하고 `fields200`에서 52.4%로 충분합니다. 모든 앱이 기대한 결과를 내고 실제 로그를 대표하는 입력으로 용량 목표를 충족하면 전환을 다시 검토하세요.

</aside>

```mermaid
flowchart TD
    S["로그 저장 용량을<br/>줄이고 싶다"] --> L{"synthetic _source를<br/>쓸 수 있나?"}
    L -- 아니오 --> BC["best_compression<br/>(logsdb를 켜도 _source는 STORED)"]
    L -- 예 --> F{"_source를 원문 그대로<br/>읽는 소비자가 있나?"}
    F -- 있음 --> K["원문 저장 유지<br/>소비자와 원문 일치 여부 확인"]
    F -- 없음 --> P{"preview 기능을<br/>운영에 써도 되나?"}
    P -- 아니오 --> LD["logsdb"]
    P -- 예 --> C{"keyword term 필터와<br/>집계 지연이 늘어도 되나?"}
    C -- 예 --> LC["logsdb_columnar<br/>(별도 data stream에서 시험)"]
    C -- 아니오 --> LD
```

| 상황 | 권장 |
| --- | --- |
| 보관 기간 연장 sizing | 지금 쓰는 설정을 baseline으로 잡고, 공개 가능한 같은 합성 입력을 두 설정에 넣어 문서당 바이트를 측정한다. 공개 자료의 절감률을 그대로 곱하지 않는다 |
| 이미 `best_compression`을 쓰는 로그 | 9.6.0 2회차에서 logsdb는 `std-bc` 대비 `base` 44.8%, `hicard` 39.6%, `longmsg` 34.2% 작았습니다. 현재 로그와 비슷한 입력으로 다시 재세요. |
| 필드가 많은 로그 | 합성 로그 `fields200`에서 logsdb는 `std` 대비 72.7%, `std-bc` 대비 52.4% 작았습니다. 필드 수가 같아도 값의 분포와 원문 비중을 다시 확인하세요. |
| 긴 stack trace가 많은 로그 | `longmsg`에서 `std-syn`보다 `std-bc`가 작았습니다. 긴 메시지의 비중을 맞춰 두 설정을 비교하세요. |
| 운영 중인 data stream을 logsdb로 전환 | 같은 시간과 유입량에서 CPU 여유, 처리 문서 수, [`write_coordination`과 `write`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)의 `rejected` 증가량을 각각 비교합니다. |
| 크기가 기대만큼 줄지 않을 때 | `_disk_usage`로 필드별 크기를 보고, 고 cardinality ID 필드가 index와 doc values를 모두 갖고 있는지 확인한다 |
| 우리 데이터의 절감률을 미리 보고 싶을 때 | 격리한 두 data stream에 같은 입력을 넣고 쓰기를 멈춘 뒤 [force merge](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)합니다. primary의 문서당 바이트를 비교하고 원인은 `_disk_usage`로 확인합니다. 측정 코드는 `labs/data/storage-footprint/run.py`에 있습니다. |

## 참고 문서

- [Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)
- [Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)
- [Enable logsdb for integrations](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations)
- [_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)
- [Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)
- [General index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)
- [Analyze the index disk usage API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)
- Search Labs: [LogsDB index mode](https://www.elastic.co/search-labs/blog/elasticsearch-logsdb-index-mode), [One field, one copy: How Elasticsearch columnar storage drops the inverted index](https://www.elastic.co/search-labs/blog/columnar-storage-elasticsearch-index-modes)
- Observability Labs: [Elasticsearch over the years: how LogsDB cuts index size](https://www.elastic.co/observability-labs/blog/elasticsearch-logsdb-storage-evolution)
- Elasticsearch 9.5.5 소스: [`ProjectMetadata.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/cluster/metadata/ProjectMetadata.java), [`LogsdbIndexModeSettingsProvider.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/x-pack/plugin/logsdb/src/main/java/org/elasticsearch/xpack/logsdb/LogsdbIndexModeSettingsProvider.java), [`LogsdbLicenseService.java`](https://github.com/elastic/elasticsearch/blob/v9.5.5/x-pack/plugin/logsdb/src/main/java/org/elasticsearch/xpack/logsdb/LogsdbLicenseService.java)
