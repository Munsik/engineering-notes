# 7. 누가 무엇을 보고, 누가 무엇을 했는지 남기기

한국 엔터프라이즈 고객이 도입 전에 가장 먼저 묻는 것은 접근 통제와 감사입니다. 금융, 제조, 공공 고객은 대부분 보안성 심의를 거치고, 심의 질문은 거의 같습니다. 누가 어떤 데이터에 접근할 수 있는지, 그 사실을 어떻게 증명하는지, 기록을 얼마나 보관하는지입니다.
이 컬렉션은 그 질문에 설정과 검증 결과로 답합니다. Elastic Security(SIEM) 탐지 rule 설계는 다루지 않습니다.

- 폴더: `src/content/docs/access/` (sidebar "보안과 접근 통제"). `security/`는 Elastic Security 솔루션과 헷갈려서 쓰지 않습니다
- labs: `labs/access/`
- 배포 형태: self-managed와 ECH. 폐쇄망 self-managed를 기본 시나리오로 씁니다
- 추가 결정: 2026-11-30
- 쓰지 않는 것: 구독 등급 비교. 기능의 라이선스 조건은 글의 기준 블록에 한 줄로만 적습니다

## 기존 글과 겹치는 범위

| 기존 글 | 이미 다루는 것 | 이 컬렉션에서 할 일 |
| --- | --- | --- |
| 4-5 Kibana 객체와 설정 | 운영 space 권한, rule과 API key | space 설계 원칙은 7-1, API key 수명은 7-4에서 다루고 4-5로 링크 |
| 4-9 보안 공지 대응 | 보안 공지가 나왔을 때 버전 정하기 | 링크만 |
| 3-9 진단 파일을 밖으로 낼 수 없을 때 | 폐쇄망 반출 제약 | 7-5의 반출 심의 맥락에서 링크 |

---

## 7-1. 역할과 space를 어떻게 나눌 것인가

상태: `발행` (2026-11-30)
예정 파일: `access/01-roles-and-spaces.md`

### 이 글이 답하는 질문

- 조직도대로 역할을 만들면 왜 몇 달 뒤 관리가 안 되나
- Elasticsearch index 권한과 Kibana feature 권한, space는 각각 무엇을 막고 무엇을 못 막나
- space를 팀 단위로 나눌까, 환경 단위로 나눌까
- LDAP, AD, SAML 그룹을 역할에 어떻게 매핑하나 (role mapping)
- 권한이 의도대로인지 어떻게 확인하나 (`_has_privileges`, 사용자별 확인 절차)

### 목차 초안

1. 업무 문제: "누가 무엇을 볼 수 있는지 아무도 한 번에 답하지 못한다"
2. 권한이 걸리는 세 층: cluster/index 권한, Kibana feature 권한, space
3. 설계 결정: 역할을 데이터 범위 × 작업 종류로 나누는 방법, 이름 규칙
4. 구현: role, role mapping, space를 API로 만드는 예시와 코드 관리(4장 연결)
5. 검증: `_has_privileges`와 사용자별 확인 표
6. 운영: 퇴사자와 조직 변경, 정기 권한 검토
7. 판단 기준 요약

### 확인할 사실

- [x] space가 막는 것과 막지 못하는 것(Dev Tools, API에서 index 직접 조회)
- [x] role mapping의 rule 문법과 template 사용
- 다루지 않음: 배포 형태별 외부 인증(LDAP, AD, SAML, OIDC) 지원 범위(인증 연동 절차는 공식 문서로 대신함)

---

## 7-2. 같은 index 안에서 문서와 필드를 가리려면: DLS와 FLS

상태: `발행` (2026-11-30)
예정 파일: `access/02-dls-fls.md`, `labs/access/dls-fls/`

### 이 글이 답하는 질문

- 부서별로 같은 index의 다른 문서만 보게 하려면
- 개인정보 필드를 일부 사용자에게만 감추려면
- DLS와 FLS를 켜면 검색 성능과 cache가 어떻게 달라지나
- template query로 사용자 속성을 DLS에 넣을 때의 함정
- 집계, ES|QL, Kibana 화면에서 DLS와 FLS가 실제로 지켜지는지
- RAG와 agent가 검색할 때 사용자 권한 밖의 문서가 context에 들어가지 않는지 (6-7과 연결)

### labs 실험 설계

- 같은 데이터에 DLS 유무, FLS 유무로 역할을 나눠 검색 응답 시간과 request cache 동작 비교
- Query DSL, ES|QL, 집계, Discover에서 숨긴 필드가 보이지 않는지 확인
- 산출물: role 정의, 검증 스크립트, 결과

### 확인할 사실

