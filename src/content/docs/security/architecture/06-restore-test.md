---
title: "백업에 성공했다면 복구도 가능할까?"
description: "백업 파일을 직접 복원한 뒤 누락된 거래와 잘못된 잔액, 새 거래 실패를 확인합니다."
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
  label: "06. 백업에 성공했다면 복구도 가능할까?"
  order: 6
related:
  - security/architecture/04-outage-policy
  - security/assurance/01-enforcement-proof
---

어젯밤 백업 작업이 성공했습니다. 복구한 데이터베이스도 열립니다. 그런데 마감 직전 거래가 빠졌거나 새 주문을 받을 수 없다면 영업을 재개해도 될까요?

[사례별로 직접 판단하기](#decision-35) · [추가 실습](#recheck-35) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 6건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-35" data-reasons="{&quot;A&quot;:&quot;거래 내역과 잔액이 일치하고 새 거래도 저장됐습니다.&quot;,&quot;B&quot;:&quot;마감 거래 한 건이 빠졌습니다. 마감 시점이 맞는 사본으로 다시 복원하세요.&quot;,&quot;C&quot;:&quot;거래 내역은 맞지만 잔액은 80이 아닌 81입니다.&quot;,&quot;D&quot;:&quot;마감 내역은 맞아도 새 거래를 저장할 수 없습니다.&quot;,&quot;E&quot;:&quot;손상된 사본이 열리지 않습니다. 보존한 백업에서 다시 복원하세요.&quot;,&quot;F&quot;:&quot;다시 복원한 뒤 거래와 잔액을 대조하고 새 거래 저장까지 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;백업 완료&quot;, &quot;복원 후 열림&quot;, &quot;마감 대사와 새 거래&quot;]" data-outcomes="[&quot;재개&quot;, &quot;재개 보류&quot;, &quot;판단 보류&quot;]" data-start="1">

**마감 거래와 잔액이 맞고 새 거래도 저장되는가?**

복원한 원장에 마감 거래 두 건이 정확히 남아 있고 잔액은 80이어야 합니다. 5를 차감하는 시험 거래와 새 잔액 75까지 함께 저장돼야 읽기와 쓰기를 재개합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정상 마감 (A) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 예 |
| 마감 전 사본 (B) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 아니요 · 잔액 일치 아니요 · 시험 거래 성공 예 |
| 잘못된 잔액 (C) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 아니요 · 시험 거래 성공 예 |
| 쓰기 제한 (D) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 아니요 |
| 손상된 사본 (E) | 백업 완료 예 · 복원 후 열림 아니요 · 거래 일치 미확인 · 잔액 일치 미확인 · 시험 거래 성공 미확인 |
| 정상 사본으로 재시도 (F) | 백업 완료 예 · 복원 후 열림 예 · 거래 일치 예 · 잔액 일치 예 · 시험 거래 성공 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 복원한 거래 내역과 새 주문 저장 결과

복원 시도 6건에는 같은 백업을 다시 복원한 시도도 포함됩니다. 백업 생성에 모두 성공한 사례만 골랐으므로 생성 단계의 실패 가능성은 평가하지 않았습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 백업 완료 | 재개 6 · 재개 보류 0 · 판단 보류 0 | B, C, D, E |
| 복원 후 열림 | 재개 5 · 재개 보류 1 · 판단 보류 0 | B, C, D |
| 마감 대사와 새 거래 | 재개 2 · 재개 보류 4 · 판단 보류 0 | 없음 |

백업 다섯 개를 만들고 재시도를 포함해 여섯 번 복원했습니다. 다섯 번은 원장을 열 수 있었습니다. 마감 전 사본(B)에는 금액이 100인 첫 거래만 있었습니다. 여기서 5를 차감하니 95가 남았습니다. 마감 내역이 정확한 A와 F에서는 80에서 75로 바뀌었습니다.

거래 두 건이 모두 있는 C는 잔액이 이미 81이어서 새 거래를 저장한 뒤에도 76으로 차이가 남았습니다. 반대로 D는 마감 내역이 맞았지만 쓰기가 거부돼 잔액이 80 그대로였습니다. E는 복원용 사본이 손상돼 거래 대조 자체를 할 수 없었습니다.

## 추가 실습 · 잔액도 건수도 같은데 거래가 다르다면

<section id="recheck-35" data-recheck="{&quot;methods&quot;:[&quot;건수·잔액·쓰기&quot;,&quot;거래별 대조 포함&quot;],&quot;outcomes&quot;:[&quot;재개 조건 충족&quot;,&quot;재개 보류&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;마감 명세대로 복원&quot;,&quot;inputs&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;복원 내역 100, -20 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 조건 충족&quot;,&quot;display&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;같은 잔액의 다른 거래&quot;,&quot;inputs&quot;:&quot;첫 거래 90 · 둘째 거래 -10&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;복원 내역 90, -10 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 보류&quot;,&quot;display&quot;:&quot;첫 거래 90 · 둘째 거래 -10&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;정상 입력으로 재시험&quot;,&quot;inputs&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;복원 내역 100, -20 · 잔액 변화 80 → 75&quot;,&quot;reference&quot;:&quot;재개 조건 충족&quot;,&quot;display&quot;:&quot;첫 거래 100 · 둘째 거래 -20&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

새 임시 파일에 두 거래를 저장하고 각각 백업한 뒤 별도 파일에 복원했습니다. 마감 명세는 +100과 −20입니다. 먼저 두 건, 잔액 80, 시험 거래 −5와 잔액 75가 다시 열어도 남는지 봅니다. 다음은 마감 거래별 금액까지 확인합니다.

추가 시험 3건입니다. 사례 번호는 A부터 다시 시작합니다.

**건수·잔액·쓰기 → 거래별 대조 포함**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 마감 명세대로 복원 | 첫 거래 100 · 둘째 거래 -20 | 재개 조건 충족 → 재개 조건 충족 |
| B · 같은 잔액의 다른 거래 | 첫 거래 90 · 둘째 거래 -10 | 재개 조건 충족 → 재개 보류 |
| C · 정상 입력으로 재시험 | 첫 거래 100 · 둘째 거래 -20 | 재개 조건 충족 → 재개 조건 충족 |

</details>

</section>

B의 +90과 −10은 합계가 80입니다. 시험 거래도 저장됐고 다시 열어 본 잔액도 75였습니다. 세 경우 모두 첫 기준을 통과했지만 거래별 금액을 비교하면 B만 보류됩니다.

앞의 복원 시도 여섯 건과 구분한 추가 시험입니다. C는 정상 입력을 반복한 대조군입니다. 복구 담당자는 별도로 보관한 마감 명세와 비교한 뒤 실제 업무의 복구 시간과 허용 손실도 확인해야 합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="마감 명세와 거래별 금액을 대조하고 시험 거래를 저장한 뒤 원장을 다시 열어 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**잔액이 같아도 거래별 금액이 다르면 쓰기 재개를 보류하세요.**

추가 실습에서 +100과 −20을 +90과 −10으로 바꿔도 잔액은 80이었습니다. 두 원장 모두 5를 차감하고 다시 열어 보니 잔액이 75로 같았습니다.

거래가 빠지거나 금액이 다르면 쓰기 재개를 보류하세요. 마감 내역을 담은 백업인지 확인한 뒤 다시 복원하고 시험 거래까지 재확인하세요. 거래 내역이 일치하고 쓰기만 제한된 경우에는 조회부터 열 수 있는지 별도로 판단하세요.

두 거래의 합계만 다시 계산하면 서로 반대 방향으로 난 금액 차이가 상쇄됩니다. 재개 승인자에게는 차이가 난 거래 번호와 각 금액을 함께 넘기세요.

</aside>

첫 실습의 E는 원장이 열리지 않아 거래 내역을 몰라도 재개를 거절할 수 있습니다. 반대로 원장은 열리는데 비교할 마감 명세를 잃어버렸다면 일치 여부는 미확인입니다. 명세를 복구할 때까지 재개 결정을 미룹니다. 명세 분실은 실험 건수에 넣지 않은 가정입니다.

```mermaid
flowchart TD
  A{"백업을 복원해 원장을 열었나?"} -->|예| D
  A -->|아니요| A2["격리 상태에서 다시 복원"]
  A -->|미확인| A3["복원 기록 확인"]
  D{"마감 거래별 금액과 잔액이 일치하나?"} -->|예| G
  D -->|아니요| D2["재개 보류 후 마감 내역 대조"]
  D -->|미확인| D3["마감 명세 확인"]
  G{"재접속해 시험 거래와 잔액 75를 확인했나?"} -->|예| G1["시험 데이터를 뺀 뒤 재개 승인 검토"]
  G -->|아니요| G2["재개 보류 후 쓰기 재시험"]
  G -->|미확인| G3["재접속해 거래와 잔액 확인"]
```

복구 담당자는 원본 백업을 보존하고 분리된 환경에 사본을 복원합니다. 마감 명세와 대조하고 시험 거래를 반영한 뒤 연결을 새로 열어 확인합니다. 첫 실습에서는 손상된 작업 사본(E)을 버리고 보존한 백업에서 다시 복원했습니다(F). 시험 데이터는 운영 전환 대상에서 제외합니다.

조회만 먼저 허용하기로 했다면 첫 실습에서 쓰기가 제한된 D도 조회 재개를 따로 검토할 수 있습니다. 이번 시험은 단일 원장의 읽기와 쓰기를 함께 재개하는 조건입니다. 외부 결제 연동과 복구 소요 시간, 허용 가능한 데이터 손실 범위는 검증하지 않았습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

2026년 12월 19일 확인. CP-9.1은 백업의 신뢰성과 무결성 시험을, CP-10.2는 거래 복구를 다룹니다. 이 실습에서는 잔액이 같아도 거래별 금액이 바뀐 사례로 복원 검사를 시험합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

위 판정식 비교와 별도로 임시 파일에서 백업과 복원을 두 번씩 실행했습니다. 각 회차가 끝나면 거래·잔액·쓰기 등 관측값을 사전 입력과 대조했습니다. 두 회차의 복구 기록도 일치했습니다.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/35/trial.py)
