---
title: "차단해야 할까, 탐지하고 조사해야 할까?"
description: "지급 경보가 울리면 원장에서 처리 상태를 확인합니다. 아직 중지할 수 있는 지급과 이미 정산돼 조사와 회수 절차가 필요한 거래를 구분합니다."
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
  label: "05. 차단해야 할까, 탐지하고 조사해야 할까?"
  order: 5
related:
  - security/architecture/04-outage-policy
  - security-detection/05-alert-exceptions
---

이상 지급 경보가 두 건 왔습니다. 첫 건은 결재 대기 중이고 두 번째는 이미 송금이 끝났습니다. 두 건 모두 차단으로 종결하면 무엇을 놓치게 될까요?

[사례별로 직접 판단하기](#decision-20) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-20" data-reasons="{&quot;A&quot;:&quot;아직 결재 대기 중이고 위반을 확인했습니다. 지급을 중단하세요.&quot;,&quot;B&quot;:&quot;이미 송금됐습니다. 지급 결과를 확인하고 회수 절차를 검토하세요.&quot;,&quot;C&quot;:&quot;긴급 지급 승인이 유효합니다. 경보만으로 차단하지 마세요.&quot;,&quot;D&quot;:&quot;위반 여부가 불분명합니다. 증빙을 복구할 때까지 지급을 보류하세요.&quot;,&quot;E&quot;:&quot;경보가 없어도 신고로 위반을 확인했고 아직 막을 수 있습니다.&quot;,&quot;F&quot;:&quot;재시도도 같은 위반입니다. 아직 막을 수 있으니 거절하세요.&quot;,&quot;G&quot;:&quot;복구한 증빙에서 정상 지급임을 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;경보 즉시 차단&quot;, &quot;진행 단계 확인&quot;, &quot;위반 근거까지 확인&quot;]" data-outcomes="[&quot;즉시 거절&quot;, &quot;현재 요청 차단 안 함&quot;, &quot;판단 보류&quot;]" data-start="1">

**지금 요청을 멈출 수 있나?**

위반이 확인됐고 송금 전이라면 지급을 거절합니다. 증빙이 부족하면 보류하고 정상 지급은 진행합니다. 송금이 끝났다면 지금 할 일은 지급 결과를 확인하고 회수 가능성을 검토하는 것입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 결재 대기 위반 (A) | 경보 있음 · 차단 가능 예 · 위반 확인 예 |
| 송금 완료 위반 (B) | 경보 있음 · 차단 가능 아니요 · 위반 확인 예 |
| 승인된 긴급 지급 (C) | 경보 있음 · 차단 가능 예 · 위반 확인 아니요 |
| 증빙 누락 (D) | 경보 있음 · 차단 가능 예 · 위반 확인 미확인 |
| 별도 신고 확인 (E) | 경보 없음 · 차단 가능 예 · 위반 확인 예 |
| 차단 뒤 재시도 (F) | 경보 있음 · 차단 가능 예 · 위반 확인 예 |
| 증빙 복원 (G) | 경보 있음 · 차단 가능 예 · 위반 확인 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 지급을 멈출 수 있는 시점

지급 일곱 건에서 비교한 것은 지금 거절할 수 있고 거절해야 하는 요청입니다. 조사나 회수가 필요한 건은 따로 봅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 경보 즉시 차단 | 즉시 거절 6 · 현재 요청 차단 안 함 1 · 판단 보류 0 | B, C, D, E, G |
| 진행 단계 확인 | 즉시 거절 5 · 현재 요청 차단 안 함 2 · 판단 보류 0 | C, D, E, G |
| 위반 근거까지 확인 | 즉시 거절 3 · 현재 요청 차단 안 함 3 · 판단 보류 1 | 없음 |

결재 대기(A)와 송금 완료(B)는 같은 경보를 남겼습니다. 지금 거절할 수 있는 것은 대기 건뿐입니다. 송금 완료 건도 피해 범위 확인과 후속 지급 중단이 필요합니다.

단계만 확인하면 긴급 지급(C)을 잘못 거절하고 별도 신고로 확인한 위반(E)을 놓칩니다. 증빙 누락(D)은 보류한 뒤 증빙 복원(G)에서 정상으로 확인되면 풀어야 합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="지급 번호로 원장 상태를 확인하고 이미 송금됐다면 회수 가능성을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**지급 경보를 받으면 원장에서 송금 전인지부터 확인하세요.**

실습에서 결재 대기 건과 송금 완료 건은 같은 경보를 남겼습니다. 결재를 기다리는 지급만 멈출 수 있었습니다.

위반이 확인된 대기 건은 지급 권한자에게 즉시 중단을 요청하고 적용 결과를 확인하세요. 이미 송금됐다면 회수 가능성과 후속 지급을 확인하고 차단 실적에서는 빼세요.

중단을 요청한 시각과 지급 시스템이 이를 적용한 시각을 따로 적으세요. 그 사이에 송금된 건은 회수 담당자에게 넘겨야 합니다.

</aside>

```mermaid
flowchart TD
  A{"아직 지급을 멈출 수 있나?"} -->|예| D
  A -->|아니요| A2["송금 결과와 회수 가능성 확인"]
  A -->|미확인| A3["지급 원장에서 처리 단계 확인"]
  D{"위반이 확인됐나?"} -->|예| D1["즉시 거절"]
  D -->|아니요| D2["정상 지급 진행"]
  D -->|미확인| D3["증빙 확인 전 지급 보류"]
```

대응 담당자는 현재 상태를 지급 원장과 맞춥니다. 이미 처리된 건은 결제 담당자와 회수 가능성을 확인하고 차단 뒤 다시 들어온 요청은 원래 지급 번호에 연결합니다.

즉시 거절할 권한이 없는 분석가는 담당 부서에 긴급 보류를 요청합니다. 차단 요청을 보낸 시각과 실제 적용 시각이 다르면 그 사이에 끝난 지급도 확인합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run2/observations.csv)

2026년 12월 19일 확인. IR-4의 사고 대응과 RA-3의 위험 평가를 지급 업무에 적용했습니다. 실제로 지급을 멈출 수 있는 마지막 단계는 결제 기관의 처리 상태와 약정에서 확인하세요.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, RA-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
