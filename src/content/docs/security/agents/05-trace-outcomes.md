---
title: "AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?"
description: "에이전트의 완료 메시지와 도구 응답, 최종 업무 기록을 대조합니다."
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
  label: "05. AI 에이전트가 실행한 작업은 어디까지 추적할 수 있을까?"
  order: 5
related:
  - security/agents/04-delegation-chain
  - security/assurance/02-log-receipts
---

에이전트가 환불을 마쳤다고 답했습니다. 도구 호출은 두 번이고 첫 응답이 없습니다. 담당자가 고객에게 환불은 한 번만 처리됐다고 답하려면 어떤 기록이 필요할까요?

[사례별로 직접 판단하기](#decision-30) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-30" data-reasons="{&quot;A&quot;:&quot;요청 번호와 연결된 환불을 한 건 확인했습니다.&quot;,&quot;B&quot;:&quot;완료 안내가 나갔지만 마감 원장에 환불이 없습니다. 지급 상태를 확인하세요.&quot;,&quot;C&quot;:&quot;두 건이 반영됐습니다. 추가 재시도를 중지하고 중복분을 확인하세요.&quot;,&quot;D&quot;:&quot;응답은 유실됐지만 원장에서 환불 한 건을 확인했습니다.&quot;,&quot;E&quot;:&quot;한 건이 있어도 이번 요청의 환불인지 연결해야 합니다.&quot;,&quot;F&quot;:&quot;원장을 다시 조회하기 전까지 재전송을 보류하세요.&quot;,&quot;G&quot;:&quot;복구한 원장에서 한 건만 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;완료 안내&quot;, &quot;성공 응답&quot;, &quot;요청과 원장 대사&quot;]" data-outcomes="[&quot;단일 처리 입증&quot;, &quot;입증 조건 불충족&quot;, &quot;판단 보류&quot;]" data-start="1">

**한 요청에 연결된 환불이 정확히 한 건인가?**

요청과 실행 주체, 도구 호출이 같은 업무로 연결되고 마감된 원장에 그 요청의 환불이 정확히 한 건이어야 합니다. 도구 응답은 중간 기록입니다. 건수 미확인은 원장이 열리지 않은 경우입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정상 환불 (A) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 1 |
| 처리 대기 접수 (B) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 0 |
| 중복 재시도 (C) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 2 |
| 응답 유실 (D) | 완료 안내 아니요 · 도구 성공 응답 아니요 · 요청 연결 예 · 원장 건수 1 |
| 연결 키 누락 (E) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 미확인 · 원장 건수 1 |
| 원장 조회 장애 (F) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 미확인 |
| 복구 뒤 확인 (G) | 완료 안내 예 · 도구 성공 응답 예 · 요청 연결 예 · 원장 건수 1 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 같은 성공 응답에 서로 다른 환불 건수

환불 요청 일곱 건을 비교했습니다. 표에서 단일 처리를 입증하려면 같은 요청으로 연결되는 원장 기록이 정확히 한 건이어야 합니다. 금액과 고객 입금 여부는 별도 확인 사항입니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 완료 안내 | 단일 처리 입증 6 · 입증 조건 불충족 1 · 판단 보류 0 | B, C, D, E, F |
| 성공 응답 | 단일 처리 입증 6 · 입증 조건 불충족 1 · 판단 보류 0 | B, C, D, E, F |
| 요청과 원장 대사 | 단일 처리 입증 3 · 입증 조건 불충족 2 · 판단 보류 2 | 없음 |

정상 환불(A), 처리 대기(B), 중복 재시도(C)는 모두 완료 안내와 성공 응답이 있습니다. 원장 건수는 차례로 1건, 0건, 2건입니다. 완료 문장을 도구 응답으로 바꾸기만 해서는 이 세 경우가 구분되지 않습니다.

응답이 유실된 환불(D)은 두 중간 신호가 없어도 원장에서 한 건을 확인했습니다. 연결 키가 빠진 경우(E)는 원장에 한 건이 있어도 어떤 요청의 결과인지 모릅니다. 원장 장애(F)를 처리 건수 0으로 바꾸면 재시도 판단이 달라집니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="재시도 전에 요청 번호로 원장의 환불 건수와 금액, 처리 대기 건을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**환불을 다시 요청하기 전에 같은 요청 번호로 이미 처리된 금액과 건수를 확인하세요.**

에이전트와 도구가 모두 성공을 알린 세 사례에서 정상 환불(A)은 1건, 처리 대기(B)는 0건, 중복 재시도(C)는 2건이 원장에 남았습니다.

원장을 열 수 없으면 재시도를 보류하세요. 원장에 0건이면 처리 대기 여부부터 확인하세요. 한 건이면 승인 금액과 맞춰 보고, 두 건이면 재시도를 멈추고 정정을 요청하세요. 고객 입금 여부는 결제 기관에서 별도로 확인하세요.

응답이 없던 첫 호출을 새 환불로 다시 접수하기 전에 결제 기관에서 같은 환불 번호를 조회하세요. 두 번째 호출 성공만으로 첫 번째 호출의 결과는 알 수 없습니다.

</aside>

```mermaid
flowchart TD
  A{"환불 요청과 실행자 및 도구 호출이 연결됐나?"} -->|예| D
  A -->|아니요| A2["단일 처리 입증 불가"]
  A -->|미확인| A3["재전송을 멈추고 연결 기록 복구"]
  D{"마감 원장에 해당 환불이 한 건인가?"} -->|예| D1["단일 처리 확인 후 수취 내역 대조"]
  D -->|아니요| D2["재전송 중지 후 누락과 중복 확인"]
  D -->|미확인| D3["재전송을 멈추고 원장 재조회"]
```

운영 담당자는 요청 번호, 위임 주체, 호출 시도별 번호, 환불 번호를 연결합니다. 결과를 모르면 재전송을 멈추고 마감 원장을 대조합니다. 중복이 맞으면 정정 권한자가 환불 내역을 조정한 뒤 다시 확인합니다.

원장이 내부 접수만 기록한다면 단일 접수까지 설명할 수 있습니다. 고객 계좌의 입금 완료를 답하려면 결제 기관의 처리 결과가 추가로 필요합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/30-trace-outcomes/run2/observations.csv)

2026년 12월 19일 확인. AU-3과 AU-6.3은 기록 내용과 서로 다른 기록의 연결을, IR-5는 사고 추적을 다룹니다. 이 글에서는 환불 처리 건수를 확인하려고 마감 원장까지 대조합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, AU-6.3, IR-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
