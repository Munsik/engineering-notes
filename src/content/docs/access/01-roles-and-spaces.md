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
- 여러 role이 합쳐질 때의 동작과 Discover 권한 이름은 Elastic Cloud Hosted 9.5.5에서 API key의 role descriptor로 확인했습니다. 실측 코드는 [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access)에 있습니다.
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
| cluster 권한 | cluster 단위 API | `monitor`(상태 조회), `manage_ilm`, `monitor_inference`(semantic 검색) |
| index 권한 | 어느 index의 문서를 읽고 쓰는지, 그 안에서 어느 문서와 field인지 | `logs-payment-*`에 `read`, DLS로 `org.id`가 자기 부서인 문서만 |
| Kibana 권한 | 어느 space에서 어느 기능을 쓰는지 | `payment` space에서 Discover와 Dashboards는 read, Alerting은 none |

Kibana 권한은 Elasticsearch role 안에 application 권한(`kibana-.kibana`)으로 들어갑니다. 같은 role 하나에 세 층이 모두 담깁니다.

## space는 데이터 경계가 아니다

Kibana space는 dashboard, data view, rule 같은 saved object를 나눕니다. 데이터를 나누지는 않습니다.
`payment` space에만 권한이 있는 사용자라도, 그 사용자의 role에 `logs-*` index `read`가 있으면 data view를 직접 만들거나 Dev Tools, API로 모든 로그를 읽을 수 있습니다. space에 data view를 하나만 두는 것은 화면을 정리하는 일이지 접근 통제가 아닙니다.

| 막고 싶은 것 | 쓰는 것 |
| --- | --- |
| 다른 부서의 dashboard, rule을 보거나 고치지 못하게 | space와 space별 Kibana 권한 |
| 다른 부서의 데이터를 읽지 못하게 | index 권한(index를 나눌 수 있을 때), DLS(한 index에 섞여 있을 때) |
| 특정 field(주민번호, 급여)를 보지 못하게 | FLS |
| Dev Tools로 우회하지 못하게 | Kibana의 Dev Tools feature를 none으로. 단 index 권한이 있으면 API로는 여전히 읽을 수 있으므로, 결국 index 권한이 기준 |

## role을 나누는 방법

### 업무 role과 데이터 role을 분리한다

role 하나에 업무와 데이터 경계를 함께 넣으면 "부서 수 × 업무 수"만큼 role이 생깁니다. 둘을 나누고 사용자에게 둘을 함께 주면 "부서 수 + 업무 수"로 줄어듭니다.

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

`superuser`, `kibana_admin` 같은 기본 role은 운영자 몇 명에게만 주고, 일반 사용자에게는 `viewer`, `editor` 같은 기본 role 대신 직접 만든 role을 줍니다. 기본 role은 모든 index를 대상으로 하는 경우가 많아 데이터 경계를 지키지 못합니다.

### SSO group을 role로 연결한다

SAML, OIDC, LDAP를 쓰면 사람에게 role을 직접 주지 않고 group을 role mapping으로 연결합니다. 입사, 퇴사, 부서 이동이 인사 시스템의 group 변경만으로 반영됩니다.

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

lab에서 200만 건 index(`lab-acl`)에 대해 role descriptor 두 개를 가진 API key로 확인했습니다.

| 조합 | 보인 문서 | 보인 field |
| --- | --- | --- |
| DLS(`dept: d3`) + FLS(`salary`, `ssn_masked` 제외) 하나만 | 100,101 | 두 field 없음 |
| 위 role + `lab-*` `read`(제한 없음) | 2,000,000 | 두 field 모두 보임 |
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

Kibana 9.x에서 Discover의 feature ID는 `discover_v2`입니다. 9.x 화면에서 만든 role에는 `feature_discover_v2.*` 권한이 저장되므로, 점검할 때도 같은 이름을 씁니다. ECH 9.5.5에서 확인한 결과는 이렇습니다.

| role에 저장된 권한 | `feature_discover_v2.read` 확인 | `feature_discover.read` 확인 | Discover 메뉴 |
| --- | --- | --- | --- |
| `feature_discover_v2.read`(9.5 Kibana role API로 생성) | `true` | `false` | 보임 |
| `feature_discover.read`(옛 이름으로 직접 생성) | `true` | `true` | 보임 |

새 role을 옛 이름으로 확인하면 `false`가 나옵니다. Discover를 쓸 수 있는데도 권한이 없다고 잘못 판단하게 됩니다. 새 이름으로 확인하면 옛 role과 새 role 모두 `true`이므로, 점검 스크립트는 새 이름으로 씁니다. 다른 feature도 `GET _security/privilege/kibana-.kibana`로 지금 쓰는 이름을 먼저 확인합니다. 9.5.5에서는 `feature_discover.*`와 `feature_discover_v2.*`가 둘 다 등록돼 있었습니다.

`_has_privileges`는 호출한 사람의 권한을 답합니다. 다른 사용자로 확인하려면 그 사용자로 로그인하거나, 같은 role descriptor로 짧은 만료의 API key를 만들어 호출합니다. 이 글과 [02](../02-dls-fls/)의 실측도 그렇게 했습니다.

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

**사용자와 같은 권한을 부여한 테스트 계정으로 부서별 접근 범위를 확인하세요.**

Space에서 dashboard를 숨겨도 다른 role로 같은 index를 읽을 수 있습니다. 권한 담당자는 허용한 문서와 제외한 문서를 각각 조회하고, 둘 다 보이면 role mapping을 다시 검토하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| role 단위 | 업무 role과 데이터 role로 나눔. 업무 role에는 index 권한을 넣지 않음 |
| 부서 데이터 분리 | index를 나눌 수 있으면 index 권한, 섞여 있으면 DLS |
| space | dashboard, rule을 나누는 용도. 데이터 접근 통제로 쓰지 않음 |
| 사용자 연결 | SSO group을 role mapping으로 |
| 기본 role | 운영자에게만. 일반 사용자는 직접 만든 role |
| DLS, FLS가 있는 index | 그 index에 제한 없는 role이 함께 붙지 않게 점검 |
