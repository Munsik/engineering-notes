---
title: "Elasticsearch role과 Kibana space의 권한 경계"
description: "Kibana space로 화면과 저장된 객체를 나누고 Elasticsearch role로 읽을 수 있는 데이터를 제한합니다. 여러 role을 받은 사용자는 권한을 합친 결과로 검증합니다."
related:
  - access/02-dls-fls
  - access/04-api-keys
  - change/05-kibana-objects
sidebar:
  label: 01. role과 space 설계
  order: 1
---

인사팀에서 부서를 옮긴 직원이 이전 팀의 로그를 계속 읽을 수 있는지 묻습니다. Kibana에서 예전 dashboard가 사라졌습니다. 같은 계정으로 index를 직접 조회하면 어떻게 될까요?

:::note[기준과 전제]
2026년 12월 20일에 확인했습니다. 자체 구축과 Elastic Cloud Hosted(ECH)의 Stack 9.6 기준입니다. [역할 관리](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-role-management)와 [Kibana 공간](https://www.elastic.co/docs/deploy-manage/manage-spaces)은 정식 기능입니다. [자체 구축](https://www.elastic.co/subscriptions)은 Basic부터, [ECH](https://www.elastic.co/subscriptions/cloud)는 Standard부터 두 기능을 쓸 수 있습니다. 아래 SAML 연동과 문서·필드 수준 보안은 두 구독표 모두 Platinum과 Enterprise에 표시됩니다.

[로컬 9.6.0 Trial 재현 기록](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)을 사용했습니다. 외부 인증과 브라우저 화면은 시험하지 않았습니다.

자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다.
:::

[핵심 판단](#key-takeaway)

## 권한의 세 층

```mermaid
flowchart TB
  U["사용자, API key"] --> R["role"]
  R --> C["cluster 권한<br/>monitor, manage_ilm, monitor_inference ..."]
  R --> I["index 권한<br/>index pattern별 read, write ...<br/>+ DLS, FLS"]
  R --> K["Kibana 권한<br/>space별 feature: Discover, Dashboards, Alerting ..."]
  I --> D[("데이터")]
  K --> S[("saved object<br/>dashboard, rule, data view")]
```

[클러스터 권한](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)은 상태 조회 같은 운영 작업을, 인덱스 권한은 데이터에 대한 작업을 정합니다. Kibana 권한은 공간별로 어떤 기능을 쓸 수 있는지 정합니다. 한 역할에 세 가지를 함께 정의할 수 있습니다.

## space는 데이터 경계가 아니다

[공간 설정](https://www.elastic.co/docs/deploy-manage/manage-spaces)에서 메뉴를 숨겨도 사용자의 권한은 그대로입니다. 인사팀 공간에 접근할 권한을 회수하면 그 공간의 대시보드는 열 수 없습니다. 그래도 다른 역할이 `logs-*`에 제한 없는 `read`를 주고 Elasticsearch에 직접 접속할 수 있다면 `logs-hr-*`에 있는 문서를 읽을 수 있습니다. Dev Tools 메뉴를 숨긴 뒤에도 같은 검사가 필요합니다.

[데이터 뷰 생성](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view)에는 Kibana의 Data View Management와 Elasticsearch의 `view_index_metadata`가 필요합니다. 데이터 뷰를 만들 수 없다는 사실만으로 검색 권한이 없다고 결론 내릴 수 없습니다.

## 역할을 나누는 방법

예를 들어 부서 4곳에서 같은 업무 3가지를 담당한다면 조합마다 역할을 만들 때 12개가 필요합니다. 업무와 데이터 범위를 독립적으로 부여할 수 있다면 업무 역할 3개와 데이터 역할 4개로 운영할 수 있습니다. 이때 `job-analyst`에는 필요한 공간의 Discover 권한만, `data-payment-logs-read`에는 결제 로그 읽기 권한만 두는 방식입니다.

[기본 역할](https://www.elastic.co/docs/reference/elasticsearch/roles)인 `viewer`와 `editor`는 이름이 점으로 시작하지 않는 인덱스에 읽기 권한도 줍니다. `kibana_admin`은 모든 공간에 걸쳐 Kibana 기능을 허용합니다. 필요한 범위보다 넓다면 사용자 지정 역할로 바꾸세요.

### 통합 인증 그룹에 역할 부여하기

다음은 [역할 매핑](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles)의 예입니다. `all` 아래의 인증 영역과 그룹이 모두 일치하면 미리 만든 두 역할을 부여합니다. [역할 매핑 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-put-role-mapping)에서는 고정 목록 `roles`와 역할 이름을 계산하는 `role_templates` 중 하나만 선택합니다. 인사 이동 후에는 새로 인증한 사용자의 그룹과 실제 역할을 대조하세요.

```json
PUT _security/role_mapping/payment-analysts
{
  "enabled": true,
  "roles": ["job-analyst", "data-payment-logs-read"],
  "rules": {
    "all": [
      { "field": { "realm.name": "corp-saml" } },
      { "field": { "groups": "elastic-payment-analyst" } }
    ]
  }
}
```

## 여러 role이 합쳐질 때

[같은 인덱스의 읽기 권한](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)에서 문서 수준 보안(DLS)의 조건은 OR로 합쳐지고 필드 수준 보안(FLS)은 허용 필드의 합집합을 취합니다. 그래서 두 역할이 서로 다른 부서를 가리켜도 한쪽에서 허용한 필드가 다른 쪽 문서까지 보일 수 있습니다. 부서마다 달리 가려야 한다면 인덱스를 분리하는 방법도 검토하세요.

## 권한 확인

[호출자의 권한 검사](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-has-privileges)와 실제 검색을 함께 하세요. 다음은 시험용 요청입니다. 운영에서는 실제 애플리케이션, 권한과 공간 이름으로 바꾸세요.

```json
GET _security/user/_privileges

POST _security/user/_has_privileges
{
  "index": [
    { "names": ["logs-payment-*", "logs-hr-*"], "privileges": ["read"] }
  ],
  "application": [
    { "application": "kibana-.kibana", "resources": ["space:payment"], "privileges": ["feature_discover_v2.read"] }
  ]
}
```

[API 키에 역할을 지정하면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) 지정한 권한과 발급자 권한의 교집합이 적용됩니다. 발급자가 이전 부서 문서를 읽지 못하면 시험에 사용한 키도 그 문서를 못 읽을 수 있습니다. 실제 이관 판단에는 이동 후 역할 구성이 같은 시험 계정으로 양쪽 부서를 확인하세요.

<span id="같은-인덱스에서-두-역할을-합치면"></span>

## 한 index에 적용되는 두 역할

로컬 9.6.0 Trial에 부서마다 문서 두 건씩 넣고 같은 검색을 두 환경에서 한 번씩 비교했습니다. 문서별로 반환된 `_source` 필드 수를 더하면 노출 범위가 얼마나 넓어졌는지 볼 수 있습니다.

| API 키에 부여한 읽기 범위 | 문서 수 1회 / 2회 | 필드 수 합계 1회 / 2회 |
| --- | --- | --- |
| 부서 0의 `public` | 2 / 2 | 2 / 2 |
| 여기에 부서 1의 `extra`를 허용하는 역할 추가 | 4 / 4 | 8 / 8 |

두 번째 조건에서 부서 0의 `extra`도 노출됐습니다. 문서 수와 필드 수 모두 회차 간 차이는 0이었습니다. 허용 범위를 초과하면 두 역할을 함께 주는 매핑부터 점검하세요. 두 Discover 권한 이름을 함께 부여한 상태에서 권한 검사는 지정한 공간에서만 참이었고 기본 공간에서는 거짓이었습니다. 한 이름으로 다른 이름까지 허용되는지, 메뉴가 실제로 보이는지는 확인하지 않았습니다.

[환경과 실행 코드](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay) · [1회차](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [2회차](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

[별도 티켓 실험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서도 A 부서의 티켓 두 건만 보이던 키에 전체 읽기를 더하자 네 건의 연락처가 모두 보였습니다. 과거 9.5.5의 부서별 집계는 요청별 응답이 없어 이 비교에서 제외했습니다.

## 판단 기준 요약

제한된 역할만 쓴 계정은 두 문서 중 하나만 읽었습니다. 같은 index에 제한 없는 읽기 역할을 더하자 두 문서가 모두 보였습니다. 이 비교는 index 권한만 시험했습니다. Kibana 공간은 바꾸지 않았습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**부서를 옮긴 직원이 예전 팀의 로그를 여전히 읽을 수 있는지 시험 계정으로 확인하세요.**

이전 부서의 dashboard가 사라져도 다른 role이 같은 index에 읽기 권한을 줄 수 있습니다. 이동 후의 모든 role을 적용하고 새 부서 문서와 이전 부서 문서를 한 건씩 조회하세요. 이전 부서 문서까지 보이면 접근 종료 처리를 보류하고 role mapping을 확인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| role 단위 | 업무 role과 데이터 role로 나눔. 업무 role에는 index 권한을 넣지 않음 |
| 부서 데이터 분리 | index를 나눌 수 있으면 index 권한, 섞여 있으면 DLS |
| space | dashboard, rule을 나누는 용도. 데이터 접근 통제로 쓰지 않음 |
| 사용자 연결 | SSO group을 role mapping으로 |
| 기본 role | 필요한 space와 index보다 범위가 넓으면 직접 정의 |
| DLS, FLS가 있는 index | 그 index에 제한 없는 role이 함께 붙지 않게 점검 |
