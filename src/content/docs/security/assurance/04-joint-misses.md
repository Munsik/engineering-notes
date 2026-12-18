---
title: "보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?"
description: "겹치는 경보와 두 번째 시스템만 찾은 사건, 둘 다 놓친 사건을 구분합니다."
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
  label: "04. 보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?"
  order: 4
related:
  - security-detection/05-alert-exceptions
  - security/assurance/03-denominator
---

한 시스템은 시험 사건 네 건을 잡았고 다른 시스템도 네 건을 잡았습니다. 관제팀은 두 경보가 모두 울릴 때만 출동하자고 합니다. 한쪽에만 기록이 남는 사건은 어떻게 될까요?

[사례별로 직접 판단하기](#decision-28) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json)

## 실습에서 확인할 조건

<section id="decision-28" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 시스템만&quot;, &quot;둘 중 하나&quot;, &quot;두 곳 모두&quot;]" data-outcomes="[&quot;경보&quot;, &quot;제외&quot;, &quot;판단 보류&quot;]" data-start="3">

**두 시스템이 같은 사건을 가리키나?**

독립된 시험 원장에서 위반으로 확인한 여섯 건과 정상 두 건을 사용합니다. 각 열은 사건 번호별 경보 유무입니다. 같은 시스템의 재시도는 하나로 접었습니다. 한쪽 기록이 없을 때는 다른 쪽만으로 결정할 수 있는지 확인합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 공통 탐지 (A) | 첫 경보 1 · 둘째 경보 1 · 공통 수집원 1 |
| 재시도 통합 (B) | 첫 경보 1 · 둘째 경보 1 · 공통 수집원 1 |
| 첫 시스템 전용 기록 (C) | 첫 경보 1 · 둘째 경보 0 · 공통 수집원 0 |
| 둘째 시스템 전용 기록 (D) | 첫 경보 0 · 둘째 경보 1 · 공통 수집원 0 |
| 공통 수집 중단 (E) | 첫 경보 0 · 둘째 경보 0 · 공통 수집원 1 |
| 복구 뒤에도 미탐 (F) | 첫 경보 0 · 둘째 경보 0 · 공통 수집원 0 |
| 정상 대량 조회 (G) | 첫 경보 1 · 둘째 경보 0 · 공통 수집원 0 |
| 승인된 변경 (H) | 첫 경보 0 · 둘째 경보 1 · 공통 수집원 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 첫 시스템만 | 경보 4 · 제외 4 · 판단 보류 0 | D, E, F, G |
| 둘 중 하나 | 경보 6 · 제외 2 · 판단 보류 0 | E, F, G, H |
| 두 곳 모두 | 경보 2 · 제외 6 · 판단 보류 0 | C, D, E, F |

각 시스템의 경보 네 건에는 위반 세 건과 정상 한 건이 섞여 있습니다. 첫 시스템에 둘째를 더하면 위반 여섯 건 중 탐지한 사건이 세 건에서 네 건으로 늘어납니다. 동시에 정상 경보도 한 건에서 두 건으로 늘어납니다.

두 곳 모두 울린 사건만 조사하면 오탐은 사라지지만 위반도 두 건만 남습니다. 공통 수집 중단(E)과 복구 뒤 미탐(F)은 어느 쪽에서도 경보가 없었습니다. 수집원 공유 여부만으로 두 미탐의 원인이 같다고 할 수 없습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"두 시스템이 같은 사건을 가리키나?"}
  A -->|예| B["원본은 남기고 조사 건 통합"]
  A -->|아니요| C["단독 탐지와 누락을 원장과 대조"]
```

관제 담당자는 원장에만 있는 사건부터 찾아 수집 누락, 룰 조건, 경보 전달을 따로 확인합니다. 복구 후 첫 시스템만 잡은 사건과 둘째만 잡은 사건도 다시 실행합니다.

비용이 큰 자동차단은 두 신호를 요구하더라도 단독 신호의 조사 경로를 남길 수 있습니다. 여덟 건은 결과를 알고 있는 비교용 입력으로, 두 시스템의 통계적 독립성을 보여 주지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
