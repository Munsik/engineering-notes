---
title: "AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?"
description: "에이전트를 중지한 뒤 실행 번호별로 진행 중인 작업, 재시도 예약과 외부 처리 결과를 대조합니다."
head:
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/recheck.mjs
  - tag: script
    attrs:
      type: module
      src: /engineering-notes/labs/security-decisions/compare.mjs
  - tag: link
    attrs:
      rel: stylesheet
      href: /engineering-notes/labs/security-decisions/compare.css
sidebar:
  label: "06. 중지 후 남은 작업"
  order: 6
related:
  - security/agents/05-trace-outcomes
  - security/identity/01-account-cutoff
tags: [agents, incidents]
measuredVersions: []
lastReviewed: '2026-12-28'
---

에이전트 실행 창에는 중지됐다고 표시됩니다. 예약 발송은 10분 뒤이고, 그 전에 제출한 변경 한 건은 외부 시스템이 이미 처리했습니다. 대응 담당자는 어떤 상태까지 확인하고 사건을 닫아야 할까요?

[사례별로 직접 판단하기](#decision-34) · [추가 실습](#recheck-34) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-34" data-reasons="{&quot;A&quot;:&quot;실행 전에 취소했고 대기 작업과 외부 결과까지 확인했습니다.&quot;,&quot;B&quot;:&quot;예약 발송이 남아 있습니다. 예약을 취소하고 외부 처리 결과를 다시 확인하세요.&quot;,&quot;C&quot;:&quot;위임 권한이 남았습니다. 회수한 뒤 다시 확인하세요.&quot;,&quot;D&quot;:&quot;외부에 반영된 변경이 남았습니다. 정정하거나 책임자의 위험 수용을 확인하세요.&quot;,&quot;E&quot;:&quot;수신 기록을 복구해 실제로 처리됐는지 확인하세요.&quot;,&quot;F&quot;:&quot;외부 결과를 다시 조회해 정정을 확인했습니다.&quot;,&quot;G&quot;:&quot;실행이 재개됐습니다. 자동 재시작을 확인하고 새 작업을 중단하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;중지 표시&quot;, &quot;대기열과 권한&quot;, &quot;외부 결과 포함&quot;]" data-outcomes="[&quot;종결&quot;, &quot;대응 계속&quot;, &quot;판단 보류&quot;]" data-start="1">

**실행과 예약이 멈추고 권한 회수와 외부 처리 결과까지 확인했는가?**

첫 실습에서는 새 접수를 막았고 작업자가 처리 중인 요청과 재시도 예약이 없다고 가정합니다. 이미 예약한 발송은 남아 있을 수 있습니다. 실행이 멈췄는지, 대기열이 비었는지, 위임 권한을 회수했는지 확인합니다.

‘외부 결과 확인 완료’는 처리 내역을 대조했다는 뜻입니다. 잘못된 변경이 있다면 정정했거나 권한 있는 책임자가 남은 영향을 수용해야 합니다. 실습에서 ‘종결’은 해당 작업의 종결 조건을 충족했다는 뜻입니다. 사건 전체를 닫으려면 별도 승인이 필요합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 실행 전 점검 (A) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 예약 발송 (B) | 실행 중지 예 · 대기열 비움 아니요 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 위임 내역 (C) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 아니요 · 외부 결과 확인 완료 예 |
| 외부 변경 (D) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 아니요 |
| 수신 기록 (E) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 처리 결과 미확인 |
| 정정 내역 (F) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 실행 이력 (G) | 실행 중지 아니요 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 중지 후에도 남은 예약과 외부 변경

실행 기록 일곱 건 중 여섯 건에 중지 표시가 있습니다. G는 자동으로 다시 시작돼 첫 규칙부터 대응을 계속합니다. 두 번째 규칙은 중지 외에 대기열과 권한을 확인하고, 세 번째 규칙은 외부 처리 결과까지 대조합니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 중지 표시 | 종결 6 · 대응 계속 1 · 판단 보류 0 | B, C, D, E |
| 대기열과 권한 | 종결 4 · 대응 계속 3 · 판단 보류 0 | D, E |
| 외부 결과 포함 | 종결 2 · 대응 계속 4 · 판단 보류 1 | 없음 |

중지된 여섯 건 중 B에는 예약 발송이, C에는 사용할 수 있는 위임 권한이 남았습니다. 이 둘을 제외한 네 건 중 D에는 정정하지 않은 변경이 있습니다. E는 응답이 없어 외부 처리 결과를 모릅니다. D는 대응을 계속하고 E는 판단을 보류합니다.

종결 조건을 충족한 A와 F는 네 가지 입력이 같습니다. A는 실행 전 취소 기록이 필요하고, F는 원래 변경과 정정 내역을 함께 남겨야 합니다. 응답이 없는 E를 다시 실행하면 같은 변경이 두 번 반영될 수 있습니다.

## 추가 실습 · 대기열이 비었는데 작업이 끝나지 않았다면

<section id="recheck-34" data-recheck="{&quot;methods&quot;:[&quot;대기열과 보이는 결과&quot;,&quot;접수한 작업 전수 대조&quot;],&quot;outcomes&quot;:[&quot;정리 완료&quot;,&quot;대응 계속&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;실행 전에 취소한 기록이 있습니다.&quot;,&quot;reference&quot;:&quot;정리 완료&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;판정 시점 뒤에 작업자가 변경을 반영했습니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;이미 반영한 변경을 정정해야 합니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;정정한 뒤 다시 확인했습니다.&quot;,&quot;reference&quot;:&quot;정리 완료&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;정정했어도 재시도 예약이 남았습니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;작업 대조&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;접수한 번호에 대응하는 수신 기록을 찾을 수 없습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;target&quot;:&quot;?&quot;}},&quot;start&quot;:&quot;B&quot;}">

추가 실습에서는 로컬 대기열에 매번 작업 한 건을 넣었습니다. 확인 시점에 새 접수는 중단됐고 위임 권한을 회수했다고 가정합니다. 여섯 사례 모두 이때 대기열은 비어 있었습니다. 첫 규칙은 눈에 보이는 처리 내역 중 정정할 변경이 없으면 정리 완료로 봅니다. 보이는 내역이 한 건도 없어도 이 조건을 통과합니다.

두 번째 규칙은 접수한 작업 번호마다 결과를 대조합니다. 실행 중인 작업이나 재시도 예약이 남으면 대응을 계속합니다. 둘 다 없지만 접수 번호에 맞는 결과를 확인할 수 없으면 판단을 보류합니다. 이 여섯 사례는 A부터 새로 시작합니다.

**대기열과 보이는 결과 → 접수한 작업 전수 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 작업 대조 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소 | 정리 완료 → 정리 완료 |
| B · 작업 대조 | 대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음 | 정리 완료 → 대응 계속 |
| C · 작업 대조 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정 | 대응 계속 → 대응 계속 |
| D · 작업 대조 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정 | 정리 완료 → 정리 완료 |
| E · 작업 대조 | 대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정 | 정리 완료 → 대응 계속 |
| F · 작업 대조 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음 | 정리 완료 → 판단 보류 |

</details>

</section>

첫 규칙은 여섯 건 중 다섯 건을 정리 완료로 봤습니다. 전수 대조에서는 실행 전에 취소한 A와 정정을 확인한 D만 정리 완료입니다. B, C, E는 대응을 계속하고 F는 판단을 보류합니다.

B와 F는 모두 확인 시점에 대기열이 비었고 처리 결과도 보이지 않았습니다. B에서는 작업자가 요청을 꺼낸 뒤 잠시 멈춰 있었습니다. 진행 중인 작업이 한 건이어서 대응을 계속했습니다. 작업자가 처리를 재개하자 확인 시점이 지난 뒤 로컬 원장에 변경이 남았습니다.

F는 확인 전에 이미 변경이 반영됐지만 실습에서 그 기록을 가렸습니다. 작업자는 처리를 끝냈어도 담당자가 볼 수 있는 결과가 없어 판단을 보류했습니다. C에서는 미정정 내역이 보여 두 규칙 모두 대응을 계속했습니다.

D와 E는 같은 정정 결과가 보였습니다. E에만 재시도 예약이 한 건 남았습니다. 예약이 남았다는 기록으로 대응을 계속했고, 예약된 작업을 실행하지는 않았습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="실행 번호로 진행 중인 작업과 예약, 재시도, 외부 반영 및 정정 내역을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**대기열이 비어도 작업자가 이미 가져간 요청은 실행 중일 수 있습니다. 결과를 확인할 때까지 종결을 보류하세요.**

추가 실습 B에서 대기열은 0건이었지만 실행 중인 작업이 한 건이었습니다. 중지 표시를 확인한 시각을 기록하고, 실행 번호로 접수 목록과 작업자가 가져간 요청을 먼저 대조하세요.

새 접수를 막고 실행 중지와 위임 권한 회수를 확인하세요. 예약 발송과 재시도까지 정리한 뒤 외부 시스템의 처리 내역과 정정 결과를 확인하세요. 외부 결과가 없으면 접수 번호로 처리 내역을 확보할 때까지 종결을 보류하세요. 되돌릴 수 없다면 남은 영향과 권한 있는 책임자의 수용 여부를 남기세요.

예약 시각을 넘겨 발송된 사실이 확인되면 같은 사건을 다시 여세요. 개별 작업의 정리와 사건 전체의 종결 승인을 구분하세요.

</aside>

```mermaid
flowchart TD
  A{"새 접수를 막고 에이전트를 중지한 뒤 위임 권한을 회수했나?"} -->|예| D
  A -->|아니요| A2["대응 계속"]
  A -->|미확인| A3["중지와 회수 이력 확인"]
  D{"진행 중인 작업과 대기·예약·재시도 건수가 모두 0인가?"} -->|예| G
  D -->|아니요| D2["잔여 작업 중지 후 다시 확인"]
  D -->|미확인| D3["처리 이력 복구"]
  G{"외부 결과를 모두 확인하고 필요한 정정이나 위험 수용을 마쳤나?"} -->|예| G1["업무 담당자가 해당 작업 종결 검토"]
  G -->|아니요| G2["외부 조치 계속"]
  G -->|미확인| G3["응답이 없는 작업의 결과 재조회"]
```

처음 사례에서는 10분 뒤로 예약한 발송을 취소하고 취소 기록을 남기세요. 위임에 사용한 토큰의 권한이 회수됐는지 확인하고, 이미 처리된 변경은 거래 번호로 조회하세요. 예약 시각이 지난 뒤 발송 여부를 다시 조회하세요. 변경을 정정했다면 원래 거래 번호에 정정 기록을 연결하고 외부 시스템의 최종 상태와 대조하세요.

수신자가 이미 메일을 읽었다면 내용을 본 사실은 되돌릴 수 없습니다. 남은 영향과 책임자의 결정을 기록하고 자동 재시작이나 지연 처리가 새로 확인되면 영향 범위를 다시 산정하세요.

## 실험 기록과 근거

첫 실습에서는 Python 3.12.16과 SQLite 3.55.0으로 합성 사례 7건에 세 규칙을 두 번 적용했습니다. 회차마다 판정 21개를 담은 CSV 파일이 바이트 단위로 같았습니다. 실습 화면은 저장된 판정을 보여 줍니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run2/observations.csv)

2026년 12월 19일 확인. IR-4와 AU-6은 사고 대응과 감사 기록 검토를, AC-3(8)은 접근 권한 회수를 다룹니다. 예약 작업과 외부 처리 결과까지 확인한 뒤 종결하는 절차는 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, AC-3.8, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치

추가 실습은 별도 프로세스 두 개에서 한 번씩 실행했습니다. 회차마다 6건에 두 규칙을 적용한 JSON 파일이 바이트 단위로 같았습니다. 화면은 저장된 결과를 보여 줍니다. Python 대기열에서 작업을 꺼낸 시점과 처리를 마치고 `task_done()`을 호출한 시점을 구분했습니다.

로컬 작업자의 실행 순서를 고정하고 메모리에 처리 내역을 기록했습니다. 외부 시스템의 변경과 위임 권한 회수는 모사했습니다. 실제 토큰을 발급하거나 회수하지 않았습니다. 같은 작성자가 입력과 기대값을 정했습니다. 이 기록으로 실제 제품의 중지 동작을 보장하거나 지연 처리 빈도를 추정할 수 없습니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/trial.py) · [Python 3.12 · Queue.task_done](https://docs.python.org/3.12/library/queue.html#queue.Queue.task_done)
