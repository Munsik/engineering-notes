---
title: 데이터 설계
description: 데이터를 얼마나, 어디에, 어떤 구조로 둘지 정하는 기준을 shard 내부 구조부터 저장 용량, shard와 bulk, 데이터 tier, mapping과 필드 수, metrics(TSDS)까지 순서대로 정리합니다.
sidebar:
  label: 개요
  order: 0
---

sizing을 하거나 비용 압박이 왔을 때 가장 먼저 부딪히는 질문은 대개 데이터 설계 질문입니다.
보관 기간을 늘리면 디스크가 얼마나 더 필요한지, shard를 몇 개로 나눌지, 오래된 데이터를 어디에 둘지 같은 것들입니다.
이 질문에 답하려면 먼저 shard 안에서 데이터가 어떻게 쌓이는지 알아야 합니다. 저장 용량을 재는 방법, bulk 성능, searchable snapshot 전의 force merge가 모두 같은 구조 위에서 움직이기 때문입니다.

그래서 이 시리즈는 shard 내부 구조부터 시작합니다.

:::note[기준]
- Elasticsearch 9.x 기준입니다. 글마다 맨 위에 기준 버전과 실측 환경을 따로 적었습니다.
- 공식 문서로 확인한 내용에는 출처를 달았습니다. 출처가 없는 판단과 권장은 제 현장 경험에서 나온 것이고, 아직 확인하지 못한 내용에는 "확인 필요"라고 표시했습니다. 소스 코드나 직접 실행한 결과로 확인한 내용은 그 근거를 같이 적었습니다.
- 실측 코드와 결과는 저장소의 [`labs/data/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data)에 있습니다.
:::

## 구성

| # | 주제 | 다루는 내용 |
| --- | --- | --- |
| 01 | [Segment 생명주기](01-segments/) | shard와 Lucene index, segment 파일 구성, refresh와 search idle, indexing buffer, translog와 flush, 삭제와 update, soft delete와 retention lease |
| 02 | [Merge와 force merge](02-merge-and-force-merge/) | TieredMergePolicy와 LogByteSizeMergePolicy, merge가 indexing을 늦추는 조건, force merge를 해도 되는 때와 하면 안 되는 때, 디스크와 snapshot 영향 |
| 03 | [저장 용량 비교](03-storage-footprint/) | `best_compression`, synthetic `_source`, logsdb, `logsdb_columnar`가 무엇을 줄이고 무엇을 잃는지, 절감률을 읽는 baseline, 라이선스와 template에 따라 달라지는 동작 |
| 04 | [Shard와 bulk](04-shards-and-bulk/) | shard 크기 기준과 한도, bulk가 shard별로 쪼개지는 구조, bulk 크기, multi-tenant 설계, hot spotting 진단 순서 |
| 05 | [오래된 데이터](05-tiers-and-retention/) | data tier, fully mounted와 partially mounted searchable snapshot, frozen 조회 지연, `_tier`와 탐지 rule, repository 운영 규칙 |
| 06 | [Mapping과 필드 수](06-mappings-and-fields/) | 필드 하나의 heap 비용, 필드 한도를 넘었을 때 standard, logsdb, failure store의 동작, 이름에 값이 들어가는 필드와 `flattened`, `subobjects`, template 계층과 `@custom`, integration 업그레이드의 타입 충돌 |
| 07 | [메트릭과 TSDS](07-time-series/) | dimension과 metric, 자동 문서 ID와 409, 쓰기 허용 시간 범위와 늦게 온 데이터, 9.5 과거 backing index 생성, 저장 크기, downsample |

## 자주 묻는 질문

| 질문 | 짧은 답 | 자세히 |
| --- | --- | --- |
| 넣은 문서가 왜 바로 검색되지 않나 | 일반 Stack의 기본 주기는 1초입니다. 주기를 명시하지 않으면 검색과 GET 요청이 30초간 없던 shard는 백그라운드 refresh를 쉽니다. Serverless 기본은 5초입니다. | [01](01-segments/#refresh와-search-idle) |
| update만 했는데 디스크가 늘어나는 이유 | update는 옛 문서에 삭제 표시를 붙이고 새 문서를 추가합니다. 옛 문서는 merge가 그 segment를 다시 쓸 때까지 남습니다. | [01](01-segments/#삭제와-update) |
| 대량 적재할 때 refresh를 꺼야 하나 | 적재 중 검색할 필요가 없다면 `-1`을 시험하고 적재 후 기존 설정을 복원하세요. 쓰자마자 조회해야 하는 작업은 지연을 함께 측정하세요. | [01](01-segments/#refresh_interval에-따른-segment-생성-실측) |
| force merge를 정기적으로 돌려도 되나 | 쓰기가 끝난 인덱스에서만 검토하세요. 새로 쓴 segment가 다음 snapshot에 추가될 수 있으므로 실제 증분 크기를 확인하세요. | [02](02-merge-and-force-merge/#하면-안-되는-때) |
| force merge에 디스크가 얼마나 더 필요한가 | `max_num_segments=1`의 여유 공간 권고 상한은 shard 크기의 3배입니다. 관측한 2.46배와 2.96배는 작업 전 대비 primary의 최대 총크기입니다. | [02](02-merge-and-force-merge/#실측-force-merge-전후) |
| 로그 index와 카탈로그 index의 merge가 다른가 | 9.5.5에서는 shard를 열 때 date 타입의 `@timestamp`가 있는지 확인하세요. 나중에 동적 매핑으로 생겨도 이미 열린 shard의 정책이 곧바로 바뀌지는 않았습니다. | [02](02-merge-and-force-merge/#merge-policy는-두-가지다) |
| logsdb를 켜면 디스크가 얼마나 줄어드나 | 9.6.0의 host 50개 표본에서 문서당 바이트가 `default` 대비 약 65%, `best_compression` 대비 약 45% 줄었습니다. host 수와 라이선스를 맞춰 비교하세요. | [03](03-storage-footprint/#크기) |
| basic 라이선스에서 logsdb를 켜면 | 9.5.5와 9.6.0의 Basic 시험에서는 logsdb가 켜져도 `_source`가 원본으로 저장됐습니다. 응답 코드와 함께 실제 source 모드를 확인하세요. | [03](03-storage-footprint/#라이선스가-없으면-synthetic-_source가-경고-없이-stored로-바뀐다) |
| bulk는 몇 건씩 보내야 하나 | 같은 입력으로 크기를 늘리며 처리량과 거절 건수를 보세요. 1,000건을 보낸 마지막 요청은 758.1 KiB와 756.5 KiB였습니다. shard별로 나뉜 건수도 확인하세요. | [04](04-shards-and-bulk/#실측-bulk-크기-x-primary-shard-수) |
| 고객사마다 data stream을 나눠도 되나 | 30만 건을 공용 3개에 넣을 때 처리량은 분리한 300개의 3.33배와 3.49배였습니다. 보관 기한과 조회 권한을 지킬 수 있을 때만 공유하세요. | [04](04-shards-and-bulk/#실측-tenant별-data-stream-300개-대-공용-data-stream) |
| frozen 데이터는 얼마나 느린가 | ECH 부분 마운트에서 100건을 처음 가져온 서버 시간은 1,832 / 1,789ms, 반복 중앙값은 64.5 / 53ms였습니다. 필요한 데이터가 캐시에 없을 때도 기한을 지키는지 확인하세요. | [05](05-tiers-and-retention/#첫-조회와-반복-조회) |
| 필드 한도 초과 오류가 나면 한도를 올려도 되나 | 9.5.5가 mapper당 1,024바이트로 계산한 값은 추정치입니다. 필드 이름에 값이 들어가는지 먼저 확인하고 구조 변경이나 `flattened`를 검토하세요. | [06](06-mappings-and-fields/#이름에-값이-들어가는-필드) |
| logsdb에서는 필드 한도 오류가 안 나는데 괜찮은가 | `ignore_dynamic_beyond_limit`이 켜져 있으면 한도를 넘은 동적 필드가 매핑되지 않을 수 있습니다. `_ignored`와 실제 검색 결과를 함께 확인하세요. | [06](06-mappings-and-fields/#한도를-넘으면-생기는-일) |
| metrics에도 fingerprint로 중복을 막아야 하나 | 9.6.0에서 같은 시계열과 시각에 재전송해도 값을 바꿔도 409였습니다. 원본 기기와 저장된 값을 대조하세요. 임의의 `_id`는 400이었습니다. | [07](07-time-series/#중복과-문서-id) |
| 수집기가 멈췄다가 밀린 metrics를 보내면 | 쓰기 가능 시간과 `failure_store`를 확인하세요. 실패 저장소로 간 201도 있습니다. 9.5부터 과거 인덱스 자동 생성을 켜도 보존 정책 등의 제한이 있습니다. | [07](07-time-series/#쓰기-허용-시간-범위) |
| 탐지 rule이 frozen 데이터를 조회하지 않게 하려면 | 필수 조회 기간을 먼저 확인하세요. 공간별 설정 `securitySolution:excludedDataTiersForRuleExecution`은 머신 러닝 룰에 적용되지 않습니다. | [05](05-tiers-and-retention/#frozen-데이터를-조회하는-query와-rule) |

## 읽는 순서

01, 02를 먼저 읽기를 권합니다. 뒤의 글들이 저장 용량을 재는 방법과 force merge를 이 두 글의 내용을 전제로 설명합니다.
06, 07은 앞의 글과 독립적으로 읽어도 되지만, 07의 저장 크기 비교는 03의 synthetic `_source` 설명을 전제로 합니다.
03, 04, 05는 같은 synthetic 로그 생성기([`labs/_datagen/`](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen))를 쓰지만 서로 독립적으로 읽어도 됩니다.
