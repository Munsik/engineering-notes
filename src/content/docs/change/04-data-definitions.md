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
---

주문 로그의 처리 시간을 숫자 `35`에서 단위를 붙인 `35ms`로 바꾸려 합니다. [사용자 설정을 둘 위치](../03-managed-assets/)도 정했고 새 템플릿을 미리 보니 해당 필드는 문자열을 받습니다. 지금 파이프라인을 바꾸면 다음 주문은 저장될까요?

:::note[기준]
2026년 12월 21일 기준입니다. [격리 실습](https://github.com/Munsik/engineering-notes/tree/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation)은 자체 관리형 Elasticsearch 9.6.0 Basic의 일반 데이터 스트림에서 진행했습니다. 시계열 데이터 스트림과 실패 저장소는 시험하지 않았습니다. [파이프라인 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)은 정식 지원되고 [수집 시뮬레이션](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)은 실험 기능입니다.
:::

[핵심 판단](#key-takeaway)

<span id="언제-반영되나"></span>
## 변경 사항별 반영 시점

먼저 [현재 쓰기 인덱스](https://www.elastic.co/docs/manage-data/data-store/data-streams)를 찾으세요. 데이터 스트림에 들어오는 새 문서를 받는 인덱스입니다. [롤오버](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover)는 새 인덱스를 만들어 그 역할을 넘깁니다. 그때까지 기다리는 변경과 그 전에 적용되는 변경을 나눠 보세요.

| 변경 | 언제 어디에 적용되나 | 확인할 곳 |
| --- | --- | --- |
| [인덱스 템플릿](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)이나 [컴포넌트 템플릿](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-component-template) 변경 | 다음 인덱스를 만들 때 적용됩니다. 기존 매핑은 그대로입니다. | [템플릿 미리 보기](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)와 [실제 매핑](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) |
| [기존 파이프라인](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-put-pipeline)의 처리 단계 변경 | 변경이 바로 반영됩니다. 해당 파이프라인을 호출하는 다음 문서부터 확인하세요. | [실제 적용 경로](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)와 출력 필드 |
| 데이터 스트림에 [`_mapping`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-mapping)으로 새 필드 추가 | 기본적으로 현재 쓰기 인덱스를 포함해 기존 인덱스 모두에 적용됩니다. `write_index_only=true`면 현재 쓰기 인덱스에만 적용됩니다. | [향후 인덱스용 템플릿](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)도 따로 수정 |

이름이 비슷한 `PUT _data_stream/{name}/_mappings`는 [스트림별 매핑을 지정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-mappings)합니다. 템플릿보다 우선하지만 다음 롤오버로 만드는 인덱스부터 적용됩니다. 반면 [`_data_stream/{name}/_settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-data-stream-settings)는 허용된 설정 중 기존 인덱스에 적용할 수 있는 값은 모두에 반영하고, 나머지는 다음 롤오버 때 적용합니다.

### pipeline 크기와 개수 제한

[9.6.0에서 도입한 제한](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)도 확인하세요. [기본값 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) 결과는 [첫 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)에서 같았습니다. [제한 적용 조건](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)은 공식 문서에 근거합니다. 한도를 초과하는 부하 시험은 하지 않았습니다.

| `ingest.pipeline` 아래 설정 | 관찰한 기본값 | 검사 시점 |
| --- | --- | --- |
| `max_pipelines` | `10000` | 새로 만들 때. 이미 한도를 초과해도 기존 파이프라인은 계속 동작합니다. |
| `max_pipeline_size` | `1mb` | 생성과 수정 시. 공백을 포함한 요청 본문도 파싱 전에 검사합니다. |
| `max_total_metadata_size` | `25mb` | 전체 직렬화 크기가 늘어날 때. 이미 초과했다면 같은 크기나 더 작은 정의로 교체할 수 있습니다. |

세 값은 [동적으로 변경](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/ingest-settings)할 수 있습니다. Serverless에서는 직접 설정할 수 없으므로 상향이 필요하면 지원팀에 요청하세요.

## 적용 전에 확인하는 API

- [`_index_template/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-template)는 제안한 템플릿 구성을 확인합니다. [`_simulate_index`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template)는 인덱스 이름으로 적용될 구성을 계산합니다. 후자에는 `manage_index_templates` 클러스터 권한이 필요합니다.
- [`_ingest/pipeline/{id}/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ingest-simulate)는 지정한 파이프라인을 실행합니다. `read_pipeline` 클러스터 권한이 필요합니다. 처리기별 결과가 필요하면 `verbose=true`를 사용하세요.
- [`_ingest/_simulate`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-simulate-ingest)는 대상의 기본 파이프라인과 최종 파이프라인을 거친 결과를 매핑과 대조합니다. `index` 인덱스 권한이 필요합니다. 문서를 저장하지 않으므로 응답의 문서별 오류와 실제 쓰기 결과를 따로 확인하세요.

### 같은 주문을 롤오버 전후에 보내면

[실행 코드](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/run.py)는 `orders-test`에 첫 주문을 저장할 때 `elapsed`를 `long`으로 매핑하고 [`set` 처리기](https://www.elastic.co/docs/reference/enrich-processor/set-processor)로 숫자 `35`를 넣었습니다. 다음 인덱스의 템플릿을 `keyword`로 바꾸고 기본 파이프라인이 `35ms`를 출력하도록 수정했습니다. 그 뒤에는 롤오버만 실행해 전후를 비교했습니다.

각 단계에서 같은 합성 주문 한 건에 ID `retry`를 붙여 [생성 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)을 보냈습니다. 아래 값은 [첫 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run1.jsonl)과 [둘째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)에서 모두 같았습니다.

| 확인한 항목 | 롤오버 전 | 롤오버 후 |
| --- | --- | --- |
| 현재 쓰기 인덱스의 타입 | `long` | `keyword` |
| 파이프라인 출력 | `35ms` | `35ms` |
| 수집 시뮬레이션 | HTTP 200, 문서 파싱 오류 | HTTP 200, 문서 오류 없음 |
| 실제 쓰기 | HTTP 400, 거부 | HTTP 201, 생성 |
| 스트림에서 검색된 문서 | 첫 주문만 1건 | 첫 주문과 `retry`, 총 2건 |

두 번 모두 롤오버 전부터 템플릿 미리 보기에는 `keyword`가 나왔습니다. [검사 코드](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/check.py)는 롤오버 응답의 이전·새 인덱스 이름을 실제 저장 위치와 대조합니다. 두 실행의 단계별 저장 건수 차이는 0건이었습니다. 처리 시간의 차이는 이 기록으로 알 수 없습니다.

[결과에서 내릴 판단](#key-takeaway)

## breaking change와 그렇지 않은 변경

문자열이 항상 숫자 필드에서 거부되는 것은 아닙니다. [형 변환](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/coerce)을 허용하면 `"35"`처럼 숫자로 읽을 수 있는 값은 받아들일 수 있습니다. 이번 입력에는 단위까지 들어 있었습니다. 숫자 필드에 [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed)를 켜면 문서는 저장돼도 잘못된 필드는 색인되지 않을 수 있습니다. 주문 건수와 시간 값이 있는 건수를 함께 보세요.

### type을 바꿔야 할 때

[두 번째 실행](https://github.com/Munsik/engineering-notes/blob/0629984fd48e77c9dc16a32a9ef5a4037803969a/labs/change/write-generation/raw/run2.jsonl)의 마지막 응답을 보면 쓰기가 성공한 뒤에도 `elapsed`에 `long`과 `keyword`가 함께 남습니다. [`_field_caps`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps)로 대상 전체에서 타입을 확인하세요. 처리 시간의 평균이 필요하다면 숫자를 유지하고 단위는 표시할 때 붙이는 편이 낫습니다. 전 세대의 기존 필드 타입을 통일해야 한다면 [새 스트림을 준비](https://www.elastic.co/docs/manage-data/data-store/data-streams/modify-data-stream)하고 [`_reindex`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex)로 옮기세요. 대상이 데이터 스트림이면 `op_type: create`가 필요합니다.

재시도 전에 업무 키로 전체 범위를 조회하세요. [이전 별칭 시험](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) 두 회차에서는 두 번째 인덱스에서 거절된 ID를 세 번째에 다시 쓰자 첫 번째와 세 번째에 각각 한 건이 남았습니다. 이번 주문 시험에서는 첫 주문과 재시도에 서로 다른 ID를 썼습니다. [기존 파이프라인 시험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) 40~49행의 별칭 기록도 새 실행 횟수에 더하지 않았습니다.

### 새 필드를 추가해도 과거 값이 비어 있다면

기존 필드를 다른 방식으로도 색인하는 [다중 필드](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/multi-fields)를 추가해도 과거 문서의 새 필드가 자동으로 채워지지는 않습니다. [Hosted 9.6.0 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)에서는 이번 주문과 별개의 합성 문서가 든 인덱스 두 개에 `labels.run.raw`를 추가했습니다.

[실행 절차](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/console.py)와 [원본 응답](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-mapping.json)에서 새 필드가 검색되는 문서 수를 대상 문서 수로 나눴습니다. 두 인덱스 모두 추가 직후 **0/41**, [`_update_by_query?refresh=true`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query) 실행 뒤 **41/41**이었습니다. 충돌과 실패는 각 0건이었고 갱신 요청의 `took`은 각각 30ms와 16ms였습니다. 채운 수는 같았고 시간 차이는 14ms였습니다. 두 번의 기록으로 운영 소요 시간을 추정할 수는 없습니다. 채움률이 낮으면 갱신 범위와 실패 내역을, 모두 채워졌다면 값이 원래 의도와 맞는지 표본을 확인하세요.

## 수집 시뮬레이션에서 오류가 보인다면

[이전 9.5.5 기록](https://github.com/Munsik/engineering-notes/blob/3fe29c562495ea792b0279f8cc2e7916ede86f0a/labs/change/README.md)은 요청 13건이 HTTP 200이었다는 요약입니다. 아래 화면에는 변환된 값과 `_id` 오류가 함께 나옵니다. 응답 상태만으로 매핑 검증이 끝났다고 판단할 수 없습니다.

![시간 값이 35로 바뀌었지만 문서에 ID 오류가 표시된 과거 시뮬레이션](../../../assets/change/ingest-simulate-result.jpg)

[9.6.0의 별도 시험](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts)에서도 두 번 모두 ID가 없는 예에서 오류가 났습니다. 상위 파이프라인을 대체하면 `marker`가 `new`였고, 하위 파이프라인만 대체하면 `original`이었습니다. 두 경우 모두 실행 목록에는 상위 이름만 나왔습니다. 하위 처리기의 실행 여부가 중요하면 입력에 고유한 시험값을 넣고 출력까지 비교하세요.

## ILM policy 변경

[인덱스 수명 주기 관리(ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management)는 인덱스가 단계에 들어갈 때 그 단계의 정의를 저장합니다. [정책을 변경](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/policy-updates)하면 안전하게 반영할 수 있는 경우에만 저장된 정의를 갱신합니다. 이미 실행 중인 단계에는 `min_age` 변경이 반영되지 않습니다. [`_ilm/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle)에서 인덱스별 정책, 현재 단계와 `phase_execution`의 버전을 대조하세요.

![이전 Kibana 화면에서 hot 단계와 저장된 단계 정의 버전을 함께 확인하는 예](../../../assets/change/ilm-explain-backing-index.jpg)

데이터 스트림과 ILM은 [자체 관리형 Basic](https://www.elastic.co/subscriptions)과 [Hosted Standard](https://www.elastic.co/subscriptions/cloud)에 포함됩니다. [Serverless에서는 ILM을 지원하지 않습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover). 이 경우 데이터 스트림 수명 주기 설정을 확인하세요.

## 배포를 계속해도 될까

현재 인덱스에서 새 값이 거부된다면 배포 확대를 멈추고 변환 전후의 값과 매핑을 보관하세요. 같은 이벤트가 두 세대에서 모두 거부되면 입력 형식과 처리기 오류부터 확인하세요. 쓰기가 성공해도 이전 세대를 포함한 검색과 집계가 맞는지 확인한 뒤 배포를 재개하세요.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**Rollover 직전 문서만 실패했다면 pipeline을 되돌리기 전에 이전 mapping부터 확인하세요.**

시험 환경에서 같은 입력을 이전 세대와 새 세대에 각각 넣어 보세요. 이전 세대만 필드를 거부한다면 그 필드의 타입과 변환 결과를 대조하세요.

</aside>
