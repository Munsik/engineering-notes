# Engineering Notes · 보안 집필 순서

2026-12-19 · [전체 계획](ROADMAP.md) · [공통 체크리스트](ARTICLE-CHECKLIST.md) · [근거 기준](SOURCES.md)

전체 순번은 집필 순서이고, 글 번호는 컬렉션 안에서 독자가 읽을 순서다. 예를 들어 두 번째 글은 9-1이다. 순번이 바뀌어도 기존 링크와 글 번호를 유지한다. 한영 한 쌍을 한 편으로 센다. 01~36편은 공개했다. [핵심 판단 초판 검토](reviews/takeaways-01-36.md)와 [한영 36편 개정 검토](reviews/security-editorial-01-36.md)에서 글별 반례와 수정 범위를 확인할 수 있다. 제목을 누르면 한국어 원문이 열린다. 각 행 오른쪽에서 영어판과 재현 자료를 확인할 수 있다. 상태는 아래 검토 기록과 PR을 기준으로 확인한다. 공개 일정과 효과를 약속하지 않는다.

| 컬렉션 | 편수 | 전체 순번 (글 번호 순) | 범위 |
|---|---:|---|---|
| [8 보안 탐지 설계](collections/08-security-detection.md) | 7 | 01, 03, 09, 08, 10, 16, 31 | 조사할 행위와 근거. 기존 /security-detection/ 유지 |
| [9 보안 아키텍처](collections/09-security-architecture.md) | 6 | 02, 21, 22, 13, 20, 35 | 통제 위치와 업무 연속성 |
| [10 계정과 권한](collections/10-security-identity.md) | 5 | 04, 15, 23, 24, 25 | 사람과 서비스의 권한 부여·회수 |
| [11 내부 정보 유출](collections/11-security-data-loss.md) | 6 | 05, 11, 14, 26, 27, 33 | 허용한 자료와 실제 수신·회수 범위 |
| [12 보안 통제 효과 검증](collections/12-security-assurance.md) | 6 | 06, 12, 17, 28, 32, 36 | 운영 증거와 감사 판단 |
| [13 AI 에이전트 보안](collections/13-security-agents.md) | 6 | 07, 18, 19, 29, 30, 34 | 작업 위임과 실행 책임 |
| 합계 | 36 | | |

보안 허브는 /security/다. 첫 글이 준비될 때 컬렉션을 노출한다. 제품 설정은 access, 알림 전달은 detection에 둔다. 제품별 검증이 필요한 글은 본문 뒤에 배포 형태, 라이선스, 버전과 함께 분리한다.

## 1단계 · 공통 판단 기준 (P0)

| 순서 | 글 | 제목 | 검증할 차이 | 자료 |
|---|---|---|---|---|
| 01 | 8-1 | [무엇을 탐지해야 하나?](../src/content/docs/security-detection/01-what-to-detect.md) | 정상과 위반, 조건별 오탐·미탐 | [EN](../src/content/docs/en/security-detection/01-what-to-detect.md) · [실험](../labs/security-detection/) |
| 02 | 9-1 | [가장 중요한 서버부터 보호하면 될까?](../src/content/docs/security/architecture/01-control-placement.md) | 원장 추출, 공통 전송, 직접 연동의 재검사 | [EN](../src/content/docs/en/security/architecture/01-control-placement.md) · [실험](../labs/security/architecture/01-control-placement/) |
| 03 | 8-2 | [공격 경로가 길수록 더 위험할까?](../src/content/docs/security-detection/02-path-length.md) | 홉 수와 권한 변화, 접근 가능한 데이터 | [EN](../src/content/docs/en/security-detection/02-path-length.md) · [실험](../labs/security/decisions/03-path-length/) |
| 04 | 10-1 | [계정을 비활성화하면 접근도 즉시 차단될까?](../src/content/docs/security/identity/01-account-cutoff.md) | 신규 접속, 세션, 토큰, 예약 작업의 마지막 허용 시각 | [EN](../src/content/docs/en/security/identity/01-account-cutoff.md) · [실험](../labs/security/decisions/04-account-cutoff/) |
| 05 | 11-1 | [조회할 수 있는 정보는 외부로 보내도 될까?](../src/content/docs/security/data-loss/01-read-vs-send.md) | 조회·저장·반출 권한과 자료 버전 | [EN](../src/content/docs/en/security/data-loss/01-read-vs-send.md) · [실험](../labs/security/decisions/05-read-vs-send/) |
| 06 | 12-1 | [보안 정책이 설정되어 있으면 통제도 작동하고 있을까?](../src/content/docs/security/assurance/01-enforcement-proof.md) | 설정, 실행 내역, 최종 업무 기록 대사 | [EN](../src/content/docs/en/security/assurance/01-enforcement-proof.md) · [실험](../labs/security/decisions/06-enforcement-proof/) |
| 07 | 13-1 | [사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?](../src/content/docs/security/agents/01-agent-scope.md) | 사용자 권한과 작업별 위임 범위 | [EN](../src/content/docs/en/security/agents/01-agent-scope.md) · [실험](../labs/security/decisions/07-agent-scope/) |
| 08 | 8-4 | [단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?](../src/content/docs/security-detection/04-event-link.md) | 시간 범위, 순서, 연결 키와 누락 | [EN](../src/content/docs/en/security-detection/04-event-link.md) · [실험](../labs/security/decisions/08-event-link/) |

