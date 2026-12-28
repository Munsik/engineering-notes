---
title: "퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?"
description: "퇴직 일정과 무관하게 인수인계 범위를 벗어난 자료와 수신처를 확인합니다."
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
  label: "05. 퇴직 예정자의 정보 반출은 어떻게 조사해야 할까?"
  order: 5
related:
  - security/data-loss/02-small-exports
  - security/data-loss/04-receipt-evidence
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

업무 인수인계를 앞둔 직원이 자료 300건을 전달했습니다. 다른 팀원은 같은 문서를 개인 주소로 한 건 보냈습니다. 두 사람의 퇴직 일정을 가리고 봐도 조사 순서가 같을까요?

[사례별로 직접 판단하기](#decision-27) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-27" data-reasons="{&quot;A&quot;:&quot;자료와 수신처 모두 승인받았습니다. 퇴직 예정이라는 사실만으로 조사하지 않습니다.&quot;,&quot;B&quot;:&quot;한 건이라도 개인 주소는 승인 범위 밖입니다.&quot;,&quot;C&quot;:&quot;퇴직 일정과 무관하게 수신처가 승인 범위 밖입니다.&quot;,&quot;D&quot;:&quot;300건 모두 승인된 내부 이관입니다.&quot;,&quot;E&quot;:&quot;수신처는 맞지만 승인하지 않은 업무 자료가 포함됐습니다.&quot;,&quot;F&quot;:&quot;인수 목록을 복구해 자료 범위를 확인하세요.&quot;,&quot;G&quot;:&quot;복원한 목록에서 자료와 수신처를 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;퇴직 예정만&quot;, &quot;100건 이상&quot;, &quot;인수인계 승인 대조&quot;]" data-outcomes="[&quot;조사&quot;, &quot;범위 내&quot;, &quot;판단 보류&quot;]" data-start="0">

**인수 목록과 지정 수신처가 모두 맞나?**

검토 대상은 전달이 확인된 업무 자료입니다. 승인한 자료 또는 수신처를 벗어나면 조사합니다. 퇴직 예정 여부는 편향을 확인하기 위한 가상 비교값입니다. 개인의 의도, 징계나 법률 판단은 다루지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 인수인계 (A) | 퇴직 예정 예 · 자료 승인 예 · 수신처 승인 예 · 건수 300 |
| 개인 주소 전송 (B) | 퇴직 예정 아니요 · 자료 승인 예 · 수신처 승인 아니요 · 건수 1 |
| 같은 전송 조건 (C) | 퇴직 예정 예 · 자료 승인 예 · 수신처 승인 아니요 · 건수 1 |
| 부서 내 이관 (D) | 퇴직 예정 아니요 · 자료 승인 예 · 수신처 승인 예 · 건수 300 |
| 다른 업무 자료 (E) | 퇴직 예정 예 · 자료 승인 아니요 · 수신처 승인 예 · 건수 2 |
| 인수 목록 누락 (F) | 퇴직 예정 예 · 자료 승인 미확인 · 수신처 승인 예 · 건수 10 |
| 목록 복원 후 재검토 (G) | 퇴직 예정 예 · 자료 승인 예 · 수신처 승인 예 · 건수 10 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 퇴직 일정을 가리고 비교한 두 전송

전송 일곱 건 중 개인 주소로 보낸 두 건은 퇴직 예정 여부만 다릅니다. 같은 업무 기록에 같은 조사 기준을 적용했는지 확인할 수 있습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 퇴직 예정만 | 조사 5 · 범위 내 2 · 판단 보류 0 | A, B, F, G |
| 100건 이상 | 조사 2 · 범위 내 5 · 판단 보류 0 | A, B, C, D, E, F |
| 인수인계 승인 대조 | 조사 3 · 범위 내 3 · 판단 보류 1 | 없음 |

개인 주소로 보낸 두 건(B와 C)은 퇴직 예정 여부만 다릅니다. 일정만 보는 기준은 한 건만 골랐습니다. 반대로 승인된 인수인계(A)와 부서 이관(D)은 건수가 많아도 이번 조사 기준에는 들지 않습니다.

다른 업무 자료(E)는 수신자가 맞아도 조사 대상입니다. 인수 목록 누락(F)은 원래 승인 자료와 비교할 수 없으므로 판단을 보류합니다. 목록이 복원된 경우(G)에는 승인 범위에 들어옵니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="인수 목록의 자료 번호와 수신처를 실제 전송 기록과 대조하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**퇴직 예정자만 조사하면 같은 자료를 개인 주소로 보낸 재직자를 놓칠 수 있습니다.**

실습에서 개인 주소로 보낸 두 건 중 한 건이 조사 대상에서 빠졌습니다. 반대로 대량 이관 중에는 승인된 업무도 있었습니다.

사건 담당자는 전송 기록의 자료 번호와 수신처를 인수인계 승인 목록과 대조하세요. 승인 범위 안의 인수인계라면 물량만으로 조사를 확대하지 말고, 퇴직에 따른 권한 회수는 예정대로 진행하세요.

승인 목록에 없는 한 건이 섞였다면 그 자료와 목적지부터 따로 조사하세요. 나머지 인수인계 전체를 같은 위반으로 셀 근거는 없습니다.

</aside>

```mermaid
flowchart TD
  A{"자료와 수신처가 모두 인수 승인 범위에 있나?"} -->|예| A1["승인 근거 보존"]
  A -->|아니요| A2["범위를 벗어난 전송 조사"]
  A -->|미확인| A3["인수 목록과 수신 기록 복구"]
```

사건 담당자는 자료 번호와 업무상 필요한 수신 정보부터 확인합니다. 조사 사유와 열람 권한을 기록하고, 추가 전달을 제한한 경우 승인된 인수 경로를 복구합니다.

퇴직 절차에서 정해진 권한 회수는 일정대로 진행합니다. 개별 자료의 반출 조사는 별도로 판단합니다. 이 비교는 동일 조건에서 결과가 바뀌는지를 볼 뿐 실제 차별 발생률을 측정하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/27-handover/run2/observations.csv)

2026년 12월 19일 확인. AC-21은 공유 권한을, PS-4와 IR-4는 각각 퇴직 절차와 사고 대응을 다룹니다. 이관 목록과 목적지가 모두 승인된 경우에만 정상 인계로 보는 것은 이 조직의 예시 정책입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-21, PS-4, IR-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
