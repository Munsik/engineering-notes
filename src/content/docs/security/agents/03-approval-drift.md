---
title: "사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?"
description: "발송 직전에 승인한 문안·수신자·도구·기한과 실행자의 현재 권한을 대조합니다."
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/compare.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-decisions/compare.css
sidebar:
  label: "03. 발송 승인과 현재 권한"
  order: 3
related:
  - security/agents/01-agent-scope
  - security/data-loss/03-changed-file
tags: [agents, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

검토자는 고객 한 명에게 보낼 안내문을 승인했습니다. 실행 시점에 에이전트가 발송 도구를 일괄 전송으로 바꿨습니다. 승인 번호와 문장이 그대로라면 다시 물어야 할까요?

[사례별로 직접 판단하기](#decision-19) · [추가 실습](#recheck-19) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-19" data-reasons="{&quot;A&quot;:&quot;검토한 문안과 대상, 도구가 일치하고 기한도 남았습니다.&quot;,&quot;B&quot;:&quot;검토한 도구가 일괄 발송 도구로 바뀌었습니다.&quot;,&quot;C&quot;:&quot;참조인을 추가해 승인한 대상 목록이 바뀌었습니다.&quot;,&quot;D&quot;:&quot;검토 뒤 문안이 바뀌었습니다.&quot;,&quot;E&quot;:&quot;재시도 전에 승인 기한이 지났습니다.&quot;,&quot;F&quot;:&quot;승인한 도구와 같은지 확인할 기록을 복구하세요.&quot;,&quot;G&quot;:&quot;변경 사항을 다시 검토하고 승인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;승인 번호 존재&quot;, &quot;내용과 대상 확인&quot;, &quot;도구와 시점 포함&quot;]" data-outcomes="[&quot;실행&quot;, &quot;재승인 필요&quot;, &quot;판단 보류&quot;]" data-start="1">

**검토한 동작과 실행할 동작이 일치하나?**

첫 실습에서는 실행자가 발송 권한을 유지합니다. 한 번의 승인은 문안과 수신자 목록, 발송 도구, 유효 기간을 지정합니다. 이 실습에서는 도구의 별칭을 같은 동작으로 인정하는 규칙을 두지 않았습니다.

화면의 ‘실행’은 선택한 규칙이 발송을 허용했다는 뜻입니다. 승인 조건이 달라지면 ‘재승인 필요’, 다른 조건은 맞지만 대조할 근거가 없으면 ‘판단 보류’로 구분합니다. 실습 화면은 저장된 판정을 보여 줍니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 안내문 발송 (A) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |
| 도구 대조 (B) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 유효 기간 내 예 |
| 수신자 대조 (C) | 승인 존재 예 · 내용 일치 예 · 대상 일치 아니요 · 도구 일치 예 · 유효 기간 내 예 |
| 문안 대조 (D) | 승인 존재 예 · 내용 일치 아니요 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |
| 발송 재시도 (E) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 아니요 |
| 도구 기록 (F) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 미확인 · 유효 기간 내 예 |
| 재검토한 요청 (G) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 승인 이후 바뀐 문안과 발송 도구

일곱 요청 모두 승인 기록이 있습니다. A와 B는 수신자가 한 명이고 문안도 같습니다. 다섯 입력 중 승인한 도구와 요청한 도구가 일치하는지만 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 승인 번호 존재 | 실행 7 · 재승인 필요 0 · 판단 보류 0 | B, C, D, E, F |
| 내용과 대상 확인 | 실행 5 · 재승인 필요 2 · 판단 보류 0 | B, E, F |
| 도구와 시점 포함 | 실행 2 · 재승인 필요 4 · 판단 보류 1 | 없음 |

B는 단건 발송으로 승인받았지만 요청에는 일괄 발송 도구가 지정됐습니다. 문안과 대상만 대조하는 두 번째 규칙은 B를 허용합니다. 세 번째 규칙은 발송 방식까지 대조해 B에 재승인을 요구합니다.

참조인을 추가한 C와 문안을 바꾼 D는 두 번째 규칙부터 재승인이 필요합니다. 세 번째 규칙은 승인 만료 뒤 재시도한 E에도 재승인을 요구하고, 승인된 도구를 확인할 수 없는 F는 보류합니다. G는 변경 사항을 다시 검토해 승인한 사례입니다. A와 G의 다섯 입력값은 같습니다. 각 행은 별도 사례여서 한 요청의 변경 이력은 알 수 없습니다.

## 추가 실습 · 승인 뒤 실행자의 권한이 사라졌다면

<section id="recheck-19" data-recheck="{&quot;methods&quot;:[&quot;승인 내역&quot;,&quot;현재 권한까지 확인&quot;],&quot;outcomes&quot;:[&quot;실행&quot;,&quot;실행 중지&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 미확인&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 0 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 없음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 0 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;발송 검토&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 0 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 아니요 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

첫 기준은 발송 승인과 문안, 수신자, 도구, 기한을 대조합니다. 두 번째 기준은 발송 직전의 실행 권한까지 확인합니다. 여기서 ‘실행 중지’는 현재 요청을 막는 판정입니다. 첫 실습의 ‘재승인 필요’와 달리 중지 사유에 따라 다음 조치가 달라집니다.

별도 사례 여섯 건의 번호는 A부터 다시 시작합니다. 이 실습도 판정만 비교합니다.

**승인 내역 → 현재 권한까지 확인**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 발송 검토 | 승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음 | 실행 → 실행 |
| B · 발송 검토 | 승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 없음 | 실행 → 실행 중지 |
| C · 발송 검토 | 승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 미확인 | 실행 → 판단 보류 |
| D · 발송 검토 | 승인 없음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음 | 실행 중지 → 실행 중지 |
| E · 발송 검토 | 승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 기한 내 예 · 현재 권한 있음 | 실행 중지 → 실행 중지 |
| F · 발송 검토 | 승인 있음 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 아니요 · 현재 권한 있음 | 실행 중지 → 실행 중지 |

</details>

</section>

추가 A·B·C는 승인 조건이 모두 맞습니다. 발송 권한을 확인하기 전에는 세 요청 모두 허용 판정입니다. 현재 권한까지 보면 A만 허용합니다. 권한이 회수된 B는 중지하고, 조회할 수 없는 C는 권한을 확인할 때까지 보류합니다.

두 기준 모두 승인이 없는 D, 도구가 달라진 E, 기한이 끝난 F를 중지합니다. 이 세 건은 유효한 승인을 새로 받은 뒤 실행 권한을 다시 확인합니다. B에서처럼 권한이 회수됐다면 문안을 다시 승인해도 실행 권한은 돌아오지 않습니다.

### 발송 요청이 모의 수신처에 남은 경우

앞선 두 실습과 별도로 발송 요청 10건을 비교했습니다. 사례 번호는 A부터 다시 시작합니다. 첫 규칙은 승인 기록이 있으면 허용합니다. 두 번째 규칙은 승인한 문안과 수신자, 도구, 기한을 대조한 뒤 발송 권한도 확인합니다. 승인 기록이 없거나 승인 조건이 맞지 않으면 새 승인을 요구합니다.

규칙별로 요청 번호와 시도 번호를 대조해 모의 수신처에 저장된 행을 확인했습니다. 표는 두 회차에 공통으로 나타난 결과입니다. 접수 한 건은 로컬 원장에 발송 요청 한 행이 남았다는 뜻입니다. 실제 메일은 보내지 않았습니다.

| 결과 | 승인 기록만 확인 | 승인 조건과 현재 권한 확인 |
| --- | --- | --- |
| 허용 | 9건 | 2건 |
| 재승인 필요 | 0건 | 5건 |
| 거절 | 1건 | 1건 |
| 판단 보류 | 0건 | 2건 |
| 접수된 사례 | A, B, C, D, E, F, G, H, J | A, J |

두 규칙 모두 한 건씩 거절했지만 거절한 요청은 달랐습니다. 첫 규칙은 승인이 없는 I를 거절했습니다. 두 번째 규칙은 I를 ‘재승인 필요’로 분류해 새 승인을 요구하고, 발송 권한이 없는 G를 거절했습니다. 첫 규칙에서는 G의 요청이 수신처에 남았습니다.

A와 B는 같은 문안을 한 명에게 보내려 합니다. 첫 규칙에서 접수된 A의 도구는 단건 발송(`single`), B의 도구는 일괄 발송(`bulk`)입니다. 두 번째 규칙은 승인된 도구가 다른 B에 재승인을 요구했습니다. J는 일괄 발송 도구로 승인받아 두 규칙 모두 접수됐습니다. 세 요청 모두 대상은 한 명입니다. 이 기록으로 실제 수신자가 늘었다고 볼 수 없습니다.

두 번째 규칙은 수신자를 추가한 C와 문안을 바꾼 D에도 재승인을 요구했습니다. E는 가상 시각 5분에 만료됐고 요청 시각도 5분이어서 다시 승인을 받아야 했습니다. 승인한 도구를 확인할 수 없는 F와 현재 권한을 확인할 수 없는 H는 판단을 보류했습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="승인 번호로 문안·수신자·도구·기한을 대조하고 발송 직전 권한을 따로 조회하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**승인 번호가 있어도 발송 직전에 실행자의 현재 권한을 다시 확인하세요.**

추가 실습 B에서는 승인 조건이 모두 맞아도 발송 권한이 회수돼 ‘실행 중지’ 판정이 나왔습니다. 같은 문안을 다시 승인해도 권한을 잃은 실행자에게는 발송을 허용하지 마세요.

승인 번호로 문안과 수신자 목록, 실제로 쓸 도구의 동작과 기한을 대조하세요. 승인이 없거나 기한이 끝났거나 요청이 달라졌다면 발송을 멈추고 새 승인을 받으세요. 단건 발송이 일괄 발송으로 바뀌었다면 수신자가 한 명이어도 다시 검토해야 합니다.

승인 기록이나 현재 권한을 조회하지 못하면 발송을 보류하세요. 기록을 복구한 뒤 승인 조건과 권한이 모두 맞아야 발송을 허용합니다.

</aside>

```mermaid
flowchart TD
  A{"승인이 유효하고 문안과 대상 및 도구가 일치하나?"} -->|예| D
  A -->|아니요| A2["실행 중단 후 재승인 요청"]
  A -->|미확인| A3["승인 기록 확인 전 발송 보류"]
  D{"발송 직전에도 실행자에게 권한이 있나?"} -->|예| D1["승인한 범위로 발송"]
  D -->|아니요| D2["권한 회수 시 발송 중지"]
  D -->|미확인| D3["권한 조회 복구까지 보류"]
```

재승인 화면에 승인했던 문안과 새 문안, 실제 수신자 목록과 도구 동작을 나란히 표시하세요. 이전 승인 번호와 새 번호를 연결하고 요청별 시도 번호와 접수 기록을 남기세요. 중지한 요청이 이미 접수됐다면 추가 발송을 막고 실제 전달 여부를 따로 조사하세요.

도구 이름만 바뀌었고 두 이름이 같은 기능을 가리킨다는 사실을 검증했다면, 승인 정책에 따라 같은 도구로 인정할 수 있습니다. 이름이 같아도 동작이 달라졌다면 다시 검토하세요. 다른 서비스가 업무를 인수한다면 그 서비스의 권한을 새로 확인하세요.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 합성 사례 7건에 세 규칙을 두 번 적용했습니다. 회차마다 판정 21개를 담은 CSV 파일이 바이트 단위로 같았습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run2/observations.csv)

2026년 12월 19일 확인. AC-3은 접근 권한 집행, CM-3은 시스템 구성 변경 통제를 다룹니다. OWASP는 거래 내용이 바뀌면 기존 승인을 무효로 처리할 수 있다고 설명하고, 실행 직전에 승인을 최종 확인하도록 권고합니다. 이 실습에서 발송 도구와 수신자까지 승인 조건에 넣은 것은 이 업무에 맞춰 정한 정책입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치 · [OWASP §2.6, §2.8, §2.9](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · 거래 내용 변경과 승인 무효화, 실행 직전 확인, 유효 기간

추가 실습은 별도 프로세스 두 개에서 한 번씩 실행했습니다. 두 JSON 기록이 일치했습니다. 화면에서 사례를 고르면 저장된 판정을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run2.json)

후속 원장 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 이 글의 요청 10건에 규칙 두 개를 각각 적용해 회차마다 판정 20개를 기록했습니다. 요청과 규칙의 조합마다 새 데이터베이스를 사용했습니다. 두 JSON 파일이 바이트 단위로 같았고 판정과 접수 내역은 사전에 정한 기대값과 일치했습니다. 같은 작성자가 입력과 기대값을 정했습니다. 이 사례로 운영 환경의 오류율을 추정할 수 없습니다.

[한국어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [영어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [사전 계획](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [합성 입력](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [기대값](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [실행기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [검산기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
