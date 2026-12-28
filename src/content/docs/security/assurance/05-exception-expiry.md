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
  label: "05. 반출 예외의 갱신"
  order: 5
related:
  - security/identity/05-temporary-admin
  - security/assurance/01-enforcement-proof
tags: [audit, access]
measuredVersions: []
lastReviewed: '2026-12-27'
---

다음 날 원장을 대조하는 조건으로 야간 데이터 반출을 한시적으로 승인받았습니다. 예외가 만료되기까지 사흘이 남았습니다. 그런데 지난 이틀간의 대조 기록을 찾을 수 없습니다. 오늘 밤에도 예외를 적용하시겠습니까?

[사례별로 직접 판단하기](#decision-32) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-32" data-reasons="{&quot;A&quot;:&quot;최초 승인 범위와 기한, 원장 대조를 확인했습니다.&quot;,&quot;B&quot;:&quot;원장 대조 기록이 없습니다. 담당자에게 수행 여부를 확인하세요.&quot;,&quot;C&quot;:&quot;필요한 원장 대조를 수행하지 않았습니다.&quot;,&quot;D&quot;:&quot;승인 기간이 끝났습니다.&quot;,&quot;E&quot;:&quot;기한을 늘릴 이유를 다시 검토하지 않았습니다.&quot;,&quot;F&quot;:&quot;연장 사유와 범위, 보완 절차를 모두 확인했습니다.&quot;,&quot;G&quot;:&quot;확대한 대상은 기존 예외에 포함되지 않습니다.&quot;,&quot;H&quot;:&quot;복원한 기록에서 원장 대조 완료를 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;기한만&quot;, &quot;범위와 보완 통제&quot;, &quot;연장 근거 포함&quot;]" data-outcomes="[&quot;예외 적용&quot;, &quot;기본 통제 적용&quot;, &quot;판단 보류&quot;]" data-start="1">

**오늘 반출에 예외를 적용할 근거가 충분한가요?**

승인 범위 안에서 기한이 남아 있고, 다음 날 원장 대조를 마친 경우에만 예외를 적용합니다. 남은 일수가 0이면 기한이 끝납니다. 연장할 때마다 사유를 다시 검토합니다. 최초 승인이라면 연장 검토 칸은 쓰지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 최초 승인 (A) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 0 · 연장 검토 해당 없음 |
| 전날 기록 점검 (B) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 미확인 · 연장 횟수 0 · 연장 검토 해당 없음 |
| 야간 반출 점검 (C) | 남은 일수 3 · 범위 일치 예 · 다음 날 원장 대조 확인 아니요 · 연장 횟수 0 · 연장 검토 해당 없음 |
| 기한 점검 (D) | 남은 일수 0 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 1 · 연장 검토 예 |
| 세 번째 연장 (E) | 남은 일수 5 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 3 · 연장 검토 아니요 |
| 연장 사유 점검 (F) | 남은 일수 5 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 3 · 연장 검토 예 |
| 반출 범위 점검 (G) | 남은 일수 5 · 범위 일치 아니요 · 다음 날 원장 대조 확인 예 · 연장 횟수 1 · 연장 검토 예 |
| 복구 후 점검 (H) | 남은 일수 2 · 범위 일치 예 · 다음 날 원장 대조 확인 예 · 연장 횟수 0 · 연장 검토 해당 없음 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 대조 기록이 없는 날과 대조를 건너뛴 날

같은 예외 여덟 건에 세 가지 기준을 적용했습니다. 두 번째 기준도 기한을 확인합니다. 세 번째는 여기에 연장 검토를 더합니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 기한만 | 예외 적용 7 · 기본 통제 적용 1 · 판단 보류 0 | B, C, E, G |
| 범위와 보완 통제 | 예외 적용 4 · 기본 통제 적용 3 · 판단 보류 1 | E |
| 연장 근거 포함 | 예외 적용 3 · 기본 통제 적용 4 · 판단 보류 1 | 없음 |

A·B·C는 모두 사흘이 남은 최초 승인 사례입니다. 세 건 모두 승인 범위 안에 있습니다. A는 대조를 마쳤습니다. B는 대조 기록이 없어 수행 여부를 모릅니다. C는 담당자가 대조를 건너뛴 사실을 확인했습니다.

E와 F는 모두 세 번째 연장이고 닷새가 남았습니다. 이번에 연장 사유를 다시 검토한 F에만 예외를 적용합니다. 이 비교로 연장 횟수에 따라 위험이 얼마나 커지는지는 알 수 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="전날 거래 목록을 담당자의 대조 기록과 맞추고 연장했다면 재검토 근거까지 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**예외 기한이 사흘 남은 C는 전날 반출 내역을 원장과 대조하지 않아 오늘 예외를 쓸 수 없습니다. 기본 승인 절차로 돌리세요.**

반출 책임자는 먼저 전날 거래 목록과 대조 기록을 맞춰 보세요. 실습에서 A·B·C는 모두 승인 범위 안에 있고 남은 기한도 같습니다. 세 사례를 가르는 조건은 다음 날 원장 대조입니다.

A는 대조를 마친 기록이 있어 예외를 적용합니다. B는 기록이 없어 대조 여부를 모릅니다. 예외 적용을 보류하고 증빙을 복구한 뒤 기한과 범위를 다시 확인하세요. 대조를 생략한 C는 빠뜨린 기간의 반출 건과 영향을 조사하세요.

늦게 대조했다면 실제로 마친 시각을 남기세요. 연장한 예외라면 이번 연장 사유를 다시 검토한 기록도 확인하세요.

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

D는 남은 일수가 0이고 G는 승인 범위를 벗어나므로 기본 통제를 적용합니다. H는 기한이 이틀 남았고 복구한 기록으로 대조를 확인한 별도 사례입니다. B의 기록을 복구해도 그 시점의 기한과 범위를 다시 확인해야 합니다.

나중에 누락분을 대조해도 제때 점검했다는 증거는 되지 않습니다. 긴급 반출을 기본 절차로 처리할 수 없다면 범위와 종료 시각을 정해 별도 승인을 받으세요.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행해 같은 CSV를 얻었습니다. 작성자가 합성 사례와 기준을 함께 정했습니다. 실제 반출을 중단하거나 재개하는 과정과 운영 환경의 정확도는 시험하지 않았습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/32-exception-expiry/run2/observations.csv)

2026년 12월 19일 확인. CA-5는 개선 계획과 이행 일정, CA-7은 지속적인 모니터링을 다룹니다. AC-2(2)는 조직이 정한 기간 뒤 임시·긴급 계정을 자동으로 삭제하거나 비활성화하는 조항입니다. 야간 반출의 기한과 다음 날 대조, 연장 조건은 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-5, CA-7, AC-2.2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
