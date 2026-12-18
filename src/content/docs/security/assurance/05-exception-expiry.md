---
title: "보안 예외는 언제부터 위험해질까?"
description: "기한이 남아 있어도 예외 적용을 멈춰야 할 때와 재승인 조건을 구분합니다."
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
  label: "05. 보안 예외는 언제부터 위험해질까?"
  order: 5
related:
  - security/identity/05-temporary-admin
  - security/assurance/01-enforcement-proof
---

한시적으로 야간 반출을 허용하면서 다음 날 원장을 대조하기로 했습니다. 승인 기한은 아직 사흘 남았는데 이틀째 담당자의 대조 기록이 없습니다. 오늘 밤도 예외를 유지하시겠습니까?

[사례별로 직접 판단하기](#decision-32) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json)

## 실습에서 확인할 조건

<section id="decision-32" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;기한만&quot;, &quot;범위와 보완 통제&quot;, &quot;연장 근거 포함&quot;]" data-outcomes="[&quot;예외 적용&quot;, &quot;기본 통제 적용&quot;, &quot;판단 보류&quot;]" data-start="1">

**현재 범위와 기한, 보완 절차와 필요한 연장 검토를 모두 확인했는가?**

승인된 범위에 한해 현재 기한이 남고 보완 통제를 확인한 경우에만 예외를 적용합니다. 연장은 사유를 새로 검토해야 합니다. 최초 신청은 재검토 칸을 사용하지 않습니다. 남은 일수가 0이면 효력이 끝났습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 최초 승인 (A) | 남은 일수 3 · 범위 일치 1 · 보완 통제 확인 1 · 연장 횟수 0 · 연장 검토 미확인 |
| 대조 기록 누락 (B) | 남은 일수 3 · 범위 일치 1 · 보완 통제 확인 미확인 · 연장 횟수 0 · 연장 검토 미확인 |
| 보완 절차 미수행 (C) | 남은 일수 3 · 범위 일치 1 · 보완 통제 확인 0 · 연장 횟수 0 · 연장 검토 미확인 |
| 연장 기한 도달 (D) | 남은 일수 0 · 범위 일치 1 · 보완 통제 확인 1 · 연장 횟수 1 · 연장 검토 1 |
| 관행적 연장 (E) | 남은 일수 5 · 범위 일치 1 · 보완 통제 확인 1 · 연장 횟수 3 · 연장 검토 0 |
| 재검토한 연장 (F) | 남은 일수 5 · 범위 일치 1 · 보완 통제 확인 1 · 연장 횟수 3 · 연장 검토 1 |
| 대상 확대 (G) | 남은 일수 5 · 범위 일치 0 · 보완 통제 확인 1 · 연장 횟수 1 · 연장 검토 1 |
| 기록 복구 (H) | 남은 일수 2 · 범위 일치 1 · 보완 통제 확인 1 · 연장 횟수 0 · 연장 검토 미확인 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 기한만 | 예외 적용 7 · 기본 통제 적용 1 · 판단 보류 0 | B, C, E, G |
| 범위와 보완 통제 | 예외 적용 4 · 기본 통제 적용 3 · 판단 보류 1 | E |
| 연장 근거 포함 | 예외 적용 3 · 기본 통제 적용 4 · 판단 보류 1 | 없음 |

사흘이 남은 A·B·C는 기한만 보면 모두 허용됩니다. 대조를 마친 A는 그대로 진행할 수 있습니다. B는 기록이 빠져 실제 대조 여부를 모릅니다. C에서는 담당자가 대조를 건너뛴 사실을 확인했습니다.

E와 F는 모두 세 번째 연장이고 기한이 닷새 남았습니다. 연장 사유를 다시 살핀 F만 통과합니다. 횟수가 많아질수록 위험이 몇 배로 커지는지 추정한 실험은 아닙니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"현재 범위와 기한, 보완 절차와 필요한 연장 검토를 모두 확인했는가?"}
  A -->|예| B["승인 범위 안에서만 적용"]
  A -->|아니요| C["기본 절차로 돌리고 재검토"]
```

업무 책임자는 오늘 반출 건을 기본 승인 절차로 돌리고, 전날 거래 목록을 대조 기록과 맞춰 봅니다. B에서 기록을 되찾으면 H처럼 적용 여부를 다시 판단합니다. C는 빠뜨린 대조와 영향 확인까지 마칩니다.

기본 절차로도 처리할 수 없는 긴급 업무라면 범위와 종료 시각을 정해 별도 승인을 받습니다. 임시 계정의 자동 만료 규정만으로 모든 업무 예외의 유효기간을 정할 수는 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
