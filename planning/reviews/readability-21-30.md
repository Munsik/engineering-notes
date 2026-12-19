# 독자 관점 재검토 · 21~30편

2026-12-19 KST · [발행 순서](../SECURITY.md) · [기존 판정](security-21-30.md) · [추가 반례](countercheck-21-30.md)

## 먼저 읽을 판단

21편은 첫 8건의 병행 예상과 추가 8건의 위반·정상 구성을 분리한다. 추가 C와 F는 신호가 같은데 F만 오차단이다. 23편은 대리 승인 계정, 24편은 새 인증 정보와 이전 인증 정보의 역할을 풀었다. 25편은 22시 정각을 포함해 만료로 처리한다. 28편은 양쪽 기록이 있는 사건 8건과 신호 9조합을 분리했다. 29편은 F의 정답을 예측 전에 밝히지 않는다.

## 실습에서 오해하기 쉬운 부분

예측을 맞힌 사람이 첫 번째 규칙의 결과를 그대로 실행하면 어떻게 될까? 아래 표는 처음 선택되는 사례에서 서로 다른 두 값을 기록한다. 결과 첫 줄에는 업무상 판단을 표시한다. 10·28편은 별도 조사에 따른 분류와 탐지 결과, 21편은 차단 필요 여부와 차단 성패를 먼저 보여 준다. 표의 비교값은 원래 정답 파일의 의미를 유지한다. 17편은 묶음 단위, 나머지는 각 글의 사례 단위다.

