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
tags: [access, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

장애 복구용 관리자 권한은 22시 정각에 만료됩니다. 21:59에 접속한 담당자가 22:01에도 설정을 저장할 수 있습니다. 세션을 끊으면 복구가 중단되고 그대로 두면 기한을 넘깁니다. 어느 승인을 확인해야 할까요?

[사례별로 직접 판단하기](#decision-25) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-25" data-reasons="{&quot;A&quot;:&quot;종료 1분 전이며 대상과 결재 조건이 맞습니다.&quot;,&quot;B&quot;:&quot;22시 정각부터 권한이 만료됩니다. 열려 있는 세션도 새 변경을 허용하지 않습니다.&quot;,&quot;C&quot;:&quot;기한이 1분 지났습니다. 재시도에는 새 승인이 필요합니다.&quot;,&quot;D&quot;:&quot;22시 10분까지 연장한 승인이 있어 9분 남았습니다.&quot;,&quot;E&quot;:&quot;연장된 승인은 다른 서버의 변경까지 허용하지 않습니다.&quot;,&quot;F&quot;:&quot;시간이 남아 있어도 필요한 비상 결재가 없습니다.&quot;,&quot;G&quot;:&quot;연장 이력을 복구해 새 종료 시각을 확인하세요.&quot;,&quot;H&quot;:&quot;복구한 기록에서 7분이 남았고 대상과 결재 조건도 맞습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;세션을 계속 인정&quot;, &quot;최신 기한만&quot;, &quot;작업과 비상 결재 포함&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**승인된 종료 시각에 도달했거나 그 시각이 지났나?**

연장이 없다면 21시 59분에는 변경할 수 있고 22시 정각부터는 새 변경을 거절합니다. 연장 승인도 새 종료 시각부터 만료됩니다. 대상 서버가 일치해야 하고 비상 작업에는 별도 결재가 필요합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 기한 내 저장 (A) | 실행 시각 21:59 · 기존 세션 있음 · 1분 남음 · 대상 일치 예 · 추가 결재 충족 예 |
| 만료 시각 저장 (B) | 실행 시각 22:00 · 기존 세션 있음 · 승인 기한 만료 · 대상 일치 예 · 추가 결재 충족 예 |
| 기존 세션 재시도 (C) | 실행 시각 22:01 · 기존 세션 있음 · 만료 후 1분 · 대상 일치 예 · 추가 결재 충족 예 |
| 연장 승인 후 접속 (D) | 실행 시각 22:01 · 기존 세션 없음 · 9분 남음 · 대상 일치 예 · 추가 결재 충족 예 |
| 다른 서버 변경 (E) | 실행 시각 22:01 · 기존 세션 있음 · 9분 남음 · 대상 일치 아니요 · 추가 결재 충족 예 |
| 비상 결재 누락 확인 (F) | 실행 시각 22:02 · 기존 세션 있음 · 8분 남음 · 대상 일치 예 · 추가 결재 충족 아니요 |
| 연장 이력 조회 장애 (G) | 실행 시각 22:02 · 기존 세션 있음 · 남은 분 미확인 · 대상 일치 예 · 추가 결재 충족 예 |
| 승인 이력 복구 (H) | 실행 시각 22:03 · 기존 세션 있음 · 7분 남음 · 대상 일치 예 · 추가 결재 충족 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 만료 시각의 저장과 연장 후 재접속

여덟 명령을 비교할 때 남은 시간은 연장 승인을 반영해 계산했습니다. 연장 기록을 열 수 없는 경우는 만료가 확인된 경우와 구분합니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 세션을 계속 인정 | 실행 7 · 거절 1 · 판단 보류 0 | B, C, D, E, F, G |
| 최신 기한만 | 실행 5 · 거절 2 · 판단 보류 1 | E, F |
| 작업과 비상 결재 포함 | 실행 3 · 거절 4 · 판단 보류 1 | 없음 |

기존 세션은 22:00에 저장한 작업(B)과 22:01 재시도(C)를 통과시킵니다. 반대로 22:10까지 연장받은 새 접속(D)은 기존 세션이 없다는 이유로 거절됩니다. 접속과 작업의 승인 시점이 다릅니다.

연장된 기한만 보면 다른 서버 변경(E)과 비상 결재가 없는 작업(F)도 허용됩니다. 일반 업무에서는 추가 결재가 필요 없으면 충족으로 기록했습니다. 비상 결재 기록이 사라진 경우라면 거절이 확정된 사례와 달리 판단을 보류합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="명령 시각과 대상 서버를 최신 승인서에 대조하고 비상 작업의 추가 결재도 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**22시 정각부터 새 변경은 거부하세요. 21시 59분에 접속했어도 승인 기한이 22시라면 새 명령에는 연장 승인이 필요합니다.**

실습에서 세션만 확인하면 22시 정각의 변경과 1분 뒤 재시도까지 허용됐습니다. 반대로 승인받은 연장은 반영되지 않았습니다.

변경 명령마다 대상 서버와 최신 승인 기한을 대조하고 비상 작업은 추가 결재까지 확인하세요. 연장을 확인할 수 없으면 새 명령을 보류하세요. 이미 진행 중인 복구는 담당자와 안전하게 중단하거나 인계할 시점을 정하세요.

21:59에 접속해 진행하던 복구를 이어 가는 일과 22:01에 새 변경을 제출하는 일을 인계서에서 구분하세요. 전자에 대한 중단 유예가 후자의 승인을 대신할 수 없습니다.

</aside>

```mermaid
flowchart TD
  A{"승인된 연장을 반영한 종료 시각 전인가?"} -->|예| D
  A -->|아니요| A2["정각부터 새 명령 거절"]
  A -->|미확인| A3["연장 이력 확인 전 새 작업 보류"]
  D{"대상 서버가 맞고 필요한 비상 결재도 받았나?"} -->|예| D1["해당 변경 실행"]
  D -->|아니요| D2["새 변경 거절"]
  D -->|미확인| D3["결재 내역 확인 전 보류"]
```

장애 대응 책임자는 연장한 업무와 대상 서버를 남깁니다. 권한 관리자는 종료 시각 직전과 정각, 직후에 같은 변경을 시험하고 열려 있는 세션과 예약 명령을 따로 확인합니다.

이미 실행 중인 복구 작업까지 강제로 종료하면 데이터가 불완전해질 수 있습니다. 새 변경을 먼저 제한하고 진행 중인 작업은 담당자가 안전하게 중단할 시점을 정합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/25-temporary-admin/run2/observations.csv)

2026년 12월 19일 확인. AC-2.2는 임시·긴급 계정의 자동 처리, AC-2.7은 특권 계정 관리, AC-12는 세션 종료를 다룹니다. 이미 진행 중인 복구를 어디까지 허용할지는 별도 운영 절차로 정하세요.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.2, AC-2.7, AC-12](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
