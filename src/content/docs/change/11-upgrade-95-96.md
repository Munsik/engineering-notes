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
tags: [changes, audit]
measuredVersions: ["9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

다음 점검 시간에 Elasticsearch를 9.6.0으로 올리고 수집 pipeline을 다시 배포해도 될까요? 9.5.7 시험 환경에서 `GET _migration/deprecations`로 확인한 여섯 항목에는 경고가 없었습니다. 그래도 배포 요청이 받아들여지는지, 쓰기 index가 처음 교체된 뒤에도 기존 정책이 데이터를 지우는지 따로 확인해야 합니다.

:::note[기준]
- 2026년 12월 14일 로컬 self-managed 단일 노드에서 확인했습니다. Elasticsearch 9.5.7을 띄워 테스트 객체를 만들고, 노드를 멈춘 뒤 같은 data path로 9.6.0을 띄웠습니다. 첫 회차는 요청을 손으로 보냈고, 재실행은 같은 요청을 스크립트로 묶어 새 data path에서 처음부터 돌렸습니다. 실험 README에 따르면 security와 ML은 껐습니다. 결과 파일에는 이 설정의 응답이 없습니다. 합성 데이터를 사용했습니다. index를 삭제하는 실습 셸 스크립트는 격리 환경에서만 실행하세요.
- 2026-12-27에는 9.6.0 새 노드 두 곳에서 같은 테스트 객체를 업그레이드 없이 처음 만들어 9.6.0 쪽 동작을 반복했습니다([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/b554be86a65bf68947fc5f0498af72d71897d0c4/labs/change/upgrade-95-96/rerun-local)).
- 같은 날 빈 볼륨 두 개를 따로 준비해 [9.5.7에서 9.6.0으로 두 번 업그레이드](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144)했습니다. 각 회차에서 재시작 전후의 클러스터 ID가 같았고, 두 회차의 ID는 달랐습니다. 두 버전 모두 활성 Basic, CPU 1개, JVM heap 1 GiB였고 보안과 ML은 껐습니다. 아래에서 ‘첫 회차’와 ‘재실행’은 12월 14일 기록을 가리킵니다.
- rolling upgrade, 여러 노드, Kibana와 integration이 있는 클러스터는 재현하지 않았습니다. Elastic Cloud Hosted(ECH) 9.6.0에서 `metrics` 정책을 쓰는 TSDS를 새로 만들어 확인한 요청과 결과 요약은 [`metrics-lifecycle-96.console`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/metrics-lifecycle-96.console)에 있습니다. 결과는 요청 위 주석으로만 남아 있고 원본 응답은 없습니다.
- [9.6.0의 변경 목록](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)과 기존 두 회차의 기록을 2026년 12월 25일에 대조했습니다. 9.6.0은 시험한 버전입니다. 실제 배포할 패치 버전의 알려진 문제도 확인하세요.
- 원래 업그레이드 기록에는 구독 등급이 없습니다. 아래의 별도 벡터 시험에서는 Basic을 확인했습니다. 대상 환경의 [자체 관리형](https://www.elastic.co/subscriptions) 또는 [Hosted](https://www.elastic.co/subscriptions/cloud) 구독과 배포 계정의 API 권한을 각각 확인하세요.
- Elasticsearch Serverless에서는 [index 수명주기 관리(ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management)를 지원하지 않습니다. 아래의 ILM 전환 절차는 버전을 직접 선택하는 Elastic Stack에만 적용하세요. Serverless에도 [수집 pipeline 한도](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)는 적용되지만 한도를 높이려면 지원팀에 요청해야 합니다.
- 테스트 객체를 만드는 스크립트, 점검 스크립트, 실행 결과는 [`labs/change/upgrade-95-96/`](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96)에 있습니다.
:::

[핵심 판단](#key-takeaway)

## 다섯 가지 변경과 드러나는 시점

| 변경 | 언제 드러나나 | 이번 실측 | 대응 범위 |
| --- | --- | --- | --- |
| 별도 수명주기와 ILM 정책이 모두 없는 TSDS에 최소 수명주기 적용 | 업그레이드 직후 | 기존 backing index를 바로 data stream lifecycle이 관리 | cluster setting `data_streams.lifecycle.minimum.enabled: false` |
| 수정하지 않은 `metrics` 정책을 쓰고 `prefer_ilm`을 지정하지 않은 TSDS의 새 세대를 data stream lifecycle이 관리 | 첫 rollover | 새 backing index에 `prefer_ilm: false`가 붙고 data stream lifecycle이 관리 | `data_streams.lifecycle.prefer_by_default.metrics_enabled: false` 또는 template에 `index.lifecycle.prefer_ilm: true` |
| ILM과 data stream lifecycle이 lookup index를 건너뜀 | 업그레이드 직후 | ILM이 멈추고 retry, move API가 400 | 삭제가 필요하면 별도 절차 지정 |
| ingest pipeline 개수와 크기 제한 | 다음 pipeline 생성, 수정 | 1mb를 넘는 기존 pipeline은 시뮬레이션에 응답했지만 같은 내용으로 다시 PUT하면 400 | 본문 축소 후 PUT 재시험 |
| `dense_vector` fields API 기본 형식이 숫자 배열로 | 업그레이드 직후 검색 응답 | 문자열로 넣은 vector가 fields API에서 숫자 배열로 나옴 | 요청에 `format: binary` |

두 회차 모두 전환 전후에 `filter_path`로 조회한 여섯 항목(클러스터, 노드, index 설정과 template, ILM 정책, data stream)이 비었습니다. Kibana Upgrade Assistant는 실행하지 않았습니다([08](../08-major-upgrade/#upgrade-assistant와-deprecation)). 9.6.0에서 확인할 기본값은 [수명주기 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)과 [수집 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)에 있습니다.

| 설정 | 9.6.0 기본값 |
| --- | --- |
| `data_streams.lifecycle.minimum.enabled` | `true` |
| `data_streams.lifecycle.prefer_by_default.metrics_enabled` | `true` |
| `data_streams.lifecycle.target.merge.policy.time_series_floor_segment` | `512mb` |
| `data_streams.lifecycle.target.merge.policy.time_series_merge_factor` | `8` |
| `ingest.pipeline.max_pipeline_size` | `1mb` |
| `ingest.pipeline.max_pipelines` | `10000` |
| `ingest.pipeline.max_total_metadata_size` | `25mb` |

2026-12-27 9.6.0 새 노드 두 곳에서 `include_defaults`로 조회한 값도 위 표와 같았습니다.

9.5.7 첫 회차에서 `data_streams.lifecycle.minimum.enabled`를 미리 끄려 하자 HTTP 400과 `not recognized`가 돌아왔습니다. 재실행에서는 이 요청을 보내지 않았습니다.

[12월 27일에 반복한 두 업그레이드](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144)에서도 여섯 항목은 모두 비어 있었고 9.5.7은 이 설정을 거부했습니다. 두 번 모두 `notes-tsds-preferfalse`의 기존 index를 그대로 유지하자 관리 주체가 ILM에서 data stream 수명주기로 바뀌었습니다. 9.6.0에서 최소 수명주기를 끄면 ILM으로 돌아갔고 설정을 지우면 다시 data stream 수명주기가 적용됐습니다. 기본 metrics 스트림은 1세대가 ILM에 남았고 rollover 뒤 2세대부터 data stream 수명주기를 사용했습니다.

## 업그레이드 전에 대상 찾기

9.5.x에서 점검할 후보를 먼저 찾으세요. [`precheck-96.py`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/upgrade-95-96/precheck-96.py)는 Python 표준 라이브러리로 설정을 조회합니다. 수정하지 않은 `metrics` 정책을 쓰는 일부 스트림에서는 [template 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)을 위해 `POST _index_template/_simulate/<template>`도 보냅니다. template은 변경하지 않지만 보안이 켜져 있으면 이 요청에 `manage_index_templates` 클러스터 권한이 필요합니다. 요청이 거부되어 중단되면 이후 항목은 미확인으로 남기세요. 다음은 첫 9.5.7 결과의 일부입니다.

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

출력은 점검 후보입니다. `metrics` 정책을 쓰는 스트림에서 스크립트가 `no change`라고 해도 실제 관리 주체를 확인하세요. template에 `prefer_ilm`이 명시되면 `true`와 `false` 어느 쪽이든 이 문구가 나올 수 있습니다.

| 항목 | 보는 API | 판단 |
| --- | --- | --- |
| TSDS | `GET _data_stream`의 `index_mode`, `ilm_policy`, `lifecycle`, write index의 `prefer_ilm`. `metrics`를 쓰면 `POST _index_template/_simulate/<template>` | 아래 TSDS 절의 네 경우 |
| `metrics` policy | `GET _ilm/policy/metrics` | version 1이고 유일한 단계인 hot에 rollover만 있으면 수정하지 않은 것 |
| lookup index | `GET _all/_settings/index.mode,index.lifecycle.name` | `index.mode: lookup`에 policy가 붙어 있음 |
| pipeline | `GET _ingest/pipeline` | 공백 없는 JSON 크기와 개수 |
| `dense_vector` | `GET _field_caps?fields=*&types=dense_vector&include_unmapped=true&expand_wildcards=all`, index의 `index.mapping.exclude_source_vectors` | 값이 `false`인 index |

점검 스크립트는 크기가 큰 순서로 pipeline 다섯 개만 출력합니다. 한도를 넘는 정의가 여섯 개 이상이면 일부 이름이 빠집니다. 배포 목록의 모든 이름을 필터 없이 조회한 `GET _ingest/pipeline` 결과와 대조하세요.

스크립트의 크기 추정값은 실제 배포 요청보다 작을 수도, 클 수도 있습니다. 배포 도구가 들여쓰기를 넣으면 요청이 더 커집니다. 반대로 스크립트는 [Python의 기본 설정](https://docs.python.org/3/library/json.html)으로 한글을 이스케이프하므로 한글을 그대로 보내는 도구보다 크게 계산할 수 있습니다.

예를 들어 `description`에 ‘가’를 180,000번 넣고 `processors`를 빈 배열로 둔 합성 JSON을 공백과 개행 없이 UTF-8로 인코딩했습니다. 기본 설정은 1,080,034바이트, `ensure_ascii=False`는 540,034바이트였습니다. 같은 내용인데도 스크립트의 비교 기준인 1,048,576바이트를 한쪽만 넘습니다. 이 계산으로는 서버가 저장할 크기나 PUT 성공 여부를 알 수 없습니다.

[자체 관리형 9.6.0 Trial에서 같은 정의를 실제로 등록해 봤습니다](https://github.com/Munsik/engineering-notes/tree/767e85f7849a8f5fa49be314fc4d180be01ae642/labs/editorial-103/encoding-and-retries). 새 노드 두 곳에서 각각 한글 그대로, 이스케이프한 형태, 다시 한글 그대로 PUT했습니다. 두 번 모두 HTTP 200 → 400 → 200이었습니다. 가운데 요청은 본문 크기 한도를 넘었습니다. 거절 직후에도 GET으로는 앞서 저장한 정의가 보였습니다. 배포 도구가 보낸 바이트 수와 그 요청의 응답을 함께 남기세요. 이 예제에는 실행할 프로세서가 없어 처리 결과는 따로 확인해야 합니다.

## TSDS의 lifecycle

12월 14일에는 시계열 data stream(TSDS) 세 개와 일반 스트림 하나를 같은 데이터 경로에서 업그레이드했습니다. `notes-tsds-preferfalse`만 두 버전에서 따로 만들어 비교했습니다. 9.5.7에서는 첫 회차에 한 번 만들었고, 9.6.0 열은 두 회차 모두 9.6.0에서 새로 만든 스트림의 결과입니다.

| data stream | 정의 | 9.5.7 | 9.6.0 첫 확인 | 9.6.0 rollover 뒤 |
| --- | --- | --- | --- | --- |
| `notes-tsds-metrics` | `metrics` policy, `prefer_ilm` 지정 안 함 | ILM | `000001`은 ILM. `next_generation_managed_by`가 data stream lifecycle | `000002`를 data stream lifecycle이 관리 |
| `notes-tsds-ilmpinned` | `metrics` policy, `prefer_ilm: true` | ILM | ILM | ILM |
| `notes-tsds-unmanaged` | policy와 lifecycle 모두 없음 | Unmanaged | `000001`을 바로 data stream lifecycle이 관리 | 확인 안 함 |
| `notes-tsds-preferfalse` | 직접 만든 policy(delete phase 있음), `prefer_ilm: false` | ILM | data stream lifecycle. `_ilm/explain`은 `managed: false` | 확인 안 함 |
| `notes-ds-standard` | 일반 data stream, lifecycle 없음 | Unmanaged | Unmanaged | 확인 안 함 |

[최소 수명주기](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/data-stream-lifecycle-settings)는 rollover와 tail merge를 수행합니다. 클러스터에 보관 기간을 정해도 이 기능은 삭제나 다운샘플링을 수행하지 않습니다. `notes-tsds-unmanaged`에서는 `GET _data_stream/notes-tsds-unmanaged/_lifecycle`에 `minimum_lifecycle_enabled: true`가 나왔습니다. 자동 rollover 시점은 확인하지 않았습니다.

`notes-tsds-preferfalse`에는 삭제 최소 연령이 `3650d`인 정책이 있습니다. 9.6.0에서 ILM 관리가 해제됐으므로 이 정책에 삭제를 맡길 수 없습니다. 실제로 3650일을 기다리거나 디스크 사용량을 측정하지는 않았습니다.

`notes-tsds-metrics`는 [03](../03-managed-assets/#업그레이드로-정의가-바뀌는-경우)에 적은 조건 그대로였습니다. rollover로 만든 `000002`에는 index setting `index.lifecycle.prefer_ilm: "false"`가 명시적으로 들어갔습니다. `000001`의 `_lifecycle/explain`은 기존 `metrics` ILM 정책이 해당 세대를 관리한다고 설명했습니다.

9.6.0에서 같은 template으로 스트림을 처음 만들면 달랐습니다. 2026-12-27 새 노드 두 곳 모두 `notes-tsds-metrics`의 `000001`부터 data stream lifecycle이 관리했고, rollover한 `000002`도 `prefer_ilm: false`로 data stream lifecycle이었습니다. `notes-tsds-ilmpinned`는 두 세대 모두 ILM, 정책과 lifecycle이 없는 TSDS는 data stream lifecycle, 일반 스트림은 Unmanaged였습니다. 업그레이드한 스트림의 기존 세대와 새로 만든 스트림의 첫 세대는 관리 주체가 다를 수 있습니다.

### 되돌리는 설정을 넣었을 때

두 클러스터 설정을 순서대로 바꿨습니다. 첫 번째 설정은 새 세대에만 적용됩니다.

| 순서 | 설정 | 결과 |
| --- | --- | --- |
| 1 | `prefer_by_default.metrics_enabled: false` 뒤 rollover | `000003` 생성. 관리 주체는 2단계 뒤 확인 |
| 2 | `minimum.enabled: false` | `notes-tsds-unmanaged`는 다시 Unmanaged. `000003`은 ILM. `prefer_ilm: false`가 붙은 `000002`는 ILM으로 표시 |
| 3 | 두 설정을 `null`로 | `notes-tsds-unmanaged`는 다시 data stream lifecycle |

`notes-tsds-preferfalse`도 `minimum.enabled: false`를 넣자 ILM으로 돌아갔고, `null`로 되돌리자 다시 data stream lifecycle이 됐습니다. 업그레이드 기록에서는 1번만 넣었을 때 `000002`가 어떻게 되는지 따로 보지 않았습니다. 9.6.0에서 새로 만든 스트림으로 반복한 두 회차에서는 1번 직후 `000003`만 ILM이었고 `000001`과 `000002`는 data stream lifecycle이었습니다. `metrics_enabled`만 바꾸면 이미 만들어진 index의 설정은 그대로입니다. ECH 9.6.0에서 새로 만든 스트림에 `PUT _data_stream/<이름>/_settings`로 `index.lifecycle.prefer_ilm: true`를 넣자 rollover 없이 기존 `000001`도 ILM으로 표시됐다는 요약이 위 [`metrics-lifecycle-96.console`](https://github.com/Munsik/engineering-notes/blob/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/change/metrics-lifecycle-96.console)에 있습니다. ECH에서 반복한 기록은 없습니다. 같은 요청을 로컬 9.6.0 새 노드 두 곳에 보내자 두 번 모두 rollover 없이 `000001`이 ILM으로 표시됐고, rollover 뒤에는 두 세대 모두 `metrics` 정책의 ILM이었습니다.

[template 변경](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)은 새 backing index에 반영됩니다. 기존 세대마다 `GET _data_stream/<name>`의 `indices[].managed_by`와 `_ilm/explain`을 확인하고 다음 세대 예상값인 `next_generation_managed_by`와 비교하세요. 스트림 설정이나 생성 요청의 명시값도 `metrics` 기본값보다 우선합니다.

| 원하는 것 | 업그레이드 전에 할 일 |
| --- | --- |
| ILM에 남기기 | `@custom` component template이나 index template에 `index.lifecycle.prefer_ilm: true`. 9.5.7에서 만든 `notes-tsds-ilmpinned`는 업그레이드와 rollover 뒤에도 ILM이었습니다 |
| data stream lifecycle로 옮기기 | 기존 스트림에도 `data_retention`이 있는 `lifecycle`을 적용하고 ILM 정책이 있으면 `prefer_ilm: false`를 확인합니다. minimum lifecycle에 맡기면 retention이 없습니다 |
| `prefer_ilm: false`인데 lifecycle이 없는 TSDS | 삭제가 필요하면 위 두 방법 중 하나를 택합니다. 9.6.0 기본 설정에서는 최소 수명주기가 맡아 ILM 삭제 단계가 실행되지 않습니다 |

## lookup index와 ILM

ES|QL `LOOKUP JOIN`에서 오른쪽에 두는 index는 `index.mode: lookup`을 사용합니다([검색 03](../../search/03-esql/#담당-팀-붙이기)). 9.5.7에서 삭제 단계가 있는 ILM 정책을 붙인 뒤 `POST _ilm/move/notes-lookup`으로 삭제 단계를 지정하자 `acknowledged: true`가 돌아왔습니다. `indices.lifecycle.poll_interval`을 `10s`로 줄인 뒤 로그에는 07:18:21과 07:18:46이 찍혔습니다. 두 시각의 간격은 25초이고 마지막 조회 결과는 HTTP 404였습니다. 이 삭제 확인은 첫 회차뿐입니다. 재실행에서는 삭제 전에 노드를 멈췄습니다. 정확한 삭제 시각은 알 수 없습니다.

9.6.0에서는 index 수명주기 관리(ILM)와 data stream 수명주기 관리가 모두 조회용 index(`index.mode: lookup`)를 건너뜁니다. 9.5.7에서 조회용 index `notes-lookup2`와 일반 index `notes-plain-ttl`에 삭제 단계의 `min_age`가 `12m`인 정책을 똑같이 적용하고 업그레이드한 뒤 두 index를 비교했습니다.

- `_ilm/explain`은 `managed: false`, `unmanaged_reason`은 "Index [notes-lookup2] is a lookup index, which is not compatible with lifecycle management."였습니다.
- `POST notes-lookup2/_ilm/retry`와 `POST _ilm/move/notes-lookup2`는 모두 400 "index [notes-lookup2] is a lookup index and cannot be managed by ILM"을 돌려줬습니다.
- 첫 회차 실행 기록에서 07:31:31을 보면 `notes-plain-ttl`은 이미 사라졌고 `notes-lookup2`는 남아 있었습니다.
- 재실행 때는 두 index 모두 조회 시점에 남아 있었습니다. 삭제 완료를 다시 확인한 기록은 없습니다.
- 2026-12-27 9.6.0 새 노드 두 곳에서는 정책을 붙인 조회용 index 생성이 승인됐습니다. `unmanaged_reason`과 두 400 응답이 위와 같았고, 13분 30초 뒤 두 번 모두 `notes-plain-ttl`만 사라졌습니다.
- [12월 27일의 업그레이드 두 번](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144)에서는 9.5.7에서 첫 조회용 index가 404를 반환할 때까지 기다린 뒤 노드를 멈췄습니다. 나머지 두 index에는 12분 정책을 적용했습니다. 설정을 마친 뒤 재시작 시간을 포함해 일반 index의 마지막 200은 각각 732초와 734초, 첫 404는 742초와 744초에 확인했습니다. 조회용 index는 매번 200이었습니다. 조회 간격이 있어 정확한 삭제 시각은 알 수 없습니다.

삭제가 필요하면 별도 정리 절차와 담당자를 정하고, 참조하는 조인과 보관 요건을 확인하세요. `move` 승인 응답만으로는 삭제 완료를 확인할 수 없습니다.

## pipeline 크기와 개수

제한 값과 검사 시점은 [04](../04-data-definitions/#pipeline-크기와-개수-제한)에 있습니다. 업그레이드 관점에서 확인한 것은 이미 있는 pipeline입니다.

9.5.7에서 `notes-big`의 `set` 값에 문자 x를 1,100,000개 넣었습니다. `fixtures.sh`의 JSON을 줄바꿈까지 다시 계산하면 1,100,097바이트입니다. 9.6.0의 `_simulate`는 두 회차 모두 `msg: ok`를 반환했습니다. 응답 필터가 입력 필드 `msg`만 남겨서 프로세서가 쓰는 `tagged` 값은 확인할 수 없습니다. 같은 본문을 같은 이름에 다시 PUT하면 두 번 모두 HTTP 400이었습니다.

```text
pipeline request body of size [1mb] exceeds the maximum allowed size of [1mb]; this limit is controlled by the [ingest.pipeline.max_pipeline_size] setting
```

이 본문을 다시 보낸 요청의 오류 메시지는 두 값 모두 `1mb`로 표시합니다. 첫 회차 기록에는 `[1.1mb]`로 표시된 PUT도 하나 있습니다. 2026-12-27 9.6.0 새 노드 두 곳에서 같은 본문을 반복했을 때는 두 PUT 모두 위 메시지였습니다. [수집 설정](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)에 따르면 Elasticsearch는 파싱 전에 공백을 포함한 요청 크기를 검사한 뒤 개별 정의의 직렬화 크기도 검사합니다. 합계가 늘지 않는 교체를 허용하는 규칙은 `max_total_metadata_size`에만 적용됩니다. 같은 이름에 작은 정의를 PUT하자 두 회차 모두 `acknowledged: true`였습니다.

`max_pipelines`를 23으로 설정했을 때 두 회차 모두 새 `notes-new`는 거부됐고 기존 `notes-small` 수정은 승인됐습니다. 첫 기록에는 23개, 재실행에는 18개로 나옵니다. 재실행 스크립트는 `filter_path=*.description`으로 설명이 없는 정의를 빠뜨립니다. 이 차이를 설치 시점 탓으로 단정할 수 없습니다. 개수는 필터 없이 `GET _ingest/pipeline`으로 다시 세세요. 같은 객체를 만든 9.6.0 새 노드 두 곳에서는 필터 없이 23개, 설명이 있는 정의만 18개였고, 23을 한도로 둔 결과도 같았습니다.

[별도 시험](https://github.com/Munsik/engineering-notes/tree/f95f59832597db5931dca9d899a0a9f044f76af4/labs/editorial-103/pipeline-and-outcomes)에서 처리기가 같은 `line-a`와 `line-b`를 등록하고 `line-a`에만 설명을 넣었습니다. 9.6.0 노드 두 곳 모두 `GET _ingest/pipeline/line-*`으로 조회하면 두 이름이 나왔습니다. 위 [응답 필터](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/common-options)를 붙이면 `line-a`만 남았고 빼면 다시 둘 다 보였습니다. 삭제하지 않아도 개수가 줄어 보일 수 있습니다. 과거 기록에서 어떤 정의가 차이를 만들었는지는 알 수 없습니다.

```text
could not create pipeline [notes-new] because the maximum number of pipelines [23] would be exceeded; this limit is controlled by the [ingest.pipeline.max_pipelines] setting
```

보안이 켜져 있으면 [시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)에 필요한 `read_pipeline` 권한만으로는 [등록·수정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline)을 할 수 없습니다. 배포 계정에 `manage_pipeline` 또는 `manage_ingest_pipelines` 권한이 있는지 확인하세요.

저장된 pipeline은 `tagged: old`를 쓰고 배포 후보는 `tagged: new`를 쓴다고 가정하세요. 후보 정의를 요청 본문에 넣어 `POST _ingest/pipeline/_simulate`를 호출하면 후보를 시험합니다. 등록 요청이 거부된 뒤 `POST _ingest/pipeline/<id>/_simulate`로 같은 입력을 보내면 저장된 이전 정의가 실행될 수 있습니다. 두 응답에서 입력값 `msg: ok`만 보면 이 차이를 놓칩니다.

[별도 9.6.0 시험](https://github.com/Munsik/engineering-notes/tree/9b143d4fa6f758202bb335376adcbd8c023dbebe/labs/editorial-103/alias-and-version)에서 버전 1인 pipeline에 `if_version=2`로 교체를 요청하자 HTTP 400이 돌아왔습니다. 같은 입력(`event: test`)으로 ID를 지정해 시뮬레이션하니 `tagged: old`가 나왔습니다. 저장된 버전을 확인하고 `if_version=1`로 다시 배포한 뒤에는 `tagged: new`가 나왔습니다. 두 번 모두 같았습니다. 여기서 거절 사유는 버전 충돌입니다.

격리 환경에서 배포 도구가 보낸 요청의 바이트 수와 PUT 응답을 기록하세요. 등록에 성공하면 `GET _ingest/pipeline/<id>`로 읽은 정의에서 프로세서와 설정을 배포본과 대조하세요. 서버가 붙인 생성·수정 시각은 비교에서 빼고 버전은 따로 확인하세요. 같은 ID로 응답 필터 없이 시뮬레이션해 입력값 `msg`와 처리 결과 `tagged`가 각각 기대값과 일치하는지 확인한 뒤 [전환 여부](#key-takeaway)를 결정하세요.

## dense_vector의 fields API 결과

`index.mapping.exclude_source_vectors: false`로 설정한 index에 같은 벡터를 두 가지 형식으로 넣었습니다. 문서 1에는 Base64 문자열(`"P4AAAEAAAABAQAAA"`), 문서 2에는 숫자 배열(`[1.0, 2.0, 3.0]`)을 썼습니다. 아래는 `"fields": ["v"]`로 검색한 결과입니다.

| | 문서 1 | 문서 2 |
| --- | --- | --- |
| 9.5.7 | `["P4AAAEAAAABAQAAA"]` | `[1.0, 2.0, 3.0]` |
| 9.6.0 | `[1.0, 2.0, 3.0]` | `[1.0, 2.0, 3.0]` |
| 9.6.0, `{"field": "v", "format": "binary"}` | `["P4AAAEAAAABAQAAA"]` | `["P4AAAEAAAABAQAAA"]` |

12월 14일에는 표의 `format: binary` 행과 `_source`를 재실행에서만 조회했습니다. 9.6.0 재실행의 `_source`에는 두 입력 형식이 그대로 남았습니다. 2026-12-27 9.6.0 새 노드 두 곳에서 처음 만든 index도 표의 9.6.0 두 행과 같았습니다. 문자열을 디코딩하는 클라이언트는 `fields`에 `format: binary`를 지정하거나 숫자 배열을 처리하도록 바꾸고 두 문서로 시험하세요. 새 index의 [기본 설정](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector)인 `exclude_source_vectors: true`는 이 비교에서 시험하지 않았습니다.

[12월 27일의 두 업그레이드](https://github.com/Munsik/engineering-notes/tree/61fa8afa2262ed0c8e54002b5fb1f0486da039c0/labs/change/upgrade-95-96/confirm144) 모두 표의 세 행과 일치했고 원문 형식도 유지됐습니다. 같은 두 환경에서 큰 pipeline을 기존 이름과 새 이름으로 PUT하자 모두 400이었습니다. pipeline은 각각 총 23개였고 설명이 있는 정의는 18개였습니다. 기존 pipeline의 시뮬레이션에 성공해도 재배포는 실패할 수 있으므로 PUT 응답까지 남기세요.

같은 두 입력을 [별도 시험](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/editorial-103/vector-and-exclusions)에서 새 9.6.0 노드에 넣었습니다. 자체 관리형 Basic에서 Base64 문자열만 처리하는 코드는 기본 형식으로 두 건 모두 읽지 못했습니다. `binary`를 지정하면 두 건 모두 원래 좌표 (1, 2, 3)으로 복원했고, 설정을 요청에서 빼면 다시 두 건 모두 읽지 못했습니다. 두 회차의 결과가 같았습니다. 이 클라이언트라면 응답 형식을 맞출 때까지 [전환을 미루세요](#key-takeaway).

## 함께 볼 known issues

[알려진 문제](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)에 따르면 출발 버전인 9.5.7과 목표 버전인 9.6.0 모두 `s3` 저장소에 업로드할 때 오류가 날 수 있습니다. Amazon S3와 완전히 호환되지 않는 스토리지에서 스냅샷 생성이나 저장소 분석이 실패하는 문제입니다. Amazon S3 자체와 완전 호환 제품에는 이 문제가 없습니다. 같은 문서는 9.5.7의 `azure` 저장소도 특정 조건에서 스냅샷 생성이 성공으로 보고돼도 데이터를 잘못 저장할 수 있고, 복원할 때에야 실패가 드러날 수 있다고 적습니다. 9.5.9에서 수정됐고 이미 쓴 스냅샷은 고쳐지지 않으므로 Azure를 쓴다면 `verify_blob_contents=true`로 저장소 무결성 검사도 하세요. 복구를 이 저장소에 의존한다면 9.5.7에서 먼저 스냅샷 생성과 시험 복원을 확인하고 9.6.0 검증 환경에서 다시 시험하세요. 이번 실험은 이 경로를 다루지 않았습니다. `simple_pattern` 토크나이저를 확인한 결과는 [08](../08-major-upgrade/#9x에서-알려진-문제)에 있습니다.

## 업그레이드 체크리스트

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**9.5.7에서 확인한 여섯 항목에 경고가 없어도 기존 클라이언트가 벡터를 읽지 못하면 9.6.0 전환을 보류하세요.**

배포 담당자는 먼저 검증 환경에서 같은 두 문서를 기존 클라이언트로 읽고 복원한 좌표를 기록하세요. 별도 시험에서 Base64 문자열만 받는 클라이언트는 기본 응답 두 건을 모두 읽지 못했습니다. `fields`에 `format: binary`를 지정하자 두 건 모두 (1, 2, 3)으로 복원했습니다.

pipeline도 따로 확인하세요. `notes-big` 시뮬레이션에 보인 `msg: ok`는 입력값입니다. 같은 정의를 다시 PUT하자 두 회차 모두 HTTP 400이었습니다. 좌표가 맞더라도 재배포에 실패하거나 처리 결과를 확인할 수 없으면 계속 보류하세요.

클라이언트가 기대한 좌표를 복원하고, 배포 요청이 승인되고, 등록한 pipeline이 기대한 `tagged` 값을 쓰면 보관 요건을 확인하세요. 첫 rollover 전후에 세대별 관리 주체를 기록하세요. 각 세대와 조회용 index의 정리 절차가 보관·삭제 요건을 충족할 때 전환을 다시 검토하세요.

</aside>

1. 9.5.x에서 `precheck-96.py`를 돌려 대상을 찾습니다.
2. TSDS마다 ILM에 남길지, data stream lifecycle로 옮길지 정하고 template에 반영합니다. `prefer_ilm: false`인데 lifecycle이 없는 TSDS를 먼저 봅니다.
3. lookup index의 삭제 요건과 대체 절차를 확인합니다.
4. 배포할 pipeline마다 요청 크기를 확인합니다. 한도를 넘으면 직렬화 방식이나 정의를 조정해 다시 시험합니다.
5. fields API로 `dense_vector`를 읽는 코드를 찾습니다.
6. 검증 환경을 9.6.0으로 올려 실제 template과 pipeline으로 rollover와 PUT을 시험합니다. 배포한 버전의 처리 결과도 확인합니다.
7. 업그레이드 뒤 `GET _data_stream`의 `managed_by`, `next_generation_managed_by`와 `_ilm/explain`을 업그레이드 전 결과와 비교합니다.
