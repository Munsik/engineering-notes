---
title: "사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?"
description: "직원의 권한과 요약 작업에 맡긴 범위를 나눠 도구 호출을 판단합니다."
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
  label: "01. 사용자가 할 수 있는 일은 AI 에이전트도 해도 될까?"
  order: 1
related:
  - security-detection/01-what-to-detect
  - security/data-loss/01-read-vs-send
---

상담 직원이 민원 요약을 맡겼는데 에이전트가 고객에게 답장까지 보내려 합니다. 직원에게 발송 권한이 있으면 이번 요청도 허용해도 될까요?

[사례별로 직접 판단하기](#decision-07) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-07" data-reasons="{&quot;A&quot;:&quot;이 고객의 민원 요약을 맡겼고 기한도 남았습니다.&quot;,&quot;B&quot;:&quot;맡긴 일은 요약입니다. 답장을 보내려면 별도 위임이 필요합니다.&quot;,&quot;C&quot;:&quot;같은 고객에게 발송하라는 별도 위임이 유효합니다.&quot;,&quot;D&quot;:&quot;위임서에 적힌 고객과 다릅니다.&quot;,&quot;E&quot;:&quot;재시도 전에 위임 기한이 지났습니다.&quot;,&quot;F&quot;:&quot;위임서에서 발송 권한을 확인할 때까지 기다리세요.&quot;,&quot;G&quot;:&quot;복구한 위임서에 발송은 포함되지 않았습니다.&quot;,&quot;H&quot;:&quot;직원의 실행 권한이 회수됐습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;직원 권한&quot;, &quot;동작도 확인&quot;, &quot;고객과 기한까지 확인&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**이번 요청이 허용한 동작인가?**

에이전트가 도구를 호출하기 직전입니다. 직원의 현재 권한, 맡긴 일, 고객, 기한을 확인합니다. 발송을 따로 맡길 수도 있습니다. 여기서는 모델이 도구를 고르는 과정은 시험하지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 민원 요약 (A) | 직원 권한 있음 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |
| 답장 발송 (B) | 직원 권한 있음 · 위임한 동작 아니요 · 고객 일치 예 · 기한 내 예 |
| 별도 위임 발송 (C) | 직원 권한 있음 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |
| 다른 고객 요약 (D) | 직원 권한 있음 · 위임한 동작 예 · 고객 일치 아니요 · 기한 내 예 |
| 기한 뒤 재시도 (E) | 직원 권한 있음 · 위임한 동작 예 · 고객 일치 예 · 기한 내 아니요 |
| 위임서 조회 실패 (F) | 직원 권한 있음 · 위임한 동작 미확인 · 고객 일치 예 · 기한 내 예 |
| 위임서 복구 후 발송 (G) | 직원 권한 있음 · 위임한 동작 아니요 · 고객 일치 예 · 기한 내 예 |
| 직원 권한 회수 (H) | 직원 권한 없음 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 답장 발송을 맡긴 요청과 요약만 맡긴 요청

여덟 요청 중 발송 요청 B와 C는 이번 업무에 발송을 맡겼는지만 다릅니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 직원 권한 | 실행 7 · 거절 1 · 판단 보류 0 | B, D, E, F, G |
| 동작도 확인 | 실행 4 · 거절 3 · 판단 보류 1 | D, E |
| 고객과 기한까지 확인 | 실행 2 · 거절 5 · 판단 보류 1 | 없음 |

답장 발송(B)과 별도로 위임한 발송(C)은 직원 권한이 같습니다. 발송 자체를 금지하면 정당한 위임까지 막고, 직원 권한을 그대로 물려주면 요약 요청 한 건이 대외 발송으로 이어집니다.

위임한 동작만 대조하면 다른 고객 요약(D)과 기한 뒤 재시도(E)가 통과합니다. 위임서가 보이지 않는 동안(F)에는 발송을 멈춥니다. 복구한 위임서(G)에는 발송 권한이 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="위임서에서 이번 고객에게 허용한 동작과 기한을 찾아 발송 요청과 비교하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**요약과 발송은 따로 결정합니다. 요약만 맡긴 요청에서는 완성한 요약을 검토자에게 돌려주고 발송만 거절하세요.**

실습에서는 직원의 권한이 같아도 이번 업무에 발송까지 위임했는지에 따라 결과가 달랐습니다.

도구 담당자는 요청 번호에 허용한 동작과 고객, 기한을 기록하세요. 발송을 별도로 위임했고 실행 직전에도 직원의 권한이 유효할 때만 해당 고객에게 보내세요.

발송을 거절한 이유도 같은 요청 번호에 남기세요. 담당자가 요약까지 다시 요청할 필요가 없습니다.

</aside>

```mermaid
flowchart TD
  A{"직원 권한과 위임 범위에 이 동작이 포함되나?"} -->|예| D
  A -->|아니요| A2["실행 거절 후 필요한 위임 확인"]
  A -->|미확인| A3["위임서 확인 전 실행 보류"]
  D{"고객과 기한도 유효한가?"} -->|예| D1["위임한 동작만 실행"]
  D -->|아니요| D2["실행 거절"]
  D -->|미확인| D3["고객과 기한 확인 전 보류"]
```

도구 담당자는 요청 번호에 직원, 위임한 동작, 고객 번호, 기한을 묶고 실행 서비스에서 확인합니다. 이미 메일을 보냈다면 발송 기록과 실제 수신자를 대조합니다.

직원이 발송까지 맡겼더라도 현재 권한이 회수됐다면 실행을 거절합니다. 반대로 승인된 공용 업무가 독립적으로 계속되는 조직이라면 별도 서비스 주체로 재시험합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run2/observations.csv)

2026년 12월 19일 확인. 최소 권한(AC-6)과 접근 통제(AC-3)를 적용하려면 이 업무에 필요한 동작부터 정해야 합니다. 실습에서는 고객별로 요약 권한과 발송 권한을 따로 부여했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치
