---
title: "백업에 성공했다면 복구도 가능할까?"
description: "복원한 원장에서 거래 번호별 금액과 마감 잔액을 대조합니다. 다시 접속해 시험 거래를 확인하고 쓰기 재개 승인을 검토할 복사본을 고릅니다."
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/compare.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-decisions/compare.css
sidebar:
  label: "06. 거래 복구와 재개 승인"
  order: 6
related:
  - security/architecture/04-outage-policy
  - security/assurance/01-enforcement-proof
tags: [incidents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

어젯밤 백업이 끝났고 복원한 원장도 열립니다. 영업을 시작하면 곧바로 새 거래가 들어옵니다. 복구 담당자는 재개 승인자에게 어떤 기록을 보여 줘야 할까요?

[사례별로 직접 판단하기](#decision-35) · [추가 실습](#recheck-35) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 원장 백업 5개로 복원 시도 6회 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-35" data-reasons="{&quot;A&quot;:&quot;거래 내역과 잔액이 일치하고 새 거래도 저장됐습니다.&quot;,&quot;B&quot;:&quot;마감 거래 한 건이 빠졌습니다. 마감 시점이 맞는 복사본으로 다시 복원하세요.&quot;,&quot;C&quot;:&quot;거래 내역은 맞지만 잔액은 80이 아닌 81입니다.&quot;,&quot;D&quot;:&quot;마감 내역은 맞지만 시험에 쓴 연결에서는 새 거래가 저장되지 않았습니다.&quot;,&quot;E&quot;:&quot;손상된 복사본이 열리지 않습니다. 보존한 백업에서 다시 복원하세요.&quot;,&quot;F&quot;:&quot;다시 복원한 뒤 거래와 잔액을 대조하고 새 거래 저장까지 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;백업 완료&quot;, &quot;복원 후 열림&quot;, &quot;마감 대사와 새 거래&quot;]" data-outcomes="[&quot;재개&quot;, &quot;재개 보류&quot;, &quot;판단 보류&quot;]" data-start="1">

**복원한 원장으로 조회와 새 거래를 함께 재개할 수 있을까요?**

한 행은 복원 시도 한 번입니다. 마감 명세에는 1번 거래 +100, 2번 거래 −20과 잔액 80이 있습니다. 복원한 거래별 금액과 저장된 잔액을 각각 대조합니다.

‘시험 거래 성공’은 다시 접속했을 때 3번 거래 −5가 남아 있고 잔액이 그 복사본의 이전 값보다 5 줄었다는 뜻입니다. 마감 잔액이 80이라면 시험 뒤 잔액은 75입니다. 첫 실습에서 ‘재개’는 시험용 복사본이 다섯 검사를 모두 통과했다는 뜻입니다. 실제 서비스를 재개할 복사본은 따로 고릅니다. 시험 거래가 들어간 복사본은 운영에 쓰지 마세요.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 원장 복원 (A) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 예 |
| 원장 복원 (B) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 아니요 · 잔액 일치 아니요 · 시험 거래 성공 예 |
| 원장 복원 (C) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 아니요 · 시험 거래 성공 예 |
| 원장 복원 (D) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 아니요 |
| 원장 복원 (E) | 백업 완료 예 · 복원 후 열림 아니요 · 거래 일치 미확인 · 잔액 일치 미확인 · 시험 거래 성공 미확인 |
| 원장 복원 (F) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

<span id="복원한-거래-내역과-새-주문-저장-결과"></span>

## 복원한 원장과 시험 거래를 확인한 결과

한 회차에 백업 다섯 개로 여섯 번 복원을 시도했고 다섯 번은 원장이 열렸습니다. 모두 백업 생성에 성공한 사례입니다. ‘재개 보류’는 실패한 항목이 있다는 뜻이고 ‘판단 보류’는 기록이 부족해 결론을 내릴 수 없다는 뜻입니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 백업 완료 | 재개 6 · 재개 보류 0 · 판단 보류 0 | B, C, D, E |
| 복원 후 열림 | 재개 5 · 재개 보류 1 · 판단 보류 0 | B, C, D |
| 마감 대사와 새 거래 | 재개 2 · 재개 보류 4 · 판단 보류 0 | 없음 |

마감 전에 백업한 B에는 첫 거래 +100만 있어 시험 거래 뒤 잔액이 95였습니다. C는 두 거래가 모두 맞았지만 시작 잔액이 81이라 76이 남았습니다. 두 원장 모두 새 거래를 저장해도 마감 오류가 그대로 남았습니다.

D는 마감 내역과 잔액이 맞았지만 시험에 쓴 연결에서 쓰기를 거부해 잔액 80이 유지됐습니다. E는 작업용 복사본이 손상돼 열리지 않았습니다. A와 재시도 F는 마감 내역과 잔액이 일치했고 새 연결에서도 시험 거래와 잔액 75를 확인했습니다.

<span id="추가-실습--잔액도-건수도-같은데-거래가-다르다면"></span>

## 추가 실습 · 마감 명세와 복원한 거래 대조

<section id="recheck-35" data-recheck="{&quot;methods&quot;:[&quot;건수·잔액·쓰기&quot;,&quot;거래별 대조 포함&quot;],&quot;outcomes&quot;:[&quot;재개 조건 충족&quot;,&quot;재개 보류&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;마감 대조&quot;,&quot;inputs&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;복원 내역 100, -20 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 조건 충족&quot;,&quot;display&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;마감 대조&quot;,&quot;inputs&quot;:&quot;첫 거래 90 · 둘째 거래 -10&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;복원 내역 90, -10 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 보류&quot;,&quot;display&quot;:&quot;첫 거래 90 · 둘째 거래 -10&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;마감 대조&quot;,&quot;inputs&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;복원 내역 100, -20 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 조건 충족&quot;,&quot;display&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

앞의 복원 시도 여섯 건과 별도로 세 건을 시험했습니다. 사례 번호는 A부터 다시 시작합니다. 마감 명세에는 1번 +100, 2번 −20이 있습니다. 각 사례의 두 거래를 새 파일에 넣고 백업한 뒤 다른 파일로 복원했습니다.

첫 기준은 거래 두 건과 잔액 80을 확인하고, 5를 차감한 뒤 원장을 다시 열어 시험 거래와 잔액 75가 남았는지 봅니다. 두 번째 기준은 거래 번호별 금액도 명세와 대조합니다.

**건수·잔액·쓰기 → 거래별 대조 포함**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 마감 대조 | 첫 거래 100 · 둘째 거래 -20 | 재개 조건 충족 → 재개 조건 충족 |
| B · 마감 대조 | 첫 거래 90 · 둘째 거래 -10 | 재개 조건 충족 → 재개 보류 |
| C · 마감 대조 | 첫 거래 100 · 둘째 거래 -20 | 재개 조건 충족 → 재개 조건 충족 |

</details>

</section>

추가 B에서는 1번 거래가 명세보다 10 작고 2번 거래는 10 큽니다. 두 차이가 상쇄돼 마감 잔액은 80입니다. 시험 거래 뒤 다시 열어 보니 세 원장 모두 75였습니다. 거래별로 대조하자 B만 재개를 보류했습니다.

추가 B의 차이는 백업할 때부터 있었습니다. 추가 C는 A와 같은 입력을 새 파일에서 반복한 사례입니다.

### 쓰기 재개 승인을 검토할 원장 복사본

별도 시험에서는 보존한 백업 하나를 파일 세 개로 복원했습니다. 한 복사본에만 시험 거래를 넣고 새 연결에서 3번 거래 −5와 잔액 75를 확인했습니다. 재개 후보에는 시험 거래가 없어야 하고 마감 잔액은 80이어야 합니다. 다음 네 조건은 같은 백업을 사용했습니다.

| 조건 | 검토한 복사본 | 결과 |
| --- | --- | --- |
| R1 | 원장이 열리지만 명세를 제공하지 않음 | 판단 보류 |
| R2 | R1과 같은 파일에 명세를 대조함 | 승인 검토 대상 |
| R3 | 시험 거래가 남아 잔액이 75인 파일 | 재개 보류 |
| R4 | 거래 번호 2만 9로 바꾼 파일 | 재개 보류 |

R4에서는 복원 뒤에 번호만 바꿨습니다. 두 건의 금액과 잔액이 모두 맞아도 명세의 2번 거래가 빠지고 9번 거래가 생겼습니다. R2는 승인 검토 대상입니다. R2의 쓰기 권한은 시험하지 않았고, 서비스를 열거나 그 파일에 새 거래를 쓰지도 않았습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="거래 번호별 금액을 명세와 대조하고 새 연결에서 시험 거래와 잔액을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**잔액이 같아도 거래 번호나 금액이 명세와 다르면 쓰기 재개를 보류하세요.**

추가 B에서 1번 거래는 명세의 +100과 달리 +90, 2번은 −20과 달리 −10이었습니다. 합계는 똑같이 80이었고 시험 거래를 저장한 뒤 다시 열어 본 잔액도 75였습니다.

별도로 보관한 마감 명세와 거래 번호별로 대조하세요. 차이가 난 번호와 양쪽 금액을 승인자에게 넘기세요. 마감 시점에 맞는 복사본을 다시 복원하고 거래별 금액과 잔액을 확인하세요.

시험용 복사본에 다시 접속해 시험 거래와 잔액 75를 확인하세요. 재개 후보는 시험 거래가 없는 다른 복사본이어야 합니다. 후보의 거래 번호별 금액과 마감 잔액 80을 명세와 다시 대조한 뒤 쓰기 재개 승인을 요청하세요. 내역과 잔액이 맞고 쓰기만 제한됐다면 조회를 먼저 허용할지 별도로 검토하세요.

</aside>

기본 E는 원장을 열 수 없다는 사실만으로 재개를 보류합니다. 반면 R1은 원장이 열리지만 명세가 없어 일치 여부를 판단할 수 없습니다. R1에서는 명세를 제공하지 않는 조건만 시험했습니다. 분실한 명세를 복구하는 과정은 확인하지 않았습니다.

```mermaid
flowchart TD
  A{"백업을 복원해 원장을 열었나?"} -->|예| D
  A -->|아니요| A2["격리 상태에서 다시 복원"]
  A -->|미확인| A3["복원 기록 확인"]
  D{"마감 거래별 금액과 잔액이 일치하나?"} -->|예| G
  D -->|아니요| D2["재개 보류 후 마감 내역 대조"]
  D -->|미확인| D3["마감 명세 확인"]
  G{"시험용 복사본에 다시 접속해 시험 거래와 잔액 75를 확인했나?"} -->|예| G1["별도 후보의 거래 번호·금액·마감 잔액 80 재확인"]
  G -->|아니요| G2["재개 보류 후 쓰기 재시험"]
  G -->|미확인| G3["재접속해 거래와 잔액 확인"]
```

원본 백업을 보존하고 별도 환경에 작업용 복사본을 만드세요. 첫 실습의 F는 E에서 보존한 백업으로 새 작업용 복사본을 만들어 복원한 사례입니다. 시험 데이터는 운영 전환 대상에서 제외하세요.

기본 D의 쓰기 제한은 시험에 쓴 연결에만 적용했습니다. 이번 시험은 원장 하나의 조회와 쓰기를 함께 재개하는 조건을 다룹니다. 외부 결제 연동, 복구 소요 시간과 허용 가능한 데이터 손실 범위는 확인하지 않았습니다. 원장과 명세에 같은 오류가 있으면 둘을 대조하는 것만으로는 찾아낼 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 합성 원장의 복원 상태 여섯 가지에 세 규칙을 적용했습니다. 회차당 판정 18개를 담은 두 CSV 파일이 바이트 단위로 같았습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

2026년 12월 19일 확인. CP-9.1은 백업의 신뢰성과 무결성 시험을, CP-10.2는 거래 복구를 다룹니다. 이 실습에서는 잔액이 같아도 거래별 금액이 바뀐 사례로 복원 검사를 시험합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

판정식 비교와 별도로 임시 파일을 사용한 복원 시험을 두 차례 수행했습니다. 매회 여섯 번의 복원 시도가 끝나면 다섯 항목의 관측값을 계획과 대조했습니다. 두 복원 CSV도 일치했습니다.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)

추가 실습 세 건은 별도 프로세스 두 개에서 한 번씩 실행했습니다. 두 JSON 결과가 일치했습니다. 실습 화면은 저장된 결과를 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/trial.py)

2026년 12월 27일에는 재개 후보를 고르는 R1~R4를 두 회차 실행했습니다. 회차마다 백업 하나를 세 파일로 복원하고 명세 제공 여부와 후보 복사본을 바꿔 네 조건을 비교했습니다.

이 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 실행했습니다. 두 회차의 JSON 기록이 바이트 단위로 같았고 사전에 정한 관측 예상과 일치했습니다. 작성자가 합성 입력과 기대값을 함께 정해 운영 환경의 복구 성공률을 추정할 수 없습니다.

[한국어 계획](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.ko.md) · [영어 계획](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.md) · [실행과 검산](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/run.py) · [고정 입력](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/inputs.json) · [사전 기대값](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/expected.json) · [1회 기록](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run1/capture.json) · [2회 기록](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run2/capture.json)
