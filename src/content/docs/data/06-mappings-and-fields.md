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
tags: [modeling, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

수집기는 어제 보낸 로그에 201 응답을 받았는데, 요청 ID로 검색하면 결과가 없습니다. 로그마다 `stats.<요청 ID>.latency`의 필드 이름이 달라지고, 쓰기 index는 필드 한도에 도달했습니다. 한도를 높이면 어제 로그도 찾을 수 있을까요? 원문 보관 기한이 끝나기 전에 다시 보낼 문서를 골라야 합니다.

:::note[기준]
- Elasticsearch 9.5.5와 9.6.0 실험을 기준으로 2026년 12월 22일에 공식 문서를 대조하고 24일에 필드 한도 설정을 다시 확인했습니다.
- 실험 README에 따르면 기존 실측은 로컬 Elasticsearch 9.5.5 단일 노드(vCPU 1, JVM heap 1 GB)에서 Basic 라이선스로 했습니다. 당시 결과 파일에는 버전과 라이선스 응답이 남아 있지 않습니다. 실험 코드와 결과는 [`labs/data/mappings-and-fields/`](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields)에 있습니다.
- 2026년 12월 27일에는 새 9.5.5 Basic 노드 두 곳에서 [실험 A~D를 반복](https://github.com/Munsik/engineering-notes/tree/b4b69da913d6f2d52ecadb4907046c24b4da3854/labs/data/mappings-and-fields/confirm144)하고 환경 응답과 Bulk 항목을 모두 저장했습니다. 각 노드는 CPU 1개, JVM heap 1 GiB로 구성했습니다. 아래 표는 기존 수치입니다. 두 가지 보충 시험도 각각 두 번씩 진행했습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 동적 mapping과 사전 정의한 mapping의 생성·쓰기 시간을 두 차례 비교했습니다. 아래 실험은 모두 합성 입력을 썼습니다.
- [자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 logsdb는 Basic에 포함되고 logsdb의 synthetic `_source`는 Enterprise에 표시됩니다. columnar index는 기술 미리 보기 단계입니다. 아래 columnar 예외는 문서로만 확인했습니다. 문서의 9.7 경계는 [9.6.0 릴리스 노트](https://www.elastic.co/docs/release-notes/elasticsearch)와 구분해 읽으세요. 이 글에서 다룬 배포에는 9.7 이후 동작을 적용하지 않습니다.
:::

[핵심 판단](#key-takeaway)

## 필드가 비용이 되는 지점

`index.mapping.total_fields.limit`(기본 1,000)은 leaf 필드만 세지 않습니다. object mapping, multi-field, field alias, 매핑된 runtime field가 모두 들어갑니다([Mapping limit settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)). 기본 설정에서는 `host.os.name` 하나에도 `host`와 `host.os`라는 object mapper가 따라옵니다.

| 비용 | 내용 | 근거 |
| --- | --- | --- |
| cluster state | 모든 노드가 mapping을 cluster state로 들고 있음 | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| data node heap | 데이터를 들고 있는 노드는 index의 매핑된 필드마다 heap을 더 씀. `_nodes/stats`의 `indices.mappings.total_estimated_overhead_in_bytes`로 봄 | 같은 문서 |
| segment | 각 segment에 있는 필드마다 이름 복사본을 들고 있음. segment가 많고 필드가 많을수록 커짐 | 같은 문서 |
| master | 새 필드가 추가되면 master가 변경된 mapping을 모든 노드에 전파함. 폭증하면 `put-mapping` 작업이 밀림 | [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion) |
| Kibana | data view가 필드 목록을 읽음. 필드가 많으면 Discover가 느려지거나 rule payload가 한도를 넘음 | 같은 문서 |

[mapping 갱신 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-mapping)는 필드를 추가하거나 지원되는 매개변수를 바꾸는 용도이고, [기존 필드의 mapping이나 타입은 바꿀 수 없습니다](https://www.elastic.co/docs/manage-data/data-store/mapping/explicit-mapping#update-mapping). 기존 index의 필드 수를 줄이려면 새 mapping으로 reindex하거나, 다음 rollover부터 새 template을 적용하고 옛 index가 보존 기간을 지나 지워지기를 기다려야 합니다.

### 실측: 필드 수에 따른 heap 추정치

각 행은 새 index 하나에 숫자 필드 n개와 `@timestamp`를 담은 같은 내용을 서로 다른 자동 생성 ID로 두 번 쓴 결과입니다. 한도는 n + 100, replica는 0개이고 두 요청 모두 `refresh=true`입니다. 노드 통계에서 생성 직후와 두 번째 쓰기 뒤의 `total_estimated_overhead_in_bytes` 차이를 구했습니다. JSON 크기는 클라이언트에서 `_mapping` 응답을 다시 직렬화한 크기입니다. 바이트 수를 1,024로 나눠 KiB로 표시했습니다. 시간은 클라이언트에서 각 요청을 한 번씩 잰 값입니다.

| 숫자 필드 수 | mapping JSON 크기 | heap 추정치 증가 | 첫 문서(mapping 갱신 포함) | 같은 문서 두 번째 |
| --- | --- | --- | --- | --- |
| 100 | 2.8 KiB | 117 KiB | 50 ms | 23 ms |
| 1,000 | 27.4 KiB | 1,017 KiB | 130 ms | 51 ms |
| 5,000 | 136.8 KiB | 5,017 KiB | 363 ms | 171 ms |
| 20,000 | 547.0 KiB | 20,017 KiB | 1,202 ms | 640 ms |
| 50,000 | 1,367.3 KiB | 50,017 KiB | 2,764 ms | 1,932 ms |

- [9.5.5 계산식](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/IndexService.java#L368-L374)은 전체 mapper 수에 1,024바이트를 곱합니다. [다섯 입력의 결과](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_a_field_count.json)는 모두 숫자 필드 수에 17을 더한 값과 같은 KiB 증가량을 보였습니다. 예를 들어 숫자 필드 100개에서 증가량은 117 KiB입니다. 원본만으로 추가 17개의 구성을 확정할 수 없습니다. 이 값은 실제 heap 사용량을 측정한 결과가 아닙니다.
- 계산 예로, 한 data node에 마지막 행과 같은 backing index가 300개라면 추정치의 합은 약 14.31 GiB입니다(50,017 KiB × 300 ÷ 1,048,576). 이 구성은 실행하지 않았습니다.
- 첫 쓰기에 mapping 갱신이 포함됩니다. 두 요청의 시간 차이에는 초기화와 refresh 비용도 섞이고 단일 노드라 노드 간 전파는 빠집니다.

**어느 index에서 늘었는지 확인하세요.** 숫자 필드 5만 개를 넣은 새 두 회차에서 노드 전체 추정치는 각각 50,063 KiB와 50,017 KiB 늘었습니다. 쓰기 후 매퍼 수는 둘 다 50,063개였지만 시작할 때는 0개와 46개였습니다. 이때 저장한 응답만으로는 다른 index를 구분할 수 없습니다.

[별도 시험 두 번](https://github.com/Munsik/engineering-notes/tree/b4b69da913d6f2d52ecadb4907046c24b4da3854/labs/data/mappings-and-fields/confirm144)에서는 [노드 통계](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats)에 `level=indices`를 지정했습니다. 두 번 모두 대상 index가 50,017 KiB, 지원 중단 경고와 ILM 이력 index가 각각 46 KiB와 34 KiB를 차지했습니다. 대상 index를 지우면 전체 추정치가 다시 80 KiB로 돌아왔습니다. 작은 index 두 곳에서는 숫자 필드 하나와 `@timestamp`를 넣었을 때 매퍼가 18개였고, 필드 정보 조회에서 메타데이터 필드가 16개 나왔습니다. 숫자 필드를 하나 더 넣자 매퍼가 19개가 됐습니다. 이 통계를 보고 필드 한도에서 16개를 빼면 안 됩니다.

<span id="한도를-올린-결과-현장-사례"></span>

### 한도를 올리기 전에 확인할 것

필드 수가 많은 index에서 메모리 부족과 병합이 같은 시각에 발생하더라도 시각만으로 원인을 단정할 수 없습니다. 노드별로 필드 수와 segment 수, heap 사용량을 같은 구간에 기록하고 입력 구조를 바꾼 뒤 다시 비교하세요.

[UUID를 키로 사용한 합성 실험](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_c_uuid_keys.json)에서 logsdb의 Bulk 집계는 2,000건 모두 성공으로 분류했지만 마지막 입력에서 고른 키와 값으로 검색한 결과는 0건이었습니다. 한도 변경을 검토할 때는 첫 문서와 마지막 문서에 모두 검색 가능한 키가 남았는지 확인하세요.

## 한도를 넘으면 생기는 일

[한도 1,000 실험](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_b_field_limit.json)에서는 `@timestamp`, `message`와 문자열 키 `attr.k0000`부터 `attr.k1199`까지 1,200개를 담은 문서를 세 대상에 한 번씩 썼습니다.

| 대상 | 응답 | 결과 |
| --- | --- | --- |
| standard index | 400 | `Limit of total fields [1000] has been exceeded`. 문서 거부 |
| logsdb index | 201 | `attr` 키 498개가 mapping에 등록됨. `_ignored`에 이름 702개. `attr.k1199`의 `exists`는 0건 |
| standard data stream + failure store | 201 | 응답에 `"failure_store": "used"`. `lab-limit-fs::failures`에서 `document_parsing_exception` 확인 |

201을 받으면 먼저 문서가 어디로 갔는지 확인하세요. [Bulk 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)의 `items`를 보낸 순서대로 입력과 짝지어 `_index`, `_id`, `status`, `error`, `failure_store`를 기록하세요. [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)를 쓴 항목은 `::failures`에서 원인을 찾습니다. `failed`이면 이곳에도 저장하지 못했고, `not_enabled`이면 이 기능이 꺼져 있습니다. 두 경우 모두 발신 측 원문을 확보하세요. 버전 충돌이나 권한 오류는 failure store로 가지 않습니다. 일반 index에 들어간 항목은 refresh 뒤 필수 값으로 검색해 예상 ID와 대조하세요.

- [한도 설정](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)에서 `index.mapping.total_fields.ignore_dynamic_beyond_limit`의 기본값이 `logsdb`와 9.7 이전에 생성한 `logsdb_columnar`에서는 `true`이고 그 외에는 `false`입니다. 쓰기 index의 `_settings?include_defaults=true`에서 생성 버전과 실제 설정을 확인하세요. `true`이면 한도 밖의 동적 필드는 mapping에서 빠지고 이름이 `_ignored`에 남습니다.
- 9.7 이전에 생성한 columnar index에서 이렇게 무시된 값은 유실됩니다. 재처리하려면 index 밖에 보관한 원문을 확인하세요. 9.7부터는 columnar index를 만들 때 초과 필드를 무시하도록 지정해도 경고와 함께 설정이 제거됩니다. 생성 후에도 이 설정을 켤 수 없으며 한도를 넘는 쓰기는 실패합니다.
- [logsdb](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream-configure)는 필요한 구독이 없으면 원본을 저장하고, 구독에 따라 [synthetic `_source`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)를 쓸 수 있습니다. 재처리 전에 배열과 키가 원문과 같은지 확인하세요.
- [새 두 회차](https://github.com/Munsik/engineering-notes/tree/b4b69da913d6f2d52ecadb4907046c24b4da3854/labs/data/mappings-and-fields/confirm144)의 mapping에서 `@timestamp`, `message`, `message.keyword`, `attr` 객체가 네 자리를 썼습니다. 등록된 문자열 키 498개가 각각 `text`와 `keyword` 두 자리를 써서 나머지 996자리를 모두 채웠습니다. 실제 수용량은 사용하는 template과 기존 mapping에서 확인하세요.

[수집 06](../../ingest/06-flow-dashboard/)의 지표를 볼 때는 대상과 시간대를 고정하세요. 여기서는 일반 색인 대상에서 [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에 `exists`로 일치한 문서 수를 같은 구간의 전체 문서 수로 나눕니다. 한 문서에 이름이 702개여도 한 건으로 셉니다. 위 logsdb 실험 기록으로 계산하면 1건 중 1건입니다. 거부되거나 failure store로 간 문서는 분모에서 빠집니다. 분모가 0이면 비율을 계산하지 않습니다.

비율이 오르면 `_ignored`에서 필수 필드명을 `term`으로 찾고 mapping의 `ignore_malformed`와 `ignore_above`를 확인하세요. [공식 문서](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-above)에 따르면 9.6부터 생성한 columnar index에서는 `ignore_above`가 적용되지 않습니다. 이전에 생성한 index는 기존 동작을 유지하므로 생성 버전도 확인하세요. 비율이 0이어도 처음부터 필드가 빠진 입력은 놓칠 수 있습니다.

## 이름에 값이 들어가는 필드

[Mapping explosion 문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)는 필드 폭증을 대개 수집 전 데이터 형식의 문제로 봅니다. 그런 형식의 하나가 필드 이름에 값이 들어가는 구조입니다. `stats.<요청 ID>.latency`, `monitoring.dataset.<UUID>.events`처럼 키가 끝없이 새로 생깁니다. UUID 3,000개 중 문서마다 3개를 키로 골라 합성 로그 2,000건을 만들었습니다. 각 설정에 같은 로그를 한 번씩 보냈습니다.

| mapping | 코드가 성공으로 센 Bulk 항목 / 전송 건수 | `properties` 항목 수 | 첫 문서 표본 일치 건수 | 마지막 문서 표본 일치 건수 |
| --- | --- | --- | --- | --- |
| object (standard) | 123 / 2,000 | 997 | 1 | 0 |
| object (logsdb) | 2,000 / 2,000 | 999 | 1 | 0 |
| `flattened` | 2,000 / 2,000 | 4 | 1 | 1 |

[실험 C](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/run.py)의 `bulk()`는 응답 항목 수에서 `status`가 300 이상인 항목 수를 뺐습니다. `status`가 없으면 200으로 간주합니다. standard의 첫 오류는 필드 한도 초과입니다. [결과 파일](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_c_uuid_keys.json)에 나머지 오류 내역은 없습니다.

표의 `properties` 수는 하위 항목까지 세고 multi-field는 제외한 값입니다. 따라서 999를 보고 한 자리가 남았다고 판단할 수 없습니다. 첫 문서와 마지막 문서에서 각각 UUID 하나의 `events` 값으로 `term` 검색을 했습니다. 표의 1은 전체 index에서 그 조합이 한 번 일치한 결과입니다. `_count`로 건수만 조회했으므로 해당 문서가 맞는지, 나머지 키까지 검색되는지는 알 수 없습니다. 마지막 항목의 응답과 `_ignored`도 남아 있지 않아 0건의 원인을 단정할 수 없습니다.

[새 두 회차](https://github.com/Munsik/engineering-notes/tree/b4b69da913d6f2d52ecadb4907046c24b4da3854/labs/data/mappings-and-fields/confirm144)에서는 Bulk 항목 12,000개에 모두 상태 코드가 있었습니다. 매번 standard는 123건을 저장했고 마지막 문서를 포함해 1,877건을 필드 한도 초과로 거부했습니다. logsdb와 `flattened`는 각각 2,000건을 모두 저장했습니다.

마지막 문서의 응답에 있는 ID로 조회한 뒤, 표본 UUID의 `events` 값이 570이라는 `term` 조건을 추가했습니다. logsdb에서는 두 번 모두 ID만으로 문서를 찾았습니다. 원문에 값은 남았지만 UUID 경로 세 개가 모두 `_ignored`에 들어가 있었고, 조건을 더하자 0건이었습니다. `flattened`에서는 두 번 모두 그 ID가 검색됐습니다. 필수 값이 검색되는지 검증하려면 ID와 그 값을 함께 조회하세요.

[`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened)를 `monitoring.dataset`에 적용하면 기본적으로 UUID가 늘어도 그 경로의 mapping은 하나입니다.

- 타입을 따로 지정하지 않은 값은 keyword로 처리합니다. 숫자 range query도 문자열로 비교하고, 정렬도 사전순입니다.
- 필드 경로에서 키의 일부를 wildcard로 대체할 수 없습니다. 값에 대한 `wildcard` query는 지원하지만 highlight는 지원하지 않습니다.
- 고정된 키는 `properties`로 `long` 같은 타입을 지정할 수 있습니다. 해당 값은 이 하위 필드에만 색인됩니다. 상위 `flattened` 필드를 검색하던 query도 점검하세요.
- [Mapping explosion 문서](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)는 Kibana가 `flattened`를 아직 완전히 지원하지 않는다고 적습니다([관련 이슈](https://github.com/elastic/kibana/issues/25820), 2026년 12월 26일 확인 시 열림). 쓰는 화면에서 필요한 키를 조회할 수 있는지 먼저 확인하세요.

예를 들어 UUID별 건수를 숫자로 비교하려면 `{"dataset_id":"A","events":12}`처럼 한 쌍씩 별도 문서로 저장하고 `events`를 숫자 타입으로 지정하세요. [일반 객체 배열](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/array)에 A의 12건과 B의 2건을 함께 두면 A와 2건을 조건으로 검색해도 일치할 수 있습니다. 한 문서 안에서 짝을 유지하려면 `nested` mapping과 `nested` query를 검토하세요.

## Mapper 수를 줄이는 설정

| 방법 | 효과 | 주의 |
| --- | --- | --- |
| 문자열을 `keyword` 하나로 매핑하는 dynamic template | 문자열 키당 mapper 2개가 1개로 | 전문 검색이 필요한 필드는 따로 `text`나 `match_only_text`로 지정 |
| `subobjects: false` | [실험 D](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/data/mappings-and-fields/results/exp_d_subobjects.json)에서 object 7개가 사라지고 leaf와 multi-field 30개가 남음. `host.os.name`은 양쪽 모두 1건 | [호환되는 객체는 자동으로 평탄화](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/subobjects). 하위 `nested` 불가. 기존 설정 변경 불가 |
| `dynamic: false` | 원문을 저장하는 standard index에서 새 필드는 `_source`에만 남음 | [columnar](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dynamic)에서는 9.7 이전에 만든 index의 새 필드가 유실됨. 이후(9.7 이상)에 만든 index는 객체의 `false`를 무시하고 상위 설정을 따름 |
| `dynamic: strict` | 미정의 필드가 있으면 문서 거부 | failure store를 쓰는 data stream은 전송 결과 확인. 그 외에는 발신 측에서 거부 문서를 보관해 수정 후 재전송 |

실험 D의 두 index에서 leaf와 multi-field의 합은 각각 30개였습니다. object까지 더한 수는 37개와 30개입니다. [깊은 필드 경로](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit)의 중간 object를 줄여도 요청 ID마다 leaf가 늘어나는 문제는 남습니다.

정확한 값만 찾는 문자열이라면 [dynamic template](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-templates)으로 mapper 수를 줄일 수 있습니다. [별도 실험](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/editorial-103/review-denominators)에서는 일반 index의 한도를 4로 두고 초과 필드를 무시했습니다. 문서마다 키를 하나씩 바꿔 `k1`, `k2`, `k3`에 차례로 `green`을 저장했습니다. 세 번째 키까지 검색될까요?

로컬 Elasticsearch 9.6.0 Basic에서 두 번 모두 원문 세 건이 남았습니다. 기본 mapping은 첫 두 키에 `text`와 `.keyword`를 만들어 네 자리를 썼습니다. `k3`는 `_ignored`에 남고 `exists`와 `term` 검색은 각각 0건이었습니다. `keyword`만 만들면 두 검색 모두 세 번째 문서 한 건이 일치합니다. 이 방식은 분석기를 쓰는 전문 검색이 필요할 때는 맞지 않고, 키가 계속 늘면 다시 한도에 닿습니다.

## Template 계층과 이름

설정을 어디에 넣느냐에 따라 integration 업그레이드 뒤에도 유지되는지가 달라집니다. [통합 자산 모범 사례](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)에 따르면 통합의 index template과 `@package` component template을 고친 내용은 업그레이드 때 덮어써집니다. `@custom` component template은 지원되지만 잘못 설정하면 색인 실패, 데이터 유실, 업그레이드 실패로 이어질 수 있습니다.

- 여러 [index template](https://www.elastic.co/docs/manage-data/data-store/templates)이 일치하면 우선순위가 가장 높은 하나를 씁니다. `logs-*-*` 등의 내장 template은 100이고 일반적인 Fleet 통합의 기본 template은 200입니다. Stack 9.5부터 [네임스페이스별 template](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom)을 켜면 기본값에 50을 더합니다. 보통 250이고, `dataset_is_prefix: true`인 data stream은 150에서 200이 됩니다. 직접 만든 template을 적용하기 전에 같은 패턴에 어떤 template이 선택되는지 확인하세요.
- 선택된 template의 `composed_of`에서 [Fleet](https://www.elastic.co/docs/reference/fleet/data-streams)의 `@custom` 구성 요소를 확인하세요. 같은 설정이 여러 곳에 있으면 뒤에 있는 구성 요소가 우선합니다. 아래 표는 우선순위가 낮은 것부터 나열했습니다. index template 본문에 직접 지정한 설정은 구성 요소의 설정보다 우선합니다. 통합이 정의한 기본 mapping은 그대로 두세요.

| 이름 | 범위 |
| --- | --- |
| `<type>@custom`(예: `logs@custom`) | 그 type의 모든 data stream |
| `<package>@custom` (예시 `system@custom`) | 설치된 구성에 이 template이 있으면 해당 integration |
| `<namespace>@custom` | 설치한 통합에서 해당 네임스페이스를 활성화하고 구성 요소를 만든 경우에 적용 |
| `<type>-<dataset>@custom` (예시 `logs-system.auth@custom`) | 해당 type과 dataset을 공유하는 여러 namespace에 적용 가능 |

- template을 바꿔도 이미 있는 backing index는 그대로입니다. 다음 rollover부터 적용됩니다.
- namespace는 환경, 팀, 사업 단위로 나누는 데 씁니다(최대 100바이트). 권한을 namespace 패턴으로 줄 수 있습니다(같은 문서). 다만 namespace를 고객사처럼 수가 많은 단위로 나누면 data stream과 shard가 늘어날 수 있습니다([04](../04-shards-and-bulk/#실측-tenant별-data-stream-300개-대-공용-data-stream)).

## Integration 업그레이드와 타입 충돌

통합 업그레이드로 template의 필드 타입이 바뀌면 다음에 만드는 backing index부터 새 타입을 씁니다. 기존 index와 새 index에서 같은 이름의 필드를 서로 다른 타입으로 검색하게 될 수 있습니다.

- [`POST /_index_template/_simulate_index/logs-system.auth-prod`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)로 다음 index의 설정과 mapping을 확인하세요.
- 기존 세대에는 [`GET /logs-system.auth-prod/_field_caps?fields=rating&include_unmapped=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)처럼 실제 대상과 필드명을 넣어 조회하세요. 기본값 `false`에서는 매핑되지 않은 필드가 응답에 나오지 않습니다. `unmapped`인 세대를 먼저 구분하세요. `keyword`와 `long`이 섞였으면 타입별 `indices`를 보고 두 세대에 걸친 집계와 정렬을 시험하세요.
- 별도 테스트 환경에서 새 타입에 맞지 않는 값을 넣어 응답을 확인하세요. failure store가 켜져 있다면 그쪽도 조회하고, `ignore_malformed`가 적용됐다면 저장된 문서의 `_ignored`를 확인합니다.
- 새 template 자체가 한도를 넘는 경우와 새 index에서 동적 필드가 다시 늘어나는 경우를 구분하세요. 기존 index의 동적 필드가 다음 세대에 자동으로 합산되지는 않습니다.

업그레이드 전후의 확인 순서는 [수집 02](../../ingest/02-where-to-parse/#운영)에 정리했습니다. 타입이 충돌하면 먼저 세대별로 나눠 조회하세요. ES|QL의 [union type 처리](https://www.elastic.co/docs/reference/query-languages/esql/esql-multi-index)는 기술 미리 보기입니다. `keyword`와 `long`은 두 타입을 모두 받는 변환 함수로 시험하세요. `date`와 `date_nanos`가 섞이면(Stack 9.2부터 정식 기능) 자동으로 `date_nanos`로 변환됩니다. 표현 범위를 벗어난 날짜는 기본적으로 `null`이 되므로 원문과 대조하세요.

<span id="필드-5만-개를-언제-정의할까"></span>

## 필드 5만 개의 정의 시점

로컬 9.6.0 단일 노드에서 새 index마다 숫자 필드 100~50,000개에 `@timestamp`를 더했습니다. [실행 코드](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/storage.py)는 같은 입력을 `refresh=true`로 두 번씩 씁니다. 각 필드 수에서 1회차에는 동적 mapping부터, 2회차에는 사전 정의한 mapping부터 시험했습니다. 아래 두 입력의 시간은 클라이언트 왕복 시간(ms)이며 각 칸은 1회차 / 2회차 순입니다.

| 숫자 필드 | mapping | 생성 | 첫 쓰기 | 두 번째 쓰기 | 생성 + 첫 쓰기 |
| --- | --- | --- | --- | --- | --- |
| 50,000 | 동적 | 39.32 / 66.76 | 1,092.14 / 971.10 | 463.49 / 400.96 | 1,131.46 / 1,037.86 |
| 50,000 | 사전 정의 | 620.06 / 511.95 | 468.48 / 381.71 | 433.32 / 365.78 | 1,088.54 / 893.66 |
| 1,000 | 동적 | 48.67 / 47.53 | 103.19 / 37.98 | 34.60 / 15.57 | 151.86 / 85.51 |
| 1,000 | 사전 정의 | 61.05 / 91.48 | 34.61 / 24.00 | 26.94 / 14.06 | 95.66 / 115.48 |

5만 개에서는 첫 쓰기만 보면 두 번 모두 사전 정의가 빨랐습니다. 생성 시간까지 더하면 차이가 줄었습니다. 1,000개에서는 합계가 더 짧은 쪽이 회차마다 달랐습니다. 첫 로그를 받기 전에 index를 만들 수 있다면 첫 쓰기 시간을 비교하세요. 생성까지 기다려야 한다면 두 요청의 합을 비교하세요. 실제 rollover 시간과 노드 간 전파 비용은 측정하지 않았으므로 어느 쪽이 rollover를 더 빨리 마칠지는 알 수 없습니다.

이후 [새 9.6.0 Basic 노드 두 곳](https://github.com/Munsik/engineering-notes/tree/5a7f6746e9617b5df5fe0d88c6a05fb583530360/labs/data/mappings-and-fields/confirm144)에서 실행 순서를 바꿔 가며 필드 수별로 노드당 여섯 쌍씩 비교했습니다. 5만 개에서는 첫 쓰기만 보면 사전 정의가 12쌍 모두 빨랐습니다. 생성 시간까지 더하면 첫 번째 노드에서 6쌍 모두, 두 번째 노드에서는 6쌍 중 3쌍만 빨랐습니다. 두 번째 노드에서는 동적 mapping이 150.46ms 빠른 경우도, 사전 정의가 689.95ms 빠른 경우도 있었습니다. 1,000개에서는 사전 정의가 12쌍 중 10쌍에서 전체 시간을 줄였습니다. 두 노드에서 반복 측정한 결과이므로 실제 서비스가 기다리는 구간을 정해 직접 비교하세요.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [mapping.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/mapping.json) · [pilot-dataenv.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/pilot-dataenv.json)

## 한도를 높인 뒤 기존 문서 찾기

`fixed`만 mapping한 standard index에서 필드 한도를 1로 두고 초과 필드를 무시하도록 설정했습니다. 문서 `old`의 `_source`에 `extra` 값 7이 남았습니다. 한도를 2로 높인 뒤 같은 내용을 `new`로 쓰면 `extra`가 7인 문서를 몇 건 찾을까요?

[로컬 Elasticsearch 9.6.0 Basic에서 같은 입력으로 두 번](https://github.com/Munsik/engineering-notes/tree/313d9851bc8b56ac38c3492eb34ae4cd3abbce5a/labs/editorial-103/keep-matches) 시험했습니다. 매번 refresh 뒤 요청 캐시를 끄고 `term`으로 확인했습니다. 한도만 높였을 때는 0건, `new`를 쓴 뒤에는 두 건 중 `new`만 검색됐습니다. 이때 `old`의 `_ignored`에 `extra`가 남았습니다. 같은 ID로 `old`를 다시 쓰자 두 건 모두 검색됐습니다. 두 회차의 ID가 일치했습니다.

위 실험은 일반 index에서 같은 ID를 다시 썼습니다. [data stream의 단건 갱신](https://www.elastic.co/docs/manage-data/data-store/data-streams/use-data-stream)은 문서가 있는 backing index를 지정해야 합니다. 원문과 최신 변경 내역을 먼저 대조하고, 조회한 `_seq_no`와 `_primary_term`을 각각 `if_seq_no`와 `if_primary_term`에 넣으세요. 충돌하면 문서를 다시 읽고 판단하세요.

한도를 넘지 않아도 같은 현상이 생깁니다. [9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/76bf0651044f1a70f5ec3eb8587923a0d152445c/labs/editorial-103/sequence-and-subfields) 제목이 `Red Cup`인 문서 두 건을 일반 index에 썼습니다. `old`를 쓴 뒤 `title`에 [정확 일치용 하위 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields) `title.raw`를 추가하고 `new`를 썼습니다. `_ignored`가 있는 문서는 0건이었지만 `title.raw`로 검색하면 `new`만 나왔습니다. [`_update_by_query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query)로 `old`만 다시 색인하자 두 건 모두 검색됐습니다. 두 번 모두 갱신 한 건, 충돌 0건이었습니다. 누락을 조사할 때는 필드가 추가된 시점과 문서가 쓰인 시점도 대조하세요.

### 복사한 문서는 두 건인데 코드는 왜 사라졌을까?

[Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/e7320d60df96327346a7ef111ca4080bf46b5932/labs/editorial-103/source-and-retry) 일반 index 두 곳에 같은 문서를 넣었습니다. a의 `code`는 `abc`, b의 값은 `abcd`입니다. 두 index 모두 `keyword`의 [`ignore_above`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-above)가 3이라 `abc`만 검색됐습니다. 한쪽은 원문 전체를 저장하고 다른 쪽은 [mapping의 `_source.excludes`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field)로 `code`를 뺐습니다.

코드 길이 제한을 4자로 늘린 빈 index로 각각 [재색인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)하면 어디에서 `abc`를 다시 찾을 수 있을까요?

두 번 모두 각 대상에 문서가 두 건씩 생겼습니다. 원문 전체를 복사한 곳에서는 두 코드가 모두 검색됐습니다. 원문에서 `code`를 뺀 쪽은 이전에 찾던 `abc`까지 검색되지 않았습니다. 전환 전에 대상에서 필수 값별로 문서 ID를 확인하세요. 값이 빠졌다면 원본을 확보할 때까지 전환을 보류하세요. Serverless에서는 mapping으로 원문 일부를 제외할 수 없습니다.

[재처리 판단](#key-takeaway)

## 판단 기준

필드 한도를 1로 두고 `x`만 mapping한 뒤 `y`도 보냈습니다. `ignore_dynamic_beyond_limit`을 끄면 400으로 거부됐습니다. 켜면 201을 받았고 두 값이 원문에 남았지만 `exists`로 `y`를 찾은 결과는 0건이었습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

검색되지 않는 이유도 구별해야 합니다. [9.6.0에서 두 번](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries) `keyword`에 `ignore_above: 3`을 두고 `abc`, `abcd`, `null`, 필드가 없는 문서를 하나씩 넣었습니다. `exists`는 `abc`만 찾았습니다. [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)에는 `abcd`가 들어간 문서에서만 해당 필드명이 남았습니다. `_ignored`만 세면 `null`과 필드 누락을 놓칩니다.

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/baaf0c192708fdf424704bec0463ae8ab88dbf1e/labs/editorial-103/clock-and-arrays) 일반 index에 `keyword` 필드 `code`를 만들고 `ignore_above: 3`을 설정했습니다. 네 문서 중 배열 `["abc", "abcd"]`를 넣은 문서는 두 번 모두 `exists`로 찾을 수 있었고 `_ignored`에도 `code`가 남았습니다. 길이 제한이 원소마다 적용돼 `term`으로는 `abc`만 검색됐습니다. 두 값이 모두 필요하다면 같은 문서 ID에서 각각 검색한 결과를 원문과 대조하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**문서마다 필드 이름이 늘어나면 한도를 올리기 전에 입력 구조를 확인하세요.** 원문과 쓰기 index의 mapping을 대조하세요. 요청 ID나 고객 번호처럼 매번 달라지는 식별자는 고정된 필드의 값으로 옮기세요. 예를 들어 `stats.<요청 ID>.latency`를 `request_id`와 `latency`로 나눕니다. 필드 목록이 고정돼 있을 때만 한도를 높여 시험하세요.

이미 쓴 문서는 따로 확인해야 합니다. 한도를 높인 뒤 `extra`가 7인 문서를 검색하자 `new`만 나왔습니다. `old`는 다시 쓴 뒤에야 검색됐습니다.

운영자는 refresh 뒤 필수 값을 하나씩 검색하세요. 배열 원소까지 모두 예상한 문서에서 찾으면 재처리를 생략하세요. 필수 값 하나라도 검색에서 빠지면 해당 문서 ID를 복구 목록에 넣고 원문과 최신 변경 이력을 대조할 때까지 재전송을 보류하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 필드 한도 초과 오류 | 한도를 올리기 전에 어떤 키가 늘고 있는지부터 봄. 필드 이름에 값이 들어가면 구조를 바꾸거나 `flattened` |
| 한도를 올려야 함 | 필드 목록이 고정돼 있고 수용량이 부족하면 현재 한도에서 필요한 만큼만 높여 시험. data node별 heap과 index 수 확인 |
| logsdb data stream | 적용된 한도 설정과 `_ignored` 비율을 확인하고 필수 키를 검색 |
| 임의 키가 많은 객체 | `flattened`로 받고 타입이 필요한 고정 키에만 `properties` 적용 |
| mapping을 직접 정의한 index | 정확한 값만 찾는 문자열에 한해 dynamic template으로 `keyword` 하나만 지정. ECS식 깊은 구조면 `subobjects: false` 검토 |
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
