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
  label: "03. 망 분리와 지점별 조회권"
  order: 3
related:
  - security/architecture/02-second-control
  - security/agents/01-agent-scope
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-27'
---

업무망에서 원장에 직접 연결할 수 없는 직원도 보고서 서비스를 통해 자기 지점의 내역을 볼 수 있습니다. 같은 직원이 다른 지점의 보고서를 요청하면 어디서 막아야 할까요? 직접 연결을 차단한 기록만으로 두 지점의 자료가 구분되는지 알 수 있을까요?

[사례별로 직접 판단하기](#decision-22) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 이 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-22" data-reasons="{&quot;A&quot;:&quot;실행자에게 조회권이 있어도 직접 통신할 수 없습니다.&quot;,&quot;B&quot;:&quot;서비스와 요청자 모두 담당 지점 자료에 접근할 수 있습니다.&quot;,&quot;C&quot;:&quot;서비스는 조회할 수 있지만 요청자가 다른 지점까지 위임하지 않았습니다.&quot;,&quot;D&quot;:&quot;중계 서비스의 조회 권한이 회수됐습니다.&quot;,&quot;E&quot;:&quot;직접 조회에 필요한 통신과 읽기 권한을 확인했습니다.&quot;,&quot;F&quot;:&quot;원래 요청자가 위임한 범위를 먼저 확인하세요.&quot;,&quot;G&quot;:&quot;복구한 위임서의 범위를 벗어납니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;통신 경로만&quot;, &quot;실행자 권한 포함&quot;, &quot;요청자 범위 포함&quot;]" data-outcomes="[&quot;조회 허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**원장을 읽는 계정과 보고서를 요청한 사람은 누구인가?**

먼저 통신 경로와 원장을 읽는 계정의 조회권을 확인합니다. 표의 ‘실행자’는 그 계정입니다. 서비스가 대신 읽을 때는 요청자가 위임한 범위에 해당 지점이 들어가는지도 확인합니다. 이 실습에서 직접 조회는 위임을 쓰지 않으므로 마지막 칸의 ‘아니요’는 판정에 쓰지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무망 직접 조회 (A) | 통신 허용 아니요 · 실행자 조회권 있음 · 서비스가 대신 조회 아니요 · 위임 범위 내 아니요 |
| 담당 지점 보고서 (B) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 예 |
| 다른 지점 보고서 (C) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 아니요 |
| 서비스 계정 확인 (D) | 통신 허용 예 · 실행자 조회권 없음 · 서비스가 대신 조회 예 · 위임 범위 내 예 |
| 직접 점검 (E) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 아니요 · 위임 범위 내 아니요 |
| 위임 내역 확인 (F) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 미확인 |
| 복구 후 재시도 (G) | 통신 허용 예 · 실행자 조회권 있음 · 서비스가 대신 조회 예 · 위임 범위 내 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 같은 보고서 경로에서 달라지는 지점 권한

담당 지점(B)과 다른 지점(C)의 보고서를 비교하세요. 두 요청 모두 같은 경로를 쓰고 서비스 계정에 조회권이 있습니다. 네 입력 중 위임 범위만 다릅니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 통신 경로만 | 조회 허용 6 · 거절 1 · 판단 보류 0 | C, D, F, G |
| 실행자 권한 포함 | 조회 허용 5 · 거절 2 · 판단 보류 0 | C, F, G |
| 요청자 범위 포함 | 조회 허용 2 · 거절 4 · 판단 보류 1 | 없음 |

직접 조회 두 건은 통신 경로에서 갈립니다. 업무망에서 온 A는 막히고 승인된 경로를 쓰는 E는 통과합니다. 실행자 조회권까지 보면 권한이 회수된 서비스의 요청(D)도 거절합니다. 그래도 B와 C는 모두 허용됩니다.

세 번째 기준은 두 보고서 중 담당 지점(B)만 허용하고 다른 지점(C)은 거절합니다. 위임 기록을 찾지 못한 F는 보류합니다. 기록을 복구한 뒤 범위 밖임을 확인한 재시도 G는 거절합니다. C와 G의 입력은 같습니다. 이 표는 재시도 과정을 추적하지 않습니다.

### 거절 뒤 도착한 보고서

가상 보고서 서비스에서 조회 12건을 두 방식으로 처리했습니다. 한쪽은 경로만 확인했고 다른 쪽은 아래 도식의 순서대로 권한까지 확인했습니다. 판정뿐 아니라 생성한 행, 즉시 반환한 행, 늦게 도착한 행도 미리 정한 업무 기준과 대조했습니다.

경로만 확인했을 때 판정이 어긋난 시도는 7건이었고 응답까지 대조하면 8건이었습니다. R2.1에서는 다른 지점의 자료를 요청하자 서비스가 그 지점의 행을 반환했습니다. 도식 순서로 확인하자 위임 기록이 없는 R3.1은 보류되고 기록을 복구한 R3.2는 범위 밖이라 거절됐습니다. 예약 뒤 조회권을 회수한 R4.2와 재위임 뒤 범위가 달라진 것으로 가정한 R8.2도 거절됐습니다.

순서대로 확인한 12건은 판정이 모두 맞았지만 두 응답이 업무 기준과 달랐습니다. 시험에서 응답을 일부러 늦추거나 반환 지점을 바꿨습니다.

- R5.2에서는 새 조회를 거절했지만 권한 회수 전에 R5.1에서 만든 보고서가 뒤늦게 도착했습니다.
- R6.1에서는 담당 지점 조회를 허용한 뒤 다른 지점의 행을 반환했습니다. 건수는 예상과 같은 한 건이었습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="보고서 요청 번호로 사용자와 조회 지점을 연결하고 반환된 자료의 범위를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**원장에 직접 연결하지 못해도 보고서 서비스를 통해 다른 지점의 자료가 나갈 수 있습니다.** 직접 연결을 막은 기록만으로는 지점별 접근이 제한됐다고 볼 수 없습니다.

먼저 같은 직원이 요청한 두 보고서의 실제 응답을 대조하세요. 실습에서는 같은 서비스 계정이 원장을 읽지만 담당 지점(B)의 자료만 반환하고 다른 지점(C)의 요청은 거절해야 합니다. 둘 다 거절하면 정상 업무도 막힌 것이어서 지점 제한이 제대로 작동했다는 증거가 되지 않습니다.

요청 번호별로 최초 요청자, 허용된 지점, 요청한 지점과 반환된 행을 맞춰 보세요. 거절된 요청에도 이전 시도의 자료가 뒤늦게 도착할 수 있습니다. 응답이나 위임 기록이 빠졌다면 기록을 복구한 뒤 두 요청을 다시 시험하세요.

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

망 담당자는 허용한 경로를 확인하고, 애플리케이션 담당자는 원장을 읽기 직전에 요청자의 현재 권한과 서비스에 위임한 지점을 대조합니다. 재시도나 예약 실행 때도 다시 확인합니다. 다른 지점 자료가 한 건이라도 반환되면 해당 조회를 중단하고 범위 검사를 고친 뒤 두 지점을 다시 시험합니다.

이전 시도에서 만든 보고서가 배달 대기 중인지 확인하세요. 이미 전달됐다면 수신자와 복사본의 범위를 확인하고 업무 책임자가 남은 위험과 재개 여부를 판단합니다.

직접 연결 금지만 목표라면 해당 경로의 차단 기록이 근거가 됩니다. 실습에서는 통신 허용 여부와 권한 변화를 입력으로 줬습니다. 실제 방화벽 동작이나 전송된 복사본의 회수는 시험하지 않았습니다.

기본 7건에서는 세 번째 판정식과 도식 순서의 결과가 같았습니다. 추가한 세 조건 중 두 건에서 달랐습니다. H는 중계 여부를 몰라도 위임 범위 안이라 판정식이 허용했습니다. I는 통신 허용 여부를 몰라도 위임 범위 밖이라 거절했습니다. 도식 순서로 확인하면 앞 단계에서 정보가 부족해 둘 다 보류합니다. 승인된 직접 조회 J는 위임 기록이 없어도 두 방식 모두 허용했습니다.

## 실험 기록과 근거

기본 실습은 Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 회차마다 합성 사례 7건에 세 기준을 적용해 판정 21개를 기록했습니다. 두 CSV는 바이트 단위로 일치했습니다. 작성자가 입력과 기대 판정을 함께 정했으므로 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/22-network-boundary/run2/observations.csv)

추가 시험은 macOS arm64에서 Python 3.15.0과 SQLite 3.54.0을 사용했습니다. 두 회차의 기록은 바이트 단위로 같았습니다. 같은 요청의 재시도도 한 번의 시도로 셌습니다. 의도적으로 넣은 오류를 포함해 사전 예상과 다른 결과가 한 건이라도 나오면 해당 결론을 보류합니다. 이 사례로 운영 환경의 오류율을 추정할 수 없습니다.

[추가 시험 계획](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.ko.md) · [영문 계획서](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/PLAN.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run.py) · [사전 기대값](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/expected.json) · [추가 1회 원본](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run1/capture.json) · [추가 2회 원본](https://github.com/Munsik/engineering-notes/blob/d7d4045fe87081fad2fb7f83f8c5455f5c413a65/labs/security/architecture/03-04-outcomes/run2/capture.json)

2026년 12월 19일 확인. SC-7은 경계에서의 통신 관리, AC-3은 승인된 접근 권한의 집행, AC-4는 정보 흐름의 통제를 다룹니다. 최초 요청자의 지점별 위임 범위를 대조하는 절차는 이 사례에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, AC-3, AC-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