- [x] DLS와 FLS가 request cache와 query cache에 주는 영향(공식 문서 문구)
- 다루지 않음: ES|QL, EQL, SQL에서 DLS와 FLS 적용 범위
- [x] DLS가 걸린 역할로 쓸 수 없는 API나 기능

---

## 7-3. audit log는 무엇을 남기고 얼마나 보관할 것인가

상태: `발행` (2026-11-30)
예정 파일: `access/03-audit-log.md`, `labs/access/audit-log/`

### 이 글이 답하는 질문

- 심의에서 요구하는 "접근 기록"을 Elasticsearch audit log와 Kibana audit log로 어떻게 맞추나
- 모든 이벤트를 켜면 무엇이 문제인가. 어떤 이벤트를 고르나
- 검색 query 본문까지 남겨야 하나 (`emit_request_body`)
- audit log를 어디로 보내고 얼마나 보관하나. 위변조 방지는 어떻게 하나
- query logging(Stack preview 9.4)과 audit log는 무엇이 다른가

### 목차 초안

1. 업무 문제: "누가 언제 무엇을 조회했는지 보여 달라"
2. 남는 곳: Elasticsearch audit log, Kibana audit log, query logging, slow log의 차이
3. 설계 결정: 이벤트 선택, request body 포함 여부, 제외 규칙
4. 구현: 설정, Elastic Agent로 별도 클러스터에 수집, 보관 기간과 접근 권한
5. 검증: 정해 둔 사용자 행동이 기록에 모두 남는지 확인하는 시나리오
6. 운영: 로그 양 관리, 보관과 폐기, 정기 점검 질의
7. 판단 기준 요약

### 확인할 사실

- [x] `xpack.security.audit.enabled` 기본 `false`. Stack 9.5부터 dynamic, 9.4 이하는 static (2026-11-30, auditing settings 문서)
- [x] `logfile.events.include` 기본 목록: `access_denied, access_granted, anonymous_access_denied, authentication_failed, connection_denied, tampered_request, run_as_denied, run_as_granted, security_config_change` (2026-11-30)
- [x] `emit_request_body` 기본 `false` (2026-11-30)
- [x] query logging: Stack preview 9.4, Serverless 제공 안 함 (2026-11-30)
- [x] Kibana audit log 이벤트 종류와 설정
- [x] ECH에서 audit log를 켜고 받는 방법(문서 기준, lab에서는 켜지 못함)

---

## 7-4. API key와 서비스 계정의 수명 관리

상태: `발행` (2026-11-30)
예정 파일: `access/04-api-keys.md`

### 이 글이 답하는 질문

- 수집기, 연동 시스템, rule이 쓰는 key를 사람 계정과 어떻게 나누나
- 만료 기간을 정하지 않은 key는 어떻게 찾고 정리하나
- key를 만든 사람이 퇴사하거나 권한이 바뀌면 무엇이 멈추나 (4-5 rule과 API key 연결)
- key를 교체할 때 중단 없이 하려면

### 확인할 사실

- [x] API key 기본 만료, 무효화 뒤 보존 기간 설정
- 다루지 않음: cross-cluster API key와 일반 API key의 차이
- 다루지 않음: service account와 service token의 용도와 제약

---

## 7-5. 보안성 심의에서 받는 질문에 답하는 방법

상태: `발행` (2026-11-30)
예정 파일: `access/05-security-review.md`

### 이 글이 답하는 질문

- 심의에서 자주 받는 질문은 무엇이고, 각각 어떤 설정과 증빙으로 답하나
- 암호화(전송 구간, 저장 구간), 인증, 권한, 감사, 패치, 반출을 한 표로 정리하면
- 증빙 자료는 무엇으로 만드나(설정 출력, API 결과, 화면)

### 원칙

- 질문 목록은 특정 고객의 심의 문서가 아니라 업종 수준에서 반복되는 항목으로 씁니다
- 각 답은 7-1에서 7-4, 4-9, 3-9의 해당 절로 링크하는 색인 역할을 합니다. 그래서 이 글은 컬렉션 마지막에 씁니다

### 작업 항목

- [x] 7-1에서 7-4 발행 뒤 착수
- [x] 영어판(한국 고유 맥락은 en-glossary 표현으로)

---

## 컬렉션 공통 작업 항목

- [x] 첫 글을 쓸 때 `access/index.md`(draft)와 `src/site-areas.mjs` 등록. ROADMAP 문제 축 순서상 검색 다음
- [x] lab에 외부 인증(LDAP 또는 SAML) 시험 환경이 필요한지 7-1 기획 때 결정(만들지 않음. API key의 role descriptor로 권한을 바꿔 가며 확인)
