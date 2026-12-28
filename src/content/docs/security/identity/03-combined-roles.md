---
title: "권한이 각각 적절해도 합쳐지면 문제가 될까?"
description: "서로 다른 계정에 나뉜 기안과 승인 권한을 실제 사용자 기준으로 합쳐 봅니다."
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
  label: "03. 권한이 각각 적절해도 합쳐지면 문제가 될까?"
  order: 3
related:
  - security/identity/02-needed-rights
  - security/identity/01-account-cutoff
tags: [access, protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

구매팀 직원이 구매 요청을 올립니다. 결재자가 휴가를 가면서 이 직원은 결재자를 대신해 승인할 수 있는 계정도 맡았습니다. 이를 대결 계정이라고 합니다. 계정 두 개에 역할을 하나씩만 부여했다면 직무 분리 검사를 통과할까요?

[사례별로 직접 판단하기](#decision-23) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-23" data-reasons="{&quot;A&quot;:&quot;한 사람에게 같은 대상의 기안과 승인 권한이 동시에 있습니다.&quot;,&quot;B&quot;:&quot;계정은 달라도 두 권한을 같은 사람이 동시에 쓸 수 있습니다.&quot;,&quot;C&quot;:&quot;서로 다른 사람이 두 역할을 맡고 있습니다.&quot;,&quot;D&quot;:&quot;두 역할로 처리할 수 있는 사업장이 다릅니다.&quot;,&quot;E&quot;:&quot;역할을 사용할 수 있는 기간이 겹치지 않습니다.&quot;,&quot;F&quot;:&quot;계정 소유자를 확인해 동일인인지 대조하세요.&quot;,&quot;G&quot;:&quot;두 계정이 같은 사람에게 연결됐고 대상과 기간이 겹칩니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;계정 번호만&quot;, &quot;사람 기준&quot;, &quot;사람과 대상 및 기간&quot;]" data-outcomes="[&quot;충돌&quot;, &quot;충돌 없음&quot;, &quot;판단 보류&quot;]" data-start="1">

**한 사람이 두 권한을 동시에 행사할 수 있나?**

한 행은 두 역할의 조합입니다. 같은 사람이 같은 구매 범위에서 동시에 기안과 승인을 할 수 있으면 충돌입니다. 기안권과 승인권이 각각 있다고 가정합니다. 실제로 자기 요청을 승인했는지는 별도 거래 기록이 필요합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 한 계정의 두 역할 (A) | 같은 계정 예 · 같은 사람 예 · 대상 겹침 예 · 기간 겹침 예 |
| 대결 계정 (B) | 같은 계정 아니요 · 같은 사람 예 · 대상 겹침 예 · 기간 겹침 예 |
| 서로 다른 담당자 (C) | 같은 계정 아니요 · 같은 사람 아니요 · 대상 겹침 예 · 기간 겹침 예 |
| 다른 사업장 (D) | 같은 계정 아니요 · 같은 사람 예 · 대상 겹침 아니요 · 기간 겹침 예 |
| 인사 이동 뒤 정리 (E) | 같은 계정 아니요 · 같은 사람 예 · 대상 겹침 예 · 기간 겹침 아니요 |
| 계정 연결 누락 (F) | 같은 계정 아니요 · 같은 사람 미확인 · 대상 겹침 예 · 기간 겹침 예 |
| 연결 복구 후 재검토 (G) | 같은 계정 아니요 · 같은 사람 예 · 대상 겹침 예 · 기간 겹침 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 두 계정으로 같은 구매 건을 결재할 수 있는 경우

일곱 가지 권한 조합을 비교했습니다. 여기서 충돌은 같은 사람이 같은 구매 건을 기안하고 승인할 수 있다는 뜻입니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 계정 번호만 | 충돌 1 · 충돌 없음 6 · 판단 보류 0 | B, F, G |
| 사람 기준 | 충돌 5 · 충돌 없음 1 · 판단 보류 1 | D, E |
| 사람과 대상 및 기간 | 충돌 3 · 충돌 없음 3 · 판단 보류 1 | 없음 |

한 계정의 두 역할(A)은 계정 번호만으로도 찾습니다. 대결 계정(B)은 같은 직원이 기안 계정과 대결 계정을 따로 쓰므로 빠집니다. 결재 화면에서 두 계정이 다른 이름으로 보여도 승인 주체는 같을 수 있습니다.

사람 기준으로 합치면 다른 사업장(D)과 인사 이동 뒤 기간이 겹치지 않는 경우(E)도 표시됩니다. 이번 규칙이 금지한 조합은 같은 구매 건에 동시에 행사할 수 있는 권한입니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="기안자와 대리 결재자의 직원 번호를 대조하고 권한의 적용 기간과 사업장이 겹치는지 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**두 계정으로 결재했어도 실제 사용자가 두 명인지 별도로 확인하세요.**

실습에서는 한 사람이 두 계정에 나눠 가진 권한을 계정별 검사에서 찾지 못했습니다.

구매 담당자는 위임 기간과 대상 업무가 겹치면 다른 승인자에게 배정하세요. 실제로 본인이 결재했는지는 해당 요청의 결재 이력을 확인한 뒤 판단하세요.

대결 기간이 끝나기 전에 접수한 건은 실제 승인 시각도 확인하세요. 현재 역할 목록만으로는 당시 두 계정을 누가 썼는지 복원하기 어렵습니다.

</aside>

```mermaid
flowchart TD
  A{"기안과 승인을 같은 사람이 할 수 있나?"} -->|예| D
  A -->|아니요| A2["이 조합에서는 충돌 없음"]
  A -->|미확인| A3["계정 소유자와 대리 결재 이력 확인"]
  D{"구매 대상과 권한 기간이 모두 겹치나?"} -->|예| D1["충돌 해소 후 실제 승인 이력 조사"]
  D -->|아니요| D2["이 조합에서는 충돌 없음"]
  D -->|미확인| D3["구매 범위와 기간 확인"]
```

구매 책임자는 대결 기간 중 두 권한이 겹치는 요청을 다른 승인자에게 배정합니다. 계정 관리자는 대결 종료 후 위임을 회수하고 기존 결재함에서도 승인이 거절되는지 확인합니다.

직무 조합 자체를 금지한 조직에서는 사업장이 달라도 충돌입니다. 계정 연결이 불명확하면 사람을 단정하지 말고 인사 기준 번호와 위임 이력을 먼저 대조합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/23-combined-roles/run2/observations.csv)

2026년 12월 19일 확인. AC-5는 분리할 직무를 정하게 하고 AC-6은 권한을 필요한 범위로 제한합니다. 이 실습에서는 같은 사람이 같은 구매 건을 발의하고 승인할 수 있는 기간을 찾습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-5, AC-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
