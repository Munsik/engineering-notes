---
title: "백업에 성공했다면 복구도 가능할까?"
description: "백업 파일을 직접 복원한 뒤 누락된 거래와 잘못된 잔액, 새 거래 실패를 확인합니다."
head:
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

[사례별로 직접 판단하기](#decision-35) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/plan.json)

## 실습에서 확인할 조건

<section id="decision-35" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;백업 완료&quot;, &quot;복원 후 열림&quot;, &quot;마감 대사와 새 거래&quot;]" data-outcomes="[&quot;재개&quot;, &quot;재개 보류&quot;, &quot;판단 보류&quot;]" data-start="1">

**마감 거래와 잔액이 맞고 새 거래도 저장되는가?**

이 가상 원장은 마감 거래 두 건과 잔액 80이 필요합니다. 백업을 복원한 뒤 거래 목록과 잔액을 각각 대조하고 5를 차감하는 시험 거래를 저장합니다. 마지막 열은 새 거래와 잔액 변경이 함께 저장됐는지 보여 줍니다. 업무 재개에는 모든 확인이 필요합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정상 마감 (A) | 백업 완료 1 · 복원 후 열림 1 · 거래 일치 1 · 잔액 일치 1 · 시험 거래 성공 1 |
| 마감 전 사본 (B) | 백업 완료 1 · 복원 후 열림 1 · 거래 일치 0 · 잔액 일치 0 · 시험 거래 성공 1 |
| 잘못된 잔액 (C) | 백업 완료 1 · 복원 후 열림 1 · 거래 일치 1 · 잔액 일치 0 · 시험 거래 성공 1 |
| 쓰기 제한 (D) | 백업 완료 1 · 복원 후 열림 1 · 거래 일치 1 · 잔액 일치 1 · 시험 거래 성공 0 |
| 손상된 사본 (E) | 백업 완료 1 · 복원 후 열림 0 · 거래 일치 미확인 · 잔액 일치 미확인 · 시험 거래 성공 미확인 |
| 정상 사본으로 재시도 (F) | 백업 완료 1 · 복원 후 열림 1 · 거래 일치 1 · 잔액 일치 1 · 시험 거래 성공 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 6건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 백업 완료 | 재개 6 · 재개 보류 0 · 판단 보류 0 | B, C, D, E |
| 복원 후 열림 | 재개 5 · 재개 보류 1 · 판단 보류 0 | B, C, D |
| 마감 대사와 새 거래 | 재개 2 · 재개 보류 4 · 판단 보류 0 | 없음 |

백업 다섯 개를 만들고 재시도를 포함해 여섯 번 복원했습니다. 다섯 번은 원장을 열 수 있었습니다. 마감 전 사본(B)에는 금액이 100인 첫 거래만 있었습니다. 여기서 5를 차감하니 95가 남았습니다. 마감 내역이 정확한 A와 F에서는 80에서 75로 바뀌었습니다.

거래 두 건이 모두 있는 C는 잔액이 이미 81이어서 새 거래를 저장한 뒤에도 76으로 차이가 남았습니다. 반대로 D는 마감 내역이 맞았지만 쓰기가 거부돼 잔액이 80 그대로였습니다. E는 복원용 사본이 손상돼 거래 대조 자체를 할 수 없었습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"마감 거래와 잔액이 맞고 새 거래도 저장되는가?"}
  A -->|예| B["업무 재개 조건 충족"]
  A -->|아니요| C["격리 상태에서 원인 확인 후 다시 복원"]
```

복구 담당자는 원본 백업을 보존하고 분리된 환경에 사본을 복원합니다. 마감 명세와 대조하고 시험 거래를 반영한 뒤 연결을 새로 열어 확인합니다. E에서 손상시킨 작업용 파일을 버리고 같은 백업에서 다시 복원한 결과가 F입니다. 시험 데이터는 운영 전환 대상에서 제외합니다.

조회만 먼저 허용하기로 했다면 D에서도 조회 재개를 따로 검토할 수 있습니다. 이번 시험은 단일 원장의 읽기와 쓰기를 함께 재개하는 조건입니다. 외부 결제 연동과 복구 소요 시간, 허용 가능한 데이터 손실 범위는 검증하지 않았습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CP-9.1, CP-10.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

위 판정식 비교와 별도로 임시 파일에서 백업과 복원을 두 번씩 실행했습니다. 각 회차가 끝나면 거래·잔액·쓰기 등 관측값을 사전 입력과 대조했습니다. 두 회차의 복구 기록도 일치했습니다.

[restore.py](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore.py) · [README](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/README.md) · [CSV 1](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore1.csv) · [CSV 2](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/35-restore-test/restore2.csv)

[SQLite Online Backup API](https://www.sqlite.org/backup.html) · [Python 3.12 Connection.backup](https://docs.python.org/3.12/library/sqlite3.html#sqlite3.Connection.backup)
