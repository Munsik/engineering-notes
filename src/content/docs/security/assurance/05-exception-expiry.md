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

[사례별로 직접 판단하기](#decision-32) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-32" data-reasons="{&quot;A&quot;:&quot;최초 승인 범위와 기한, 원장 대조를 확인했습니다.&quot;,&quot;B&quot;:&quot;원장 대조 기록이 없습니다. 담당자에게 수행 여부를 확인하세요.&quot;,&quot;C&quot;:&quot;필요한 원장 대조를 수행하지 않았습니다.&quot;,&quot;D&quot;:&quot;승인 기간이 끝났습니다.&quot;,&quot;E&quot;:&quot;기한을 늘릴 이유를 다시 검토하지 않았습니다.&quot;,&quot;F&quot;:&quot;연장 사유와 범위, 보완 절차를 모두 확인했습니다.&quot;,&quot;G&quot;:&quot;확대한 대상은 기존 예외에 포함되지 않습니다.&quot;,&quot;H&quot;:&quot;복원한 기록에서 원장 대조 완료를 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;기한만&quot;, &quot;범위와 보완 통제&quot;, &quot;연장 근거 포함&quot;]" data-outcomes="[&quot;예외 적용&quot;, &quot;기본 통제 적용&quot;, &quot;판단 보류&quot;]" data-start="1">

**현재 범위와 기한, 보완 절차와 필요한 연장 검토를 모두 확인했는가?**

이번 예외는 다음 날 원장을 대조하는 조건으로 승인했습니다. 범위와 기한이 맞고 실제로 대조했는지 확인합니다. 연장할 때는 사유를 다시 검토합니다. 최초 승인에는 연장 검토가 필요 없고 남은 일수가 0이면 예외는 끝납니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 최초 승인 (A) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 0 · 연장 검토 미확인 |
| 대조 기록 누락 (B) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 미확인 · 연장 횟수 0 · 연장 검토 미확인 |
| 보완 절차 미수행 (C) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 아니요 · 연장 횟수 0 · 연장 검토 미확인 |
| 연장 기한 도달 (D) | 남은 일수 0 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 1 · 연장 검토 예 |
| 관행적 연장 (E) | 남은 일수 5 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 3 · 연장 검토 아니요 |
| 재검토한 연장 (F) | 남은 일수 5 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 3 · 연장 검토 예 |
| 대상 확대 (G) | 남은 일수 5 · 범위 일치 아니요 · 다음 날 원장 대조 확인 예 · 연장 횟수 1 · 연장 검토 예 |
| 기록 복구 (H) | 남은 일수 2 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 0 · 연장 검토 미확인 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 대조 기록이 없는 날과 대조를 건너뛴 날

예외 여덟 건 중 E와 F는 연장 횟수와 남은 기간이 같습니다. 이번 연장 사유를 다시 검토했는지만 다릅니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 기한만 | 예외 적용 7 · 기본 통제 적용 1 · 판단 보류 0 | B, C, E, G |
| 범위와 보완 통제 | 예외 적용 4 · 기본 통제 적용 3 · 판단 보류 1 | E |
| 연장 근거 포함 | 예외 적용 3 · 기본 통제 적용 4 · 판단 보류 1 | 없음 |

사흘이 남은 A·B·C는 기한만 보면 모두 허용됩니다. 대조를 마친 A는 그대로 진행할 수 있습니다. B는 기록이 빠져 실제 대조 여부를 모릅니다. C에서는 담당자가 대조를 건너뛴 사실을 확인했습니다.

E와 F는 모두 세 번째 연장이고 기한이 닷새 남았습니다. 연장 사유를 다시 살핀 F만 통과합니다. 횟수가 많아질수록 위험이 몇 배로 커지는지 추정한 실험은 아닙니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="전날 거래 목록을 담당자의 대조 기록과 맞추고 연장했다면 재검토 근거까지 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**예외 기한이 남아 있어도 약속한 대조 작업을 건너뛰었다면 오늘 반출은 기본 승인 절차로 돌리세요.**

실습에서 만료까지 사흘이 남은 세 건 중 전날 거래 대조를 확인한 건은 하나뿐이었습니다.

업무 책임자는 전날 거래 목록과 대조 기록을 맞춰 보세요. 기록이 없으면 예외 적용을 보류하고 복구한 뒤 다시 판단하세요. 대조를 생략했다면 누락 기간의 영향까지 확인하세요.

대조를 뒤늦게 마쳤다면 실제 확인 시각도 적으세요. 밤마다 제때 점검했는지와 누락분을 나중에 정리했는지는 감사에서 서로 다른 질문입니다.

</aside>

```mermaid
flowchart TD
  A{"기한이 남고 승인 범위 안인가?"} -->|예| D
  A -->|아니요| A2["기본 통제 적용"]
  A -->|미확인| A3["기한과 승인 범위 확인"]
  D{"다음 날 원장을 대조하고 연장 시 사유도 검토했나?"} -->|예| D1["승인 범위 안에서 예외 적용"]
  D -->|아니요| D2["기본 통제 적용"]
  D -->|미확인| D3["원장 대조와 연장 검토 기록 확인"]
```

업무 책임자는 오늘 반출 건을 기본 승인 절차로 돌리고, 전날 거래 목록을 대조 기록과 맞춰 봅니다. B에서 기록을 되찾으면 H처럼 적용 여부를 다시 판단합니다. C는 빠뜨린 대조와 영향 확인까지 마칩니다.

기본 절차로도 처리할 수 없는 긴급 업무라면 범위와 종료 시각을 정해 별도 승인을 받습니다. 임시 계정의 자동 만료 규정만으로 모든 업무 예외의 유효기간을 정할 수는 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

2026년 12월 19일 확인. CA-5는 개선 계획, CA-7은 지속적인 감시를 다룹니다. AC-2.2의 자동 처리 대상은 임시·긴급 계정입니다. 야간 반출 예외의 기한과 다음 날 대조 의무는 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
