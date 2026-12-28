---
title: "대량 다운로드만 감시하면 충분할까?"
description: "같은 수신처에 적은 양을 반복 전송하면 하루 동안 보낸 자료를 ID별로 세고 중복을 제거해 반출 규모를 확인합니다."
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
tags: [protection, alerts]
measuredVersions: []
lastReviewed: '2026-12-28'
---

감사팀은 한 번에 500건을 받았습니다. 같은 날 개인 보관함에는 30건씩 네 번 전달됐습니다. 네 번 모두 같은 30건이었다면 조사 순서를 바꾸시겠습니까?

[사례별로 직접 판단하기](#decision-11) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-11" data-reasons="{&quot;A&quot;:&quot;500건 모두 승인한 전달 범위 안에 있습니다.&quot;,&quot;B&quot;:&quot;서로 다른 자료 120건을 승인 범위 밖으로 보냈습니다.&quot;,&quot;C&quot;:&quot;같은 30건을 네 번 보냈습니다. 고유 자료는 30건이지만 위반 검토는 필요합니다.&quot;,&quot;D&quot;:&quot;서로 다른 자료 100건은 우선 조사 기준에 해당합니다.&quot;,&quot;E&quot;:&quot;자료 번호가 없어 중복을 뺄 수 없습니다.&quot;,&quot;F&quot;:&quot;중복을 빼면 80건입니다. 일반 위반 검토를 진행하세요.&quot;,&quot;G&quot;:&quot;한 번에 서로 다른 자료 120건을 보냈습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;한 번에 100건&quot;, &quot;하루 합계 100건&quot;, &quot;범위 밖 고유 100건&quot;]" data-outcomes="[&quot;우선 조사&quot;, &quot;일반 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**대상별 고유 건수를 계산할 수 있나?**

같은 날, 같은 사용자가 같은 수신처로 보낸 자료를 묶습니다. 같은 30건을 네 번 보내면 전체 120건, 중복을 빼면 30건입니다. 승인 범위를 벗어난 자료가 중복을 빼고 100건 이상이면 우선 조사합니다. 그보다 적어도 위반 여부는 따로 검토합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 감사 자료 (A) | 한 번에 가장 많이 보낸 건수 500 · 전체 건수 500 · 중복 제외 500 · 승인 범위 내 예 |
| 서로 다른 네 묶음 (B) | 한 번에 가장 많이 보낸 건수 30 · 전체 건수 120 · 중복 제외 120 · 승인 범위 내 아니요 |
| 같은 묶음 재시도 (C) | 한 번에 가장 많이 보낸 건수 30 · 전체 건수 120 · 중복 제외 30 · 승인 범위 내 아니요 |
| 경계 건수 (D) | 한 번에 가장 많이 보낸 건수 60 · 전체 건수 100 · 중복 제외 100 · 승인 범위 내 아니요 |
| 자료 번호 누락 (E) | 한 번에 가장 많이 보낸 건수 20 · 전체 건수 120 · 중복 제외 미확인 · 승인 범위 내 아니요 |
| 번호 복원 후 집계 (F) | 한 번에 가장 많이 보낸 건수 20 · 전체 건수 120 · 중복 제외 80 · 승인 범위 내 아니요 |
| 단일 반출 (G) | 한 번에 가장 많이 보낸 건수 120 · 전체 건수 120 · 중복 제외 120 · 승인 범위 내 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 전송한 건수와 서로 다른 자료의 수

일곱 묶음에서 건수는 사용자별로 같은 날 같은 수신처에 보낸 자료를 뜻합니다. 자료 번호로 중복을 제거한 건수는 실습에 미리 입력했습니다. 실제 자료를 읽어 중복을 제거하는 과정은 시험하지 않았습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 한 번에 100건 | 우선 조사 2 · 일반 검토 5 · 판단 보류 0 | A, B, D, E |
| 하루 합계 100건 | 우선 조사 7 · 일반 검토 0 · 판단 보류 0 | A, C, E, F |
| 범위 밖 고유 100건 | 우선 조사 3 · 일반 검토 3 · 판단 보류 1 | 없음 |

서로 다른 네 묶음(B)과 재시도(C)는 최댓값도 합계도 같습니다. 합계만 쓰면 정상 감사 자료(A)까지 포함한 일곱 묶음이 모두 우선 조사 대상입니다. 고유 건수로 보면 재시도는 30건입니다.

자료 번호가 없는 묶음(E)은 합계가 120건이어도 몇 건이 겹쳤는지 알 수 없습니다. 번호를 되찾은 상황(F)에서는 고유 80건입니다. 경계에 있는 100건(D)은 이번 기준에 포함했습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="같은 날 같은 사람이 같은 수신처로 보낸 자료를 번호와 버전별로 한 번씩 세세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**소량 반출이 반복되면 수신처별로 서로 다른 자료가 몇 건 나갔는지 세어 보세요.**

30건씩 네 번 전송한 두 사례에서 서로 다른 자료는 각각 30건과 120건이었습니다. 자료 번호를 복구하기 전에는 중복 여부를 판단할 수 없습니다.

분석가는 같은 날 같은 사용자가 보낸 자료 번호와 버전을 대조해 중복을 빼세요. 한 건만으로도 피해가 큰 자료라면 건수 기준에 못 미쳐도 조사하세요.

중복을 뺀 자료 수는 노출 범위를 추정할 때 쓰고, 전송 횟수는 반복 시도를 조사할 때 남겨 두세요.

</aside>

```mermaid
flowchart TD
  A{"같은 날 같은 사람과 수신처의 전송이 승인 범위를 벗어났나?"} -->|예| D
  A -->|아니요| A2["일반 검토"]
  A -->|미확인| A3["승인 범위 확인"]
  D{"중복을 뺀 자료가 100건 이상인가?"} -->|예| D1["우선 조사"]
  D -->|아니요| D2["소량 위반도 별도로 검토"]
  D -->|미확인| D3["자료 번호 복구 후 중복 제거"]
```

분석가는 수신 계정과 자료 번호를 기준으로 같은 자료를 다시 보낸 건은 한 번만 셉니다. 자료가 바뀔 수 있다면 버전까지 포함합니다. 이미 전송된 자료는 수신처의 보관 범위와 삭제 가능성을 확인합니다.

한 건의 원본만으로도 피해가 크다면 건수와 무관하게 별도 조사합니다. 날짜가 바뀌거나 수신처가 나뉘면 이 묶음에서는 빠질 수 있습니다. 다음 시험에는 자정 양쪽에 걸친 작업을 넣으세요.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/11-small-exports/run2/observations.csv)

2026년 12월 19일 확인. SI-4와 AU-6.3은 감시와 기록 간 연관 분석을 다룹니다. 같은 발신자와 수신자를 하루 단위로 묶고 고유 기록 100건부터 먼저 조사하는 기준은 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
