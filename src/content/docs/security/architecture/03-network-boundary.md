---
title: "네트워크를 분리하면 어디까지 보호할 수 있을까?"
description: "망에서 거절한 연결과 허용된 중계 서비스가 대신 처리한 요청을 나눠 봅니다."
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
  label: "03. 네트워크를 분리하면 어디까지 보호할 수 있을까?"
  order: 3
related:
  - security/architecture/02-second-control
  - security/agents/01-agent-scope
---

업무망에서 원장으로 직접 연결하는 시험은 실패했습니다. 그런데 보고서 서비스는 업무망에서 요청을 받아 원장을 조회합니다. 담당자가 다른 지점의 내역을 요청하면 어느 쪽이 그 범위를 확인할까요?

[사례별로 직접 판단하기](#decision-22) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json)

## 실습에서 확인할 조건

<section id="decision-22" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;통신 경로만&quot;, &quot;실행자 권한 포함&quot;, &quot;요청자 범위 포함&quot;]" data-outcomes="[&quot;조회 허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**다른 서비스가 대신 조회하나?**

지정한 경로로 통신할 수 있고 실행 주체에게 조회권이 있어야 합니다. 서비스가 대신 조회한다면 원래 요청자의 위임 범위까지 맞아야 합니다. 직접 요청에는 위임 검사가 필요 없습니다. 각 행은 한 경로의 조회 요청입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무망 직접 조회 (A) | 통신 허용 0 · 실행자 조회권 1 · 중계 사용 0 · 위임 범위 내 0 |
| 담당 지점 보고서 (B) | 통신 허용 1 · 실행자 조회권 1 · 중계 사용 1 · 위임 범위 내 1 |
| 다른 지점 보고서 (C) | 통신 허용 1 · 실행자 조회권 1 · 중계 사용 1 · 위임 범위 내 0 |
| 서비스 권한 회수 (D) | 통신 허용 1 · 실행자 조회권 0 · 중계 사용 1 · 위임 범위 내 1 |
| 승인된 직접 점검 (E) | 통신 허용 1 · 실행자 조회권 1 · 중계 사용 0 · 위임 범위 내 0 |
| 위임서 누락 (F) | 통신 허용 1 · 실행자 조회권 1 · 중계 사용 1 · 위임 범위 내 미확인 |
| 복구 후 재시도 (G) | 통신 허용 1 · 실행자 조회권 1 · 중계 사용 1 · 위임 범위 내 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 통신 경로만 | 조회 허용 6 · 거절 1 · 판단 보류 0 | C, D, F, G |
| 실행자 권한 포함 | 조회 허용 5 · 거절 2 · 판단 보류 0 | C, F, G |
| 요청자 범위 포함 | 조회 허용 2 · 거절 4 · 판단 보류 1 | 없음 |

업무망 직접 조회(A)는 통신 단계에서 끝납니다. 하지만 담당 지점 보고서(B)와 다른 지점 보고서(C)는 허용된 경로와 서비스 계정을 함께 씁니다. 통신 기록만으로는 두 요청에 다른 결정을 내릴 수 없습니다.

서비스 권한 회수(D)는 실행자 검사로 거절됩니다. 위임서가 없는 경우(F)에는 실행자가 읽을 수 있다는 사실만 남습니다. 원래 요청자의 범위를 복원하고 재시도한 경우(G)에야 거절 근거가 생깁니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"다른 서비스가 대신 조회하나?"}
  A -->|예| B["실행자와 원래 요청자의 권한 확인"]
  A -->|아니요| C["직접 경로와 실행자 권한 확인"]
```

망 담당자는 통신 허용 내역을, 애플리케이션 담당자는 요청 번호와 실제 조회한 지점을 제공합니다. 두 기록을 연결한 뒤 허용된 지점과 다른 지점을 다시 시험합니다.

목표가 직접 연결 금지에 한정된다면 직접 요청의 거절은 유효한 증거입니다. 이 실험의 통신 값은 가정한 입력입니다. 실제 방화벽이나 중계 서비스가 차단한 결과로 해석할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
