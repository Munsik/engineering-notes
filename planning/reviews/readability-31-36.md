# 독자 관점 재검토 · 31~36편

2026-12-19 KST · [발행 순서](../SECURITY.md) · [기존 판정](security-31-36.md) · [추가 반례](countercheck-31-36.md)

## 먼저 읽을 판단

31편은 원문에 있는 dest와 없는 recipient를 먼저 소개한다. 32편의 보완 절차는 다음 날 원장 대조다. 34편 B는 예약 발송이 남아 대응을 계속하고 35편 B는 마감 거래가 빠져 재개를 보류한다. 36편 B는 분기 말 설정만으로 5월 장애 구간을 입증할 수 없다. 별도 8구간 시험에서 판정과 처리가 모두 잘못된 경우도 확인한다.

## 실습에서 오해하기 쉬운 부분

예측을 맞힌 사람이 첫 번째 규칙의 결과를 그대로 실행하면 어떻게 될까? 아래 표는 처음 선택되는 사례에서 서로 다른 두 값을 기록한다. 결과 첫 줄에는 업무상 판단을 표시한다. 10·28편은 별도 조사에 따른 분류와 탐지 결과, 21편은 차단 필요 여부와 차단 성패를 먼저 보여 준다. 표의 비교값은 원래 정답 파일의 의미를 유지한다. 17편은 묶음 단위, 나머지는 각 글의 사례 단위다.

