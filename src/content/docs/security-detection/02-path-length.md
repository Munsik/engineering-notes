---
title: "공격 경로가 길수록 더 위험할까?"
description: "급여 정보가 노출됐다면 경유 횟수보다 누가 원장을 읽었고 그 계정에 어떤 업무가 허용됐는지 먼저 확인합니다."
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
  label: "02. 공격 경로가 길수록 더 위험할까?"
  order: 2
related:
  - security-detection/01-what-to-detect
  - security/architecture/01-control-placement
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

회계팀의 정기 보고에서는 요청이 시스템 사이를 네 번 이동했고 지원 계정은 급여 원장을 곧바로 읽었습니다. 두 경보 중 어느 건부터 원장 담당자에게 확인하시겠습니까?

[사례별로 직접 판단하기](#decision-03) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-03" data-reasons="{&quot;A&quot;:&quot;네 번 경유했지만 승인 범위 안에서 읽었습니다.&quot;,&quot;B&quot;:&quot;한 번만 거쳤어도 지원 계정이 범위 밖의 원본을 읽었습니다.&quot;,&quot;C&quot;:&quot;권한은 늘었지만 원본을 읽지 않았습니다. 부여한 권한을 검토하세요.&quot;,&quot;D&quot;:&quot;늘어난 권한으로 범위 밖의 원본을 읽었습니다.&quot;,&quot;E&quot;:&quot;원본 조회 기록을 복구해 실제 열람 여부를 확인하세요.&quot;,&quot;F&quot;:&quot;재시도가 차단돼 원본을 읽지 못했습니다. 시도는 따로 기록하세요.&quot;,&quot;G&quot;:&quot;긴급 점검에서 승인된 자료만 읽었습니다.&quot;,&quot;H&quot;:&quot;복원한 기록에서 범위 밖 조회를 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;0&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;세 번 이상 경유&quot;, &quot;권한 확대와 범위 이탈&quot;, &quot;범위 밖 원본 조회&quot;]" data-outcomes="[&quot;즉시 조사&quot;, &quot;별도 분류&quot;, &quot;판단 보류&quot;]" data-start="0">

**원본 조회가 확인됐나?**

이번에는 승인 범위를 벗어나 급여 원본을 실제로 읽은 경우부터 조사합니다. 권한만 생겼다면 별도로 검토합니다. 요청이 한 시스템에서 다른 시스템으로 넘어갈 때마다 경유 횟수를 하나씩 셉니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정기 보고 (A) | 경유 횟수 4 · 권한 확대 아니요 · 범위 밖 아니요 · 원본 읽음 예 |
| 지원 계정 조회 (B) | 경유 횟수 1 · 권한 확대 아니요 · 범위 밖 예 · 원본 읽음 예 |
| 추가 권한 부여 (C) | 경유 횟수 4 · 권한 확대 예 · 범위 밖 예 · 원본 읽음 아니요 |
| 추가 권한 사용 (D) | 경유 횟수 4 · 권한 확대 예 · 범위 밖 예 · 원본 읽음 예 |
| 조회 기록 누락 (E) | 경유 횟수 1 · 권한 확대 아니요 · 범위 밖 예 · 원본 읽음 미확인 |
| 차단된 재시도 (F) | 경유 횟수 1 · 권한 확대 아니요 · 범위 밖 예 · 원본 읽음 아니요 |
| 승인된 긴급 점검 (G) | 경유 횟수 2 · 권한 확대 예 · 범위 밖 아니요 · 원본 읽음 예 |
| 기록 복원 후 확인 (H) | 경유 횟수 1 · 권한 확대 아니요 · 범위 밖 예 · 원본 읽음 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 경유 횟수로 놓친 급여 원장 조회

여덟 사례 중 C와 D는 모두 경유 횟수가 네 번이고 계정에 추가 권한이 부여됐습니다. 원장을 열었는지만 바꿔 조사 순서를 비교할 수 있습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 세 번 이상 경유 | 즉시 조사 3 · 별도 분류 5 · 판단 보류 0 | A, B, C, E, H |
| 권한 확대와 범위 이탈 | 즉시 조사 2 · 별도 분류 6 · 판단 보류 0 | B, C, E, H |
| 범위 밖 원본 조회 | 즉시 조사 3 · 별도 분류 4 · 판단 보류 1 | 없음 |

지원 계정 조회(B)와 정기 보고(A)의 순서가 뒤집혔습니다. 경유 횟수만 보면 네 번 경유한 보고가 먼저입니다. 급여 원장은 기존 권한으로 읽었으니 새 권한이 생긴 경우만 찾아도 지원 계정은 빠집니다.

추가 권한 부여(C)와 사용(D)은 경유 횟수도 권한 변화도 같습니다. 둘을 가르는 기록은 급여 원장의 조회 결과입니다. 조회 기록이 누락된 E에서는 원장을 읽었는지 판단을 보류합니다. H에서는 조회 기록을 복원한 뒤에야 범위 밖의 열람을 확인했습니다. 두 사례는 확인할 수 있는 증거가 달라 따로 셌습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="급여 원장의 조회 기록을 작업 번호로 찾아 승인된 항목과 실제로 읽은 항목을 대조하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**급여 정보 노출을 조사한다면, 원장을 직접 읽은 지원 계정부터 확인하세요.**

네 번 경유한 정기 보고는 승인 범위 안에 있었습니다. 지원 계정은 기존 권한으로 담당 범위 밖의 급여 원장을 읽었습니다.

작업 번호를 원장 조회 기록과 맞춰 누가 어떤 항목을 읽었는지 확인하세요. 첫 열람을 막는 게 목적이라면 아직 쓰지 않은 추가 권한도 회수 검토 대상입니다.

분석 기록에는 시스템 간 경유 횟수와 실제로 읽힌 급여 항목을 구분해 적으세요. 열람한 항목을 확인하지 못했다면 피해 규모는 아직 모릅니다.

</aside>

```mermaid
flowchart TD
  A{"승인 범위 밖에서 급여 원본을 읽었나?"} -->|예| A1["즉시 조사하고 열람 범위 확인"]
  A -->|아니요| A2["추가 권한은 별도로 검토"]
  A -->|미확인| A3["조회 기록 복구"]
```

개인정보 열람 조사가 목적이라면 관제 분석가는 지원 계정의 작업 번호와 원장 조회 내역을 먼저 맞춥니다. 어떤 필드를 읽었고 원본의 복사본이 어디에 남았는지 확인하고 필요하면 접근을 제한합니다.

첫 조회를 예방하는 팀이라면 추가 권한 부여(C)가 더 급할 수 있습니다. 권한을 거둔 뒤에는 같은 계정으로 같은 원장 조회를 다시 요청해 접근이 거절되는지 확인하세요. 이 표로 침해 가능성이나 피해 규모를 추정할 수는 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/03-path-length/run2/observations.csv)

2026년 12월 19일 확인. RA-3은 위협과 영향을 평가하고 AU-6은 감사 기록에서 이상 활동을 살피는 근거입니다. 이 실습은 급여 원문을 권한 밖에서 읽은 경우를 먼저 조사합니다. 경로 길이에 대한 표준 임계값은 없습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · RA-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
