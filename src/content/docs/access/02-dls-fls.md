---
title: "Elasticsearch DLS·FLS로 문서와 필드 접근 제한하기"
description: "같은 index에서 DLS는 읽을 문서를, FLS는 읽을 필드를 정합니다. 같은 index에 제한 없는 권한을 주는 다른 role이 있는지 함께 확인합니다."
related:
  - access/01-roles-and-spaces
  - access/05-security-review
  - search/07-context-assembly
sidebar:
  label: 02. DLS와 FLS
  order: 2
---

두 부서가 index를 공유합니다. 다른 부서의 문서는 숨기고, 자기 부서 문서에서도 급여는 숨겨야 합니다. 문서 수준 보안(DLS)과 필드 수준 보안(FLS)을 함께 적용할 때 조회 결과와 응답 시간은 어떻게 달라질까요?

:::note[기준과 전제]
2026년 12월 20일 확인. Stack 9.6의 [DLS와 FLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)는 정식 기능입니다. [자체 구축](https://www.elastic.co/subscriptions)과 [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) 구독표 모두 Platinum과 Enterprise에 표시됩니다. 아래 수치는 [로컬 9.6.0 Trial의 요청별 결과](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access)에서 다시 계산했습니다.

자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다.
:::

[핵심 판단](#key-takeaway)

## 설정

다음은 결제 부서의 읽기 전용 역할 예시입니다. 부서를 나타내는 `org.id`는 keyword 필드로 가정합니다. 문서 조건은 `query`, 필드 제한은 `field_security`에 둡니다. 급여와 식별 번호에 하위 필드가 있다면 함께 제외하세요.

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

[지원 범위](https://www.elastic.co/docs/deploy-manage/security/limitations)를 먼저 확인하세요. 문서나 필드를 제한한 계정은 읽기 전용으로 설계합니다. update와 bulk의 update 작업은 지원하지 않습니다. `has_child`와 `has_parent`는 역할의 DLS 조건으로 사용할 수 없습니다. 검색 요청에 넣는 경우와 구분하세요.

## 성능

합성 문서 20,000건을 기본 샤드 하나, 복제본 없이 색인했습니다. 0부터 시작하는 문서 번호를 20으로 나눈 나머지가 부서 번호이고, 7,000으로 나눈 나머지에 3,000을 더한 값이 급여입니다. 모든 요청에서 정확한 문서 수와 급여 평균, 문서 한 건을 받았습니다.

`all`은 전체 읽기, `department`는 3번 부서만, `masked`는 급여만 숨기는 조건입니다. `both`는 두 제한을 함께 적용하고 `both_plus_read`는 여기에 같은 인덱스 전체를 읽는 역할을 더합니다. 조건마다 두 캐시를 비우고 요청 캐시를 끈 채 13번 검색했습니다. 두 번째 노드에서 순서를 뒤집었습니다.

[검색 응답의 `took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search)은 서버가 요청을 처리한 시간입니다. 표의 시간은 밀리초 단위로 1회차 / 2회차 순서입니다. 첫 요청을 뺀 12개 값을 정렬해 6번째와 7번째의 평균을 중앙값으로 계산했습니다. 문서 수와 급여 평균은 두 회차가 같았습니다.

| 권한 조합 | 문서 수 | 급여 평균 | 첫 요청 | 반복 중앙값 | 반복 최솟값–최댓값 |
| --- | --- | --- | --- | --- | --- |
| `all` | 20,000 | 6,349.5 | 43 / 2 | 2 / 1 | 1–8 / 1–2 |
| `department` | 1,000 | 6,343 | 15 / 9 | 2 / 1 | 1–6 / 1–7 |
| `masked` | 20,000 | null | 5 / 2 | 1 / 2 | 1–3 / 1–9 |
| `both` | 1,000 | null | 4 / 13 | 2 / 2 | 1–5 / 1–2 |
| `both_plus_read` | 20,000 | 6,349.5 | 1 / 38 | 1 / 2 | 1–3 / 1–5 |

두 회차 모두 맨 먼저 실행한 조건의 첫 요청이 가장 느렸습니다. 조건에 따라 반복 중앙값은 회차 간 0~1ms 차이가 났습니다. 급여를 숨기면 평균은 null입니다. 평균이 0이라는 뜻도, 더 낮은 응답 시간이 같은 계산을 더 빨리 끝냈다는 뜻도 아닙니다. 먼저 같은 업무 결과가 나오는지 확인하고, 순서를 바꿔 첫 요청과 반복 구간을 비교하세요.

[기존 9.5.5 수집기](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59)는 [요약 파일](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json)의 `median`에 일곱 번째 값만 남겼습니다. 여섯 번째 값과 개별 응답을 복원할 수 없어 비교에서 제외했습니다.

## 문서를 숨겨도 드러날 수 있는 정보

[보안 제약](https://www.elastic.co/docs/deploy-manage/security/limitations)에 따르면 DLS 조건은 점수 계산에 쓰이는 인덱스 전체의 통계에 반영되지 않습니다. 집계에서 접근할 수 없는 문서에 관한 정보가 드러날 수도 있습니다. 문서 내용뿐 아니라 다른 팀의 데이터 규모도 민감하다면 인덱스를 분리하고 각 인덱스의 접근 권한을 따로 검증하세요.

## 여러 role이 합쳐질 때

[역할을 합치는 규칙](../01-roles-and-spaces/#여러-role이-합쳐질-때)을 [티켓 네 건으로 두 번 확인](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)했습니다. A 부서만 허용하면 두 건의 급여 평균은 4,000이었습니다. 급여와 연락처를 숨기면 같은 두 건의 평균은 null이었습니다. 전체 읽기를 추가하면 두 부서 네 건의 급여와 연락처가 보였고 평균은 4,500이었습니다. 두 회차에서 건수와 평균이 같았습니다. 허용한 문서의 모든 필드를 확인한 실험은 이쪽입니다.

## 운영에서 같이 볼 것

- 부서가 누락된 문서로도 위 조건을 확인하세요. 특정 부서만 제외하는 설계와 허용할 부서를 지정하는 설계는 누락값을 다르게 처리할 수 있습니다.
- [요청 캐시](https://www.elastic.co/docs/deploy-manage/security/limitations)는 DLS 조건에 저장 스크립트 템플릿을 쓰거나 로컬과 원격 인덱스를 섞어 검색할 때 비활성화됩니다. 별개인 [노드 쿼리 캐시](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)에는 `term` 쿼리가 캐시되지 않습니다. 위 측정에서 각 캐시의 효과를 분리하지 않았습니다.
- 검색 도구를 호출하는 애플리케이션이라면 실제 조회에 사용한 자격 증명으로 같은 검사를 반복하세요. [검색 결과를 답변에 넣기 전 권한 확인](../../search/07-context-assembly/#권한)도 참고하세요.

## 판단 기준 요약

두 문서에 각각 `team`과 `private`을 넣었습니다. 제한된 역할로는 A팀 문서의 `team`만 보였고, 같은 index의 읽기 역할을 더하자 두 팀 모두 `private`까지 보였습니다. 이 비교에서는 응답 시간을 평가하지 않았습니다. [로컬 9.6.0에서 두 번 확인한 결과](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**급여를 숨겨야 하는 팀원이 동료의 급여를 볼 수 있다면 접근 승인을 보류하세요.**

다른 부서의 문서가 안 보이는지만 확인하면 자기 부서의 급여 노출을 놓칠 수 있습니다. 실험에서 같은 인덱스에 제한 없는 읽기 권한을 더하자 두 부서의 급여가 모두 보였습니다. 사용자의 역할을 모두 적용한 상태에서 허용된 문서만 보이고 급여 필드가 숨겨지는지 다시 확인한 뒤 승인하세요.

</aside>

| 결정 | 기준 |
| --- | --- |
| index 분리와 DLS | 데이터 규모나 field 이름도 민감하면 index 분리, 문서 내용만 민감하면 DLS |
| DLS query | keyword field의 `term`, `terms`. 복잡한 조건은 수집 단계에서 권한 field로 |
| FLS | 민감 field와 그 multi-field를 함께 `except`에 |
| 여러 role | 같은 index에 제한 없는 role이 함께 붙지 않게. 부서마다 다른 FLS가 필요하면 index 분리 |
| 성능 확인 | 동일한 결과가 나오는 조건에서 첫 요청과 반복 요청을 따로 측정 |
| 운영 감시 | 권한 field가 빠진 문서 수 |
