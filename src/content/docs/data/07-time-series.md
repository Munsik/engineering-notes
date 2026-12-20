---
title: "Elasticsearch TSDS의 메트릭 중복과 지연 데이터 처리"
description: "TSDS에서 중복을 조사할 때는 dimension 조합과 시각을 함께 봅니다. 늦게 도착한 메트릭은 해당 시각을 받는 backing index가 있는지 확인합니다."
related:
  - change/11-upgrade-95-96
  - ml/anomaly-detection/02-bucket-span-and-data
  - data/05-tiers-and-retention
sidebar:
  label: 07. 메트릭과 TSDS
  order: 7
---

수집기가 복구된 뒤 같은 시각의 메트릭이 두 건 도착했습니다. 서로 다른 장비의 측정값일까요, 한 장비가 다시 보낸 값일까요? 시계열 데이터 스트림(TSDS)에서는 차원 값과 시각, 쓰기를 받는 시간 범위를 함께 확인해야 합니다.

:::note[기준]
- Elasticsearch 9.5.5 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 실측은 로컬 Elasticsearch 9.5.5 단일 노드(vCPU 1, JVM heap 1GB)에서 했습니다. 시간 범위, 중복, 과거 index 실험은 basic 라이선스로, 저장 크기는 basic과 trial 양쪽으로, downsample은 trial로 했습니다. 실험 코드와 결과는 [`labs/data/time-series/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/time-series)에 있습니다.
- 로컬 9.6.0에서 저장 모드별 크기와 5분 다운샘플링을 확인했습니다. 중복 쓰기는 Rancher Desktop에서 9.6.0 Basic 단일 노드를 두 번 새로 띄워 [항목별 응답과 저장 결과](https://github.com/Munsik/engineering-notes/tree/493efcdbad77984b37b2ceab10c8e56382122731/labs/editorial-103/tsds)를 대조했습니다.
:::

[핵심 판단](#key-takeaway)

## TSDS의 구조

TSDS는 `index.mode: time_series`로 만든 data stream입니다. mapping에서 어떤 필드가 시계열을 구별하는지(dimension), 어떤 필드가 측정값인지(metric)를 지정합니다([Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)).

| 요소 | 의미 | 예 |
| --- | --- | --- |
| dimension | 시계열을 구별하는 값. `time_series_dimension: true` | `host.name`, `metric.name` |
| metric | 측정값. `time_series_metric`이 `gauge`(오르내림) 또는 `counter`(누적 증가) | `cpu.pct`(gauge), `net.bytes`(counter) |
| `@timestamp` | 측정 시각 | |

같은 dimension 값을 가진 문서들이 하나의 시계열이 됩니다. Elasticsearch는 dimension 값으로 routing과 정렬을 하고, 이것이 저장 크기와 문서 ID에 영향을 줍니다.

## 중복과 문서 ID

TSDS는 문서 ID를 dimension 값과 `@timestamp`로 직접 만듭니다. 먼저 [9.5.5에서 보낸 요청의 항목별 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_b_duplicates.json)를 보겠습니다.

| 넣은 문서 | 응답 |
| --- | --- |
| 첫 문서 | 201 |
| 같은 dimension, 같은 시각, **다른 값** | 409 version conflict |
| 같은 dimension, 1초 뒤 | 201 |
| 사용자가 정한 `_id`(`my-fingerprint`) | 400. `_id`는 비워 두거나 Elasticsearch가 만든 값과 같아야 한다는 오류 |

**재전송과 서로 다른 측정값을 409만 보고 구분할 수 있을까요?** 9.6.0에서는 `host`와 `device`를 dimension으로, `used`를 측정값으로 정했습니다. 매번 같은 호스트에서 나온 여섯 건을 하나의 [Bulk 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)에 `create`로 보냈습니다. 아래는 각 회차의 첫 시각을 0초로 맞춘 결과입니다.

| 기기 | 시각 | 측정값 | 바꾼 조건 | 항목 상태 1회 / 2회 |
| --- | ---: | ---: | --- | --- |
| a | 0초 | 10 | 최초 입력 | 201 / 201 |
| a | 0초 | 10 | 그대로 재전송 | 409 / 409 |
| a | 0초 | 25 | 측정값만 변경 | 409 / 409 |
| b | 0초 | 25 | 세 번째 입력에서 기기만 변경 | 201 / 201 |
| a | 1초 | 25 | 세 번째 입력에서 시각만 변경 | 201 / 201 |
| a | 2초 | 25 | 별도 시험으로 `_id`에 `my-fingerprint` 지정 | 400 / 400 |

두 회차 모두 HTTP 200에 `errors: true`가 반환됐습니다. 여섯 건 중 세 건이 저장됐고 기기 a의 0초 값은 처음 보낸 10이었습니다. 두 번째와 세 번째 요청은 같은 문서 ID에서 충돌했지만, 세 번째 값을 버리면 원본의 25가 사라집니다.

먼저 `items[].create.status`와 원본의 기기 식별자를 대조하세요. 두 디스크가 같은 시계열로 묶였다면 dimension을 바로잡아야 합니다. 이 실험은 Elasticsearch에 직접 썼습니다. 수집기의 중복 집계와 전송 건수는 [수집 05](../../ingest/05-count-reconciliation/#중복-찾기와-막기)에서 따로 확인하세요.

## 쓰기 허용 시간 범위

TSDS의 backing index는 각자 받을 수 있는 `@timestamp` 범위(`index.time_series.start_time`, `end_time`)를 가집니다. 현재 쓰기 대상의 종료 시각은 주기적으로 연장됩니다. Rollover 뒤에도 이전 index가 쓰기 가능하고 시각이 그 범위에 속하면 늦게 도착한 문서를 받을 수 있습니다. 기본값으로 첫 backing index는 만든 시각 2시간 전(`index.look_back_time`)부터, 이후 30분 뒤(`index.look_ahead_time`)까지 받습니다([Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds), [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)).

방금 만든 TSDS에 시각을 바꿔 가며 넣었습니다.

| 문서 시각 | failure store 없음 | failure store 있음 |
| --- | --- | --- |
| 지금 | 201 | 201 |
| 1시간 전 | 201 | 201 |
| 3시간 전 | 400. 쓰기 가능한 index 범위 밖 | 201, failure store로 감 |
| 1시간 뒤 | 400. 같은 오류 | 201, failure store로 감 |

- 수집이 몇 시간 멈췄다고 밀린 자료가 모두 사라지지는 않습니다. **쓰기 가능한 각 index의 시작 시각 이상, 종료 시각 미만인지** 문서별로 확인하세요. 위 시험에서 1시간 전 자료는 정상적으로 들어갔습니다. 3시간 전 자료는 과거 index 자동 생성이 꺼진 상태에서 어느 범위에도 들지 않았습니다.
- 한 시간 뒤로 찍힌 자료는 시험 당시의 종료 시각을 넘었습니다. 수집기 시계와 NTP 동기화 상태를 점검하세요. 30분은 기본 설정값으로, 거부 여부는 당시 index의 실제 종료 시각으로 판단합니다.
- 이 시험의 범위 밖 문서는 [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)를 켜면 201과 함께 별도 저장소로 갔습니다. 정상 시계열에 들어간 것인지 응답의 `failure_store` 표시와 실제 저장 위치로 구분하세요. 과부하, 권한 오류와 버전 충돌은 여기에 보관되지 않습니다([수집 02](../../ingest/02-where-to-parse/#처리-실패-후-문서의-경로)). 내장 template으로 만든 시험용 `logs-*-*`에서는 켜져 있었고 `metrics-*-*`에서는 꺼져 있었습니다. 대상별로 `GET _data_stream/<이름>`의 `failure_store.enabled`를 확인하세요.

### 늦게 온 데이터: 과거 backing index 자동 생성(9.5)

9.5부터 클러스터 설정 `data_stream.past_tsdb_index_creation_enabled`를 켜면, 범위 밖의 과거 문서가 오면 그 시각을 담는 backing index를 새로 만듭니다(같은 Time-bound TSDS 문서). 받을 수 있는 과거는 backing index를 read-only로 만드는 첫 lifecycle 동작(downsample, searchable snapshot 등)과 data stream 보존 기간 중 먼저 오는 것 이전까지입니다. 과거 backing index 하나가 담는 기간은 `data_streams.past_tsdb_index_interval`로 정합니다.

| 설정 | 5시간 전 문서 | 30일 전 문서 |
| --- | --- | --- |
| 끔(기본) | 400 | 400 |
| 켬 | 201. 하루 범위의 과거 backing index 생성 | 201. 하루 범위의 과거 backing index를 하나 더 생성 |

- lab에서 만들어진 과거 backing index는 범위가 하루였고, `index.lifecycle.indexing_complete: true`가 붙었습니다. 보존 기간을 지정하지 않은 data stream이라 30일 전 문서도 받았습니다.
- 과거 backing index는 새로 만든 index지만 `index.lifecycle.origination_date`가 `end_time`으로 잡혀, 보존 기간과 ILM 단계는 데이터 시각 기준으로 계산됩니다(같은 문서).
- 과거 문서가 띄엄띄엄 오면 그만큼 작은 backing index가 생깁니다. 다시 보내는 기간이 길면 shard 수가 늘어나는지 같이 봅니다([04](../04-shards-and-bulk/)).

## 저장 크기

호스트 200대가 10초마다 보내는 metrics 100분치(12만 건, 문서마다 dimension 2개, gauge 1개, counter 1개)를 세 가지 index mode로 저장하고 force merge 뒤 크기를 측정했습니다. 아래 MB는 1,000,000바이트입니다. [Basic](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_basic.json)과 [trial](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_trial.json)에서 각각 저장 바이트를 문서 수로 나눈 뒤 반올림했습니다.

| index mode | basic: 크기 | basic: 문서당 | trial: 크기 | trial: 문서당 |
| --- | --- | --- | --- | --- |
| standard | 7.2MB | 60.2B | 7.2MB | 59.6B |
| logsdb | 4.9MB | 41.2B | 3.1MB | 25.8B |
| time_series | 4.2MB | 35.2B | 2.0MB | 16.7B |

- `time_series`의 크기는 같은 구독의 standard 대비 Basic에서 58%, trial에서 28%였습니다. 두 결과 파일은 사용한 바이트를 기록했지만 각 절감 원인의 기여도를 따로 측정하지 않았습니다. [03의 라이선스별 확인 절차](../03-storage-footprint/#라이선스가-없으면-synthetic-_source가-경고-없이-stored로-바뀐다)로 실제 `_source` 모드를 대조하세요.
- 적재 시간은 세 가지 모두 12만 건에 4초에서 7초로 큰 차이가 없었습니다.
- 문서가 작고 단순한 synthetic 데이터라 실제 integration의 metrics와는 비율이 다를 수 있습니다. 비율만 참고합니다.

## Downsample

downsample은 오래된 시계열을 더 긴 간격으로 묶어 저장합니다([Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)). 10초 간격 1시간치(호스트 200대, 7만 2천 건)를 5분 간격으로 downsample했습니다.

| | 원본 | 5분 downsample |
| --- | --- | --- |
| 문서 | 72,000 | 2,600 |
| 크기(force merge 후) | 967KB | 171KB |
| 걸린 시간 | | 1.4초 |

downsample된 문서 하나는 이런 형태입니다.

- gauge(`cpu.pct`)는 `min`, `max`, `sum`, `value_count` 네 값을 가진 `aggregate_metric_double`이 됩니다. 평균은 `sum / value_count`로 구합니다.
- counter(`net.bytes`)는 구간의 마지막 값 하나만 남습니다.
- dimension은 그대로 남고, 묶인 원본 수가 `_doc_count`(20)로 남습니다.

운영할 때 주의할 점입니다.

- downsample은 쓰기가 끝난(read-only) backing index에만 할 수 있습니다. ILM이나 data stream lifecycle의 downsample, force merge, searchable snapshot 같은 동작은 backing index의 `end_time`이 지나야 시작됩니다(Time-bound TSDS 문서).
- downsample한 뒤에는 원래 간격의 값이 사라집니다. 짧은 간격의 급등을 찾는 탐지나 용량 분석에 쓰는 기간은 downsample 전 단계에 둡니다.
- 문서 수가 줄어든 비율(약 28분의 1)에 비해 크기는 약 6분의 1로 줄었습니다. gauge 하나가 값 네 개로 늘어나기 때문입니다.

## 디스크 여유를 두고 다시 잰 저장량

기존 9.5.5 실험은 디스크 사용률 96%에서 merge high watermark를 99%로 바꿨습니다. 로컬 9.6.0은 시작 시 약 78%가 비어 있었고 설정 변경 없이 호스트 200대 × 10초 주기 × 100분을 모드별로 두 번 적재했습니다. 아래 값은 한 segment로 병합하고 flush한 뒤 크기가 세 번 같을 때의 primary 바이트 ÷ 120,000입니다.

| B/doc | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.5 / 45.4 | 41.1 / 40.9 | 39.5 / 48.3 |
| Trial | 59.0 / 59.1 | 25.7 / 25.7 | 25.4 / 16.7 |

Basic 2회차에는 TSDS가 standard보다 컸습니다. Trial 예비 실험에서 병합 직후 읽은 standard는 59.4 / 6.9까지 벌어졌습니다. 원인을 특정하지 못했습니다. 이 표는 당시 관측값으로만 남깁니다. 용량 계획에는 아래 파일 합계로 검증한 결과를 참고하고 실제 dimension 분포로 다시 측정하세요.

별도 Trial에서 5분 경계에 맞춘 72,000건은 두 번 모두 2,400건으로 줄었습니다. 1,776,768 / 2,825,290바이트가 각각 158,376바이트가 됐고 요청은 0.4 / 0.2초였습니다. 기존 2,600건과 비교할 때 시작 시각이 경계에 걸리는지도 확인하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [storage.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/storage.json) · [dataenv.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/dataenv.json) · [pilot-storage.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/pilot-storage.json)

## 문서 수가 먼저 늘고 저장량이 늦게 바뀌었습니다

앞 표의 수치를 용량 산정에 그대로 쓰기 어렵습니다. 9.6.0에서 같은 입력을 넣어 **처음 5,000건에서 저장량을 조회하는 경우와 조회하지 않는 경우**를 비교했습니다. 먼저 조회한 TSDS 두 개 모두 120,000건 적재와 병합, flush를 끝낸 뒤에도 `_stats`에 208,549바이트가 보였습니다. 같은 시점에 단일 primary의 Lucene 파일 합계와 `_disk_usage`는 두 회차 모두 3,053,053바이트였습니다. 조기 조회를 생략한 TSDS는 두 회차 모두 처음부터 세 값이 3,052,989바이트로 일치했습니다. 나중에는 세 값이 일치했습니다.

조회하지 않은 조건도 안심할 수 없습니다. standard 2회차의 첫 통계는 6,558,133바이트였고 파일 합계는 7,116,209바이트였습니다. 앞선 예비 실험의 6.9B/문서도 이런 현상과 양립하지만 그때의 파일 기록이 없어 원인을 확정할 수 없습니다.

같은 문서를 새 스트림에 다시 넣고 두 번째는 모드 순서를 뒤집었습니다. 아래는 세 값이 마지막 세 번의 확인에서 일치한 뒤 파일 합계를 문서 수로 나눈 값입니다. 이 표를 앞선 단기 관측보다 우선하세요.

| 모드 | 1회 B/문서 | 2회 B/문서 |
| --- | ---: | ---: |
| basic standard | 58.73 | 59.29 |
| basic logsdb | 40.98 | 40.89 |
| basic time_series | 48.28 | 48.29 |
| trial standard | 59.17 | 58.91 |
| trial logsdb | 25.66 | 25.70 |
| trial time_series | 25.44 | 25.44 |

작을수록 같은 문서를 저장하는 데 필요한 공간이 적습니다. 입력 시각과 차원 분포를 맞추고, 짧은 간격으로 같은 숫자가 반복돼도 별도 측정으로 검산하세요. [디스크 사용량 분석](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-disk-usage)은 부하가 있으므로 여기서는 격리한 단일 노드에서만 실행했습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [sizes.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/sizes.json) · [settle.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/settle.json) · [modes.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/modes.json)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**TSDS에서 측정값만 바꿔도 시각과 dimension이 같으면 중복으로 거절될 수 있습니다.**

같은 기기, 같은 시각에 10을 다시 보내도 25로 바꿔 보내도 409였습니다. 측정값은 이 실험에서 시계열을 구분하는 키에 들어가지 않습니다. 기기만 바꾸자 201이었습니다. 충돌하면 시각과 모든 dimension, 저장된 값을 원문과 대조하세요. 충돌이 없으면 쓰기 허용 시간부터 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| metrics를 직접 설계 | TSDS로. dimension은 "값이 다르면 다른 시계열인가" 기준으로 빠짐없이 |
| 같은 시각 측정값 일부가 사라짐 | 항목별 409와 원본의 기기 번호를 대조하고 dimension 누락 확인 |
| 수집기가 몇 시간 멈출 수 있음 | 9.5 이후 `data_stream.past_tsdb_index_creation_enabled` 검토. 이전 버전은 밀린 metrics 일부를 잃는 것으로 봄 |
| metrics 거부를 추적해야 함 | metrics data stream에도 failure store를 켬 |
| metrics 중복 제거 | 임의의 문서 ID 대신 시계열과 시각을 확인하고 재전송과 값 변경을 구분 |
| 장기 보관 | downsample. 짧은 간격이 필요한 분석 기간은 downsample 전 단계에 둠 |
| 저장 크기 추정 | 라이선스를 먼저 확인. synthetic `_source` 유무에 따라 두 배 가까이 달라짐 |

## 참고 문서

- [Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)
- [Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)
- [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)
- [Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
