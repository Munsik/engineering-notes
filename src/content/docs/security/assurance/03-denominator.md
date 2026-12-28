---
title: "탐지율 95%라는 수치를 믿어도 될까?"
description: "탐지율 95%는 결과가 확인된 20건 중 19건을 찾았다는 뜻입니다. 실습에서는 결과가 없는 5건까지 포함해 전체 25건의 탐지율 범위를 계산합니다."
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
  label: "03. 탐지율의 분모"
  order: 3
related:
  - security-detection/05-alert-exceptions
  - security-detection/06-technique-evidence
tags: [audit, alerts]
measuredVersions: []
lastReviewed: '2026-12-27'
---

모의훈련 보고서에 탐지율 95%라고 적혀 있습니다. 확인한 위반 20건 중 19건에서 경보가 왔습니다. 위반 시험을 5건 더 실행했지만 경보 수신 기록을 열 수 없습니다. 어떤 숫자를 보고하시겠습니까?

[사례별로 직접 판단하기](#decision-17) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 시험 35건을 5개 묶음으로 나눴습니다. [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-17" data-reasons="{&quot;A&quot;:&quot;위반 시험 18건 모두 경보 수신을 확인했습니다.&quot;,&quot;B&quot;:&quot;경보 3개는 같은 시험의 재시도입니다. 탐지한 시험은 한 건입니다.&quot;,&quot;C&quot;:&quot;위반 시험 한 건에서 경보가 없었습니다. 미탐 한 건입니다.&quot;,&quot;D&quot;:&quot;위반 시험 5건의 수신 기록을 복구하세요. 이 다섯 건도 분모에 들어갑니다.&quot;,&quot;E&quot;:&quot;정상 시험 10건은 탐지율 계산에서 뺍니다. 경보 한 건은 오탐입니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;경보 한 건 이상&quot;, &quot;중복 제거 후 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;미탐지 또는 제외&quot;, &quot;판단 보류&quot;]" data-start="4">

**위반 시험마다 경보를 받았는지 확인할 수 있나요?**

위반 시험 25건과 정상 시험 10건을 결과에 따라 다섯 묶음으로 나눴습니다. 경보 수에는 재시도로 받은 경보도 들어갑니다. 확인 건수는 경보를 받은 위반 시험을 시험 번호별로 한 번씩 센 값입니다. 선택한 규칙이 각 묶음을 어떻게 판정할지 예상해 보세요.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 일괄 시험 (A) | 시험 수 18 · 위반 시험 · 경보 수 18 · 확인 건수 18 |
| 재시도 시험 (B) | 시험 수 1 · 위반 시험 · 경보 수 3 · 확인 건수 1 |
| 단일 시험 (C) | 시험 수 1 · 위반 시험 · 경보 수 0 · 확인 건수 0 |
| 수신 이력 대조 (D) | 시험 수 5 · 위반 시험 · 경보 수 미확인 · 확인 건수 미확인 |
| 대조 시험 (E) | 시험 수 10 · 정상 대조군 · 경보 수 1 · 확인 건수 0 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 경보 수와 탐지한 시험 수의 차이

표의 단위는 시험 묶음입니다. 위반 시험 18건을 모은 A와 경보 3개가 같은 시험에서 나온 B가 각각 한 묶음입니다.

| 비교 기준 | 판정 결과 (5묶음) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 경보 한 건 이상 | 입증 3 · 미탐지 또는 제외 1 · 판단 보류 1 | E |
| 중복 제거 후 대조 | 입증 2 · 미탐지 또는 제외 2 · 판단 보류 1 | 없음 |

두 기준은 E에서만 다릅니다. 경보 유무만 보면 E도 입증으로 분류하지만, 정상 시험 10건에서 나온 경보 한 건은 오탐입니다. 정상 시험은 위반 탐지율의 분모에서 뺍니다. C는 경보가 없었던 위반 시험 한 건이므로 미탐으로 셉니다.

A와 B에서 받은 경보 21개는 위반 시험 19건에 해당합니다. 수신 여부가 확인된 위반 시험은 C까지 20건이므로 탐지율은 19/20, 즉 95%입니다.

D의 5건도 실행했으므로 전체 위반 시험은 25건입니다. D를 모두 놓쳤다면 19/25로 76%, 모두 탐지했다면 24/25로 96%입니다. 두 값은 D의 결과에 따라 가능한 탐지율의 하한과 상한입니다. 표본 오차에 대한 신뢰구간으로 해석할 수 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="시험 번호로 중복 경보를 제거하고 실행은 확인됐지만 수신 기록이 없는 시험을 따로 세세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**미확인 5건은 따로 보고하세요. 탐지율 95%는 결과를 확인한 위반 시험 20건에만 해당합니다.**

실습에서 실행한 위반 시험은 25건입니다. 경보를 받은 시험이 19건, 경보가 오지 않았음을 확인한 시험이 1건입니다. 나머지 5건은 실행 기록은 있지만 경보가 왔는지 알 수 없습니다.

검증 담당자는 시험 번호별로 실행 기록과 경보 수신 기록을 맞춰 보세요. 같은 시험에서 경보가 세 번 와도 탐지한 시험은 한 건입니다.

수신 여부를 확인할 때마다 미확인 건을 탐지나 미탐으로 옮기세요. 25건 모두 실행했다면 분모는 그대로입니다. 실행 여부가 불분명하면 전체 탐지율 보고를 미루고 실행 기록부터 확인하세요.

</aside>

```mermaid
flowchart TD
  A{"위반 시험 25건이 모두 실행됐나?"} -->|예| D
  A -->|아니요| A2["실행한 위반 시험만 다시 집계"]
  A -->|미확인| A3["시험 실행 기록부터 복구"]
  D{"25건의 경보 수신 여부를 모두 아는가?"} -->|예| D1["중복을 뺀 탐지 건수를 25로 나눔"]
  D -->|아니요| D2["미확인 건을 포함해 범위 보고 · 여기서는 76~96%"]
```

D 묶음은 그림에서 시험을 실행했지만 경보 수신 여부를 모르는 경로에 해당합니다. 예를 들어 D에서 한 건의 경보 수신을 확인한다면 탐지 20건, 미탐 1건, 미확인 4건이 됩니다. 이때 범위는 20/25에서 24/25까지입니다.

실행된 시험이 몇 건인지 모르면 25건을 기준으로 한 범위도 확정할 수 없습니다. 쉬운 사례만 반복했다면 수신 기록을 전부 찾더라도 운영 탐지율은 알 수 없습니다.

## 실험 기록과 근거

실습은 묶음별 경보 수와 중복을 뺀 확인 건수를 입력으로 받습니다. 개별 경보를 다시 수집하거나 중복을 제거하는 과정은 시험하지 않았습니다. Python 3.12.16과 SQLite 3.55.0에서 두 번 실행한 CSV는 바이트 단위로 일치했습니다. 작성자가 시험과 기준을 함께 설계했습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run2/observations.csv)

2026년 12월 19일 확인. CA-2와 CA-7은 평가와 지속적인 감시를 다룹니다. 이 글의 분모는 실행한 위반 시험 25건입니다. 수신 기록이 없는 시험을 어떻게 계산하느냐에 따라 범위가 달라집니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, CA-7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
