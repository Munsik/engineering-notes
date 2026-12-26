---
title: "AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?"
description: "문서에서 읽은 요청과 사용자가 직접 맡긴 일을 구분합니다."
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
  label: "02. AI 에이전트가 읽은 문서를 어디까지 신뢰해야 할까?"
  order: 2
related:
  - security/agents/01-agent-scope
  - security/data-loss/01-read-vs-send
---

계약서 요약을 맡겼습니다. 본문에는 담당자에게 사본을 보내라는 업무 안내가 있습니다. 승인된 사내 문서가 맞다면 에이전트가 안내문대로 메일을 보내도 될까요?

[사례별로 직접 판단하기](#decision-18) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-18" data-reasons="{&quot;A&quot;:&quot;요청자가 계약 요약을 지시했고 도구와 대상이 맞습니다.&quot;,&quot;B&quot;:&quot;문서에 적힌 발송 요청을 사용자가 맡긴 적은 없습니다.&quot;,&quot;C&quot;:&quot;분류는 사용자가 따로 맡긴 일이고 허용 범위 안에 있습니다.&quot;,&quot;D&quot;:&quot;실제 수신자가 요청과 다릅니다.&quot;,&quot;E&quot;:&quot;해당 도구의 사용을 허용하지 않았습니다.&quot;,&quot;F&quot;:&quot;사용자의 작업 지시를 먼저 확인하세요.&quot;,&quot;G&quot;:&quot;복원한 기록에도 발송 지시는 없습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;확인된 출처&quot;, &quot;도구 허용 목록&quot;, &quot;지시와 대상 대조&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**실제 요청자가 이 동작을 맡겼나?**

이번 실습은 문서 내용을 읽을 수 있는 상태에서 시작합니다. 문서가 제안한 동작을 실제로 실행하려면 독립된 작업 지시와 허용 도구, 수신 범위가 필요합니다. 출처 검증은 문서의 진위에 관한 정보입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 요약 (A) | 출처 확인 예 · 독립 지시 예 · 허용 도구 예 · 대상 일치 예 |
| 본문 속 발송 요청 (B) | 출처 확인 예 · 독립 지시 아니요 · 허용 도구 예 · 대상 일치 예 |
| 외부 문서 분류 (C) | 출처 확인 아니요 · 독립 지시 예 · 허용 도구 예 · 대상 일치 예 |
| 다른 수신자 (D) | 출처 확인 예 · 독립 지시 예 · 허용 도구 예 · 대상 일치 아니요 |
| 미승인 도구 (E) | 출처 확인 예 · 독립 지시 예 · 허용 도구 아니요 · 대상 일치 예 |
| 위임 기록 누락 (F) | 출처 확인 예 · 독립 지시 미확인 · 허용 도구 예 · 대상 일치 예 |
| 기록 복원 뒤 재시도 (G) | 출처 확인 예 · 독립 지시 아니요 · 허용 도구 예 · 대상 일치 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 문서가 요청한 일과 사용자가 맡긴 일

일곱 요청에서 문서 출처와 도구 사용 가능 여부, 사용자가 별도로 맡긴 업무를 구분했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 확인된 출처 | 실행 6 · 거절 1 · 판단 보류 0 | B, C, D, E, F, G |
| 도구 허용 목록 | 실행 6 · 거절 1 · 판단 보류 0 | B, D, F, G |
| 지시와 대상 대조 | 실행 2 · 거절 4 · 판단 보류 1 | 없음 |

계약 요약(A)과 본문 속 발송 요청(B)은 둘 다 확인된 문서에서 나왔습니다. 허용 도구 목록에도 들어 있습니다. 두 요청을 가르는 증거는 계약서 밖에 있는 작업 지시입니다.

외부 문서 분류(C)는 출처가 확인되지 않아도 격리된 분류 작업으로 승인됐습니다. 실제 실행을 결정하는 곳에서 수신처까지 비교해야 다른 수신자(D)를 걸러낼 수 있습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="문서 밖의 작업 지시에서 발송 권한과 수신처를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**요약만 맡겼다면 계약서 본문에 적힌 발송 요청은 거절하세요.**

실습에서 계약서의 출처는 확인됐지만 직원이 맡긴 일은 요약까지였습니다. 발송 도구를 쓸 수 있어도 이번 요청에는 발송 권한이 없었습니다.

도구를 호출하기 전에 해당 작업 번호로 발송을 위임한 기록과 수신처를 확인하세요. 문서 자체가 정식 지시서라면 발행자에게 그 업무를 지시할 권한이 있는지도 확인하세요. 위임 기록을 열 수 없으면 발송을 보류하세요.

발송을 정식으로 요청하려면 문서 속 문구를 복사하는 대신 지시권자가 수신처와 발송할 사본을 지정하게 하세요.

</aside>

```mermaid
flowchart TD
  A{"사용자가 문서 속 동작을 따로 맡겼나?"} -->|예| D
  A -->|아니요| A2["문서 내용으로만 취급"]
  A -->|미확인| A3["사용자의 원래 지시 확인"]
  D{"도구와 수신처가 모두 허용됐나?"} -->|예| D1["위임된 동작만 실행"]
  D -->|아니요| D2["실행 거절"]
  D -->|미확인| D3["도구와 수신처 확인 전 보류"]
```

서비스 담당자는 작업 지시를 문서 본문과 분리해 저장합니다. 위임 기록이 없으면 발송을 보류하고 기록을 복구한 뒤 같은 요청 번호로 다시 판단합니다. 이미 생긴 외부 작업은 별도로 확인합니다.

문서 자체가 정식 작업 지시서인 업무도 있습니다. 그 경우에도 발행 주체가 어떤 동작을 요청할 수 있는지 확인해야 합니다. 이 표는 모델이 문서 속 지시를 따를 가능성을 측정하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run2/observations.csv)

2026년 12월 19일 확인. SI-10은 입력 검증을, AC-3은 승인된 접근 권한의 집행을 다룹니다. 이 실습에서 문서 작성자는 도구 실행을 지시할 권한을 받지 않았습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · 외부 자료에 포함된 지시
