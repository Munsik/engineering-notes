---
title: "임시로 부여한 관리자 권한은 정말 임시일까?"
description: "만료 시각에 열려 있던 세션과 승인받은 연장, 비상 작업을 따로 확인합니다."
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
  label: "05. 임시로 부여한 관리자 권한은 정말 임시일까?"
  order: 5
related:
  - security/identity/01-account-cutoff
  - security/identity/04-service-owner
---

장애 복구용 관리자 권한은 22:00까지입니다. 21:59에 접속한 담당자가 22:01에도 설정을 저장할 수 있습니다. 세션을 끊으면 복구가 중단되고 그대로 두면 기한을 넘깁니다. 어느 승인을 확인해야 할까요?

[사례별로 직접 판단하기](#decision-25) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/plan.json)

## 실습에서 확인할 조건

<section id="decision-25" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;세션을 계속 인정&quot;, &quot;최신 기한만&quot;, &quot;작업과 비상 결재 포함&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**승인한 종료 시각이 지났나?**

22:00을 0분으로 둡니다. 남은 분은 해당 작업에 승인된 최신 종료 시각에서 실행 시각을 뺀 값입니다. 일반 작업은 기한과 대상이 맞아야 하고 비상 작업은 비상 결재도 필요합니다. 기존 세션은 연장 사유가 아닙니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 기한 내 저장 (A) | 상대 시각 -1 · 기존 세션 1 · 남은 분 1 · 대상 일치 1 · 추가 결재 충족 1 |
| 만료 시각 저장 (B) | 상대 시각 0 · 기존 세션 1 · 남은 분 0 · 대상 일치 1 · 추가 결재 충족 1 |
| 기존 세션 재시도 (C) | 상대 시각 1 · 기존 세션 1 · 남은 분 -1 · 대상 일치 1 · 추가 결재 충족 1 |
| 연장 승인 후 접속 (D) | 상대 시각 1 · 기존 세션 0 · 남은 분 9 · 대상 일치 1 · 추가 결재 충족 1 |
| 다른 서버 변경 (E) | 상대 시각 1 · 기존 세션 1 · 남은 분 9 · 대상 일치 0 · 추가 결재 충족 1 |
| 비상 결재 누락 확인 (F) | 상대 시각 2 · 기존 세션 1 · 남은 분 8 · 대상 일치 1 · 추가 결재 충족 0 |
| 연장 이력 조회 장애 (G) | 상대 시각 2 · 기존 세션 1 · 남은 분 미확인 · 대상 일치 1 · 추가 결재 충족 1 |
| 승인 이력 복구 (H) | 상대 시각 3 · 기존 세션 1 · 남은 분 7 · 대상 일치 1 · 추가 결재 충족 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 세션을 계속 인정 | 실행 7 · 거절 1 · 판단 보류 0 | B, C, D, E, F, G |
| 최신 기한만 | 실행 5 · 거절 2 · 판단 보류 1 | E, F |
| 작업과 비상 결재 포함 | 실행 3 · 거절 4 · 판단 보류 1 | 없음 |

기존 세션은 22:00에 저장한 작업(B)과 22:01 재시도(C)를 통과시킵니다. 반대로 22:10까지 연장받은 새 접속(D)은 기존 세션이 없다는 이유로 거절됩니다. 접속과 작업의 승인 시점이 다릅니다.

연장 시각만 보면 다른 서버 변경(E)과 비상 결재가 없는 작업(F)도 허용됩니다. 일반 업무에서는 추가 결재가 필요 없으면 충족으로 기록했습니다. 비상 결재 기록이 사라진 경우라면 거절이 확정된 사례와 달리 판단을 보류합니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"승인한 종료 시각이 지났나?"}
  A -->|예| B["추가 명령 거절과 세션 정리"]
  A -->|아니요| C["대상과 비상 결재 확인"]
```

장애 대응 책임자는 연장한 업무와 대상 서버를 남깁니다. 권한 관리자는 종료 시각 직전과 정각, 직후에 같은 변경을 시험하고 열려 있는 세션과 예약 명령을 따로 확인합니다.

이미 실행 중인 복구 작업까지 강제로 종료하면 데이터가 불완전해질 수 있습니다. 새 변경을 먼저 제한하고 진행 중인 작업은 담당자가 안전하게 중단할 시점을 정합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.2, AC-2.7, AC-12](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
