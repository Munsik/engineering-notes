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
tags: [modeling, storage]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

수집기가 복구된 뒤 같은 시각에 측정한 디스크 사용량이 두 건 들어왔습니다. 검색하면 한 건만 보입니다. 같은 디스크가 보낸 값을 두 번 받았을까요? 디스크 두 개를 한 시계열로 묶었을까요? 밀린 메트릭을 다시 보내기 전에 원본과 시계열 data stream(TSDS)의 쓰기 응답을 나란히 놓고 어느 항목을 재처리할지 정해 봅시다.

:::note[기준]
- 자체 관리형 Elasticsearch 9.5.5와 9.6.0의 합성 메트릭을 다룹니다. 2026년 12월 27일에 시계열 식별, 쓰기 범위와 다운샘플링 문서를 다시 확인했습니다.
- 실험 노트에 따르면 로컬 Elasticsearch 9.5.5 단일 노드(vCPU 1개, JVM heap 1GB)에서 쓰기 범위와 중복, 과거 index 생성을 Basic으로 시험했습니다. 저장 크기는 Basic과 Trial에서 각각 측정했고, 다운샘플링은 Trial에서 실행했습니다. 기존 9.5.5 결과 파일에는 버전·노드 사양 응답이 없고 라이선스 기록은 저장 크기 결과에만 있습니다. 실험 코드와 결과는 [`labs/data/time-series/`](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series)에 있습니다.
- [새 9.5.5 단일 노드 클러스터 네 곳](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서 Basic과 Trial을 각각 두 번 확인했습니다. 노드마다 CPU 1개와 heap 1 GiB를 사용했습니다. 버전과 라이선스, 설정, 쓰기 항목별 응답은 과거 결과와 분리해 보존했습니다. 재현할 때는 실험 전용 임시 클러스터를 사용하세요.
- 로컬 9.6.0에서 저장 모드별 크기와 5분 다운샘플링을 확인했습니다. 중복 쓰기는 Rancher Desktop에서 9.6.0 Basic 단일 노드를 두 번 새로 띄워 [항목별 응답과 저장 결과](https://github.com/Munsik/engineering-notes/tree/493efcdbad77984b37b2ceab10c8e56382122731/labs/editorial-103/tsds)를 대조했습니다.
:::

[핵심 판단](#key-takeaway)

## TSDS의 구조

TSDS는 `index.mode`를 `time_series`로 설정한 data stream입니다. mapping에서 시계열을 구별하는 필드(차원, dimension)와 측정값을 담는 필드(메트릭, metric)를 지정합니다([Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)).

TSDS는 Elastic Stack과 Elasticsearch, Observability, Security Serverless 프로젝트에서 정식 지원합니다. Vector Database 프로젝트에서는 사용할 수 없습니다. 아래 클러스터 설정과 강제 병합은 자체 관리형 환경을 기준으로 설명합니다.

| 요소 | 의미 | 예 |
| --- | --- | --- |
| dimension | 시계열을 구별하는 값. `time_series_dimension: true` | `host.name`, `metric.name` |
| metric | 측정값. 이 예에서는 `time_series_metric`을 `gauge`(현재 값) 또는 `counter`(재설정 가능한 누적값)로 지정 | `cpu.pct`(gauge), `net.bytes`(counter) |
| `@timestamp` | 측정 시각 | |

같은 차원 값 조합이 한 시계열을 이룹니다. 예를 들어 호스트마다 디스크가 둘이라면 [mapping](../06-mappings-and-fields/)에서 디스크 식별자도 차원인지 확인하세요. 호스트 이름만 차원으로 쓰면 같은 호스트의 두 디스크를 구별할 수 없습니다.

## 중복과 문서 ID

Elasticsearch는 TSDS의 차원 값과 `@timestamp`로 문서 ID를 만듭니다. 먼저 [9.5.5에서 보낸 요청의 항목별 결과](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_b_duplicates.json)를 보겠습니다.

| 넣은 문서 | 응답 |
| --- | --- |
| 첫 문서 | 201 |
| 같은 차원 값, 같은 시각, **다른 값** | 409 version conflict |
| 같은 차원 값, 1초 뒤 | 201 |
| 사용자가 정한 `_id`(`my-fingerprint`) | 400. `_id`는 비워 두거나 Elasticsearch가 만든 값과 같아야 한다는 오류 |

[새 9.5.5 Basic 환경 두 곳](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서도 위와 같은 순서로 201, 409, 201, 400을 받았습니다. 실제로 저장된 측정값은 두 건이었습니다. 충돌한 시각에는 처음 보낸 값 0.5가 그대로 남았습니다.

**재전송과 서로 다른 측정값을 409만 보고 구분할 수 있을까요?** 9.6.0에서는 `host`와 `device`를 차원으로, `used`를 측정값으로 정했습니다. 매번 같은 호스트에서 나온 여섯 건을 하나의 [Bulk 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)에 `create`로 보냈습니다. 아래는 각 회차의 첫 시각을 0초로 맞춘 결과입니다.

| 기기 | 시각 | 측정값 | 바꾼 조건 | 항목 상태 1회 / 2회 |
| --- | ---: | ---: | --- | --- |
| a | 0초 | 10 | 최초 입력 | 201 / 201 |
| a | 0초 | 10 | 그대로 재전송 | 409 / 409 |
| a | 0초 | 25 | 측정값만 변경 | 409 / 409 |
| b | 0초 | 25 | 세 번째 입력에서 기기만 변경 | 201 / 201 |
| a | 1초 | 25 | 세 번째 입력에서 시각만 변경 | 201 / 201 |
| a | 2초 | 25 | 별도 시험으로 `_id`에 `my-fingerprint` 지정 | 400 / 400 |

두 번 모두 Bulk 응답은 HTTP 200이었지만 본문에는 `errors: true`가 표시됐습니다. 각 회차에 여섯 건 중 세 건이 저장됐습니다. 기기 `a`의 0초 값은 처음 보낸 10으로 남았습니다. 두 번째와 세 번째 항목은 같은 ID에서 충돌했습니다. 두 항목을 모두 재전송으로 처리하면 세 번째 항목에만 있던 기기 `a`의 0초 값 25를 놓칩니다.

`items[].create.status`를 입력 순서대로 원본과 대조하세요. 기기와 시각, 측정값이 같아도 원본에서 같은 이벤트의 재전송임을 확인한 뒤에만 재처리 목록에서 빼세요. 값이 다르면 두 원본을 보관하고, 기기 식별자가 빠졌는지 또는 수집기가 시각을 반올림했는지 확인하세요. 수집기를 거치지 않은 실험이므로 전송 건수는 [수집 05](../../ingest/05-count-reconciliation/#중복-찾기와-막기)에서 별도로 대조합니다.

**시각이 달라도 충돌할 수 있습니다.** 자체 관리형 9.6.0 Basic에서 [두 번씩](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision) `host=x`의 15:29:00.000100Z에 10, 15:29:00.000200Z에 25를 보내고 두 번째 측정을 그대로 재전송했습니다. `@timestamp`가 밀리초 단위인 `date`일 때 응답은 201·409·409였고 검색 결과에는 10만 남았습니다. 생산자는 두 시각을 구분해 보냈지만, 밀리초 단위로 저장하면 두 시각이 같아져 25가 처음부터 거절됐습니다.

같은 입력에 [`date_nanos`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/date_nanos)를 쓰자 201·201·409가 돌아왔습니다. 10과 25가 모두 보였고 재전송만 충돌했습니다. 수집 담당자는 생산자 원본과 실제 mapping을 대조하세요. 이 시험과 달리 전송 전에 시각을 밀리초로 잘랐다면 mapping을 바꿔도 잃어버린 자릿수를 복구할 수 없습니다.

## 쓰기 허용 시간 범위

`GET _data_stream/<이름>`으로 시간 범위를 조회하세요. data stream을 구성하는 각 index(backing index)는 **시작 시각 이상, 종료 시각 미만**인 `@timestamp`를 받습니다. 이전 index가 남아 있고 쓰기가 가능하면 rollover 뒤에도 지연 데이터를 받을 수 있습니다. 첫 index의 범위는 생성 시각에서 `index.look_back_time`을 빼고 `index.look_ahead_time`을 더해 정합니다. 9.5.5 실험에서 기본 `index.look_ahead_time`은 9분이었습니다. 현재 [index 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series) 문서는 기본값을 9.6에서 9분, 출시 예정 버전에서 4분으로 적었지만 9.0~9.5는 30분으로 적어 이 실측과 다릅니다. 기본값을 가정하지 말고 위 조회 결과와 [시간 범위](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)를 함께 확인하세요.

[9.5.5 실험](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_a_time_range.json)에서 새 TSDS 두 개에 각각 네 건을 보냈습니다. 아래는 Bulk 항목별 응답입니다.

| 문서 시각 | failure store 없음 | failure store 있음 |
| --- | --- | --- |
| 지금 | 201 | 201 |
| 1시간 전 | 201 | 201 |
| 3시간 전 | 400. 쓰기 가능한 index의 범위 밖 | 201, failure store에 기록 |
| 1시간 뒤 | 400. 같은 오류 | 201, failure store에 기록 |

- failure store를 끈 스트림에서 기준 시각은 2026년 11월 27일 03:59:15 UTC였습니다. 범위는 01:59:15부터 04:08:15 직전까지였습니다. 1시간 전 자료는 들어갔고 3시간 전 자료는 범위를 벗어났습니다.
- 미래 시각이면 수집기 시계도 확인하세요. 이 실험에서 한 시간 뒤는 종료 시각을 넘었습니다.
- [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)는 Stack 9.1부터 정식 지원합니다. 이 실험에서 failure store를 켜자 범위를 벗어난 두 항목에 201과 `failure_store: used`가 함께 표시됐습니다. 두 건은 정상 시계열 집계에서 빼고 실패 원인을 확인하세요. 과부하, 보안 오류와 버전 충돌은 [별도로 추적](../../ingest/02-where-to-parse/#처리-실패-후-문서의-경로)해야 합니다.

[새 Basic 환경 두 곳](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서 위 표의 여덟 항목을 다시 확인했습니다. 초기 쓰기 범위는 생성 시각을 기준으로 2시간 전부터 9분 후 직전까지였습니다. failure store를 켜면 네 항목 모두 201을 받았지만 기본 스트림에 두 건, failure store에 두 건이 들어갔습니다. 이와 별도로 failure store를 끄고 경계 시각 두 개를 시험했습니다. 시작 시각과 정확히 일치하면 201, 종료 시각과 일치하면 400이었습니다.

### 늦게 온 데이터: 과거 backing index 자동 생성(9.5)

[Stack 9.5부터](https://www.elastic.co/docs/manage-data/data-store/data-streams/set-up-tsds) 과거 index 생성을 켜면 기존 TSDS에 빠진 index를 만들 수 있습니다. 이 설정은 클러스터 전체의 TSDS에 적용되며 이미 읽기 전용인 index를 다시 열어 주지는 않습니다. 보존 기한과 index를 읽기 전용으로 바꾸는 첫 수명 주기 작업 중 먼저 도달하는 시점까지만 거슬러 올라갑니다. 미래 쪽 범위는 늘어나지 않습니다([시간 범위](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)).

9.5.5 실험에서는 `data_stream.past_tsdb_index_creation_enabled`를 썼습니다. 현재 [클러스터 설정 문서](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)는 이 이름을 폐기 예정으로 표시하고 `data_streams.past_tsdb_index_creation_enabled`를 권장하지만, 복수형 이름은 Stack에서 출시 예정으로 표시합니다. 적용 전에 대상 버전이 지원하는 이름과 기존 설정값을 확인하세요.

[9.6.0 Basic에서 설정 이름만 따로 확인했습니다](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision/opt1). 두 클러스터 모두 복수형(`data_streams`)으로 설정하면 알 수 없는 설정이라며 400을 반환했습니다. 단수형(`data_stream`)으로 설정하니 200과 함께 조회값이 `true`가 됐고, `null`로 지우자 설정이 사라졌습니다. 이 시험에서는 과거 데이터를 쓰지 않았습니다.

아래는 [9.5.5의 단일 실행 기록](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_c_past_index.json)입니다.

| 설정 | 5시간 전 문서 | 30일 전 문서 |
| --- | --- | --- |
| 끔(기본) | 400 | 미측정 |
| 켬 | 201. 하루 범위의 과거 backing index 생성 | 201. 하루 범위의 과거 backing index를 하나 더 생성 |

- 실험에서 만든 과거 index는 각각 하루를 담당했고 `index.lifecycle.indexing_complete`는 `true`였습니다. 이 data stream에는 보존 기간을 지정하지 않았고 30일 전 문서도 들어갔습니다.
- Elasticsearch는 과거 index의 `index.lifecycle.origination_date`를 `index.time_series.end_time`에 맞춥니다. 보존 기간과 index 수명 주기 관리(ILM) 단계의 기준은 해당 구간의 종료 시각입니다([시간 범위](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)).
- 설정을 켠 뒤 같은 과거 구간에 한 번 더 쓴 문서는 측정 시각이 1분 뒤였습니다. 이 201로 같은 시각의 재전송 결과를 판단할 수 없습니다.
- `data_streams.past_tsdb_index_interval`로 과거 index의 시간 간격을 조정할 수 있습니다. 재처리 기간이 길면 생성된 index와 [shard 수](../04-shards-and-bulk/)를 확인하세요.

[새 Basic 환경 두 곳](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서는 설정을 끈 상태에서 5시간 전 측정값을 거절했습니다. 설정을 켜고 같은 요청, 측정 시각만 1분 늦춘 요청, 30일 전 측정값을 차례로 보내자 세 건 모두 201을 받았습니다. 저장된 측정값은 세 건이었고 하루 범위의 과거 index가 두 개 생겼습니다. 이 실험에는 보존 기간을 지정하지 않았습니다.

## 저장 크기

기존 9.5.5 실험에서 호스트 200대가 10초마다 보낸 메트릭 100분치는 12만 건이었습니다. 문서마다 차원 두 개와 `gauge`, `counter`가 하나씩 있습니다. 세 가지 index 모드로 저장한 뒤 강제 병합(force merge)을 실행하고 크기를 측정했습니다. 아래 MB는 1,000,000바이트입니다. [Basic](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_d_size_basic.json)과 [trial](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_d_size_trial.json)에서 각각 저장 바이트를 문서 수로 나눈 뒤 반올림했습니다.

| index mode | basic: 크기 | basic: 문서당 | trial: 크기 | trial: 문서당 |
| --- | --- | --- | --- | --- |
| standard | 7.2MB | 60.2B | 7.2MB | 59.6B |
| logsdb | 4.9MB | 41.2B | 3.1MB | 25.8B |
| time_series | 4.2MB | 35.2B | 2.0MB | 16.7B |

- `time_series`의 크기는 같은 구독의 standard 대비 Basic에서 58%, trial에서 28%였습니다. 두 결과 파일은 사용한 바이트를 기록했지만 각 절감 원인의 기여도를 따로 측정하지 않았습니다. [03의 라이선스별 확인 절차](../03-storage-footprint/#라이선스가-없으면-synthetic-_source가-경고-없이-stored로-바뀐다)로 실제 `_source` 모드를 대조하세요.

[자체 관리형 구독표](https://www.elastic.co/subscriptions)의 Elastic Metrics 항목을 보면 시계열 데이터베이스와 다운샘플링은 Basic에 포함됩니다. 시계열 index의 [synthetic `_source`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)는 8.17부터 Enterprise 기능입니다(각주 15). 위 표는 모드마다 병합 직후에 한 번만 읽은 값입니다. 용량을 산정하려면 아래의 반복 측정 결과와 비교하고, 실제로 저장할 데이터의 필드별 값 분포를 확인하세요.

## Downsample

[9.5.5 Trial 실험](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_e_downsample.json)에서는 호스트 200대가 10초마다 한 시간 동안 보낸 값을 5분 단위로 묶었습니다. [Downsample API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-downsample)는 Stack 8.7부터 정식 지원합니다. 이 API는 TSDS의 index만 받습니다. 원본에 필드 또는 문서 수준 보안이 설정돼 있으면 사용할 수 없습니다. 실험에서는 호출 전에 원본의 쓰기를 차단했습니다(`index.blocks.write: true`). 밀린 데이터가 있다면 재처리부터 마치세요. 요청에는 `fixed_interval: 5m`만 지정해 기본 방식인 `aggregate`를 사용했습니다.

| 실측 항목 | 원본 | 5분 요약 |
| --- | ---: | ---: |
| 문서 수 | 72,000 | 2,600 |
| 병합 직후 primary 바이트 | 990,344 | 175,144 |

병합 직후에 한 번 잰 이 값만으로 용량을 산정하지 마세요.

**5분 동안 CPU 사용률이 얼마나 높았는지는 알 수 있지만, 어느 10초 구간에서 최고치를 찍었는지는 알 수 없습니다.** 예를 들어 `host-0001`의 요약 문서 한 건은 원본 20건을 담았습니다. `cpu.pct`의 최댓값은 0.997이고 평균은 합계 9.632를 값 개수 20으로 나눈 0.4816입니다. 여러 구간을 합치려면 각 구간의 합계를 모두 더한 뒤 전체 값 개수로 나누세요.

표본 수가 다르면 평균을 어떻게 합쳐야 할까요? [9.6.0 Basic 일반 index에서 두 번 계산했습니다](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/editorial-103/means-and-scores). 5분 구간 두 개에 각각 10·20·30%와 100%·결측 하나를 넣었습니다. [`avg_bucket`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-pipeline-avg-bucket-aggregation)으로 구간 평균 20%와 100%를 똑같이 반영하면 60%입니다. 유효한 측정값마다 같은 비중을 주려면 [`stats`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-stats-aggregation)의 합계 160을 값 개수 4로 나눕니다. 이때는 40%라서 두 번 모두 50% 초과 조건에 걸리지 않았습니다. 이 비교는 합성 값의 계산식만 다룹니다.

[다운샘플링 방식](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)에 따라 남는 정보가 달라집니다. `aggregate`는 gauge의 최솟값, 최댓값, 합계와 값 개수를 보관합니다. Stack 9.3부터 기술 미리 보기로 제공하는 `last_value`는 각 메트릭의 마지막 값만 남깁니다. [9.4부터](https://www.elastic.co/docs/release-notes/elasticsearch) `aggregate`는 누적 counter가 초기화되면 한 구간에 측정값을 두 개까지 남길 수 있습니다. 요약 문서 수만 보고 구간 수를 추정하지 마세요. 이 실험의 표본 한 건으로는 counter 초기화 처리까지 판단할 수 없습니다.

[ILM의 downsample 작업](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-downsample)은 원본을 요약 index로 교체하고 원본을 삭제합니다. hot 단계에서 이 작업을 쓰려면 같은 단계에 rollover 작업도 있어야 합니다. [Serverless에서는 ILM을 사용할 수 없으므로](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management) data stream 수명 주기 설정을 확인하세요. 10초 단위 조사에 필요한 기간을 정한 뒤 [보관 정책](../05-tiers-and-retention/)에 반영하세요.

이미 5분 단위로 요약한 index를 12분 단위로 다시 묶을 수 있을까요? [다시 요약할 때의 간격](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)은 직전 간격의 배수여야 합니다. 15분은 이 조건을 충족하지만 12분은 충족하지 않습니다.

그렇다면 요약을 1분 간격으로 조회하면 어느 호스트에서 먼저 값이 치솟았는지 알 수 있을까요?

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/c3d8ba51e07101dec75a62efbb0d68c45b135a2c/labs/editorial-103/sample-boundaries) UTC 자정과 1분 뒤에 해당하는 값을 호스트 a에 90, 10으로, b에 10, 90으로 기록했습니다. 5분 단위로 요약한 뒤 1분 간격으로 최댓값을 조회하니 두 호스트 모두 자정 구간에만 90이 표시됐습니다. 원본을 같은 간격으로 다시 조회하자 b의 최고치는 a보다 1분 늦었습니다. 요약의 시각은 구간의 시작을 가리킵니다. 급증 순서를 따져야 한다면 원본을 보관하세요.

## 디스크 여유를 두고 다시 잰 저장량

기존 실험 노트에는 디스크 사용률이 96%인 상태에서 병합 워터마크를 99%로 올렸다고 적혀 있습니다. 당시 디스크 통계와 설정 응답은 남아 있지 않습니다. [새 9.5.5 클러스터 네 곳](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서 확인한 병합 워터마크는 모두 95%였고 그대로 뒀습니다.

flush 뒤 primary shard에는 각각 12만 건이 있었습니다. shard의 저장 크기가 디스크 분석 결과와 세 번 연속 일치할 때까지 기다렸습니다. 표는 문서당 바이트를 1회차와 2회차 순으로 표시합니다.

| 9.5.5 | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.372 / 59.325 | 41.061 / 40.979 | 39.488 / 39.489 |
| Trial | 59.422 / 59.964 | 25.700 / 25.749 | 16.703 / 16.703 |

index 설정을 조회하니 Basic의 세 모드와 Trial의 standard는 `STORED`로, Trial의 logsdb와 time_series는 `SYNTHETIC`으로 표시됐습니다. 이 차이만으로 원문 저장 방식이 용량에 미친 영향을 따로 계산할 수는 없습니다. 용량을 산정하기 전에 실제 모드를 확인하세요.

로컬 9.6.0은 시작 시 약 78%가 비어 있었고 설정 변경 없이 호스트 200대 × 10초 주기 × 100분을 모드별로 두 번 적재했습니다. 아래 값은 한 segment로 병합하고 flush한 뒤 크기가 세 번 같을 때의 primary 바이트 ÷ 120,000입니다.

| B/doc | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.5 / 45.4 | 41.1 / 40.9 | 39.5 / 48.3 |
| Trial | 59.0 / 59.1 | 25.7 / 25.7 | 25.4 / 16.7 |

Basic 2회차에는 TSDS가 standard보다 컸습니다. Trial 예비 실험에서 병합 직후 읽은 standard는 59.4 / 6.9까지 벌어졌습니다. 원인을 특정하지 못했습니다. 이 표는 당시 관측값으로만 남깁니다. 용량 계획에는 아래 파일 합계로 검증한 결과를 참고하고 실제 차원 분포로 다시 측정하세요.

별도 Trial에서 5분 경계에 맞춘 72,000건은 두 번 모두 2,400건으로 줄었습니다. 1,776,768 / 2,825,290바이트가 각각 158,376바이트가 됐고 요청은 0.4 / 0.2초였습니다. 200대가 각각 12개 구간을 채우면 2,400건입니다. 앞선 2,600건은 호스트당 평균 13개 구간입니다. 원본의 첫 시각은 기록에 없어 경계 차이가 유일한 원인인지는 확인하지 못했습니다.

[새 9.5.5 Trial 실험 두 회차](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146)에서는 첫 측정 시각을 5분 경계와 그보다 100초 뒤로 바꿔 봤습니다. 5분 경계에서 시작하면 호스트당 12구간으로 2,400건, 100초 늦게 시작하면 13구간으로 2,600건이 됐습니다. 늦게 시작한 경우 호스트마다 첫 구간에 20개, 마지막 구간에 10개 표본이 담겼습니다. 두 회차 모두 각 조건에서 표본 수의 합은 72,000개였습니다. 요약 문서 수가 늘었다면 중복으로 판단하기 전에 집계 구간과 표본 수부터 대조하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [storage.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/storage.json) · [dataenv.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/dataenv.json) · [pilot-storage.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/pilot-storage.json)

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

작을수록 같은 문서를 저장하는 데 필요한 공간이 적습니다. 입력 시각과 차원 분포를 맞추고, 짧은 간격으로 같은 숫자가 반복돼도 별도 측정으로 검산하세요. [디스크 사용량 분석 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage)는 Stack에서 실험 단계입니다. 필드별 추정치의 합이 index 크기보다 작을 수 있습니다. 자원 소모가 커서 격리한 단일 노드에서만 실행했습니다.

[실험 조건과 검산](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [sizes.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/sizes.json) · [settle.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/settle.json) · [modes.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/modes.json)

## 디스크 한 개가 사라진 이유

같은 호스트 `x`에서 같은 시각에 디스크 `a`가 10, `b`가 25를 보냈고 `b`가 같은 값을 한 번 더 보냈습니다. 두 디스크의 값이 하나씩 남아야 합니다. 자체 관리형 Elasticsearch 9.6.0 Basic에서 합성 입력을 두 스트림에 같은 순서로 썼습니다. 두 스트림 모두 `host`로 라우팅했습니다.

호스트만 차원으로 쓰면 응답은 순서대로 201, 409, 409였고 `a`의 10만 남았습니다. `device`도 차원으로 지정한 새 스트림에서는 201, 201, 409였고 `a`의 10과 `b`의 25가 남았습니다. 첫 비교에서는 다른 디스크의 첫 측정과 재전송이 모두 충돌했습니다.

두 번의 실험에서 각 스트림의 항목별 상태와 저장값은 같았습니다. 새 스트림에 두 값이 들어가도 기존 스트림에는 여전히 한 건만 있습니다.

재처리 목록을 만들 때는 누락된 측정값 하나에 재시도 여러 건이 연결될 수 있습니다. 위 사례에서 기존 스트림에 빠진 항목은 `b`의 25 한 건입니다. 반대로 `b`의 25만 저장됐다면 건수는 같아도 복구할 값은 `a`의 10입니다. 저장된 기기와 시각은 맞는데 값이 다르면 생산자가 정정한 기록인지 먼저 확인하세요.

[입력과 원본 응답](https://github.com/Munsik/engineering-notes/tree/229c76ac9cc0e83ec75ea5fe7003db6050172921/labs/editorial-103/series-and-filters) · [핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**409가 난 항목은 원본과 저장값을 대조한 뒤에만 재처리 여부를 결정하세요.** TSDS에 같은 차원 값과 시각으로 새 문서를 만들면 측정값만 바꿔도 기존 문서 ID와 충돌합니다.

호스트만 차원으로 쓴 실험에서 디스크 `a`의 10은 저장됐지만 같은 시각에 `b`가 처음 보낸 25도, 다시 보낸 25도 409였습니다. 충돌은 두 번이지만 저장되지 않은 측정값은 하나입니다.

수집 담당자는 생산자 기록의 기기, 시각, 측정값을 항목별 응답과 저장 문서에 대조하세요. 같은 이벤트의 재전송이고 그 값이 이미 저장됐다면 목록에서 빼세요. 원본이 없으면 폐기와 재전송을 모두 보류하세요. 두 기기가 한 시계열에 묶였다면 기기를 차원으로 지정한 새 스트림의 쓰기 가능 시간을 확인하고 복구 후 두 기기의 값이 하나씩 남았는지 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 디스크별로 메트릭을 수집할 때 | 같은 호스트에서 디스크를 구별할 차원이 있는지 확인 |
| 밀린 문서를 재처리할 때 | 원본을 보관하고 쓰기 가능한 시간 범위와 수명 주기 정책을 대조 |
| 201인데 값이 보이지 않을 때 | `failure_store: used` 여부와 실제 저장 위치 확인 |
| 원본 보관 기간을 줄일 때 | 최고치가 발생한 시각까지 필요한 조사 기간은 원본 유지 |
| 용량을 산정할 때 | 구독과 실제 `_source` 모드를 맞추고 동일한 차원 분포로 다시 측정 |

## 참고 문서

- [Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)
- [Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)
- [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)
- [Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