## 2단계 · 관제와 운영

| 순서 | 글 | 제목 | 검증할 차이 | 자료 |
|---|---|---|---|---|
| 09 | 8-3 | [정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?](../src/content/docs/security-detection/03-after-sign-in.md) | 로그인 이후 권한 변경과 실제 업무 | [EN](../src/content/docs/en/security-detection/03-after-sign-in.md) · [실험](../labs/security/decisions/09-after-sign-in/) |
| 10 | 8-5 | [오탐을 줄이면 좋은 탐지 룰이 될까?](../src/content/docs/security-detection/05-alert-exceptions.md) | 예외별 정밀도·재현율·조사량 | [EN](../src/content/docs/en/security-detection/05-alert-exceptions.md) · [실험](../labs/security/decisions/10-alert-exceptions/) |
| 11 | 11-2 | [대량 다운로드만 감시하면 충분할까?](../src/content/docs/security/data-loss/02-small-exports.md) | 정상 대량 업무와 분산된 소량 반출 | [EN](../src/content/docs/en/security/data-loss/02-small-exports.md) · [실험](../labs/security/decisions/11-small-exports/) |
| 12 | 12-2 | [보안 로그가 수집되고 있다는 것을 어떻게 검증할까?](../src/content/docs/security/assurance/02-log-receipts.md) | 발생, 수집, 저장 단계의 누락·중복·지연 | [EN](../src/content/docs/en/security/assurance/02-log-receipts.md) · [실험](../labs/security/decisions/12-log-receipts/) |
| 13 | 9-4 | [보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?](../src/content/docs/security/architecture/04-outage-policy.md) | 허용·차단·보류에 따른 업무 중단과 피해 | [EN](../src/content/docs/en/security/architecture/04-outage-policy.md) · [실험](../labs/security/decisions/13-outage-policy/) |
| 14 | 11-3 | [승인받은 파일인데 왜 반출을 차단해야 할까?](../src/content/docs/security/data-loss/03-changed-file.md) | 내용·수신처 변경과 승인 만료 | [EN](../src/content/docs/en/security/data-loss/03-changed-file.md) · [실험](../labs/security/decisions/14-changed-file/) |
| 15 | 10-2 | [최소 권한은 어떻게 검증할 수 있을까?](../src/content/docs/security/identity/02-needed-rights.md) | 부여한 권한과 업무에 필요한 권한 | [EN](../src/content/docs/en/security/identity/02-needed-rights.md) · [실험](../labs/security/decisions/15-needed-rights/) |
| 16 | 8-6 | [MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?](../src/content/docs/security-detection/06-technique-evidence.md) | 매핑과 행위별 탐지 결과 대조 | [EN](../src/content/docs/en/security-detection/06-technique-evidence.md) · [실험](../labs/security/decisions/16-technique-evidence/) |
| 17 | 12-3 | [탐지율 95%라는 수치를 믿어도 될까?](../src/content/docs/security/assurance/03-denominator.md) | 정답, 표본, 분모, 미확인 사례. 95%는 가정 | [EN](../src/content/docs/en/security/assurance/03-denominator.md) · [실험](../labs/security/decisions/17-denominator/) |
| 18 | 13-2 | [AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?](../src/content/docs/security/agents/02-document-boundary.md) | 외부 콘텐츠, 지시, 도구 권한 분리 | [EN](../src/content/docs/en/security/agents/02-document-boundary.md) · [실험](../labs/security/decisions/18-document-boundary/) |
| 19 | 13-3 | [사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?](../src/content/docs/security/agents/03-approval-drift.md) | 승인 이후 입력·대상·도구 변경 | [EN](../src/content/docs/en/security/agents/03-approval-drift.md) · [실험](../labs/security/decisions/19-approval-drift/) |
| 20 | 9-5 | [차단해야 할까, 탐지하고 조사해야 할까?](../src/content/docs/security/architecture/05-intervene.md) | 개입 시점별 피해 가능성과 정상 업무 영향 | [EN](../src/content/docs/en/security/architecture/05-intervene.md) · [실험](../labs/security/decisions/20-intervene/) |

