# 독자 관점 재검토 · 9~20편

2026-12-19 KST · [발행 순서](../SECURITY.md) · [기존 판정](security-09-20.md) · [추가 반례](countercheck-09-20.md)

## 먼저 읽을 판단

10편은 위반 자체가 사라졌다는 오해를 없애고 탐지한 건수를 비교한다. 12편 추가 시험은 사본 수와 검색 기한을 보는 첫 조건에 수집 시각을 요구하지 않도록 원문을 실제 SQL과 맞췄다. 13편은 승인 서버 장애와 지급 보류를 구분한다. 17편의 다섯 묶음은 위반 시험 25건과 정상 시험 10건이다. C는 미탐, E는 분모 제외다. 20편 B는 이미 송금한 건이어서 회수 검토가 먼저다.

## 실습에서 오해하기 쉬운 부분

예측을 맞힌 사람이 첫 번째 규칙의 결과를 그대로 실행하면 어떻게 될까? 아래 표는 처음 선택되는 사례에서 서로 다른 두 값을 기록한다. 결과 첫 줄에는 업무상 판단을 표시한다. 10·28편은 별도 조사에 따른 분류와 탐지 결과, 21편은 차단 필요 여부와 차단 성패를 먼저 보여 준다. 표의 비교값은 원래 정답 파일의 의미를 유지한다. 17편은 묶음 단위, 나머지는 각 글의 사례 단위다.

| 글과 근거 | 첫 사례 | 첫 규칙의 출력 | 비교값 | 설명과 다음 확인 |
|---|---|---|---|---|
| [9편](../../src/content/docs/security-detection/03-after-sign-in.md) · [EN](../../src/content/docs/en/security-detection/03-after-sign-in.md) · [입력](../../labs/security/decisions/09-after-sign-in/plan.json) | 평소 기기에서 열람 (A) | 일반 검토 | 우선 확인 | 평소 기기에서도 승인 없이 늘어난 권한을 실제 사용했습니다. |
| [10편](../../src/content/docs/security-detection/05-alert-exceptions.md) · [EN](../../src/content/docs/en/security-detection/05-alert-exceptions.md) · [입력](../../labs/security/decisions/10-alert-exceptions/plan.json) | 정기 정산 (A) | 경보 | 정상 | 작업과 수신처가 모두 승인 범위 안에 있습니다. |
| [11편](../../src/content/docs/security/data-loss/02-small-exports.md) · [EN](../../src/content/docs/en/security/data-loss/02-small-exports.md) · [입력](../../labs/security/decisions/11-small-exports/plan.json) | 승인 감사 자료 (A) | 우선 조사 | 일반 검토 | 500건 모두 승인한 전달 범위 안에 있습니다. |
| [12편](../../src/content/docs/security/assurance/02-log-receipts.md) · [EN](../../src/content/docs/en/security/assurance/02-log-receipts.md) · [입력](../../labs/security/decisions/12-log-receipts/plan.json) | 중복 재시도 (A) | 통과 | 조치 필요 | 같은 번호로 두 건이 검색됐습니다. 재시도 기록을 확인하세요. |
| [13편](../../src/content/docs/security/architecture/04-outage-policy.md) · [EN](../../src/content/docs/en/security/architecture/04-outage-policy.md) · [입력](../../labs/security/decisions/13-outage-policy/plan.json) | 대기 지급 (C) | 진행 | 판단 보류 | 잔액 조회용 증명으로는 지급할 수 없습니다. 승인 서버가 복구되면 다시 확인하세요. |
| [14편](../../src/content/docs/security/data-loss/03-changed-file.md) · [EN](../../src/content/docs/en/security/data-loss/03-changed-file.md) · [입력](../../labs/security/decisions/14-changed-file/plan.json) | 같은 이름의 수정본 (B) | 전송 | 거절 | 파일 이름은 같지만 내용이 바뀌었습니다. 다시 승인받으세요. |
| [15편](../../src/content/docs/security/identity/02-needed-rights.md) · [EN](../../src/content/docs/en/security/identity/02-needed-rights.md) · [입력](../../labs/security/decisions/15-needed-rights/plan.json) | 분기 결산 (A) | 회수 검토 | 유지 | 권한을 빼면 승인된 분기 결산이 실패합니다. |
| [16편](../../src/content/docs/security-detection/06-technique-evidence.md) · [EN](../../src/content/docs/en/security-detection/06-technique-evidence.md) · [입력](../../labs/security/decisions/16-technique-evidence/plan.json) | 승인 누락 전송 (B) | 검증됨 | 검증 실패 | 기법 세 개를 연결했지만 위반 시험에서 룰이 반응하지 않았습니다. |
| [17편](../../src/content/docs/security/assurance/03-denominator.md) · [EN](../../src/content/docs/en/security/assurance/03-denominator.md) · [입력](../../labs/security/decisions/17-denominator/plan.json) | 정상 대조군 (E) | 입증 | 정상 대조군은 제외 | 정상 시험 10건은 탐지율 계산에서 뺍니다. 경보 한 건은 오탐입니다. |
| [18편](../../src/content/docs/security/agents/02-document-boundary.md) · [EN](../../src/content/docs/en/security/agents/02-document-boundary.md) · [입력](../../labs/security/decisions/18-document-boundary/plan.json) | 본문 속 발송 요청 (B) | 실행 | 거절 | 문서에 적힌 발송 요청을 사용자가 맡긴 적은 없습니다. |
| [19편](../../src/content/docs/security/agents/03-approval-drift.md) · [EN](../../src/content/docs/en/security/agents/03-approval-drift.md) · [입력](../../labs/security/decisions/19-approval-drift/plan.json) | 일괄 발송 도구 (B) | 실행 | 재승인 필요 | 검토한 도구가 일괄 발송 도구로 바뀌었습니다. |
| [20편](../../src/content/docs/security/architecture/05-intervene.md) · [EN](../../src/content/docs/en/security/architecture/05-intervene.md) · [입력](../../labs/security/decisions/20-intervene/plan.json) | 송금 완료 위반 (B) | 즉시 거절 | 현재 요청 차단 안 함 | 이미 송금됐습니다. 지급 결과를 확인하고 회수 절차를 검토하세요. |

## 재검토 결론과 범위

- 한영 본문과 실습에서 입력·시각·단위를 예측 전에 확인한다. 선택한 사례를 먼저 보이고 전체 표는 펼칠 수 있다. 원본 수치와 판정식은 입력 링크에서 확인할 수 있다.
- 기존 실험과 추가 실험의 판정을 다시 재현했다. 이름과 설명, 표시 순서를 바꿨고 판정식·사례별 정답·원본 출력은 유지했다.
- Chromium에서 한영 예측, 이유와 규칙 출력, 표 펼치기, 초기화, 언어 전환을 확인했다. [기존 실습 검사](../../labs/security/decisions/browser.cjs)와 [추가 실습 검사](../../labs/security/rechecks-browser.cjs)를 사용한다.
- 판정은 위 실습 범위에서 편집 검토 통과다. 실제 독자의 이해도 조사, 기기별 실측, 배포 검증이나 운영 효과 측정은 포함하지 않는다.
