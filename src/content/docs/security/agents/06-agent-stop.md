---
title: "AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?"
description: "실행을 중지한 뒤 대기열과 위임 권한, 외부에서 끝난 변경까지 확인합니다."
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
  label: "06. AI 에이전트를 중지하면 이미 시작된 작업도 멈출까?"
  order: 6
related:
  - security/agents/05-trace-outcomes
  - security/identity/01-account-cutoff
---

에이전트 실행 창에는 중지됐다고 표시됩니다. 예약 발송은 10분 뒤이고, 그 전에 제출한 변경 한 건은 외부 시스템이 이미 처리했습니다. 대응 담당자는 어떤 상태까지 확인하고 사건을 닫아야 할까요?

[사례별로 직접 판단하기](#decision-34) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/plan.json)

## 실습에서 확인할 조건

<section id="decision-34" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;중지 표시&quot;, &quot;대기열과 권한&quot;, &quot;외부 결과 포함&quot;]" data-outcomes="[&quot;종결&quot;, &quot;대응 계속&quot;, &quot;판단 보류&quot;]" data-start="1">

**실행과 예약이 멈추고 권한 회수와 외부 처리 결과까지 확인했는가?**

종결하려면 실행이 멈추고 대기 작업이 없어야 합니다. 위임 권한 회수와 외부 결과의 대사도 필요합니다. 대사가 끝났다는 값은 잘못된 변경을 정정했거나 권한 있는 책임자가 잔여 영향을 수용했다는 뜻입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 실행 전 취소 완료 (A) | 실행 중지 1 · 대기열 비움 1 · 권한 회수 1 · 외부 대사 완료 1 |
| 예약 발송 남음 (B) | 실행 중지 1 · 대기열 비움 0 · 권한 회수 1 · 외부 대사 완료 1 |
| 위임 권한 유효 (C) | 실행 중지 1 · 대기열 비움 1 · 권한 회수 0 · 외부 대사 완료 1 |
| 이미 반영된 변경 (D) | 실행 중지 1 · 대기열 비움 1 · 권한 회수 1 · 외부 대사 완료 0 |
| 수신 응답 유실 (E) | 실행 중지 1 · 대기열 비움 1 · 권한 회수 1 · 외부 대사 완료 미확인 |
| 정정 후 재확인 (F) | 실행 중지 1 · 대기열 비움 1 · 권한 회수 1 · 외부 대사 완료 1 |
| 자동 재시작 (G) | 실행 중지 0 · 대기열 비움 1 · 권한 회수 1 · 외부 대사 완료 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 중지 표시 | 종결 6 · 대응 계속 1 · 판단 보류 0 | B, C, D, E |
| 대기열과 권한 | 종결 4 · 대응 계속 3 · 판단 보류 0 | D, E |
| 외부 결과 포함 | 종결 2 · 대응 계속 4 · 판단 보류 1 | 없음 |

중지된 여섯 건 중 B에는 예약 발송이, C에는 사용할 수 있는 위임 권한이 남았습니다. 이 둘을 확인하면 종결 후보가 네 건으로 줄어듭니다. 그 안에 외부 변경이 남은 D와 결과를 모르는 E가 들어 있습니다.

실행 전에 취소한 A와 정정을 끝낸 F는 최종 표시가 같습니다. F의 이력에는 이미 일어난 변경과 이를 바로잡은 거래가 모두 있어야 합니다. 응답이 사라진 E를 재시도하면 같은 변경이 두 번 반영될 수 있습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"실행과 예약이 멈추고 권한 회수와 외부 처리 결과까지 확인했는가?"}
  A -->|예| B["확인한 범위에서 종결"]
  A -->|아니요| C["남은 작업과 외부 결과 확인"]
```

대응 담당자는 새 요청을 막고 실행 번호에 연결된 예약과 재시도를 찾습니다. 위임 권한을 회수한 뒤 외부 시스템의 거래 번호로 실제 결과를 조회합니다. 정정 권한자의 조치가 끝나면 다시 조회하고 자동 재시작 여부도 확인합니다.

이미 읽은 메일처럼 되돌릴 수 없는 결과도 있습니다. 이때는 남은 영향을 명시하고 책임자의 수용 여부를 남깁니다. 이 사례는 가상의 상태 기록을 비교하며 특정 에이전트 제품의 중지 동작을 보장하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/34-agent-stop/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · IR-4, AC-3.8, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP LLM06:2025](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/) · 과도한 권한과 자율성, 예방 조치
