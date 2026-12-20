---
title: "Elasticsearch API key 만료와 담당자 변경 시 교체 절차"
description: "API key마다 소유자와 만료일, 사용하는 서비스와 rule을 기록합니다. 담당자가 바뀌면 새 key로 실제 실행을 확인한 뒤 기존 key를 무효화합니다."
related:
  - access/01-roles-and-spaces
  - change/05-kibana-objects
  - search/09-agents-in-production
sidebar:
  label: 04. API key 수명 관리
  order: 4
---

담당자가 팀을 옮깁니다. 오늘 그 사람의 API 키를 폐기하면 어떤 수집 작업과 예약 룰이 멈출까요? 키마다 실행 주체와 마지막 사용처를 확인하고, 대체 키로 같은 일을 수행할 수 있는지 시험해야 합니다.

:::note[기준과 전제]
2026년 12월 20일 확인. 자체 구축 Stack 9.6과 Elastic Cloud Hosted(ECH)의 Elasticsearch API 키를 다룹니다. [자체 구축](https://www.elastic.co/subscriptions)은 Basic, [ECH](https://www.elastic.co/subscriptions/cloud)는 Standard부터 API 키 관리 기능을 제공합니다. 두 구독표에서 Elastic Workflows는 Enterprise 항목입니다. [9.6.0 Trial 원본](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)은 Elasticsearch 클라이언트로 두 번 실행했습니다. 실제 스케줄러와 Cloud 관리용 키는 시험 범위 밖입니다.
:::

[핵심 판단](#key-takeaway)

## 키를 사용하는 세 가지 경로

개인 스크립트, 서비스용 애플리케이션, Kibana가 관리하는 작업으로 나눠 대장을 만드세요. 이 구분은 인계할 대상을 찾기 위한 운영 예시입니다. 담당자 이름만 기록하면 다음 실행에 어떤 권한을 쓸지 알 수 없습니다.

| 경로 | 기준이 되는 권한 | 교체 뒤 확인할 기록 |
| --- | --- | --- |
| 개인 또는 서비스용 [Elasticsearch 키](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | 역할을 명시하면 발급자의 권한과 지정한 권한의 교집합 | 애플리케이션이 실제로 사용한 키 ID와 요청 결과 |
| [Kibana 일반 알림 규칙](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup) | 규칙을 만들거나 수정할 때 반영한 사용자의 권한 | 변경 후 실행한 규칙의 결과와 오류 |
| [워크플로](https://www.elastic.co/docs/explore-analyze/workflows/authorization) | 기본적으로 수동 실행은 실행자, 예약 실행은 마지막 저장자, 규칙이 시작하면 그 규칙의 마지막 저장자 | 시작 방식과 실행 계정, 예약 시각, 결과 |

Stack 9.6의 [사용자 관리 서비스 계정](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana)은 정식 기능입니다. 워크플로에 `settings.run_as`로 지정하면 해당 계정의 권한을 사용합니다. 계정이 없거나 권한이 부족하면 실행이 실패합니다. 일반 사용자로 만든 서비스 전용 계정과 구분하세요.

<span id="만료와-무효화는-언제-반영되나"></span>

## 만료와 무효화 반영 시점

[ECH의 Connection details에서 만든 개인 키](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys)는 기본 90일입니다. API Keys 관리 화면이나 [직접 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key)에서 만료를 생략하면 기본적으로 만료되지 않습니다. 아래 예시의 90일은 직접 고른 값입니다.

이전 글의 ‘즉시 거절’ 표현을 정정합니다. 9.5.5 [과거 요약](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json)에는 개별 요청의 연속 기록이 없어 거절이 시작된 시각을 정할 수 없습니다. [새 실험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서 4초 만료 키로 검색이 성공한 뒤 6초를 기다려 다시 검색했습니다. 두 번 모두 401이었고 조회 결과는 `invalidated: false`였습니다. 같은 시점에 유효한 대조 키는 200이었습니다. 401만으로 만료와 무효화를 구분할 수 없습니다.

[키 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key)에서 `expiration`과 `invalidated`를 함께 보세요. [기본 보존 기간](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period)은 7일입니다. 만료되거나 무효화된 키는 그 기간을 넘기면 삭제 대상이 됩니다. 노드에서 삭제 작업을 실행하는 최소 간격은 기본 24시간입니다. 목록에서 사라지는 시각으로 접근 차단 시각을 추정하지 마세요.

## API 키로 다른 키를 만들 때

[생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key)는 다른 API 키로 발급하는 하위 키에 명시적인 빈 권한 정의를 요구합니다. 읽기 권한이 필요한 교체 키는 그 권한을 가진 승인된 발급 주체로 만드세요.

## 담당자가 바뀔 때

1. 키 ID별로 사용하는 작업과 다음 실행 시각을 찾습니다. [활성 키 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key)의 `active_only=true`는 유효 여부만 알려 줍니다. 최근 사용 여부는 작업 실행 기록과 대조합니다.
2. 정기 교체라면 새 키를 배포한 다음 예약 작업 한 주기가 새 키로 성공했는지 확인합니다. 워크플로는 지정한 서비스 계정이 있는지부터 확인합니다.
3. [이전 키를 무효화](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key)하고 그 키로는 거절되며 새 키로는 성공하는지 같은 요청으로 확인합니다. 이전 키로 한 건이라도 성공하면 인계를 끝내지 않습니다.
4. 키 유출이 의심되면 정기 교체 순서를 기다리지 말고 유출 대응 절차에 따라 먼저 차단하고 영향받은 작업을 복구합니다.

[티켓 네 건으로 모의 작업을 두 번 실행](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)했습니다. 새 키로 보낸 수동 요청은 200이었습니다. 이전 키를 무효화하자 그 키를 쓰던 작업은 401이었고, 설정에서 키만 바꾸자 200이었습니다. 상태 코드의 회차 간 차이는 없었습니다. 이 실험은 키 선택의 영향만 보여 줍니다. 실제 예약 이력은 별도로 확인해야 합니다.

## 키 이름과 메타데이터

아래는 조회 전용 배치 작업의 예시입니다. 대장에는 키 값 대신 ID와 담당 팀, 용도, 변경 번호를 남깁니다.

```json
POST _security/api_key
{
  "name": "svc-report-batch-2026q4",
  "expiration": "90d",
  "metadata": {
    "owner_team": "platform",
    "purpose": "daily report export",
    "ticket": "CHG-2026-1130"
  },
  "role_descriptors": {
    "report-read": {
      "indices": [ { "names": ["reports-*"], "privileges": ["read"] } ]
    }
  }
}
```

![개인 키의 만료 상태를 보여 주는 이전 Kibana 실험 화면](../../../assets/access/api-keys-lab.jpg)

<span id="계정-삭제-뒤에도-검색이-될까"></span>

## 계정 삭제 후 API key의 검색 권한

9.6.0 Trial에서 사용자 관리 서비스 계정에 읽기와 `manage_own_api_key`를 주고 5분짜리 키를 발급했습니다. 두 회차 모두 토큰이 남은 상태에서는 계정 삭제가 400으로 거절됐습니다. 토큰과 계정을 차례로 삭제한 뒤에도 키로 검색하면 삭제 전과 같은 200이었습니다. 키를 무효화한 뒤에야 401이 됐습니다. 퇴역 검증은 이전 키로 성공하는 요청이 0건인지 확인하는 단계까지 포함하세요.

별도로 4초 만료 키를 발급한 뒤 약 0.5초 간격으로 조회했습니다. 생성 응답 이후 첫 401은 3.079 / 3.099초였습니다. 서버 발급 시각과 측정 시작이 다르므로 이 값으로 만료 오차를 계산할 수 없습니다. Kibana의 자격 증명 자동 관리는 이 경로에 포함되지 않습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**정기 교체 때는 새 키로 예약 작업을 확인한 뒤 이전 키를 무효화하세요.**

수동 조회가 성공해도 예약 실행은 이전 키를 쓸 수 있습니다. 새 키로 한 주기 동안 실행한 이력을 대조하고, 기존 키를 무효화한 뒤 그 키로 접근이 거절되는지 확인하세요.

</aside>

| 상황 | 다음 기록 |
| --- | --- |
| 정기 교체 | 새 키로 성공한 실행과 이전 키로 거절된 요청 |
| 인계 | 실제 실행 계정과 다음 실행 결과 |
| 만료 조사 | 만료 시각과 무효화 여부 |
| 유출 의심 | 차단 시각과 영향받은 작업의 복구 기록 |
