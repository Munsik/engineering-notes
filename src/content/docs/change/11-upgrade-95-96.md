---
title: "Elasticsearch 9.5.7에서 9.6.0으로 올릴 때 확인할 변경 5가지"
description: "9.5.7 실험에서는 deprecations API 결과가 비어 있었습니다. 9.6.0 전환 전에 TSDS 수명주기, lookup index, pipeline 크기와 dense_vector 조회 방식을 별도로 점검합니다."
related:
  - data/07-time-series
  - change/04-data-definitions
  - change/08-major-upgrade
sidebar:
  label: 11. 9.6 업그레이드
  order: 11
---

9.6은 minor 업그레이드라 가볍게 보기 쉽습니다. 9.5.7에서 `GET _migration/deprecations`를 돌려 보면 결과가 모두 비어 있습니다. 그런데 9.6.0 release notes에는 breaking change가 다섯 개 있고, 대부분은 설정을 하나도 바꾸지 않아도 업그레이드 직후나 첫 rollover부터 동작이 달라집니다.
삭제가 멈춰 디스크가 계속 차거나, 배포 pipeline이 pipeline 하나 때문에 실패하는 식입니다. 9.5.7 노드에 영향을 받을 객체를 만들어 두고 같은 data path로 9.6.0을 띄워서, 무엇이 언제 바뀌는지 확인했습니다.

