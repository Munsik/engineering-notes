---
title: "Elastic 보안성 심의에 필요한 설정과 증빙 자료"
description: "인증, 접근 권한, 암호화, 감사 항목마다 운영 설정과 확인 기록을 짝지어 제출합니다. 외부 AI를 쓴다면 전송하는 데이터와 처리 위치도 구분합니다."
related:
  - access/03-audit-log
  - change/09-security-advisory
  - search/07-context-assembly
sidebar:
  label: 05. 보안성 심의
  order: 5
---

심의 자리에서 외부 AI 서비스로 어떤 필드가 넘어가는지 묻습니다. 인증 설정 화면만 준비했다면 어디까지 답할 수 있을까요? 심의 항목마다 설정으로 확인할 사실과 실제 요청 기록이 필요한 사실을 나눠 봅니다.

:::note[기준과 전제]
2026년 12월 20일에 확인한 자체 구축 Stack 9.6과 Elastic Cloud Hosted(ECH) 기준입니다. 아래 표는 심의 자료를 준비하는 예시입니다. [인증과 보증 자료](https://www.elastic.co/trust)는 적용 서비스와 기간을 확인하세요. 계약상 처리 위치나 규정 준수 여부는 기술 시험만으로 판단할 수 없습니다.

[자체 구축](https://www.elastic.co/subscriptions)은 Basic, [ECH](https://www.elastic.co/subscriptions/cloud)는 Standard부터 역할 기반 접근 제어와 Kibana 공간을 제공합니다. 두 표에서 SAML 기반 통합 인증과 문서·필드 수준 보안은 Platinum과 Enterprise, Elastic Inference Service(EIS)는 Enterprise에 표시됩니다. [9.6.0 Trial의 재현 기록](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)은 로컬 접근 제어만 다룹니다.

자체 구축 Platinum은 기존 고객의 갱신과 확장만 가능하고 신규 판매는 종료됐습니다. 두 구독표 모두 EIS 사용량에 따른 추가 요금을 명시합니다.
:::

[핵심 판단](#key-takeaway)

## 심의 진행 순서

```mermaid
flowchart LR
  A["구성도와 데이터 흐름<br/>어디서 무엇이 어디로"] --> B["항목별 답변서<br/>아래 표"]
  B --> C["증빙<br/>설정 화면, API 결과, 문서"]
  C --> D["보완 조치와 일정<br/>지금 안 되는 것"]
```

수집부터 저장, 사용자 조회와 외부 전송까지 경로를 그려 보세요. 각 경로에서 승인하려는 동작, 설정을 확인할 곳, 같은 동작을 시험한 기록을 한 줄에 놓습니다. 증빙이 빠졌다면 해당 항목의 담당자와 재검증 일정을 기록합니다.

## 인증과 계정

| 질문 | 확인할 설정 | 함께 제출할 기록 |
| --- | --- | --- |
| 개인을 구분할 수 있는가 | [인증 영역](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/authentication-realms)과 [그룹 매핑](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) | 개인별 로그인과 인사 이동 후 역할을 대조한 결과 |
| 공용 계정과 장기 미사용 키는 누가 관리하는가 | 계정 대장과 키 만료 정책 | 비상 계정 사용 이력, [이전 키의 거절 결과](../04-api-keys/) |
| 세션은 언제 끝나는가 | [Kibana 세션 설정](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)의 `idleTimeout`과 `lifespan` | 유휴 시간과 전체 수명을 구분한 재인증 시험 |

## 권한

[역할과 공간](../01-roles-and-spaces/)을 검토할 때는 관리자 권한이 있는 계정, 그룹을 통한 부여와 예외를 함께 확인하세요. 저장된 화면에 접근할 수 없더라도 다른 역할로 문서를 읽을 수 있습니다. 같은 계정으로 [문서와 필드 제한](../02-dls-fls/)을 각각 확인한 결과를 첨부하세요.

## 암호화

| 구간 | 설정과 증빙 |
| --- | --- |
| 전송 | [TLS 관리 범위](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications)를 확인한 뒤 클라이언트 연결과 노드 간 연결을 나눠 인증서와 설정을 대조합니다. ECH는 Elastic이 통신 보안을 관리합니다. |
| 저장과 백업 | [ECH 데이터와 스냅샷](https://www.elastic.co/docs/deploy-manage/security/data-security)은 기본으로 암호화됩니다. 자체 구축은 저장 장치와 백업 저장소의 암호화 설정을 각각 확인합니다. |
| 고객 관리 키 | [ECH Enterprise](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key)에서는 새 배포와 기존 배포에 고객 관리 키를 추가할 수 있습니다. 한 번 지정하면 배포에서 바꾸거나 제거할 수 없으므로 키 정책과 장애 복구 절차를 먼저 검토하세요. |

## 감사

[감사 로깅](../03-audit-log/)은 두 제품에서 기본적으로 꺼져 있습니다. 자체 구축 Basic에는 포함되지 않으며 ECH는 실제 계약을 확인하세요. 설정 변경 한 건을 골라 누가 어떤 대상을 바꿨는지 원본과 수집본을 비교합니다. 보관 기간, 삭제 권한과 만료 전 복원 시험도 기록하세요. 검색 허용 기록만으로 반환 문서를 특정할 수 없습니다.

## 데이터 처리 위치

원본, 백업, 외부 연동의 위치를 따로 표시합니다. 배포 화면과 저장소 설정, 지원 인력의 접근 조건은 각기 다른 증빙입니다. 폐쇄망에서는 업데이트 반입과 외부 연결 차단 기록도 확인하세요.

## 외부 AI 서비스

[지역별 처리 경로](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting)를 보면 ECH에서 EIS로 보낸 요청은 기본적으로 가까운 EIS 리전으로 전달되며, EU 배포에는 EU 내 라우팅이 적용됩니다. 자체 구축에서 Cloud Connect를 쓰는 경로의 기본값은 미국 버지니아 북부입니다. 허용 지역을 지정한 경우 EIS는 그 범위 안에서 라우팅합니다. 사용 모델에 따라 제3자 제공자가 처리에 참여할 수 있습니다.

- 승인된 합성 입력으로 호출하고, 외부 전송 직전에 허용한 필드와 실제 전송한 필드를 대조하세요. 개인정보나 인증값은 증빙에서 가립니다.
- 모델과 엔드포인트, 지역 정책, 같은 요청의 처리 위치 증빙을 묶으세요. 정책만 있고 실제 처리 위치를 확인할 수 없다면 그 항목은 보류합니다.
- [모델별 조건](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models)과 계약에서 보관 및 학습 사용 여부를 확인하세요. [검색 권한](../../search/07-context-assembly/)은 실제 호출 주체로 시험합니다. 이 글에서는 외부 모델에 요청을 보내지 않았습니다.

## 패치와 지원

설치 버전과 [보안 공지 검토 결과](../../change/09-security-advisory/)를 연결하고 영향받는 구성, 임시 대응, 변경 일정과 적용 후 확인 기록을 첨부하세요.

## 심의 자리에서 같은 검색을 네 가지 권한으로 실행해 보면

A 부서가 자기 부서 티켓만 보고 연락처는 볼 수 없어야 한다고 가정했습니다. 2026년 12월 18일 Rancher Desktop의 Elasticsearch 9.6.0 단일 노드(trial)에서 A·B 부서별로 두 건씩 만들었습니다. `department`, `ticket`, `contact` 세 필드 모두 합성 값입니다. `read`만 준 새 API 키로 조건마다 두 번씩 전체 검색을 했습니다.

| [권한 설정](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | 반환 문서 1회 / 2회 | 그중 B 부서 문서 | 연락처가 보인 문서 |
| --- | --- | --- | --- |
| 읽기만 허용 | 4 / 4 | 2 / 2 | 4 / 4 |
| DLS로 A 부서만 | 2 / 2 | 0 / 0 | 2 / 2 |
| FLS로 부서와 티켓만 | 4 / 4 | 2 / 2 | 0 / 0 |
| DLS와 FLS 모두 | 2 / 2 | 0 / 0 | 0 / 0 |

두 회차에서 모든 칸의 차이가 0건이었습니다. DLS만 적용해도 반환 건수는 기대한 두 건이지만 두 건 모두 연락처가 남았습니다. 타 부서 노출률은 반환된 B 문서 수 ÷ 입력한 B 문서 수(2), 연락처 노출률은 `contact`가 있는 응답 문서 수 ÷ 반환 문서 수입니다. 둘 다 0%이고 A 부서 두 건이 모두 보여야 통과입니다. 첫 값이 높으면 부서 필터, 둘째가 높으면 필드 허용 목록을 확인하고 다른 역할이 권한을 넓히는지도 봅니다.

여덟 키 모두 검색은 200, 새 티켓 쓰기는 403, [키 무효화](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key) 직후 재검색은 401이었습니다. `X-Opaque-Id`로 묶은 감사 이벤트는 32건입니다. 허용된 검색 하나에 검색과 shard 조회가 한 줄씩 남았습니다. 따라서 허용 로그 16줄을 검색 16회로 세면 두 배가 됩니다. 이 실험에서는 키별로 같은 식별자를 재사용해 동작명과 함께 대조했습니다.

격리된 HTTP 실험망에서 접근 제어와 감사만 확인했습니다. TLS, SSO, 감사 로그의 장기 보존이나 규정 준수 여부는 별도 증빙이 필요합니다. [환경](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation) · [권한과 요청](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.py) · [검색 응답과 감사 필드](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.json)

[추가 시험](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review)에서는 급여 필드를 넣고 부서와 필드 제한을 모두 적용했습니다. 다른 역할이 같은 인덱스 전체를 읽게 허용하자 두 회차 모두 B 부서 노출률은 0/2에서 2/2로, 연락처 노출률은 0/2에서 4/4로 바뀌었습니다. 위 실험과 입력이 달라 두 결과를 합산하지 않았습니다.

## 판단 기준 요약

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**심의 답변에는 설정마다 운영 환경에서 확인한 기록을 붙이세요.**

인증 성공 기록으로는 외부 AI에 어떤 필드가 전송됐는지 알 수 없습니다. 전송 항목이나 처리 위치를 확인하지 못했다면 해당 항목은 보류하고 연동 담당자에게 근거를 요청하세요.

</aside>

| 영역 | 주요 근거 |
| --- | --- |
| 인증 | SSO realm과 role mapping |
| 권한 | 업무 role, 데이터 role, DLS와 FLS 결과 비교 |
| 암호화 | 전송 TLS, 저장 계층 암호화 |
| 감사 | audit log 설정, 별도 보관, 권한 변경 기록 |
| 처리 위치 | region, snapshot 위치, 폐쇄망 여부 |
| 외부 AI | 처리 region, 데이터 보관, 사용자 권한 검색 |
| 패치 | 공지 채널, 업그레이드 계획 |
