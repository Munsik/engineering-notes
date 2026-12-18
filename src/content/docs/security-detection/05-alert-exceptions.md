---
title: "오탐을 줄이면 좋은 탐지 룰이 될까?"
description: "야간 작업을 예외로 둘 때 줄어드는 조사량과 함께 사라지는 위반 경보를 셉니다."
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
  label: "05. 오탐을 줄이면 좋은 탐지 룰이 될까?"
  order: 5
related:
  - security-detection/01-what-to-detect
  - security-detection/04-event-link
---

밤마다 정산 경보가 쌓입니다. 야간 계정을 통째로 제외하자는 제안이 나왔습니다. 처리할 경보 수가 절반으로 줄어도 실제 위반이 사라진다면 당직자는 이 변경을 받아들일까요?

[사례별로 직접 판단하기](#decision-10) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/plan.json)

## 실습에서 확인할 조건

<section id="decision-10" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;J&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;기존 경보&quot;, &quot;야간 계정 제외&quot;, &quot;승인 범위만 제외&quot;]" data-outcomes="[&quot;경보&quot;, &quot;제외&quot;, &quot;판단 보류&quot;]" data-start="0">

**예외가 승인한 작업과 수신처가 모두 맞나?**

한 행은 검토가 끝난 전송 한 건입니다. 위반 여부는 수신처 조사로 따로 정했습니다. 경보를 띄울 대상을 골라 보세요. 예외는 승인한 야간 작업 번호와 수신처가 모두 일치할 때만 인정합니다. 정답은 조건식에서 읽지 않습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정기 정산 (A) | 기존 경보 1 · 야간 계정 1 · 승인 작업 1 · 수신처 일치 1 |
| 다른 수신처 (B) | 기존 경보 1 · 야간 계정 1 · 승인 작업 1 · 수신처 일치 0 |
| 승인된 재시도 (C) | 기존 경보 1 · 야간 계정 1 · 승인 작업 1 · 수신처 일치 1 |
| 임의 작업 (D) | 기존 경보 1 · 야간 계정 1 · 승인 작업 0 · 수신처 일치 1 |
| 주간 점검 (E) | 기존 경보 1 · 야간 계정 0 · 승인 작업 0 · 수신처 일치 1 |
| 무단 전송 (F) | 기존 경보 1 · 야간 계정 0 · 승인 작업 0 · 수신처 일치 0 |
| 재전송 위반 (G) | 기존 경보 1 · 야간 계정 0 · 승인 작업 0 · 수신처 일치 0 |
| 복구 시험 (H) | 기존 경보 1 · 야간 계정 0 · 승인 작업 1 · 수신처 일치 1 |
| 탐지 기록 누락 (I) | 기존 경보 0 · 야간 계정 0 · 승인 작업 0 · 수신처 일치 0 |
| 정상 마감 (J) | 기존 경보 0 · 야간 계정 1 · 승인 작업 1 · 수신처 일치 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 10건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (10건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 기존 경보 | 경보 8 · 제외 2 · 판단 보류 0 | A, C, E, H, I |
| 야간 계정 제외 | 경보 4 · 제외 6 · 판단 보류 0 | B, D, E, H, I |
| 승인 범위만 제외 | 경보 6 · 제외 4 · 판단 보류 0 | E, H, I |

기존 경보 8건 중 위반은 4건입니다. 야간 계정을 제외하면 경보는 4건으로 줄지만 실제 위반도 2건만 남습니다. 경보 중 위반 비율인 정밀도는 두 경우 모두 50%입니다. 위반 5건 중 잡아낸 비율인 재현율은 80%에서 40%로 떨어집니다.

승인 범위만 제외하면 정기 정산(A)과 승인된 재시도(C)가 빠집니다. 남은 경보 6건 중 4건이 위반입니다. 수신처 변경(B)과 임의 작업(D)은 남지만 처음부터 경보가 없던 위반(I)은 세 조건 모두 놓칩니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"예외가 승인한 작업과 수신처가 모두 맞나?"}
  A -->|예| B["예외로 분류하고 표본 재검사"]
  A -->|아니요| C["원래 경보를 유지"]
```

당직 책임자는 변경 전후의 경보 번호를 대조하고 사라진 위반부터 검토합니다. 예외를 좁힌 뒤에는 경보가 없던 전송도 수신 원장과 대조합니다. 새 미탐이 생기면 예외를 철회합니다.

조사 한 건의 시간이 모두 같다는 근거는 없습니다. 경보가 8건에서 6건으로 줄어도 업무 시간이 25% 줄었다고 보고하려면 별도로 처리 시간을 재야 합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4.5, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
