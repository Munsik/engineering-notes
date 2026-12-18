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
---

분기마다 한 번 쓰는 결산 권한은 한 달 동안 사용 기록이 없습니다. 예전 부서의 자료 조회 권한은 자동 보고서 때문에 매일 쓰입니다. 어느 권한부터 회수하시겠습니까?

[사례별로 직접 판단하기](#decision-15) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/plan.json)

## 실습에서 확인할 조건

<section id="decision-15" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;최근 사용&quot;, &quot;필수 업무 시험&quot;, &quot;비상 훈련 포함&quot;]" data-outcomes="[&quot;유지&quot;, &quot;회수 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**권한을 빼면 승인된 필수 업무가 실패하나?**

한 행은 현재 부여한 권한 하나입니다. 업무 책임자가 승인했고 권한을 뺐을 때 필수 업무 시험이 실패하는 경우에 유지합니다. 비상 전용은 별도의 훈련으로 필요성을 확인합니다. 미실시는 실패로 세지 않습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 분기 결산 (A) | 최근 사용 0 · 현 업무 승인 1 · 제거 시 실패 1 · 비상 훈련 필요 확인 0 |
| 이전 부서 보고서 (B) | 최근 사용 1 · 현 업무 승인 0 · 제거 시 실패 0 · 비상 훈련 필요 확인 0 |
| 중복 역할로 조회 (C) | 최근 사용 1 · 현 업무 승인 1 · 제거 시 실패 0 · 비상 훈련 필요 확인 0 |
| 비상 복구 (D) | 최근 사용 0 · 현 업무 승인 1 · 제거 시 실패 0 · 비상 훈련 필요 확인 1 |
| 시험 결과 누락 (E) | 최근 사용 0 · 현 업무 승인 1 · 제거 시 실패 미확인 · 비상 훈련 필요 확인 0 |
| 재시험 성공 (F) | 최근 사용 0 · 현 업무 승인 1 · 제거 시 실패 0 · 비상 훈련 필요 확인 0 |
| 일상 결제 (G) | 최근 사용 1 · 현 업무 승인 1 · 제거 시 실패 1 · 비상 훈련 필요 확인 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 사용 | 유지 3 · 회수 검토 4 · 판단 보류 0 | A, B, C, D, E |
| 필수 업무 시험 | 유지 2 · 회수 검토 4 · 판단 보류 1 | D |
| 비상 훈련 포함 | 유지 3 · 회수 검토 3 · 판단 보류 1 | 없음 |

분기 결산(A)은 최근 사용하지 않았지만 제거 시험에서 실패했습니다. 이전 부서 보고서(B)는 매일 쓰더라도 지금 맡은 일에 포함되지 않습니다. 최근 사용만 보면 남길 권한과 검토할 권한이 바뀝니다.

중복 역할(C)은 하나를 제거해도 조회가 됩니다. 두 역할을 한꺼번에 지워도 된다는 뜻은 아닙니다. 비상 복구(D)는 정기 시험만 보면 빠집니다. 시험 결과가 없는 권한(E)은 재시험(F)까지 판단을 미룹니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"권한을 빼면 승인된 필수 업무가 실패하나?"}
  A -->|예| B["필요한 범위만 유지"]
  A -->|아니요| C["비상 훈련과 대체 역할 대조"]
```

권한 담당자는 시험 계정에서 권한을 하나씩 빼고 정상 업무와 금지 동작을 모두 실행합니다. 변경 전 역할을 기록하고 필수 업무가 중단되면 승인된 범위로 복원한 뒤 다시 시험합니다.

제거 후 실패했다는 사실만으로 그 권한이 꼭 필요하다고 단정할 수 없습니다. 다른 의존 서비스가 정상인지 확인하고 같은 입력으로 권한만 되돌려 비교합니다. 표에는 시험 결과를 입력했습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/15-needed-rights/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-6.7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
