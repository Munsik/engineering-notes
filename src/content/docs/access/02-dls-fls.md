---
title: "Elasticsearch DLS·FLS로 문서와 필드 접근 제한하기"
description: "DLS는 읽을 수 있는 문서를, FLS는 읽을 수 있는 필드를 정합니다. 같은 index에 적용되는 읽기 권한을 모두 합친 뒤 허용된 문서와 실제로 보이는 필드를 대조합니다."
related:
  - access/01-roles-and-spaces
  - access/05-security-review
  - search/07-context-assembly
sidebar:
  label: 02. DLS와 FLS
  order: 2
tags: [access, protection]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

두 부서가 index를 공유합니다. 다른 부서의 문서는 숨기고, 자기 부서 문서에서도 급여는 숨겨야 합니다. 문서 수준 보안(DLS)과 필드 수준 보안(FLS)을 함께 적용할 때 조회 결과와 응답 시간은 어떻게 달라질까요?

:::note[기준]
2026년 12월 28일에 공식 문서와 기존 시험 기록을 대조했습니다. Stack 9.6의 [DLS와 FLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)는 정식 기능입니다. [자체 관리형](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표 모두 Platinum과 Enterprise에 표시됩니다. 아래 성능 표는 [로컬 9.6.0 Trial의 요청별 결과](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access)를 집계했습니다.

자체 관리형 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다.
:::

[핵심 판단](#key-takeaway)

## 설정

결제 부서의 읽기 전용 역할 예시입니다. `org.id`는 `keyword` 필드로 가정합니다. `query`에서 허용할 부서를 정하고 `field_security`에서 급여와 식별 번호, 그 하위 필드를 제외합니다.

```json
POST _security/role/data-payment-logs-read
{
  "indices": [
    {
      "names": ["logs-app-*"],
      "privileges": ["read", "view_index_metadata"],
      "query": { "term": { "org.id": "payment" } },
      "field_security": {
        "grant": ["*"],
        "except": ["user.ssn", "user.ssn.*", "user.salary", "user.salary.*"]
      }
    }
  ]
}
```

이 예시의 `grant`는 `*`입니다. 나중에 추가한 필드가 제외 패턴에 맞지 않으면 그 필드도 보일 수 있습니다. 허용할 필드가 정해져 있다면 그 이름만 지정하세요. 최종 확인은 이 역할을 쓰는 사람의 다른 읽기 권한까지 합친 상태에서 합니다.

[지원 범위](https://www.elastic.co/docs/deploy-manage/security/limitations)를 먼저 확인하세요. 문서나 필드를 제한한 계정은 읽기 전용으로 설계합니다. update와 bulk의 update 작업은 지원하지 않습니다. `has_child`와 `has_parent`는 역할의 DLS 조건으로 사용할 수 없습니다. 검색 요청에 넣는 경우와 구분하세요.

## 성능

측정에는 설정 예시의 `logs-app-*`와 별개인 `sample` index를 썼습니다. primary shard 하나에 replica 없이 합성 문서 20,000건을 넣었습니다. 0부터 19,999까지 문서 번호를 20으로 나눈 나머지가 부서 번호입니다. 급여는 문서 번호를 7,000으로 나눈 나머지에 3,000을 더한 값입니다.

`all`은 전체 읽기, `department`는 3번 부서만 읽기, `masked`는 급여 필드만 숨기는 조건입니다. `both`는 두 제한을 함께 적용합니다. `both_plus_read`는 같은 index의 제한 없는 읽기 권한을 하나 더 부여합니다. 각 조건은 API 키의 역할 정의로 구성했습니다.

회차마다 새 노드에서 다섯 조건을 각각 13회씩 검색했습니다. 둘째 회차는 조건 순서를 뒤집었습니다. 각 조건을 시작할 때 query 캐시와 요청 캐시를 비우도록 요청했습니다. 캐시 삭제 응답은 보관하지 않았습니다. 모든 검색 요청에서 요청 캐시를 껐습니다. 총 130개 응답에서 일치한 문서의 정확한 수와 급여 평균, 표본 문서 한 건의 필드를 확인했습니다. 표의 일치 건수와 평균은 두 회차에서 같았습니다.

[검색 응답의 `took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)은 서버가 보고한 처리 시간입니다. 클라이언트가 응답을 받기까지의 전체 시간은 측정하지 않았습니다.

| 권한 조합 | 일치한 문서 수 | 급여 평균 |
| --- | ---: | ---: |
| `all` | 20,000 | 6,349.5 |
| `department` | 1,000 | 6,343 |
| `masked` | 20,000 | `null` |
| `both` | 1,000 | `null` |
| `both_plus_read` | 20,000 | 6,349.5 |

3번 부서 1,000건만 검색된 두 조건을 비교하세요. `department`에서는 급여 평균이 6,343이고 `both`에서는 `null`입니다. 급여를 숨긴 경우의 `null`을 0으로 처리하면 안 됩니다. 검색 결과를 `_doc` 순으로 정렬해 한 건씩 받았습니다. 같은 회차와 조건에서 받은 13개 응답은 모두 같은 문서 ID를 가리켰습니다. 이 표로 2만 건 전체의 필드 노출 여부를 판단할 수는 없습니다.

아래 시간은 밀리초 단위입니다. 각 칸에 첫 요청, 이후 12회의 중앙값, 그 12회의 범위를 차례로 적었습니다. 중앙값은 12개 값을 정렬해 6번째와 7번째 값의 평균으로 계산했습니다.

| 권한 조합 | 1회차, 첫 요청 / 중앙값 / 범위 | 2회차, 첫 요청 / 중앙값 / 범위 |
| --- | --- | --- |
| `all` | 43 / 2 / 1–8 | 2 / 1 / 1–2 |
| `department` | 15 / 2 / 1–6 | 9 / 1 / 1–7 |
| `masked` | 5 / 1 / 1–3 | 2 / 2 / 1–9 |
| `both` | 4 / 2 / 1–5 | 13 / 2 / 1–2 |
| `both_plus_read` | 1 / 1 / 1–3 | 38 / 2 / 1–5 |

첫 요청이 가장 느린 조건은 첫 회차의 `all`에서 둘째 회차의 `both_plus_read`로 바뀌었습니다. 두 조건 모두 그 회차에서 맨 먼저 실행했습니다. 같은 조건의 반복 중앙값은 회차 간 차이가 0~1ms였습니다. 이 두 회차로 실행 순서나 보안 설정 하나가 지연을 얼마나 늘렸는지는 알 수 없습니다. 실제 업무에서 필요한 문서와 필드, 집계 결과가 같은지 먼저 확인한 뒤 첫 요청과 반복 구간을 따로 비교하세요.

[기존 9.5.5 수집기](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59)는 [요약 파일](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json)의 `median`에 일곱 번째 값만 남겼습니다. 여섯 번째 값과 개별 응답을 복원할 수 없어 비교에서 제외했습니다.

## 새는 정보

[보안 제약](https://www.elastic.co/docs/deploy-manage/security/limitations)에 따르면 DLS는 점수 계산에 쓰는 index 전체의 통계를 바꾸지 않습니다. 집계에서도 접근할 수 없는 문서에 관한 정보가 드러날 수 있습니다. 다른 부서의 데이터 규모나 필드 이름까지 민감하다면 index를 분리하는 방안을 검토하고 각각의 읽기 권한도 확인하세요. 앞의 급여 평균 시험으로 이런 정보까지 차단됐다고 판단할 수 없습니다.

## 여러 role이 합쳐질 때

같은 index에 여러 역할이 읽기 권한을 주면 [문서 조건은 OR로 합치고 허용하는 필드는 합집합으로 계산합니다](../01-roles-and-spaces/#여러-role이-합쳐질-때). 제한이 없는 역할 하나로 다른 역할의 제한이 풀릴 수 있습니다.

[별도 시험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서는 합성 티켓 네 건으로 두 회차 모두 반환된 모든 문서의 필드를 확인했습니다. A 부서만 허용하면 ID 0과 2가 보였고 급여 평균은 4,000이었습니다. 급여와 연락처까지 숨기면 같은 두 건에서 부서와 티켓 번호만 보이고 급여 평균은 `null`이었습니다. 여기에 전체 읽기를 추가하자 두 부서 네 건의 급여와 연락처가 모두 보였고 평균은 4,500이었습니다.

## 운영에서 같이 볼 것

- 부서가 누락된 문서로도 위 조건을 확인하세요. 특정 부서만 제외하는 설계와 허용할 부서를 지정하는 설계는 누락값을 다르게 처리할 수 있습니다.
- [요청 캐시](https://www.elastic.co/docs/deploy-manage/security/limitations)는 DLS 조건에 저장 스크립트 template을 쓰거나 로컬과 원격 index를 섞어 검색할 때 비활성화됩니다. 별개인 [노드 query 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)에는 `term` query가 캐시되지 않습니다. 위 측정에서 각 캐시의 효과를 분리하지 않았습니다.
- 검색 도구를 호출하는 애플리케이션이라면 실제 조회에 사용한 자격 증명으로 같은 검사를 반복하세요. [검색 결과를 답변에 넣기 전 권한 확인](../../search/07-context-assembly/#권한)도 참고하세요.

## 판단 기준 요약

[또 다른 로컬 9.6.0 시험](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)에서는 각각 `team`과 `private`이 있는 문서 두 건을 썼습니다. 두 회차 모두 제한된 역할로는 A팀 문서의 `team`만 보였고, 같은 index에 전체 읽기 권한을 더하자 두 팀 문서에서 두 필드가 모두 보였습니다. 이 비교에서는 응답 시간을 평가하지 않았습니다.

[핵심 판단](#key-takeaway)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**자기 부서의 급여도 비공개라면 금액이 보이는 순간 접근 승인을 보류하세요.**

다른 부서 문서가 보이지 않아도 자기 부서의 급여는 노출될 수 있습니다. 실제 조회 계정에 적용되는 읽기 권한을 모두 확인하세요. 과도한 권한을 조정한 뒤 허용한 문서가 빠짐없이 보이는지, 다른 문서는 숨겨지는지 확인하세요. 검색 결과와 집계 양쪽에서 급여가 가려져야 합니다.

</aside>

| 결정 | 기준 |
| --- | --- |
| index 분리와 DLS | 부서별로 공개할 필드가 다르거나 규모까지 민감하면 index 분리를 검토합니다. |
| 문서 조건 | `keyword` 필드에 `term`이나 `terms`를 사용합니다. 복잡한 권한 조건을 수집할 때 계산한다면 권한 변경도 반영해야 합니다. |
| 필드 제한 | 허용 목록을 먼저 검토합니다. `except`로 숨긴다면 민감 필드와 그 하위 필드를 함께 확인합니다. |
| 여러 역할 | 같은 index에 제한 없는 읽기를 주는 다른 역할이 있는지 확인합니다. |
| 성능 | 같은 업무 결과에서 첫 요청과 반복 요청을 구분합니다. |
| 운영 감시 | 권한 판단에 필요한 필드가 빠진 문서 수를 추적합니다. |
