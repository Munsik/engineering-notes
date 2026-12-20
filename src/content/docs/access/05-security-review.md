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

:::note[기준]
- Elasticsearch, Kibana 9.x, self-managed와 Elastic Cloud Hosted(ECH) 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- 인증서, 규정 준수 인증(ISO 27001, SOC 2 등)의 최신 목록은 Elastic의 [Trust Center](https://www.elastic.co/trust)에서 확인합니다. 여기서는 기술 설정만 다룹니다.
- 표의 "근거"는 고객이 직접 확인할 수 있는 설정과 화면을 뜻합니다. 계약, 법무 검토가 필요한 항목은 따로 표시했습니다.

[접근 권한과 요청 검증 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## 심의 진행 순서

```mermaid
flowchart LR
  A["구성도와 데이터 흐름<br/>어디서 무엇이 어디로"] --> B["항목별 답변서<br/>아래 표"]
  B --> C["증빙<br/>설정 화면, API 결과, 문서"]
  C --> D["보완 조치와 일정<br/>지금 안 되는 것"]
```

가장 먼저 내는 것은 구성도와 데이터 흐름입니다. 수집 대상, 수집 경로(Agent, Kafka, Logstash), 저장 위치, 사용자 접근 경로, 외부로 나가는 연결(EIS, 외부 LLM, 알림 webhook)을 한 장에 그립니다. 심의 질문의 절반은 이 그림에서 나옵니다.

## 인증과 계정

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 사내 SSO와 연동되는가 | SAML, OIDC, LDAP, Active Directory, Kerberos realm을 지원합니다 | realm 설정, 로그인 화면 |
| 계정을 개인별로 쓰는가, 공용 계정이 있는가 | 사용자는 SSO 개인 계정. `elastic` 기본 관리자 계정은 비상용으로만 쓰고 비밀번호를 금고에 보관 | role mapping 목록, 기본 계정 사용 기록(audit) |
| 비밀번호 정책 | SSO를 쓰면 사내 정책이 그대로 적용. native realm 사용자는 최소 길이 등 일부만 설정 가능 | realm 설정 |
| 장기 미사용 계정 처리 | SSO 쪽 계정 정리를 따름. API key는 만료와 정기 점검 | [04](../04-api-keys/) |
| 세션 만료 | Kibana `xpack.security.session.idleTimeout`, `lifespan` | kibana.yml 또는 ECH user settings |

## 권한

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 업무별로 접근 범위를 나누는가 | 업무 role과 데이터 role로 나누고 SSO group에 연결 | role 목록, role mapping([01](../01-roles-and-spaces/)) |
| 한 저장소 안에서 부서별로 데이터를 가리는가 | index 분리 또는 DLS, 민감 field는 FLS | role 정의, 권한별 검색 결과 비교([02](../02-dls-fls/)) |
| 관리자 권한 보유자 | `superuser`를 가진 계정 목록 | `GET _security/user`, role mapping |
| 권한 변경 이력 | audit log의 `security_config_change`. ignore policy로도 뺄 수 없음. 9.5까지는 이 event에 변경한 사람이 없어 같은 요청의 `access_granted`와 묶어서 보여 줌 | [03](../03-audit-log/#감사-질문을-query로) |
| 화면 메뉴 단위 통제 | Kibana feature 권한을 space별로 | role의 Kibana 권한 화면 |

## 암호화

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 전송 구간 암호화 | 클라이언트와 Elasticsearch, Kibana 사이 HTTPS. 노드 사이 transport TLS. [ECH의 TLS 인증서는 Elastic이 관리](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications) | ECH에서는 접속 주소와 인증서 체인, 직접 운영할 때는 `xpack.security.http.ssl`과 `xpack.security.transport.ssl`도 확인 |
| 저장 데이터 암호화 | ECH는 클라우드 제공자의 디스크 암호화. self-managed는 OS나 스토리지 계층(LUKS, 스토리지 암호화)에서 | ECH 보안 문서, 서버 구성 |
| 암호화 키 관리 | ECH는 Enterprise 구독에서 고객이 관리하는 키(AWS KMS, Azure Key Vault, Google Cloud KMS)로 데이터와 Elastic이 관리하는 snapshot을 암호화할 수 있음. 새 deployment와 기존 deployment 모두 가능하고, 한 번 설정하면 바꾸거나 뺄 수 없음([Use a customer-managed encryption key](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key)). self-managed는 스토리지 계층 키 관리 | ECH deployment의 Security 화면, KMS 키 정책 |
| snapshot 암호화 | snapshot 저장소(S3, GCS 등)의 서버 측 암호화 | 저장소 설정 |

## 감사

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 사용자 접근 기록이 남는가 | Elasticsearch, Kibana audit log를 켭니다. 기본은 꺼져 있음 | 설정, audit index 예시([03](../03-audit-log/)) |
| 감사 기록 보관 기간과 위변조 방지 | 별도 cluster에 ILM으로 규정 기간 보관, 운영자에게 삭제 권한 없음 | ILM 정책, role 정의 |
| 조회 내용(검색어)까지 남기는가 | `emit_request_body`로 가능. 켜면 audit log 자체가 민감 정보 | 설정, 접근 권한 |
| 이상 접근 탐지 | 인증 실패, 대량 조회를 rule로 알림 | rule 목록([탐지와 알림 01](../../detection/01-trustworthy-alerting/)) |

## 데이터 처리 위치

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 데이터가 저장되는 위치 | self-managed는 고객 데이터센터. ECH는 고객이 고른 region(예: AWS 서울) | deployment 설정 |
| 운영사(Elastic) 직원의 접근 | ECH는 지원 요청 시 등 정해진 절차에 따름(계약, 법무 검토) | 계약서, Trust Center |
| 백업 위치 | snapshot 저장소의 region | snapshot 저장소 설정 |
| 폐쇄망 운영 | self-managed는 인터넷 연결 없이 운영 가능. 업데이트와 integration 패키지는 반입 절차로 | 구성 문서 |

## 외부 AI 서비스

semantic search, RAG, Agent Builder를 쓰면 이 항목이 새로 붙습니다. 심의에서 가장 시간이 오래 걸리는 영역입니다.

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 문서와 질문이 외부로 나가는가 | EIS를 쓰면 embedding, rerank, LLM 요청이 Elastic이 운영하는 GPU로 갑니다. ML node나 사내 LLM을 쓰면 밖으로 나가지 않음 | 구성도, inference endpoint 목록 |
| 어느 region에서 처리되는가 | ECH는 가까운 EIS region으로. 서울 배포는 도쿄로 갔습니다. region preference로 허용 region을 정하고, 그 밖으로는 보내지 않음(Stack GA 9.5) | endpoint metadata, region 설정([Search 06](../../search/06-retrieval-layer/#eis를-쓸-때-같이-정할-것)) |
| 요청 데이터를 보관, 학습에 쓰는가 | Jina 모델은 보관 0일, 학습에 쓰지 않음으로 표시. 모델마다 다르므로 쓰는 모델별로 확인 | EIS 모델 문서 |
| 권한 없는 문서가 답에 섞이지 않는가 | 사용자 권한으로 검색하고 DLS로 가림. agent tool도 사용자 권한으로 실행 | [Search 07](../../search/07-context-assembly/#권한) 실측 |
| AI 기능을 끌 수 있는가 | inference endpoint와 connector를 만들지 않거나, Kibana feature 권한에서 AI 기능을 none으로 | role 정의 |

## 패치와 지원

| 질문 | 답 | 근거 |
| --- | --- | --- |
| 보안 취약점 공지와 패치 주기 | Elastic Security Advisory로 공지. ECH는 운영사가 플랫폼 패치, 버전 업그레이드는 고객이 일정 결정 | Security announcements, 업그레이드 계획 |
| 지원 버전 | 버전별 지원 종료 일정(EOL) | Elastic Product EOL 페이지 |
| 오픈소스 구성요소 취약점 | 버전별로 SBOM, 취약점 대응 공지 확인 | 공지 |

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

격리된 HTTP 실험망에서 접근 제어와 감사만 확인했습니다. TLS, SSO, 감사 로그의 장기 보존이나 규정 준수 여부는 별도 증빙이 필요합니다. [환경](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [권한과 요청](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/access.py) · [검색 응답과 감사 필드](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/access.json)

## 미리 준비해 둘 것

심의 직전에 급하게 만들면 빠지는 것들입니다.

- 구성도와 데이터 흐름 한 장. 외부로 나가는 모든 연결(EIS, LLM, webhook, 메일)을 표시
- role 목록과 role mapping 내보내기(`GET _security/role`, `GET _security/role_mapping`)
- audit log 예시 몇 건. 개인정보를 가린 것
- 권한별 검색 결과 비교 캡처. 같은 검색을 두 role로 했을 때 결과가 다른 화면
- API key 목록과 만료 정책
- 지금 안 되는 것과 보완 일정. 감추기보다 일정을 내는 편이 통과가 빠릅니다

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
