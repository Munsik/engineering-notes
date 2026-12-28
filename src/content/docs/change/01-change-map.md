---
title: "Elastic Stack 변경 관리 대상과 롤백 기준"
description: "플랫폼, 클러스터 구성, 데이터 정의, Kibana 객체별로 원본을 어디에 두고 어떻게 복구할지 정합니다. 되돌릴 수 없는 변경은 실행 전에 복구 경로를 검증합니다."
related:
  - change/02-change-process
  - change/05-kibana-objects
  - change/08-major-upgrade
sidebar:
  label: 01. 변경 대상과 관리 기준
  order: 1
tags: [changes, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

주문 코드가 숫자로 바뀌는 날, 담당자는 Git에서 index template을 바꾸고 운영 Kibana에서 dashboard를 고쳤습니다. 새 index가 생긴 뒤 일부 패널이 비었습니다. Git에서 이전 커밋을 다시 배포하면 오늘 만든 index와 dashboard까지 어제 상태로 돌아올까요?

:::note[기준과 전제]
2026년 12월 28일에 공식 문서와 12월 21일의 시험 기록을 대조했습니다. [격리 시험](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift)에서는 자체 관리형 Elasticsearch와 Kibana 9.6.0 Basic을 사용해 template의 필드 타입과 dashboard 참조를 비교했습니다. 보안을 끈 환경에서 가상의 주문 사례를 사용했습니다. Elastic Cloud Hosted 9.5.5의 [기존 명령 모음](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/change-map.console)에는 [응답 코드 요약](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/README.md)만 남아 있어 당시 응답 본문이나 복구 여부는 확인할 수 없습니다.
:::

[핵심 판단](#key-takeaway)

## source of truth를 정한다

이전 template을 다시 배포해도 오늘 만든 index의 mapping과 Kibana에서 직접 고친 dashboard는 그대로입니다. template 배포자와 dashboard 편집자가 변경 전에 승인된 원본의 위치, 복구 담당자, 복구를 확인할 값을 함께 기록하세요.

| 변경 대상 | 보관할 원본 | 복구 후 확인할 것 |
| --- | --- | --- |
| 플랫폼 | 배포 버전과 업그레이드 전 [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) | 호환되는 환경에서 필요한 데이터와 기능 상태를 읽을 수 있는가 |
| 클러스터 구성 | 노드 설정 파일과 [동적 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) | 실제 적용값이 의도한 값인가 |
| 데이터 정의 | [index template](https://www.elastic.co/docs/manage-data/data-store/templates)과 참조하는 구성 요소 template | 변경 전후에 만든 index의 [mapping](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)이 각각 맞는가 |
| Kibana 객체 | 대상 공간과 [dashboard 및 데이터 뷰 내보내기 파일](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) | 같은 시간 범위와 필터에서 기대한 주문이 보이는가 |

Git에 원본을 두기로 했다면 template은 [API 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) 또는 [Terraform의 index template 리소스](https://github.com/elastic/terraform-provider-elasticstack/blob/1c522ba18c0324ed3ec78fa7dc41cde911c122dd/docs/resources/elasticsearch_index_template.md) 중 한 경로로 배포하세요. 긴급하게 화면에서 바꾼 내용은 다음 배포 전에 승인된 원본에 반영하거나 취소합니다. Fleet이 설치한 자산은 먼저 [갱신 주체와 지원되는 수정 방법](../03-managed-assets/)을 확인하세요. template에서 쓰던 덮어쓰기 방법을 dashboard에도 그대로 쓸 수 있다고 가정하면 안 됩니다.

## drift 확인

승인한 정의와 운영에 적용된 정의의 차이를 drift라고 합니다. 두 가지 오판이 가능합니다. 버전 표시가 같아도 실제 정의는 달라질 수 있고, 정의를 제대로 복원해도 조회 결과의 수정 시각은 달라질 수 있습니다.

### 버전이 같은데 필드 타입이 다르다면

[template 버전](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)은 외부에서 관리합니다. Elasticsearch가 자동으로 올리지 않습니다. 시험에서는 `version`을 12로, `_meta.owner`를 `lab`으로 고정하고 `code` 필드의 타입만 바꿨습니다. 단계마다 [새 index를 만든 뒤](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-create) 그때까지 만든 index의 mapping을 모두 읽었습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl)와 [둘째 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl)에서 결과가 같았습니다.

| 단계 | 만든 index | `code` 타입, 생성 시 → 복원 후 |
| --- | --- | --- |
| 최초 배포 | `review-start` | `keyword` → `keyword` |
| 변경 | `review-edit` | `long` → `long` |
| 원래 정의 재적용 | `review-restore` | `keyword` → `keyword` |

두 회차 모두 버전과 소유자만 조회하면 변경을 놓쳤습니다. 반대로 최초 배포와 복원 뒤의 [template 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) 결과 전체를 비교하면 `modified_date_millis`만 달랐습니다. 수정 시각은 조사 기록에 남기고, 배포 판정에는 패턴과 mapping 등 관리하는 항목을 비교하세요.

두 회차 모두 `review-edit`의 타입은 `long`으로 남았습니다. [template을 고쳐도 기존 index에는 소급되지 않습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template). 변경 중에 만든 index까지 포함해 검색 조건과 필드 타입이 맞는지 확인하세요. 필요하면 [기존 데이터 이관](../04-data-definitions/)을 별도로 계획합니다. 이 시험에서는 실제 주문을 넣지 않았으므로 빈 패널의 원인까지 알 수는 없습니다.

### 운영에서 비교할 요청

아래 이름은 시험용입니다. [클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)는 기본값을 따로 요청해야 보여 줍니다. `flat_settings=true`는 표시 형식만 바꿉니다. 키가 빠져 있어도 그 기능이 꺼졌다고 볼 수 없습니다. 같은 설정은 [임시 설정, 영구 설정, `elasticsearch.yml`, 기본값 순](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings)으로 우선합니다. 임시 설정은 클러스터가 불안정할 때 사라질 수 있으므로 동적 변경에는 영구 설정을 권장합니다.

```console
GET _cluster/settings?flat_settings=true
GET _index_template/review
GET review-*/_mapping
```

[template 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) 결과에는 이름과 정의를 감싼 `index_templates` 배열이 있습니다. 이전 버전으로 되돌릴 때는 검토한 [PUT 요청 본문](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)을 다시 적용하세요. 조회 응답 전체를 그대로 보내지 마세요.

<span id="대시보드-복원을-어떻게-확인할까"></span>

## dashboard 복원을 어떻게 확인할까

[Kibana의 저장된 객체 화면](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)에서 dashboard를 내보내면 기본적으로 관련 데이터 뷰도 포함됩니다. [내보내기 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export)에서는 `includeReferencesDeep`의 기본값이 `false`입니다. 운영 자동화에서 관련 객체도 함께 옮기려면 이 값을 `true`로 지정하세요. 내보낸 NDJSON 파일의 내용을 직접 수정하지 마세요.

### 가져오기 응답이 200인데 복원에 실패한 경우

[격리 시험](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift)에서는 패널이 없는 dashboard `review-board`가 데이터 뷰 `review-view` 하나를 참조했습니다. 같은 dashboard의 내보내기 옵션만 바꿔 각 파일을 별도의 빈 공간에 가져왔습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl)와 [둘째 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl)마다 Elasticsearch와 Kibana를 새로 띄우고 앞의 template 시험을 포함해 요청과 응답 25쌍을 기록했습니다. 네 번의 가져오기 응답은 모두 HTTP 200이었습니다.

| 내보내기 API 옵션 | 내보낸 수 → 가져온 수 | 가져오기 응답 본문 |
| --- | --- | --- |
| `includeReferencesDeep` 생략 | 1개 → 0개 | `success: false`, `missing_references` |
| `includeReferencesDeep: true` | 2개 → 2개 | `success: true` |

각 회차에서 내보낸 객체와 가져오기에 보낸 파일 내용을 대조했습니다. 내보낸 수는 마지막 요약 행을 뺀 객체 수이고, 가져온 수는 [가져오기 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)의 `successCount`입니다. 표는 저장된 응답을 대조한 결과입니다. 옵션별로 두 회차의 개수 차이는 0개였습니다.

두 옵션 모두 내보내기 요약의 `missingRefCount`는 0이었습니다. 그런데 기본 옵션으로 내보낸 파일을 가져오면 `errors`에 `review-view`가 빠졌다고 나왔습니다. 참조를 포함하면 두 객체 모두 들어갔습니다. 대상 공간에 같은 참조가 이미 있는 경우는 시험하지 않았습니다. 가져오기 응답에서 `success`가 false이거나 `errors`에 오류가 있으면 배포를 멈추세요. 성공했다면 실제 사용자에게 보이는 데이터까지 확인하세요.

[핵심 판단](#key-takeaway)

### 변경을 재개하기 전에

먼저 [가져올 버전이 호환되는지](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) 확인하세요. 같은 버전, 같은 메이저의 더 새 마이너 버전 또는 다음 메이저 버전으로 가져올 수 있습니다. 이전 버전으로 가져올 수는 없습니다.

시험 공간에서 데이터 뷰의 대상 index와 시간 필드를 확인하세요. 실제 사용자 권한으로 dashboard와 패널의 시간 범위, 필터를 원본과 맞춘 뒤 주문 건수와 합계를 대조하세요. dashboard가 열려도 예상한 주문이 보이지 않으면 변경을 미루세요. 패널 표시와 권한 복구는 위 가져오기 시험에서 검증하지 않았습니다.

## 되돌리기 전에 확인할 예외

| 변경 | 확인할 조건과 조치 |
| --- | --- |
| [자체 관리형 Elasticsearch 업그레이드](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch) | 노드 하나라도 새 버전을 실행했다면 이전 바이너리로 내리지 마세요. 혼합 버전은 rolling upgrade 중에만 허용됩니다. 업그레이드 전에 별도 호환 클러스터로 [스냅샷 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)을 연습하고 이후 유입된 데이터의 재처리 방법을 정합니다. |
| [자체 관리형 Kibana 마이그레이션 실패](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back) | 이전 Kibana가 현재 Elasticsearch와 호환되는지 확인합니다. 업그레이드 전 스냅샷에서 `kibana` 기능 상태를 복원해야 하며 이후 변경을 잃을 수 있습니다. |
| [Fleet 통합 패키지 업그레이드](https://www.elastic.co/docs/reference/fleet/roll-back-integration) | 직전 패키지와 관련 정책, 구성, 자산이 복원 대상입니다. 이미 처리한 주문 데이터의 복구는 별도로 확인합니다. |

[통합 롤백](https://www.elastic.co/docs/reference/fleet/roll-back-integration)을 계획할 때는 사용 중인 버전과 구독을 함께 확인하세요. 통합 롤백은 Stack 9.3부터 정식 지원됩니다. 자체 관리형 Kibana 9.6.0의 [롤백 버튼](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/public/applications/integrations/sections/epm/screens/detail/settings/rollback_button.tsx)과 [라이선스 검사](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/common/services/license.ts)에서 활성 Enterprise 등급을 확인합니다. Fleet에 접근할 수 있어도 모든 공간에서 해당 통합의 모든 정책에 접근할 수 있는지 따로 확인하세요.

기본 기한은 업그레이드 후 7일입니다. 자체 관리형과 Elastic Cloud Hosted에서는 `xpack.fleet.integrationRollbackTTL`로 기한을 바꿀 수 있습니다.

[이전 버전이 없거나 Elastic Package Registry에서 설치하지 않았다면](https://www.elastic.co/docs/reference/fleet/roll-back-integration) 버튼이 비활성화될 수 있습니다. 롤백하면 다음 수동 업그레이드까지 자동 업그레이드가 꺼집니다. 이번 Basic 시험에서는 유료 통합 롤백과 실제 버전 복구를 실행하지 않았습니다.

## 누가 바꿨는지 남긴다

자체 관리형 9.6.0의 [구독표](https://www.elastic.co/subscriptions)에서 Elasticsearch와 Kibana 감사 로깅은 Basic에 포함되지 않습니다. Enterprise와 기존 Platinum, 단종된 Gold 열에 표시됩니다. [두 제품의 감사 설정](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs)은 독립적입니다. 변경하기 전에 대상 제품과 노드에서 로그가 실제로 수집되는지 확인하세요.

[Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)에서는 `request.id`로 같은 요청의 이벤트를 묶습니다. [Kibana](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)의 `saved_object_update`는 결과가 `unknown`일 수 있습니다. 권한이 허용됐거나 저장을 시도한 기록만으로 반영을 확정하지 마세요. 요청 시각과 사용자, 대상 ID를 승인 기록과 맞춘 뒤 실제 정의를 다시 읽으세요.

## CI/CD 계정 설계

배포 자동화에는 전용 계정을 쓰고 대상별로 권한을 나눕니다. 예를 들어 [`manage_index_templates`](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)는 index template 관리 전반을 허용합니다. template 하나에만 적용되는 권한으로 오해하지 마세요. 배포 목록과 승인 절차에서도 대상을 제한하세요.

[탐지 규칙 수정 API](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)에 API 키로 인증하면 그 키가 규칙에 연결됩니다. 키를 삭제하거나 사용자가 비활성화되면 규칙 실행이 멈춥니다. 이전 키와 권한이 달라도 동작이 바뀔 수 있습니다. 먼저 새 키로 시험 규칙을 갱신하고 다음 실행에서 예상 이벤트가 탐지되는지 확인하세요. 그런 다음 기존 키를 쓰는 운영 규칙을 모두 새 키로 전환하세요. 규칙별로 다음 실행 결과를 확인한 뒤에 기존 키를 폐기하세요.

## 정리

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**dashboard가 열려도 예상한 주문이 보이지 않으면 변경을 미루세요.**

template을 되돌려도 기존 index의 mapping은 그대로입니다. 변경 전후에 만든 index의 필드 타입을 확인하세요. 클러스터 설정만으로는 dashboard를 복구할 수 없습니다.

Kibana의 [저장된 객체](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)에서 dashboard와 데이터 뷰를 함께 내보내 시험 공간에 가져오세요. 참조 오류가 있으면 누락된 데이터 뷰부터 확인하세요. 가져오기가 성공해도 실제 사용자 권한으로 시간 범위와 필터를 원본과 맞추세요. 주문 건수와 합계가 모두 원본과 일치하는지 확인한 뒤에만 변경을 재개하세요.

</aside>

다음 단계는 [변경 순서와 중단 기준](../02-change-process/)을 정하는 일입니다.
