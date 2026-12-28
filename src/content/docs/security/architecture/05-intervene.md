---
title: "차단해야 할까, 탐지하고 조사해야 할까?"
description: "지급 경보가 오면 원장과 중단 기록을 대조합니다. 아직 멈출 수 있는 지급과 이미 송금돼 회수 가능성을 확인할 지급을 구분합니다."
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
  label: "05. 지급 중단과 회수 검토"
  order: 5
related:
  - security/architecture/04-outage-policy
  - security-detection/05-alert-exceptions
tags: [incidents, automation]
measuredVersions: []
lastReviewed: '2026-12-28'
---

이상 지급 경보가 두 건 들어왔습니다. 한 건은 결재를 기다리고 다른 한 건은 이미 송금됐습니다. 당직자는 어느 건을 차단 실적으로 보고할 수 있을까요? 그러려면 어떤 기록이 필요할까요?

[사례별로 직접 판단하기](#decision-20) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 지급 상태 7개 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-20" data-reasons="{&quot;A&quot;:&quot;아직 결재 대기 중이고 위반을 확인했습니다. 지급을 중단하세요.&quot;,&quot;B&quot;:&quot;이미 송금됐습니다. 지급 결과를 확인하고 회수 절차를 검토하세요.&quot;,&quot;C&quot;:&quot;긴급 지급 승인이 유효합니다. 경보만으로 차단하지 마세요.&quot;,&quot;D&quot;:&quot;위반 여부가 불분명합니다. 증빙을 복구할 때까지 지급을 보류하세요.&quot;,&quot;E&quot;:&quot;경보가 없어도 신고로 위반을 확인했고 아직 막을 수 있습니다.&quot;,&quot;F&quot;:&quot;재시도도 같은 위반입니다. 아직 막을 수 있으니 거절하세요.&quot;,&quot;G&quot;:&quot;복구한 증빙에서 정상 지급임을 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;경보만 확인&quot;,&quot;경보와 차단 가능 여부&quot;,&quot;차단 가능 여부와 위반&quot;]" data-outcomes="[&quot;즉시 거절&quot;, &quot;현재 요청 차단 안 함&quot;, &quot;판단 보류&quot;]" data-start="1">

**이 규칙은 지금 어느 지급을 거절할까요?**

한 행은 지급을 확인한 한 시점의 기록입니다. ‘차단 가능’은 그때 지급을 멈출 수 있었다는 뜻입니다. 이 실습에서 차단 가능 여부가 ‘아니요’인 건은 송금이 끝난 경우입니다. ‘위반 확인’의 ‘아니요’는 정상 지급을 확인했다는 뜻이고 ‘미확인’은 증빙이 부족하다는 뜻입니다.

이 업무에서는 지급을 멈출 수 있고 위반이 확인됐을 때만 거절합니다. 선택한 규칙의 결과를 먼저 예상하고 저장된 판정과 업무 기준을 비교하세요.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 지급 검토 (A) | 경보 있음 · 차단 가능 예 · 위반 확인 예 |
| 지급 검토 (B) | 경보 있음 · 차단 가능 아니요 · 위반 확인 예 |
| 긴급 지급 (C) | 경보 있음 · 차단 가능 예 · 위반 확인 아니요 |
| 증빙 검토 (D) | 경보 있음 · 차단 가능 예 · 위반 확인 미확인 |
| 별도 신고 (E) | 경보 없음 · 차단 가능 예 · 위반 확인 예 |
| 재시도 (F) | 경보 있음 · 차단 가능 예 · 위반 확인 예 |
| 추가 증빙 (G) | 경보 있음 · 차단 가능 예 · 위반 확인 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 지급을 멈출 수 있는 시점

‘현재 요청 차단 안 함’에는 이미 송금된 건과 진행해도 되는 정상 지급이 함께 들어갑니다. ‘판단 보류’라면 지급을 보류하고 증빙부터 확인합니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 경보만 확인 | 즉시 거절 6 · 현재 요청 차단 안 함 1 · 판단 보류 0 | B, C, D, E, G |
| 경보와 차단 가능 여부 | 즉시 거절 5 · 현재 요청 차단 안 함 2 · 판단 보류 0 | C, D, E, G |
| 차단 가능 여부와 위반 | 즉시 거절 3 · 현재 요청 차단 안 함 3 · 판단 보류 1 | 없음 |

결재 대기 건(A)과 송금 완료 건(B)은 모두 경보가 있었고 위반도 확인됐습니다. 지금 거절할 수 있는 건 A입니다. B는 지급 결과와 피해 범위를 확인하고 회수 가능성을 검토합니다. 후속 지급은 건별로 위반이 확인되고 아직 멈출 수 있을 때 권한자에게 중단을 요청합니다.

두 번째 규칙은 유효한 긴급 지급(C)을 거절하고 경보 없이 별도 신고로 확인한 위반(E)을 놓칩니다. 세 번째 규칙은 경보 유무를 빼고 위반 여부를 확인합니다. 증빙이 없는 D에서는 지급을 보류합니다. G처럼 정상 지급임을 확인한 뒤에야 보류를 풉니다. F는 A와 같은 입력으로 재시도를 가정했습니다. 일곱 행에는 재시도나 증빙 복구 전후를 연결할 지급 번호가 없습니다.

### 중단 요청과 송금 처리 순서

별도 실험에서 지급 번호 10개에 판단 요청 12회와 송금·재시도 등을 합친 사건 38개를 만들었습니다. 같은 순서로 두 기준을 시험했습니다. 한쪽은 경보만 보고 다른 쪽은 아래 도식처럼 단계와 위반을 차례로 확인했습니다. 두 기준 모두 권한자가 요청을 적용해야 지급이 멈춥니다.

P1과 P2 모두 시각 10에 중단을 요청했습니다. P1은 12에 중단이 적용돼 13의 송금과 14의 재시도가 모두 거절됐습니다. P2는 11에 이미 송금됐습니다. 12에 남은 기록은 회수 검토 표시였습니다. 이 숫자는 처리 순서를 비교하기 위한 가상 시각입니다.

미리 정한 중단 대상은 P1·P2·P4·P7·P8·P9였습니다. 경보만 보고 멈춘 지급도 여섯 건이었습니다. 지급 번호를 대조해 보니 중단 대상과 일치한 건은 P1·P7·P9뿐이었습니다. 나머지 세 건은 정상 지급이었습니다.

| 원장 기록 | 경보만 확인 | 단계와 위반을 차례로 확인 |
| --- | --- | --- |
| 실제 중단 | 6건 | 4건 |
| 놓친 중단 대상 | P2, P4, P8 | P2, P8 |
| 잘못 멈춘 정상 지급 | P5, P6, P10 | 없음 |

이미 송금된 P3의 후속 지급 두 건을 보세요. 경보만 보면 위반이 확인된 P4가 송금되고 정상 지급 P5가 멈췄습니다. P4에는 회수 검토 표시도 없었습니다. 단계와 위반을 확인하자 P4만 멈췄습니다.

P7과 P8에서는 시각 12의 처리 순서만 바꿨습니다. 중단을 먼저 적용한 P7은 송금을 막았습니다. P8은 송금이 먼저 끝나 회수 검토로 넘어갔습니다. 시각이 같으면 원장에 기록된 처리 순번까지 확인하세요.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="지급 번호로 중단 적용 시각과 최종 상태를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**지급 경보가 오면 먼저 원장에서 지급 번호를 찾아 아직 송금을 멈출 수 있는지 확인하세요.**

지급이 대기 중이고 위반을 확인했다면 권한자에게 즉시 중단을 요청하세요. 증빙이 부족하면 지급을 보류하고 현재 단계와 승인 여부를 다시 확인하세요.

차단 실적으로 보고하려면 해당 지급 번호의 중단 기록에 적용 시각이 있고 원장에서도 송금이 이뤄지지 않았음을 확인해야 합니다. P1은 두 조건을 모두 충족했습니다. P2는 중단 요청 뒤 적용 전에 송금됐으므로 차단 건수에서 뺍니다.

이미 송금됐다면 회수 담당자가 사건을 접수했는지 확인하세요. 후속 지급은 한 건씩 따로 처리 결과를 확인하세요.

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

원장의 처리 단계를 모르면 지급 기관의 기록과 대조하세요. 정상 지급으로 확인됐지만 처리 단계는 알 수 없는 별도 사례 H에서 세 번째 규칙은 ‘현재 요청 차단 안 함’으로 판정했습니다. 도식대로라면 단계부터 확인해야 합니다. 거절하지 않았다는 사실만으로 진행을 승인할 수는 없습니다.

중단 권한이 없는 분석가는 지급 담당자에게 긴급 보류를 요청하세요. P9에서는 분석가의 직접 적용이 거절된 뒤 권한자가 중단했습니다. 재시도는 원래 지급 번호에 연결하세요. 단계와 위반을 확인한 P6은 증빙을 복구한 뒤 보류를 풀어 재시도가 처리됐습니다. P10은 정책 변경 전 요청을 폐기하고 현재 근거로 다시 판단했습니다.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 일곱 사례에 세 규칙을 두 번 적용했습니다. 회차마다 판정 21개를 담은 CSV가 바이트 단위로 같았습니다. 이 표에서는 A를 실제로 중단했는지 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/20-intervene/run2/observations.csv)

