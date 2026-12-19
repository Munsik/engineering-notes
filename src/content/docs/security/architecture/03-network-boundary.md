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

[사례별로 직접 판단하기](#decision-22) · [핵심 판단](#key-takeaway) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json)

## 실습에서 확인할 조건

<section id="decision-22" data-reasons="{&quot;A&quot;:&quot;실행자에게 조회권이 있어도 직접 통신할 수 없습니다.&quot;,&quot;B&quot;:&quot;서비스와 요청자 모두 담당 지점 자료에 접근할 수 있습니다.&quot;,&quot;C&quot;:&quot;서비스는 조회할 수 있지만 요청자가 다른 지점까지 위임하지 않았습니다.&quot;,&quot;D&quot;:&quot;중계 서비스의 조회 권한이 회수됐습니다.&quot;,&quot;E&quot;:&quot;직접 조회에 필요한 통신과 읽기 권한을 확인했습니다.&quot;,&quot;F&quot;:&quot;원래 요청자가 위임한 범위를 먼저 확인하세요.&quot;,&quot;G&quot;:&quot;복구한 위임서의 범위를 벗어납니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;통신 경로만&quot;, &quot;실행자 권한 포함&quot;, &quot;요청자 범위 포함&quot;]" data-outcomes="[&quot;조회 허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**다른 서비스가 대신 조회하나?**

먼저 통신이 허용되는지, 실제로 자료를 읽는 계정에 조회 권한이 있는지 확인합니다. 보고서 서비스가 대신 읽는 경우에는 처음 요청한 사람의 위임 범위도 확인합니다. 직접 조회할 때는 이 단계가 필요 없습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무망 직접 조회 (A) | 통신 허용 아니요 · 실행자 조회권 있음 · 서비스가 대신 조회 아니요 · 위임 범위 내 아니요 |
| 담당 지점 보고서 (B) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 예 |
| 다른 지점 보고서 (C) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 아니요 |
| 서비스 권한 회수 (D) | 통신 허용 예 · 실행자 조회권 없음 · 서비스가 대신 조회 예 · 위임 범위 내 예 |
| 승인된 직접 점검 (E) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 아니요 · 위임 범위 내 아니요 |
| 위임서 누락 (F) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 미확인 |
| 복구 후 재시도 (G) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 같은 보고서 경로에서 달라지는 지점 권한

일곱 요청 중 B와 C는 같은 서비스가 원장을 읽습니다. 최초 요청자에게 해당 지점을 조회할 권한이 있는지만 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 통신 경로만 | 조회 허용 6 · 거절 1 · 판단 보류 0 | C, D, F, G |
| 실행자 권한 포함 | 조회 허용 5 · 거절 2 · 판단 보류 0 | C, F, G |
| 요청자 범위 포함 | 조회 허용 2 · 거절 4 · 판단 보류 1 | 없음 |

업무망 직접 조회(A)는 통신 단계에서 끝납니다. 하지만 담당 지점 보고서(B)와 다른 지점 보고서(C)는 허용된 경로와 서비스 계정을 함께 씁니다. 통신 기록만으로는 두 요청에 다른 결정을 내릴 수 없습니다.

서비스 권한 회수(D)는 실행자 검사로 거절됩니다. 위임서가 없는 경우(F)에는 실행자가 읽을 수 있다는 사실만 남습니다. 원래 요청자의 범위를 복원하고 재시도한 경우(G)에야 거절 근거가 생깁니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="보고서 요청 번호로 사용자와 조회 지점을 연결하고 반환된 자료의 범위를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**망 분리 후에는 허용된 보고서 서비스로 다른 지점의 자료까지 읽을 수 있는지 시험하세요.**

실습에서 직접 연결은 막혔습니다. 담당 지점과 다른 지점의 보고서 요청은 같은 서비스 계정과 같은 경로를 썼습니다.

애플리케이션 담당자는 요청 번호로 최초 요청자와 조회 지점을 연결하세요. 직접 연결 금지만 확인한다면 통신 거절로 충분하지만, 지점 간 열람 제한을 확인하려면 담당 지점의 자료만 반환되고 다른 지점 요청은 거절되는지 확인하세요.

같은 요청자로 지점만 바꿔 두 번 조회하세요. 두 요청이 모두 거절됐다면 정상 업무까지 막혔으므로 지점 구분이 작동했는지는 아직 알 수 없습니다.

</aside>

```mermaid
flowchart TD
  A{"통신이 허용되고 실행자에게 조회권이 있나?"} -->|예| D
  A -->|아니요| A2["조회 거절"]
  A -->|미확인| A3["보류하고 통신 기록과 계정 확인"]
  D{"서비스가 대신 조회하나?"} -->|예| G
  D -->|아니요| D2["직접 조회 허용"]
  D -->|미확인| D3["보류하고 요청 경로 확인"]
  G{"원래 요청자의 위임 범위 안인가?"} -->|예| G1["해당 지점 조회 허용"]
  G -->|아니요| G2["범위 밖 조회 거절"]
  G -->|미확인| G3["보류하고 위임서 복구"]
```

망 담당자는 통신 허용 내역을, 애플리케이션 담당자는 요청 번호와 실제 조회한 지점을 제공합니다. 두 기록을 연결한 뒤 허용된 지점과 다른 지점을 다시 시험합니다.

목표가 직접 연결 금지에 한정된다면 직접 요청의 거절은 유효한 증거입니다. 이 실험의 통신 값은 가정한 입력입니다. 실제 방화벽이나 중계 서비스가 차단한 결과로 해석할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

2026년 12월 19일 확인. SC-7의 통신 경계와 AC-3의 접근 권한, AC-4의 정보 흐름을 구분합니다. 이 사례는 서비스가 대신 조회할 때 원래 요청자의 지점 범위도 확인합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
