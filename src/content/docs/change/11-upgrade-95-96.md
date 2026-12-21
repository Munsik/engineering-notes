---
title: "Elasticsearch 9.5.7에서 9.6.0으로 올릴 때 확인할 변경 5가지"
description: "9.5.7 실험에서 확인한 deprecations API 여섯 항목에는 경고가 없었습니다. 9.6.0 전환 전에 TSDS 수명주기, lookup index, pipeline 크기와 dense_vector 조회 방식을 별도로 점검합니다."
related:
  - data/07-time-series
  - change/04-data-definitions
  - change/08-major-upgrade
sidebar:
  label: 11. 9.6 업그레이드
  order: 11
---

9.5.7 시험 환경에서 `GET _migration/deprecations`의 여섯 항목에 경고가 없었습니다. 오늘 9.6.0으로 올리면 내일 같은 파이프라인을 다시 배포할 수 있을까요? 첫 rollover 뒤에도 이전과 같은 정책이 데이터를 지울까요?

:::note[기준]
- 2026년 12월 14일 로컬 self-managed 단일 노드에서 확인했습니다. Elasticsearch 9.5.7을 띄워 테스트 객체를 만들고, 노드를 멈춘 뒤 같은 data path로 9.6.0을 띄웠습니다. security와 ML은 껐습니다. 합성 데이터를 사용했습니다. 인덱스를 삭제하는 실습 셸 스크립트는 격리 환경에서만 실행하세요.
- rolling upgrade, 여러 노드, Kibana와 integration이 있는 클러스터는 재현하지 않았습니다. Elastic Cloud Hosted(ECH) 9.6.0에서 확인한 내용은 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)과 [04](../04-data-definitions/#pipeline-크기와-개수-제한)에 있습니다.
- breaking change의 범위는 [Breaking changes 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)에서 확인했습니다. 2026년 12월 22일에 문서와 기존 두 회차의 기록을 다시 대조했습니다.
- 테스트 객체를 만드는 스크립트, 점검 스크립트, 실행 결과는 [`labs/change/upgrade-95-96/`](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96)에 있습니다.
:::

[핵심 판단](#key-takeaway)

## 다섯 가지 변경과 드러나는 시점

| 변경 | 언제 드러나나 | 이번 실측 | 대응 범위 |
| --- | --- | --- | --- |
| lifecycle 없는 TSDS에 minimum lifecycle 적용 | 업그레이드 직후 | 기존 backing index를 바로 data stream lifecycle이 관리 | cluster setting `data_streams.lifecycle.minimum.enabled: false` |
| 수정하지 않은 `metrics` policy를 쓰는 TSDS가 data stream lifecycle로 | 첫 rollover | 새 backing index에 `prefer_ilm: false`가 붙고 data stream lifecycle이 관리 | `data_streams.lifecycle.prefer_by_default.metrics_enabled: false` 또는 template에 `index.lifecycle.prefer_ilm: true` |
| ILM과 data stream lifecycle이 lookup index를 건너뜀 | 업그레이드 직후 | ILM이 멈추고 retry, move API가 400 | 없음 |
| ingest pipeline 개수와 크기 제한 | 다음 pipeline 생성, 수정 | 1mb를 넘는 기존 pipeline은 시뮬레이션에 응답했지만 같은 내용으로 다시 PUT하면 400 | 본문 축소 후 PUT 재시험 |
| `dense_vector` fields API 기본 형식이 숫자 배열로 | 업그레이드 직후 검색 응답 | 문자열로 넣은 vector가 fields API에서 숫자 배열로 나옴 | 요청에 `format: binary` |

두 회차 모두 전환 전후에 `filter_path`로 조회한 여섯 항목(클러스터, 노드, 인덱스 설정과 템플릿, ILM 정책, 데이터 스트림)이 비었습니다. Kibana Upgrade Assistant는 실행하지 않았습니다([08](../08-major-upgrade/#upgrade-assistant와-deprecation)). 9.6.0에서 확인할 기본값은 [수명주기 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)과 [수집 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)에 있습니다.

| 설정 | 9.6.0 기본값 |
| --- | --- |
| `data_streams.lifecycle.minimum.enabled` | `true` |
| `data_streams.lifecycle.prefer_by_default.metrics_enabled` | `true` |
| `data_streams.lifecycle.target.merge.policy.time_series_floor_segment` | `512mb` |
| `data_streams.lifecycle.target.merge.policy.time_series_merge_factor` | `8` |
| `ingest.pipeline.max_pipeline_size` | `1mb` |
| `ingest.pipeline.max_pipelines` | `10000` |
| `ingest.pipeline.max_total_metadata_size` | `25mb` |

9.5.7에서 `data_streams.lifecycle.minimum.enabled`를 미리 끄려 하자 HTTP 400과 `not recognized`가 돌아왔습니다.

## 업그레이드 전에 대상 찾기

9.5.x에서 점검할 후보를 먼저 찾으세요. [`precheck-96.py`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96/precheck-96.py)는 Python 표준 라이브러리로 설정을 조회합니다. 수정하지 않은 `metrics` 정책을 쓰는 일부 스트림에서는 [템플릿 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)을 위해 `POST _index_template/_simulate/<template>`도 보냅니다. 템플릿은 변경하지 않지만 보안이 켜져 있으면 이 요청에 `manage_index_templates` 클러스터 권한이 필요합니다. 요청이 거부되어 중단되면 이후 항목은 미확인으로 남기세요. 다음은 첫 9.5.7 결과의 일부입니다.

```text
version 9.5.7

[1] time series data streams
  built-in metrics policy: version=1 unmodified=True
  notes-tsds-ilmpinned: metrics policy, template sets prefer_ilm=true: no change
  notes-tsds-metrics: unmodified metrics policy, prefer_ilm not set: data stream lifecycle from the next rollover
  notes-tsds-preferfalse: ILM policy [notes-keep-policy] with prefer_ilm false: 9.6 moves it to the minimum lifecycle, ILM delete and downsample stop
  notes-tsds-unmanaged: NO lifecycle: 9.6 minimum lifecycle starts rollover and tail merge right after the upgrade

[2] lookup indices with a lifecycle policy
  notes-lookup: policy=notes-lookup-policy  -> 9.6 stops ILM on this index

[3] ingest pipelines
  count=23 (limit 10000)  total~1.07mb (limit 25mb)
  notes-big: ~1074kb  -> over 1mb: cannot be PUT again on 9.6

[4] dense_vector fields
  notes-vec: exclude_source_vectors=false  -> fields API output may change for string-encoded vectors
```

출력은 점검 후보입니다. 파이프라인별 크기는 상위 다섯 개만 표시합니다.

| 항목 | 보는 API | 판단 |
| --- | --- | --- |
| TSDS | `GET _data_stream`의 `index_mode`, `ilm_policy`, `lifecycle`, write index의 `prefer_ilm`. `metrics`를 쓰면 `POST _index_template/_simulate/<template>` | 아래 TSDS 절의 네 경우 |
| `metrics` policy | `GET _ilm/policy/metrics` | version 1이고 유일한 단계인 hot에 rollover만 있으면 수정하지 않은 것 |
| lookup index | `GET _all/_settings/index.mode,index.lifecycle.name` | `index.mode: lookup`에 policy가 붙어 있음 |
| pipeline | `GET _ingest/pipeline` | 공백 없는 JSON 크기와 개수 |
| `dense_vector` | `GET _field_caps?fields=*&types=dense_vector&include_unmapped=true&expand_wildcards=all`, index의 `index.mapping.exclude_source_vectors` | 값이 `false`인 index |

pipeline 크기는 Elasticsearch가 저장하는 직렬화 크기와 정확히 같지 않습니다. 1mb 가까이 나오는 pipeline은 9.6.0을 띄운 검증 환경에서 실제로 PUT해 봅니다.

## TSDS의 lifecycle

시계열 데이터 스트림(TSDS) 세 개와 일반 스트림 하나를 같은 데이터 경로에서 업그레이드했습니다. `notes-tsds-preferfalse`만 두 버전에서 따로 만들어 비교했습니다.

| data stream | 정의 | 9.5.7 | 9.6.0 첫 확인 | 9.6.0 rollover 뒤 |
| --- | --- | --- | --- | --- |
| `notes-tsds-metrics` | `metrics` policy, `prefer_ilm` 지정 안 함 | ILM | `000001`은 ILM. `next_generation_managed_by`가 data stream lifecycle | `000002`를 data stream lifecycle이 관리 |
| `notes-tsds-ilmpinned` | `metrics` policy, `prefer_ilm: true` | ILM | ILM | ILM |
| `notes-tsds-unmanaged` | policy와 lifecycle 모두 없음 | Unmanaged | `000001`을 바로 data stream lifecycle이 관리 | 확인 안 함 |
| `notes-tsds-preferfalse` | 직접 만든 policy(delete phase 있음), `prefer_ilm: false` | ILM | data stream lifecycle. `_ilm/explain`은 `managed: false` | 확인 안 함 |
| `notes-ds-standard` | 일반 data stream, lifecycle 없음 | Unmanaged | Unmanaged | 확인 안 함 |

[최소 수명주기](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)는 rollover와 tail merge를 수행합니다. 클러스터에 보관 기간을 정해도 이 기능은 삭제나 다운샘플링을 수행하지 않습니다. `notes-tsds-unmanaged`에서는 `GET _data_stream/notes-tsds-unmanaged/_lifecycle`에 `minimum_lifecycle_enabled: true`가 나왔습니다. 자동 rollover 시점은 확인하지 않았습니다.

`notes-tsds-preferfalse`에는 삭제 최소 연령이 `3650d`인 정책이 있습니다. 9.6.0에서 ILM 관리가 해제됐으므로 이 정책에 삭제를 맡길 수 없습니다. 실제로 3650일을 기다리거나 디스크 사용량을 측정하지는 않았습니다.

`notes-tsds-metrics`는 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)에 적은 조건 그대로였습니다. rollover로 만든 `000002`에는 index setting `index.lifecycle.prefer_ilm: "false"`가 명시적으로 들어갔고, `000001`의 `_lifecycle/explain`은 `unmanaged_reason`으로 "managed by Index Lifecycle Management (ILM) policy [metrics], you can switch to data stream lifecycle by setting prefer_ilm to false"를 보여 줬습니다.

### 되돌리는 설정을 넣었을 때

두 클러스터 설정을 순서대로 바꿨습니다. 첫 번째 설정은 새 세대에만 적용됩니다.

| 순서 | 설정 | 결과 |
| --- | --- | --- |
| 1 | `prefer_by_default.metrics_enabled: false` 뒤 rollover | `000003` 생성. 관리 주체는 2단계 뒤 확인 |
| 2 | `minimum.enabled: false` | `notes-tsds-unmanaged`는 다시 Unmanaged. `000003`은 ILM. `prefer_ilm: false`가 붙은 `000002`는 ILM으로 표시 |
| 3 | 두 설정을 `null`로 | `notes-tsds-unmanaged`는 다시 data stream lifecycle |

`notes-tsds-preferfalse`도 `minimum.enabled: false`를 넣자 ILM으로 돌아갔고, `null`로 되돌리자 다시 data stream lifecycle이 됐습니다. 1번만 넣었을 때 `000002`가 어떻게 되는지는 따로 보지 않았습니다. changelog는 이미 `prefer_ilm: false`로 만들어진 backing index는 `PUT _data_stream/<이름>/_settings`로 바꾸기 전까지 data stream lifecycle에 남는다고 적습니다. 그 방법은 ECH 9.6.0에서 확인한 결과가 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)에 있습니다.

[템플릿 변경](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)은 새 backing index에 반영됩니다. 기존 세대마다 `GET _data_stream/<name>`의 `indices[].managed_by`와 `_ilm/explain`을 확인하고 다음 세대 예상값인 `next_generation_managed_by`와 비교하세요. 스트림 설정이나 생성 요청의 명시값도 `metrics` 기본값보다 우선합니다.

| 원하는 것 | 업그레이드 전에 할 일 |
| --- | --- |
| ILM에 남기기 | `@custom` component template이나 index template에 `index.lifecycle.prefer_ilm: true`. 9.5.7에서 만든 `notes-tsds-ilmpinned`는 업그레이드와 rollover 뒤에도 ILM이었습니다 |
| data stream lifecycle로 옮기기 | 기존 스트림에도 `data_retention`이 있는 `lifecycle`을 적용하고 ILM 정책이 있으면 `prefer_ilm: false`를 확인합니다. minimum lifecycle에 맡기면 retention이 없습니다 |
| `prefer_ilm: false`인데 lifecycle이 없는 TSDS | 위 둘 중 하나를 고름. 그대로 두면 삭제가 멈춥니다 |

## lookup index와 ILM

`index.mode: lookup` index는 ES\|QL `LOOKUP JOIN`의 오른쪽에 붙는 작은 index입니다([검색 03](../../search/03-esql/#담당-팀-붙이기)). 9.5.7에서는 여기에 ILM policy를 붙이면 ILM이 그대로 관리했습니다. delete phase가 있는 policy를 붙인 lookup index에 `POST _ilm/move/notes-lookup`으로 delete phase를 지정하자 `acknowledged: true`가 돌아왔고, `indices.lifecycle.poll_interval`을 `10s`로 줄이고 25초 뒤에 확인하자 index가 없었습니다. 설정 실수 하나로 `LOOKUP JOIN`이 쓰는 index가 사라질 수 있다는 뜻입니다.

9.6.0에서는 두 lifecycle 기능이 모두 lookup index를 건너뜁니다. 9.5.7에서 delete `min_age: 12m` policy를 붙여 만든 `notes-lookup2`와, 같은 policy를 붙인 일반 index `notes-plain-ttl`을 업그레이드한 뒤 지켜봤습니다.

- `_ilm/explain`은 `managed: false`, `unmanaged_reason`은 "Index [notes-lookup2] is a lookup index, which is not compatible with lifecycle management."였습니다.
- `POST notes-lookup2/_ilm/retry`와 `POST _ilm/move/notes-lookup2`는 모두 400 "index [notes-lookup2] is a lookup index and cannot be managed by ILM"을 돌려줬습니다.
- 07:31:31(UTC)에 `notes-plain-ttl`은 지워졌고 `notes-lookup2`는 남아 있었습니다.
- 재실행 때는 두 인덱스 모두 조회 시점에 남아 있었습니다. 삭제 완료를 다시 확인한 기록은 없습니다.

삭제가 필요하면 별도 정리 절차와 담당자를 정하고, 참조하는 조인과 보관 요건을 확인하세요. 실험에서 `move`가 승인된 시점과 삭제 완료 시점도 달랐습니다.

## pipeline 크기와 개수

제한 값과 검사 시점은 [04](../04-data-definitions/#pipeline-크기와-개수-제한)에 있습니다. 업그레이드 관점에서 확인한 것은 이미 있는 pipeline입니다.

9.5.7에서 `notes-big`의 `set` 값에 문자 x를 1,100,000개 넣었습니다. `fixtures.sh`의 JSON을 줄바꿈까지 다시 계산하면 1,100,097바이트입니다. 9.6.0의 `_simulate`는 두 회차 모두 `msg: ok`를 반환했습니다. 응답 필터가 입력 필드 `msg`만 남겨서 프로세서가 쓰는 `tagged` 값은 확인할 수 없습니다. 같은 본문을 같은 이름에 다시 PUT하면 두 번 모두 HTTP 400이었습니다.

```text
pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting
```

오류 메시지는 두 값 모두 `1mb`로 표시합니다. [수집 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)에 따르면 Elasticsearch는 파싱 전에 공백을 포함한 요청 크기를 검사한 뒤 개별 정의의 직렬화 크기도 검사합니다. 합계가 늘지 않는 교체를 허용하는 규칙은 `max_total_metadata_size`에만 적용됩니다. 같은 이름에 작은 정의를 PUT하자 두 회차 모두 `acknowledged: true`였습니다.

`max_pipelines`를 23으로 설정했을 때 두 회차 모두 새 `notes-new`는 거부됐고 기존 `notes-small` 수정은 승인됐습니다. 첫 기록에는 23개, 재실행에는 18개로 나옵니다. 재실행 스크립트는 `filter_path=*.description`으로 설명이 없는 정의를 빠뜨립니다. 이 차이를 설치 시점 탓으로 단정할 수 없습니다. 개수는 필터 없이 `GET _ingest/pipeline`으로 다시 세세요.

```text
could not create pipeline [notes-new] because the maximum number of pipelines [23] would be exceeded; this limit is controlled by the [ingest.pipeline.max_pipelines] setting
```

격리 환경에서 배포 도구가 보내는 본문으로 PUT하고, 응답 필터 없이 시뮬레이션해 `tagged`까지 대조하세요. 두 조건을 모두 확인한 뒤 [전환 판단](#key-takeaway)에 반영합니다.

## dense_vector의 fields API 결과

`index.mapping.exclude_source_vectors: false`인 index에 같은 vector를 두 가지 형태로 넣었습니다. 문서 1은 base64 문자열(`"P4AAAEAAAABAQAAA"`), 문서 2는 숫자 배열(`[1.0, 2.0, 3.0]`)입니다. `"fields": ["v"]`로 검색한 결과입니다.

| | 문서 1 | 문서 2 |
| --- | --- | --- |
| 9.5.7 | `["P4AAAEAAAABAQAAA"]` | `[1.0, 2.0, 3.0]` |
| 9.6.0 | `[1.0, 2.0, 3.0]` | `[1.0, 2.0, 3.0]` |
| 9.6.0, `{"field": "v", "format": "binary"}` | `["P4AAAEAAAABAQAAA"]` | `["P4AAAEAAAABAQAAA"]` |

9.6.0 재실행의 `_source`에는 두 입력 형식이 그대로 남았습니다. 문자열을 디코딩하는 클라이언트는 `fields`에 `format: binary`를 지정하거나 숫자 배열을 처리하도록 바꾸고 두 문서로 시험하세요. 새 인덱스의 [기본 설정](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)인 `exclude_source_vectors: true`는 이 비교에서 시험하지 않았습니다.

같은 두 입력을 [별도 시험](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/editorial-103/vector-and-exclusions)에서 새 9.6.0 노드에 넣었습니다. 자체 관리형 Basic에서 Base64 문자열만 처리하는 코드는 기본 형식으로 두 건 모두 읽지 못했습니다. `binary`를 지정하면 두 건 모두 원래 좌표 (1, 2, 3)으로 복원했고, 설정을 요청에서 빼면 다시 두 건 모두 읽지 못했습니다. 두 회차의 결과가 같았습니다. 이 클라이언트라면 응답 형식을 맞출 때까지 전환을 미루세요.

## 함께 볼 known issues

9.6.0에는 breaking change 말고도 known issues가 올라 있습니다. `simple_pattern` tokenizer를 실제로 확인한 결과는 [08](../08-major-upgrade/#9x에서-알려진-문제)에 있습니다. 그 밖의 항목은 [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에서 9.6.0을 찾아 봅니다. 이번 실측에서는 다루지 않았습니다.

## 업그레이드 체크리스트

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**지원 중단 경고가 없어도 기존 클라이언트가 새 응답을 읽지 못하거나 같은 정의를 재배포할 수 없으면 9.6.0 전환을 미루세요.**

9.5.7의 점검 항목 여섯 개는 비어 있었습니다. 9.6.0에서 `notes-big`의 시뮬레이션은 입력값 `msg: ok`를 돌려줬지만 같은 정의의 PUT은 두 회차 모두 400이었습니다.

배포 담당자는 검증 환경에서 실제 배포 본문으로 PUT한 응답과 처리 후 필드를 기록하세요. 재등록과 출력 검증을 통과하고, 대상별 보관 작업과 벡터 클라이언트 동작도 요구사항에 맞으면 전환을 다시 검토하세요.

</aside>

1. 9.5.x에서 `precheck-96.py`를 돌려 대상을 찾습니다.
2. TSDS마다 ILM에 남길지, data stream lifecycle로 옮길지 정하고 template에 반영합니다. `prefer_ilm: false`인데 lifecycle이 없는 TSDS를 먼저 봅니다.
3. lookup index의 삭제 요건과 대체 절차를 확인합니다.
4. 한도에 가까운 정의를 줄이고 실제 배포 요청을 다시 시험합니다.
5. fields API로 `dense_vector`를 읽는 코드를 찾습니다.
6. 검증 환경을 9.6.0으로 올려 실제 template, pipeline으로 rollover와 PUT을 해 봅니다.
7. 업그레이드 뒤 `GET _data_stream`의 `managed_by`, `next_generation_managed_by`와 `_ilm/explain`을 업그레이드 전 결과와 비교합니다.
