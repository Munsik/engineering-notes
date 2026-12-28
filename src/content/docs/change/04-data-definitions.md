---
title: "Elasticsearch template·mapping·pipeline 변경 적용 시점"
description: "index template은 새 index가 생길 때 적용됩니다. ingest pipeline을 바꾸면 해당 pipeline을 거치는 다음 문서부터 영향을 받으므로 두 변경을 따로 검증합니다."
related:
  - change/03-managed-assets
  - data/06-mappings-and-fields
  - ingest/02-where-to-parse
sidebar:
  label: 04. 데이터 정의 변경
  order: 4
tags: [changes, modeling]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

주문 로그의 처리 시간을 숫자 `35`에서 단위를 붙인 `35ms`로 바꾸려 합니다. [사용자 설정을 둘 위치](../03-managed-assets/)도 정했고 새 template을 미리 보니 해당 필드는 문자열을 받습니다. 지금 pipeline을 바꾸면 다음 주문은 저장될까요?

:::note[기준]
2026년 12월 28일 공식 문서를 대조했습니다. 12월 21일 [격리 실습](https://github.com/Munsik/engineering-notes/tree/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation)에서는 자체 관리형 Elasticsearch 9.6.0 Basic의 일반 data stream에 합성 주문을 썼습니다. 시계열 data stream과 failure store는 시험하지 않았습니다. Elasticsearch 9.x API 문서에서 [pipeline 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)은 정식 지원, [수집 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)은 실험 기능으로 표시됐습니다.
:::

[핵심 판단](#key-takeaway)

<span id="언제-반영되나"></span>
## 변경 사항별 반영 시점

현재 쓰기 index의 `elapsed`가 아직 `long`이면 이 주문의 `35ms`는 거부될 수 있습니다. data stream이 새 문서를 보내는 [현재 쓰기 index](https://www.elastic.co/docs/manage-data/data-store/data-streams)의 mapping부터 확인하세요. [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover)를 하면 새 index가 쓰기를 넘겨받습니다.

| 변경 | 언제 어디에 적용되나 | 확인할 곳 |
| --- | --- | --- |
| [index template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)이나 [컴포넌트 template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template) 변경 | 변경한 구성이 다음 index를 만들 때 선택돼야 적용됩니다. 기존 mapping은 그대로입니다. | [template 미리 보기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)와 [실제 mapping](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) |
| [기존 pipeline](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline)의 처리 단계 변경 | 즉시 반영됩니다. 다음 문서가 이 pipeline을 거치는지 확인하세요. | [실제 적용 경로](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)와 출력 필드 |
| data stream에 [`_mapping`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-mapping)으로 새 필드 추가 | 기본적으로 현재 쓰기 index를 포함해 기존 index 모두에 적용됩니다. `write_index_only=true`면 현재 쓰기 index에만 적용됩니다. | [향후 index용 template](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)도 따로 수정 |

Elasticsearch 9.6에서 `PUT _data_stream/{name}/_mappings`로 [스트림별 mapping](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-mappings)을 지정하면 template보다 우선합니다. 기존 index는 바뀌지 않고 이후 rollover로 만든 쓰기 index부터 적용됩니다.

[`_data_stream/{name}/_settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-settings)도 허용된 설정에 한해 template보다 우선합니다. 설정에 따라 기존 index 전체에 반영되거나 다음 rollover 때 적용됩니다.

### pipeline 크기와 개수 제한

[9.6.0에서 도입한 제한](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)도 확인하세요. [클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)에서 `defaults.ingest.pipeline`만 읽었습니다. [첫 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)의 기본값은 같았습니다. 아래 [검사 시점](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)은 공식 문서에 근거합니다. 운영 환경의 실제 설정이나 한도를 넘겼을 때의 동작은 측정하지 않았습니다.

| `ingest.pipeline` 아래 설정 | 관찰한 기본값 | 검사 시점 |
| --- | --- | --- |
| `max_pipelines` | `10000` | 새로 만들 때. 이미 한도를 초과해도 기존 pipeline은 계속 동작합니다. |
| `max_pipeline_size` | `1mb` | 생성·수정 시 한 pipeline의 직렬화 크기를 검사합니다. 파싱 전에는 공백을 포함한 요청 본문 크기도 따로 검사합니다. |
| `max_total_metadata_size` | `25mb` | 전체 직렬화 크기가 늘어날 때 검사합니다. 이미 한도를 넘었어도 같은 크기나 더 작은 정의로 교체하면 이 제한에 걸리지 않습니다. |

세 값은 [동적으로 변경](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)할 수 있습니다. Serverless에서는 직접 설정할 수 없으므로 상향이 필요하면 지원팀에 요청하세요.

## 적용 전에 확인하는 API

- [`_index_template/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)는 제안한 template 구성을 확인합니다. [`_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)는 index 이름으로 적용될 구성을 계산합니다. 두 요청 모두 `manage_index_templates` 클러스터 권한이 필요합니다.
- [`_ingest/pipeline/{id}/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)는 지정한 pipeline을 실행합니다. `read_pipeline` 클러스터 권한이 필요합니다. 처리기별 결과가 필요하면 `verbose=true`를 사용하세요.
- [`_ingest/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)는 기본·최종 pipeline을 거친 결과를 대상 mapping과 대조합니다. 다른 index로 경로를 바꾸는 처리기가 있으면 그 경로도 따릅니다. 대상의 `index` 권한이 필요합니다. 문서는 저장하지 않으므로 문서별 오류를 읽고 실제 쓰기도 별도로 확인하세요.

<span id="같은-주문을-롤오버-전후에-보내면"></span>

### 같은 주문을 rollover 전후에 보내면

[실행 코드](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/run.py)는 `orders-test`의 기본 pipeline에 [`set` 처리기](https://www.elastic.co/docs/reference/enrich-processor/set-processor)를 넣어 첫 주문 `seed`의 `elapsed`를 숫자 `35`로 채웠습니다. 이때 mapping은 `long`이었습니다. 처리 시간을 파싱하지 않고 상수를 지정했습니다. 이어 template의 타입을 `keyword`로 바꾸고 기본 pipeline이 문자열 `35ms`를 넣도록 수정했습니다.

두 변경을 마친 뒤 같은 합성 주문 한 건에 ID `retry`를 붙여 rollover 전후에 한 번씩 [생성 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)을 보냈습니다. 두 시점 사이에는 rollover만 했습니다. [첫 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)은 매번 새 노드에서 요청과 응답을 21쌍씩 기록했습니다. 아래 결과는 두 회차에서 같았습니다.

| 확인한 항목 | rollover 전 | rollover 후 |
| --- | --- | --- |
| 현재 쓰기 index의 타입 | `long` | `keyword` |
| pipeline 출력 | `35ms` | `35ms` |
| 수집 시뮬레이션 | HTTP 200, 문서 파싱 오류 | HTTP 200, 문서 오류 없음 |
| 실제 쓰기 | HTTP 400, 거부 | HTTP 201, 생성 |
| 스트림 검색 결과 | `seed` 1건 | `seed`와 `retry`, 총 2건 |

rollover 전에도 template 미리 보기에는 이미 `keyword`가 나왔습니다. 하지만 수집 시뮬레이션과 실제 쓰기에서 모두 `elapsed`의 `35ms`를 `long`으로 해석하지 못했다는 오류가 났습니다. 두 시점의 변환값이 같으므로 이 사례에서 먼저 확인할 곳은 실패 당시 쓰기 index의 mapping입니다.

실행 코드는 rollover 전 쓰기에 HTTP 400을, 이후 쓰기에 2xx를 요구했습니다. 실제로 관찰한 201과 세대별 저장 위치는 [저장 기록을 읽는 검사 코드](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/check.py)로 확인할 수 있습니다. 각 회차의 rollover 응답에 나온 index 이름을 검색 결과의 index 및 문서 ID와 대조하면 `seed`는 이전 세대에, `retry`는 새 세대에 있습니다. 각 시점의 검색 결과는 두 회차에서 건수가 같았습니다. 검색 응답에서 일치한 문서 목록만 저장해 시간 초과나 shard 실패 여부는 확인할 수 없습니다. 쓰기 성능은 측정하지 않았습니다.

[핵심 판단](#key-takeaway)

## breaking change와 그렇지 않은 변경

숫자 필드에서 [형 변환](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/coerce)을 허용하면 `"35"`처럼 숫자로 읽을 수 있는 문자열은 받아들일 수 있습니다. 이번에 거부된 값에는 단위까지 들어 있었습니다. 또 숫자 필드에 [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed)를 켜면 문서는 저장돼도 잘못된 값은 색인되지 않을 수 있습니다. 두 설정을 바꿔 가며 시험하지는 않았습니다. 주문 수와 처리 시간이 색인된 주문 수가 다르면 `_ignored`에 해당 필드가 있는지 확인하세요.

### type을 바꿔야 할 때

[둘째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)의 마지막 응답에서 `elapsed`는 이전 세대의 `long`과 새 세대의 `keyword`로 나뉩니다. [`_field_caps`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)로 읽을 범위 전체의 타입을 확인하세요. 이번 시험에서는 평균을 계산하지 않았습니다. 평균이 필요하다면 처리 시간을 숫자로 저장하고 화면에서 단위를 붙이세요.

기존 필드의 타입을 모든 세대에서 통일해야 한다면 [새 스트림을 준비](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)하고 [`_reindex`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)로 옮기세요. 먼저 `35ms` 같은 값이 대상 타입과 단위에 맞게 변환되는지 확인하세요. 대상이 data stream이면 `op_type: create`가 필요합니다. 기존 문서를 덮어쓸 수 없으므로 충돌과 실패도 대조하세요.

재시도 전에는 업무 키로 읽기 범위 전체를 검색하세요. [이전 별칭 시험](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) 두 회차에서는 둘째 index가 거부한 ID로 셋째 index에 다시 쓰자 첫째와 셋째에 한 건씩 남았습니다. 위 주문 시험에서 문서 ID는 `seed`와 `retry`로 다르지만 두 문서 모두 `order: demo`입니다. 검색 결과가 두 건이어도 서로 다른 주문 두 건을 처리했다고 볼 수 없습니다. `retry`의 첫 쓰기는 거부됐습니다. 이미 성공한 쓰기를 다시 보내도 안전한지는 이 시험으로 판단할 수 없습니다. [기존 pipeline 시험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) 40~49행의 별칭 기록도 주문 시험 횟수에 포함하지 않았습니다.

### 새 필드를 추가해도 과거 값이 비어 있다면

기존 필드를 다른 방식으로도 색인하는 [다중 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields)를 추가해도 과거 문서의 새 필드가 자동으로 채워지지는 않습니다. [Hosted 9.6.0 실험](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96)에서는 이번 주문과 별개의 합성 문서가 든 index 두 개에 `labels.run.raw`를 추가했습니다.

[실행 절차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/console.py)와 [원본 응답](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/ech-mapping.json)에서 각 index의 전체 문서 중 `exists`로 새 필드가 검색된 비율을 계산했습니다. 두 index 모두 필드 추가 직후 **0/41**, [`_update_by_query?refresh=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query)로 전체를 갱신한 뒤 **41/41**이었습니다. 각 41건을 갱신했고 버전 충돌과 실패는 각각 0건이었습니다.

갱신 요청의 `took`은 30ms와 16ms로 14ms 차이였습니다. 이 두 값으로 운영 소요 시간을 추정할 수는 없습니다. 새 필드가 비어 있다면 갱신 범위와 실패 내역을 확인하세요. 모두 채워졌어도 표본으로 실제 값이 의도와 맞는지 확인하세요.

## 수집 시뮬레이션에서 오류가 보인다면

[예전 Hosted 9.5.5 기록](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/labs/change/README.md)에는 요청 13건이 HTTP 200이었다고 요약돼 있습니다. 이 요약만으로 각 문서가 mapping 검증을 통과했는지는 알 수 없습니다.

[별도 9.6.0 Trial 시험](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)의 두 회차에서 모두 `price`에 숫자 `35`를 넣고 상위 pipeline을 대체했습니다. ID를 생략하자 출력에 `marker: new`가 있으면서도 문서별 오류에는 `_id` 문제가 표시됐습니다. 같은 입력에 ID를 넣었을 때는 이 오류가 없었습니다. 이 예만으로 모든 시뮬레이션에 ID가 필수라고 단정할 수는 없습니다.

ID를 지정하고 하위 pipeline만 대체하면 `marker`가 `original`이었습니다. 상위를 대체했을 때의 `new`와 달랐지만 두 실행 목록에는 상위 이름만 나왔습니다. 하위 처리기의 동작이 중요하면 구별하기 쉬운 시험값을 넣고 출력 필드까지 확인하세요.

## ILM policy 변경

[index 수명 주기 관리(ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management)는 index가 단계에 들어갈 때 해당 단계의 정의를 저장합니다. [정책을 변경](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates)해도 안전하게 적용할 수 있어야 저장된 정의를 갱신합니다. 이미 실행 중인 단계에는 `min_age` 변경이 반영되지 않습니다. 다음 단계에 들어가면 변경된 정책에서 그 단계의 정의를 읽습니다.

[`_ilm/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)에서 index별로 정책 이름(`policy`), 단계(`phase`), 저장된 정의의 버전(`phase_execution.version`)을 대조하세요. 예를 들어 두 index가 모두 `hot`이어도 적용된 정의의 버전까지 같은지는 따로 확인해야 합니다.

rollover 진행 상황은 응답의 `action`과 `step`에서 확인하세요. `rollover` 작업이 `check-rollover-ready`에 있으면 아직 조건을 확인하는 단계입니다. 주문 시험에서는 ILM 정책 변경을 시험하지 않았습니다.

data stream과 ILM은 [자체 관리형 Basic](https://www.elastic.co/subscriptions)과 [Hosted Standard](https://www.elastic.co/subscriptions/cloud)에 포함됩니다. [Serverless에서는 ILM을 지원하지 않습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover). 이 경우 data stream 수명 주기 설정을 확인하세요.

## 배포를 계속해도 될까

현재 index가 새 값을 거부하면 배포 확대를 멈추세요. 원래 입력과 변환값, 쓰기 대상의 mapping, 문서별 오류를 함께 보관하세요. 격리 환경에서 같은 입력과 pipeline으로 두 세대를 비교하되, 변환 결과부터 다르면 mapping만으로 원인을 설명할 수 없습니다. 재개 전에는 예상한 업무 키와 건수, 처리 시간 집계가 두 세대를 포함한 읽기 범위에서 맞는지 확인하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**이전 세대에서만 쓰기가 실패했다면 당시 쓰기 index의 mapping부터 확인하세요.** 이 증상만 보고 새 pipeline을 되돌리지는 마세요. 같은 입력이 두 세대 모두에서 `35ms`로 변환됐다면 이전 필드가 숫자만 받는지 확인하세요. 두 세대가 모두 거부했다면 입력 형식과 처리기 오류부터 살피세요.

쓰기가 실패하는 동안은 배포를 멈추세요. 쓰기는 되는데 두 세대를 합친 평균이 나오지 않으면 `_field_caps`로 두 세대의 `elapsed` 타입부터 비교하세요. 평균을 계산하려면 처리 시간은 숫자로 저장하고 단위는 화면에 표시하세요.

배포를 재개하려면 세 가지를 확인하세요. 같은 입력으로 쓰기가 성공해야 합니다. 업무 키로 대조했을 때 누락되거나 중복된 주문이 없어야 합니다. 두 세대를 합친 처리 시간 평균도 예상과 맞아야 합니다.

</aside>
