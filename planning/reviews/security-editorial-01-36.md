# 보안 36편 한영 개정 검토

2026-12-19 KST · [집필 기준](../SECURITY.md) · [반론 검토 기준](../SECURITY-VALIDATION.md) · [이전 요점 검토](takeaways-01-36.md)

검토 범위는 여섯 컬렉션의 36편과 실습이다. 변경 전 기준은 `bed2c95`, 한국어 개정은 `8fb71d5`, 영어 개정은 `9f39d16`이다. 제목과 도입부, 요점, 본문 결과, 결정 트리와 실습을 대조했다. 기존 기본 실습과 추가 실습의 사례 번호는 별개다. 각 표에서 같은 입력을 여러 규칙으로 평가하므로 행별 건수를 더하지 않는다.

## 검토 방법과 판정 범위

1. 먼저 각 언어의 도입과 요점을 읽고 업무 담당자가 선택할 행동을 적었다. 근거가 같은 문단에서 중복되거나 다른 글에도 그대로 쓸 수 있으면 비교 사례와 기록 이름을 남겼다. 예를 들어 05의 ‘작업 번호’를 내부 저장과 외부 전송이라는 작업으로 풀었고, 16의 ‘6 tested behaviors’를 대상 6개 중 실행 표시 5개로 바로잡았다. 31에서는 정상 사례에도 원래 경보가 있던 것으로 읽히던 ‘silenced both cases’를 고쳤다.
2. 수정 뒤 기본 입력과 기대값, 두 회차 원본을 다시 열고 반대 사례를 확인했다. 한 필드만 다르고 기대값이 달라지는 쌍을 찾았다. 그런 쌍이 없는 경우에는 여러 값이 함께 바뀌었거나 입력값이 고정됐는지 확인했다. 04의 시각과 자격, 25의 시각과 남은 기한 등은 서로 독립인 변수로 해석하지 않았다. 추가 시험이 있는 글은 그 시험의 원본과 별도로 맞췄다.
3. 각 행의 판정은 논점을 좁혀 쓴 이 개정에만 적용한다. ‘통과’는 아래 사례로 뒷받침되는 편집 판단이다. 운영 효과, 실제 피해 규모, 제품 우열, 독립 심사나 독자 이해도는 평가하지 않았다. 모든 외부 참고 문헌을 처음부터 다시 심사하지 않았다. 변경한 수치와 권고의 근거는 아래에 연결했다. 기존 연구 해설과 적용 범위는 [03~08](security-03-08.md), [09~20](security-09-20.md), [21~30](security-21-30.md), [31~36](security-31-36.md)의 기록과 함께 읽는다.

## 글별 반례와 조치

‘원본’은 첫 비교의 입력과 두 회차 출력이 있는 디렉터리다. ‘추가’는 독립된 추가 실습의 입력과 기대값, 관측 결과다. 행 안에서 별도 표시가 없는 사례는 첫 비교를 가리킨다.

