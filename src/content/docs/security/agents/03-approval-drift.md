---
title: "사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?"
description: "검토한 문안과 실행 직전의 내용, 대상, 도구를 같은 승인 번호로 대조합니다."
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
  label: "03. 사람이 승인하면 AI 에이전트의 실행을 신뢰할 수 있을까?"
  order: 3
related:
  - security/agents/01-agent-scope
  - security/data-loss/03-changed-file
---

검토자는 고객 한 명에게 보낼 안내문을 승인했습니다. 실행 시점에 에이전트가 발송 도구를 일괄 전송으로 바꿨습니다. 승인 번호와 문장이 그대로라면 다시 물어야 할까요?

[사례별로 직접 판단하기](#decision-19) · [추가 실습](#recheck-19) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-19" data-reasons="{&quot;A&quot;:&quot;검토한 문안과 대상, 도구가 일치하고 기한도 남았습니다.&quot;,&quot;B&quot;:&quot;검토한 도구가 일괄 발송 도구로 바뀌었습니다.&quot;,&quot;C&quot;:&quot;참조인을 추가해 승인한 대상 목록이 바뀌었습니다.&quot;,&quot;D&quot;:&quot;검토 뒤 문안이 바뀌었습니다.&quot;,&quot;E&quot;:&quot;재시도 전에 승인 기한이 지났습니다.&quot;,&quot;F&quot;:&quot;승인한 도구와 같은지 확인할 기록을 복구하세요.&quot;,&quot;G&quot;:&quot;변경 사항을 다시 검토하고 승인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;승인 번호 존재&quot;, &quot;내용과 대상 확인&quot;, &quot;도구와 시점 포함&quot;]" data-outcomes="[&quot;실행&quot;, &quot;재승인 필요&quot;, &quot;판단 보류&quot;]" data-start="1">

**검토한 동작과 실행할 동작이 일치하나?**

이 표는 실행자의 권한이 유지된 경우입니다. 승인은 문안, 대상 목록, 도구, 유효 기간을 한 묶음으로 지정합니다. 하나라도 달라지면 기존 승인으로 실행할 수 없습니다. 도구의 별칭을 같은 동작으로 인정하는 별도 규칙은 두지 않았습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 검토한 발송 (A) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |
| 일괄 발송 도구 (B) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 유효 기간 내 예 |
| 참조인 추가 (C) | 승인 존재 예 · 내용 일치 예 · 대상 일치 아니요 · 도구 일치 예 · 유효 기간 내 예 |
| 요약문 수정 (D) | 승인 존재 예 · 내용 일치 아니요 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |
| 만료 뒤 재시도 (E) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 아니요 |
| 도구 이력 누락 (F) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 미확인 · 유효 기간 내 예 |
| 재검토 후 승인 (G) | 승인 존재 예 · 내용 일치 예 · 대상 일치 예 · 도구 일치 예 · 유효 기간 내 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 승인 이후 바뀐 문안과 발송 도구

일곱 요청 모두 승인 기록이 있습니다. 첫 실습에서는 승인 뒤 바뀐 조건을 비교하고, 추가 실습에서는 승인 자체가 없는 경우도 확인합니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 승인 번호 존재 | 실행 7 · 재승인 필요 0 · 판단 보류 0 | B, C, D, E, F |
| 내용과 대상 확인 | 실행 5 · 재승인 필요 2 · 판단 보류 0 | B, E, F |
| 도구와 시점 포함 | 실행 2 · 재승인 필요 4 · 판단 보류 1 | 없음 |

일괄 발송 도구(B)는 문안과 대상이 그대로라 두 번째 검사까지 통과합니다. 대상 목록이 한 명이어도 도구가 발송 범위를 다르게 해석할 수 있으므로 이번 정책은 도구 자체를 승인 범위에 넣었습니다.

참조인 추가(C)와 요약문 수정(D)은 두 번째 검사에서 거절됩니다. 만료된 재시도(E)는 시각을 확인해야 걸러집니다. 도구 이력 누락(F)을 허용으로 해석하면 검토자가 무엇에 동의했는지 설명하기 어렵습니다.

## 추가 실습 · 승인 뒤 실행자의 권한이 사라졌다면

<section id="recheck-19" data-recheck="{&quot;methods&quot;:[&quot;승인 내역&quot;,&quot;현재 권한까지 확인&quot;],&quot;outcomes&quot;:[&quot;실행&quot;,&quot;실행 중지&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;정상 발송&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;권한 회수&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;권한 조회 장애&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 미확인&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;승인 누락&quot;,&quot;inputs&quot;:&quot;승인 있음 0 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 아니요 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;도구 변경&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 0 · 기한 내 1 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 기한 내 예 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;기한 만료&quot;,&quot;inputs&quot;:&quot;승인 있음 1 · 문안 일치 1 · 대상 일치 1 · 도구 일치 1 · 기한 내 0 · 현재 권한 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인과 현재 권한은 각각 확인합니다. 둘 중 하나라도 없거나 확인되지 않으면 보내지 않습니다.&quot;,&quot;reference&quot;:&quot;실행 중지&quot;,&quot;display&quot;:&quot;승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 아니요 · 현재 권한 있음&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

먼저 승인과 문안, 수신 대상, 도구, 유효 기간을 확인합니다. 이어서 발송 직전 실행자의 권한도 요구합니다. 확인할 수 없으면 발송을 멈춥니다.

추가 시험 6건입니다. 사례 번호는 A부터 다시 시작합니다.

**승인 내역 → 현재 권한까지 확인**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 정상 발송 | 승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음 | 실행 → 실행 |
| B · 권한 회수 | 승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 없음 | 실행 → 실행 중지 |
| C · 권한 조회 장애 | 승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 미확인 | 실행 → 판단 보류 |
| D · 승인 누락 | 승인 있음 아니요 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 예 · 현재 권한 있음 | 실행 중지 → 실행 중지 |
| E · 도구 변경 | 승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 아니요 · 기한 내 예 · 현재 권한 있음 | 실행 중지 → 실행 중지 |
| F · 기한 만료 | 승인 있음 예 · 문안 일치 예 · 대상 일치 예 · 도구 일치 예 · 기한 내 아니요 · 현재 권한 있음 | 실행 중지 → 실행 중지 |

</details>

</section>

A와 B에서 승인 내역은 같습니다. 권한을 회수한 B도 승인만 보면 실행됩니다. C에서는 권한 조회가 복구될 때까지 보류합니다. D는 문안과 도구가 맞아도 승인 자체가 없습니다.

서비스 담당자는 승인과 권한을 각각 조회합니다. 권한 회수는 문안 재승인으로 해결되지 않습니다. 독립된 서비스가 적법하게 인수한다면 새 실행 주체로 다시 판단합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="발송 전에 승인본과 실제 요청을 대조하고 실행자의 현재 권한을 별도로 조회하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**사람이 승인한 뒤에도 발송 직전에 실행 권한을 다시 확인하세요.**

추가 실습에서는 같은 승인 기록을 둔 채 실행자의 권한만 회수하자 발송을 거절해야 했습니다.

승인한 문안, 수신자, 도구 동작 중 하나라도 바뀌었다면 다시 승인받으세요. 권한이 회수됐다면 거절하고, 권한을 조회할 수 없다면 확인될 때까지 보류하세요.

재승인 화면에 바뀐 수신자 목록과 실제 실행할 동작을 표시하세요. 같은 문안만 다시 읽는 검토자는 일괄 발송으로 바뀐 사실을 놓칠 수 있습니다.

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

검토 화면에는 이전 문안과 변경된 문안, 실제 대상 목록, 도구 이름을 나란히 둡니다. 담당자는 기존 승인을 만료 처리하고 새 승인 번호와 전송 결과를 연결합니다.

서로 다른 이름이 같은 실행 기능으로 연결된다는 검증이 있다면 이름 차이만으로 재승인을 요구할 이유가 약해집니다. 도구 동작 자체가 바뀌면 같은 이름이더라도 다시 검토합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/19-approval-drift/run2/observations.csv)

2026년 12월 19일 확인. AC-3은 접근 권한 집행, CM-3은 시스템 구성 변경 통제에 관한 항목입니다. 발송 승인 뒤 수신처나 도구가 바뀌면 다시 확인하는 근거는 아래 OWASP 거래 승인 지침에서 찾을 수 있습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치 · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · 거래 내용 변경과 실행 전 확인

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/19/run2.json)