## 3단계 · 아키텍처와 거버넌스

| 순서 | 글 | 제목 | 검증할 차이 | 자료 |
|---|---|---|---|---|
| 21 | 9-2 | [보안 장비를 하나 더 추가하면 얼마나 안전해질까?](../src/content/docs/security/architecture/02-second-control.md) | 중복 통제, 추가 보호 경로, 공통 실패 | [EN](../src/content/docs/en/security/architecture/02-second-control.md) · [실험](../labs/security/decisions/21-second-control/) |
| 22 | 9-3 | [네트워크를 분리하면 어디까지 보호할 수 있을까?](../src/content/docs/security/architecture/03-network-boundary.md) | 네트워크와 애플리케이션·위임 권한 | [EN](../src/content/docs/en/security/architecture/03-network-boundary.md) · [실험](../labs/security/decisions/22-network-boundary/) |
| 23 | 10-3 | [권한이 각각 적절해도 합쳐지면 문제가 될까?](../src/content/docs/security/identity/03-combined-roles.md) | 역할 조합과 직무 분리 위반 | [EN](../src/content/docs/en/security/identity/03-combined-roles.md) · [실험](../labs/security/decisions/23-combined-roles/) |
| 24 | 10-4 | [서비스 계정은 누가 책임져야 할까?](../src/content/docs/security/identity/04-service-owner.md) | 담당자 변경, 미사용 권한과 자격 증명 교체 | [EN](../src/content/docs/en/security/identity/04-service-owner.md) · [실험](../labs/security/decisions/24-service-owner/) |
| 25 | 10-5 | [임시로 부여한 관리자 권한은 정말 임시일까?](../src/content/docs/security/identity/05-temporary-admin.md) | 연장, 세션 유지, 비상 권한 회수 | [EN](../src/content/docs/en/security/identity/05-temporary-admin.md) · [실험](../labs/security/decisions/25-temporary-admin/) |
| 26 | 11-4 | [파일 전송에 성공했다면 정보 유출이 발생한 것일까?](../src/content/docs/security/data-loss/04-receipt-evidence.md) | 접수·수신·열람·재공유 증거 | [EN](../src/content/docs/en/security/data-loss/04-receipt-evidence.md) · [실험](../labs/security/decisions/26-receipt-evidence/) |
| 27 | 11-5 | [퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?](../src/content/docs/security/data-loss/05-handover.md) | 인수인계와 범위 이탈, 조사 편향·오판 | [EN](../src/content/docs/en/security/data-loss/05-handover.md) · [실험](../labs/security/decisions/27-handover/) |
| 28 | 12-4 | [보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?](../src/content/docs/security/assurance/04-joint-misses.md) | 추가 탐지와 공동 미탐, 실패 원인 | [EN](../src/content/docs/en/security/assurance/04-joint-misses.md) · [실험](../labs/security/decisions/28-joint-misses/) |
| 29 | 13-4 | [여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?](../src/content/docs/security/agents/04-delegation-chain.md) | 재위임과 권한 확대, 작업별 중단 범위 | [EN](../src/content/docs/en/security/agents/04-delegation-chain.md) · [실험](../labs/security/decisions/29-delegation-chain/) |
| 30 | 13-5 | [AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?](../src/content/docs/security/agents/05-trace-outcomes.md) | 요청·계획·도구 호출과 업무 결과 연결 | [EN](../src/content/docs/en/security/agents/05-trace-outcomes.md) · [실험](../labs/security/decisions/30-trace-outcomes/) |

## 4단계 · 재검증과 복구