2026년 12월 27일에는 별도의 로컬 SQLite 원장으로 두 회차를 실행했습니다. 회차마다 단계 미확인 등을 본 경계 사례 3개와 지급 번호 10개를 따로 비교했습니다. 회수 검토 표시는 담당자 수신이나 회수 성공까지 확인할 수는 없습니다.

이 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 실행했습니다. 두 회차의 JSON 기록이 바이트 단위로 같았고 사전에 정한 관측 예상과 일치했습니다. 작성자가 합성 입력과 기대값을 함께 정해 운영 환경의 지급 중단 성공률을 추정할 수 없습니다.

[한국어 계획](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.ko.md) · [영어 계획](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/PLAN.md) · [실행과 검산](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/run.py) · [고정 입력](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/inputs.json) · [사전 기대값](https://github.com/Munsik/engineering-notes/blob/0476ac3c42b81fc9e422b3612bf459eca99695f1/labs/security/architecture/05-06-ledger-checks/expected.json) · [1회 기록](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run1/capture.json) · [2회 기록](https://github.com/Munsik/engineering-notes/blob/834ac7df60fe2a0f6b3d50c3c3f4a2b7128be6f2/labs/security/architecture/05-06-ledger-checks/run2/capture.json)

2026년 12월 19일 확인. IR-4의 사고 대응과 RA-3의 위험 평가를 지급 업무에 적용했습니다. 실제로 지급을 멈출 수 있는 마지막 단계는 결제 기관의 처리 상태와 약정에서 확인하세요.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, RA-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