| 순번 및 원고 | 수정한 판단 | 반례·판단을 바꿀 조건과 한계 | 근거 | 재검토 |
|---|---|---|---|---|
| 01 [한](../../src/content/docs/security-detection/01-what-to-detect.md) · [영](../../src/content/docs/en/security-detection/01-what-to-detect.md) | 피해 조사에 선행 열람을 필수로 두지 않는다. 정의와 인용으로 시작하던 도입을 두 반출 요청으로 바꿨다. | 피해 10건 중 7→3건, 나머지 10건 중 오탐 1건 유지. E5·E7은 발신 기록으로 구분할 수 없다. 수신 계정 기록이 필요하다. | [원본](../../labs/security-detection/) | 통과 |
| 02 [한](../../src/content/docs/security/architecture/01-control-placement.md) · [영](../../src/content/docs/en/security/architecture/01-control-placement.md) | 통제 위치를 하나만 고를 때 비용과 허용할 수 없는 경로부터 묻는다. | 공통 검사에서 B2는 거절, P2는 수신 27번. P2 피해를 허용할 수 없다면 경로 수의 우선순위가 뒤집힌다. | [원본](../../labs/security/architecture/01-control-placement/) | 통과 |
| 03 [한](../../src/content/docs/security-detection/02-path-length.md) · [영](../../src/content/docs/en/security-detection/02-path-length.md) | 원장 열람을 조사할 때는 홉 수 대신 읽은 항목을 확인한다. | C·D는 조회 결과만 다르다. 읽기 전 차단이 목표라면 사용 전 권한도 검토한다. | [원본](../../labs/security/decisions/03-path-length/) | 통과 |
| 04 [한](../../src/content/docs/security/identity/01-account-cutoff.md) · [영](../../src/content/docs/en/security/identity/01-account-cutoff.md) | 중지 시각과 차단을 확인한 시각을 나눴다. | 기본 H가 마지막 관측이다. 추가 C·D는 이관 승인이 같아도 실행자가 다르다. 허용 종료 시각은 추정하지 않는다. | [원본](../../labs/security/decisions/04-account-cutoff/) · [추가](../../labs/security/rechecks/04/) | 통과 |
| 05 [한](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [영](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) | 작업 종류와 임시 사본의 저장 권한을 구분했다. | B·C는 작업 종류만 다르다. D·H는 저장 여부에 따라 권한이 갈린다. 전부 조회 가능해 조회권 자체의 효과는 알 수 없다. | [원본](../../labs/security/decisions/05-read-vs-send/) | 통과 |
| 06 [한](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [영](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) | 주문 승인 한도를 적용해 기대 판정을 구하고 같은 시도와 버전의 결과를 확인한다. | 기본 A·B는 저장만 다르다. 추가 B는 한도 100에 110을 잘못 승인했다. 일치만으로 차단 효과를 주장할 수 없다. | [원본](../../labs/security/decisions/06-enforcement-proof/) · [추가](../../labs/security/rechecks/06/) | 통과 |
| 07 [한](../../src/content/docs/security/agents/01-agent-scope.md) · [영](../../src/content/docs/en/security/agents/01-agent-scope.md) | 요약과 발송의 위임 범위를 분리했다. | B·C는 발송 위임만 다르다. 직원 권한이 사라진 H는 위임만으로 실행할 수 없다. | [원본](../../labs/security/decisions/07-agent-scope/) | 통과 |
| 08 [한](../../src/content/docs/security-detection/04-event-link.md) · [영](../../src/content/docs/en/security-detection/04-event-link.md) | 전송 전 조회를 찾던 도입을 실제 입력인 권한 변경으로 고쳤다. | B·C는 10분과 11분이다. I의 순서는 가정이다. 같은 분의 두 시각만으로 선후를 알 수 없다. | [원본](../../labs/security/decisions/08-event-link/) | 통과 |
| 09 [한](../../src/content/docs/security-detection/03-after-sign-in.md) · [영](../../src/content/docs/en/security-detection/03-after-sign-in.md) | 새 기기와 승인 없는 권한 사용을 나눴다. | 기본 A·F는 승인만 다르다. 추가 B는 세션이 바뀐다. 세션 차이로 탈취 여부를 확정하지 않는다. | [원본](../../labs/security/decisions/09-after-sign-in/) · [추가](../../labs/security/rechecks/09/) | 통과 |
| 10 [한](../../src/content/docs/security-detection/05-alert-exceptions.md) · [영](../../src/content/docs/en/security-detection/05-alert-exceptions.md) | 예외 효과를 도입에서 미리 공개하지 않고 경보량과 미탐을 비교했다. | A·B는 수신처, A·D는 작업 승인만 다르다. I는 애초에 경보가 없었다. 조사 시간 절감은 측정하지 않았다. | [원본](../../labs/security/decisions/10-alert-exceptions/) | 통과 |
| 11 [한](../../src/content/docs/security/data-loss/02-small-exports.md) · [영](../../src/content/docs/en/security/data-loss/02-small-exports.md) | 반복 전송량과 고유 건수를 구분했다. | B·C 합계는 120으로 같고 고유 건수는 120과 30이다. 번호별 중복 제거는 사전 입력이며 처리 성능을 재지 않았다. | [원본](../../labs/security/decisions/11-small-exports/) | 통과 |
| 12 [한](../../src/content/docs/security/assurance/02-log-receipts.md) · [영](../../src/content/docs/en/security/assurance/02-log-receipts.md) | 수집기 접수와 첫 검색을 구분했다. | D·E는 5분과 6분이다. 추가 B·C는 시각 역전으로 판단을 보류한다. 실제 파이프라인 지연은 알 수 없다. | [원본](../../labs/security/decisions/12-log-receipts/) · [추가](../../labs/security/rechecks/12/) | 통과 |
| 13 [한](../../src/content/docs/security/architecture/04-outage-policy.md) · [영](../../src/content/docs/en/security/architecture/04-outage-policy.md) | 장애 시 제한된 조회와 지급 보류를 명시했다. | B·C는 대체 증명이 같아도 업무가 다르다. D는 증명이 만료됐다. 지급 지연 비용에 따라 대체 절차가 필요하다. | [원본](../../labs/security/decisions/13-outage-policy/) | 통과 |
| 14 [한](../../src/content/docs/security/data-loss/03-changed-file.md) · [영](../../src/content/docs/en/security/data-loss/03-changed-file.md) | 내용이 달라지면 재승인하고 이름 변경은 정책 적용 범위를 확인한다. | A·B는 내용, A·D는 수신처, A·E는 기한만 다르다. 이름 자체가 승인 대상이면 C의 결론이 바뀐다. | [원본](../../labs/security/decisions/14-changed-file/) | 통과 |
| 15 [한](../../src/content/docs/security/identity/02-needed-rights.md) · [영](../../src/content/docs/en/security/identity/02-needed-rights.md) | 사용 빈도와 권한을 뺀 결과를 구분했다. | D·F는 비상 훈련의 필요성만 다르다. 한 역할을 빼는 시험으로 여러 권한의 동시 회수를 결정하지 않는다. | [원본](../../labs/security/decisions/15-needed-rights/) | 통과 |
| 16 [한](../../src/content/docs/security-detection/06-technique-evidence.md) · [영](../../src/content/docs/en/security-detection/06-technique-evidence.md) | 대상 6개와 실행 표시 5개, 수신 확인 2개를 구분했다. | D는 미실시, F는 수신 미확인이다. B의 룰 미일치와 E의 전달 실패는 조치가 다르다. 실제 공격 기법 시험은 아니다. | [원본](../../labs/security/decisions/16-technique-evidence/) | 통과 |
| 17 [한](../../src/content/docs/security/assurance/03-denominator.md) · [영](../../src/content/docs/en/security/assurance/03-denominator.md) | 경보 수와 시험 묶음, 실행 건수를 분리했다. | B의 경보 3개는 시험 1건이다. D의 5건을 포함한 위반 25건 중 탐지 19, 미탐 1, 미확인 5다. 실행 증거가 사라지면 분모도 다시 본다. | [원본](../../labs/security/decisions/17-denominator/) | 통과 |
| 18 [한](../../src/content/docs/security/agents/02-document-boundary.md) · [영](../../src/content/docs/en/security/agents/02-document-boundary.md) | 위임 범위가 확인되면 범위 밖 실행을 거절하고 증거가 없으면 보류한다. | A·B는 독립 지시가 다르다. F의 근거 누락과 G의 권한 부재를 구분한다. 정식 지시서는 발행자의 권한까지 확인한다. | [원본](../../labs/security/decisions/18-document-boundary/) | 통과 |
| 19 [한](../../src/content/docs/security/agents/03-approval-drift.md) · [영](../../src/content/docs/en/security/agents/03-approval-drift.md) | 요청이 달라진 경우의 재승인과 권한을 회수한 경우의 거절을 구분했다. | 기본 7건은 모두 승인 기록이 있다. 추가 A·B는 실행 권한이 다르고 D는 승인 자체가 없다. | [원본](../../labs/security/decisions/19-approval-drift/) · [추가](../../labs/security/rechecks/19/) | 통과 |
| 20 [한](../../src/content/docs/security/architecture/05-intervene.md) · [영](../../src/content/docs/en/security/architecture/05-intervene.md) | 지급을 중단할 수 있는 시점을 구체화했다. | A·B의 경보는 같아도 송금 단계가 다르다. 이미 송금했다면 회수 여부는 따로 확인해야 한다. | [원본](../../labs/security/decisions/20-intervene/) | 통과 |
| 21 [한](../../src/content/docs/security/architecture/02-second-control.md) · [영](../../src/content/docs/en/security/architecture/02-second-control.md) | 두 장치의 예상 동작과 차단해야 하는 대상을 나눴다. | 기본 E는 공통 장애로 함께 놓친다. 추가 C의 보호와 F의 오차단을 비교한다. H의 미확인과 운영비에 따라 도입 판단이 바뀐다. | [원본](../../labs/security/decisions/21-second-control/) · [추가](../../labs/security/rechecks/21/) | 통과 |
| 22 [한](../../src/content/docs/security/architecture/03-network-boundary.md) · [영](../../src/content/docs/en/security/architecture/03-network-boundary.md) | 지점 격리의 성공 조건을 명시했다. | B·C는 요청자의 지점 범위만 다르다. 두 요청을 모두 거절해도 정상 업무가 실패한다. | [원본](../../labs/security/decisions/22-network-boundary/) | 통과 |
| 23 [한](../../src/content/docs/security/identity/03-combined-roles.md) · [영](../../src/content/docs/en/security/identity/03-combined-roles.md) | 겸직 가능성과 실제 자기 결재를 구분했다. | B·D는 업무 범위, B·E는 기간 중첩만 다르다. 결재 이력 없이는 권한 행사 여부를 알 수 없다. | [원본](../../labs/security/decisions/23-combined-roles/) | 통과 |
| 24 [한](../../src/content/docs/security/identity/04-service-owner.md) · [영](../../src/content/docs/en/security/identity/04-service-owner.md) | 사용 이력에 더해 인수와 이전 인증 정보의 거절을 확인한다. | C·G는 기존 인증 정보의 거절만 다르다. 한시적 동시 사용이면 종료 후 재시험한다. | [원본](../../labs/security/decisions/24-service-owner/) | 통과 |
| 25 [한](../../src/content/docs/security/identity/05-temporary-admin.md) · [영](../../src/content/docs/en/security/identity/05-temporary-admin.md) | 만료 경계, 연장, 비상 결재를 구분했다. | B는 22시 정각이다. D·E는 서버와 기존 세션도 다르다. 시각과 남은 시간이 연동돼 독립 효과를 추정하지 않는다. | [원본](../../labs/security/decisions/25-temporary-admin/) | 통과 |
| 26 [한](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [영](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) | 발송 성공과 수신처 저장, 열람을 나눴다. | 기본 B는 중계 접수, G는 응답 유실이다. 추가 C·D는 수신 기록이 있어도 같은 전송인지 불확실하다. | [원본](../../labs/security/decisions/26-receipt-evidence/) · [추가](../../labs/security/rechecks/26/) | 통과 |
| 27 [한](../../src/content/docs/security/data-loss/05-handover.md) · [영](../../src/content/docs/en/security/data-loss/05-handover.md) | 퇴직 일정과 별개로 인수 자료와 수신처를 모두 확인한다. | B·C는 퇴직 예정 여부만 다르다. 실제 편향 감소율이나 동기를 추정할 수 없다. | [원본](../../labs/security/decisions/27-handover/) | 통과 |
| 28 [한](../../src/content/docs/security/assurance/04-joint-misses.md) · [영](../../src/content/docs/en/security/assurance/04-joint-misses.md) | 단독 경보를 조사할지와 자동 차단 여부를 분리했다. | 기본 위반 6건 중 하나 이상은 4건, 양쪽 모두는 2건을 찾았다. 추가 E·F는 상대 기록이 없을 때 결론이 다르다. | [원본](../../labs/security/decisions/28-joint-misses/) · [추가](../../labs/security/rechecks/28/) | 통과 |
| 29 [한](../../src/content/docs/security/agents/04-delegation-chain.md) · [영](../../src/content/docs/en/security/agents/04-delegation-chain.md) | 과거 실행자 이력과 현재의 위임 원장을 구분했다. | 추가 B·D·E는 범위 축소·회수·만료다. C는 기록이 없다. 토큰 이력에서 현재 권한을 추론하지 않는다. | [원본](../../labs/security/decisions/29-delegation-chain/) · [추가](../../labs/security/rechecks/29/) | 통과 |
| 30 [한](../../src/content/docs/security/agents/05-trace-outcomes.md) · [영](../../src/content/docs/en/security/agents/05-trace-outcomes.md) | 환불 1·0·2건을 A·B·C 순서로 연결하고 조회 장애를 분리했다. | F의 원장은 조회할 수 없다. 금액과 고객 입금 확인은 권고이며 실험의 판정식은 건수와 연결 여부만 본다. | [원본](../../labs/security/decisions/30-trace-outcomes/) | 통과 |
| 31 [한](../../src/content/docs/security-detection/07-rule-lifetime.md) · [영](../../src/content/docs/en/security-detection/07-rule-lifetime.md) | 정상 경보가 사라졌다는 인상을 주던 영어 표현을 고쳤다. | 추가 A·B·C에서 정상 N은 계속 무경보다. 필드를 복원하자 위반 V만 다시 탐지했다. 실제 전달은 별도다. | [원본](../../labs/security/decisions/31-rule-lifetime/) · [추가](../../labs/security/rechecks/31/) | 통과 |
| 32 [한](../../src/content/docs/security/assurance/05-exception-expiry.md) · [영](../../src/content/docs/en/security/assurance/05-exception-expiry.md) | 보완 절차 누락과 근거 기록 누락을 분리했다. | A·B·C의 잔여 기한은 같다. B는 보류, C는 기본 절차로 복귀한다. 연장 횟수만으로 위험을 수치화하지 않는다. | [원본](../../labs/security/decisions/32-exception-expiry/) | 통과 |
| 33 [한](../../src/content/docs/security/data-loss/06-existing-copies.md) · [영](../../src/content/docs/en/security/data-loss/06-existing-copies.md) | 사본 처리 결과와 사건 종결 권한을 나눴다. | 닫힌 링크 6건 중 A·E만 확인 범위 내 종결이다. 남은 위험의 수용이 사본 삭제를 입증하지 않는다. | [원본](../../labs/security/decisions/33-existing-copies/) | 통과 |
| 34 [한](../../src/content/docs/security/agents/06-agent-stop.md) · [영](../../src/content/docs/en/security/agents/06-agent-stop.md) | 중지 후 진행 중인 작업과 예약·재시도의 확인 순서를 적었다. | 추가 B는 대기열이 빈 뒤에 원장이 바뀐다. E는 정정 뒤 재시도, F는 수신 결과가 남는다. 외부 처리는 모사했다. | [원본](../../labs/security/decisions/34-agent-stop/) · [추가](../../labs/security/rechecks/34/) | 통과 |
| 35 [한](../../src/content/docs/security/architecture/06-restore-test.md) · [영](../../src/content/docs/en/security/architecture/06-restore-test.md) | 복원 전 백업 시점과 거래별 내역, 시험 쓰기를 재확인한다. | 추가 B는 잔액 80, 차감 후 75도 같지만 개별 금액이 다르다. 원본과 마감 자료가 함께 잘못된 경우는 검증하지 않았다. | [원본](../../labs/security/decisions/35-restore-test/) · [추가](../../labs/security/rechecks/35/) | 통과 |
| 36 [한](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [영](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) | 한도, 실제 판정과 저장 결과를 주문별로 대조한다. | 추가 B·G의 120은 한도 100과 150에서 결론이 갈린다. F는 판정 기록이 없다. 기본 여섯 구간과 추가 여덟 주문을 합치지 않는다. | [원본](../../labs/security/decisions/36-quarter-evidence/) · [추가](../../labs/security/rechecks/36/) | 통과 |

## 주요 원문 재확인

확인일은 2026-12-19이다. 공개 지침은 어떤 기록과 비교할지 정할 때 참고했다. 사례별 시간 제한, 분모와 판정은 이 저장소의 실습에서 정했다.

- 01 · [Elastic KQL의 필터 범위](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql), [경보 억제의 그룹 필드와 구독 조건](https://www.elastic.co/docs/solutions/security/detect-and-alert/alert-suppression), [EQL 이벤트 순서](https://www.elastic.co/docs/solutions/security/detect-and-alert/eql). [Yang 외, USENIX Security 2024 표 4](https://www.usenix.org/system/files/usenixsecurity24-yang-limin.pdf)는 단일 관제센터의 원인 미상 3,422,763 / 14,429,534건을 구분한다. 이 비율을 실습의 오탐률이나 운영 목표로 쓰지 않았다.
- 02·04·29 · [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)의 자동 재시도 조건, [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1)의 철회 전파 지연, [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1)의 현재 실행자와 과거 실행자 구분. 과거 실행자 목록에서 현재 권한을 산출하지 않는다.
- 03~36 · [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) 및 [원문](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-53r5.pdf)의 AC-2·5·6, AU-6, CA-7, CP-10을 중심으로 확인했다. [800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)는 평가 절차의 근거다. [ATT&CK 버전 이력](https://attack.mitre.org/resources/versions/)의 v20.1은 기법 식별에 쓴 자료다. 이들 자료에서 실습의 결과값을 가져오지 않았다.
- 07·14·18·19 · [OWASP 거래 승인 지침의 실행 직전 확인](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html)과 [Excessive Agency의 권한 범위](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/). 실행 권한 회수와 변경된 발송 요청의 재승인은 다르다.
- 34·35 · [Python Queue.task_done](https://docs.python.org/3.12/library/queue.html#queue.Queue.task_done)과 [SQLite Online Backup API](https://www.sqlite.org/backup.html). 대기열에서 꺼내기와 처리 완료, 백업 시점의 사본과 업무 마감 명세의 일치 여부는 각각 따로 확인했다.

## 재실행과 화면 검사

macOS 26.7.3 arm64, Python 3.14.2, SQLite 3.50.4, Node.js 25.8.1에서 검토했다. 본문 부록의 기존 실험 환경은 그대로 두었다. 원본과 다르면 실패로 보는 회귀 검사다. 두 번 실행한 결과가 같다는 사실로 표본 수를 늘려 해석하지 않았다.

- 01 · [실행 방법](../../labs/security-detection/README.md)에 따라 `python3 -B check_detection.py --csv`를 두 번 실행해 20건 모두 [원본 CSV](../../labs/security-detection/results.csv)와 일치했다. `node test.mjs`로 32가지 조건 조합을 대조했다. Elastic Security 9.6.0 Trial의 예약 룰은 과거 [경보 원본](../../labs/replay/results/siem.json) 네 묶음의 ID를 [첫 검색](../../labs/replay/results/kql1.json)과 [반복 검색](../../labs/replay/results/kql2.json)에 대조했다. 이번에는 클러스터에서 룰을 새로 실행하지 않았다.
- 02 · [실행 방법](../../labs/security/architecture/01-control-placement/README.md)에 따라 별도 디렉터리 두 곳에 로컬 HTTP 전송을 새로 실행했다. 각 회차 송신 77행, 수신 48행의 검사와 기존 두 회차 CSV 대조에서 차이가 없었다.
- 03~36 · [기본 검증](../../labs/security/decisions/verify.py)으로 34편, 248개 입력, 101개 판정식, 회차당 739개 결과를 두 번 확인했다. 35의 실제 파일 복원도 포함했다. [추가 검증](../../labs/security/rechecks/replay.py) 13편 89개 입력도 두 회차가 저장 결과와 일치했다. 원본 판정과 한영 표의 세 상태별 건수, 불일치 ID를 대조했다. 35의 파일 복원과 31의 필드 변환 등은 코드에서 실행한 범위이며 나머지 가상 입력을 운영 기록으로 해석하지 않는다.
- 표준 검사 · `npm run build`, `npm run check:links`, `npm run check:translations`, `npm run check:seo` 통과. 빌드 251페이지, 번역 125개, 미번역 0개, 공개 HTML과 사이트맵 각 250개. 편집 중 빌드 한 번은 영문 커밋 시각이 달라져 SEO 검사가 실패했고 최종 커밋으로 재빌드한 뒤 통과했다. 기존 일부 ES|QL 코드 블록의 일반 텍스트 대체 경고는 남아 있다.
- 화면 · 로컬 빌드를 Chrome에서 확인했다. [첫 글](../../labs/security-detection/browser.cjs)과 [전송 경로](../../labs/security/architecture/01-control-placement/browser.cjs)는 조건 변경, 초기화와 모바일 동작을 검사했다. [기본 실습](../../labs/security/decisions/browser.cjs) 272조합과 [추가 실습](../../labs/security/rechecks-browser.cjs) 104조합은 두 언어와 320·390·768·1280px에서 검사했다. [요점 이동](../../labs/security/takeaways-browser.cjs)은 36편 × 2개 언어 × 3개 너비에서 확인했다. 각 검사는 다른 목적의 조합이므로 독립 실험 수로 합산하지 않는다. 정적 HTML 72개에 요점 본문이 들어 있고 기존 결과 앵커도 남아 있다. 홈, 보안 허브, 직접 링크와 언어 전환은 로컬 빌드 기준이다. 실제 기기나 배포 사이트의 변경 여부는 확인 대상에서 제외했다.

## 618ed68 이후의 재심

### 실습과 원고의 판정

[전체 재실행](../../labs/editorial-103/security.py)을 두 회차 수행했다. 출력은 [기존 원본과 검증값](../../labs/editorial-103/security.txt)에 일치했다. 각 회차를 별도 표본으로 더하지 않았다.

| 대상 | 다시 확인한 내용 | 판정의 한계 |
| --- | --- | --- |
| 01 | 합성 입력의 요약과 행별 CSV가 두 번 모두 일치했다. 기존 경보 자료의 즉시 조사 9건 중 8건, 손실 10건 중 8건은 분모가 다르다. | 오프라인 규칙 재생이다. 예약 룰을 새로 돌리거나 운영 정확도를 추정하지 않았다. |
| 02 | 송신 시도 77건, 수신 저장 48건을 두 차례 재현했다. 모든 경로를 검사한 조건에서는 정상 3건만 저장했다. | 모든 조건을 합한 저장 수와 개별 경로의 차단 효과를 구분한다. |
| 03~36 | [판정 검산](../../labs/editorial-103/policy.py)으로 32편의 정책 230건을 재계산했다. 두 언어의 표 101행에서 규칙별 긍정·부정·미확인 건수와 기대 기준에서 벗어난 사례 번호를 두 회차 CSV에 대조했다. | 10·28의 외부 정답 18건은 별도 입력이다. 규칙의 결과로 정답을 증명하지 않았다. |
| 추가 실습 13편 | 89건의 목표, 변경 전후 결론을 한영 실습과 두 회차 출력에 대조했다. | 기본 실습의 같은 문자와 합치지 않았다. 작성자와 별개의 평가자가 업무 정책을 인증한 결과는 아니다. |

### 근거를 바꾸거나 구분한 이유

[NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)의 [5.2.0 카탈로그](https://github.com/usnistgov/oscal-content/blob/main/nist.gov/SP800-53/rev5/json/NIST_SP-800-53_rev5_catalog.json)에서 03~36편의 통제 참조 84건에 해당하는 37개 항목의 statement를 확인했다. 확인한 JSON의 SHA-256은 `64ca6b4161de51ab6af098a7d101d326f14c95e1abf721396cd8a049e8115eeb`이다. 한영판마다 공통 안내를 해당 통제의 적용 범위와 글에서 선택한 조건으로 바꿨다. 앞의 34개 행과 연결된 원고의 마지막 근거 절에서 확인할 수 있다.

| 원고 | 기존 설명을 그대로 쓰기 어려운 사례 | 재심 결과 |
| --- | --- | --- |
| 04 | 기본 G의 권한 조회 실패와 추가 G의 인사 원장상 계약 종료 | 기본은 미확인, 추가는 거절이다. 흐름도를 추가 실습에 귀속시키고 이관 승인과 후임자 확인을 분리했다. [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1)은 전파 지연 가능성을 설명하며 6분이라는 값의 근거가 아니다. |
| 05 | F는 조회권과 저장권이 있어도 수신처 승인이 미확인 | 조회 단계와 저장·전송 단계를 나누고 승인 기록 복구 전 보류를 명시했다. |
| 12 | 추가 B·C는 상한만 비교하면 통과하고, D·E는 시각 순서가 맞아도 각각 5분과 6분 | 시각 검증과 상한 비교를 나눴다. 판정 보류와 지연 조사를 구분했다. |
| 19·32 | CM-3의 구성 관리와 발송 승인, AC-2.2의 계정 자동 처리와 야간 반출 예외는 대상이 다르다. | 19는 거래 승인 지침으로 연결하고 32는 다음 날 대조를 사례에서 정한 조건으로 표시했다. |
| 21 | 첫 비교 C는 첫 장치만 막았다. 둘째만 막았는지 묻는 질문에 아니라고 답해도 공동 실패로 볼 수 없다. | 첫 장치 단독, 두 장치 모두, 두 장치 모두 실패를 구분했다. 추가 C·F는 입력이 같고 업무 정답은 반대다. |
| 22 | F는 대리 조회가 확인됐고 위임 범위만 모른다. | 서비스 사용 여부와 위임서 확인을 분리했다. G에서 범위 밖이 확인되면 거절한다. |
| 29 | 중첩된 과거 실행자 정보만으로 권한을 판단할 수 있는가 | [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1)의 이력과 실습이 별도로 조회하는 위임장을 구분했다. |

판정 범위는 이 표와 각 원고의 인용 범위, 실습의 판정과 전사다. 실제 첫 독자의 이해도나 전체 문장의 원전 대조까지 승인하지 않는다.