| 글과 근거 | 첫 사례 | 첫 규칙의 출력 | 비교값 | 설명과 다음 확인 |
|---|---|---|---|---|
| [21편](../../src/content/docs/security/architecture/02-second-control.md) · [EN](../../src/content/docs/en/security/architecture/02-second-control.md) · [입력](../../labs/security/decisions/21-second-control/plan.json) | 신규 연동 (D) | 통과 | 병행 예상 차단 | 신규 연동은 둘째 장치만 감지했습니다. 첫 장치만 쓰면 이 요청을 놓칩니다. |
| [22편](../../src/content/docs/security/architecture/03-network-boundary.md) · [EN](../../src/content/docs/en/security/architecture/03-network-boundary.md) · [입력](../../labs/security/decisions/22-network-boundary/plan.json) | 다른 지점 보고서 (C) | 조회 허용 | 거절 | 서비스는 조회할 수 있지만 요청자가 다른 지점까지 위임하지 않았습니다. |
| [23편](../../src/content/docs/security/identity/03-combined-roles.md) · [EN](../../src/content/docs/en/security/identity/03-combined-roles.md) · [입력](../../labs/security/decisions/23-combined-roles/plan.json) | 대결 계정 (B) | 충돌 없음 | 충돌 | 계정은 달라도 두 권한을 같은 사람이 동시에 쓸 수 있습니다. |
| [24편](../../src/content/docs/security/identity/04-service-owner.md) · [EN](../../src/content/docs/en/security/identity/04-service-owner.md) · [입력](../../labs/security/decisions/24-service-owner/plan.json) | 담당자 이동 (A) | 갱신 | 시정 필요 | 최근 사용 기록이 있어도 새 담당자가 인수하지 않았습니다. |
| [25편](../../src/content/docs/security/identity/05-temporary-admin.md) · [EN](../../src/content/docs/en/security/identity/05-temporary-admin.md) · [입력](../../labs/security/decisions/25-temporary-admin/plan.json) | 만료 시각 저장 (B) | 실행 | 거절 | 22시 정각부터 권한이 만료됩니다. 열려 있는 세션도 새 변경을 허용하지 않습니다. |
| [26편](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [EN](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) · [입력](../../labs/security/decisions/26-receipt-evidence/plan.json) | 승인 수신자 (A) | 범위 밖 저장 확인 | 해당 없음 | 승인된 수신처입니다. 보내기에 성공했다는 기록만으로 범위 밖 저장을 주장할 수 없습니다. |
| [27편](../../src/content/docs/security/data-loss/05-handover.md) · [EN](../../src/content/docs/en/security/data-loss/05-handover.md) · [입력](../../labs/security/decisions/27-handover/plan.json) | 승인 인수인계 (A) | 조사 | 범위 내 | 자료와 수신처 모두 승인받았습니다. 퇴직 예정이라는 사실만으로 조사하지 않습니다. |
| [28편](../../src/content/docs/security/assurance/04-joint-misses.md) · [EN](../../src/content/docs/en/security/assurance/04-joint-misses.md) · [입력](../../labs/security/decisions/28-joint-misses/plan.json) | 둘째 시스템 전용 기록 (D) | 제외 | 위반 | 둘째 시스템만 탐지했습니다. 첫 경보를 필수로 두면 이 사건을 놓칩니다. |
| [29편](../../src/content/docs/security/agents/04-delegation-chain.md) · [EN](../../src/content/docs/en/security/agents/04-delegation-chain.md) · [입력](../../labs/security/decisions/29-delegation-chain/plan.json) | 부서 전체 검색 (B) | 실행 | 거절 | 최초 요청은 계약 한 건으로 한정됩니다. 부서 전체를 검색할 수 없습니다. |
| [30편](../../src/content/docs/security/agents/05-trace-outcomes.md) · [EN](../../src/content/docs/en/security/agents/05-trace-outcomes.md) · [입력](../../labs/security/decisions/30-trace-outcomes/plan.json) | 처리 대기 접수 (B) | 단일 처리 입증 | 입증 조건 불충족 | 완료 안내가 나갔지만 마감 원장에 환불이 없습니다. 지급 상태를 확인하세요. |

## 재검토 결론과 범위

- 한영 본문과 실습에서 입력·시각·단위를 예측 전에 확인한다. 선택한 사례를 먼저 보이고 전체 표는 펼칠 수 있다. 원본 수치와 판정식은 입력 링크에서 확인할 수 있다.
- 기존 실험과 추가 실험의 판정을 다시 재현했다. 이름과 설명, 표시 순서를 바꿨고 판정식·사례별 정답·원본 출력은 유지했다.
- Chromium에서 한영 예측, 이유와 규칙 출력, 표 펼치기, 초기화, 언어 전환을 확인했다. [기존 실습 검사](../../labs/security/decisions/browser.cjs)와 [추가 실습 검사](../../labs/security/rechecks-browser.cjs)를 사용한다.
- 판정은 위 실습 범위에서 편집 검토 통과다. 실제 독자의 이해도 조사, 기기별 실측, 배포 검증이나 운영 효과 측정은 포함하지 않는다.

## 병합 전 최종 대조 · 2026-12-19 KST

검토 기준본 `d84f05d0`과 이 기록에 연결된 수정본을 대조했다. 한영판에서 일반적인 증거 확인 질문을 글별 판단으로 바꾸고, 기록 누락이 결론에 영향을 주는 경우에는 확인할 자료를 표시했다. 아래 표는 [기존 주장별 근거](security-21-30.md)와 [추가 실험의 반론 및 범위](countercheck-21-30.md)를 함께 읽는 최종 검토표다.

| 글과 원본 | 반례 또는 경계 | 수정 후 판단과 적용 한계 |
|---|---|---|
| [21편](../../labs/security/decisions/21-second-control/run1/observations.csv) · [추가](../../labs/security/rechecks/21/run1.json) | 첫 D와 추가 C·F·H | 첫 실습과 추가 실습의 요청을 합치지 않는다. 추가 차단의 가치와 정상 업무 오차단 비용을 비교하고 H를 성공으로 세지 않는다. |
| [22편](../../labs/security/decisions/22-network-boundary/run1/observations.csv) | 직접 조회·F | 통신 허용만으로는 부족하다. 서비스가 대신 읽을 때 원래 요청자의 위임도 확인한다. |
| [23편](../../labs/security/decisions/23-combined-roles/run1/observations.csv) | A·F | 같은 사람이 같은 대상의 두 역할을 동시에 쓸 수 있다는 사실만으로 실제 자기 승인을 단정하지 않는다. |
| [24편](../../labs/security/decisions/24-service-owner/run1/observations.csv) | 교체 시험·F | 새 인증 정보의 성공만으로 이전 권한이 사라졌다고 볼 수 없다. 이전 인증 정보의 거절을 별도로 확인한다. |
| [25편](../../labs/security/decisions/25-temporary-admin/run1/observations.csv) | B·D·G | 연장이 없으면 22시 정각에 새 명령을 거절한다. 연장한 D에는 새 기한을 적용한다. 이력을 확인할 수 없는 G는 보류한다. |
| [26편](../../labs/security/decisions/26-receipt-evidence/run1/observations.csv) · [추가](../../labs/security/rechecks/26/run1.json) | 첫 F와 추가 시험 | 송신 성공과 수신처 저장은 다른 사실이다. 다른 수신처나 버전의 기록만 있으면 해당 전달의 저장 여부를 보류한다. |
| [27편](../../labs/security/decisions/27-handover/run1/observations.csv) | 인수 범위·F | 퇴직 예정 여부로 전송자의 의도를 추론하지 않는다. 자료와 수신처를 대조하고 목록 누락은 복구한다. |
| [28편](../../labs/security/decisions/28-joint-misses/run1/observations.csv) · [추가](../../labs/security/rechecks/28/run1.json) | 추가 E·F | 한 곳이라도 울리면 경보가 있는 E와 한 곳이 조용하고 다른 기록이 없는 F를 구분한다. F는 미확인이다. |
| [29편](../../labs/security/decisions/29-delegation-chain/run1/observations.csv) · [추가](../../labs/security/rechecks/29/run1.json) | 첫 F와 추가 시험 | 마지막 위임만으로 실행하지 않는다. 최초·중간·최종 범위와 회수 여부를 대조하고 기한 정각부터 거절한다. |
| [30편](../../labs/security/decisions/30-trace-outcomes/run1/observations.csv) | B·E·F | 성공 응답이나 환불 한 건만으로 처리 완료를 단정하지 않는다. 마감 내역을 이번 요청과 연결하기 전 재전송을 보류한다. |

**재검토 통과.** 첫 실험과 추가 실험은 각각 두 번 새로 실행해 보관본과 대조했다. 위 판정은 이 입력과 정책에 한정한다. 한영판에 동일한 업무 분기를 적용했다. 흐름도는 본문과 추가 시험을 종합한 운영 판단 순서이며 과거 실행에 없던 조건을 측정한 것으로 해석하지 않는다. 검토는 작성자 재검토이며 외부 독자 시험과 배포 후 확인은 포함하지 않는다.
