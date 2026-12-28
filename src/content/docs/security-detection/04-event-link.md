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
tags: [alerts, ingest]
measuredVersions: []
lastReviewed: '2026-12-28'
---

승인받지 않은 전송 한 건은 확인됐지만 앞선 권한 변경 기록은 없습니다. 다른 전송은 승인 여부가 불분명하고 직전에 권한이 바뀌었습니다. 어느 쪽에서 두 기록을 연결해야 할까요?

[사례별로 직접 판단하기](#decision-08) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 9건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-08" data-reasons="{&quot;A&quot;:&quot;이미 확인된 위반이므로 앞선 조회가 없어도 조사합니다.&quot;,&quot;B&quot;:&quot;같은 작업에서 정확히 10분 뒤 보냈습니다. 경계도 포함합니다.&quot;,&quot;C&quot;:&quot;11분은 이번 연결 범위를 벗어납니다. 지연 원인을 따로 확인하세요.&quot;,&quot;D&quot;:&quot;두 기록의 작업 번호가 다릅니다.&quot;,&quot;E&quot;:&quot;전송한 뒤에 권한이 바뀌었습니다.&quot;,&quot;F&quot;:&quot;작업 번호를 복구해 두 기록을 연결하세요.&quot;,&quot;G&quot;:&quot;같은 작업에서 5분 뒤 보냈음을 확인했습니다.&quot;,&quot;H&quot;:&quot;다른 기록이 늦어도 직접 확인한 위반은 조사합니다.&quot;,&quot;I&quot;:&quot;같은 분에 변경한 뒤 보냈으므로 포함합니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;?&quot;, &quot;1&quot;], &quot;I&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;위반 기록만&quot;, &quot;연결 기록만&quot;, &quot;둘 중 하나&quot;]" data-outcomes="[&quot;조사&quot;, &quot;대기열 제외&quot;, &quot;판단 보류&quot;]" data-start="1">

**한 기록으로 위반이 확인됐나?**

위반이 확인됐다면 바로 조사합니다. 그 밖에는 같은 작업에서 권한을 바꾼 뒤 0~10분 사이에 자료를 보냈는지 확인합니다. 0분과 10분도 포함합니다. 시각 차이가 음수라면 전송이 먼저입니다. 같은 분에 일어난 사례(I)는 변경이 먼저였다고 가정합니다. 분 단위 시각만 남았다면 실제 순서는 별도 기록으로 확인해야 합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 직접 확인한 전송 (A) | 확인된 위반 예 · 같은 작업 아니요 · 시각 차이(분) 미확인 |
| 경계 시각 재시도 (B) | 확인된 위반 아니요 · 같은 작업 예 · 시각 차이(분) 10 |
| 지연 전송 (C) | 확인된 위반 아니요 · 같은 작업 예 · 시각 차이(분) 11 |
| 다른 작업 (D) | 확인된 위반 아니요 · 같은 작업 아니요 · 시각 차이(분) 2 |
| 전송 후 변경 (E) | 확인된 위반 아니요 · 같은 작업 예 · 시각 차이(분) -1 |
| 연결 키 누락 (F) | 확인된 위반 아니요 · 같은 작업 미확인 · 시각 차이(분) 5 |
| 키 복구 (G) | 확인된 위반 아니요 · 같은 작업 예 · 시각 차이(분) 5 |
| 지연 수집 중 위반 (H) | 확인된 위반 예 · 같은 작업 미확인 · 시각 차이(분) 미확인 |
| 같은 분에 변경 후 전송 (I) | 확인된 위반 아니요 · 같은 작업 예 · 시각 차이(분) 0 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 전송과 권한 변경을 연결하는 시간과 순서

아홉 전송 중 B와 C는 같은 작업에서 권한을 바꾼 뒤 전송까지 걸린 시간만 1분 차이 납니다.

| 비교 기준 | 판정 결과 (9건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 위반 기록만 | 조사 2 · 대기열 제외 7 · 판단 보류 0 | B, F, G, I |
| 연결 기록만 | 조사 3 · 대기열 제외 4 · 판단 보류 2 | A, H |
| 둘 중 하나 | 조사 5 · 대기열 제외 3 · 판단 보류 1 | 없음 |

경계 시각 재시도(B)는 정확히 10분입니다. 11분이 걸린 지연 전송(C)과 2분밖에 걸리지 않았지만 작업이 다른 전송(D)은 제외됩니다. 시간 차이의 절댓값만 쓰면 전송 뒤에 생긴 변경(E)도 잘못 연결합니다.

연결 규칙만 쓰면 직접 확인한 전송(A)이 빠지고 수집이 늦은 위반(H)이 보류됩니다. 연결 키 누락(F)은 반대입니다. 위반 표시가 없으므로 키가 복구된 뒤(G)에야 두 기록을 연결할 수 있습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="전송 자체에 위반 근거가 있는지 먼저 보고, 연관성을 판단할 때는 작업 번호와 발생 순서를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**시각이 가깝다는 이유만으로 두 기록을 한 사건으로 묶지 마세요.**

작업 번호가 다른 변경과 전송은 2분 간격이어도 별개로 다뤘습니다. 반출 기록 하나로 위반이 확인되면 앞선 변경 이력을 기다리지 말고 조사하세요.

탐지 담당자는 직접 확인한 위반과 두 기록을 연결해야 드러나는 징후를 따로 시험하세요. 후자는 작업 번호와 순서가 확인될 때만 묶고, 시간 범위는 실제 업무 지연에 맞춰 정하세요.

앞선 기록이 늦게 도착하면 작업 번호와 순서가 일치할 때만 기존 사건을 갱신하세요. 같은 전송을 새 위반으로 세면 조사량이 부풀려집니다.

</aside>

```mermaid
flowchart TD
  A{"한 기록만으로 위반이 확인됐나?"} -->|예| A1["다른 기록을 기다리지 않고 조사"]
  A -->|위반 미확정| D
  D{"같은 작업에서 권한 변경 후 0~10분 안에 보냈나?"} -->|예| D1["연결된 두 기록 조사"]
  D -->|아니요| D2["이번 조사 대기열에서 제외"]
  D -->|미확인| D3["작업 번호와 시각 복구"]
```

분석가는 독립된 위반과 순서에 근거한 의심을 구분해 기록합니다. 같은 작업에 둘 다 걸리면 조사 건은 합치고 원본 이벤트는 각각 보존합니다.

같은 분에 일어난 두 사건(I)은 별도 순번이 있어 순서를 확인했다고 가정했습니다. 순번이 없거나 시계가 어긋나면 순서를 보류하세요. 10분은 업무 가정입니다. 정상 작업의 지연 분포를 보고 경계를 다시 시험합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/08-event-link/run2/observations.csv)

2026년 12월 19일 확인. AU-6과 SI-4는 기록 검토와 감시를, AU-8은 시각 기록을 다룹니다. 같은 작업에서 권한 변경 후 0분부터 10분까지를 연결하는 조건은 실습용입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-6, AU-8, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
