---
title: "Elasticsearch API key 만료와 담당자 변경 시 교체 절차"
description: "정기 교체 때는 새 API 키로 실제 작업이 끝났는지 확인하고 이전 키를 무효화합니다. 유출이 의심되면 먼저 차단하고 영향을 받은 작업을 복구합니다."
related:
  - access/01-roles-and-spaces
  - change/05-kibana-objects
  - search/09-agents-in-production
sidebar:
  label: 04. API key 수명 관리
  order: 4
tags: [access, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

담당자가 팀을 옮깁니다. 오늘 그 사람의 API 키를 폐기하면 어떤 수집 작업과 예약 규칙이 멈출까요? 키마다 실행 주체와 마지막 사용처를 확인하고, 대체 키로 같은 일을 수행할 수 있는지 시험해야 합니다.

:::note[기준]
2026년 12월 28일에 공식 문서와 기존 시험 기록을 대조했습니다. 자체 구축 Stack 9.6과 Elastic Cloud Hosted(ECH)의 Elasticsearch API 키를 다룹니다. API 키 관리는 [자체 구축](https://www.elastic.co/subscriptions)에서 Basic부터, [ECH](https://www.elastic.co/subscriptions/cloud)에서 Standard부터 제공합니다. 두 구독표 모두 Elastic Workflows를 Enterprise 항목으로 표시합니다. [로컬 9.6.0 Trial의 모의 작업](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)은 Elasticsearch 클라이언트로 두 번 실행했습니다. 실제 스케줄러와 Cloud 관리용 키는 시험 범위에 포함되지 않습니다.
:::

[핵심 판단](#key-takeaway)

## 키를 사용하는 세 가지 경로

담당자 이름만으로는 다음 작업이 누구의 권한으로 실행될지 알 수 없습니다. 개인 스크립트, 서비스용 애플리케이션, Kibana가 관리하는 작업으로 나눠 사용처를 기록하세요. 애플리케이션에서 키를 바꿔도 Kibana 규칙이나 워크플로의 실행 주체까지 바뀌었다고 볼 수는 없습니다.

| 경로 | 기준이 되는 권한 | 교체 뒤 확인할 기록 |
| --- | --- | --- |
| 개인 또는 서비스용 [Elasticsearch 키](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | 역할을 명시하면 발급·갱신 시점의 소유자 권한과 지정한 권한의 교집합 | 실제 사용한 키 ID, 요청 결과와 작업 완료 기록 |
| [Kibana Classic 알림 규칙](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup) | 화면에서 규칙을 만들거나 수정한 시점의 사용자 권한 | 변경 후 규칙의 실행 결과와 오류 |
| [워크플로](https://www.elastic.co/docs/explore-analyze/workflows/authorization) | 기본적으로 수동 실행은 실행자, 예약 실행은 마지막 저장자, 규칙이 시작하면 그 규칙의 마지막 저장자 | 시작 방식, 실행 계정, 예약 시각과 결과 |

직접 발급한 REST 키는 [업데이트 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key)로 메타데이터만 수정해도 소유자 권한을 다시 반영합니다. 반면 Classic 규칙은 껐다 켰을 때 연결된 키가 남아 있으면 재사용합니다. 서비스 계정을 지정하지 않은 워크플로는 다시 저장하거나 껐다 켜면 이후 실행에 쓸 키를 갱신합니다. 이 경우 수동 실행에는 실행자 권한을 씁니다.

Stack 9.6의 [사용자 관리 서비스 계정](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana)은 정식 기능입니다. Elasticsearch API로만 만든 계정은 Kibana 작업에 할당할 수 없습니다. Kibana에서 만든 계정을 워크플로의 `settings.run_as`에 지정하면 해당 계정의 권한을 사용합니다. 계정이 없거나 권한이 부족하면 실행이 실패합니다. 일반 사용자로 만든 서비스 전용 계정과 구분하세요.

<span id="만료와-무효화는-언제-반영되나"></span>

## 만료와 무효화 반영 시점

[ECH의 Connection details에서 만든 개인 키](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys)는 기본 90일입니다. API Keys 관리 화면의 고급 생성이나 [직접 생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key)에서 만료를 생략하면 기본적으로 만료되지 않습니다. 아래 예시의 90일은 직접 고른 값입니다.

9.5.5의 [과거 요약](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json)에는 연속된 요청 기록이 없습니다. 이전 글에서 거절이 즉시 시작됐다고 한 설명은 철회합니다. 12월 20일 [별도 시험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서는 유효기간이 4초인 키로 첫 검색이 성공했습니다. 6초를 기다린 뒤 두 회차 모두 검색은 401, 키의 상태는 `invalidated: false`였습니다. 유효한 대조 키로는 두 번 다 200이었습니다. 이 기록으로는 정확히 언제 거절이 시작됐는지 알 수 없습니다.

401만으로는 만료와 무효화를 구분할 수 없습니다. [키 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key)에서 `expiration`과 `invalidated`를 함께 확인하세요. 만료되거나 무효화된 키는 [기본 보존 기간](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period)인 7일이 지나야 삭제 대상이 됩니다. 노드별 삭제 작업의 기본 최소 간격은 24시간입니다. 목록에서 사라진 시각으로 접근이 차단된 시각을 추정하지 마세요.

## API 키로 다른 키를 만들 때

[생성 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key)는 다른 API 키로 발급하는 하위 키에 명시적인 빈 권한 정의를 요구합니다. 읽기 권한이 필요한 교체 키는 그 권한을 가진 승인된 발급 주체로 만드세요.

## 담당자가 바뀔 때

1. 키 ID별로 사용 중인 작업과 다음 실행 시각을 기록합니다. [활성 키 조회](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key)의 `active_only=true`는 유효한 키를 고르는 조건입니다. 최근에 어느 작업이 사용했는지는 실행 이력과 대조합니다.
2. 정기 교체라면 새 키를 배포합니다. 각 예약 작업이 새 키로 한 주기를 마치고 기대한 결과를 냈는지 확인합니다. 워크플로는 지정된 서비스 계정과 시작 방식에 따라 실행 주체를 확인합니다.
3. [이전 키를 무효화](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key)한 뒤 같은 안전한 읽기 요청에서 이전 키는 거절되고 새 키는 성공하는지 확인합니다. 쓰기나 외부 알림을 재실행하지 마세요. 무효화 뒤에도 이전 키로 접근이 되거나 새 키가 거절되거나 업무 결과가 빠지면 인계를 보류합니다.
4. 유출이 의심되면 앞의 정기 교체 순서를 기다리지 않습니다. 사고 대응 절차에 따라 먼저 차단하고 영향을 받은 작업을 복구합니다.

12월 20일에 [합성 티켓 네 건을 사용한 모의 작업](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)을 두 번 실행했습니다. 회차마다 새 노드를 사용했습니다. 이전 키와 새 키로 각각 조회에 성공했지만 모의 작업에는 여전히 이전 키가 설정돼 있었습니다.

| 요청 순서 | 사용한 키 | HTTP 상태 1회 / 2회 |
| --- | --- | --- |
| 교체 전 조회 | 이전 키 | 200 / 200 |
| 수동 조회 | 새 키 | 200 / 200 |
| 이전 키 무효화 후 모의 작업 | 이전 키 | 401 / 401 |
| 설정에서 키만 바꾼 모의 작업 | 새 키 | 200 / 200 |

두 회차 모두 마지막 조회에서 수동 조회와 같은 티켓 두 건이 돌아왔습니다. 확인된 것은 클라이언트가 사용한 키에 따른 검색 결과 차이입니다. 실제 예약 시각에 작업이 시작돼 끝까지 처리됐는지는 스케줄러 이력과 작업 결과로 확인하세요.

[핵심 판단](#key-takeaway)

## 키 이름과 메타데이터

아래 예시는 조회 전용 배치 작업의 키 설정입니다. 대장에는 키 값 대신 ID, 담당 팀, 용도, 만료 시각과 변경 번호를 남기세요. 어떤 작업이 이 키를 마지막으로 사용했는지 확인하려면 키 ID를 실행 이력과 대조하세요.

```text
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

<span id="계정-삭제-뒤에도-검색이-될까"></span>

<span id="계정-삭제-후-api-key의-검색-권한"></span>

## 계정을 삭제한 뒤 API 키의 검색 권한

담당자 인계와 별개로, 12월 18일 로컬 9.6.0 Trial에서 사용자 관리 서비스 계정을 삭제한 뒤 기존 키의 동작을 관찰했습니다. 이 계정은 읽기와 `manage_own_api_key` 권한이 있었고 키의 유효기간은 5분이었습니다. 두 회차 모두 토큰이 남은 상태에서 계정 삭제는 400으로 거절됐습니다. 토큰과 계정을 차례로 삭제한 뒤에도 기존 키의 검색 결과는 삭제 전과 같은 200이었고, 키를 무효화한 뒤에는 401이었습니다. 계정 삭제 기록만으로 이전 키의 접근이 끝났다고 판단하지 마세요.

같은 날 별도의 4초 만료 키를 약 0.5초 간격으로 확인했습니다. 회차마다 일곱 번 중 처음 여섯 번은 200이었습니다. 생성 응답부터 마지막 200까지는 각각 2.569초와 2.587초, 첫 401까지는 3.079초와 3.099초가 걸렸습니다. 측정 시작점이 서버의 발급 시각과 달라 만료 오차를 계산할 수 없습니다. 이 비교에 Kibana의 자동 자격 증명 관리는 포함되지 않습니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**정기 교체 때는 모든 예약 작업을 확인할 때까지 이전 키를 유지하세요.**

모의 시험에서는 새 키로 수동 조회에 성공했지만 이전 키를 너무 일찍 무효화해 작업이 401로 실패했습니다.

1. 각 예약 작업의 실행 이력에서 새 키 ID를 확인하고 한 주기 동안 기대한 결과가 나왔는지 대조하세요. 이전 키를 쓰는 작업은 설정을 바꾸고 다음 실행을 확인하세요.
2. 모든 작업이 이 조건을 충족하면 이전 키를 무효화하세요.
3. 무효화한 뒤 두 키로 같은 안전한 읽기 요청을 보내세요. 이전 키는 거절되고 새 키만 성공해야 인계를 마칩니다. 둘 다 성공하거나 둘 다 거절되는 등 그 밖의 결과는 모두 보류하세요.

유출이 의심되면 예약 실행을 기다리지 말고 해당 키를 즉시 차단하세요.

</aside>

| 상황 | 다음 기록 |
| --- | --- |
| 정기 교체 | 새 키로 실행한 각 작업의 완료 기록과 결과, 무효화한 이전 키로 거절된 요청 |
| 인계 | 실제 실행 계정과 다음 실행 결과 |
| 만료 조사 | 만료 시각과 무효화 여부 |
| 유출 의심 | 차단 시각과 영향받은 작업의 복구 기록 |
