---
title: "오탐을 줄이면 좋은 탐지 룰이 될까?"
description: "야간 정산 경보를 줄일 때 계정 전체를 제외하면 위반도 놓칠 수 있습니다. 작업 번호와 수신처로 예외를 좁혀 미탐을 다시 셉니다."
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
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

야간 정산 경보가 쌓이자 당직팀에서 정산 계정을 예외로 두자는 제안이 나왔습니다. 같은 계정으로 평소와 다른 수신처에 보낸 파일까지 조사 목록에서 빼도 될까요?

[사례별로 직접 판단하기](#decision-10) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 10건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-10" data-reasons="{&quot;A&quot;:&quot;작업과 수신처가 모두 승인 범위 안에 있습니다.&quot;,&quot;B&quot;:&quot;야간 작업 승인은 바뀐 수신처까지 포함하지 않습니다.&quot;,&quot;C&quot;:&quot;승인된 작업을 같은 수신처로 다시 보냈습니다.&quot;,&quot;D&quot;:&quot;수신처가 맞아도 이 작업은 승인받지 않았습니다.&quot;,&quot;E&quot;:&quot;별도 조사에서 정상 점검으로 확인했습니다.&quot;,&quot;F&quot;:&quot;조사에서 승인받지 않은 전송을 확인했습니다.&quot;,&quot;G&quot;:&quot;재전송도 승인 범위를 벗어났습니다.&quot;,&quot;H&quot;:&quot;별도 조사에서 정상 복구 시험으로 확인했습니다.&quot;,&quot;I&quot;:&quot;원래 경보가 없었습니다. 예외를 조정해도 이 위반은 잡히지 않습니다.&quot;,&quot;J&quot;:&quot;승인한 작업과 수신처로 마감했고 경보도 없었습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;J&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;기존 경보&quot;, &quot;야간 계정 제외&quot;, &quot;승인 범위만 제외&quot;]" data-outcomes="[&quot;경보&quot;, &quot;제외&quot;, &quot;판단 보류&quot;]" data-start="0">

**작업 번호와 수신처가 모두 승인 내역과 맞나?**

한 행은 검토가 끝난 전송 한 건입니다. 위반 여부는 수신처 조사로 따로 정했습니다. 경보를 띄울 대상을 골라 보세요. 예외는 승인한 야간 작업 번호와 수신처가 모두 일치할 때만 인정합니다. 정답은 조건식에서 읽지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정기 정산 (A) | 기존 경보 예 · 야간 계정 예 · 승인 작업 예 · 수신처 일치 예 |
| 다른 수신처 (B) | 기존 경보 예 · 야간 계정 예 · 승인 작업 예 · 수신처 일치 아니요 |
| 승인된 재시도 (C) | 기존 경보 예 · 야간 계정 예 · 승인 작업 예 · 수신처 일치 예 |
| 임의 작업 (D) | 기존 경보 예 · 야간 계정 예 · 승인 작업 아니요 · 수신처 일치 예 |
| 주간 점검 (E) | 기존 경보 예 · 야간 계정 아니요 · 승인 작업 아니요 · 수신처 일치 예 |
| 무단 전송 (F) | 기존 경보 예 · 야간 계정 아니요 · 승인 작업 아니요 · 수신처 일치 아니요 |
| 재전송 위반 (G) | 기존 경보 예 · 야간 계정 아니요 · 승인 작업 아니요 · 수신처 일치 아니요 |
| 복구 시험 (H) | 기존 경보 예 · 야간 계정 아니요 · 승인 작업 예 · 수신처 일치 예 |
| 탐지 기록 누락 (I) | 기존 경보 아니요 · 야간 계정 아니요 · 승인 작업 아니요 · 수신처 일치 아니요 |
| 정상 마감 (J) | 기존 경보 아니요 · 야간 계정 예 · 승인 작업 예 · 수신처 일치 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 예외 적용으로 사라진 위반 경보

수신처를 조사해 전송 10건을 위반 5건과 정상 5건으로 구분했습니다. 마지막 열에는 놓친 위반과 잘못 울린 경보를 함께 표시했습니다.

| 비교 기준 | 판정 결과 (10건) | 오탐과 미탐 |
| --- | --- | --- |
| 기존 경보 | 경보 8 · 제외 2 · 판단 보류 0 | A, C, E, H, I |
| 야간 계정 제외 | 경보 4 · 제외 6 · 판단 보류 0 | B, D, E, H, I |
| 승인 범위만 제외 | 경보 6 · 제외 4 · 판단 보류 0 | E, H, I |

기존 경보 8건 중 위반은 4건입니다. 야간 계정을 제외하면 경보는 4건으로 줄지만 위반 5건 중 경보에 잡힌 건은 2건뿐입니다. 경보 중 위반 비율인 정밀도는 두 경우 모두 50%입니다. 위반 5건 중 잡아낸 비율인 재현율은 80%에서 40%로 떨어집니다.

승인 범위만 제외하면 정기 정산(A)과 승인된 재시도(C)가 빠집니다. 남은 경보 6건 중 4건이 위반입니다. 수신처 변경(B)과 임의 작업(D)은 남지만 처음부터 경보가 없던 위반(I)은 세 조건 모두 놓칩니다.

**승인 정보가 틀리면 어떻게 될까요?** [두 회차의 경보를 그대로 두고](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py) 수신처 재조사로 A만 위반으로 바뀌었다고 가정했습니다. 작업 번호와 수신처를 함께 보는 규칙은 여전히 A를 제외합니다. 전체 위반은 5건에서 6건으로, 놓친 위반은 1건에서 2건으로 늘어납니다. 승인 이력이 뒤집히면 해당 기간의 제외 목록부터 다시 조사하세요. 합성 정답을 바꿔 본 계산입니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="예외로 빠진 전송을 수신처 조사 기록과 맞춰 보고, 처음부터 경보가 없던 전송도 따로 살펴보세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**야간 정산 경보는 작업 번호와 수신처가 모두 승인 내역과 맞을 때만 제외하세요.**

실습에서 야간 계정을 통째로 제외하자 경보는 8건에서 4건으로 줄었지만 위반 5건 중 찾아낸 건수도 4건에서 2건으로 줄었습니다. 예외를 승인 범위로 좁히자 경보는 6건이었고 위반 4건을 그대로 찾았습니다.

당직 책임자는 예외 적용 전후에 사라진 경보를 한 건씩 대조하세요. 위반이 새로 빠지면 예외를 철회하고, 처음부터 경보가 없던 전송은 별도로 점검하세요.

예외를 철회한 뒤에는 평소 정산 파일과 다른 수신처로 보낸 시험 파일을 다시 대조하세요. 야간 경보 총량만 보면 어느 쪽이 돌아왔는지 모릅니다.

</aside>

예외 적용을 결정할 때는 경보가 없는 경우와 경보 이력을 조회하지 못한 경우를 구분합니다. 전송 I는 처음부터 경보가 없었습니다. 반대로 야간 작업 번호만 보이고 수신처 승인 기록을 불러올 수 없다면 기존 경보를 남겨 둡니다. 이 가정은 표의 열 건에 포함되지 않습니다.

```mermaid
flowchart TD
  A{"기존 경보가 있었나?"} -->|예| D
  A -->|아니요| A2["무경보 표본에서 놓친 위반 점검"]
  A -->|미확인| A3["경보 원본 확인"]
  D{"야간 계정과 승인 작업 번호 및 수신처가 모두 맞나?"} -->|예| D1["예외 적용 후 표본 재검사"]
  D -->|아니요| D2["원래 경보 유지"]
  D -->|미확인| D3["예외 적용 전 승인 기록 확인"]
```

당직 책임자는 변경 전후의 경보 번호를 대조하고 사라진 위반부터 검토합니다. 예외를 좁힌 뒤에는 경보가 없던 전송도 수신 원장과 대조합니다. 새 미탐이 생기면 예외를 철회합니다.

조사 한 건의 시간이 모두 같다는 근거는 없습니다. 경보가 8건에서 6건으로 줄어도 업무 시간이 25% 줄었다고 보고하려면 별도로 처리 시간을 재야 합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/10-alert-exceptions/run2/observations.csv)

2026년 12월 19일 확인. SI-4.5는 경보를 만들 조건을 조직이 정하도록 합니다. 이 사례의 야간 계정, 작업, 수신처 조건은 경보 예외를 시험하기 위해 골랐습니다. 예외로 빠진 전송도 AU-6의 검토 대상에 넣을 수 있습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4.5, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