:::note[기준]
- 2026년 12월 14일 로컬 self-managed 단일 노드에서 확인했습니다. Elasticsearch 9.5.7을 띄워 테스트 객체를 만들고, 노드를 멈춘 뒤 같은 data path로 9.6.0을 띄웠습니다. security와 ML은 껐습니다. 업그레이드 뒤 `cluster_uuid`는 같았고, 15초 정도 뒤 green이 됐습니다.
- rolling upgrade, 여러 노드, Kibana와 integration이 있는 클러스터는 재현하지 않았습니다. Elastic Cloud Hosted(ECH) 9.6.0에서 확인한 내용은 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)과 [04](../04-data-definitions/#pipeline-크기와-개수-제한)에 있습니다.
- breaking change의 범위는 [Breaking changes 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)과 Elasticsearch v9.6.0 tag의 changelog, 소스 코드로 확인했습니다.
- 테스트 객체를 만드는 스크립트, 점검 스크립트, 실행 결과는 [`labs/change/upgrade-95-96/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change/upgrade-95-96)에 있습니다.
:::

[핵심 판단](#key-takeaway)

## 다섯 가지 변경과 드러나는 시점

| 변경 | 언제 드러나나 | 이번 실측 | 되돌리는 방법 |
| --- | --- | --- | --- |
| lifecycle 없는 TSDS에 minimum lifecycle 적용 | 업그레이드 직후 | 기존 backing index를 바로 data stream lifecycle이 관리 | cluster setting `data_streams.lifecycle.minimum.enabled: false` |
| 수정하지 않은 `metrics` policy를 쓰는 TSDS가 data stream lifecycle로 | 첫 rollover | 새 backing index에 `prefer_ilm: false`가 붙고 data stream lifecycle이 관리 | `data_streams.lifecycle.prefer_by_default.metrics_enabled: false` 또는 template에 `index.lifecycle.prefer_ilm: true` |
| ILM과 data stream lifecycle이 lookup index를 건너뜀 | 업그레이드 직후 | ILM이 멈추고 retry, move API가 400 | 없음 |
| ingest pipeline 개수와 크기 제한 | 다음 pipeline 생성, 수정 | 1mb를 넘는 기존 pipeline은 동작하지만 같은 내용으로 다시 PUT하면 400 | `ingest.pipeline.*` 설정을 올림 |
| `dense_vector` fields API 기본 형식이 숫자 배열로 | 업그레이드 직후 검색 응답 | 문자열로 넣은 vector가 fields API에서 숫자 배열로 나옴 | 요청에 `format: binary` |

다섯 가지 모두 9.5.7과 9.6.0의 `_migration/deprecations`에 나오지 않았습니다. Upgrade Assistant에 경고가 없다고 해서 영향이 없는 것은 아닙니다([08](../08-major-upgrade/#upgrade-assistant와-deprecation)). 9.6.0에서 새로 생긴 cluster setting 기본값은 아래와 같았습니다(`GET _cluster/settings?include_defaults=true`).

| 설정 | 9.6.0 기본값 |
| --- | --- |
| `data_streams.lifecycle.minimum.enabled` | `true` |
| `data_streams.lifecycle.prefer_by_default.metrics_enabled` | `true` |
| `data_streams.lifecycle.target.merge.policy.time_series_floor_segment` | `512mb` |
| `data_streams.lifecycle.target.merge.policy.time_series_merge_factor` | `8` |
| `ingest.pipeline.max_pipeline_size` | `1mb` |
| `ingest.pipeline.max_pipelines` | `10000` |
| `ingest.pipeline.max_total_metadata_size` | `25mb` |

9.5.7에서는 이 설정을 넣으면 `persistent setting [data_streams.lifecycle.minimum.enabled], not recognized`로 거부됩니다. 업그레이드 전에 미리 꺼 둘 수는 없고, 필요하면 template 쪽에서 준비합니다.

## 업그레이드 전에 대상 찾기

영향을 받는 객체는 9.5.x에서 미리 찾을 수 있습니다. [`precheck-96.py`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/upgrade-95-96/precheck-96.py)는 GET 요청만 보내고 Python 표준 라이브러리만 씁니다. 9.5.7에 테스트 객체를 만들고 돌린 결과입니다.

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

스크립트가 보는 것은 이렇습니다.

| 항목 | 보는 API | 판단 |
| --- | --- | --- |
| TSDS | `GET _data_stream`의 `index_mode`, `ilm_policy`, `lifecycle`, write index의 `prefer_ilm`. `metrics`를 쓰면 `POST _index_template/_simulate/<template>` | 아래 TSDS 절의 네 경우 |
| `metrics` policy | `GET _ilm/policy/metrics` | version 1이고 hot phase에 rollover만 있으면 수정하지 않은 것 |
| lookup index | `GET _all/_settings/index.mode,index.lifecycle.name` | `index.mode: lookup`에 policy가 붙어 있음 |
| pipeline | `GET _ingest/pipeline` | 공백 없는 JSON 크기와 개수 |
| `dense_vector` | `GET _field_caps?types=dense_vector&include_unmapped=true`, index의 `index.mapping.exclude_source_vectors` | 값이 `false`인 index |

pipeline 크기는 Elasticsearch가 저장하는 직렬화 크기와 정확히 같지 않습니다. 1mb 가까이 나오는 pipeline은 9.6.0을 띄운 검증 환경에서 실제로 PUT해 봅니다.

## TSDS의 lifecycle

time series data stream(TSDS)은 세 가지 변경이 겹칩니다. 같은 mapping의 TSDS 네 개와 일반 data stream 하나를 9.5.7에서 만들고 업그레이드했습니다. `notes-tsds-preferfalse`는 in-place 업그레이드 대상에 넣지 못해서, 같은 정의를 새 9.5.7 노드와 9.6.0 노드에 각각 만들어 비교했습니다.

| data stream | 정의 | 9.5.7 | 9.6.0 업그레이드 직후 | 9.6.0 rollover 뒤 |
| --- | --- | --- | --- | --- |
| `notes-tsds-metrics` | `metrics` policy, `prefer_ilm` 지정 안 함 | ILM | `000001`은 ILM. `next_generation_managed_by`가 data stream lifecycle | `000002`를 data stream lifecycle이 관리 |
| `notes-tsds-ilmpinned` | `metrics` policy, `prefer_ilm: true` | ILM | ILM | ILM |
| `notes-tsds-unmanaged` | policy와 lifecycle 모두 없음 | Unmanaged | `000001`을 바로 data stream lifecycle이 관리 | 확인 안 함 |
| `notes-tsds-preferfalse` | 직접 만든 policy(delete phase 있음), `prefer_ilm: false` | ILM | data stream lifecycle. `_ilm/explain`은 `managed: false` | 확인 안 함 |
| `notes-ds-standard` | 일반 data stream, lifecycle 없음 | Unmanaged | Unmanaged | 확인 안 함 |

`notes-tsds-unmanaged`와 `notes-tsds-preferfalse`를 맡은 것은 minimum lifecycle입니다. `_lifecycle/explain`과 `GET _data_stream/<이름>/_lifecycle`에 `minimum_lifecycle_enabled: true`로 나옵니다. changelog는 minimum lifecycle이 rollover와 tail merge처럼 data stream 상태를 유지하는 작업만 하고, retention과 downsampling은 하지 않는다고 적습니다.

그래서 가장 위험한 것은 `notes-tsds-preferfalse` 경우입니다. 언젠가 data stream lifecycle로 옮기려고 `prefer_ilm: false`를 template에 넣어 두고 lifecycle은 정하지 않은 TSDS입니다. 9.5.x까지는 `prefer_ilm: false`여도 data stream lifecycle이 없으면 ILM이 관리했습니다. 9.6.0에서는 minimum lifecycle이 그 자리를 가져가고, ILM의 delete와 downsample이 멈춥니다. 오류는 나지 않습니다. 보관 기간이 지나도 index가 지워지지 않아 디스크가 차는 것으로 드러납니다.

`notes-tsds-unmanaged`처럼 lifecycle이 아예 없던 TSDS는 업그레이드 뒤 data stream lifecycle이 rollover를 시작합니다. 외부 스크립트로 직접 rollover하던 환경이라면 backing index가 예상보다 많아질 수 있습니다(changelog 기준). 이번에는 관리 주체가 바뀐 것까지만 확인했고, 실제 rollover가 일어나는 시점은 보지 않았습니다.

`notes-tsds-metrics`는 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)에 적은 조건 그대로였습니다. rollover로 만든 `000002`에는 index setting `index.lifecycle.prefer_ilm: "false"`가 명시적으로 들어갔고, `000001`의 `_lifecycle/explain`은 `unmanaged_reason`으로 "managed by Index Lifecycle Management (ILM) policy [metrics], you can switch to data stream lifecycle by setting prefer_ilm to false"를 보여 줬습니다.

### 되돌리는 설정을 넣었을 때

두 cluster setting은 dynamic이라 바로 반영됩니다. 차례로 넣어 봤습니다.

| 순서 | 설정 | 결과 |
| --- | --- | --- |
| 1 | `prefer_by_default.metrics_enabled: false` 뒤 rollover | 새 `000003`은 `prefer_ilm: true`, ILM |
| 2 | `minimum.enabled: false` | `notes-tsds-unmanaged`는 다시 Unmanaged. `prefer_ilm: false`가 붙은 `000002`는 ILM으로 표시 |
| 3 | 두 설정을 `null`로 | `notes-tsds-unmanaged`는 다시 data stream lifecycle |

`notes-tsds-preferfalse`도 `minimum.enabled: false`를 넣자 ILM으로 돌아갔고, `null`로 되돌리자 다시 data stream lifecycle이 됐습니다. 1번만 넣었을 때 `000002`가 어떻게 되는지는 따로 보지 않았습니다. changelog는 이미 `prefer_ilm: false`로 만들어진 backing index는 `PUT _data_stream/<이름>/_settings`로 바꾸기 전까지 data stream lifecycle에 남는다고 적습니다. 그 방법은 ECH 9.6.0에서 확인한 결과가 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)에 있습니다.

cluster 전체 설정은 비상 스위치로 두고, data stream마다 정하는 것이 제가 쓰는 방법입니다. 9.5.x에서도 들어가는 설정만으로 업그레이드 전에 준비할 수 있습니다.

| 원하는 것 | 업그레이드 전에 할 일 |
| --- | --- |
| ILM에 남기기 | `@custom` component template이나 index template에 `index.lifecycle.prefer_ilm: true`. 9.5.7에서 만든 `notes-tsds-ilmpinned`는 업그레이드와 rollover 뒤에도 ILM이었습니다 |
| data stream lifecycle로 옮기기 | template에 `data_retention`이 있는 `lifecycle`을 정함. minimum lifecycle에 맡기면 retention이 없습니다 |
| `prefer_ilm: false`인데 lifecycle이 없는 TSDS | 위 둘 중 하나를 고름. 그대로 두면 삭제가 멈춥니다 |

## lookup index와 ILM

`index.mode: lookup` index는 ES\|QL `LOOKUP JOIN`의 오른쪽에 붙는 작은 index입니다([검색 03](../../search/03-esql/#담당-팀-붙이기)). 9.5.7에서는 여기에 ILM policy를 붙이면 ILM이 그대로 관리했습니다. delete phase가 있는 policy를 붙인 lookup index에 `POST _ilm/move/notes-lookup`으로 delete phase를 지정하자 200이 돌아왔고, `indices.lifecycle.poll_interval`을 `10s`로 줄이고 25초 뒤에 확인하자 index가 없었습니다. 설정 실수 하나로 `LOOKUP JOIN`이 쓰는 index가 사라질 수 있다는 뜻입니다.

9.6.0에서는 두 lifecycle 기능이 모두 lookup index를 건너뜁니다. 9.5.7에서 delete `min_age: 12m` policy를 붙여 만든 `notes-lookup2`와, 같은 policy를 붙인 일반 index `notes-plain-ttl`을 업그레이드한 뒤 지켜봤습니다.

- `_ilm/explain`은 `managed: false`, `unmanaged_reason`은 "Index [notes-lookup2] is a lookup index, which is not compatible with lifecycle management."였습니다.
- `POST notes-lookup2/_ilm/retry`와 `POST _ilm/move/notes-lookup2`는 모두 400 "index [notes-lookup2] is a lookup index and cannot be managed by ILM"을 돌려줬습니다.
- 07:31:31(UTC)에 `notes-plain-ttl`은 지워졌고 `notes-lookup2`는 남아 있었습니다.
- `index.lifecycle.name` 설정은 index에 그대로 남아 있습니다.

되돌리는 설정은 없습니다. ILM으로 lookup index를 지우거나 정리하고 있었다면 9.6에서는 멈추므로, 지우는 작업을 직접 만들어야 합니다. 업그레이드 전에 policy를 떼어 두면(`POST <index>/_ilm/remove`) 남은 설정 때문에 헷갈릴 일이 없습니다.

## pipeline 크기와 개수

제한 값과 검사 시점은 [04](../04-data-definitions/#pipeline-크기와-개수-제한)에 있습니다. 업그레이드 관점에서 확인한 것은 이미 있는 pipeline입니다.

9.5.7에서 `set` processor 값에 1,100,000자를 넣은 pipeline `notes-big`(본문 약 1.1MB)을 만들었습니다. 9.6.0으로 올린 뒤에도 `_simulate`는 정상이었습니다. 그런데 이 pipeline의 정의를 그대로 다시 PUT하자 400이 돌아왔습니다.

```text
pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting
```

changelog에는 한도를 넘은 클러스터에서도 기존 pipeline을 그보다 크지 않은 정의로 바꿀 수 있다고 적혀 있습니다. 소스 코드를 보면 이 예외는 전체 크기(`max_total_metadata_size`)에만 있습니다. REST 계층(`RestPutPipelineAction`)은 요청 본문 길이를 먼저 보고, pipeline 하나의 크기 검사(`IngestService`)에도 기존 pipeline을 봐주는 조건이 없습니다. 배포할 때마다 모든 pipeline을 다시 PUT하는 CI라면, 1mb를 넘는 pipeline 하나 때문에 배포 전체가 실패합니다. 같은 이름의 pipeline을 작은 정의로 바꾸는 PUT은 200이었습니다.

개수는 built-in pipeline을 포함해서 셉니다. Kibana와 integration이 없는 9.6.0 노드에서도 업그레이드 몇 분 뒤 pipeline은 제가 만든 2개를 포함해 23개였습니다. 노드를 띄우고 몇십 초 안에 세면 built-in pipeline이 아직 설치되는 중이라 18개로 적게 나왔습니다. `max_pipelines`를 23으로 낮추자 새 pipeline 생성은 아래처럼 거부됐고, 기존 pipeline을 고치는 PUT은 200이었습니다. 실험 뒤 설정은 `null`로 되돌렸습니다.

```text
could not create pipeline [notes-new] because the maximum number of pipelines [23] would be exceeded; this limit is controlled by the [ingest.pipeline.max_pipelines] setting
```

큰 pipeline은 대개 script나 매핑 사전을 processor 안에 넣은 경우입니다. 사전은 enrich policy나 lookup index로 옮기면 pipeline이 작아집니다. 바로 줄이기 어렵다면 업그레이드 직후 `ingest.pipeline.max_pipeline_size`를 올리고, 그 값을 변경 기록에 남깁니다.

## dense_vector의 fields API 결과

`index.mapping.exclude_source_vectors: false`인 index에 같은 vector를 두 가지 형태로 넣었습니다. 문서 1은 base64 문자열(`"P4AAAEAAAABAQAAA"`), 문서 2는 숫자 배열(`[1.0, 2.0, 3.0]`)입니다. `"fields": ["v"]`로 검색한 결과입니다.

| | 문서 1 | 문서 2 |
| --- | --- | --- |
| 9.5.7 | `["P4AAAEAAAABAQAAA"]` | `[1.0, 2.0, 3.0]` |
| 9.6.0 | `[1.0, 2.0, 3.0]` | `[1.0, 2.0, 3.0]` |
| 9.6.0, `{"field": "v", "format": "binary"}` | `["P4AAAEAAAABAQAAA"]` | `["P4AAAEAAAABAQAAA"]` |

`_source`는 두 버전 모두 넣은 그대로였습니다. 9.6.0의 기본값은 넣은 형태와 상관없이 숫자 배열이고, `format: binary`는 모두 base64 문자열입니다. 9.5.x처럼 넣은 형태를 그대로 돌려주는 형식은 없습니다. 애플리케이션이 fields API에서 문자열을 받아 decode한다면 `format: binary`를 붙이거나 숫자 배열을 받도록 고칩니다. 9.2.0 이후 기본값인 `exclude_source_vectors: true` index는 이 변경의 대상이 아닙니다(changelog 기준).

## 함께 볼 known issues

9.6.0에는 breaking change 말고도 known issues가 올라 있습니다. `simple_pattern` tokenizer를 실제로 확인한 결과는 [08](../08-major-upgrade/#9x에서-알려진-문제)에 있습니다. 그 밖의 항목은 [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에서 9.6.0을 찾아 봅니다. 이번 실측에서는 다루지 않았습니다.

## 업그레이드 체크리스트

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**9.6.0 전환 여부를 deprecations API 하나로 정하지 마세요.**

9.5.7 실험에서 응답이 비어 있어도 따로 확인할 항목이 남았습니다. 실제 template의 rollover와 pipeline 등록, 벡터 조회를 시험하고 기존 클라이언트가 처리하지 못하면 전환을 미루세요.

</aside>

1. 9.5.x에서 `precheck-96.py`를 돌려 대상을 찾습니다.
2. TSDS마다 ILM에 남길지, data stream lifecycle로 옮길지 정하고 template에 반영합니다. `prefer_ilm: false`인데 lifecycle이 없는 TSDS를 먼저 봅니다.
3. lookup index에서 ILM policy를 떼고, 지우는 작업이 필요하면 따로 만듭니다.
4. 1mb에 가까운 pipeline을 줄이거나, 업그레이드 뒤 올릴 `max_pipeline_size` 값을 정해 둡니다.
5. fields API로 `dense_vector`를 읽는 코드를 찾습니다.
6. 검증 환경을 9.6.0으로 올려 실제 template, pipeline으로 rollover와 PUT을 해 봅니다.
7. 업그레이드 뒤 `GET _data_stream`의 `managed_by`, `next_generation_managed_by`와 `_ilm/explain`을 업그레이드 전 결과와 비교합니다.
