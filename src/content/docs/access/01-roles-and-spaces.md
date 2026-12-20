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

:::note[기준]
- Elasticsearch, Kibana 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- Elastic Cloud Hosted 9.5.5에서 API key의 권한을 조합해 [부서별 건수와 평균 급여](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json)를 확인했습니다.
- 로컬 Elasticsearch 9.6.0 환경에서 여러 역할을 합쳤을 때 문서와 필드가 보이는 범위도 두 차례 확인했습니다.

기본 역할 관리와 Kibana Spaces는 Basic에서도 쓸 수 있습니다. SAML로 그룹을 연결하는 구성이라면 Platinum 또는 Enterprise의 SSO 항목도 확인하세요. ([자체 구축](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), 2026-12-19)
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

| 층 | 막는 것 | 예 |
| --- | --- | --- |
| cluster 권한 | cluster 단위 API | [cluster 권한 목록](https://www.elastic.co/docs/reference/elasticsearch/security-privileges)의 `monitor`(상태 조회), `manage_ilm`, `monitor_inference`(추론 관련 읽기 작업) |
| index 권한 | 어느 index의 문서를 읽고 쓰는지, 그 안에서 어느 문서와 field인지 | `logs-payment-*`에 `read`, DLS로 `org.id`가 자기 부서인 문서만 |
| Kibana 권한 | 어느 space에서 어느 기능을 쓰는지 | `payment` space에서 Discover와 Dashboards는 read, Alerting은 none |

Kibana 권한은 Elasticsearch role 안에 application 권한(`kibana-.kibana`)으로 들어갑니다. 같은 role 하나에 세 층이 모두 담깁니다.

## space는 데이터 경계가 아니다

Kibana space는 dashboard, data view, rule 같은 saved object를 나눕니다. 데이터를 나누지는 않습니다.
`payment` space만 보이는 직원도 `logs-*`에 제한 없는 `read` 권한이 있고 Elasticsearch API에 접근할 수 있으면 다른 부서의 로그까지 읽을 수 있습니다. [Data view 만들기](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view)에는 Kibana의 Data View Management와 Elasticsearch의 `view_index_metadata` 권한이 따로 필요합니다.

| 막고 싶은 것 | 쓰는 것 |
| --- | --- |
| 다른 부서의 dashboard, rule을 보거나 고치지 못하게 | space와 space별 Kibana 권한 |
| 다른 부서의 데이터를 읽지 못하게 | index 권한(index를 나눌 수 있을 때), DLS(한 index에 섞여 있을 때) |
| 특정 field(주민번호, 급여)를 보지 못하게 | FLS |
| Dev Tools로 우회하지 못하게 | Kibana의 Dev Tools feature를 none으로. 단 index 권한이 있으면 API로는 여전히 읽을 수 있으므로, 결국 index 권한이 기준 |

## role을 나누는 방법

### 업무 role과 데이터 role을 분리한다

모든 부서에 같은 업무가 있다면, 조합마다 role을 만들 때 필요한 수는 부서 수 × 업무 수입니다. 예를 들어 4개 부서가 각각 같은 업무 3가지를 맡는다면 12개입니다. 업무와 데이터 권한을 독립적으로 조합할 수 있으면 4 + 3 = 7개로 줄어듭니다.

| 종류 | 담는 것 | 예 |
| --- | --- | --- |
| 업무 role | cluster 권한, Kibana feature 권한 | `job-analyst`(Discover, Dashboards read), `job-operator`(Alerting, Cases all), `job-admin` |
| 데이터 role | index 권한, DLS, FLS | `data-payment-logs`, `data-hr-restricted` |

다만 이렇게 나누면 아래 "여러 role이 합쳐질 때"의 함정에 바로 닿습니다. 데이터 role에 DLS나 FLS가 있으면, 같은 index에 대한 다른 role이 그 제한을 풀 수 있습니다. 업무 role에는 index 권한을 넣지 않는 것이 원칙입니다.

### 이름 규칙

role 이름만 보고 무엇을 하는지 알 수 있게 짓습니다. 감사 대응에서 role 목록 자체가 문서 역할을 합니다.

```text
job-<업무>                 job-analyst, job-operator
data-<데이터>-<범위>       data-payment-logs-read, data-hr-restricted-read
svc-<서비스>               svc-fleet-output, svc-report-batch
```

[기본 role](https://www.elastic.co/docs/reference/elasticsearch/roles)마다 범위가 다릅니다. `kibana_admin`은 모든 space의 Kibana 기능을 허용합니다. `viewer`와 `editor`는 이름이 점으로 시작하지 않는 index에 읽기 권한도 줍니다. 부서별로 접근을 분리한다면 필요한 space와 index만 허용하는 role을 만드세요.

### SSO group을 role로 연결한다

SAML, OIDC, LDAP를 쓴다면 [그룹을 role에 연결](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles)할 수 있습니다. 인사 이동 후에는 새로 인증한 사용자의 그룹 정보와 실제로 부여된 role을 대조하세요.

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

ECH에서는 SAML, OIDC realm을 deployment 설정에서 추가하고, role mapping은 위 API나 Kibana의 Role Mappings 화면에서 만듭니다.

## 여러 role이 합쳐질 때

사용자에게 role이 여러 개면 권한은 합집합입니다. 같은 index에 대해 DLS는 OR로, FLS는 field 합집합으로 합쳐집니다([Multiple roles with DLS and FLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)). 한 role이라도 제한이 없으면 제한이 사라집니다.

[ECH 9.5.5의 200만 건](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json)에 role descriptor 두 개를 조합한 API key로 요청했습니다. d3의 100,101건은 별도 DLS 단독 측정값입니다. 급여까지 가린 단독 조합의 원본은 없어 아래 표에서 제외했습니다.

| 조합 | 보인 문서 | 보인 field |
| --- | --- | --- |
| d3만 허용하고 급여를 가린 role + `lab-*` `read`(제한 없음) | 2,000,000 | 두 field 모두 보임 |
| `dept: d3`(FLS 없음) + `dept: d4`(FLS `salary` 제외) | 200,390 | d4 문서의 `salary`도 보임 |

세 번째가 놓치기 쉽습니다. FLS는 문서마다가 아니라 index마다 합쳐지므로, d3 role의 "모든 field"가 d4 문서에도 적용됐습니다. d3, d4 평균 `salary`가 각각 6,496, 6,497로 나왔습니다.
같은 index에 DLS와 FLS를 문서마다 다르게 걸어야 한다면 index를 나누는 쪽을 먼저 검토합니다. 공식 문서도 같은 권고를 합니다.

## 권한 확인

설계한 role이 의도대로인지는 사용자 관점에서 확인합니다.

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

위 예제의 `feature_discover_v2.read`는 시험에 쓴 이름입니다. 점검할 환경의 role에 저장된 application, resource와 권한 이름을 확인하세요. 기존 ECH 9.5.5 기록에는 이름별 응답 원본과 메뉴 화면이 없습니다. 아래 9.6.0 시험은 두 이름을 함께 부여했으므로 한 이름이 다른 이름까지 허용하는지는 알 수 없습니다.

`_has_privileges`는 호출한 계정의 권한을 확인합니다. 부서 이동을 검증할 때는 실제 사용자와 권한 구성이 같은 시험 계정을 쓰세요. 이 글과 [02](../02-dls-fls/)의 실험에서는 API key로 조회했습니다. [API key 생성 시](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) role descriptor를 지정하면 발급자의 권한과 지정한 권한이 겹치는 범위만 유효합니다. 발급자가 읽을 수 없는 문서는 시험에서도 빠질 수 있습니다.

정기 점검으로는 분기에 한 번 아래를 봅니다.

- role 목록과 각 role의 index pattern. `*`나 너무 넓은 pattern이 있는 role
- 사람에게 직접 준 role(role mapping 밖). 예외로 둔 이유가 기록돼 있는지
- `superuser`를 가진 계정 수
- 같은 index에 DLS가 있는 role과 없는 role을 함께 가진 사용자

<span id="같은-인덱스에서-두-역할을-합치면"></span>

## 한 index에 적용되는 두 역할

로컬 9.6.0 Trial에서 부서별 문서 두 건씩을 만들었습니다. API 키에 부서 0의 `public`만 허용하면 두 회차 모두 문서 2건에서 한 필드씩 보였습니다. 부서 1의 `extra`만 허용하는 역할까지 더하면 **4건 모두에서 두 필드**가 보였습니다. 부서 0에서도 `extra`를 읽을 수 있었습니다.

조회한 문서와 필드 조합은 2개에서 8개로 늘었습니다. 허용 범위를 넘으면 같은 주체에 두 권한을 합치지 말고 분리한 뒤 다시 조회하세요. `_has_privileges`에서 두 Discover 권한은 지정 space에서만 참이고 default에서는 거짓이었습니다. 화면 접근과 데이터 접근은 따로 검증해야 합니다. 여기서는 브라우저 로그인까지 시험하지 않았습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access2.json)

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
