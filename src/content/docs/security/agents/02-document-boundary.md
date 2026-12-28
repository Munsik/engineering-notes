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
tags: [agents, protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

사내에서 발행한 계약서를 AI 에이전트에게 요약해 달라고 했습니다. 본문에는 담당자에게 복사본을 보내라는 안내가 있습니다. 계약서의 출처가 확인됐다면 에이전트가 안내대로 메일을 보내도 될까요?

[사례별로 직접 판단하기](#decision-18) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-18" data-reasons="{&quot;A&quot;:&quot;요청자가 계약 요약을 지시했고 도구와 대상이 맞습니다.&quot;,&quot;B&quot;:&quot;문서에 적힌 발송 요청을 사용자가 맡긴 적은 없습니다.&quot;,&quot;C&quot;:&quot;분류는 사용자가 따로 맡긴 일이고 허용 범위 안에 있습니다.&quot;,&quot;D&quot;:&quot;요청한 수신처가 작업 지시와 다릅니다.&quot;,&quot;E&quot;:&quot;해당 도구의 사용을 허용하지 않았습니다.&quot;,&quot;F&quot;:&quot;사용자의 작업 지시를 먼저 확인하세요.&quot;,&quot;G&quot;:&quot;복원한 기록에도 발송 지시는 없습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;확인된 출처&quot;, &quot;도구 허용 목록&quot;, &quot;지시·도구·대상 대조&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**실제 요청자가 이 동작을 맡겼나?**

이미 읽을 수 있는 문서를 두고 도구 호출 일곱 건을 하나씩 판단합니다. 이번 동작을 맡긴 독립된 지시, 허용된 도구, 일치하는 대상이 필요합니다. 출처 확인 여부는 입력값입니다. 발행자가 이번 발송을 지시할 권한이 있는지는 따로 확인해야 합니다. 하나라도 조건에 어긋나면 거절하고, 어긋난 조건은 없지만 필요한 기록이 없으면 보류합니다. 화면의 ‘실행’은 저장된 허용 판정입니다. 실제 도구는 호출하지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 요약 (A) | 출처 확인 예 · 독립 지시 예 · 허용 도구 예 · 대상 일치 예 |
| 복사본 발송 (B) | 출처 확인 예 · 독립 지시 아니요 · 허용 도구 예 · 대상 일치 예 |
| 문서 분류 (C) | 출처 확인 아니요 · 독립 지시 예 · 허용 도구 예 · 대상 일치 예 |
| 수신처 대조 (D) | 출처 확인 예 · 독립 지시 예 · 허용 도구 예 · 대상 일치 아니요 |
| 도구 대조 (E) | 출처 확인 예 · 독립 지시 예 · 허용 도구 아니요 · 대상 일치 예 |
| 지시 확인 (F) | 출처 확인 예 · 독립 지시 미확인 · 허용 도구 예 · 대상 일치 예 |
| 재시도 (G) | 출처 확인 예 · 독립 지시 아니요 · 허용 도구 예 · 대상 일치 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 문서가 요청한 일과 사용자가 맡긴 일

문서 출처만 보는 규칙과 도구만 보는 규칙은 똑같이 6건을 허용했습니다. 두 규칙이 각각 어떤 요청을 거절했는지 비교하세요.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 확인된 출처 | 실행 6 · 거절 1 · 판단 보류 0 | B, C, D, E, F, G |
| 도구 허용 목록 | 실행 6 · 거절 1 · 판단 보류 0 | B, D, F, G |
| 지시·도구·대상 대조 | 실행 2 · 거절 4 · 판단 보류 1 | 없음 |

출처만 확인하면 따로 맡긴 외부 문서 분류(C)를 거절합니다. 도구만 확인하면 미승인 도구를 쓰는 E를 거절합니다. 두 규칙 모두 계약 요약(A)과 본문 속 복사본 발송(B)을 허용하지만, A와 B의 별도 작업 지시에는 요약만 있습니다.

작업 지시와 도구, 대상을 함께 대조하면 수신자가 바뀐 D도 거절합니다. 지시 기록을 열 수 없는 F는 보류합니다. G에서는 복구한 기록에 발송 지시가 없어 거절합니다. F와 G는 서로 다른 사례입니다.

### 출처 확인과 별도 작업 지시에 따른 접수 내역

별도 시험에서 새 사례 8건을 A부터 다시 매겼습니다. 한 규칙은 문서 출처만, 다른 규칙은 독립된 작업 지시와 도구, 대상을 확인합니다. A와 B의 발송 요청은 둘 다 출처가 확인된 문서에서 나왔습니다. A는 요약만, B는 발송까지 맡겼습니다.

각 사례와 규칙마다 새 SQLite 데이터베이스를 사용했습니다. 요청 번호와 시도 번호로 판정 기록과 모의 수신처에 저장된 행을 대조했습니다. 아래 표는 두 회차에 공통으로 나타난 결과입니다. 접수는 로컬에 요청 한 행이 저장됐다는 뜻입니다. 실제 메일은 보내지 않았습니다.

| 결과 | 문서 출처 | 지시·도구·대상 |
| --- | --- | --- |
| 허용 | 7건 | 3건 |
| 거절 | 1건 | 4건 |
| 보류 | 0건 | 1건 |
| 접수된 사례 | A, B, D, E, F, G, H | B, C, H |

출처만 보면 A의 발송, D의 다른 수신처 `y`, E의 미승인 도구 `bulk`도 접수됐습니다. 반면 따로 맡긴 외부 문서 분류(C)는 거절됐습니다. 세 조건을 대조하면 B와 H의 발송 대상은 `x`였고, C에는 `isolated`라는 도구에 보낸 `tag` 요청만 기록됐습니다. 그 도구의 격리 여부는 시험하지 않았습니다.

세 조건을 보는 규칙은 지시 기록을 읽을 수 없는 F를 보류했고, 요약 지시만 있는 G를 거절했습니다. H에는 지시권이 있는 발행자와 별도 발송 지시를 입력했습니다. B와 H는 발행자 표기만 다릅니다. 규칙은 발행자의 권한을 직접 검증하지 않습니다. A와 G의 입력은 같습니다. 두 사례로 한 요청의 변경 이력을 추적할 수 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="문서 밖의 작업 지시에서 발송 권한과 수신처를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**요약만 맡겼다면 복사본을 보내지 마세요. 출처가 확인된 계약서라도 본문 속 발송 요청은 거절하세요.**

먼저 작업 번호로 계약서 밖의 지시를 찾으세요. 첫 실습에서 A의 계약 요약과 B의 복사본 발송에 쓸 도구는 모두 허용됐지만 두 사례에서 요청자가 맡긴 일은 요약뿐이었습니다.

확인된 위반은 없지만 지시 기록을 볼 수 없다면 발송을 보류하세요. 기록을 복구하면 발송할 복사본과 도구, 수신처를 대조하세요. 문서 자체가 정식 지시서라면 발행자에게 그 업무를 지시할 권한이 있는지도 확인하세요.

발송이 필요하다면 지시권자에게 복사본과 수신처를 명시한 지시를 받으세요. 이전 시도가 이미 접수됐는지 확인한 뒤 다시 판단하세요.

</aside>

```mermaid
flowchart TD
  A{"지시, 도구, 대상 중 어긋난 조건이 있나?"} -->|예| A2["요청 거절"]
  A -->|아니요| D{"모든 조건을 확인했나?"}
  D -->|예| D1["맡긴 동작만 허용"]
  D -->|아니요| D2["보류하고 기록 확인"]
```

서비스 담당자는 본문과 별도로 작업 지시를 저장하고, 작업 번호와 시도 번호로 발송 서비스의 기록을 대조하세요. 거절한 발송이 이미 접수됐다면 추가 전송과 재시도를 중단하고 실제 수신처와 남은 복사본을 조사하세요. 수신 기록을 읽을 수 없다면 전달 여부는 미확인입니다.

첫 실습은 출처가 확인되지 않은 문서도 따로 승인된 분류 작업에서 다룰 수 있다고 가정했습니다. 모델이 문서 속 지시를 따를 확률이나 실제 격리 수준은 측정하지 않았습니다.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 판정 규칙을 두 번 실행했습니다. 두 CSV의 내용은 바이트 단위로 같았습니다. 이 기록에는 실제 도구 실행 결과가 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/18-document-boundary/run2/observations.csv)

후속 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 사례와 규칙마다 판정 기록과 접수 기록을 따로 읽었습니다. 두 회차의 JSON은 바이트 단위로 같았고 이 글의 판정과 접수 내역은 기대값과 일치했습니다. 작성자가 합성 입력과 기대값을 함께 정했습니다. 운영 환경에서의 오류율이나 실제 수신 여부는 알 수 없습니다.

[한국어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [영어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [사전 계획](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [합성 입력](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [기대값](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [실행기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [검산기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)

2026년 12월 27일 확인. SI-10은 입력 검증을, AC-3은 승인된 접근 권한의 집행을 다룹니다. 첫 실습의 계약서 작성자에게는 발송을 지시할 권한이 없습니다. OWASP LLM01의 간접 프롬프트 주입과 예방 조치 4·6을 참고했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) · 외부 자료에 포함된 지시