| 순서 | 글 | 제목 | 검증할 차이 | 자료 |
|---|---|---|---|---|
| 31 | 8-7 | [탐지 룰에도 수명이 있을까?](../src/content/docs/security-detection/07-rule-lifetime.md) | 업무·필드 변경과 예외 누적 | [EN](../src/content/docs/en/security-detection/07-rule-lifetime.md) · [실험](../labs/security/decisions/31-rule-lifetime/) |
| 32 | 12-5 | [보안 예외는 언제부터 위험해질까?](../src/content/docs/security/assurance/05-exception-expiry.md) | 승인, 만료, 반복 연장과 보완 통제 | [EN](../src/content/docs/en/security/assurance/05-exception-expiry.md) · [실험](../labs/security/decisions/32-exception-expiry/) |
| 33 | 11-6 | [유출된 파일의 접근 권한을 회수하면 대응이 끝날까?](../src/content/docs/security/data-loss/06-existing-copies.md) | 공유 해제와 기존 사본, 추가 전달 | [EN](../src/content/docs/en/security/data-loss/06-existing-copies.md) · [실험](../labs/security/decisions/33-existing-copies/) |
| 34 | 13-6 | [AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?](../src/content/docs/security/agents/06-agent-stop.md) | 실행·예약 작업, 토큰, 외부 변경 복구 | [EN](../src/content/docs/en/security/agents/06-agent-stop.md) · [실험](../labs/security/decisions/34-agent-stop/) |
| 35 | 9-6 | [백업에 성공했다면 복구도 가능할까?](../src/content/docs/security/architecture/06-restore-test.md) | 복원·정합성과 실제 거래 성공 | [EN](../src/content/docs/en/security/architecture/06-restore-test.md) · [실험](../labs/security/decisions/35-restore-test/) |
| 36 | 12-6 | [지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?](../src/content/docs/security/assurance/06-quarter-evidence.md) | 시점 점검과 기간 전체 대사, 증거 공백 | [EN](../src/content/docs/en/security/assurance/06-quarter-evidence.md) · [실험](../labs/security/decisions/36-quarter-evidence/) |

## 처음 읽는 사람을 위한 편집 기준

