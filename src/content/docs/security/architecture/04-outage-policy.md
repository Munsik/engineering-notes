---
title: "보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?"
description: "승인 서비스 장애 중에도 계속할 수 있는 조회와 멈춰야 하는 지급을 구분합니다."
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
  label: "04. 보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
---

승인 서비스가 멈춘 사이 고객은 잔액을 확인하려 하고 자금팀은 지급을 요청합니다. 두 업무를 모두 막으면 어떤 일이 생길까요? 복구 뒤 대기 중인 지급을 누가 다시 승인해야 할까요?

[사례별로 직접 판단하기](#decision-13) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-13" data-reasons="{&quot;A&quot;:&quot;승인 서버가 지급을 허용했습니다.&quot;,&quot;B&quot;:&quot;유효한 대체 증명이 있어 잔액만 조회할 수 있습니다.&quot;,&quot;C&quot;:&quot;잔액 조회용 증명으로는 지급할 수 없습니다. 승인 서버가 복구되면 다시 확인하세요.&quot;,&quot;D&quot;:&quot;대체 증명이 만료됐습니다. 유효한 증명을 확인할 때까지 기다리세요.&quot;,&quot;E&quot;:&quot;복구 뒤 승인 서버가 지급을 거절했습니다.&quot;,&quot;F&quot;:&quot;복구 뒤 새 승인을 받았습니다. 중복 처리 여부를 확인하고 진행하세요.&quot;,&quot;G&quot;:&quot;대체 증명이 유효한지 확인할 기록을 복구하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;장애 중 모두 허용&quot;, &quot;장애 중 모두 거절&quot;, &quot;제한 조회만 예외&quot;]" data-outcomes="[&quot;진행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**온라인 승인 결과를 확인할 수 있나?**

승인 서버가 응답하면 그 결과를 따릅니다. 장애 중에는 유효한 대체 증명이 있는 잔액 조회만 허용합니다. 지급은 서버가 복구돼 승인을 확인할 때까지 보류합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정상 지급 (A) | 승인 서버 응답 예 · 온라인 승인 예 · 지급 요청 · 유효한 대체 증명 아니요 |
| 잔액 확인 (B) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 예 |
| 대기 지급 (C) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 지급 요청 · 유효한 대체 증명 예 |
| 만료된 대체 증명 (D) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 아니요 |
| 복구 후 기한 경과 (E) | 승인 서버 응답 예 · 온라인 승인 아니요 · 지급 요청 · 유효한 대체 증명 예 |
| 재승인 지급 (F) | 승인 서버 응답 예 · 온라인 승인 예 · 지급 요청 · 유효한 대체 증명 아니요 |
| 증명 기록 누락 (G) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 미확인 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 장애 중 잔액 조회와 지급의 처리 기준

일곱 요청에 세 가지 장애 대응 방식을 적용했습니다. 대체 증명이 유효해도 요청한 업무에 따라 처리 방식이 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 장애 중 모두 허용 | 진행 6 · 거절 1 · 판단 보류 0 | C, D, G |
| 장애 중 모두 거절 | 진행 2 · 거절 5 · 판단 보류 0 | B, C, D, G |
| 제한 조회만 예외 | 진행 3 · 거절 1 · 판단 보류 3 | 없음 |

장애 중 일괄 허용하면 대기 지급(C)까지 진행됩니다. 반대로 모두 거절하면 유효한 대체 증명이 있는 잔액 확인(B)이 막힙니다. 두 건 모두 승인 서비스는 같은 상태입니다. 업무별로 허용한 대안이 다릅니다.

만료된 증명(D)은 대체 수단으로 쓸 수 없습니다. 복구 뒤 기한이 지났다고 확인한 지급(E)은 거절하고 다시 승인한 지급(F)만 진행합니다. 보류를 최종 거절로 기록하면 재처리 목록에 남기기 어렵습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="대체 증명이 허용하는 업무와 기한을 보고, 대기 지급은 복구 뒤 승인과 중복 여부를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**승인 서비스 장애 때는 지급을 보류하고 유효한 대체 증명이 있는 잔액 조회만 허용하세요.**

모두 거절하는 기준은 잔액 조회(B)를 막았고, 모두 허용하는 기준은 승인 대기 중인 지급(C)까지 처리했습니다.

장애 대응 절차에 조회할 수 있는 항목과 증명의 만료 시각을 적으세요. 증명이 만료되면 조회도 보류하고, 지급은 복구 뒤 중복 여부와 승인을 확인한 다음 처리하세요.

대기 중인 지급을 넘길 때 원래 요청 번호를 유지하세요. 복구 전후에 같은 요청이 처리됐는지 지급 원장에서 대조할 기준입니다.

</aside>

```mermaid
flowchart TD
  A{"승인 서버가 응답했나?"} -->|예| A1["서버의 허용 또는 거절 판정 적용"]
  A -->|아니요| D
  A -->|미확인| A3["응답 상태를 확인할 때까지 보류"]
  D{"유효한 대체 증명이 있는 잔액 조회인가?"} -->|예| D1["잔액만 조회"]
  D -->|아니요| D2["승인 복구까지 보류"]
  D -->|미확인| D3["대체 증명 확인 전 보류"]
```

자금팀은 장애 중 쌓인 지급 번호와 이미 처리된 번호부터 대조합니다. 조회 담당자는 대체 증명의 기한과 노출한 항목을 확인합니다. 복구 시 정상 경로로 전환하고 예외를 해제합니다.

잔액 조회조차 허용할 수 없는 업무라면 서버가 복구될 때까지 조회도 보류합니다. 실제 대기열의 처리 능력과 고객 대기 시간은 이 판정표에서 알 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

2026년 12월 19일 확인. SC-24는 장애 때 유지할 상태를, CP-2는 비상 계획을 다룹니다. 대체 증명이 있을 때 잔액만 보여 주고 지급은 보류하는 선택은 이 업무의 복구 정책입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