| 글과 근거 | 첫 사례 | 첫 규칙의 출력 | 비교값 | 설명과 다음 확인 |
|---|---|---|---|---|
| [31편](../../src/content/docs/security-detection/07-rule-lifetime.md) · [EN](../../src/content/docs/en/security-detection/07-rule-lifetime.md) · [입력](../../labs/security/decisions/31-rule-lifetime/plan.json) | 조용한 정상 기간 (A) | 수정 후 재시험 | 유지 | 최근 경보가 없어도 위반과 정상을 구분했고 예외도 유효합니다. |
| [32편](../../src/content/docs/security/assurance/05-exception-expiry.md) · [EN](../../src/content/docs/en/security/assurance/05-exception-expiry.md) · [입력](../../labs/security/decisions/32-exception-expiry/plan.json) | 대조 기록 누락 (B) | 예외 적용 | 판단 보류 | 원장 대조 기록이 없습니다. 담당자에게 수행 여부를 확인하세요. |
| [33편](../../src/content/docs/security/data-loss/06-existing-copies.md) · [EN](../../src/content/docs/en/security/data-loss/06-existing-copies.md) · [입력](../../labs/security/decisions/33-existing-copies/plan.json) | 저장본 남음 (B) | 범위 내 종결 | 조치 계속 | 이미 저장한 사본이 남아 있습니다. 수신자에게 처리 결과를 확인하세요. |
| [34편](../../src/content/docs/security/agents/06-agent-stop.md) · [EN](../../src/content/docs/en/security/agents/06-agent-stop.md) · [입력](../../labs/security/decisions/34-agent-stop/plan.json) | 예약 발송 남음 (B) | 종결 | 대응 계속 | 예약 발송이 남아 있습니다. 예약을 취소하고 외부 처리 결과를 다시 확인하세요. |
| [35편](../../src/content/docs/security/architecture/06-restore-test.md) · [EN](../../src/content/docs/en/security/architecture/06-restore-test.md) · [입력](../../labs/security/decisions/35-restore-test/plan.json) | 마감 전 사본 (B) | 재개 | 재개 보류 | 마감 거래 한 건이 빠졌습니다. 마감 시점이 맞는 사본으로 다시 복원하세요. |
| [36편](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [EN](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) · [입력](../../labs/security/decisions/36-quarter-evidence/plan.json) | 5월 배포 장애 (B) | 입증 | 불일치 | 분기 말에는 규칙이 켜져 있었지만 5월 배포 장애 구간에는 유효한 통제가 없었습니다. |

## 재검토 결론과 범위

- 한영 본문과 실습에서 입력·시각·단위를 예측 전에 확인한다. 선택한 사례를 먼저 보이고 전체 표는 펼칠 수 있다. 원본 수치와 판정식은 입력 링크에서 확인할 수 있다.
- 기존 실험과 추가 실험의 판정을 다시 재현했다. 이름과 설명, 표시 순서를 바꿨고 판정식·사례별 정답·원본 출력은 유지했다.
- Chromium에서 한영 예측, 이유와 규칙 출력, 표 펼치기, 초기화, 언어 전환을 확인했다. [기존 실습 검사](../../labs/security/decisions/browser.cjs)와 [추가 실습 검사](../../labs/security/rechecks-browser.cjs)를 사용한다.
- 판정은 위 실습 범위에서 편집 검토 통과다. 실제 독자의 이해도 조사, 기기별 실측, 배포 검증이나 운영 효과 측정은 포함하지 않는다.

## 병합 전 최종 대조 · 2026-12-19 KST

검토 기준본 `a3e92331`과 이 기록에 연결된 수정본을 대조했다. 한영판에서 일반적인 증거 확인 질문을 글별 판단으로 바꾸고, 기록 누락이 결론에 영향을 주는 경우에는 확인할 자료를 표시했다. 아래 표는 [기존 주장별 근거](security-31-36.md)와 [추가 실험의 반론 및 범위](countercheck-31-36.md)를 함께 읽는 최종 검토표다.

| 글과 원본 | 반례 또는 경계 | 수정 후 판단과 적용 한계 |
|---|---|---|
| [31편](../../labs/security/decisions/31-rule-lifetime/run1/observations.csv) · [추가](../../labs/security/rechecks/31/run1.json) | 추가 A~C | 정상 사건이 조용한 것은 위반을 잡았다는 증거가 아니다. 원문 필드와 두 대조 사례 및 예외의 근거를 각각 확인한다. |
| [32편](../../labs/security/decisions/32-exception-expiry/run1/observations.csv) | B·연장 조건 | 유효 기간만으로 예외를 유지하지 않는다. 다음 날 원장 대조와 연장 시 재검토를 구분한다. |
| [33편](../../labs/security/decisions/33-existing-copies/run1/observations.csv) | D·G | 사본이 없는 것과 기록이 없는 것은 다르다. 확인된 범위에서 종결해도 추가 전달이 드러나면 다시 조사한다. |
| [34편](../../labs/security/decisions/34-agent-stop/run1/observations.csv) · [추가](../../labs/security/rechecks/34/run1.json) | 추가 B·D·E·F | 빈 대기열 뒤에 실행과 재시도 예약이 남을 수 있다. 외부 정정과 승인된 위험 수용은 구분하고 결과가 없으면 종결하지 않는다. |
| [35편](../../labs/security/decisions/35-restore-test/run1/observations.csv) · [추가](../../labs/security/rechecks/35/run1.json) | 첫 D와 추가 B | 잔액 80과 거래 두 건만 맞아도 금액이 다를 수 있다. 거래별 대조와 재접속 후 쓰기 검사를 모두 통과해야 읽기와 쓰기의 재개를 검토한다. |
| [36편](../../labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [추가](../../labs/security/rechecks/36/run1.json) | 첫 E와 추가 G | 승인된 대체 절차도 당시 조건으로 검증한다. 판정과 저장의 일치만으로 승인 자체가 옳았다고 볼 수 없다. |

**재검토 통과.** 첫 실험과 추가 실험은 각각 두 번 새로 실행해 보관본과 대조했다. 위 판정은 이 입력과 정책에 한정한다. 한영판에 동일한 업무 분기를 적용했다. 흐름도는 본문과 추가 시험을 종합한 운영 판단 순서이며 과거 실행에 없던 조건을 측정한 것으로 해석하지 않는다. 검토는 작성자 재검토이며 외부 독자 시험과 배포 후 확인은 포함하지 않는다.
