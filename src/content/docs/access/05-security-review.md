---
title: "Elastic 보안성 심의에 필요한 설정과 증빙 자료"
description: "보안성 심의에서 설정과 실제 동작을 대조합니다. 외부 AI로 보낸 필드와 처리 위치를 입증할 자료, 로컬 권한 시험으로 확인할 수 있는 범위를 구분합니다."
related:
  - access/03-audit-log
  - change/09-security-advisory
  - search/07-context-assembly
sidebar:
  label: 05. 보안성 심의
  order: 5
tags: [protection, audit, access]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

심의 자리에서 외부 AI 서비스로 어떤 필드가 넘어가는지 묻습니다. 인증 설정 화면만 준비했다면 어디까지 답할 수 있을까요? 심의 항목마다 설정으로 확인할 사실과 실제 요청 기록이 필요한 사실을 나눠 봅니다.

:::note[기준]
2026년 12월 28일 자체 구축 Stack 9.6과 Elastic Cloud Hosted(ECH)의 공식 문서와 보관 자료를 대조했습니다. 아래 표는 심의 자료를 준비하는 예시입니다. [인증과 보증 자료](https://www.elastic.co/trust)는 적용 서비스와 기간을 확인하세요. 계약상 처리 위치나 규정 준수 여부는 기술 시험만으로 판단할 수 없습니다.

[자체 구축](https://www.elastic.co/subscriptions)은 Basic, [ECH](https://www.elastic.co/subscriptions/cloud)는 Standard부터 역할 기반 접근 제어와 Kibana 공간을 제공합니다. 두 표에서 배포 내 SAML 기반 통합 인증과 문서·필드 수준 보안은 Platinum과 Enterprise, Elastic Inference Service(EIS)는 Enterprise에 표시됩니다. [9.6.0 Trial의 재현 기록](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)은 로컬 접근 제어만 다룹니다.

자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다. 두 구독표 모두 EIS 사용량에 따른 추가 요금을 명시합니다. 자체 구축에서 [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect)로 EIS를 쓰려면 Enterprise 또는 무료 평가판이 필요합니다. 평가판에서도 EIS 사용량만큼 클라우드 크레딧(ECU)을 씁니다.
:::

[핵심 판단](#key-takeaway)

## 심의 진행 순서

```mermaid
flowchart LR
  A["구성도와 데이터 흐름<br/>어디서 무엇이 어디로"] --> B["항목별 답변서<br/>아래 표"]
  B --> C["증빙<br/>설정 화면, API 결과, 문서"]
  C --> D["보완 조치와 일정<br/>지금 안 되는 것"]
```

인증 설정 화면으로는 어떤 인증 방식을 구성했는지 설명할 수 있습니다. 어떤 필드가 외부로 나갔는지 답하려면 수집·저장·조회·전송 경로를 따라가야 합니다. 단계마다 승인할 동작과 설정, 같은 동작을 확인한 기록을 한 줄에 놓으세요. 근거가 빠진 항목은 보류하고 담당자와 다시 확인할 날짜를 적습니다.

## 인증과 계정

| 질문 | 확인할 설정 | 함께 제출할 기록 |
| --- | --- | --- |
| 개인을 구분할 수 있는가 | [인증 영역](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/authentication-realms)과 [그룹별 역할 부여 설정](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) | 개인별 로그인과 인사 이동 후 역할을 대조한 결과 |
| 공용 계정과 장기 미사용 키는 누가 관리하는가 | 계정 대장과 키 만료 정책 | 비상 계정 사용 이력, [이전 키의 거절 결과](../04-api-keys/) |
| 세션은 언제 끝나는가 | [Kibana 세션 설정](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)의 `idleTimeout`과 `lifespan` | 유휴 시간과 전체 수명을 구분한 재인증 시험 |

## 권한

[역할과 공간](../01-roles-and-spaces/)을 검토할 때는 관리자 권한과 그룹을 통한 부여, 개별 예외를 모두 확인하세요. 화면에서 dashboard가 사라져도 다른 역할이 문서 읽기를 허용할 수 있습니다. 실제 호출 주체에게 부여한 모든 역할을 기준으로 [문서와 필드 제한](../02-dls-fls/)이 각각 지켜졌는지 대조합니다. 필요한 문서가 보이는지와 금지한 필드가 가려졌는지를 따로 기록하세요.

## 암호화

| 구간 | 설정과 증빙 |
| --- | --- |
| 전송 | [TLS 관리 범위](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications)를 확인한 뒤 클라이언트 연결과 노드 간 연결을 나눠 인증서와 설정을 대조합니다. ECH는 Elastic이 통신 보안을 관리합니다. |
| 저장과 백업 | [ECH 데이터와 스냅샷](https://www.elastic.co/docs/deploy-manage/security/data-security)은 기본으로 암호화됩니다. 자체 구축은 저장 장치와 백업 저장소의 암호화 설정을 각각 확인합니다. |
| 고객 관리 키 | [ECH Enterprise](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key)에서는 새 배포와 기존 배포에 고객 관리 키를 추가할 수 있습니다. 한 번 지정하면 배포에서 바꾸거나 제거할 수 없으므로 키 정책과 장애 복구 절차를 먼저 검토하세요. 별도로 추가한 스냅샷 저장소에는 이 키가 기본 적용되지 않습니다. |

## 감사

Elasticsearch와 Kibana의 [감사 로깅](../03-audit-log/)은 기본적으로 꺼져 있습니다. 자체 구축 Basic에는 포함되지 않습니다. ECH는 계약과 로그 전달 설정을 확인하세요. 배포 안의 검색을 조사할 때는 관리 작업을 기록하는 [Cloud audit trail](https://www.elastic.co/docs/deploy-manage/monitor/cloud-audit-trail)과 구분하세요. 설정 변경 한 건의 원본과 수집본을 대조해 변경 주체와 대상이 남았는지 확인합니다. 보관 기간과 삭제 권한, 만료 전 복원 시험 결과도 기록하세요. 검색 허용 이벤트만으로는 반환된 문서도, 그중 외부로 보낸 필드도 특정할 수 없습니다.

## 데이터 처리 위치

원본, 백업, 외부 연동의 위치를 따로 표시합니다. 배포 화면과 저장소 설정, 지원 인력의 접근 조건은 각기 다른 증빙입니다. 폐쇄망에서는 업데이트 반입과 외부 연결 차단 기록도 확인하세요. 진단 파일을 반출할 수 없다면 [현장에서 필요한 정보만 수집하세요](../../operations/09-offline-diagnostics/#현장에서-필요한-정보만-수집하기).

## 외부 AI 서비스

[지역별 처리 경로](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting)를 보면 ECH에서 EIS로 보낸 요청은 기본적으로 가까운 EIS 리전으로 전달되며, EU 배포에는 EU 내 라우팅이 적용됩니다. 자체 구축에서 Cloud Connect를 쓰는 경로의 기본값은 미국 버지니아 북부입니다. 허용 지역을 지정한 경우 EIS는 그 범위 안에서 라우팅합니다. 모델에 따라 제3자 제공자도 처리에 참여합니다. 허용 지역 설정만으로 개별 요청이 처리된 위치를 확정할 수 없습니다.

- 승인된 합성 입력을 사용하세요. 같은 요청에서 검색 결과에 있던 필드와 전송 직전의 필드를 구분하고, 실제로 전송한 필드가 허용 목록에 있는지 확인합니다. 증빙에는 개인정보나 인증값을 남기지 마세요.
- 모델과 엔드포인트, 지역 정책을 같은 요청의 처리 위치 기록과 대조하세요. 배포 리전과 라우팅 정책만 확인했다면 실제 처리 위치는 보류합니다.
- [모델별 조건](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)과 계약에서 보관 및 학습 사용 여부를 확인하세요. [검색 권한](../../search/07-context-assembly/)은 실제 호출 주체로 시험합니다. [Elastic의 AI FAQ](https://www.elastic.co/pdf/elastic-trust-center-product-ai-faq.pdf) 10~12번은 EIS가 처리한 요청의 내용과 과금용 메타데이터를 구분합니다. 직접 연결한 외부 서비스에는 해당 공급자와의 계약을 적용합니다(15번). 이 글에서는 외부 모델에 요청을 보내지 않았습니다.

## 패치와 지원

설치 버전과 [보안 공지 검토 결과](../../change/09-security-advisory/)를 연결하고 영향받는 구성, 임시 대응, 변경 일정과 적용 후 확인 기록을 첨부하세요.

<span id="심의-자리에서-같은-검색을-네-가지-권한으로-실행해-보면"></span>

## 네 가지 권한 조합에서 반환된 문서와 필드

A 부서가 자기 부서의 티켓 두 건만 읽고 연락처는 볼 수 없어야 한다고 가정했습니다. 2026년 12월 18일 Rancher Desktop의 Elasticsearch 9.6.0 Trial 단일 노드에 부서별로 두 건씩 넣었습니다. `department`, `ticket`, `contact`는 모두 합성 값입니다. 같은 노드에서 읽기 권한 네 가지를 두 번씩 비교했습니다. 매번 `read`만 부여한 별도 API 키로 전체 검색을 했습니다.

표는 검색 한 번의 결과입니다. 두 번 모두 각 칸의 건수가 같았습니다.

| [읽기 권한](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | 반환 문서(그중 B) | 연락처가 보인 문서 |
| --- | --- | --- |
| 제한 없는 읽기 | 4건(B 2건) | 4건 |
| 문서 수준 보안(DLS)으로 A만 허용 | 2건(B 0건) | 2건 |
| 필드 수준 보안(FLS)으로 부서와 티켓 번호만 허용 | 4건(B 2건) | 0건 |
| DLS와 FLS 모두 적용 | 2건(B 0건) | 0건 |

DLS만 적용하면 기대한 두 건이 돌아와도 두 건 모두 연락처가 보입니다. FLS만 적용하면 연락처는 가려지지만 B의 티켓 두 건이 남습니다. B 노출률은 반환된 B 건수를 입력한 B 두 건으로 나눕니다. 연락처 노출률은 `contact`가 보인 건수를 전체 반환 건수로 나눕니다. A 두 건이 모두 보이고 두 노출률이 모두 0%여야 이 사례의 읽기 조건을 충족합니다.

B 문서가 보이면 부서 필터를, 연락처가 보이면 필드 허용 목록을 확인하세요. 어느 경우든 다른 역할이 읽기 범위를 넓히는지도 살펴봅니다. 반환이 0건이면 연락처 노출률을 계산할 수 없고 필요한 문서도 빠진 상태입니다.

여덟 키 모두 검색은 200, 새 티켓 쓰기는 403, [키 무효화](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key) 후 첫 재검색은 401이었습니다. 선택한 감사 이벤트 32건 중 16건이 검색 허용 기록이었습니다. 검색 여덟 번에 각각 검색과 shard 조회가 한 줄씩 남았습니다. 같은 키의 여러 동작에 `X-Opaque-Id`를 재사용해 동작명도 함께 대조했습니다. 허용 기록을 한 줄에 한 요청으로 세면 검색 횟수가 두 배가 됩니다.

격리된 HTTP 환경에서 접근 제어와 감사 기록만 확인했습니다. TLS, SSO, 장기 보존, 외부 AI 전송과 규정 준수 여부는 별도 근거가 필요합니다. [환경](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation) · [권한과 요청](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.py) · [검색 응답과 감사 필드](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.json)

12월 20일 [별도 시험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서는 급여 필드를 추가하고 회차마다 새 노드를 사용했습니다. 두 제한을 적용한 키와 같은 index를 제한 없이 읽는 역할까지 받은 키를 비교했습니다. 두 회차 모두 B 노출률은 0/2에서 2/2로, 연락처 노출률은 0/2에서 4/4로 바뀌었습니다. 입력이 달라 앞의 표와 합산하지 않았습니다.

[핵심 판단](#key-takeaway)

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**로그인 기록만 있다면 외부 AI 전송 심의를 보류하세요.**

인증 기록으로는 로그인한 계정을 확인할 수 있습니다. 어떤 필드를 외부 AI 서비스로 보냈는지, 서비스가 어디서 처리했는지는 알 수 없습니다.

연동 담당자에게 같은 요청의 전송 필드 목록과 처리 위치 기록을 받으세요. 필드는 허용 목록과, 처리 위치는 허용 지역과 대조하세요. 필드가 모두 허용 범위에 들어도 처리 위치를 모르면 필드 검토 결과만 기록하세요. 위치 판단은 보류하고 담당자와 재확인 날짜를 정하세요.

</aside>

| 심의 항목 | 설정과 대조할 기록 |
| --- | --- |
| 인증 | 인증 영역과 그룹별 역할, 개인별 로그인과 이동 후 역할 |
| 권한 | 전체 역할, 필요한 문서와 금지한 필드의 조회 결과 |
| 암호화 | 전송 구간별 TLS, 저장 장치와 백업 저장소의 암호화 |
| 감사 | 권한 변경의 원본·수집본과 별도 보관·복원 기록 |
| 처리 위치 | 배포와 스냅샷의 위치, 폐쇄망의 외부 연결 통제 기록 |
| 외부 AI | 실제 호출 주체의 검색 결과, 전송 필드, 처리 위치와 보관 조건 |
| 패치 | 공지 적용 대상과 변경 일정, 적용 후 확인 결과 |
