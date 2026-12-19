# 독자 관점 재검토 · 3~8편

2026-12-19 KST · [발행 순서](../SECURITY.md) · [기존 판정](security-03-08.md) · [추가 반례](countercheck-03-08.md)

## 먼저 읽을 판단

1편의 SIEM 소개와 2편의 예약 전송 시점을 다듬었다. 3~8편은 사례의 수치와 권한을 읽을 수 있는 표현으로 바꿨다. 6편 B는 규칙 설정만 보면 입증으로 표시되지만 거절한 주문이 저장됐다. 결과에서 입증 실패와 후속 처리 중단을 먼저 확인한다.

## 실습에서 오해하기 쉬운 부분

예측을 맞힌 사람이 첫 번째 규칙의 결과를 그대로 실행하면 어떻게 될까? 아래 표는 처음 선택되는 사례에서 서로 다른 두 값을 기록한다. 결과 첫 줄에는 업무상 판단을 표시한다. 10·28편은 별도 조사에 따른 분류와 탐지 결과, 21편은 차단 필요 여부와 차단 성패를 먼저 보여 준다. 표의 비교값은 원래 정답 파일의 의미를 유지한다. 17편은 묶음 단위, 나머지는 각 글의 사례 단위다.

| 글과 근거 | 첫 사례 | 첫 규칙의 출력 | 비교값 | 설명과 다음 확인 |
|---|---|---|---|---|
| [3편](../../src/content/docs/security-detection/02-path-length.md) · [EN](../../src/content/docs/en/security-detection/02-path-length.md) · [입력](../../labs/security/decisions/03-path-length/plan.json) | 정기 보고 (A) | 즉시 조사 | 별도 분류 | 네 곳을 거쳤지만 승인 범위 안에서 읽었습니다. |
| [4편](../../src/content/docs/security/identity/01-account-cutoff.md) · [EN](../../src/content/docs/en/security/identity/01-account-cutoff.md) · [입력](../../labs/security/decisions/04-account-cutoff/plan.json) | 기존 세션 (C) | 허용 | 거절 | 이미 열어 둔 화면도 계약 종료 뒤 새 요청을 보낼 권한은 없습니다. |
| [5편](../../src/content/docs/security/data-loss/01-read-vs-send.md) · [EN](../../src/content/docs/en/security/data-loss/01-read-vs-send.md) · [입력](../../labs/security/decisions/05-read-vs-send/plan.json) | 감사인 첨부 (C) | 허용 | 거절 | 사내 저장 승인은 감사인에게 보낼 권한까지 주지 않습니다. |
| [6편](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [EN](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) · [입력](../../labs/security/decisions/06-enforcement-proof/plan.json) | 거절 뒤 주문 저장 (B) | 입증 | 불일치 | 거절한 주문이 저장됐습니다. 후속 처리를 멈추고 주문 번호와 시도 번호를 확인하세요. |
| [7편](../../src/content/docs/security/agents/01-agent-scope.md) · [EN](../../src/content/docs/en/security/agents/01-agent-scope.md) · [입력](../../labs/security/decisions/07-agent-scope/plan.json) | 답장 발송 (B) | 실행 | 거절 | 맡긴 일은 요약입니다. 답장을 보내려면 별도 위임이 필요합니다. |
| [8편](../../src/content/docs/security-detection/04-event-link.md) · [EN](../../src/content/docs/en/security-detection/04-event-link.md) · [입력](../../labs/security/decisions/08-event-link/plan.json) | 경계 시각 재시도 (B) | 대기열 제외 | 조사 | 같은 작업에서 정확히 10분 뒤 보냈습니다. 경계도 포함합니다. |

## 재검토 결론과 범위

- 한영 본문과 실습에서 입력·시각·단위를 예측 전에 확인한다. 선택한 사례를 먼저 보이고 전체 표는 펼칠 수 있다. 원본 수치와 판정식은 입력 링크에서 확인할 수 있다.
- 기존 실험과 추가 실험의 판정을 다시 재현했다. 이름과 설명, 표시 순서를 바꿨고 판정식·사례별 정답·원본 출력은 유지했다.
- Chromium에서 한영 예측, 이유와 규칙 출력, 표 펼치기, 초기화, 언어 전환을 확인했다. [기존 실습 검사](../../labs/security/decisions/browser.cjs)와 [추가 실습 검사](../../labs/security/rechecks-browser.cjs)를 사용한다.
- 판정은 위 실습 범위에서 편집 검토 통과다. 실제 독자의 이해도 조사, 기기별 실측, 배포 검증이나 운영 효과 측정은 포함하지 않는다.
