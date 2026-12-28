---
title: "여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?"
description: "계약서 조회 요청에서 최초·중간·마지막 위임의 범위와 기한, 회수 여부를 대조합니다."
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
  label: "04. 단계별 위임 범위"
  order: 4
related:
  - security/agents/01-agent-scope
  - security/agents/03-approval-drift
tags: [agents, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

직원이 계약서 한 건의 요약을 맡겼습니다. 첫 에이전트가 문서 검색을 다른 에이전트에 넘겼습니다. 두 번째 에이전트가 부서 전체 문서를 읽을 수 있다면 이번 검색도 그 범위를 써도 될까요?

[사례별로 직접 판단하기](#decision-29) · [추가 실습](#recheck-29) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-29" data-reasons="{&quot;A&quot;:&quot;한 건의 조회가 최초 위임과 하위 업무에 모두 포함됩니다.&quot;,&quot;B&quot;:&quot;최초 요청은 계약 한 건으로 한정됩니다. 부서 전체를 검색할 수 없습니다.&quot;,&quot;C&quot;:&quot;검색 담당자가 맡은 업무에 발송은 없습니다.&quot;,&quot;D&quot;:&quot;최초 요청자가 재위임을 허용하지 않았습니다.&quot;,&quot;E&quot;:&quot;실행자의 권한이 회수됐습니다.&quot;,&quot;F&quot;:&quot;최초 요청 기록을 복원해야 범위를 확인할 수 있습니다.&quot;,&quot;G&quot;:&quot;복원한 최초 위임의 범위보다 넓습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;실행자만&quot;, &quot;마지막 위임만 추가&quot;, &quot;전체 범위 대조&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**최초 위임이 재위임까지 허용했나?**

첫 실습에서는 한 번만 업무를 넘깁니다. 실행자의 권한과 재위임 허용 여부를 확인하고, 요청한 동작이 처음 맡긴 일과 하위 작업의 범위에 모두 들어가는지 대조합니다. 처음 요청한 기록을 찾을 수 없는 F에서는 무엇을 더 확인해야 할까요?

화면의 ‘실행’은 규칙이 요청을 허용했다는 뜻입니다. 한 조건이라도 위반한 사실이 확인되면 거절합니다. 위반이 확인된 조건은 없지만 필요한 기록을 확인할 수 없으면 판단을 보류합니다. 실습 화면은 저장된 판정을 보여 줍니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약서 조회 (A) | 실행자 권한 예 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 예 |
| 부서 자료 검색 (B) | 실행자 권한 예 · 최초 범위 아니요 · 하위 범위 예 · 재위임 허용 예 |
| 자료 발송 (C) | 실행자 권한 예 · 최초 범위 예 · 하위 범위 아니요 · 재위임 허용 예 |
| 재위임 확인 (D) | 실행자 권한 예 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 아니요 |
| 권한 확인 (E) | 실행자 권한 아니요 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 예 |
| 최초 요청 확인 (F) | 실행자 권한 예 · 최초 범위 미확인 · 하위 범위 예 · 재위임 허용 예 |
| 조회 재시도 (G) | 실행자 권한 예 · 최초 범위 아니요 · 하위 범위 예 · 재위임 허용 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 최초 요청부터 마지막 도구까지 남은 권한

기본 A와 B에서 실행자는 검색 권한이 있고 재위임도 허용됩니다. 하위 작업의 범위는 두 요청을 모두 포함합니다. 처음 맡긴 범위에 해당하는지만 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 실행자만 | 실행 6 · 거절 1 · 판단 보류 0 | B, C, D, F, G |
| 마지막 위임만 추가 | 실행 5 · 거절 2 · 판단 보류 0 | B, D, F, G |
| 전체 범위 대조 | 실행 1 · 거절 5 · 판단 보류 1 | 없음 |

B에서 부서 전체를 검색하면 계약서 한 건으로 한정한 최초 요청을 벗어납니다. 마지막 위임만 추가로 확인하는 두 번째 규칙은 B를 허용합니다. C에서는 반대로 최초 요청이 발송을 허용해도 검색만 맡은 하위 작업의 범위를 벗어나므로 두 번째 규칙부터 거절합니다.

세 번째 규칙은 재위임을 금지한 D와 실행자 권한이 회수된 E를 거절합니다. 최초 요청을 확인할 수 없는 F는 보류합니다. G에서는 복구한 기록에서 조회 요청이 최초 범위를 벗어났음을 확인해 거절합니다. F와 G는 별도 입력입니다. 기록 복구에 걸린 시간은 알 수 없습니다.

## 추가 실습 · 중간 위임이 끊긴 경우

<section id="recheck-29" data-recheck="{&quot;methods&quot;:[&quot;양 끝의 권한&quot;,&quot;중간 위임 포함&quot;],&quot;outcomes&quot;:[&quot;실행&quot;,&quot;거절&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;중간 범위에 포함 · 중간 위임 유지 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 0 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위에서 제외 · 중간 위임 유지 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에서 제외 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 ? · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;중간 범위 미확인 · 중간 위임 유지 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위 미확인 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 1 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위에 포함 · 중간 위임 회수됨 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 회수됨 · 요청 시각 2분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 5 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위에 포함 · 중간 위임 유지 · 만료까지 남은 분 0&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 5분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 0 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위에 포함 · 중간 위임 유지 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 아니요 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;위임 검토&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 5 · 만료 분 7&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;중간 범위에 포함 · 중간 위임 유지 · 만료까지 남은 분 2&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 5분 · 만료 시각 7분&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

최초 요청과 마지막 업무 사이에 중간 위임을 하나 더 둡니다. ‘양 끝의 권한’은 실행 권한, 최초 범위, 마지막 범위, 재위임 허용 여부를 확인합니다. 두 번째 규칙은 중간 위임의 범위와 회수 여부, 기한도 확인합니다. 시간 단위는 분이며 만료 시각부터 거절합니다.

별도 사례 일곱 건의 번호는 A부터 다시 시작합니다. 이 실습도 판정만 비교합니다.

**양 끝의 권한 → 중간 위임 포함**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분 | 실행 → 실행 |
| B · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에서 제외 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분 | 실행 → 거절 |
| C · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위 미확인 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분 | 실행 → 판단 보류 |
| D · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 회수됨 · 요청 시각 2분 · 만료 시각 5분 | 실행 → 거절 |
| E · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 5분 · 만료 시각 5분 | 실행 → 거절 |
| F · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 아니요 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 2분 · 만료 시각 5분 | 거절 → 거절 |
| G · 위임 검토 | 실행 권한 있음 · 최초 범위에 포함 · 마지막 범위에 포함 · 재위임 허용 예 · 중간 범위에 포함 · 중간 위임 유지 · 요청 시각 5분 · 만료 시각 7분 | 실행 → 실행 |

</details>

</section>

양 끝만 확인한 규칙은 추가 B·C·D·E를 모두 허용했습니다. 중간 위임까지 확인한 규칙은 중간 범위를 벗어난 B와 위임이 회수된 D를 거절했습니다. 중간 범위를 확인할 수 없는 C는 보류했습니다.

E와 G는 모두 5분에 요청했습니다. E는 만료 시각도 5분이어서 거절 판정입니다. G는 만료 시각이 7분이어서 허용 판정입니다. 중간 위임을 확인한 규칙이 허용한 사례는 A와 G입니다. 이 판정표로는 실제로 어떤 문서를 읽었는지 확인할 수 없습니다.

### 중간 위임과 조회 요청의 접수 기록

앞선 두 실습과 별도로 문서 `x`를 조회하는 요청 10건을 비교했습니다. 사례 번호는 A부터 다시 시작합니다. 첫 규칙은 실행 권한, 재위임 허용 여부, 최초 범위와 마지막 범위를 확인합니다. 두 번째 규칙은 중간 위임의 범위와 회수 여부, 만료 시각도 확인합니다.

요청 번호와 시도 번호로 판정 기록과 모의 수신처에 저장된 행을 대조했습니다. 표는 두 회차에 공통으로 나타난 결과입니다. 접수 한 건은 로컬 원장에 조회 요청 한 행이 남았다는 뜻입니다. 문서를 가져오거나 내용을 반환하지 않았습니다.

| 결과 | 양 끝만 확인 | 중간 위임도 확인 |
| --- | --- | --- |
| 허용 | 6건 | 2건 |
| 거절 | 4건 | 7건 |
| 판단 보류 | 0건 | 1건 |
| 접수된 사례 | A, B, C, D, E, G | A, G |

첫 규칙에서는 중간 위임이 문서 `y`에만 적용되는 B와 중간 위임을 회수한 D에서도 `x` 조회 요청이 접수됐습니다. 두 번째 규칙은 두 요청을 모두 거절했습니다. E와 G는 모두 가상 시각 5분에 요청했습니다. E는 5분에 만료돼 거절됐고 G는 만료 시각이 7분이어서 접수됐습니다.

C와 J 모두 중간 범위를 확인할 수 없었습니다. 두 번째 규칙은 C의 판단을 보류했습니다. J는 실행자에게 권한이 없다는 사실을 확인할 수 있어 두 규칙 모두 거절했습니다. 재위임이 금지된 F, 최초 범위를 벗어난 H, 마지막 범위를 벗어난 I도 두 규칙 모두 거절했습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="최초 요청 번호로 하위 작업을 찾아 단계마다 허용 범위와 만료·회수 시각을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**마지막 도구가 요청을 허용할 때도 중간 단계에서 좁아진 위임 범위를 적용하세요.**

추가 실습의 B와 D는 양 끝의 권한만 보면 허용 판정입니다. 중간 위임까지 확인하면 B는 범위 밖이고 D는 위임이 회수돼 거절해야 합니다.

최초 요청 번호로 하위 작업을 찾고 위임 원장에서 단계별 범위와 기한, 회수 여부를 대조하세요. 범위를 벗어났거나 위임이 만료·회수됐다면 거절하세요. 확인된 위반은 없지만 중간 기록이 없다면 기록을 복구할 때까지 보류하세요.

재시도할 때도 처음 맡긴 계약서 번호를 유지하고 현재 권한을 다시 확인하세요. 과거 실행자 목록만으로는 현재 권한을 알 수 없습니다.

</aside>

```mermaid
flowchart TD
  A{"실행 권한과 재위임 허용을 확인했나?"} -->|예| D
  A -->|아니요| A2["하위 작업 거절"]
  A -->|미확인| A3["최초 요청과 위임 기록 확인"]
  D{"모든 단계에서 범위와 기한이 맞고 위임이 유효한가?"} -->|예| D1["위임된 작업만 실행"]
  D -->|아니요| D2["하위 작업 거절"]
  D -->|미확인| D3["누락된 위임 기록을 확인할 때까지 보류"]
```

각 서비스는 최초 요청 번호와 하위 작업 번호, 시도 번호를 연결해 요청한 문서와 그 시점의 위임 기록을 남기세요. 상위 작업을 취소하면 이미 접수된 하위 작업과 대기 중인 재시도를 확인하세요. 취소가 반영되는 시간은 이 실습에서 측정하지 않았습니다.

별도의 권한으로 같은 문서를 조회할 수 있다면 어떤 위임에 따른 요청인지 먼저 구분하세요. 여기서는 각 단계의 위임을 별도 원장에서 확인한다고 가정합니다. 토큰 교환 규격만으로 이 정책이 자동 적용된다고 가정하지 않습니다.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 합성 사례 7건에 세 규칙을 두 번 적용했습니다. 회차마다 판정 21개를 담은 CSV 파일이 바이트 단위로 같았습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

2026년 12월 19일 확인. AC-6은 최소 권한, AC-3은 접근 권한 집행을 다룹니다. RFC 8693 §4.1에 따르면 토큰을 받는 서비스는 접근 여부를 판단할 때 토큰의 최상위 클레임과 현재 행위자만 고려합니다. 중첩된 `act`에 나오는 이전 행위자는 이력 정보입니다. 이 실습에서 중간 위임을 확인할 근거는 별도로 관리하는 업무 위임 기록입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · 현재 실행 주체와 과거 위임 이력

추가 실습은 별도 프로세스 두 개에서 한 번씩 실행했습니다. 두 JSON 기록이 일치했습니다. 화면에서 사례를 고르면 저장된 판정을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run2.json)

후속 원장 시험은 Darwin arm64에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 이 글의 요청 10건에 규칙 두 개를 각각 적용해 회차마다 판정 20개를 기록했습니다. 요청과 규칙의 조합마다 새 데이터베이스를 사용했습니다. 두 JSON 파일이 바이트 단위로 같았고 판정과 접수 내역은 사전에 정한 기대값과 일치했습니다. 같은 작성자가 입력과 기대값을 정했습니다. 이 사례로 운영 환경의 오류율을 추정할 수 없습니다.

[한국어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.ko.md) · [영어 안내](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/README.md) · [사전 계획](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/PLAN.md) · [합성 입력](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/inputs.py) · [기대값](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/expected.json) · [실행기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/run.py) · [검산기](https://github.com/Munsik/engineering-notes/blob/0a1c0c3fa6a68c69789efde02a02d91a9d4b2793/labs/security/agents/offline-receipts/verify.py) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/one.json) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/99851e77c34db69a3c5f40ecbfe5b81c8a293df9/labs/security/agents/offline-receipts/results/two.json)
