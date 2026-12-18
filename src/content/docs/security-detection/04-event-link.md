---
title: "단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?"
description: "직접 확인한 위반과 두 기록을 연결해야 보이는 이상 징후를 분리합니다."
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
  label: "04. 단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?"
  order: 4
related:
  - security-detection/01-what-to-detect
  - security-detection/02-path-length
---

승인받지 않은 전송이 확인됐습니다. 그런데 앞선 조회 기록이 없다는 이유로 경보가 사라졌습니다. 반대로 승인 여부가 불분명한 전송 직전에 권한이 바뀌었다면 두 사건을 어떻게 연결할까요?

[사례별로 직접 판단하기](#decision-08) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/plan.json)

## 실습에서 확인할 조건

<section id="decision-08" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;?&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;위반 기록만&quot;, &quot;연결 기록만&quot;, &quot;둘 중 하나&quot;]" data-outcomes="[&quot;조사&quot;, &quot;대기열 제외&quot;, &quot;판단 보류&quot;]" data-start="1">

**한 기록으로 위반이 확인됐나?**

직접 확인된 위반은 바로 조사합니다. 그 밖에는 같은 작업에서 권한 변경 뒤 0분 이상 10분 이내에 전송이 있었을 때 조사합니다. 차이는 전송 시각에서 변경 시각을 뺀 값입니다. 음수면 순서가 반대입니다. 연결할 후보가 없다고 확인한 경우는 같은 작업 칸에 0을 넣습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 직접 확인한 전송 (A) | 확인된 위반 1 · 같은 작업 0 · 시각 차이(분) 미확인 |
| 경계 시각 재시도 (B) | 확인된 위반 0 · 같은 작업 1 · 시각 차이(분) 10 |
| 지연 전송 (C) | 확인된 위반 0 · 같은 작업 1 · 시각 차이(분) 11 |
| 다른 작업 (D) | 확인된 위반 0 · 같은 작업 0 · 시각 차이(분) 2 |
| 전송 후 변경 (E) | 확인된 위반 0 · 같은 작업 1 · 시각 차이(분) -1 |
| 연결 키 누락 (F) | 확인된 위반 0 · 같은 작업 미확인 · 시각 차이(분) 5 |
| 키 복구 (G) | 확인된 위반 0 · 같은 작업 1 · 시각 차이(분) 5 |
| 지연 수집 중 위반 (H) | 확인된 위반 1 · 같은 작업 미확인 · 시각 차이(분) 미확인 |
| 같은 분에 변경 후 전송 (I) | 확인된 위반 0 · 같은 작업 1 · 시각 차이(분) 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 9건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (9건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 위반 기록만 | 조사 2 · 대기열 제외 7 · 판단 보류 0 | B, F, G, I |
| 연결 기록만 | 조사 3 · 대기열 제외 4 · 판단 보류 2 | A, H |
| 둘 중 하나 | 조사 5 · 대기열 제외 3 · 판단 보류 1 | 없음 |

경계 시각 재시도(B)는 정확히 10분입니다. 11분이 걸린 지연 전송(C)과 2분밖에 걸리지 않았지만 작업이 다른 전송(D)은 제외됩니다. 시간 차이의 절댓값만 쓰면 전송 뒤에 생긴 변경(E)도 잘못 연결합니다.

연결 규칙만 쓰면 직접 확인한 전송(A)이 빠지고 수집이 늦은 위반(H)이 보류됩니다. 연결 키 누락(F)은 반대입니다. 위반 표시가 없으므로 키가 복구된 뒤(G)에야 두 기록을 연결할 수 있습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"한 기록으로 위반이 확인됐나?"}
  A -->|예| B["독립된 위반은 바로 조사"]
  A -->|아니요| C["나머지는 작업 번호와 순서 대조"]
```

분석가는 독립된 위반과 순서에 근거한 의심을 구분해 기록합니다. 같은 작업에 둘 다 걸리면 조사 건은 합치고 원본 이벤트는 각각 보존합니다.

같은 분에 일어난 두 사건(I)은 별도 순번이 있어 순서를 확인했다고 가정했습니다. 순번이 없거나 시계가 어긋나면 순서를 보류하세요. 10분은 업무 가정입니다. 정상 작업의 지연 분포를 보고 경계를 다시 시험합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-6, AU-8, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
