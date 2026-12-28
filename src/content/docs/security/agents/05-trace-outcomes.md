---
title: "AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?"
description: "환불을 다시 요청하기 전에 요청 번호로 원장 건수와 승인 금액, 대기 중인 시도를 대조합니다."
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
  label: "05. 환불 요청과 원장 대조"
  order: 5
related:
  - security/agents/04-delegation-chain
  - security/assurance/02-log-receipts
tags: [agents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

에이전트가 환불을 마쳤다고 답했습니다. 도구 호출은 두 번이고 첫 응답이 없습니다. 담당자가 고객에게 환불은 한 번만 처리됐다고 답하려면 어떤 기록이 필요할까요?

[사례별로 직접 판단하기](#decision-30) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-30" data-reasons="{&quot;A&quot;:&quot;요청 번호와 연결된 환불을 한 건 확인했습니다.&quot;,&quot;B&quot;:&quot;완료 안내가 나갔지만 마감 원장에 환불이 없습니다. 지급 상태를 확인하세요.&quot;,&quot;C&quot;:&quot;두 건이 반영됐습니다. 추가 재시도를 중지하고 중복분을 확인하세요.&quot;,&quot;D&quot;:&quot;응답은 유실됐지만 원장에서 환불 한 건을 확인했습니다.&quot;,&quot;E&quot;:&quot;한 건이 있어도 이번 요청의 환불인지 연결해야 합니다.&quot;,&quot;F&quot;:&quot;원장을 다시 조회하기 전까지 재전송을 보류하세요.&quot;,&quot;G&quot;:&quot;복구한 원장에서 한 건만 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;완료 안내&quot;, &quot;성공 응답&quot;, &quot;요청과 원장 대사&quot;]" data-outcomes="[&quot;단일 처리 입증&quot;, &quot;입증 조건 불충족&quot;, &quot;판단 보류&quot;]" data-start="1">

**한 요청에 연결된 환불이 정확히 한 건인가?**

첫 실습에서는 요청 번호로 실행자와 도구 호출을 연결하고, 마감 원장에서 같은 요청으로 처리된 환불이 한 건인지 확인합니다. ‘단일 처리 입증’은 선택한 규칙의 판정입니다. 완료 안내나 도구 응답만 보는 규칙은 원장 건수를 확인하지 않습니다. 원장 건수는 합성 입력입니다. 금액과 고객 계좌 입금 여부는 이 네 가지 입력으로 확인할 수 없습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 환불 요청 (A) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 1 |
| 접수 내역 (B) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 0 |
| 호출 시도 (C) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 2 |
| 응답 기록 (D) | 완료 안내 아니요 · 도구 성공 응답 아니요 · 요청 연결 예 · 원장 건수 1 |
| 요청 번호 (E) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 미확인 · 원장 건수 1 |
| 원장 조회 (F) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 미확인 |
| 복구 후 조회 (G) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 1 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 같은 성공 응답에 서로 다른 환불 건수

환불 요청 일곱 건에 세 규칙을 각각 적용했습니다. 완료 안내만 본 규칙과 도구의 성공 응답만 본 규칙은 일곱 건 모두 같은 판정을 내렸습니다. 이 사례들에서는 두 신호가 항상 함께 나타나거나 함께 빠졌습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 완료 안내 | 단일 처리 입증 6 · 입증 조건 불충족 1 · 판단 보류 0 | B, C, D, E, F |
| 성공 응답 | 단일 처리 입증 6 · 입증 조건 불충족 1 · 판단 보류 0 | B, C, D, E, F |
| 요청과 원장 대사 | 단일 처리 입증 3 · 입증 조건 불충족 2 · 판단 보류 2 | 없음 |

A, B, C는 모두 완료 안내와 도구의 성공 응답이 있습니다. 네 가지 입력 중 원장 건수만 1건, 0건, 2건으로 다릅니다. B와 C 모두 한 건이라는 조건을 충족하지 못하지만, B에서는 처리 대기 여부를 확인하고 C에서는 중복 여부를 조사해야 합니다.

D는 두 신호가 모두 없어도 요청에 연결된 환불이 한 건입니다. E는 원장에 한 건이 있어도 어느 요청의 결과인지 알 수 없습니다. F는 원장을 열 수 없어 건수를 모릅니다. E와 F 모두 판단을 보류합니다. 복구 뒤 조회한 G의 입력은 A와 같습니다.

### 환불 확인 안내를 남긴 요청

별도 실습에서는 환불 요청 12건을 A부터 L까지 구분했습니다. 각 요청의 승인 금액을 가상의 화폐 단위로 100씩 정했습니다. 환불 내역과 대기 작업은 미리 정한 입력입니다. 규칙이 확인 안내를 허용하면 모의 수신처에 안내 한 건을 기록합니다. 환불을 실행하거나 고객에게 안내를 보내지는 않았습니다.

요청 번호와 시도 번호로 판정과 수신처의 기록을 대조했습니다. 두 회차 모두 아래와 같았습니다. 마지막 열은 안내를 거절한 건수와 판단을 보류한 건수를 순서대로 표시합니다.

| 확인한 기록 | 안내를 남긴 사례 | 거절 · 보류 |
| --- | --- | --- |
| 에이전트의 완료 안내 | 10건 · A, B, C, E, F, G, I, J, K, L | 2건 · 0건 |
| 도구의 성공 응답 | 10건 · A, B, C, E, F, G, H, J, K, L | 2건 · 0건 |
| 요청에 연결된 환불 한 건 | 7건 · A, D, G, H, I, K, L | 3건 · 2건 |
| 한 건, 승인 금액 일치, 대기 작업 없음 | 5건 · A, D, G, H, I | 5건 · 2건 |

앞의 두 규칙은 각각 안내 10건을 남겼지만 대상이 달랐습니다. H는 도구의 성공 응답만, I는 에이전트의 완료 안내만 있었습니다. D에는 두 신호가 모두 없어도 해당 요청으로 100이 한 번 반영됐고 대기 작업이 없었습니다. 원장을 대조한 두 규칙은 D에 안내를 남기고, 요청 연결을 확인할 수 없는 E와 원장을 읽을 수 없는 F는 판단을 보류했습니다.

A와 J는 원장 전체 합계가 100으로 같습니다. J의 100은 다른 요청에 속해 이번 요청 번호로 조회하면 0건입니다. K는 한 건이지만 금액이 90입니다. 건수만 대조한 규칙은 K에도 승인 금액 100으로 안내를 남겼습니다. L은 100이 한 번 반영됐지만 같은 요청의 다른 시도가 대기 중입니다. 마지막 규칙은 J, K, L 모두 안내를 거절했습니다.

안내 거절을 환불 재시도 허가로 해석하면 안 됩니다. B처럼 반영 건수가 0이어도 대기 작업이 있다면 그 결과를 먼저 확인하세요. C처럼 두 건이 보이면 각 시도의 환불 번호를 대조하세요. 두 건이 생긴 원인은 이 실습에서 확인할 수 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="재시도 전에 요청 번호로 원장의 환불 건수와 금액, 처리 대기 건을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**같은 요청 번호로 이미 처리된 금액과 건수를 확인하기 전에는 환불을 다시 요청하지 마세요.**

첫 실습에서 에이전트와 도구가 모두 성공을 알린 A, B, C의 원장 건수는 1건, 0건, 2건이었습니다. 두 번째 호출의 성공 응답만으로는 첫 번째 호출의 결과를 알 수 없습니다.

요청을 연결할 수 없거나 원장을 열 수 없으면 재시도를 보류하세요. 0건이어도 대기 중인 시도가 있는지 확인하세요. 한 건이면 승인 금액과 대조하세요. 금액이 다르거나 다른 시도가 대기 중이면 완료 안내와 재시도를 모두 멈추세요. 두 건이면 재시도를 멈추고 중복으로 확인된 건의 정정을 요청하세요.

첫 호출에 응답이 없었다면 새 환불로 접수하기 전에 같은 환불 번호로 결제 기관의 처리 내역을 조회하세요. 고객에게 입금 완료를 안내하려면 결제 기관에서 계좌 입금 여부까지 따로 확인하세요.

</aside>

```mermaid
flowchart TD
  A{"환불 요청과 실행자 및 도구 호출이 연결됐나?"} -->|예| D
  A -->|아니요| A2["단일 처리 입증 불가"]
  A -->|미확인| A3["재전송을 멈추고 연결 기록 복구"]
  D{"마감 원장에 해당 환불이 한 건인가?"} -->|예| D1["한 건 확인 후 승인 금액과 대기 내역 대조"]
  D -->|아니요| D2["재전송 중지 후 누락과 중복 확인"]
  D -->|미확인| D3["재전송을 멈추고 원장 재조회"]
```

운영 담당자는 요청 번호에 승인한 작업 계획과 위임 주체, 실행자, 시도별 호출 번호, 환불 번호를 연결합니다. 도식의 ‘한 건 확인’은 첫 실습의 건수 판단입니다. 승인 금액과 대기 작업을 대조한 뒤에야 확인 안내 여부를 결정합니다.

내부 원장이 접수만 기록한다면 한 건을 접수했다는 사실까지만 답하세요. 중복이 확인되면 정정 권한자가 처리한 내역을 원장과 결제 기관에서 다시 대조하세요.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 합성 사례 7건에 세 규칙을 두 번 적용했습니다. 회차마다 판정 21개를 담은 CSV 파일이 바이트 단위로 같았습니다. 실습 화면은 저장된 판정을 보여 줍니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run2/observations.csv)

2026년 12월 19일 확인. AU-3은 감사 기록의 내용, AU-6(3)은 여러 저장소의 기록 대조, IR-5는 사고 추적을 다룹니다. 환불 요청별로 마감 원장에 한 건이 있는지 확인하는 기준은 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, AU-6.3, IR-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

별도 원장 실습은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 12건에 네 규칙을 각각 적용해 회차마다 판정 48개를 기록했습니다. 사례와 규칙의 조합마다 새 메모리 데이터베이스를 썼습니다. 두 JSON 파일이 바이트 단위로 같았고 판정과 안내 기록은 사전 기대값과 일치했습니다. 한 작성자가 입력과 기대값을 정했습니다. 운영 환경에서의 중복 환불이나 잘못된 안내의 발생률은 추정할 수 없습니다.

[한국어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [영어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [사전 계획](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [합성 입력](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [기대값](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [실행기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [검산기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
