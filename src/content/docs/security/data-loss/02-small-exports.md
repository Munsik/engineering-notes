---
title: "대량 다운로드만 감시하면 충분할까?"
description: "한 번에 내려받은 양과 하루 동안 같은 수신처로 나간 고유 자료 수를 비교합니다."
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
  label: "02. 대량 다운로드만 감시하면 충분할까?"
  order: 2
related:
  - security/data-loss/01-read-vs-send
  - security-detection/05-alert-exceptions
---

감사팀은 한 번에 500건을 받았습니다. 같은 날 개인 보관함에는 30건씩 네 번 전달됐습니다. 네 번 모두 같은 30건이었다면 조사 순서를 바꾸시겠습니까?

[사례별로 직접 판단하기](#decision-11) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/plan.json)

## 실습에서 확인할 조건

<section id="decision-11" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;한 번에 100건&quot;, &quot;하루 합계 100건&quot;, &quot;범위 밖 고유 100건&quot;]" data-outcomes="[&quot;우선 조사&quot;, &quot;일반 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**대상별 고유 건수를 계산할 수 있나?**

같은 날, 같은 사용자와 수신처를 한 묶음으로 봅니다. 이 업무에서는 승인 범위 밖의 고유 자료가 100건 이상이면 우선 조사합니다. 합계에는 중복이 포함됩니다. 고유 건수는 자료 번호로 중복을 제거한 입력값입니다. 100건 미만도 별도 위반 검토 대상입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 감사 자료 (A) | 최대 한 번 500 · 합계 500 · 고유 건수 500 · 승인 범위 내 1 |
| 서로 다른 네 묶음 (B) | 최대 한 번 30 · 합계 120 · 고유 건수 120 · 승인 범위 내 0 |
| 같은 묶음 재시도 (C) | 최대 한 번 30 · 합계 120 · 고유 건수 30 · 승인 범위 내 0 |
| 경계 건수 (D) | 최대 한 번 60 · 합계 100 · 고유 건수 100 · 승인 범위 내 0 |
| 자료 번호 누락 (E) | 최대 한 번 20 · 합계 120 · 고유 건수 미확인 · 승인 범위 내 0 |
| 번호 복원 후 집계 (F) | 최대 한 번 20 · 합계 120 · 고유 건수 80 · 승인 범위 내 0 |
| 단일 반출 (G) | 최대 한 번 120 · 합계 120 · 고유 건수 120 · 승인 범위 내 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 한 번에 100건 | 우선 조사 2 · 일반 검토 5 · 판단 보류 0 | A, B, D, E |
| 하루 합계 100건 | 우선 조사 7 · 일반 검토 0 · 판단 보류 0 | A, C, E, F |
| 범위 밖 고유 100건 | 우선 조사 3 · 일반 검토 3 · 판단 보류 1 | 없음 |

서로 다른 네 묶음(B)과 재시도(C)는 최댓값도 합계도 같습니다. 합계만 쓰면 정상 감사 자료(A)까지 포함한 일곱 묶음이 모두 우선 조사 대상입니다. 고유 건수로 보면 재시도는 30건입니다.

자료 번호가 없는 묶음(E)은 합계가 120건이어도 몇 건이 겹쳤는지 알 수 없습니다. 번호를 되찾은 상황(F)에서는 고유 80건입니다. 경계에 있는 100건(D)은 이번 기준에 포함했습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"대상별 고유 건수를 계산할 수 있나?"}
  A -->|예| B["승인 범위와 기준 건수 대조"]
  A -->|아니요| C["자료 번호와 전송 묶음부터 복원"]
```

분석가는 수신 계정과 자료 번호를 기준으로 재시도를 접습니다. 자료가 바뀔 수 있다면 버전까지 포함합니다. 이미 전송된 자료는 수신처의 보관 범위와 삭제 가능성을 확인합니다.

한 건의 원본만으로도 피해가 크다면 건수와 무관하게 별도 조사합니다. 날짜가 바뀌거나 수신처가 나뉘면 이 묶음에서는 빠질 수 있습니다. 다음 시험에는 자정 양쪽에 걸친 작업을 넣으세요.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
