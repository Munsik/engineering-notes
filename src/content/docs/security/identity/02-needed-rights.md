---
title: "최소 권한은 어떻게 검증할 수 있을까?"
description: "최근 사용 이력과 필수 업무 시험을 비교해 회수할 권한을 결정합니다."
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
  label: "02. 최소 권한은 어떻게 검증할 수 있을까?"
  order: 2
related:
  - security/identity/01-account-cutoff
  - security/agents/01-agent-scope
tags: [access, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

분기마다 한 번 쓰는 결산 권한은 한 달 동안 사용 기록이 없습니다. 예전 부서의 자료 조회 권한은 자동 보고서 때문에 매일 쓰입니다. 어느 권한부터 회수하시겠습니까?

[사례별로 직접 판단하기](#decision-15) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-15" data-reasons="{&quot;A&quot;:&quot;권한을 빼면 승인된 분기 결산이 실패합니다.&quot;,&quot;B&quot;:&quot;최근에도 썼지만 현재 업무에는 승인되지 않았습니다.&quot;,&quot;C&quot;:&quot;다른 역할로도 업무를 마칠 수 있습니다.&quot;,&quot;D&quot;:&quot;비상 복구 훈련에서 필요성을 확인했습니다.&quot;,&quot;E&quot;:&quot;권한을 뺀 시험 결과를 복구하세요.&quot;,&quot;F&quot;:&quot;권한을 빼고도 재시험에 성공했습니다.&quot;,&quot;G&quot;:&quot;권한을 제거하면 승인된 결제가 실패합니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;최근 사용&quot;, &quot;필수 업무 시험&quot;, &quot;비상 훈련 포함&quot;]" data-outcomes="[&quot;유지&quot;, &quot;회수 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**권한을 빼면 승인된 필수 업무가 실패하나?**

최근에 사용하지 않은 권한도 분기 결산에 필요할 수 있습니다. 업무 책임자가 승인했고, 권한을 빼면 필수 업무가 실패하거나 훈련에서 비상 복구에 필요하다고 확인한 경우에 유지합니다. 시험하지 않은 경우는 실패로 세지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 분기 결산 (A) | 최근 사용 아니요 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 예 · 훈련에서 필요성 확인 아니요 |
| 이전 부서 보고서 (B) | 최근 사용 예 · 현재 업무에 필요하다고 승인 아니요 · 제거 시 실패 아니요 · 훈련에서 필요성 확인 아니요 |
| 중복 역할로 조회 (C) | 최근 사용 예 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 아니요 · 훈련에서 필요성 확인 아니요 |
| 비상 복구 (D) | 최근 사용 아니요 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 아니요 · 훈련에서 필요성 확인 예 |
| 시험 결과 누락 (E) | 최근 사용 아니요 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 미확인 · 훈련에서 필요성 확인 아니요 |
| 재시험 성공 (F) | 최근 사용 아니요 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 아니요 · 훈련에서 필요성 확인 아니요 |
| 일상 결제 (G) | 최근 사용 예 · 현재 업무에 필요하다고 승인 예 · 제거 시 실패 예 · 훈련에서 필요성 확인 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 권한을 하나씩 뺐을 때 중단되는 업무

권한 일곱 개를 검토했습니다. 최근에 쓰지 않은 권한 중에는 비상 훈련에서만 필요성을 확인한 경우도 있습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 사용 | 유지 3 · 회수 검토 4 · 판단 보류 0 | A, B, C, D, E |
| 필수 업무 시험 | 유지 2 · 회수 검토 4 · 판단 보류 1 | D |
| 비상 훈련 포함 | 유지 3 · 회수 검토 3 · 판단 보류 1 | 없음 |

분기 결산(A)은 최근 사용하지 않았지만 제거 시험에서 실패했습니다. 이전 부서 보고서(B)는 매일 쓰더라도 지금 맡은 일에 포함되지 않습니다. 최근 사용만 보면 남길 권한과 검토할 권한이 바뀝니다.

중복 역할(C)은 하나를 제거해도 조회가 됩니다. 두 역할을 한꺼번에 지워도 된다는 뜻은 아닙니다. 비상 복구(D)는 정기 시험만 보면 빠집니다. 시험 결과가 없는 권한(E)은 재시험(F)까지 판단을 미룹니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="시험 계정에서 권한 하나만 뺀 뒤 결산과 비상 복구를 포함한 필수 업무를 다시 실행하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**사용 빈도로 회수 대상을 정하지 마세요. 현재 업무 목록을 먼저 확인해 분기 결산에 필요한 권한은 남기고, 매일 쓰더라도 인계가 끝난 업무의 권한은 회수하세요.**

분기 결산 권한을 빼자 시험에 실패했습니다. 매일 열던 보고서는 이전 부서의 업무였습니다.

부서 책임자와 필수 업무 목록을 만들고 시험 계정에서 권한 하나만 빼 보세요. 승인된 업무가 실패하면 그 권한만 복원해 원인을 확인하고, 인수인계가 끝난 업무의 권한은 회수하세요.

분기 결산 권한은 다음 결산일을 검토 기한에 넣으세요. 한 달치 로그에 없는 업무를 회수 시험에서도 빼면 중단 위험을 확인할 수 없습니다.

</aside>

```mermaid
flowchart TD
  A{"업무 책임자가 권한을 승인했나?"} -->|예| D
  A -->|아니요| A2["회수 검토"]
  A -->|미확인| A3["승인 기록 확인"]
  D{"권한 없이 필수 업무가 실패하거나 훈련에서 필요성이 확인됐나?"} -->|예| D1["필요한 범위만 유지"]
  D -->|아니요| D2["회수 검토"]
  D -->|미확인| D3["업무 시험과 훈련 기록 확인"]
```

권한 담당자는 시험 계정에서 권한을 하나씩 빼고 정상 업무와 금지 동작을 모두 실행합니다. 변경 전 역할을 기록하고 필수 업무가 중단되면 승인된 범위로 복원한 뒤 다시 시험합니다.

제거 후 실패했다는 사실만으로 그 권한이 꼭 필요하다고 단정할 수 없습니다. 다른 의존 서비스가 정상인지 확인하고 같은 입력으로 권한만 되돌려 비교합니다. 표에는 시험 결과를 입력했습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run2/observations.csv)

2026년 12월 19일 확인. AC-6.7은 부여한 권한이 여전히 필요한지 검토하도록 합니다. 드물게 쓰는 권한을 빼고 업무와 복구 훈련을 반복하는 방식은 이 실습에서 선택한 검토 방법입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-6.7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
