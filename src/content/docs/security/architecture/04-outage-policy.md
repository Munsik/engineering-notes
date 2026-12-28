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
  label: "04. 승인 장애와 지급 보류"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
tags: [incidents, protection]
measuredVersions: []
lastReviewed: '2026-12-27'
---

고객은 잔액을 확인하려 하고 자금팀은 지급을 요청했습니다. 지금은 승인 서비스가 응답하지 않습니다. 두 업무 중 무엇을 계속할 수 있을까요? 복구 뒤 같은 지급이 두 번 나가지 않게 하려면 어떤 기록을 대조해야 할까요?

[사례별로 직접 판단하기](#decision-13) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 이 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-13" data-reasons="{&quot;A&quot;:&quot;승인 서버가 지급을 허용했습니다.&quot;,&quot;B&quot;:&quot;유효한 대체 증명이 있어 잔액만 조회할 수 있습니다.&quot;,&quot;C&quot;:&quot;잔액 조회용 증명으로는 지급할 수 없습니다. 승인 서버가 복구되면 다시 확인하세요.&quot;,&quot;D&quot;:&quot;대체 증명이 만료됐습니다. 유효한 증명을 확인할 때까지 기다리세요.&quot;,&quot;E&quot;:&quot;복구 뒤 승인 서버가 지급을 거절했습니다.&quot;,&quot;F&quot;:&quot;복구 뒤 새 승인을 받았습니다. 중복 처리 여부를 확인하고 진행하세요.&quot;,&quot;G&quot;:&quot;대체 증명이 유효한지 확인할 기록을 복구하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;장애 중 모두 허용&quot;, &quot;장애 중 모두 거절&quot;, &quot;제한 조회만 예외&quot;]" data-outcomes="[&quot;진행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**승인 서버가 거절했나, 응답하지 않았나?**

서버가 응답하면 그 승인 또는 거절을 따릅니다. 장애가 확인되면 사전에 허용한 잔액 조회에만 대체 증명을 쓸 수 있습니다. 증명의 범위와 유효 기간을 확인할 수 있어야 합니다. 지급은 보류해 복구 뒤 다시 판단할 목록에 남깁니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 지급 요청 (A) | 승인 서버 응답 예 · 온라인 승인 예 · 지급 요청 · 유효한 대체 증명 아니요 |
| 잔액 확인 (B) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 예 |
| 대기 지급 (C) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 지급 요청 · 유효한 대체 증명 예 |
| 대체 증명 확인 (D) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 아니요 |
| 복구 후 지급 (E) | 승인 서버 응답 예 · 온라인 승인 아니요 · 지급 요청 · 유효한 대체 증명 예 |
| 지급 재신청 (F) | 승인 서버 응답 예 · 온라인 승인 예 · 지급 요청 · 유효한 대체 증명 아니요 |
| 증빙 대조 (G) | 승인 서버 응답 아니요 · 온라인 승인 미확인 · 잔액 조회 · 유효한 대체 증명 미확인 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 장애 중 잔액 조회와 지급의 처리 기준

잔액 조회(B)와 지급(C)은 모두 승인 서버가 응답하지 않았고 대체 증명이 유효합니다. 네 입력 중 요청한 업무만 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 장애 중 모두 허용 | 진행 6 · 거절 1 · 판단 보류 0 | C, D, G |
| 장애 중 모두 거절 | 진행 2 · 거절 5 · 판단 보류 0 | B, C, D, G |
| 제한 조회만 예외 | 진행 3 · 거절 1 · 판단 보류 3 | 없음 |

장애 중 모두 허용하면 지급(C)도 진행 판정을 받습니다. 모두 거절하면 잔액 조회(B)를 막고 보류해야 할 C·D·G까지 거절로 남깁니다. 조회만 예외로 두면 증명이 만료된 D와 유효 여부를 모르는 G는 모두 보류됩니다. 새 증명이 생겨도 보류한 조회를 자동으로 재개하지 말고 새 조회 요청으로 다시 판단하세요.

정상 지급(A)과 복구 뒤 재승인된 지급(F)은 네 입력이 같습니다. 복구 뒤 거절된 지급(E)은 대체 증명이 유효해도 진행할 수 없습니다. E에서 기한이 지났다는 것은 사례 설정입니다. 표에는 온라인 거절만 기록됐고 기한을 계산할 시각은 없습니다.

### 승인 기록과 지급 원장이 어긋난 경우

별도 시험에서 가상 서비스에 잔액 조회를 6번, 지급을 8번 요청했습니다. 지급은 요청 번호마다 원장에 표식 하나를 저장하는 방식으로 모의했습니다. 돈은 오가지 않았습니다. 같은 14건을 장애 중 모두 허용하는 방식과 아래 도식 순서로 확인하는 방식으로 각각 처리했습니다.

일괄 허용에서는 판정이 5건 어긋났습니다. 저장과 즉시 응답, 지연 응답까지 대조하니 8건이 업무 기준과 달랐습니다. 장애 중 P1.1에서 이미 표식을 저장했고 복구 뒤 P1.2에서 거절했을 때 앞선 저장의 응답이 도착했습니다.

순서대로 확인하면 14건의 판정은 모두 맞았지만 원장에 한 건이 잘못 남았습니다.

- P2는 장애 중 보류한 뒤 승인을 받은 P2.2에서 처음 저장됐습니다. 일괄 허용에서는 같은 번호가 승인 전인 P2.1에 이미 저장됐습니다.
- P3.2에서는 같은 번호가 원장에 있어 새 표식을 쓰지 않았고 P3.1의 응답이 늦게 도착했습니다.
- P4.1에서는 저장할 번호를 일부러 바꿨습니다. 기대한 P2·P3·P4 대신 P2·P3·Q4가 남았습니다. 합계는 모두 세 건입니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="대체 증명이 허용하는 업무와 기한을 보고, 대기 지급은 복구 뒤 승인과 중복 여부를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**승인 서비스가 멈춰도 업무마다 처리 기준이 다릅니다. 유효한 대체 증명이 있는 잔액 조회만 허용하고 지급은 보류하세요.**

먼저 대체 증명이 허용하는 업무와 만료 시각을 확인하세요. 실습에서는 잔액 조회(B)와 지급(C) 모두 대체 증명이 유효하지만, 조회에만 예외를 적용합니다. 사전에 허용한 조회도 증명이 만료됐거나 범위나 기한을 알 수 없으면 보류하세요.

복구 뒤에는 원래 지급 요청 번호로 장애 전후의 원장을 대조하세요. 이미 처리한 건은 다시 보내지 말고 처리 여부가 불분명한 건은 보류하세요. 미처리 건은 현재 승인을 다시 확인해 승인된 건만 진행하세요. 명시적으로 거절된 건은 보류 목록에서 빼고 거절로 기록하세요.

</aside>

```mermaid
flowchart TD
  A{"승인 서버가 응답했나?"} -->|예| A1{"허용 또는 거절이 명시됐나?"}
  A1 -->|예| A4["서버의 허용 또는 거절 판정 적용"]
  A1 -->|아니요| A5["판정 확인 전까지 보류"]
  A -->|아니요| D
  A -->|미확인| A3["응답 상태를 확인할 때까지 보류"]
  D{"유효한 대체 증명이 있는 잔액 조회인가?"} -->|예| D1["잔액만 조회"]
  D -->|아니요| D2["승인 복구까지 보류"]
  D -->|미확인| D3["대체 증명 확인 전 보류"]
```

장애 중에는 조회 담당자가 예외를 적용한 시간과 노출한 항목, 증명의 만료 시각을 기록합니다. 복구되면 예외를 해제하고 정상 승인으로 돌아갑니다. 자금팀은 대기 목록과 원장을 대조하고 뒤늦은 응답까지 확인합니다. 중복 의심 건은 자동 재처리를 멈추고 담당자가 확인합니다.

지급 번호와 최초 저장 시도가 승인 기록과 맞는지 대조하세요. 잘못 처리한 건은 정정 내역과 수취 결과를 확인한 뒤 책임자가 재개 여부를 정합니다. 이 시험에서 중복 저장을 막은 것은 가상 원장의 기본 키입니다. 다른 시스템의 중복 방지나 실제 정정은 검증하지 않았습니다.

잔액 공개도 허용할 수 없다면 조회까지 보류하고 고객에게 지연을 알립니다. 도식 순서로 확인하는 시험에서는 대체 증명의 만료 시각부터 예외를 허용하지 않았습니다. 가상 시각 40에 만료되는 증명으로 39에는 조회했고 40과 41에는 보류했습니다. 42에는 더 긴 기한의 증명이 있어도 온라인 거절을 따랐습니다.

기본 7건에서는 세 번째 판정식과 도식 순서의 결과가 같았습니다. 추가한 세 조건 중 서버 응답 여부를 모르는 H에서만 달랐습니다. 식은 유효한 대체 증명으로 잔액 조회를 허용했고, 순서대로 확인하면 서버 상태를 알 때까지 보류했습니다. 응답은 있지만 승인 값이 빠진 I는 도식에 보류 조건을 보완해 시험했습니다. 두 방식 모두 I를 보류했고, E에서 온라인 승인만 허용으로 바꾼 J는 진행으로 판정했습니다.

## 실험 기록과 근거

기본 실습은 Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 회차마다 합성 사례 7건에 세 기준을 적용한 판정 21개가 남았고 두 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기대 판정을 함께 정했습니다. 실제 지급, 중복 방지, 대기열 처리량과 고객 대기 시간은 측정하지 않았습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

추가 시험은 macOS arm64에서 Python 3.15.0과 SQLite 3.54.0을 사용했습니다. 두 회차의 기록은 바이트 단위로 같았습니다. 같은 요청의 재시도도 한 번의 시도로 셌습니다. 의도적으로 넣은 오류를 포함해 사전 예상과 다른 결과가 한 건이라도 나오면 해당 결론을 보류합니다. 이 사례로 운영 환경의 오류율을 추정할 수 없습니다.

[추가 시험 계획](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.ko.md) · [영문 계획서](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run.py) · [사전 기대값](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/expected.json) · [추가 1회 원본](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run1/capture.json) · [추가 2회 원본](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run2/capture.json)

2026년 12월 19일 확인. SC-24는 지정한 장애에서 유지할 상태와 보존할 정보를, CP-2는 필수 업무와 복구 절차를 포함한 비상 계획을 다룹니다. 잔액 조회에만 예외를 두고 지급을 보류하는 선택은 이 사례의 업무 정책입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
