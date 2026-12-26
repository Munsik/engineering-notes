# 103편을 읽고 내릴 결정

2026년 12월 20일 · [검토한 한영 원고](https://github.com/Munsik/engineering-notes/tree/e1a08ea1624967bb6920a9ebd172666de0c48cea/src/content/docs) · [근거와 반론](review-103.md) · [원전과 실측](sources-103.md)

첫 질문은 기존 검토표의 운영 결정이다. 두 번째 질문은 현장에서 다른 판단을 내리기 쉬운 상황을 다룬다. 두 언어의 핵심 요점에서 같은 다음 행동을 찾을 수 있는지 살필 때 쓴다.

1. 한 언어의 원고와 질문만 읽고, 무엇을 누구에게 확인할지와 어떤 결과가 나오면 결정을 바꿀지 적는다.
2. 다른 언어에서도 같은 조건과 행동이 나오는지 확인한다. 실습의 수치가 실제 운영 환경의 보장으로 읽히는지도 살핀다.
3. 결론이 갈리면 해당 문장과 근거를 다시 확인한다. 권한, 경계 시각, 분모, 예외 조건 중 어느 항목에서 판단이 갈렸는지 기록한다.

마지막 열은 편집 검토용 예상 답변이다. 독자 응답이나 이해도 측정 결과는 수집하지 않았다. 실습에서 제시한 피해와 위반은 해당 시나리오에 한정한다.

## 먼저 확인할 사례

- **수집 03** [확인 응답 실험](../../labs/editorial-103/delivery/README.ko.md)에서 정상 종료와 의도적으로 응답을 늦춘 경우를 분리한다. 과거 실행의 원인을 새 실험만으로 소급해 확정하지 않는다.
- **데이터 04** [ECH 측정](../../labs/editorial-103/ech/README.ko.md)에서는 노드에 분산된 쓰기와 실제 처리량을 따로 비교한다. 검색은 동시 처리량과 개별 요청 지연을 별도로 본다.
- **이상 탐지 09** [정밀도 실험](../../labs/editorial-103/rounding/README.ko.md)에서 0.8144와 0.8145를 바로 백분율로 반올림하면 둘 다 81이다. 먼저 천분의 일로 반올림해 저장하면 81과 82로 갈린다. 이 차이만으로 생산 이상을 판정할 수 없다.
- **접근 통제 01** 직원의 실제 로그인 정보를 쓰지 않고 동일 권한을 부여한 시험 계정으로 허용 문서와 제외 문서를 각각 조회한다.

## 보안

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) | 조사량을 줄인 대가로 놓칠 피해는 얼마인가? | 최근 열람 흔적이 없는 반출을 빼면 오탐만 줄어들까요? | 15분 조건으로 줄어든 조사 네 건은 모두 실제 피해였다. 승인 범위를 벗어난 전송은 열람 기록 없이도 조사한다. |
| 02 [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 한 곳만 바꾼다면 어느 잔여 경로를 용인할까? | 공통 서비스 한 곳을 고치면 예약 발송과 다른 반출 경로를 모두 막나요? | 발송 시점의 승인 유효성을 경로별로 시험한다. 공통 서비스를 거치지 않는 경로의 잔여 위험을 따로 결정한다. |
| 03 [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | 이미 읽힌 정보의 피해와 예방 중 어느 것이 급한가? | 여러 곳을 경유한 정기 보고와 직접 조회한 지원 계정 중 무엇부터 볼까요? | 경유 횟수보다 담당 범위를 벗어난 실제 조회부터 확인한다. 반환된 자료가 불명확하면 노출량은 확정하지 않는다. |
| 04 [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | 계약 종료 뒤 결산을 누가 인계받는가? | 이관 결재가 났으니 전임자 세션으로 결산을 마쳐도 되나요? | 기존 세션과 예약 작업의 실행 주체를 확인한다. 전임자 접근은 거절하고 인계받은 주체로 업무가 되는지 시험한다. |
| 05 [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 외부 전송을 승인할 사람은 누구인가? | 사내 사본을 만들 수 있으면 같은 파일을 외부 감사인에게 보내도 되나요? | 외부 반출 승인에서 수신처와 자료 버전을 대조한다. 내부 저장 권한만 있으면 발송을 보류한다. |
| 06 [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 후속 처리된 주문의 정정 비용은 누가 부담하는가? | 거절 응답을 반환한 주문도 사후 정정이 필요한가요? | 실제 저장된 주문과 후속 처리 여부를 확인한다. 한도 초과를 허용한 주문과 거절 후 저장된 주문을 따로 센다. |
| 07 [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약까지 다시 시키는 비용이 필요한가? | 요약이 끝난 뒤 발송 요청만 거절할 수 있나요? | 직원 권한과 이번 위임 범위를 따로 확인한다. 요약이 유효하면 유지하고 위임받지 않은 발송만 멈춘다. |
| 08 [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | 조사 중복을 어떻게 줄일까? | 두 기록의 시각이 가깝다면 한 사건으로 묶어야 하나요? | 시간만으로 연결하지 않는다. 전송 기록 자체가 위반을 입증하면 조사를 시작하고 동일 전송의 중복 집계를 피한다. |
| 09 [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | 정상 출장자까지 계정을 중지해야 하는가? | 익숙한 기기에서 발생한 다른 지점 자료 열람은 제외할까요? | 실제 조회가 승인 범위 안인지 확인한다. 권한 변경과 조회를 같은 세션으로 연결할 근거도 따로 확인한다. |
| 10 [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | 야간 경보 감소가 정상화의 증거인가? | 야간 계정의 경보를 통째로 제외해도 될까요? | 작업 번호와 수신처를 승인 기록과 함께 맞춘다. 줄어든 경보 가운데 실제 위반이 섞이면 예외를 좁힌다. |
| 11 [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 분할 전송의 노출 규모를 얼마로 보고할까? | 30건씩 네 번이면 노출 자료가 항상 120건인가요? | 수신처별 고유 자료를 세면 같은 30건의 반복과 서로 다른 120건을 구분할 수 있다. 시도 횟수는 따로 남긴다. |
| 12 [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 경보 지연의 책임을 어느 단계에서 확인할까? | 나중에 원본이 모두 검색되면 규칙 실행 당시에도 보였다고 할 수 있나요? | 원본 번호와 검색 결과를 맞추고 실행 시점의 검색 가능 여부를 확인한다. 중복과 늦은 도착을 구별한다. |
| 13 [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 승인 장애 중 지급을 얼마나 보류할 수 있나? | 승인 서비스가 멈추면 모든 업무에 같은 예외를 적용하나요? | 유효한 대체 증명이 있는 잔액 조회만 허용하고 지급은 보류한다. 장애 시작과 종료 경계도 확인한다. |
| 14 [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 재승인한 파일로 실제 전송되었나? | 승인한 파일과 이름이 같으면 대기열에 있는 사본도 보낼 수 있나요? | 실제 사본의 버전을 승인본과 전송 직전에 대조한다. 불일치하면 대기 중인 전송을 멈춘다. |
| 15 [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | 결산을 중단하지 않고 권한을 줄일 수 있는가? | 매일 쓰는 권한부터 남기고 분기 권한은 회수할까요? | 업무 소속을 먼저 확인하고 권한을 뺀 상태에서 결산을 시험한다. 중단된다면 대체 방안을 마련한 뒤 회수한다. |
| 16 [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | 미실시와 수신 누락을 누가 각각 해결하는가? | 기법 연결이 여덟 개면 여덟 가지 행위를 탐지한 건가요? | 대상 행위 여섯 개, 시험한 다섯 개, 실제 수신한 두 개를 구분한다. 미실시와 미수신의 후속 조치를 나눈다. |
| 17 [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 분기 탐지율로 어느 범위까지 책임질 수 있는가? | 95%라는 수치를 실행한 시험 전체에 써도 되나요? | 수신 여부가 확인된 20건 중 19건이라는 분모를 밝힌다. 총 25건 중 미확인 다섯 건을 따로 표시한다. |
| 18 [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 문서 발행자에게 발송 지시권도 있는가? | 출처가 확인된 계약서의 발송 지시도 따라야 하나요? | 문서 출처와 직원의 위임 범위를 따로 검증한다. 요약만 맡겼다면 문서 안의 발송 요청은 거절한다. |
| 19 [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 승인자가 일괄 발송 위험을 인지했는가? | 승인 뒤 실행자의 권한만 회수되면 기존 결재로 발송할 수 있나요? | 발송 직전 권한을 다시 확인한다. 권한이 사라지면 거절하고 단건이 일괄 발송으로 바뀌었는지도 대조한다. |
| 20 [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 회수 가능한 지급을 차단 실적으로 셀까? | 같은 지급 경보를 받았는데 어느 건을 차단 실적으로 보고하죠? | 원장에서 결재 대기와 송금 완료를 구분한다. 완료된 지급은 회수 대상으로 넘기고 사전 차단에 넣지 않는다. |
| 21 [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 추가 차단이 오차단 비용을 상쇄할까? | 장치를 하나 더 두면 실제로 얻고 잃는 것이 뭔가요? | 추가 실습에서는 위반 한 건을 더 막으면서 정상 전송 한 건도 중단했다. 같은 입력에 다른 결론이 필요한 사례를 비교한다. |
| 22 [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 지점 간 열람과 정상 보고를 모두 보장했나? | 직접 연결이 막혔으면 다른 지점 자료도 보호됐다고 봐도 되나요? | 허용된 보고서 서비스에서 담당 지점과 타 지점 자료를 각각 요청한다. 정상 보고와 무단 열람 차단을 함께 확인한다. |
| 23 [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | 두 명의 승인자를 실제로 확보했나? | 계정 ID가 다르면 두 사람이 결재한 걸까요? | 기안 시점과 승인 시점의 실제 사용자를 확인한다. 한 사람이 계정을 나눠 썼다면 독립된 승인으로 세지 않는다. |
| 24 [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | 정산 계정의 운영 인계를 언제 승인할까? | 어제도 쓴 계정이면 담당자 인계가 끝난 걸까요? | 이전 인증 정보가 거부되는지 확인하고 새 담당자가 분기 작업을 수행할 수 있는지 따로 시험한다. |
| 25 [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | 진행 중인 복구와 새 변경의 승인자가 같은가? | 21시 59분에 연 세션으로 22시 정각에 새 변경을 해도 되나요? | 권한 종료 시각부터 새 명령과 재시도는 거절한다. 이미 승인받아 진행 중인 복구와 구분한다. |
| 26 [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 보고 범위를 열람과 재공유까지 넓힐 수 있는가? | 송신 성공 표시가 없으면 외부 저장도 없었다고 보고해도 되나요? | 해당 전송과 버전이 일치하는 수신처 기록을 확인한다. 저장, 열람, 재공유는 각각 입증된 범위만 보고한다. |
| 27 [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 승인된 인수인계까지 중지할 근거가 있는가? | 퇴직 예정자만 조사하면 같은 반출을 놓칠 수 있나요? | 개인 주소로 보낸 동일 행위를 재직 여부와 무관하게 확인한다. 승인된 인수인계는 별도 근거로 판단한다. |
| 28 [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 오탐 조사 부담을 줄이면 어떤 피해가 감춰지는가? | 두 시스템이 모두 경보를 낸 사건만 보면 어떤 피해가 빠지나요? | 한쪽만 울린 사건도 조사한다. 두 번째 경보가 오탐인 G와 기록 일부가 빠진 실제 위반 H를 원장으로 구분한다. |
| 29 [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 재위임이 요청 범위를 넓힐 수 있는가? | 마지막 도구가 할 수 있는 일이라면 최초 요청 범위까지 실행해도 되나요? | 중간 위임에서 범위가 줄거나 취소됐는지 확인한다. 마지막 실행자의 권한만으로 범위를 다시 넓히지 않는다. |
| 30 [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 고객에게 한 번만 환불됐다고 답할 수 있나? | 에이전트와 도구가 모두 성공이라고 했는데 환불을 다시 눌러도 될까요? | 같은 요청 번호로 실제 환불 건수와 금액을 확인한다. 첫 요청의 결과가 불분명하면 재시도를 보류한다. |
| 31 [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | 한 달간 조용했던 룰을 폐기할 수 있나? | 한 달간 조용한 규칙과 고장 난 규칙을 어떻게 구별하나요? | 정상 한 건과 위반 한 건을 재생한다. 필드 수정 후 탐지가 돌아와도 이전 감시 공백은 별도 조사한다. |
| 32 [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 보완 절차 없는 예외를 유지할 수 있나? | 만료까지 사흘이 남았는데 오늘은 왜 예외를 쓸 수 없나요? | 약속한 전날 대조 작업의 이행을 확인한다. 수행하지 않았다면 오늘 반출은 기본 승인 절차로 돌린다. |
| 33 [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 누가 남은 사본의 위험을 수용할까? | 공유 링크를 닫은 여섯 건을 모두 종결해도 될까요? | 다운로드된 사본과 전달 경로, 제거 책임자를 확인한다. 실습에서 확인한 범위의 조치를 끝낸 건은 두 건이다. |
| 34 [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 중지 확인만으로 언제 종결할 수 있는가? | 에이전트를 멈추고 대기열이 비었는데 실행이 남아 있을 수 있나요? | 작업자가 이미 가져간 요청을 추적한다. 중지 이후의 실제 처리와 그 사이 노출 여부까지 확인한다. |
| 35 [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 영업을 다시 열 수 있는가? | 복원한 잔액이 80으로 같아도 거래 재개를 미룰 이유가 있나요? | 거래별로 +100과 −20이 +90과 −10으로 바뀌어도 합계가 같다. 마감 명세의 거래 번호별 금액을 대조한다. |
| 36 [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 분기 전체에 대한 의견을 낼 근거가 있는가? | 같은 금액을 승인하고 저장한 두 주문은 같은 결론을 내려도 되나요? | 주문별로 처리 당시 적용한 한도와 승인, 저장 기록을 연결한다. 한 주문의 증거로 다른 주문의 공백을 메우지 않는다. |

## 접근 통제

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/access/01-roles-and-spaces.md) · [영](../../src/content/docs/en/access/01-roles-and-spaces.md) | 인사 이동 때 이전 부서 열람을 언제 종료할까? | 이전 부서의 대시보드가 사라지면 접근도 끊긴 건가요? | 이동 후 모든 역할을 부여한 테스트 계정으로 양쪽 문서를 조회한다. 이전 부서 문서가 보이면 역할 매핑을 다시 본다. |
| 02 [한](../../src/content/docs/access/02-dls-fls.md) · [영](../../src/content/docs/en/access/02-dls-fls.md) | 성능 이득 때문에 급여 노출을 감수할 수 있는가? | 다른 팀 문서는 안 보이는데 우리 팀 급여는 그대로 보입니다. 통과인가요? | 문서 제한과 필드 제한을 따로 판정한다. 전체 역할을 합친 상태에서 급여가 노출되면 승인을 보류한다. |
| 03 [한](../../src/content/docs/access/03-audit-log.md) · [영](../../src/content/docs/en/access/03-audit-log.md) | 본문 수집의 민감정보 비용을 감당할 수 있는가? | 검색 허용 이벤트 두 건으로 어떤 문서를 읽었는지 알 수 있나요? | 결과가 0건이어도 두 건이 남았다. 동일 요청의 응답에서 문서 ID를 확인할 수 없으면 반환 여부는 미확인이다. |
| 04 [한](../../src/content/docs/access/04-api-keys.md) · [영](../../src/content/docs/en/access/04-api-keys.md) | 권한 회수와 업무 중단 중 어느 위험이 큰가? | 새 키로 수동 조회가 됩니다. 이전 키를 지워도 될까요? | 정기 인계라면 새 키로 예약 작업 한 주기를 확인하고 이전 키를 무효화한다. 이전 키로 접근이 거부되는지까지 본다. |
| 05 [한](../../src/content/docs/access/05-security-review.md) · [영](../../src/content/docs/en/access/05-security-review.md) | 전송 근거를 못 내는 기능을 승인할 것인가? | 인증에 성공했으니 외부 AI에 보내는 필드 목록도 확정할 수 있나요? | 전송 내용과 처리 위치를 보여 주는 기록을 연동 담당자에게 요청한다. 증거가 없는 항목은 승인하지 않는다. |

## 변경 관리

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/change/01-change-map.md) · [영](../../src/content/docs/en/change/01-change-map.md) | 원본 없는 변경을 허용할 것인가? | 클러스터 설정만 내보내면 대시보드도 되살릴 수 있나요? | 변경할 자산마다 복구 원본을 따로 지정하고 시험 복구가 안 된 자산은 변경을 미룬다. |
| 02 [한](../../src/content/docs/change/02-change-process.md) · [영](../../src/content/docs/en/change/02-change-process.md) | 관찰 당직을 언제 해제할까? | 템플릿을 바꾼 뒤 오류가 없습니다. 배포를 확대해도 될까요? | 새 인덱스에 처음 쓰이는 시점까지 관찰한다. 롤오버 후 새 세대의 적재 오류를 평소와 비교한다. |
| 03 [한](../../src/content/docs/change/03-managed-assets.md) · [영](../../src/content/docs/en/change/03-managed-assets.md) | 마스킹 확인 전에 재개 가능한가? | 업데이트 뒤 마스킹 필드만 사라졌다면 어디부터 볼까요? | 전후에 같은 이벤트를 넣어 사용자 정의 변환이 호출되는지 확인한다. 관리 대상 파이프라인에만 둔 변경인지 살핀다. |
| 04 [한](../../src/content/docs/change/04-data-definitions.md) · [영](../../src/content/docs/en/change/04-data-definitions.md) | 오류가 나면 어느 설정을 먼저 되돌릴까? | 롤오버 직전 문서만 실패했다면 새 파이프라인을 되돌릴까요? | 양쪽 세대에 같은 문서를 넣고 변환 결과와 각 매핑을 대조한 뒤 되돌릴 대상을 정한다. |
| 05 [한](../../src/content/docs/change/05-kibana-objects.md) · [영](../../src/content/docs/en/change/05-kibana-objects.md) | 알림이 도착하기 전에 전환할 수 있는가? | 규칙을 옮긴 뒤 시험 경보가 생겼는데 당직자가 못 받았습니다. 끝난 건가요? | 실행 이력과 참조 ID, 전송 대상을 대조한다. 대상 환경에서 수신하기 전까지 이관은 미완료다. |
| 06 [한](../../src/content/docs/change/06-dashboards-as-code.md) · [영](../../src/content/docs/en/change/06-dashboards-as-code.md) | 운영에서 직접 고친 내용을 덮어써도 되는가? | 대시보드가 열리는데 운영 데이터가 맞는지 어떻게 알죠? | 운영에서만 식별할 수 있는 기준 문서를 찾는다. 없으면 데이터 뷰 참조와 Git 변경분을 확인한다. |
| 07 [한](../../src/content/docs/change/07-cluster-config.md) · [영](../../src/content/docs/en/change/07-cluster-config.md) | 작업 시간 단축을 위해 동시 교체할까? | 첫 노드가 돌아왔는데 바로 다음 노드를 내려도 될까요? | 다음 노드를 뺀 상태의 투표 가능 노드와 샤드 수용 공간을 계산한다. 부족하면 복구부터 기다린다. |
| 08 [한](../../src/content/docs/change/08-major-upgrade.md) · [영](../../src/content/docs/en/change/08-major-upgrade.md) | 재입력 불가능한 쓰기를 언제 멈출까? | 스냅샷 성공 표시만으로 이전 버전 복귀가 보장되나요? | 업그레이드 전 스냅샷을 호환 클러스터에 복원한다. 대표 업무 조회가 실패하면 전환을 미룬다. |
| 09 [한](../../src/content/docs/change/09-security-advisory.md) · [영](../../src/content/docs/en/change/09-security-advisory.md) | 긴급 중단을 정당화할 근거가 충분한가? | 제품 버전이 같은 두 노드에 JDK 공지를 똑같이 적용하면 될까요? | 노드별로 실행 중인 런타임을 공지 조건과 대조한다. 확인하지 못한 노드는 영향 범위에서 빼지 않는다. |
| 10 [한](../../src/content/docs/change/10-data-migration.md) · [영](../../src/content/docs/en/change/10-data-migration.md) | 차이가 남은 채 원본 쓰기를 끊을까? | 문서 수가 같은데 매출 합계가 달라졌습니다. 어느 쪽을 믿죠? | 전환을 보류하고 같은 시간 범위와 필드 타입으로 맞춘 뒤 양쪽에 같은 업무 질의를 실행한다. |
| 11 [한](../../src/content/docs/change/11-upgrade-95-96.md) · [영](../../src/content/docs/en/change/11-upgrade-95-96.md) | 전환 승인 전에 어떤 업무를 시험할까? | 지원 중단 예정 항목이 비었는데 무엇을 더 확인하나요? | 실제 템플릿의 롤오버와 파이프라인 등록, 벡터 조회를 시험한다. 기존 클라이언트가 결과를 처리하지 못하면 전환을 미룬다. |

## 데이터 설계

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/data/01-segments.md) · [영](../../src/content/docs/en/data/01-segments.md) | 검색 지연을 줄이려다 쓰기 비용을 늘릴까? | 새 문서가 검색되는데 지운 문서의 디스크 공간은 왜 그대로인가요? | 새 문서가 보이는 시점과 이전 파일이 사라지는 시점을 구분한다. 병합 진행 상황과 파일을 참조 중인 작업을 확인한다. |
| 02 [한](../../src/content/docs/data/02-merge-and-force-merge.md) · [영](../../src/content/docs/en/data/02-merge-and-force-merge.md) | 임시 공간을 확보하고도 작업할 이득이 있는가? | 평균 검색 시간이 줄었는데도 병합을 미룰 이유가 있나요? | 첫 시험의 p99는 7ms에서 8ms로 늘었다. 쓰기가 끝났는지, 여유 공간과 목표 지연을 충족하는지 따로 본다. |
| 03 [한](../../src/content/docs/data/03-storage-footprint.md) · [영](../../src/content/docs/en/data/03-storage-footprint.md) | 보관비 절감이 원문 재구성 비용보다 큰가? | 이미 압축을 쓰는데 저장량이 64.8% 줄 거라고 예산에 반영해도 될까요? | 같은 표본도 std-bc 기준 절감률은 44.8%였다. 현재 코덱을 기준으로 다시 재고 원문을 쓰는 작업도 시험한다. |
| 04 [한](../../src/content/docs/data/04-shards-and-bulk.md) · [영](../../src/content/docs/en/data/04-shards-and-bulk.md) | 배치 대기를 늘려도 처리량 이득이 있는가? | 프라이머리를 세 개로 늘렸는데 세 노드가 모두 쓰기를 맡았는지 어떻게 알죠? | 샤드별 색인 건수를 노드 배치와 연결한다. 분산이 확인돼도 CPU와 디스크 대기, 일괄 요청의 지연을 함께 본다. |
| 05 [한](../../src/content/docs/data/05-tiers-and-retention.md) · [영](../../src/content/docs/en/data/05-tiers-and-retention.md) | 비용 절감 때문에 탐지 마감 시각을 넘겨도 되는가? | 두 번째 검색부터 빨라지면 이전을 승인해도 될까요? | 캐시가 채워지기 전 실제 탐지 규칙의 첫 실행을 재고 마감 시각을 넘기면 배치를 다시 정한다. |
| 06 [한](../../src/content/docs/data/06-mappings-and-fields.md) · [영](../../src/content/docs/en/data/06-mappings-and-fields.md) | 수집 지속을 위해 일부 검색 누락을 허용할까? | 필드 한도를 늘려도 계속 찬다면 어디를 고쳐야 하나요? | 입력값이 필드 이름이 되는지 원문과 매핑을 비교한다. 구조를 고친 뒤 기존 누락 필드를 실제로 검색해 본다. |
| 07 [한](../../src/content/docs/data/07-time-series.md) · [영](../../src/content/docs/en/data/07-time-series.md) | 얼마나 오래 지연된 값을 받아야 하는가? | 측정값을 10에서 25로 바꿨는데 왜 다시 409인가요? | 같은 시각과 차원 조합인지 원본과 대조한다. 다른 장치의 201과 비교하고 쓰기 가능 시간도 확인한다. |

## 알림

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/detection/01-trustworthy-alerting.md) · [영](../../src/content/docs/en/detection/01-trustworthy-alerting.md) | 통지 경로가 복구될 때까지 누가 감시하는가? | 마지막 이벤트는 보이는데 호출이 없었습니다. 누구에게 넘겨야 하죠? | 동일 이벤트를 수집, 규칙 실행, 통지 순으로 추적한다. 확인하지 못한 구간과 마지막 확인 시각을 인계한다. |
| 02 [한](../../src/content/docs/detection/02-universal-alerting.md) · [영](../../src/content/docs/en/detection/02-universal-alerting.md) | 중복 통지 비용을 언제부터 감수하지 않을까? | 이전 규칙과 경보 상태가 같은데 통지가 두 배면 전환해도 되나요? | 중단부터 복구까지 상태 전환과 실제 수신 기록을 맞춘다. 합계만으로 중복을 판정할 수 없다. 필수 통지가 확인될 때까지 기존 규칙을 유지한다. |
| 03 [한](../../src/content/docs/detection/03-silencing.md) · [영](../../src/content/docs/en/detection/03-silencing.md) | 점검과 무관한 서비스의 통지를 누가 보장할까? | 점검이 끝나면 이미 열린 경보도 다시 울리나요? | 계속 열린 경보와 새 경보를 따로 시험한다. 수신하지 못한 구간은 별도 인계를 정한다. |

## 수집

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/ingest/01-choose-collector.md) · [영](../../src/content/docs/en/ingest/01-choose-collector.md) | 버퍼를 한 단계 더 운영할 가치가 있는가? | 중간 버퍼를 추가하면 그 앞에서 사라진 이벤트도 살릴 수 있나요? | 출력 중단과 재개 후 빠진 순번을 찾는다. 송신자가 다시 보낼 수 없는 구간이면 버퍼 위치부터 재검토한다. |
| 02 [한](../../src/content/docs/ingest/02-where-to-parse.md) · [영](../../src/content/docs/en/ingest/02-where-to-parse.md) | 불완전한 문서를 허용할까 격리할까? | 문서가 보이는데 특정 필드로 찾을 수 없다면 적재 성공인가요? | 문서 거부와 필드 누락을 구분한다. 처음 달라진 단계를 고친 뒤 같은 입력을 재처리하고 필드 검색까지 확인한다. |
| 03 [한](../../src/content/docs/ingest/03-no-gap-ingest.md) · [영](../../src/content/docs/en/ingest/03-no-gap-ingest.md) | 다음 수집기 교체를 언제 시작할까? | 저장 건수가 송신보다 130건 많으면 평소에도 중복된다고 봐야 할까요? | 송신 목록에는 있지만 저장소에 없는 순번을 먼저 찾는다. 정상 종료 10회와 응답 지연 실험을 구분하고 반복된 순번, 응답 시점, 재전송 때의 문서 키를 대조한다. |
| 04 [한](../../src/content/docs/ingest/04-syslog-udp.md) · [영](../../src/content/docs/en/ingest/04-syslog-udp.md) | 송신 원장이 없을 때 수집률을 보고할 수 있는가? | 수신기에서 누락이 없으면 UDP 손실률은 0%인가요? | 같은 시간대의 송신 기록과 커널 드롭, 수집기 입력을 비교한다. 송신 분모가 없으면 전체 손실률을 내지 않는다. |
| 05 [한](../../src/content/docs/ingest/05-count-reconciliation.md) · [영](../../src/content/docs/en/ingest/05-count-reconciliation.md) | 대사 완료를 선언할 수 있는가? | 열 건을 보내고 열 건을 찾았는데 무엇을 더 맞춰야 하죠? | 4번이 세 번이면 1번과 10번이 없어도 합계가 맞는다. 재처리 후 송신 순번 열 개를 각각 확인한다. |
| 06 [한](../../src/content/docs/ingest/06-flow-dashboard.md) · [영](../../src/content/docs/en/ingest/06-flow-dashboard.md) | 어느 구간에 먼저 증설 비용을 쓸까? | 처리량이 떨어지고 입력도 줄면 수집기를 늘려야 할까요? | 송신량부터 확인한다. 입력이 일정한데 대기열이 커질 때는 하위 단계의 지연을 먼저 조사한다. |
| 07 [한](../../src/content/docs/ingest/07-collector-sizing.md) · [영](../../src/content/docs/en/ingest/07-collector-sizing.md) | 몇 시간의 전송 중단을 감당할까? | 평균 CPU가 높으면 같은 양을 처리하는 비용도 커지나요? | 같은 건수를 처리한 총 CPU 시간을 비교한다. 중단 중 필요한 공간은 직렬화된 바이트로 따로 계산한다. |
| 08 [한](../../src/content/docs/ingest/08-fleet-at-scale.md) · [영](../../src/content/docs/en/ingest/08-fleet-at-scale.md) | 정책 확대를 중지할 시점은 언제인가? | Agent가 정상인데 새 이벤트가 안 보입니다. 확대해도 될까요? | 배포를 멈추고 시험 그룹의 실제 수집량과 출력 경로를 확인한다. 관리 연결만으로 성공 처리하지 않는다. |

## 이상 탐지

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/ml/anomaly-detection/01-job-design.md) · [영](../../src/content/docs/en/ml/anomaly-detection/01-job-design.md) | 누구의 기준에서 벗어나야 조사할까? | 전체로는 평소 수준인데 한 고객만 급증하면 어떤 기준이 맞나요? | 같은 사건을 집단 기준과 개별 기준으로 재생한다. 조사하려는 대상을 다른 집단과 비교한 설계는 제외한다. |
| 02 [한](../../src/content/docs/ml/anomaly-detection/02-bucket-span-and-data.md) · [영](../../src/content/docs/en/ml/anomaly-detection/02-bucket-span-and-data.md) | 탐지 지연을 얼마나 허용할까? | 구간을 줄인 뒤 빈 버킷이 늘었습니다. 이상이 사라진 건가요? | 실제 도착 시각과 구간별 건수를 맞춘다. 늦은 입력이면 데이터피드 지연을 먼저 조정한다. |
| 03 [한](../../src/content/docs/ml/anomaly-detection/03-memory-and-scale.md) · [영](../../src/content/docs/en/ml/anomaly-detection/03-memory-and-scale.md) | 예산 안에서 어느 단위까지 분리할까? | 작업 수는 그대로인데 메모리가 모자랍니다. 무엇이 늘었을까요? | 분할 필드의 고유값 수와 실제 모델 사용량을 비교한다. 모델 일부가 정리된다면 분할 기준과 한도를 다시 본다. |
| 04 [한](../../src/content/docs/ml/anomaly-detection/04-reading-results.md) · [영](../../src/content/docs/en/ml/anomaly-detection/04-reading-results.md) | 어느 시점의 점수로 대응을 평가할까? | 어제 알림의 점수가 오늘 낮아졌으면 어제 대응이 잘못됐나요? | 조사 당시 점수와 해당 구간의 관측값을 기록에서 대조한다. 나중에 다시 계산된 점수만으로 당시 결정을 뒤집지 않는다. |
| 05 [한](../../src/content/docs/ml/anomaly-detection/05-noise-and-exceptions.md) · [영](../../src/content/docs/en/ml/anomaly-detection/05-noise-and-exceptions.md) | 점검 중 다른 장애를 놓쳐도 되는가? | 정기 점검의 특정 값만 빼려다 같은 시간의 다른 이상도 빠질까요? | 값에 대한 예외와 시간대 예외를 따로 재생한다. 필요한 탐지가 사라지면 예외 범위를 줄인다. |
| 06 [한](../../src/content/docs/ml/anomaly-detection/06-operations.md) · [영](../../src/content/docs/en/ml/anomaly-detection/06-operations.md) | 감시 공백을 언제부터 보고할까? | 한 시간 동안 이상 점수가 없습니다. 정상이라고 보고할까요? | 마지막으로 처리한 시각을 입력 기록과 비교한다. 처리하지 않은 시간은 감시 공백으로 남긴다. |
| 07 [한](../../src/content/docs/ml/anomaly-detection/07-scenarios.md) · [영](../../src/content/docs/en/ml/anomaly-detection/07-scenarios.md) | 기본 설정으로 감시를 시작할 수 있는가? | 기본 작업이 알려진 사건을 못 찾았다면 임계값부터 낮출까요? | 탐지기가 실제 무엇을 세는지 확인한다. 전체 집계에 개별 변화가 묻혔다면 집계 단위나 분할 필드를 바꿔 시험한다. |
| 08 [한](../../src/content/docs/ml/anomaly-detection/08-hands-on-lab.md) · [영](../../src/content/docs/en/ml/anomaly-detection/08-hands-on-lab.md) | 어느 예외를 운영 후보로 남길까? | 규칙과 캘린더 중 어느 쪽 때문에 통지가 줄었나요? | 예외 없는 결과를 보관하고 같은 구간에 예외를 하나씩 적용한다. 분석 결과와 실제 통지 변화를 구별한다. |
| 09 [한](../../src/content/docs/ml/anomaly-detection/09-manufacturing-aiops.md) · [영](../../src/content/docs/en/ml/anomaly-detection/09-manufacturing-aiops.md) | 설비에 영향을 주는 조치를 누가 승인할까? | 점수가 높고 생산 지표가 한 칸 바뀌면 자동 정지해도 되나요? | 원시값과 반올림 단계를 확인하고 MES, APM, 호스트 기록을 맞춘다. 근거가 엇갈리면 현장 책임자에게 넘긴다. |
| 10 [한](../../src/content/docs/ml/anomaly-detection/10-operating-loop.md) · [영](../../src/content/docs/en/ml/anomaly-detection/10-operating-loop.md) | 줄어든 조사량만큼 미탐 위험도 낮아졌는가? | 분석가의 조사량이 줄었으면 예외를 유지할까요? | 동일한 사건 판정 기준으로 전후를 채점한다. 놓친 피해가 늘었다면 예외를 거둔다. |
| 11 [한](../../src/content/docs/ml/anomaly-detection/11-many-jobs.md) · [영](../../src/content/docs/en/ml/anomaly-detection/11-many-jobs.md) | 증설과 순차 재개 중 무엇을 택할까? | 메모리가 남아 있는데 여러 작업이 대기합니다. 증설부터 할까요? | 한 번에 여는 수와 전체 작업 수, 메모리 제한을 구분한다. 순차 기동으로 풀리는지 먼저 시험한다. |

## 운영

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/operations/01-daily-checks.md) · [영](../../src/content/docs/en/operations/01-daily-checks.md) | 당직자를 호출할 만큼 영향이 있는가? | 힙 사용량이 한 번 높게 찍히면 당직자를 깨워야 하나요? | 상태 보고서의 서비스 영향과 시간에 따른 회복 여부를 대조한다. 회복되지 않는 노드를 우선 조사한다. |
| 02 [한](../../src/content/docs/operations/02-red-yellow.md) · [영](../../src/content/docs/en/operations/02-red-yellow.md) | 예비 사본 없이 정비를 계속할까? | 할당되지 않은 샤드 한 개가 조회와 정비에 각각 어떤 영향을 주나요? | 기본 샤드면 조회 영향을 확인한다. 복제본이면 추가 장애에 대비해 재할당 전까지 후속 정비를 보류한다. |
| 03 [한](../../src/content/docs/operations/03-node-failure-triage.md) · [영](../../src/content/docs/en/operations/03-node-failure-triage.md) | 재시작 반복 전에 어떤 증거를 보존할까? | 429 응답이 나왔으니 JVM이 죽은 건가요? | 프로세스 종료 시각을 시스템과 JVM, Elasticsearch 기록으로 맞춘다. 종료 근거가 없으면 요청 거부 경로를 조사한다. |
| 04 [한](../../src/content/docs/operations/04-disk-full.md) · [영](../../src/content/docs/en/operations/04-disk-full.md) | 언제부터 밀린 쓰기를 재개할까? | 조금 지웠는데 계속 쓰기가 막히면 차단부터 풀까요? | 이동할 노드의 공간과 실제 이동, 높은 워터마크 아래로 회복했는지 확인한 뒤 남은 차단을 조사한다. |
| 05 [한](../../src/content/docs/operations/05-slow-cluster.md) · [영](../../src/content/docs/en/operations/05-slow-cluster.md) | 전체 노드를 늘릴 근거가 있는가? | 평균 부하가 낮은데 간헐적으로 느리면 어느 노드를 봐야 하나요? | 대기열이 몰린 노드를 찾고 같은 시간의 실행 작업과 스레드를 대조한다. 반복해서 보이는 요청부터 좁힌다. |
| 06 [한](../../src/content/docs/operations/06-expensive-queries.md) · [영](../../src/content/docs/en/operations/06-expensive-queries.md) | 정상 보고서까지 금지할 것인가? | 큰 집계와 깊은 페이지 조회를 같은 정책으로 막아도 될까요? | 실행 중인 요청의 형태를 구분한다. 결과를 보존하는 대체 질의를 시험하고 지연이 그대로면 다른 원인을 찾는다. |
| 07 [한](../../src/content/docs/operations/07-unstable-cluster.md) · [영](../../src/content/docs/en/operations/07-unstable-cluster.md) | 불안정한 노드의 복귀를 허용할까? | 이탈한 노드가 재접속하면 네트워크 문제로 결론 내릴까요? | 당시 마스터의 이탈 사유와 연결 기록, 상태 반영 지연을 대조한다. 일치하지 않으면 원인을 다시 조사한다. |
| 08 [한](../../src/content/docs/operations/08-recoverability.md) · [영](../../src/content/docs/en/operations/08-recoverability.md) | 목표 복구 시간 안에 업무 검증까지 가능한가? | 복제본이 살아 있으면 어제 잘못 지운 데이터도 복구할 수 있나요? | 실제로 복원한 시점과 업무 재개까지 걸린 시간을 잰다. 허용 손실과 복구 시간 중 어느 쪽을 넘었는지 구분한다. |
| 09 [한](../../src/content/docs/operations/09-offline-diagnostics.md) · [영](../../src/content/docs/en/operations/09-offline-diagnostics.md) | 누가 어떤 항목의 반출을 승인할까? | 기록을 반출할 수 없을 때 무엇을 현장에서 확인해야 하나요? | 장애 시각과 내부 API 결과를 맞춘다. 결정적인 구간이 비면 다음 수집 대상을 남기고 추정을 원인으로 확정하지 않는다. |
| 10 [한](../../src/content/docs/operations/10-incident-runbook.md) · [영](../../src/content/docs/en/operations/10-incident-runbook.md) | 증거 확보 때문에 복구가 늦어질까? | 재시작이 급하면 어떤 기록부터 남기면 되나요? | 서비스 영향을 먼저 판단하고 가능한 범위에서 실행 중인 작업과 스레드를 보관한다. 완화 후 같은 업무 요청을 확인한다. |

## 검색과 AI

| 원고 | 첫 질문 | 후속 질문 | 판단을 가르는 확인 사항 |
|---|---|---|---|
| 01 [한](../../src/content/docs/search/01-query-languages.md) · [영](../../src/content/docs/en/search/01-query-languages.md) | 화면의 조건을 그대로 운영에 쓸 수 있는가? | 화면과 API가 같은 건수를 돌려주면 조건도 같은가요? | 같은 입력에 대한 문서 ID 집합을 비교한다. 차이가 나면 필드 타입과 분석된 토큰부터 확인한다. |
| 02 [한](../../src/content/docs/search/02-query-dsl.md) · [영](../../src/content/docs/en/search/02-query-dsl.md) | 추가 결과를 허용할 수 있는가? | 필터를 추가했는데 선택어가 하나도 없는 결과가 왜 나오나요? | 선택어가 필수라면 최소 일치 수를 1로 명시한다. 순위에만 반영하려는 조건과 구별한다. |
| 03 [한](../../src/content/docs/search/03-esql.md) · [영](../../src/content/docs/en/search/03-esql.md) | 빠른 쿼리로 바꿀 조건은 무엇인가? | 실행 시간이 짧아졌는데 반환 행도 줄었습니다. 최적화인가요? | 결과가 다르면 시간 비교를 중단한다. 필드 타입과 함수, 실행 계획을 대조하고 같은 행을 반환하게 한다. |
| 04 [한](../../src/content/docs/search/04-korean-analysis.md) · [영](../../src/content/docs/en/search/04-korean-analysis.md) | 부분 일치가 구문 검색 손실을 감수할 만큼 중요한가? | 새 문서는 검색되는데 같은 복합명사가 든 옛 문서는 왜 안 나오죠? | 색인과 검색 분석 결과를 비교한다. 색인 사전 변경 전 문서만 빠지면 재색인을 검토한다. |
| 05 [한](../../src/content/docs/search/05-synonyms.md) · [영](../../src/content/docs/en/search/05-synonyms.md) | 기존 표현의 누락을 감수할 수 있는가? | 새 동의어가 동작해도 기존 검색어를 다시 시험해야 하나요? | 새 표현과 유지할 표현을 같이 조회한다. 분석 결과가 맞으면 같은 질의를 요청 캐시만 우회해 비교한다. 기존 필수 질의가 계속 실패하면 배포를 멈춘다. |
| 06 [한](../../src/content/docs/search/06-retrieval-layer.md) · [영](../../src/content/docs/en/search/06-retrieval-layer.md) | 재정렬에 비용을 더 써야 하는가? | 정답이 첫 후보 목록에 없는데 재정렬 범위를 늘리면 될까요? | 키워드와 벡터 후보에서 정답 절을 찾는다. 양쪽 모두 빠졌다면 분할 방식과 필터를 먼저 검토한다. |
| 07 [한](../../src/content/docs/search/07-context-assembly.md) · [영](../../src/content/docs/en/search/07-context-assembly.md) | 민감 정보 없이 어떤 근거를 남길까? | 출처 문서가 맞아도 답변에서 예외 조건이 빠지는 이유는 뭔가요? | 열람 가능한 원문과 실제 모델 입력을 대조한다. 예외 절이 도착했다면 생성과 인용 연결을 확인한다. |
| 08 [한](../../src/content/docs/search/08-model-dependency.md) · [영](../../src/content/docs/en/search/08-model-dependency.md) | 재색인과 병행 운영 비용을 감수할까? | 새 모델의 벡터 차원이 같으면 질의 모델만 교체해도 될까요? | 별도 인덱스에서 문서와 질의 모델을 함께 바꿔 고정 질문을 채점한다. 핵심 결과가 밀리면 전환을 미룬다. |
| 09 [한](../../src/content/docs/search/09-agents-in-production.md) · [영](../../src/content/docs/en/search/09-agents-in-production.md) | 운영 인수 전에 무엇을 직접 실행할까? | 관리자 테스트가 성공했는데 정시 실행 이력조차 없으면 어디를 보죠? | 실행 주체의 권한과 예약 상태를 확인하고 예정 시각에 실제로 시작됐는지 대조한다. |
| 10 [한](../../src/content/docs/search/10-rag-evaluation.md) · [영](../../src/content/docs/en/search/10-rag-evaluation.md) | 몇 건의 변화로 배포를 멈출까? | 같은 답변의 점수가 낮아졌습니다. 서비스 품질이 떨어진 걸까요? | 동일한 답 36개에 대한 판정이 모델별 33개, 29개, 20개로 갈렸다. 사람의 판정과 대조해 채점기 변화부터 분리한다. |
| 11 [한](../../src/content/docs/search/11-agent-traces.md) · [영](../../src/content/docs/en/search/11-agent-traces.md) | 어떤 실패를 당직자에게 알릴까? | 도구 호출 기록이 없으면 호출 실패도 없었다고 봐도 될까요? | 호출 전에 인자가 거절될 수 있다. 대화 기록과 호출자 쪽 거부 기록을 함께 확인한다. |
| 12 [한](../../src/content/docs/search/12-context-metrics.md) · [영](../../src/content/docs/en/search/12-context-metrics.md) | 어느 단계의 점수로 배포를 결정할까? | 매뉴얼이 1위인데 승인 시간을 모릅니다. 순위를 다시 조정할까요? | 기본 4시간이라는 근거가 입력에 남았는지 확인한다. 빠졌으면 절 선택과 토큰 한도를, 남았으면 생성 단계를 본다. |
