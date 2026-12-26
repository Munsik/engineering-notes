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
  label: "03. 탐지율 95%라는 수치를 믿어도 될까?"
  order: 3
related:
  - security-detection/05-alert-exceptions
  - security-detection/06-technique-evidence
---

모의훈련 보고서에 탐지율 95%라고 적혀 있습니다. 확인한 위반 20건 중 19건에서 경보가 왔습니다. 위반 시험을 5건 더 실행했지만 경보 수신 기록을 열 수 없습니다. 어떤 숫자를 보고하시겠습니까?

[사례별로 직접 판단하기](#decision-17) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 5건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-17" data-reasons="{&quot;A&quot;:&quot;위반 시험 18건 모두 경보 수신을 확인했습니다.&quot;,&quot;B&quot;:&quot;경보 3개는 같은 시험의 재시도입니다. 탐지한 시험은 한 건입니다.&quot;,&quot;C&quot;:&quot;위반 시험 한 건에서 경보가 없었습니다. 미탐 한 건입니다.&quot;,&quot;D&quot;:&quot;위반 시험 5건의 수신 기록을 복구하세요. 이 다섯 건도 분모에 들어갑니다.&quot;,&quot;E&quot;:&quot;정상 시험 10건은 탐지율 계산에서 뺍니다. 경보 한 건은 오탐입니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;경보 한 건 이상&quot;, &quot;중복 제거 후 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;미탐지 또는 제외&quot;, &quot;판단 보류&quot;]" data-start="4">

**모든 위반 시험의 수신 여부를 아는가?**

한 행은 결과가 같은 시험 한 묶음입니다. 다섯 묶음에 위반 시험 25건과 정상 시험 10건이 있습니다. 탐지율은 위반 시험 중 경보 수신을 확인한 비율입니다. 재시도로 생긴 경보는 한 번만 셉니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 일반 위반 (A) | 시험 수 18 · 위반 시험 · 경보 수 18 · 확인 건수 18 |
| 재시도 중복 (B) | 시험 수 1 · 위반 시험 · 경보 수 3 · 확인 건수 1 |
| 확인된 미탐 (C) | 시험 수 1 · 위반 시험 · 경보 수 0 · 확인 건수 0 |
| 기록 복구 대기 (D) | 시험 수 5 · 위반 시험 · 경보 수 미확인 · 확인 건수 미확인 |
| 정상 대조군 (E) | 시험 수 10 · 정상 대조군 · 경보 수 1 · 확인 건수 0 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 경보 수와 탐지한 시험 수의 차이

표에서 센 단위는 시험 묶음입니다. 모두 다섯 묶음입니다. 일반 위반 18건(A)도 재시도 경보가 세 번 발생한 위반 1건(B)도 각각 한 묶음입니다.

| 비교 기준 | 판정 결과 (5묶음) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 경보 한 건 이상 | 입증 3 · 미탐지 또는 제외 1 · 판단 보류 1 | E |
| 중복 제거 후 대조 | 입증 2 · 미탐지 또는 제외 2 · 판단 보류 1 | 없음 |

C는 위반을 놓친 한 건입니다. E는 탐지율 계산에서 제외한 정상 시험 10건으로, 여기서 나온 경보 한 건은 오탐입니다.

일반 위반(A) 18건과 중복 재시도(B) 한 건에서 확인한 경보는 총 21개입니다. 중복을 제거하면 탐지한 시험은 19건입니다. 확인된 미탐(C)을 더한 20건만 분모로 쓰면 19/20, 즉 95%입니다.

복구 대기(D) 5건까지 포함하면 실제 실행한 위반 시험은 25건입니다. 다섯 건을 전부 놓쳤다면 19/25로 76%, 모두 탐지했다면 24/25로 96%입니다. 이 범위는 누락된 결과의 양끝입니다. 표본 오차를 나타내는 신뢰구간과 구별해야 합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="시험 번호로 중복 경보를 제거하고 실행은 확인됐지만 수신 기록이 없는 시험을 따로 세세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**탐지율을 보고할 때는 결과를 모르는 시험도 함께 보여 주세요.**

실습의 95%는 수신 기록을 확인할 수 있는 위반 시험 20건 중 19건에서 경보가 도착했다는 뜻입니다. 위반 시험 25건 전체로 보면 탐지 확인 19건, 미탐 1건, 미확인 5건입니다.

보고서에 세 건수를 나란히 적고 미확인 5건의 실행 기록과 경보를 대조하세요. 실행 여부조차 불분명하다면 전체 건수부터 다시 확인하세요.

수신 기록을 한 건 복구할 때마다 미확인에서 한 건을 빼고 실제 결과로 옮기세요. 이미 실행한 시험이라면 분모는 25건 그대로입니다.

</aside>

```mermaid
flowchart TD
  A{"위반 시험 25건이 모두 실행됐나?"} -->|예| D
  A -->|아니요| A2["실행한 위반 시험만 다시 집계"]
  A -->|미확인| A3["시험 실행 기록부터 복구"]
  D{"25건의 경보 수신 여부를 모두 아는가?"} -->|예| D1["중복을 뺀 탐지 건수를 25로 나눔"]
  D -->|아니요| D2["미확인 건을 포함해 범위 보고 · 여기서는 76~96%"]
```

검증 담당자는 시험 번호별로 실행 증명과 경보 번호를 연결합니다. 정상 대조군(E)에서 나온 경보 한 건은 오탐으로 따로 적습니다. 복구 후에는 미확인 건을 하나씩 확정하고 분자와 분모를 다시 계산합니다.

다섯 건의 실행 자체가 불명확하다면 25건 기준의 범위도 조건부입니다. 시험 환경에서 실행한 흔적부터 확인하세요. 쉬운 사례만 반복했다면 수신 기록을 전부 찾더라도 운영 탐지율은 알 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/17-denominator/run2/observations.csv)

2026년 12월 19일 확인. CA-2와 CA-7은 평가와 지속적인 감시를 다룹니다. 이 글의 분모는 실행한 위반 시험 25건입니다. 수신 기록이 없는 시험을 어떻게 계산하느냐에 따라 범위가 달라집니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, CA-7](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
