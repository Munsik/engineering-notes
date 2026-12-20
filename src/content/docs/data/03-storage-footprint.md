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
---

보관 기간을 두 배로 늘릴 때 LogsDB의 절감률을 현재 디스크 사용량에 바로 곱해도 될까요? 이미 `best_compression`을 쓰는 팀이라면 기본 압축과 비교한 수치부터 다시 살펴야 합니다.

그래서 같은 로그를 다섯 가지 설정으로 넣고 크기, 적재 비용, 조회 지연, 돌아오는 `_source`를 함께 비교했습니다.
저장 공간이 segment 파일 어디에 쓰이는지는 [01. Segment 생명주기](../01-segments/#저장-공간의-용도별-실측)에서, 비교 전에 force merge를 하는 이유는 [02. Merge와 force merge](../02-merge-and-force-merge/#줄어든-용량)에서 다뤘습니다.

:::note[기준]
- Elasticsearch 9.6.0(Lucene 10.5.2) 기준입니다. 9.5.5(Lucene 10.5.1)에서 먼저 잰 결과와 비교했습니다. 공식 문서는 2026년 12월에 다시 확인했습니다.
- `logsdb`는 8.17부터 GA이고, 9.0부터 새로 만드는 `logs-*-*` data stream에 기본으로 켜집니다. `columnar`, `logsdb_columnar`는 9.5와 9.6에서 tech preview입니다([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)). 9.6에서 바뀐 기본값은 [9.6에서 바뀐 columnar 기본값](#96에서-바뀐-columnar-기본값)에 적었습니다.
- synthetic `_source`는 Enterprise 라이선스가 필요합니다. 실측은 trial 라이선스로 했고, 라이선스가 없을 때의 동작은 basic 라이선스에서 따로 확인했습니다.
- 실측 환경은 로컬 Elasticsearch 9.6.0 단일 노드(vCPU 4, JVM heap 1GB)이고, 2026년 12월 14일에 쟀습니다. 9.5.5는 2026년 11월 26일에 다른 머신(vCPU 1, JVM heap 1GB)에서 쟀습니다. 적재 클라이언트도 같은 머신에서 돌았기 때문에 적재 속도와 조회 지연은 경향만 보고, 크기는 그대로 읽어도 됩니다. 머신이 달라서 적재 속도와 조회 지연은 버전끼리 비교하지 않습니다. 실험 코드와 결과는 [`labs/data/storage-footprint/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint)에 있습니다.
- 9.6의 columnar 기본값 중 `text` 필드, `ignore_above`, `ignore_malformed` 동작은 2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 따로 확인했습니다.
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
내장 `logs@settings` component template도 `index.codec: best_compression`을 넣어 둡니다(로컬 9.5.5와 9.6.0에서 `GET _component_template/logs@settings`로 확인). integration template이나 직접 만든 template은 구성에 따라 다르므로, backing index의 실제 `index.codec`을 먼저 봅니다. 이미 `best_compression`을 쓰는 환경에서 logsdb 전환 효과를 가늠할 때는 standard + `best_compression`을 baseline으로 잡아야 합니다.

## 저장 공간을 차지하는 네 가지 구조

로그 문서 하나는 디스크에 여러 번 저장됩니다.

| 구조 | 담는 것 | 쓰는 곳 |
| --- | --- | --- |
| stored fields (`_source`) | 원본 JSON | 검색 결과, GET, reindex, update |
| inverted index | term에서 문서로 가는 색인 | `term`, `match` 같은 검색 |
| doc values | 필드별 열(column) 저장 | 정렬, 집계, ES\|QL, synthetic `_source` 재구성 |
| points (BKD) | 숫자, 날짜, IP의 범위 색인 | `range` 검색 |

각 설정이 줄이는 대상이 다릅니다.

- `best_compression`: stored fields 압축을 LZ4에서 ZSTD로 바꿉니다. 8.16에서 DEFLATE 대신 ZSTD로 바뀌었습니다([LogsDB storage evolution](https://www.elastic.co/observability-labs/blog/elasticsearch-logsdb-storage-evolution)). 나머지 구조는 그대로입니다.
- synthetic `_source`: 원본 JSON을 저장하지 않고, 조회할 때 doc values와 stored field에서 다시 만듭니다([_source field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field#synthetic-source)).
- `logsdb`: synthetic `_source`, `best_compression`, `host.name`과 `@timestamp` 기준 index sorting, 숫자와 keyword doc values 전용 codec을 한꺼번에 켭니다([Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)).
- `logsdb_columnar`: logsdb의 기본값에 더해, text가 아닌 필드를 doc values로만 저장하고 색인하지 않습니다. mapping도 평탄하게(flat) 바꿉니다([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)).

## 실측: 같은 로그, 다섯 가지 설정

### 실험 방법

- 데이터: 공통 생성기 [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/blob/main/labs/_datagen/loggen.py)로 만든 ECS 형태 synthetic 로그입니다. 기본 데이터셋은 필드 20개 안팎, message 평균 67바이트, JSON 기준 문서당 약 760바이트입니다.
- 데이터셋 4종:
  - `base`: host 50개, 30만 건
  - `hicard`: host 5만 개, 30만 건
  - `fields200`: `attr.*` 필드 180개 추가, 10만 건
  - `longmsg`: message가 1.5KB에서 2.5KB인 stack trace, 10만 건
- mapping: 다섯 설정 모두 같은 명시 mapping을 씁니다. 문자열은 `keyword`, `message`는 `match_only_text`입니다. ECS 로그 template이 `message`를 `match_only_text`로 매핑하는 것과 맞췄습니다.
- 설정 5종: 모두 index template으로 만든 data stream, primary 1개, replica 0개입니다.

| 이름 | 설정 | 실제 적용된 값 |
| --- | --- | --- |
| `std` | `index.mode: standard` | codec `default`, source STORED, 정렬 없음 |
| `std-bc` | + `index.codec: best_compression` | codec `best_compression` |
| `std-syn` | + `index.mapping.source.mode: synthetic` | codec `default`, source synthetic |
| `logsdb` | `index.mode: logsdb` | codec `best_compression`, source SYNTHETIC, 정렬 `host.name` asc, `@timestamp` desc |
| `columnar` | `index.mode: logsdb_columnar` | codec `best_compression`, source SYNTHETIC, 정렬 `host.name` asc, `@timestamp` desc |

- 절차: 5,000건씩 `_bulk`로 적재하고, refresh와 flush 뒤 크기를 측정합니다. 그다음 `max_num_segments=1`로 force merge하고 다시 측정합니다. 비교는 force merge 뒤의 primary `store.size`로 했습니다. 조합마다 두 번 돌렸습니다.

### 크기

9.6.0에서 force merge 뒤 primary 저장 바이트를 문서 수로 나눴습니다. 같은 설정에서 두 회차의 차이는 1% 미만이었습니다. 표는 2회차의 문서당 바이트와 같은 데이터셋의 `std` 대비 감소율입니다. 원본 바이트로 계산한 뒤 마지막에 한 번만 반올림했습니다.

| 데이터셋 | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `base` (host 50) | 334.79 | 213.43 (36.2%) | 153.43 (54.2%) | 117.90 (64.8%) | 64.90 (80.6%) |
| `hicard` (host 5만) | 361.16 | 244.49 (32.3%) | 166.88 (53.8%) | 147.74 (59.1%) | 79.43 (78.0%) |
| `fields200` (필드 200개) | 1,950.86 | 1,117.92 (42.7%) | 612.15 (68.6%) | 531.79 (72.7%) | 205.69 (89.5%) |
| `longmsg` (message 2KB) | 641.55 | 375.27 (41.5%) | 402.84 (37.2%) | 247.09 (61.5%) | 190.49 (70.3%) |

[요약 CSV](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/summary.csv)의 반올림된 열을 다시 반올림하면 일부 값이 달라집니다. 두 버전의 [원본 JSONL](https://github.com/Munsik/engineering-notes/tree/main/labs/data/storage-footprint/results)에서 `store_after_fm`과 `docs`를 사용했습니다.

- **기준 설정에 따라 같은 결과의 의미가 달라집니다.** `base`에서 `std-bc`를 쓰고 있다면 logsdb의 감소율은 44.8%, columnar는 69.6%입니다. 계산의 분모는 334.79가 아니라 213.43바이트에 해당하는 원래 크기입니다.
- host가 50개인 `base`와 5만 개인 `hicard`에서 logsdb의 절감률은 각각 64.8%와 59.1%였습니다. `std-syn`은 54.2%와 53.8%였습니다. host의 종류가 늘면서 정렬 효과가 줄었을 수 있지만 이 비교만으로 정렬의 기여분을 분리할 수 없습니다.
- `fields200`의 `std-syn`은 68.6% 작았습니다. 필드 수가 같은 다른 데이터도 이만큼 줄어드는지는 원문이 차지하는 비중을 봐야 합니다.
- `longmsg`에서 `std-syn`의 절감률은 37.2%, `std-bc`는 41.5%였습니다. 이 데이터에서는 `message` 원문을 따로 저장하는 비용이 큽니다. 아래의 필드별 추정치를 함께 봅니다.
- force merge 전후 크기 차이는 5% 안쪽이었습니다. 가장 큰 차이는 `hicard`의 logsdb(46.4MB에서 44.3MB)였습니다. 이 규모에서는 적재 직후 크기로 sizing해도 크게 틀리지 않았습니다.

### 9.5.5와 달라진 것

두 버전의 2회차를 비교했습니다. 각 행의 괄호는 해당 버전의 `std` 대비 감소율이고, 마지막 열의 분모는 9.5.5의 `columnar`입니다. 나머지 네 설정에서는 버전 간 차이가 문서당 1바이트 미만이었습니다.

| 데이터셋 | `columnar` 9.5.5 | `columnar` 9.6.0 | 차이 |
| --- | --- | --- | --- |
| `base` | 75.67 (77.4%) | 64.90 (80.6%) | 14.24% 감소 |
| `hicard` | 86.79 (76.0%) | 79.43 (78.0%) | 8.47% 감소 |
| `fields200` | 258.45 (86.8%) | 205.69 (89.5%) | 20.41% 감소 |
| `longmsg` | 199.17 (69.0%) | 190.49 (70.3%) | 4.36% 감소 |

`base`의 `columnar`에서 `_disk_usage`가 추정한 doc values 크기는 16.89 MB에서 13.35 MB로 줄었습니다. 필드별 전체 추정치는 `user.name`이 0.86 MB에서 0.44 MB로, `trace.id`가 5.03 MB에서 4.80 MB로 줄었습니다. 수치는 1 MB를 1,000,000바이트로 계산했습니다. 두 버전에 모두 남아 있는 상위 필드만 비교했습니다.

9.6.0 release notes에는 "Use the columnar doc values format by default in columnar index modes"([#161944](https://github.com/elastic/elasticsearch/pull/161944))가 있습니다. 9.5.0의 columnar는 cardinality에 따라 dictionary와 블록 압축을 고르는 기능이 아직 없어 keyword를 블록 압축으로만 저장했습니다([One field, one copy](https://www.elastic.co/search-labs/blog/columnar-storage-elasticsearch-index-modes)).

9.6.0의 [기본 설정](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/StringColumnOptions.java#L112)에서 사전에 담을 문자열 바이트의 상한은 512 KiB입니다. [채택 조건](https://github.com/elastic/elasticsearch/blob/v9.6.0/libs/columnar/src/main/java/org/elasticsearch/columnar/string/DictionaryPolicy.java#L61-L87)은 두 가지입니다. 사전이 값의 90% 이상을 설명해야 하고, 사전의 문자열 바이트가 열의 값 바이트 합계의 20% 이하여야 합니다. 값의 종류가 적은 필드에서 절감 폭이 컸다는 관측과 일치하지만, 필드별로 어떤 인코딩을 골랐는지 직접 추적하지는 않았습니다.

[코덱 선택 코드](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/codec/columnar/ColumnarDocValuesFormatSelector.java#L58-L61)는 columnar 모드와 **index를 만든 버전**을 확인합니다. 9.5 때 만든 index를 9.6에서 강제 병합하는 것만으로는 생성 버전 조건을 충족하지 않습니다. 데이터 스트림이라면 rollover 뒤 새 index를 따로 측정하세요. 업그레이드 전후를 같은 index에서 비교한 실측은 없습니다. 9.6의 columnar는 기술 미리 보기 단계입니다.

### 어디가 줄었나: `_disk_usage`

9.6.0 `base` 2회차, force merge 뒤 `POST <index>/_disk_usage?run_expensive_tasks=true` 결과를 구조별로 합쳤습니다. 단위는 MB입니다.

| 설정 | 전체 | stored fields | inverted index | doc values | points | 가장 큰 필드 |
| --- | --- | --- | --- | --- | --- | --- |
| `std` | 100.4 | 63.4 | 16.6 | 15.5 | 4.6 | `_source` 61.3 |
| `std-bc` | 64.0 | 27.0 | 16.6 | 15.5 | 4.6 | `_source` 26.1 |
| `std-syn` | 46.0 | 8.6 | 16.8 | 15.8 | 4.6 | `trace.id` 17.4 |
| `logsdb` | 35.4 | 1.0 | 14.9 | 16.7 | 2.7 | `trace.id` 17.4 |
| `columnar` | 19.5 | 0.0 | 5.8 | 13.4 | 0.0 | `message` 7.6 |

- `best_compression`은 stored fields만 줄였습니다(63.4MB에서 27.0MB).
- synthetic `_source`를 켜면 stored fields가 거의 사라지고, 남은 8.6MB 대부분은 `message._original`(6.4MB)입니다. `match_only_text`의 원문 보관용 필드입니다.
- `_source`가 빠지고 나면 가장 큰 필드는 32자리 hex인 `trace.id`였습니다(17.4MB, inverted index와 doc values 합). 값이 거의 모두 다른 ID 필드는 정렬과 codec이 줄여 줄 수 있는 것이 적습니다. logsdb 전환 뒤에도 크기가 기대만큼 줄지 않으면, 이런 고 cardinality keyword 필드가 색인과 doc values를 모두 갖고 있는지부터 봅니다.
- `columnar`는 keyword 필드를 색인하지 않아서 inverted index가 `message`의 5.8MB만 남았고, points도 0이 됐습니다. `trace.id`는 4.8MB로 줄었습니다.

`longmsg`에서는 `std-syn`의 `message._original`이 24.5MB로 `std-bc`의 `_source` 전체(22.0MB)보다 컸습니다. logsdb는 같은 원문을 11.1MB로 저장했습니다. 원본 표는 [`results/9.6.0/disk_usage_run2.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/disk_usage_run2.csv)에 있습니다.

### 적재 비용

1회차는 첫 조합에서 JVM warm-up 영향이 커서 2회차 값으로 봅니다. 9.6.0 `base` 기준 Elasticsearch 프로세스 CPU 시간(문서 1천 건당)은 `std` 29.3ms, `std-bc` 29.0ms, `std-syn` 25.8ms, `logsdb` 26.7ms, `columnar` 27.5ms였습니다(실측).
데이터셋별로 `std`와 비교하면 logsdb는 10% 적은 곳(`fields200`)부터 9% 많은 곳(`hicard`)까지 섞여 있었고, 방향이 일정하지 않았습니다. `columnar`는 `fields200`에서 15% 적게 썼고 나머지는 6% 안쪽이었습니다. 9.5.5에서도 `columnar`는 색인하지 않는 keyword 필드가 많은 데이터셋에서 덜 썼습니다.
클라이언트까지 같은 머신이라 10% 안팎의 차이는 측정 오차와 구분하기 어렵습니다. 공식 문서의 "indexing 10%에서 20% 영향"은 이 규모에서는 드러나지 않았다고만 적어 둡니다. 실제 적재 비용은 운영 하드웨어에서 Rally 같은 도구로 재야 합니다.

### 조회 지연

9.6.0 2회차 median(ms)입니다. 같은 요청을 15번 반복했고 request cache는 껐습니다.

| 요청 | `std` | `std-bc` | `std-syn` | `logsdb` | `columnar` |
| --- | --- | --- | --- | --- | --- |
| `service.name` term + 건수 (`base`) | 1.6 | 1.6 | 2.0 | 1.8 | 1.9 |
| `@timestamp` range + `host.name` terms 집계 (`base`) | 3.2 | 2.8 | 3.5 | 3.3 | 8.4 |
| 같은 집계 (`hicard`) | 4.0 | 3.7 | 4.0 | 5.4 | 16.6 |
| `_source` 100건 가져오기 (`base`) | 4.6 | 15.9 | 4.8 | 9.1 | 4.6 |

- `best_compression`은 `_source`를 읽을 때 느립니다. 100건 fetch가 4.6ms에서 15.9ms로 늘었습니다. 공식 문서도 get by id 지연이 10%에서 33% 늘 수 있다고 설명합니다.
- 9.5.5를 vCPU 1개에서 쟀을 때는 logsdb가 `hicard`의 집계에서 `std`보다 두 배 가까이 느렸습니다(5.5ms 대 10.5ms). vCPU 4개에서 잰 9.6.0에서는 4.0ms 대 5.4ms였습니다. Elastic Cloud Hosted 9.5.5에서도 차이가 나오지 않았습니다. 30만 건, host 5만 개, segment 1개로 같은 집계를 15번 보낸 `took` 중앙값이 `std`와 logsdb 모두 6ms였습니다. 다만 그때 문서는 `@timestamp`, `host.name`, `message` 세 필드뿐이었습니다. host 5,000개와 50개(각 100만 건)에서도 두 모드의 차이는 3ms 안쪽이었습니다. 9.5.5 로컬의 두 배 차이는 logsdb의 일반적인 성질이라기보다 vCPU 1개 환경과 문서 구성에서 나온 결과로 봅니다. 고 cardinality 필드로 묶는 집계가 중요하면 운영과 같은 문서로 직접 재 봅니다.
- `columnar`는 keyword에 inverted index가 없어서 term 조건과 집계를 doc values로 처리합니다. 9.6.0에서 term 건수 조회는 `std`와 거의 같았습니다(1.6ms 대 1.9ms). 9.5.5에서는 두 배 넘게 느렸지만 머신이 달라 버전 차이인지는 가리지 않았습니다. `host.name` 집계는 9.6.0에서도 `base`에서 2.6배, `hicard`에서 4배 넘게 느렸습니다. columnar는 9.6에서도 preview이고, 조회 성능은 GA까지 바뀔 수 있는 부분입니다.
- synthetic `_source` 재구성 비용은 이 규모에서는 크지 않았습니다(4.6ms 대 4.8ms).

### 돌아오는 `_source`가 다르다

같은 문서 하나를 네 가지 설정에 넣고 검색으로 조회했습니다. 원본은 아래와 같습니다. `debug`는 `enabled: false`인 객체입니다.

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
| `dns.answers` IP 배열 | 원본 그대로 | `["10.0.0.1", "10.0.0.3"]` 정렬, 중복 제거 | 원본 순서와 중복 유지 | 원본 순서와 중복 유지 |
| `links` 객체 배열 | 원본 그대로 | `{"span_id": [...], "trace_id": [...]}`로 쪼개짐 | 원본 그대로 | `links.trace_id`, `links.span_id` 두 배열로 쪼개짐 |
| `service.name` 점 표기 | 원본 그대로 | `service: {name}` 객체로 바뀜 | `service: {name}` 객체로 바뀜 | `service.name` 그대로 |
| `host.name` | 객체 | 객체 | 객체 | `"host.name"` 평탄한 키 |
| `enabled: false`인 `debug` | 있음 | 있음 | 있음 | 사라짐 |
| 필드 순서 | 원본 순서 | 알파벳순 | 알파벳순 | 알파벳순 |

9.5.5와 9.6.0의 결과가 같았습니다. 결과 원본은 [`results/9.6.0/fidelity.json`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/results/9.6.0/fidelity.json)에 있습니다.

- logsdb는 `index.mapping.synthetic_source_keep` 기본값이 `arrays`라서 배열 순서와 중복, 객체 배열 묶음을 지켰습니다. 대신 그만큼 저장 공간을 더 씁니다([Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-synthetic-source)).
- standard index에 synthetic `_source`만 켜면 keep 기본값이 `none`이라 IP 배열이 정렬되고 중복이 사라졌습니다. DNS 응답처럼 순서와 중복이 의미 있는 필드는 이렇게 바뀝니다.
- `logsdb_columnar`는 객체 배열의 짝을 복원할 수 없고, 매핑되지 않은 내용은 버립니다. 필드 하나만 원본을 보관하는 옵션(`synthetic_source_keep`, `store: true`)도 거부합니다. 짝이 중요한 객체 배열은 `nested`로 매핑해야 합니다([What columnar `_source` preserves](https://www.elastic.co/docs/reference/elasticsearch/columnar#columnar-source-fidelity)).

`_source`를 그대로 읽는 소비자가 있다면 전환 전에 이 차이를 확인해야 합니다. reindex 대상 시스템, `params._source['a.b']`처럼 점 표기로 원본을 읽는 script, 원문 그대로 다른 시스템에 넘기는 연동이 대표적입니다.

## 라이선스와 index template에 따라 달라지는 것

실측 중에 문서만 보고는 놓치기 쉬운 동작 두 가지를 확인했습니다.

### 라이선스가 없으면 synthetic `_source`가 경고 없이 stored로 바뀐다

basic 라이선스에서 확인한 결과입니다. 로컬 9.5.5와 9.6.0이 같았습니다.

| 요청한 설정 | 실제 `index.mapping.source.mode` | 경고 |
| --- | --- | --- |
| `index.mapping.source.mode: synthetic` | STORED | 없음 (HTTP 200) |
| `index.mode: logsdb` | STORED | 없음 |
| `index.mode: logsdb_columnar` | COLUMNAR_STORED | 없음 |

공식 문서도 필요한 subscription이 없으면 logsdb가 원래 `_source`를 쓴다고 설명합니다.
요청한 설정이 바뀌어도 응답에는 아무 표시가 없었습니다. 소스 코드에서는 라이선스가 synthetic `_source`를 허용하지 않을 때 settings provider가 source mode를 덮어씁니다(Elasticsearch 9.5.5 `LogsdbIndexModeSettingsProvider.java`). 필요한 라이선스는 Enterprise입니다(`LogsdbLicenseService.java`).
그래서 sizing에 logsdb 절감률을 넣기 전에 라이선스를 먼저 확인하고, 운영 중에는 backing index의 `index.mapping.source.mode`를 직접 봅니다.

```console
GET logs-*/_settings/index.mode,index.mapping.source.mode,index.sort.field?include_defaults=true&flat_settings=true
```

### `host.name` 정렬은 data stream template으로 줄 때만 붙는다

공식 문서는 logsdb가 기본으로 `host.name`, `@timestamp`로 정렬한다고 설명합니다([Configure a logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure#logsdb-sort-settings)). 로컬 9.5.5와 9.6.0 모두 만드는 방법에 따라 결과가 달랐습니다.

| 만드는 방법 | 결과 `index.sort.field` |
| --- | --- |
| create index 요청에 `index.mode: logsdb`, `host.name`은 keyword로 mapping | `["@timestamp"]` |
| `data_stream`이 없는 index template에 `index.mode: logsdb` | `["@timestamp"]`, `host.name` 필드도 주입되지 않음 |
| `data_stream: {}`가 있는 index template에 `index.mode: logsdb` | `["host.name", "@timestamp"]` |
| `logs-*-*` 이름의 data stream(9.0 이후 기본 동작) | `["host.name", "@timestamp"]` |

소스에서도 같은 조건이 보입니다. 정렬과 필드 주입은 template에서 읽은 index mode를 기준으로 하는데(`LogsdbIndexModeSettingsProvider.java`), template에서 index mode를 읽는 함수는 data stream template이 아니면 값을 돌려주지 않습니다(`ProjectMetadata.java`의 `retrieveIndexModeFromTemplate`).

일반 index 두 개를 만들고 reindex해서 비교하는 방식으로 logsdb 효과를 측정하면, 실제 data stream보다 정렬 이득이 빠진 숫자가 나올 수 있습니다. 이 글의 실험은 모두 data stream template으로 만든 data stream으로 했습니다.

## 적용 방법

### 새 data stream

9.0 이후 클러스터에서 `logs-<dataset>-<namespace>` 이름으로 새로 만드는 data stream은 이미 logsdb입니다. 다른 이름이라면 index template에 index mode를 넣습니다.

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

9.6에서 새로 만드는 columnar index는 [9.5.5와 달라진 것](#955와-달라진-것)에 적은 doc values format 말고도 아래가 다릅니다([Columnar index mode](https://www.elastic.co/docs/reference/elasticsearch/columnar)). 이 글의 크기 실험에서 `message`는 `match_only_text`입니다. `match_only_text`는 원래 position과 norms를 저장하지 않으므로, 아래 `text` 기본값 변경은 크기 결과에 영향을 주지 않습니다.

2026년 12월 14일 Elastic Cloud Hosted 9.6.0에서 columnar index와 standard index를 같은 mapping으로 만들어 비교했습니다. `message`는 `text`, `tag`는 `ignore_above: 10`인 `keyword`, `n`은 `ignore_malformed: true`인 `long`입니다. 요청은 [`labs/data/storage-footprint/columnar-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/storage-footprint/columnar-96.console)에 있습니다.

- `text` 필드의 기본값이 `index_options: docs`입니다. position과 frequency를 저장하지 않고, `index_phrases`나 `position_increment_gap`을 지정하면 저장합니다. `norms`도 기본으로 꺼집니다. lab에서 `message`의 기본값은 columnar index에서 `docs`와 `norms: false`, standard index에서 `positions`였습니다. position이 없어도 `match_phrase`는 오류 없이 동작했고 단어 순서도 지켰습니다. "disk full on node a"와 "full disk on node b" 두 문서에 `match_phrase`("disk full")를 보내면 앞 문서만 나왔고, ES|QL `MATCH_PHRASE`도 같았습니다. 9.6.0 소스(`TextFieldMapper`, `ReanalyzingTextQuery`)를 보면, columnar index에서 position이 없는 `text`에 phrase query가 오면 phrase의 term이 모두 들어 있는 문서를 inverted index로 먼저 좁히고, 그 문서의 값을 doc values에서 읽어 다시 analyze해 순서를 확인합니다. 후보 문서가 많을수록 값을 읽고 분석하는 비용이 늘어나므로, 흔한 단어로 된 phrase를 자주 쓰는 필드는 `index_options: positions`를 직접 지정하는 편이 낫습니다. 비용을 데이터 규모별로 재 보지는 않았습니다.
- `ignore_above`는 받아들이지만 효과가 없습니다. 26자 값을 넣으면 standard index는 `tag`를 버리고 `_ignored`에 남겼고, columnar index는 값을 그대로 저장해 `term` query와 ES|QL 모두에서 나왔습니다. 길이와 상관없이 모든 값을 저장하므로 32766바이트를 넘는 값은 색인 요청이 실패할 수 있습니다. lab에서는 `"index": true`로 지정한 `keyword`에 33,000바이트 값을 넣으면 `immense term` 오류(400)가 났고, `index`를 지정하지 않은 `keyword`에는 같은 값이 들어갔습니다(201).
- `ignore_malformed`로 걸러진 값은 `<필드>._on_failure` 열로 갑니다. lab에서 `n`에 숫자가 아닌 값을 넣으면 두 index 모두 `n`이 비었습니다. 다만 columnar index의 `n._on_failure`는 mapping, `docvalue_fields`, ES|QL(`Unknown column`) 어디에서도 보이지 않았습니다. 9.6.0 소스(`OnFailureStoredValues`)에도 이 열은 synthetic `_source`를 다시 만들 때만 읽고, block loader, ES|QL, aggregation에는 보이지 않는다고 적혀 있습니다. 원래 값(`not-a-number`)은 `_source`에는 그대로 나왔으므로, 걸러진 값을 찾으려면 `_source`를 봐야 합니다. 문서도 mapped field가 받아들였지만 정상으로 색인하지 못한 값은 `_source`로 돌려준다고 적습니다.
- `ignore_above`와 `ignore_malformed`는 9.6 이전에 만든 index에서는 이전 동작을 유지합니다.
- `index: false`인 `text`, `match_only_text`도 검색할 수 있습니다(9.6 preview). `match`, `match_phrase`, `query_string`, ES|QL `MATCH`가 inverted index 대신 값을 읽어 분석합니다. 모든 문서를 읽으므로 expensive query로 분류되고, `search.allow_expensive_queries`가 `false`면 거부됩니다. `term` 같은 term-level query는 9.6부터 전체 값이 아니라 분석된 token과 맞춰 봅니다. term statistics가 없어 맞은 term마다 1점이고, phrase는 한 term으로 칩니다. lab에서 `index: false`로 둔 `raw` 필드에 보낸 `match_phrase`("disk full")와 `term`("disk") 모두 문서를 찾았고, 점수는 1이었습니다.
- 9.6에서 `vectordb_columnar` mode가 preview로 추가됐습니다. vector search와 hybrid search용이고, 다른 columnar mode와 달리 `dense_vector`를 색인하고 `text`를 `index_options: positions`, `norms: true`로 둡니다. 동적 mapping에서 문자열은 `.keyword` multi-field 없이 색인된 `text`가 됩니다. lab에서는 만들어 보지 않았습니다.

### 기존 data stream, integration data stream

- 8.x에서 9.x로 올린 클러스터는 기존 `logs-*-*` data stream이 자동으로 logsdb가 되지 않습니다([Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream#logsdb-availability)).
- template을 바꾸면 다음 rollover부터 적용됩니다. 이미 만들어진 backing index는 그대로입니다.
- integration data stream은 managed template을 직접 고치지 않고 dataset별 `@custom` component template에 넣습니다([Enable logsdb for integrations](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-integrations)).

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

- `host.name`이 keyword가 아닌 다른 타입으로 이미 매핑돼 있으면 mapping 오류가 날 수 있습니다. 이때는 정렬 필드를 바꾸거나 `@timestamp`만으로 정렬합니다.
- [9.6.0 trial 두 회차](https://github.com/Munsik/engineering-notes/tree/acd6b036fee784d923cd377ab7210b1ece3028dd/labs/editorial-103/defaults)에서 logsdb의 기본값은 `ignore_malformed: true`, `ignore_above: 8191`, `ignore_dynamic_beyond_limit: true`였습니다. 정수 필드에 문자열 `unknown`을 넣으면 standard는 400, logsdb는 201이었고 후자는 해당 필드를 `_ignored`에 남겼습니다. 모든 매핑 오류가 허용된다는 뜻은 아닙니다.
- `_source`를 그대로 읽는 소비자가 있는지 위의 표로 점검합니다.

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**저장 비용을 추산할 때는 현재 설정을 기준선으로 다시 재세요.**

`base`에서 logsdb로 바꿨을 때 `std` 대비 64.8%, `std-bc` 대비 44.8% 줄었습니다. 먼저 지금 쓰는 index의 codec과 문서당 바이트를 확인하세요. 복원한 배열의 순서나 값이 달라져 소비자가 오작동하면 크기가 줄어도 전환을 보류하세요.

</aside>

```mermaid
flowchart TD
    S["로그 저장 용량을<br/>줄이고 싶다"] --> L{"Enterprise 라이선스?"}
    L -- 아니오 --> BC["best_compression<br/>(logsdb를 켜도 _source는 STORED)"]
    L -- 예 --> F{"_source를 원문 그대로<br/>읽는 소비자가 있나?"}
    F -- 있음 --> K["logsdb + 해당 필드만<br/>synthetic_source_keep: all"]
    F -- 없음 --> P{"preview 기능을<br/>운영에 써도 되나?"}
    P -- 아니오 --> LD["logsdb"]
    P -- 예 --> C{"keyword term 필터와<br/>집계 지연이 늘어도 되나?"}
    C -- 예 --> LC["logsdb_columnar<br/>(별도 data stream에서 시험)"]
    C -- 아니오 --> LD
```

| 상황 | 권장 |
| --- | --- |
| 보관 기간 연장 sizing | 지금 쓰는 설정을 baseline으로 잡고, 운영 데이터 일부를 두 설정에 넣어 문서당 바이트를 측정한다. 공개 자료의 절감률을 그대로 곱하지 않는다 |
| 이미 `best_compression`을 쓰는 로그 | logsdb 전환 효과는 이 실험 기준 45% 안팎. host cardinality가 높으면 더 작다 |
| 필드가 많은 보안 이벤트, 감사 로그 | `_source` 비중이 커서 logsdb 효과가 크다. 이 실험에서 73% |
| 긴 stack trace가 많은 애플리케이션 로그 | standard에 synthetic `_source`만 켜는 조합은 피한다. 원문 보관 필드가 LZ4로 저장돼 `best_compression`보다 덜 줄었다 |
| 운영 중인 데이터 스트림을 logsdb로 전환 | 일부 스트림에서 같은 유입량을 유지하며 CPU 여유와 write 스레드 풀의 `rejected` 증가량을 비교합니다. 같은 시간 동안 처리한 문서 수도 기록합니다. |
| 크기가 기대만큼 줄지 않을 때 | `_disk_usage`로 필드별 크기를 보고, 고 cardinality ID 필드가 색인과 doc values를 모두 갖고 있는지 확인한다 |
| 우리 데이터의 절감률을 미리 보고 싶을 때 | 하루치 정도를 template 기반 data stream 두 개에 넣고 force merge 뒤 `store.size`와 `_disk_usage`를 비교한다. 측정 스크립트는 `labs/data/storage-footprint/run.py` |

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
