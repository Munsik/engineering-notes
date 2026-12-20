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
---

주문 코드가 숫자로 바뀌는 날, 담당자는 Git에서 인덱스 템플릿을 바꾸고 운영 Kibana에서 대시보드를 고쳤습니다. 새 인덱스가 생긴 뒤 일부 패널이 비었습니다. Git에서 이전 커밋을 다시 배포하면 오늘 만든 인덱스와 대시보드까지 어제 상태로 돌아올까요?

:::note[기준과 전제]
2026년 12월 21일에 공식 문서를 확인했습니다. [새 시험](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift)은 자체 관리형 Elasticsearch와 Kibana 9.6.0, Basic 라이선스에서 진행했습니다. [기존 명령 모음](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/change-map.console)의 Elastic Cloud Hosted 9.5.5 실행 기록은 [요약](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/README.md)만 남아 있어 당시 응답 본문과 복구 결과를 확인할 수 없습니다.
:::

[핵심 판단](#key-takeaway)

## source of truth를 정한다

먼저 변경 목록에 승인된 원본의 위치와 복구 담당자를 적습니다. 주문 사례라면 템플릿을 배포한 사람과 대시보드를 마지막으로 편집한 사람이 다를 수 있습니다. 다음 표는 두 담당자가 변경 전에 함께 채울 예시입니다.

| 변경 대상 | 보관할 원본 | 복구 후 확인할 것 |
| --- | --- | --- |
| 플랫폼 | 배포 버전과 업그레이드 전 [스냅샷](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) | 호환되는 환경에서 필요한 데이터와 기능 상태를 읽을 수 있는가 |
| 클러스터 구성 | 노드 설정 파일과 [동적 설정](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) | 실제 적용값이 의도한 값인가 |
| 데이터 정의 | [인덱스 템플릿](https://www.elastic.co/docs/manage-data/data-store/templates)과 참조하는 구성 요소 템플릿 | 변경 전후에 만든 인덱스의 [매핑](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping)이 각각 맞는가 |
| Kibana 객체 | 대상 공간과 [대시보드 및 데이터 뷰 내보내기 파일](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) | 같은 시간 범위와 필터에서 기대한 주문이 보이는가 |

Git에 원본을 두기로 했다면 템플릿은 [API 요청](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) 또는 [Terraform의 인덱스 템플릿 리소스](https://github.com/elastic/terraform-provider-elasticstack/blob/1c522ba18c0324ed3ec78fa7dc41cde911c122dd/docs/resources/elasticsearch_index_template.md) 중 한 경로로 배포하세요. 긴급하게 화면에서 바꾼 내용은 다음 배포 전에 승인된 원본에 반영하거나 취소합니다. Fleet이 설치한 자산은 먼저 [갱신 주체와 지원되는 수정 방법](../03-managed-assets/)을 확인하세요. 템플릿에서 쓰던 덮어쓰기 방법을 대시보드에도 그대로 쓸 수 있다고 가정하면 안 됩니다.

## drift 확인

승인한 정의와 운영에 적용된 정의의 차이를 drift라고 합니다. 두 가지 오판이 가능합니다. 버전 표시가 같아도 실제 정의는 달라질 수 있고, 정의를 제대로 복원해도 조회 결과의 수정 시각은 달라질 수 있습니다.

### 버전이 같은데 필드 타입이 다르다면

[템플릿의 version](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)은 외부에서 관리하는 번호입니다. Elasticsearch가 자동으로 올리지 않습니다. 시험에서는 `version`을 12로, `_meta.owner`를 `lab`으로 고정했습니다. 주문 코드에 해당하는 `code` 필드의 타입만 바꾸고 단계마다 [인덱스 하나를 만들었습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-create). 아래는 [1회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl)와 [2회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl)에 공통으로 관측한 값입니다.

| 단계 | 그때 만든 인덱스 | 생성 시 타입 | 템플릿 복원 후 해당 인덱스의 타입 |
| --- | --- | --- | --- |
| 최초 배포 | `review-start` | `keyword` | `keyword` |
| 변경 | `review-edit` | `long` | `long` |
| 원래 정의 재적용 | `review-restore` | `keyword` | `keyword` |

두 회차 모두 버전과 소유자만 조회하면 변경을 놓쳤습니다. 반대로 최초 배포와 복원 뒤의 [템플릿 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) 결과 전체를 비교하면 `modified_date_millis`만 달랐습니다. 수정 시각은 조사 기록에 남기고, 배포 판정에는 패턴과 매핑 등 관리하는 항목을 비교하세요.

`review-edit`는 두 번 다 `long`으로 남았습니다. [템플릿을 고쳐도 기존 인덱스에는 소급되지 않습니다](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template). 해당 기간의 주문까지 검색하려면 그 인덱스를 포함해 조회하고, 필요하면 [기존 데이터 이관](../04-data-definitions/)을 별도로 계획하세요.

### 운영에서 비교할 요청

아래 이름은 시험용입니다. [클러스터 설정 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings)는 기본적으로 기본값을 생략합니다. `flat_settings=true`는 표시 형태를 바꿉니다. 같은 설정이 여러 곳에 있으면 [임시 설정, 영구 설정, elasticsearch.yml, 기본값 순](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings)으로 우선합니다. 응답에서 키가 빠졌다고 그 설정이 꺼졌다고 판단하면 안 됩니다.

```console
GET _cluster/settings?flat_settings=true
GET _index_template/review
GET review-*/_mapping
```

[템플릿 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) 결과에는 이름과 정의를 감싼 `index_templates` 배열이 있습니다. 이전 버전으로 되돌릴 때는 검토한 [PUT 요청 본문](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template)을 다시 적용하세요. 조회 응답 전체를 그대로 보내지 마세요.

## 대시보드 복원을 어떻게 확인할까

[Kibana의 저장된 객체 화면](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)에서 대시보드를 내보내면 기본적으로 관련 데이터 뷰도 포함됩니다. [내보내기 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export)에서는 `includeReferencesDeep`의 기본값이 `false`입니다. 운영 자동화에서 관련 객체도 함께 옮기려면 이 값을 `true`로 지정하세요. 내보낸 NDJSON 파일의 내용을 직접 수정하지 마세요.

### 가져오기 응답이 200인데 복원에 실패한 경우

[격리 시험](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift)에서 대시보드 하나가 데이터 뷰 하나를 참조하도록 만들었습니다. 내보내기 옵션만 바꿔 각각 비어 있는 별도 공간에 가져왔습니다. [첫 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl)와 [두 번째 회차](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl) 모두 가져오기 HTTP 응답은 200이었습니다.

| 내보내기 API 옵션 | 내보낸 객체 수 | 가져온 객체 수 | 가져오기 결과 |
| --- | ---: | ---: | --- |
| `includeReferencesDeep` 생략 | 1 | 0 | `success: false`, `missing_references` |
| `includeReferencesDeep: true` | 2 | 2 | `success: true` |

옵션을 생략하면 두 번 모두 데이터 뷰가 빠져 가져오기에 실패했습니다. 참조를 포함하면 두 번 모두 객체 두 개를 가져왔습니다. 내보낸 수는 마지막 요약 행을 제외한 객체 수이고, 가져온 수는 [가져오기 API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)의 `successCount`입니다. 조건별로 두 회차의 개수 차이는 0입니다.

특히 기본 옵션으로 내보낸 파일의 `missingRefCount`는 두 번 다 0이었습니다. 이 숫자만으로 대상 공간에서 참조가 해결될지 알 수 없습니다. 가져오기 본문의 `success`와 `errors`를 확인하세요. 시험 대시보드에는 패널이 없어서 실제 주문 금액이 맞는지는 검증하지 않았습니다.

### 변경을 재개하기 전에

대상 Kibana가 [가져올 버전을 지원하는지](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) 확인하세요. 최신 버전에서 내보낸 파일을 이전 버전으로 가져올 수 없습니다. 시험 공간에서 데이터 뷰가 가리키는 인덱스와 시간 필드를 확인하고, 실제 사용자의 권한으로 같은 시간대와 필터를 적용해 주문 건수와 합계를 원본과 대조하세요.

## 되돌리기 전에 확인할 예외

| 변경 | 확인할 조건과 조치 |
| --- | --- |
| [자체 관리형 Elasticsearch 업그레이드](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch) | 노드 하나라도 새 버전을 실행했다면 이전 바이너리로 내리지 마세요. 혼합 버전은 순차 업그레이드 중에만 허용됩니다. 업그레이드 전에 별도 호환 클러스터로 [스냅샷 복원](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)을 연습하고 이후 유입된 데이터의 재처리 방법을 정합니다. |
| [자체 관리형 Kibana 마이그레이션 실패](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back) | 이전 Kibana가 현재 Elasticsearch와 호환되는지 확인합니다. 업그레이드 전 스냅샷에서 `kibana` 기능 상태를 복원해야 하며 이후 변경을 잃을 수 있습니다. |
| [Fleet 통합 패키지 업그레이드](https://www.elastic.co/docs/reference/fleet/roll-back-integration) | 직전 패키지와 관련 정책, 구성, 자산이 복원 대상입니다. 이미 처리한 주문 데이터의 복구는 별도로 확인합니다. |

[통합 롤백](https://www.elastic.co/docs/reference/fleet/roll-back-integration)은 Stack 9.3부터 정식 기능입니다. 자체 관리형 Kibana 9.6.0의 [롤백 버튼](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/public/applications/integrations/sections/epm/screens/detail/settings/rollback_button.tsx)과 [라이선스 검사](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/common/services/license.ts)는 활성 Enterprise 등급을 요구합니다. Fleet 사용 가능 여부만으로 판단하지 마세요. 기본 기한은 업그레이드 후 7일이며, 자체 관리형과 Elastic Cloud Hosted에서는 `xpack.fleet.integrationRollbackTTL`로 바꿀 수 있습니다. 모든 공간에서 해당 통합의 모든 정책에 접근할 수 있어야 합니다.

[이전 버전이 없거나 Elastic Package Registry에서 설치하지 않았다면](https://www.elastic.co/docs/reference/fleet/roll-back-integration) 버튼이 비활성화될 수 있습니다. 롤백하면 다음 수동 업그레이드까지 자동 업그레이드가 꺼집니다. 이번 Basic 시험에서는 유료 통합 롤백과 실제 버전 복구를 실행하지 않았습니다.

## 누가 바꿨는지 남긴다

자체 관리형 9.6.0의 [구독표](https://www.elastic.co/subscriptions)에서 Elasticsearch와 Kibana 감사 로깅은 Basic에 포함되지 않습니다. Enterprise와 기존 Platinum, 단종된 Gold 열에 표시됩니다. [두 제품의 감사 설정](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs)은 독립적입니다. 변경하기 전에 대상 제품과 노드에서 로그가 실제로 수집되는지 확인하세요.

[Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)에서는 `request.id`로 같은 요청의 이벤트를 묶습니다. [Kibana](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)의 `saved_object_update`는 결과가 `unknown`일 수 있습니다. 권한이 허용됐거나 저장을 시도한 기록만으로 반영을 확정하지 마세요. 요청 시각과 사용자, 대상 ID를 승인 기록과 맞춘 뒤 실제 정의를 다시 읽으세요.

## CI/CD 계정 설계

배포 자동화에는 전용 계정을 쓰고 대상별로 권한을 나눕니다. 예를 들어 [`manage_index_templates`](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)는 인덱스 템플릿 관리 전반을 허용합니다. 템플릿 하나에만 적용되는 권한으로 오해하지 마세요. 배포 목록과 승인 절차에서도 대상을 제한하세요.

[탐지 규칙 수정 API](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)에 API 키로 인증하면 그 키가 규칙에 연결됩니다. 키를 삭제하거나 사용자가 비활성화되면 규칙 실행이 멈춥니다. 이전 키와 권한이 달라도 동작이 바뀔 수 있습니다. 키를 교체할 때는 기존 키를 폐기하기 전에 새 키로 시험 규칙을 갱신하고 다음 실행에서 예상 이벤트가 탐지되는지 확인하세요.

## 정리

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**클러스터 설정만으로는 Kibana dashboard를 복구할 수 없습니다.**

Kibana에서 [저장된 객체](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)를 관련 data view와 함께 내보내세요. 시험 환경에서 다시 가져온 뒤 같은 데이터가 보일 때까지 변경을 미루세요.

</aside>

다음 단계는 [변경 순서와 중단 기준](../02-change-process/)을 정하는 일입니다.
