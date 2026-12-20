---
title: "AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?"
description: "실행을 중지한 뒤 대기열과 위임 권한, 외부에서 끝난 변경까지 확인합니다."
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
  label: "06. AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?"
  order: 6
related:
  - security/agents/05-trace-outcomes
  - security/identity/01-account-cutoff
---

에이전트 실행 창에는 중지됐다고 표시됩니다. 예약 발송은 10분 뒤이고, 그 전에 제출한 변경 한 건은 외부 시스템이 이미 처리했습니다. 대응 담당자는 어떤 상태까지 확인하고 사건을 닫아야 할까요?

[사례별로 직접 판단하기](#decision-34) · [추가 실습](#recheck-34) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-34" data-reasons="{&quot;A&quot;:&quot;실행 전에 취소했고 대기 작업과 외부 결과까지 확인했습니다.&quot;,&quot;B&quot;:&quot;예약 발송이 남아 있습니다. 예약을 취소하고 외부 처리 결과를 다시 확인하세요.&quot;,&quot;C&quot;:&quot;위임 권한이 남았습니다. 회수한 뒤 다시 확인하세요.&quot;,&quot;D&quot;:&quot;외부에 반영된 변경이 남았습니다. 정정하거나 책임자의 위험 수용을 확인하세요.&quot;,&quot;E&quot;:&quot;수신 기록을 복구해 실제로 처리됐는지 확인하세요.&quot;,&quot;F&quot;:&quot;외부 결과를 다시 조회해 정정을 확인했습니다.&quot;,&quot;G&quot;:&quot;실행이 재개됐습니다. 자동 재시작을 확인하고 새 작업을 중단하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;중지 표시&quot;, &quot;대기열과 권한&quot;, &quot;외부 결과 포함&quot;]" data-outcomes="[&quot;종결&quot;, &quot;대응 계속&quot;, &quot;판단 보류&quot;]" data-start="1">

**실행과 예약이 멈추고 권한 회수와 외부 처리 결과까지 확인했는가?**

첫 실습에서는 진행 중인 작업과 재시도가 없다고 가정합니다. 실행 중지, 빈 대기열, 위임 권한 회수를 확인한 뒤 외부 시스템의 실제 처리 결과를 대조합니다. 잘못된 변경을 정정했거나 책임자가 남은 위험을 수용해야 해당 작업을 종결합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 실행 전 취소 완료 (A) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 예약 발송 남음 (B) | 실행 중지 예 · 대기열 비움 아니요 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 위임 권한 유효 (C) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 아니요 · 외부 결과 확인 완료 예 |
| 이미 반영된 변경 (D) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 아니요 |
| 수신 응답 유실 (E) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 처리 결과 미확인 |
| 정정 후 재확인 (F) | 실행 중지 예 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |
| 자동 재시작 (G) | 실행 중지 아니요 · 대기열 비움 예 · 권한 회수 예 · 외부 결과 확인 완료 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 중지 후에도 남은 예약과 외부 변경

실행 기록 일곱 건 중 중지 표시가 있는 여섯 건을 먼저 보세요. 예약 작업과 위임 권한을 정리한 뒤에도 외부 결과를 따로 확인해야 합니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 중지 표시 | 종결 6 · 대응 계속 1 · 판단 보류 0 | B, C, D, E |
| 대기열과 권한 | 종결 4 · 대응 계속 3 · 판단 보류 0 | D, E |
| 외부 결과 포함 | 종결 2 · 대응 계속 4 · 판단 보류 1 | 없음 |

중지된 여섯 건 중 B에는 예약 발송이, C에는 사용할 수 있는 위임 권한이 남았습니다. 이 둘을 확인하면 종결 후보가 네 건으로 줄어듭니다. 그 안에 외부 변경이 남은 D와 결과를 모르는 E가 들어 있습니다.

실행 전에 취소한 A와 정정을 끝낸 F는 최종 표시가 같습니다. F의 이력에는 이미 일어난 변경과 이를 바로잡은 거래가 모두 있어야 합니다. 응답이 사라진 E를 재시도하면 같은 변경이 두 번 반영될 수 있습니다.

## 추가 실습 · 대기열이 비었는데 작업이 끝나지 않았다면

<section id="recheck-34" data-recheck="{&quot;methods&quot;:[&quot;대기열과 보이는 결과&quot;,&quot;접수한 작업 전수 대조&quot;],&quot;outcomes&quot;:[&quot;정리 완료&quot;,&quot;대응 계속&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;실행 전 취소&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;실행 전에 취소한 기록이 있습니다.&quot;,&quot;reference&quot;:&quot;정리 완료&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;작업자가 가져간 직후&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;판정 시점 뒤에 작업자가 변경을 반영했습니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;뒤늦게 반영&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;이미 반영한 변경을 정정해야 합니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;정정 완료&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;정정한 뒤 다시 확인했습니다.&quot;,&quot;reference&quot;:&quot;정리 완료&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;재시도 예약 남음&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;정정했어도 재시도 예약이 남았습니다.&quot;,&quot;reference&quot;:&quot;대응 계속&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;응답 기록 유실&quot;,&quot;inputs&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;접수한 번호에 대응하는 수신 기록을 찾을 수 없습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음&quot;,&quot;target&quot;:&quot;?&quot;}},&quot;start&quot;:&quot;B&quot;}">

작업 한 건을 로컬 대기열에 넣었습니다. 각 확인 시점에 새 접수는 중단했고 위임은 회수한 상태로 가정합니다. 첫 기준은 빈 대기열과 보이는 결과만 봅니다. 다음은 접수 번호별 결과가 모두 확인되고 진행 중인 작업과 재시도 예약이 없어야 정리 완료로 봅니다.

추가 시험 6건입니다. 사례 번호는 A부터 다시 시작합니다.

**대기열과 보이는 결과 → 접수한 작업 전수 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 실행 전 취소 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 취소 | 정리 완료 → 정리 완료 |
| B · 작업자가 가져간 직후 | 대기열 0건 · 실행 중 1 · 재시도 예약 0 · 확인한 결과 없음 | 정리 완료 → 대응 계속 |
| C · 뒤늦게 반영 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 미정정 | 대응 계속 → 대응 계속 |
| D · 정정 완료 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 정정 | 정리 완료 → 정리 완료 |
| E · 재시도 예약 남음 | 대기열 0건 · 실행 중 0 · 재시도 예약 1 · 확인한 결과 정정 | 정리 완료 → 대응 계속 |
| F · 응답 기록 유실 | 대기열 0건 · 실행 중 0 · 재시도 예약 0 · 확인한 결과 없음 | 정리 완료 → 판단 보류 |

</details>

</section>

B에서는 작업자가 요청을 가져간 다음 실행을 잠시 멈췄습니다. 대기열은 이미 0건이었습니다. 이때 첫 기준은 완료로 판정했습니다. 작업자를 다시 진행시키자 그제야 로컬 원장에 변경이 남았습니다. E는 정정을 마쳐도 재시도가 남았고 F는 수신 결과를 확인할 수 없었습니다.

전체 대조에서는 실행 전 취소한 A와 정정을 확인한 D만 정리 완료입니다. 외부 시스템과 권한 회수는 모사했습니다. 담당자는 지연 응답을 다시 확인하고 개별 작업의 정리와 사고 전체의 종결 승인을 구분합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="실행 번호로 진행 중인 작업과 예약, 재시도, 외부 반영 및 정정 내역을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**대기열이 비어 있어도 이미 꺼내 간 작업은 계속 실행될 수 있습니다.**

로컬 시험에서 대기열이 비었을 때 작업자는 이미 요청을 가지고 있었습니다. 멈춰 있던 작업자가 처리를 재개한 뒤에야 원장에 변경이 남았습니다.

대응 담당자는 새 요청을 막고 실행 번호별로 예약 작업, 재시도와 외부 처리 결과를 확인하세요. 되돌릴 수 있다면 정정 결과까지 대조하고, 되돌릴 수 없다면 남은 영향과 책임자의 결정을 기록하세요.

예약 시각이 지난 뒤 외부 시스템에서 뒤늦은 처리가 확인되면 같은 사건을 다시 여세요. 중지 화면을 확인한 시각도 남겨야 그 사이의 영향을 계산할 수 있습니다.

</aside>

```mermaid
flowchart TD
  A{"접수를 막고 실행을 멈추고 권한을 회수했나?"} -->|예| D
  A -->|아니요| A2["대응 계속"]
  A -->|미확인| A3["중지와 회수 이력 확인"]
  D{"진행 중인 작업과 대기·재시도 예약이 모두 사라졌나?"} -->|예| G
  D -->|아니요| D2["잔여 작업 중지 후 다시 확인"]
  D -->|미확인| D3["처리 이력 복구"]
  G{"모든 외부 결과와 정정 또는 위험 수용을 확인했나?"} -->|예| G1["업무 담당자가 해당 작업 종결 검토"]
  G -->|아니요| G2["외부 조치 계속"]
  G -->|미확인| G3["응답이 없는 작업의 결과 재조회"]
```

대응 담당자는 새 요청을 막고 실행 번호에 연결된 예약과 재시도를 찾습니다. 위임 권한을 회수한 뒤 외부 시스템의 거래 번호로 실제 결과를 조회합니다. 정정 권한자의 조치가 끝나면 다시 조회하고 자동 재시작 여부도 확인합니다.

이미 읽은 메일처럼 되돌릴 수 없는 결과도 있습니다. 이때는 남은 영향을 명시하고 책임자의 수용 여부를 남깁니다. 첫 표는 가상의 상태 기록을 비교하며 특정 에이전트 제품의 중지 동작을 보장하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run2/observations.csv)

2026년 12월 19일 확인. IR-4와 AU-6은 사고 대응과 기록 검토를, AC-3.8은 권한 회수를 다룹니다. 예약 작업과 외부 처리 결과까지 확인하는 종결 조건은 이 실습의 업무 절차입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, AC-3.8, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/34/trial.py) · [Python 3.12 · Queue.task_done](https://docs.python.org/3.12/library/queue.html#queue.Queue.task_done)