보안 여섯 컬렉션의 새 글과 개정에 적용한다. [한국어 문체](style-guide.md)와 [영어 문체](en-style-guide.md)를 함께 확인한다. 적용 예시는 아래 [핵심 판단](#핵심-판단과-다음-행동)과 [한영 편집](#보안-실무자가-읽는-한국어와-영어)을 참고한다.

1. 업무 상황에서 시작한다. 누가 언제 무엇을 결정해야 하는지 보여 준 뒤 용어를 설명한다. 한 문장에 조건과 예외를 겹쳐 쓰지 않는다. 영어는 같은 판단을 자연스러운 영어로 다시 쓴다.
2. 실습 전에 정책, 경로, 시각의 기준과 경계, 사례별 입력, 분모를 보여 준다. ‘예약 전송(B2)’처럼 이름과 ID를 함께 쓴다. 실습 직접 링크로 들어와도 결과를 예상할 수 있어야 한다.
3. 결과마다 무엇을 셌고 왜 차이가 났는지 설명한다. 다른 조건은 같고 결과는 다른 사례를 짝지어 보여 준다. 정책 가정과 실행 기록, 미확인과 위반을 구분한다.
4. 실습을 마친 독자가 자기 조직에서 바꿀 결정을 한 가지로 좁힌다. 자세한 실험 환경과 원본은 부록에 둔다.
5. 양쪽 언어에서 본문 첫 화면과 실습 바로가기를 각각 열어 본다. 모바일에서도 예측 전 근거, 결과의 이유와 다음 행동을 확인하고 검토 기록에 남긴다. 화면 검사를 실제 독자 시험으로 표현하지 않는다.

### 핵심 판단과 다음 행동

동료가 “어떤 기록을 먼저 보고 무엇을 바꾸면 되나요?”라고 물었을 때 독자가 요점만 읽고도 답할 수 있어야 한다. 처음에는 한 가지 결정을 질문으로 잡고, 실험과 반례를 검토한 뒤 답을 쓴다.

- **첫 문장에서 선택을 밝힌다.** “예외 관리가 중요합니다”만으로는 어떤 경보를 제외할지 알 수 없다. “야간 작업 경보는 작업 번호와 수신처가 모두 승인 내역과 맞을 때만 제외하세요”처럼 범위를 정한다. 아직 결론을 낼 수 없다면 보류할 일과 필요한 증거를 먼저 쓴다.
- **결정을 바꾼 차이를 남긴다.** 비교한 사례에서 어떤 조건이 달랐고 그때 결과가 어떻게 바뀌었는지 짚는다. 수치에는 대상과 분모를 붙인다. 직접 실행, 합성 사례, 공개 연구, 설계 제안의 범위를 유지한다. 실험에서 확인한 사실과 현장에 권하는 행동을 구분한다. 운영에서 검증하지 않은 효과를 단정하지 않는다.
- **조치를 마칠 기준을 쓴다.** 담당자가 볼 기록과 첫 조치, 그 결과를 어떻게 확인할지 적는다. 어느 조건에서 권고를 바꾸거나 보류를 풀지도 밝힌다. 비교 결과나 비용 자료가 없으면 효과나 절감액을 지어내지 않는다.
- **읽는 경로를 연결한다.** 글마다 ‘핵심 판단’과 ‘Key takeaway’를 해당 언어로 한 번씩 둔다. 도입부와 실습 결과에서 같은 글의 `#key-takeaway`로 연결한다. 예측 전에는 정답을 노출하지 않고, 결과 화면에는 선택한 사례의 이유와 다음 행동을 남긴다. 스크립트 없이도 본문 요점을 읽을 수 있게 한다.

이 네 가지는 편집할 때 확인한다. 본문에 네 개의 소제목을 복사하거나 모든 글을 같은 길이와 어순으로 맞출 필요는 없다. 요점이 바로 앞 단락을 되풀이한다면 중복 설명을 덜고 판단이 갈린 조건을 남긴다.

### 보안 실무자가 읽는 한국어와 영어

먼저 이 글을 읽을 사람을 한 명 정한다. 관제 분석가라면 어떤 경보를 먼저 조사할지, 감사 담당자라면 통제가 작동했음을 어느 기간까지 입증할 수 있는지가 궁금하다. 같은 결과라도 그 사람이 내려야 할 결정에 맞춰 설명한다.

1. **한국어로 먼저 설명한다.** 동료에게 업무를 인계할 때 쓸 말을 고른다. “권한 회수 확인 후 재실행”처럼 명사만 이어지면 누가 무엇을 하는지 풀어 쓴다. 예를 들어 “계정 담당자가 권한을 회수하면 기존 세션에서 같은 시험 요청을 다시 보내세요”라고 쓴다. 주체가 분명하면 문장마다 직책을 반복하지 않는다.
2. **영어권 동료에게 직접 설명한다.** 한국어 문장을 가리고 사례와 기록만 보며 영어권 동료가 그대로 실행할 수 있게 쓴다. “Perform verification of the revocation status”는 확인 방법을 알려 주지 않는다. “Once the administrator revokes access, retry the test request in the existing session.”처럼 쓴다. 미국식 영어를 쓰고 문장 순서와 길이는 조정한다. 두 언어의 수치, 시점, 책임자, 예외, 확신의 정도와 코드 의미는 같아야 한다. 권고를 의무로, 미확인을 실패로 바꾸지 않는다.
3. **업계에서 통하는 표현을 고른다.** 대상 업무의 공개 실무 문서와 [보안 용어집](en-glossary.md#security-vocabulary)에서 실제 쓰임을 확인한다. 제품 기능명과 필드 이름은 해당 버전의 공식 표기를 따른다. 낯선 약어나 전문 용어가 결정에 꼭 필요하면 첫 등장에 쉬운 설명을 붙인다. 한 번만 쓸 약어는 만들지 않는다. 표·그림·버튼·결과에서도 같은 대상을 같은 말로 부른다.
4. **비슷한 용어의 차이를 보존한다.** ‘이벤트(event)’는 기록된 활동, ‘경보(alert)’는 조사할 신호를 가리키는 문맥에서 쓴다. ‘경보가 없었다’와 ‘경보 기록을 확인할 수 없었다’를 나눈다. 금융 거래를 맞춰 보는 일은 ‘거래 대사’라고 쓸 수 있다. 처음 읽는 사람에게는 무엇과 무엇을 대조하는지 먼저 보여 준다. 거래 내역을 담은 원장과 누가 어떤 작업을 했는지 보여 주는 감사 로그를 구분한다.
5. **기계적으로 반복되는 문장을 지운다.** “오늘날 급변하는 보안 환경에서”, “지금부터 살펴보겠습니다”, “In today’s evolving landscape”, “It is worth noting that”처럼 빼도 의미가 같은 문구는 삭제한다. 상관없는 글에 그대로 붙일 수 있는 결론, 억지 대조, 항목 수를 맞추려고 늘린 목록, 불필요한 굵은 글씨, 근거 없는 확신도 고친다. 구체적인 관찰과 반례로 저자의 판단을 드러낸다. 사람처럼 보이려고 경험담이나 고객 발언을 만들지 않는다.

#### 한영 편집 예시 · 분기 감사

“통제의 실효성 확보를 위해 지속적인 검증이 필요합니다”만으로는 감사 담당자가 어떤 기록을 요청할지 알 수 없다. 다음은 [36편의 추가 실습](../labs/security/rechecks/36/run1.json) 중 잘못된 승인(B), 승인된 예외(G), 기록 누락(F)을 바탕으로 쓴 예시다.

**핵심 판단**

분기 감사에서는 주문마다 처리 당시의 한도와 승인 결과를 대조하세요. 실습에서는 금액이 각각 120인 두 주문을 모두 승인했습니다. 기본 한도 100을 적용한 주문은 거절해야 했고, 예외 한도 150을 승인받은 주문은 허용할 수 있었습니다. 승인 여부를 확인할 기록이 빠진 기간은 따로 표시하고, 기록을 복구한 뒤 다시 검토하세요.

**Key takeaway**

For the quarterly audit, compare each order and its approval decision with the limit in effect at the time. In the exercise, the system approved two orders for 120 each. One exceeded the standard limit of 100. An approved exception raised the limit to 150 for the other order. Flag any period with missing decision records and review it again once you recover them.

#### 발행 전 문장 검토

- 제목과 도입부, 실습의 선택지와 결과, 핵심 판단을 언어별로 따로 읽는다. 요점만 보고 누가 무엇을 확인하고 어떤 조건에서 행동을 바꿀지 설명해 본다. 사례명이나 숫자를 바꿔 다른 글에 붙여도 그대로 통한다면 더 구체적으로 쓴다.
- 같은 컬렉션의 인접한 글과 첫 문장, 근거를 소개하는 방식, 맺음말을 비교한다. 같은 틀이 반복되면 사건이나 관측 결과에서 바로 시작한다. 용어와 버튼 이름은 일관되게 유지한다. 단어만 바꿔 반복을 숨기지 않는다.
- 두 언어의 단위·분모·부정·시각 경계·의무와 권고·판단 보류를 원본과 대조한다. 검토 기록에 대표적인 수정 전후 문장과 이유, 남은 의문을 남긴다. 판단이 모호하거나 두 언어에서 다른 행동을 권하면 수정 후 재검토한다. 자동 검사로는 링크와 표시 여부를 확인한다. 문체나 독자의 이해도를 자동 검사 결과로 판정하지 않는다.

## 글마다 남길 기록

- 업무 책임자가 내릴 결정 하나와 질문 2~5개, 기존 글과의 경계, 범위 밖을 정한다.
- 공개 원문 URL·버전·절·확인일과 반대 근거를 기록한다. 공개 합성 자료로 기준선, 분모, 정답, 실패 조건을 먼저 정하고 같은 입력을 두 번 이상 새로 실행한다. labs에 환경·명령·원본·편차를 둔다.
- 완성 초안은 검토 대기다. 집필과 분리해 주장별 원문과 출력을 다시 읽고 반례, 수정, 한계, 판정을 기록한다. 핵심 반론이 미해결이면 보류한다. 근거가 바뀌면 재검토한다.
- 한영판과 실습의 판정, 양쪽 홈과 허브, 언어 전환, 모바일, 빌드·링크·SEO·번역을 확인한다. 검토 통과, PR, 병합과 배포 확인을 구분한다.


## 단계별 검토 자료

03~36편은 독자가 조건을 바꿔 판정을 비교하는 합성 실습이다. 모든 규칙의 관측값은 [일괄 재실행](../labs/security/decisions/README.md)으로 확인한다. 35편은 파일을 실제로 복원한 기록을 별도로 제공한다. 제품 탐지율과 운영 성능은 검증 범위에 넣지 않았다.

- [03~08 원문·반례·판정](reviews/security-03-08.md)
- [09~20 원문·반례·판정](reviews/security-09-20.md)
- [21~30 원문·반례·판정](reviews/security-21-30.md)
- [31~36 원문·반례·판정](reviews/security-31-36.md)
