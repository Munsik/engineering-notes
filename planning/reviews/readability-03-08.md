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

## 병합 전 최종 대조 · 2026-12-19 KST

검토 기준본 `f5a6790f`과 이 기록에 연결된 수정본을 대조했다. 한영판에서 일반적인 증거 확인 질문을 글별 판단으로 바꾸고, 기록 누락이 결론에 영향을 주는 경우에는 확인할 자료를 표시했다. 아래 표는 [기존 주장별 근거](security-03-08.md)와 [추가 실험의 반론 및 범위](countercheck-03-08.md)를 함께 읽는 최종 검토표다.

1편은 [20건의 판정](../../labs/security-detection/summary.txt)과 [예약 룰 경보](../../labs/replay/results/siem.json)를 대조했다. 선행 조회를 요구하면 정탐은 7건에서 3건으로 줄고 오탐은 1건으로 같다. 개인 저장소 금지 조건을 포함한 별도 기준의 즉시 조사 9건 중 8건이 정탐이다. [미리 보기와 실제 실행](https://www.elastic.co/docs/solutions/security/detect-and-alert/validate-and-test-rules)의 차이와 [로컬 Trial 설정](../../labs/field-validation/lab.py)을 명시했다. 저장된 두 실행의 원본을 재검산했고 Elastic 클러스터를 새로 실행하지 않았다. 운영 탐지율과 구독 등급별 동작은 판단하지 않는다. 이 범위에서 통과다.

2편은 [첫 심사와 반례](09-01.md)의 수신 번호 대조를 반복했다. 두 번 새로 실행해 매회 송신 77행과 수신 48행이 보관본과 일치했다. 공통 서비스에서 검사해도 직접 연동 P2와 P3가 남는다. P2는 만료, P3는 보류 대상이다. 추출 자체가 금지된 업무에는 전송 전 검사만으로 충분하지 않다. 기존 원고의 한정된 결론을 유지한다.

| 글과 원본 | 반례 또는 경계 | 수정 후 판단과 적용 한계 |
|---|---|---|
| [3편](../../labs/security/decisions/03-path-length/run1/observations.csv) | E·H | 경유 횟수로 열람을 단정하지 않는다. 급여 원본 조회 기록이 빠진 E는 복구 후 다시 확인한다. |
| [4편](../../labs/security/decisions/04-account-cutoff/run1/observations.csv) · [추가](../../labs/security/rechecks/04/run1.json) | 추가 C·D·E | 이관 결재가 있어도 이전 계정으로 실행한 C는 거절한다. 후임자 실행이 확인된 D만 허용하고 E는 보류한다. |
| [5편](../../labs/security/decisions/05-read-vs-send/run1/observations.csv) | B·F | 조회 권한이 저장이나 발송까지 허용하지 않는다. 수신처가 미확인인 F는 발송 전에 확인한다. |
| [6편](../../labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [추가](../../labs/security/rechecks/06/run1.json) | 첫 B와 추가 B | 거절 뒤 저장은 처리 실패다. 허용한 대로 저장해도 당시 한도를 넘겼다면 승인 자체가 잘못됐다. |
| [7편](../../labs/security/decisions/07-agent-scope/run1/observations.csv) | B·F | 직원에게 발송 권한이 있어도 이번 업무에 맡기지 않았다면 거절한다. 위임 여부가 불명확하면 지시부터 확인한다. |
| [8편](../../labs/security/decisions/08-event-link/run1/observations.csv) | A·B·F | 독립된 위반은 시각 차이가 없어도 조사한다. 연결이 필요한 건은 0분과 10분을 포함하고 작업 번호가 없으면 복구한다. |

**재검토 통과.** 첫 실험과 추가 실험은 각각 두 번 새로 실행해 보관본과 대조했다. 위 판정은 이 입력과 정책에 한정한다. 한영판에 동일한 업무 분기를 적용했다. 흐름도는 본문과 추가 시험을 종합한 운영 판단 순서이며 과거 실행에 없던 조건을 측정한 것으로 해석하지 않는다. 검토는 작성자 재검토이며 외부 독자 시험과 배포 후 확인은 포함하지 않는다.
