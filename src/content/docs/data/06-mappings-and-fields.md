---
title: "Elasticsearch mapping explosion과 필드 한도 초과 대응"
description: "필드 한도를 올리기 전에 값이 매번 새 필드 이름으로 들어오는지 확인합니다. 입력 문서와 template을 대조하고 한도 초과 문서가 어떻게 처리됐는지 확인합니다."
related:
  - change/04-data-definitions
  - ingest/02-where-to-parse
  - operations/07-unstable-cluster
sidebar:
  label: 06. Mapping과 필드 수
  order: 6
---

필드 한도에 걸린 로그를 다시 받으려 합니다. 원문에서 요청 ID가 값이 아니라 필드 이름으로 들어갑니다. 한도를 올릴 때와 한도 밖의 필드를 색인하지 않을 때, 나중에 검색할 수 있는 정보는 어떻게 달라질까요?

:::note[기준]
- Elasticsearch 9.5.5 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 실측은 로컬 Elasticsearch 9.5.5 단일 노드(vCPU 1, JVM heap 1GB)에서 basic 라이선스로 했습니다. 실험 코드와 결과는 [`labs/data/mappings-and-fields/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/mappings-and-fields)에 있습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 동적 mapping과 사전 mapping의 첫 쓰기 비용도 두 차례 확인했습니다.
:::

[핵심 판단](#key-takeaway)

## 필드가 비용이 되는 지점

`index.mapping.total_fields.limit`(기본 1,000)은 leaf 필드만 세지 않습니다. object mapping, multi-field, field alias, 매핑된 runtime field가 모두 들어갑니다([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). `host.os.name` 하나에도 `host`, `os` object mapper가 따라옵니다.

| 비용 | 내용 | 근거 |
| --- | --- | --- |
| cluster state | 모든 노드가 mapping을 cluster state로 들고 있음 | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| data node heap | 데이터를 들고 있는 노드는 index의 매핑된 필드마다 heap을 더 씀. `_nodes/stats`의 `indices.mappings.total_estimated_overhead`로 봄 | 같은 문서 |
| segment | segment마다 매핑된 필드의 이름 복사본을 들고 있음. segment가 많고 필드가 많을수록 커짐 | 같은 문서 |
| master | 새 필드가 생길 때마다 mapping 갱신이 master를 거쳐 모든 노드에 퍼짐. 폭증하면 `put-mapping` 작업이 밀림 | [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion) |
| Kibana | data view가 필드 목록을 읽음. 필드가 많으면 Discover가 느려지거나 rule payload가 한도를 넘음 | 같은 문서 |

필드는 index를 만든 뒤에는 줄일 수 없습니다(같은 문서). 줄이려면 새 mapping으로 reindex하거나, 다음 rollover부터 새 template을 적용하고 옛 index가 보존 기간을 지나 지워지기를 기다려야 합니다.

### 실측: 필드 수에 따른 heap 추정치

index 하나에 숫자 필드를 n개 가진 문서를 넣고, 노드의 `total_estimated_overhead`가 얼마나 늘었는지 봤습니다.

| 필드 수 | mapping JSON 크기 | heap 추정치 증가 | 첫 문서(mapping 갱신 포함) | 같은 문서 두 번째 |
| --- | --- | --- | --- | --- |
| 100 | 2.8 KiB | 117 KiB | 50ms | 23ms |
| 1,000 | 27.4 KiB | 1,017 KiB | 130ms | 51ms |
| 5,000 | 136.8 KiB | 5,017 KiB | 363ms | 171ms |
| 20,000 | 547.0 KiB | 20,017 KiB | 1,202ms | 640ms |
| 50,000 | 1,367.3 KiB | 50,017 KiB | 2,764ms | 1,932ms |

- [9.5.5 계산식](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374)은 전체 매퍼 수에 1,024바이트를 곱합니다. [다섯 입력의 결과](https://github.com/Munsik/engineering-notes/blob/main/labs/data/mappings-and-fields/results/exp_a_field_count.json)는 모두 숫자 필드 수에 17을 더한 값과 같은 KiB 증가량을 보였습니다. 예를 들어 숫자 필드 100개에서 증가량은 117 KiB입니다. 원본만으로 추가 17개의 구성을 확정할 수 없습니다. 이 값은 실제 heap 사용량을 측정한 결과가 아닙니다.
- 이 추정은 **index 하나마다** 붙습니다. 같은 기준으로 계산하면 필드 5만 개짜리 backing index가 data node에 300개 있을 때 추정치만 약 14 GiB입니다. 실제 heap이 정확히 이만큼인지는 이 실험으로 확인하지 않았습니다.
- 첫 쓰기에 mapping 갱신이 포함됩니다. 두 요청의 시간 차이에는 초기화와 refresh 비용도 섞이고 단일 노드라 노드 간 전파는 빠집니다.

<span id="한도를-올린-결과-현장-사례"></span>

### 한도를 올리기 전에 확인할 것

필드 수가 많은 index에서 메모리 부족과 병합이 같은 시각에 발생하더라도 시각만으로 원인을 단정할 수 없습니다. 노드별로 필드 수와 segment 수, heap 사용량을 같은 구간에 기록하고 입력 구조를 바꾼 뒤 다시 비교하세요.

[UUID를 키로 사용한 합성 실험](https://github.com/Munsik/engineering-notes/blob/main/labs/data/mappings-and-fields/results/exp_c_uuid_keys.json)에서 logsdb는 2,000건을 모두 받았지만 마지막 문서의 키를 찾는 query는 0건이었습니다. 한도 변경을 검토할 때는 첫 문서와 마지막 문서에 모두 검색 가능한 키가 남았는지 확인하세요.

## 한도를 넘으면 생기는 일

한도가 1,000인 상태에서 키 1,200개를 가진 문서 하나를 세 가지 대상에 넣었습니다.

| 대상 | 응답 | 결과 |
| --- | --- | --- |
| standard index | 400 | `Limit of total fields [1000] has been exceeded`. 문서 거부 |
| logsdb index | 201 | 키 498개만 매핑하고 702개는 `_ignored`에 기록. 매핑되지 않은 키로는 검색되지 않음 |
| standard data stream + failure store | 201 | 문서가 failure store로 감(`document_parsing_exception`) |

- logsdb와 `logsdb_columnar`는 `index.mapping.total_fields.ignore_dynamic_beyond_limit`이 기본 `true`입니다. 한도를 넘는 동적 필드를 매핑하지 않고 `_ignored`에 남깁니다. 다른 index mode는 기본 `false`라 거부합니다([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). 원본 값은 `_source`에 남지만 그 키로 검색, 집계는 안 됩니다.
- 그래서 logsdb에서는 한도 초과가 오류가 아니라 **조용한 검색 누락**으로 나타납니다. data stream별 `_ignored` 비율을 지켜봅니다([수집 06](../../ingest/06-flow-dashboard/)).
- 키 1,200개 중 498개만 매핑된 이유는 동적 문자열 mapping이 `text`와 `.keyword` 두 필드를 만들기 때문입니다. index template 없이 만든 index의 기본 동작입니다. 내장 `logs` template을 쓰는 `logs-*-*` data stream에서는 새 문자열 필드가 `keyword` 하나로 mapping됐습니다(실측). 같은 한도라도 mapping 규칙에 따라 담을 수 있는 키 수가 두 배 차이 납니다.

## 이름에 값이 들어가는 필드

필드 폭증의 흔한 원인은 필드 이름에 값이 들어가는 구조입니다. `stats.<요청 ID>.latency`, `monitoring.dataset.<UUID>.events`처럼 키가 끝없이 새로 생깁니다. UUID 3,000개 중 문서마다 3개를 키로 쓰는 문서 2,000건을 넣었습니다.

| mapping | 적재된 문서 | 매핑된 필드 | 첫 문서의 키로 검색 | 마지막 문서의 키로 검색 |
| --- | --- | --- | --- | --- |
| object(기본, standard) | 123 / 2,000 | 997 | 됨 | 안 됨(문서가 거부됨) |
| object(logsdb) | 2,000 / 2,000 | 999 | 됨 | 안 됨(키가 `_ignored`로 감) |
| `flattened` | 2,000 / 2,000 | 4 | 됨 | 됨 |

`flattened`는 object 전체를 필드 하나로 매핑하고, 안의 값을 모두 keyword로 색인합니다([Flattened](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)). 대신 잃는 것이 있습니다.

- 값이 모두 keyword입니다. 숫자 range query도 문자열로 비교하고, 정렬도 사전순입니다.
- 키에 wildcard를 쓸 수 없고, highlight가 안 됩니다.
- 9.4부터 `properties`로 특정 키만 타입을 지정해 따로 mapping할 수 있습니다(같은 문서). 자주 쓰는 키 몇 개는 이렇게 타입을 따로 지정합니다.

가장 좋은 해법은 구조를 바꾸는 것입니다. 값을 키 이름에서 빼서 `{"dataset_id": "<UUID>", "events": 12}`처럼 배열이나 별도 문서로 두면 필드 수가 고정됩니다. 소스를 바꿀 수 없을 때 ingest pipeline에서 이렇게 바꾸거나, `flattened`로 받습니다.

## Mapper 수를 줄이는 설정

| 방법 | 효과 | 주의 |
| --- | --- | --- |
| 문자열을 `keyword` 하나로 매핑하는 dynamic template | 문자열 키당 mapper 2개가 1개로 | 전문 검색이 필요한 필드는 따로 `text`나 `match_only_text`로 지정 |
| `subobjects: false` | 중간 object mapper를 만들지 않음. ECS식 문서에서 mapper 37개가 30개로 줄었음(실측). `host.os.name` 검색은 그대로 됨 | 그 아래에 object를 둘 수 없음. 이미 만든 mapping에서는 바꿀 수 없어 새 index부터 적용([subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)) |
| `dynamic: false` | mapping에 없는 필드는 `_source`에만 남고 매핑되지 않음 | 나중에 필요하면 runtime field나 ES\|QL로 읽음. 검색은 느림 |
| `dynamic: strict` | mapping에 없는 필드가 오면 문서 거부 | failure store와 같이 써야 유실을 피함 |

`subobjects: false`의 mapper 감소는 공식 문서에도 ECS식 mapping에서 효과가 크다고 나옵니다([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)).

## Template 계층과 이름

설정을 어디에 넣느냐에 따라 integration 업그레이드 뒤에도 유지되는지가 달라집니다.

- Elasticsearch 내장 template(`logs-*-*`, `metrics-*-*` 등)의 priority는 100이고, Fleet integration이 만드는 template은 200까지 씁니다. Fleet을 쓰는 클러스터에서 이 패턴에 직접 index template을 만들면 integration template을 덮어쓸 수 있습니다([Templates](https://www.elastic.co/docs/manage-data/data-store/templates)).
- 그래서 integration data stream의 설정과 mapping은 `@custom` component template에 넣습니다. 범위별로 세 가지가 있습니다([Data streams](https://www.elastic.co/docs/reference/fleet/data-streams)).

| 이름 | 범위 |
| --- | --- |
| `<type>@custom`(예: `logs@custom`) | 그 type의 모든 data stream |
| `<package>@custom`(예: `system@custom`, 9.1 GA) | 그 integration의 모든 data stream |
| `<type>-<dataset>@custom`(예: `logs-system.auth@custom`) | 그 data stream 하나 |

- template을 바꿔도 이미 있는 backing index는 그대로입니다. 다음 rollover부터 적용됩니다.
- namespace는 환경, 팀, 사업 단위로 나누는 데 씁니다(최대 100 byte). 권한을 namespace 패턴으로 줄 수 있습니다(같은 문서). 다만 namespace를 고객사처럼 수가 많은 단위로 나누면 data stream과 shard가 그만큼 늘어납니다([04](../04-shards-and-bulk/#실측-tenant별-data-stream-300개-대-공용-data-stream)).

## Integration 업그레이드와 타입 충돌

integration을 업그레이드하면 template이 바뀌고, 다음 backing index부터 새 mapping이 적용됩니다. 어떤 필드의 타입이 바뀌면 같은 data stream 안에서 backing index끼리 타입이 달라집니다.

- 같은 필드가 기존 index에서는 `keyword`, 새 index에서는 `long`이라면 두 index를 함께 조회하는 집계와 정렬을 각각 시험하세요.
- 새 타입에 맞지 않는 값을 넣어 응답을 확인하세요. 실패 저장소가 켜져 있다면 그쪽도 조회하고, `ignore_malformed`가 적용됐다면 저장된 문서의 `_ignored`를 확인합니다.
- 필드가 한도에 가까운 data stream은 새 template의 필드가 더해지면서 업그레이드가 실패할 수 있습니다.

업그레이드 전후의 확인 순서는 [수집 02](../../ingest/02-where-to-parse/#운영)에 정리했습니다. 이미 conflict가 생긴 필드는 ES|QL에서 타입을 변환해 읽거나, 옛 backing index가 보존 기간을 지나 지워지기를 기다립니다.

<span id="필드-5만-개를-언제-정의할까"></span>

## 필드 5만 개의 정의 시점

로컬 9.6.0에서 필드 100~50,000개를 새 index에 넣고 두 번째 회차에는 실행 순서를 뒤집었습니다. 5만 개에서 `refresh=true`인 첫 쓰기는 dynamic이 1,092.14 / 971.10ms, 미리 정의하면 468.48 / 381.71ms였습니다. 두 번째 쓰기도 각각 463.49 / 400.96ms와 433.32 / 365.78ms가 걸렸습니다.

생성 요청과 첫 쓰기의 왕복 시간을 더하면 1,131.46 / 1,037.86ms 대 1,088.54 / 893.66ms로 차이가 줄어듭니다. 첫 요청 지연이 문제라면 미리 만들고, rollover 비용이 문제라면 생성 시간까지 보세요. 단일 노드라 다른 노드로 전파하는 비용은 빠집니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [mapping.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/mapping.json) · [pilot-dataenv.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/pilot-dataenv.json)

## 판단 기준

필드 한도를 1로 두고 `x`만 매핑한 뒤 `y`도 보냈습니다. 기본 처리에서는 문서가 거절됐습니다. `ignore_dynamic_beyond_limit`을 켜자 두 값이 원문에 남았지만 `exists`로 `y`를 찾은 결과는 0건이었습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

검색되지 않는 이유도 구별해야 합니다. [9.6.0에서 두 번](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries) `keyword`에 `ignore_above: 3`을 두고 `abc`, `abcd`, `null`, 필드가 없는 문서를 하나씩 넣었습니다. `exists`는 `abc`만 찾았습니다. [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에는 `abcd`가 들어간 문서에서만 해당 필드명이 남았습니다. `_ignored`만 세면 값이 비거나 처음부터 빠진 경우를 놓칩니다.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**필드 한도를 높이기 전에 새 필드 이름이 생기는 입력을 찾으세요.**

값이 키로 들어오면 한도를 올려도 다시 찹니다. 원문과 mapping을 대조하고 입력 구조를 고친 뒤 누락되거나 거부된 필드가 검색되는지 확인하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 필드 한도 초과 오류 | 한도를 올리기 전에 어떤 키가 늘고 있는지부터 봄. 필드 이름에 값이 들어가면 구조를 바꾸거나 `flattened` |
| 한도를 올려야 함 | 1,000에서 조금씩. 수만 단위로 올리지 않음. data node heap과 index 수를 같이 계산 |
| logsdb data stream | `_ignored` 비율을 모니터링. 한도 초과가 오류로 드러나지 않음 |
| 키를 예측할 수 없는 object(labels, tags, 외부 API 응답) | `flattened`. 자주 쓰는 키만 `properties`로 타입 지정(9.4 이후) |
| mapping을 직접 정의한 index | 문자열 dynamic template을 `keyword` 하나로. ECS식 깊은 구조면 `subobjects: false` 검토 |
| integration data stream mapping 변경 | 직접 index template을 만들지 않고 `@custom` component template |
| integration 업그레이드 | 업그레이드 직후 failure store, `_ignored`, data view conflict 확인 |

## 참고 문서

- [Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)
- [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Flattened field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)
- [subobjects](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects)
- [Templates](https://www.elastic.co/docs/manage-data/data-store/templates)
- [Elastic Agent data streams](https://www.elastic.co/docs/reference/fleet/data-streams)
