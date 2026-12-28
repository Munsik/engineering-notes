---
title: "Elasticsearch role과 Kibana space의 권한 경계"
description: "부서 이동 후 이전 팀의 로그를 여전히 읽을 수 있는지 확인합니다. Kibana 공간의 접근 권한과 모든 역할을 합친 문서·필드 열람 범위를 따로 대조합니다."
related:
  - access/02-dls-fls
  - access/04-api-keys
  - change/05-kibana-objects
sidebar:
  label: 01. role과 space 설계
  order: 1
tags: [access, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

인사팀 직원이 결제팀으로 옮긴 뒤 Kibana에서 예전 dashboard가 사라졌습니다. 이 직원이 같은 계정으로 인사팀 로그를 직접 검색하면 어떻게 될까요?

:::note[기준]
2026년 12월 28일에 공식 문서와 기존 시험 기록을 대조했습니다. 자체 구축과 Elastic Cloud Hosted(ECH)의 Stack 9.6 기준입니다. [역할 관리](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-role-management)와 [Kibana 공간](https://www.elastic.co/docs/deploy-manage/manage-spaces)은 정식 기능입니다. [자체 구축](https://www.elastic.co/subscriptions)은 Basic부터, [ECH](https://www.elastic.co/subscriptions/cloud)는 Standard부터 두 기능을 쓸 수 있습니다. 아래 SAML 연동과 문서·필드 수준 보안은 두 구독표 모두 Platinum과 Enterprise에 표시됩니다.

[로컬 9.6.0 Trial의 티켓 실험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)과 아래 두 실험은 각각 다른 합성 자료를 사용했습니다. 외부 인증이나 브라우저 화면은 시험하지 않았습니다.

자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다.
:::

[핵심 판단](#key-takeaway)

## 권한의 세 층

```mermaid
flowchart TB
  U["사용자"] --> R["부여된 모든 역할"]
  R --> C["클러스터 권한<br/>monitor, manage_ilm, monitor_inference ..."]
  R --> I["index 권한<br/>패턴별 읽기와 쓰기<br/>읽기 전용 계정의 DLS와 FLS"]
  R --> K["Kibana 권한<br/>space별 feature: Discover, Dashboards, Alerting ..."]
  I --> D[("데이터")]
  K --> S[("saved object<br/>dashboard, rule, data view")]
```

[클러스터 권한](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)은 상태 조회 같은 운영 작업을, index 권한은 데이터에 허용할 작업을 정합니다. Kibana 권한은 공간별로 사용할 기능을 정합니다. 한 역할에 세 가지 권한을 함께 넣을 수 있으므로 업무 역할을 그대로 두면 예전 팀의 데이터 권한까지 남을 수 있습니다.

<span id="space는-데이터-경계가-아니다"></span>

<span id="공간-접근-권한과-인덱스-읽기-권한"></span>

## 공간 접근 권한과 index 읽기 권한

[공간 설정](https://www.elastic.co/docs/deploy-manage/manage-spaces)에서 메뉴를 숨겨도 사용자의 권한은 그대로입니다. 인사팀 공간에 접근할 권한을 회수하면 그 공간의 dashboard는 열 수 없습니다. 그래도 다른 역할이 `logs-*`에 제한 없는 `read`를 주고 Elasticsearch에 직접 접속할 수 있다면 `logs-hr-*`에 있는 문서를 읽을 수 있습니다. Dev Tools 메뉴를 숨긴 뒤에도 같은 검사가 필요합니다.

[데이터 뷰 생성](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view)에는 Kibana의 Data View Management와 Elasticsearch의 `view_index_metadata`가 필요합니다. 데이터 뷰를 만들 수 없다는 사실만으로 검색 권한이 없다고 결론 내릴 수 없습니다.

## 역할을 나누는 방법

부서 4곳에 같은 업무 3가지가 있으면 조합마다 역할을 하나씩 만들 때 12개가 필요합니다. 업무와 데이터 범위를 독립적으로 부여할 수 있다면 업무 역할 3개와 데이터 역할 4개로 나눌 수 있습니다. 예를 들어 `job-analyst`는 필요한 공간의 Discover만, `data-payment-logs-read`는 결제 로그 읽기만 허용합니다. 같은 업무로 부서를 옮길 때는 공간의 범위도 새 부서에 맞는지 확인하세요.

[기본 역할](https://www.elastic.co/docs/reference/elasticsearch/roles)인 `viewer`와 `editor`는 이름이 점으로 시작하지 않는 로컬 index에 읽기 권한도 줍니다. `kibana_admin`은 모든 공간에 걸쳐 Kibana 기능을 허용합니다. 필요한 범위보다 넓다면 사용자 지정 역할로 바꾸세요.

### 통합 인증 그룹에 역할 부여하기

먼저 SAML 인증 영역에 인증 제공자의 그룹 정보가 전달되는지 확인하세요. 다음은 [역할 mapping](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles)의 예입니다. `all` 아래의 인증 영역과 그룹이 모두 일치하면 미리 만든 두 역할을 부여합니다. [역할 mapping API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-put-role-mapping)에서는 고정 목록 `roles`와 역할 이름을 계산하는 `role_templates` 중 하나만 선택합니다. 인사 이동 후에는 새로 인증한 사용자의 그룹과 실제 역할을 대조하세요.

```text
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

<span id="여러-role이-합쳐질-때"></span>

## 여러 역할의 권한이 합쳐지는 방식

[같은 index의 읽기 권한](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)을 합칠 때 문서 수준 보안(DLS)의 조건은 OR로 연결하고, 필드 수준 보안(FLS)은 허용 필드의 합집합을 사용합니다. 역할마다 정해 둔 부서와 필드의 짝은 유지되지 않습니다. 한 역할이 허용한 필드가 다른 역할로 읽는 문서에도 보일 수 있습니다. DLS와 FLS는 읽기 전용 계정에 사용하세요. 부서별로 가릴 필드가 다르면 index를 나눌 수 있는지, 두 index를 모두 읽을 수 있는 역할이 남는지도 검토하세요.

## 권한 확인

[호출자의 권한 검사](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-has-privileges)로 index 읽기 권한과 지정한 공간의 기능 권한을 따로 확인하세요. 아래 예시는 결제·인사 로그와 결제 공간의 Discover 권한을 묻습니다. 여기서 `payment`는 공간 ID입니다. 표시 이름이 바뀌어도 이 값은 그대로입니다. 요청의 애플리케이션과 기능 권한 이름은 대상 배포에서 확인하세요. 어떤 문서와 필드가 보이는지는 검색 결과와 대조해야 합니다.

```text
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

[API 키에 역할을 지정하면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) 지정한 권한과 생성 당시 소유자의 권한이 겹치는 범위만 허용됩니다. [키를 갱신하면](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key) 메타데이터만 바꾸더라도 소유자의 권한을 그 시점에 다시 반영합니다. 발급자부터 이전 부서의 문서를 읽을 수 없다면 그 키로는 직원에게 남은 권한을 놓칠 수 있습니다. 이관을 판단할 때는 새로 인증한 직원의 전체 역할과 시험 계정의 역할 구성이 일치하는지 먼저 확인하세요.

<span id="같은-인덱스에서-두-역할을-합치면"></span>



<span id="한-인덱스에-적용되는-두-역할"></span>

## 한 index에 적용되는 두 역할

2026년 12월 18일 로컬 9.6.0 Trial의 두 회차에서 부서마다 문서 두 건을 준비했습니다. 회차마다 서로 다른 역할 조합을 부여한 두 API 키로 같은 검색을 비교했습니다. 필드 수는 반환된 모든 문서의 `_source` 필드를 문서별로 세어 더한 값입니다.

| 키별 읽기 권한 | 문서 수 1회 / 2회 | 필드 수 합계 1회 / 2회 |
| --- | --- | --- |
| 부서 0의 `public`만 | 2 / 2 | 2 / 2 |
| 부서 0의 `public`과 부서 1의 `extra`를 별도 역할로 허용 | 4 / 4 | 8 / 8 |

두 역할을 합치자 부서 0의 문서에도 `extra`가 보였습니다. 문서 네 건에 `public`과 `extra`가 모두 보였으므로 필드 수 합계는 8개였습니다. 문서 수와 필드 수 모두 회차 간 차이는 0이었습니다. 부서 0에서 `extra`를 가려야 한다면 두 역할을 함께 주는 mapping부터 검토하세요.

두 키의 공간 권한 검사 결과는 같아도 한 키로는 문서 두 건, 다른 키로는 네 건을 읽을 수 있었습니다. Discover 권한 이름 두 개를 함께 부여했을 때 둘 다 지정 공간에서는 참, 기본 공간에서는 거짓이었습니다. 한 이름으로 다른 이름까지 허용되는지, 실제 메뉴가 보이는지는 확인하지 않았습니다.

[환경과 실행 코드](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [1회차](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [2회차](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

12월 20일 [별도 티켓 실험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서는 권한 조합마다 새 키를 사용했습니다. 두 회차의 결과는 같았습니다. 문서와 필드를 제한한 키로는 A 부서 티켓 두 건의 부서와 티켓 번호만 보였습니다. 같은 index에 전체 읽기까지 허용한 조건에서는 A와 B의 네 건 모두에서 연락처가 보였습니다. 과거 9.5.5 부서별 집계는 요청별 응답이 없어 비교에서 제외했습니다.

[핵심 판단](#key-takeaway)

## 판단 기준 요약

12월 19일에는 [로컬 9.6.0에서 두 시험 계정의 권한을 두 번 비교](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)했습니다. 한 계정은 두 문서 중 한 건만 읽었고, 같은 index에 제한 없는 읽기 역할도 받은 계정은 두 건을 모두 읽었습니다. 두 회차 모두 index 권한만 비교했습니다. Kibana 공간을 바꾸거나 직원이 직접 로그인한 결과는 아닙니다.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**예전 dashboard가 사라져도 이전 팀의 로그를 읽을 수 있습니다. 화면만 보고 이관을 끝내지 마세요.**

티켓 실험에서는 읽기 역할 하나를 더 주자 네 건 모두에서 연락처가 보였습니다. 시험 계정에 이동 후의 모든 역할을 부여하고, 팀별로 한 건씩 준비한 검증용 문서를 대조하세요. 새 팀의 업무에 필요한 문서와 필드는 보이고 이전 팀의 문서는 보이지 않아야 합니다. 이전 팀 문서가 보이거나 새 팀의 문서나 필드가 빠지면 이관을 보류하고 역할과 mapping을 점검하세요. 검색 결과가 불완전할 때도 확인을 마칠 때까지 기다리세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| 역할 분리 | 업무 역할에는 기능 권한을, 데이터 역할에는 index 권한을 둡니다. |
| 부서 데이터 분리 | index를 나누면 index 권한으로, 함께 쓰면 DLS로 읽을 문서를 제한합니다. |
| 공간 | dashboard와 규칙을 나눕니다. 데이터 접근은 별도로 확인합니다. |
| 사용자 연결 | SSO 그룹의 역할 mapping과 실제 부여된 역할을 대조합니다. |
| 기본 역할 | 필요한 공간이나 index보다 넓게 허용하면 사용자 지정 역할을 검토합니다. |
| DLS와 FLS | 같은 index에 더 넓은 권한을 주는 다른 역할이 있는지 확인합니다. |
