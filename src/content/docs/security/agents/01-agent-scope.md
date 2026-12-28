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
tags: [agents, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

상담 직원이 AI 에이전트에게 민원 요약을 맡겼습니다. 요약을 마친 에이전트가 고객에게 답장까지 보내려 합니다. 직원에게 발송 권한이 있으면 이번 발송도 허용해도 될까요?

[사례별로 직접 판단하기](#decision-07) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-07" data-reasons="{&quot;A&quot;:&quot;이 고객의 민원 요약을 맡겼고 기한도 남았습니다.&quot;,&quot;B&quot;:&quot;맡긴 일은 요약입니다. 답장을 보내려면 별도 위임이 필요합니다.&quot;,&quot;C&quot;:&quot;같은 고객에게 발송하라는 별도 위임이 유효합니다.&quot;,&quot;D&quot;:&quot;위임서에 적힌 고객과 다릅니다.&quot;,&quot;E&quot;:&quot;재시도 전에 위임 기한이 지났습니다.&quot;,&quot;F&quot;:&quot;위임서에서 발송 권한을 확인할 때까지 기다리세요.&quot;,&quot;G&quot;:&quot;복구한 위임서에 발송은 포함되지 않았습니다.&quot;,&quot;H&quot;:&quot;직원의 실행 권한이 회수됐습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;직원 권한&quot;, &quot;동작도 확인&quot;, &quot;고객과 기한까지 확인&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**이번 요청이 허용한 동작인가?**

여덟 사례에서 각각 도구 호출 한 건을 실행 직전에 판단합니다. 직원의 현재 권한과 이번에 맡긴 동작, 고객, 기한이 모두 맞아야 합니다. 한 가지라도 조건에 어긋나면 호출을 거절합니다. 확인한 조건은 모두 맞지만 위임서가 없어 판단할 수 없다면 보류합니다. 화면의 ‘실행’은 규칙이 허용했다는 뜻입니다. 화면은 저장된 판정을 보여 주며 도구를 호출하지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 민원 요약 (A) | 직원 권한 예 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |
| 답장 발송 (B) | 직원 권한 예 · 위임한 동작 아니요 · 고객 일치 예 · 기한 내 예 |
| 답장 발송 (C) | 직원 권한 예 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |
| 민원 요약 (D) | 직원 권한 예 · 위임한 동작 예 · 고객 일치 아니요 · 기한 내 예 |
| 재시도 (E) | 직원 권한 예 · 위임한 동작 예 · 고객 일치 예 · 기한 내 아니요 |
| 위임 확인 (F) | 직원 권한 예 · 위임한 동작 미확인 · 고객 일치 예 · 기한 내 예 |
| 발송 재검토 (G) | 직원 권한 예 · 위임한 동작 아니요 · 고객 일치 예 · 기한 내 예 |
| 권한 확인 (H) | 직원 권한 아니요 · 위임한 동작 예 · 고객 일치 예 · 기한 내 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 답장 발송을 맡긴 요청과 요약만 맡긴 요청

B와 C는 둘 다 답장 발송을 요청했습니다. 두 사례에서 직원은 메일을 보낼 수 있습니다. 입력 네 가지 중 발송을 따로 맡겼는지만 다릅니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 직원 권한 | 실행 7 · 거절 1 · 판단 보류 0 | B, D, E, F, G |
| 동작도 확인 | 실행 4 · 거절 3 · 판단 보류 1 | D, E |
| 고객과 기한까지 확인 | 실행 2 · 거절 5 · 판단 보류 1 | 없음 |

직원 권한만 확인하면 요약만 맡긴 B의 발송까지 허용합니다. 모든 발송을 금지하면 따로 위임한 C의 발송도 막힙니다.

동작까지 확인해도 고객이 다른 요약(D)과 기한 뒤 재시도(E)는 허용됩니다. 위임서를 읽을 수 없을 때(F)는 보류합니다. 복구한 위임서에 발송이 빠져 있다면(G) 거절합니다. 이 사례들은 서로 다른 입력입니다.

### 발송 허용 건수와 접수 기록의 차이

별도 시험에서 발송 요청 8건을 만들었습니다. 사례 번호는 A부터 다시 시작합니다. 직원 권한만 확인하는 규칙과 위임한 동작, 고객, 기한까지 확인하는 규칙을 비교합니다. 가상 시각을 분 단위로 정했습니다. 만료 시각이 5분이면 5분부터는 위임이 효력을 잃습니다.

각 사례와 규칙마다 새 SQLite 데이터베이스를 사용했습니다. 요청 번호와 시도 번호로 판정 기록과 모의 수신처에 저장된 행을 대조했습니다. 아래 표는 두 회차에 공통으로 나타난 결과입니다. 접수는 로컬에 요청 한 행이 저장됐다는 뜻입니다. 실제 메일은 보내지 않았습니다.

| 결과 | 직원 권한 | 위임 범위 포함 |
| --- | --- | --- |
| 허용 | 7건 | 3건 |
| 거절 | 1건 | 4건 |
| 보류 | 0건 | 1건 |
| 접수된 사례 | A, B, C, D, E, F | B, E |

직원 권한만 보면 요약만 맡긴 A, 고객이 다른 C, 기한이 끝난 D, 위임을 확인할 수 없는 F도 접수됐습니다. 위임 범위까지 확인하면 F는 보류하고 나머지 세 건은 거절했습니다. D와 E는 모두 5분에 요청했습니다. E의 위임은 7분에 만료되므로 요청이 접수됐습니다.

두 번째 규칙에서 B와 H는 모두 허용됐습니다. B에는 고객 `x`의 접수 기록이 남았지만 H는 수신처를 사용할 수 없어 기록이 없었습니다. 허용 여부만 보고 발송을 완료했다고 보고하면 H를 놓칩니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="위임서에서 이번 고객에게 허용한 동작과 기한을 찾아 발송 요청과 비교하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**요약만 맡겼다면 완성한 요약은 지정된 검토자에게 돌려주고 고객에게 답장을 보내려는 요청은 거절하세요.**

먼저 요청 번호로 위임서를 찾아 발송까지 맡겼는지 확인하세요. 첫 실습의 B와 C는 둘 다 직원이 메일을 보낼 수 있었지만 C에서만 발송을 따로 맡겼습니다.

확인된 위반은 없지만 위임서를 열 수 없다면 발송을 보류하세요. 실행 직전에 직원의 권한과 발송 위임, 고객, 기한이 모두 맞는지 다시 확인하세요.

거절 사유는 같은 요청 번호로 남기고 발송 서비스에 이미 접수된 시도나 예약이 있는지도 확인하세요.

</aside>

```mermaid
flowchart TD
  A{"직원 권한, 위임, 고객, 기한 중 어긋난 조건이 있나?"} -->|예| A2["요청 거절"]
  A -->|아니요| D{"모든 조건을 확인했나?"}
  D -->|예| D1["맡긴 동작만 허용"]
  D -->|아니요| D2["보류하고 기록 확인"]
```

도구 담당자는 요청 번호에 직원, 동작, 고객, 기한과 시도 번호를 연결하세요. 거절했는데도 발송 서비스에 접수 기록이 있으면 추가 전송을 중단하고 실제 수신자와 회수 가능 범위를 조사하세요. 수신 기록을 조회하지 못했다면 전달 여부를 미확인으로 남기세요.

위임 기한이 남았어도 직원 권한이 회수되면 거절하세요. 조직의 공용 서비스가 업무를 인수한다면 그 서비스의 권한과 새 위임 범위로 다시 판단하세요.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 판정 규칙을 두 번 실행했습니다. 두 CSV의 내용은 바이트 단위로 같았습니다. 이 기록에는 실제 도구 실행 결과가 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/07-agent-scope/run2/observations.csv)

후속 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 사례와 규칙마다 판정 기록과 접수 기록을 따로 읽었습니다. 두 회차의 JSON은 바이트 단위로 같았고 이 글의 판정과 접수 내역은 기대값과 일치했습니다. 작성자가 합성 입력과 기대값을 함께 정했습니다. 운영 환경에서의 오류율이나 실제 수신 여부는 알 수 없습니다.

[한국어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [영어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [사전 계획](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [합성 입력](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [기대값](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [실행기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [검산기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)

2026년 12월 27일 확인. AC-6은 최소 권한, AC-3은 승인된 권한의 집행을 다룹니다. 이 사례에서는 고객별로 요약과 발송을 따로 위임하고 실행 서비스에서 권한을 확인합니다. OWASP LLM06의 예방 조치 2·4·5·7도 참고했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치
