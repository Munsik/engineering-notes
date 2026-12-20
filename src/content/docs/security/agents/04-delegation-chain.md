---
title: "여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?"
description: "다음 에이전트에게 업무를 넘길 때 최초 위임과 재위임의 범위를 대조합니다."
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
  label: "04. 여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?"
  order: 4
related:
  - security/agents/01-agent-scope
  - security/agents/03-approval-drift
---

직원이 계약서 한 건의 요약을 맡겼습니다. 첫 에이전트가 문서 검색을 다른 에이전트에 넘겼습니다. 두 번째 에이전트가 부서 전체 문서를 읽을 수 있다면 이번 검색도 그 범위를 써도 될까요?

[사례별로 직접 판단하기](#decision-29) · [추가 실습](#recheck-29) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-29" data-reasons="{&quot;A&quot;:&quot;한 건의 조회가 최초 위임과 하위 업무에 모두 포함됩니다.&quot;,&quot;B&quot;:&quot;최초 요청은 계약 한 건으로 한정됩니다. 부서 전체를 검색할 수 없습니다.&quot;,&quot;C&quot;:&quot;검색 담당자가 맡은 업무에 발송은 없습니다.&quot;,&quot;D&quot;:&quot;최초 요청자가 재위임을 허용하지 않았습니다.&quot;,&quot;E&quot;:&quot;실행자의 권한이 회수됐습니다.&quot;,&quot;F&quot;:&quot;최초 요청 기록을 복원해야 범위를 확인할 수 있습니다.&quot;,&quot;G&quot;:&quot;복원한 최초 위임의 범위보다 넓습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;실행자만&quot;, &quot;마지막 위임만 추가&quot;, &quot;전체 범위 대조&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**최초 위임이 재위임까지 허용했나?**

첫 실습은 업무를 한 번 더 맡긴 경우입니다. 실행 권한이 있고, 처음 맡긴 일과 하위 작업의 범위에 모두 포함되며, 재위임도 허용돼야 합니다. 처음 요청한 기록을 찾을 수 없는 F에서는 무엇을 더 확인해야 할까요?

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 한 건 조회 (A) | 실행자 권한 있음 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 예 |
| 부서 전체 검색 (B) | 실행자 권한 있음 · 최초 범위 아니요 · 하위 범위 예 · 재위임 허용 예 |
| 검색 담당자의 발송 (C) | 실행자 권한 있음 · 최초 범위 예 · 하위 범위 아니요 · 재위임 허용 예 |
| 재위임 금지 (D) | 실행자 권한 있음 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 아니요 |
| 실행자 권한 회수 (E) | 실행자 권한 없음 · 최초 범위 예 · 하위 범위 예 · 재위임 허용 예 |
| 최초 요청 누락 (F) | 실행자 권한 있음 · 최초 범위 미확인 · 하위 범위 예 · 재위임 허용 예 |
| 기록 복원 뒤 재시도 (G) | 실행자 권한 있음 · 최초 범위 아니요 · 하위 범위 예 · 재위임 허용 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 최초 요청부터 마지막 도구까지 남은 권한

일곱 요청에서 최초 지시와 하위 작업의 허용 범위를 각각 확인했습니다. 중간 위임이 하나 더 있는 경우는 다음 실습에서 다룹니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 실행자만 | 실행 6 · 거절 1 · 판단 보류 0 | B, C, D, F, G |
| 마지막 위임만 추가 | 실행 5 · 거절 2 · 판단 보류 0 | B, D, F, G |
| 전체 범위 대조 | 실행 1 · 거절 5 · 판단 보류 1 | 없음 |

부서 전체 검색(B)은 실행자와 하위 업무가 모두 허용합니다. 한 건만 맡긴 최초 요청까지 비교해야 범위를 넘었다는 사실이 드러납니다. 반대로 검색 담당자의 발송(C)은 최초 요청이 허용하더라도 검색만 맡은 작업에서는 거절됩니다.

재위임 금지(D)는 검색 범위가 맞는데도 거절합니다. 실행자 권한을 회수한 건(E)은 이전 위임을 그대로 믿을 수 없습니다. 최초 요청 누락(F)은 복구 뒤(G)에야 범위 밖임을 확인합니다.

## 추가 실습 · 중간 위임이 끊긴 경우

<section id="recheck-29" data-recheck="{&quot;methods&quot;:[&quot;양 끝의 권한&quot;,&quot;중간 위임 포함&quot;],&quot;outcomes&quot;:[&quot;실행&quot;,&quot;거절&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;정상 위임&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;중간 범위 예 · 중간 위임 회수 아니요 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;중간 범위 축소&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 0 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위 아니요 · 중간 위임 회수 아니요 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 아니요 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;중간 기록 유실&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 ? · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;중간 범위 미확인 · 중간 위임 회수 아니요 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 미확인 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;중간 위임 회수&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 1 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위 예 · 중간 위임 회수 예 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 예 · 실행 분 2 · 만료 분 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;만료 시각&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 5 · 만료 분 5&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위 예 · 중간 위임 회수 아니요 · 만료까지 남은 분 0&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 5 · 만료 분 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;재위임 금지&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 0 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 2 · 만료 분 5&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;중간 범위 예 · 중간 위임 회수 아니요 · 만료까지 남은 분 3&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 아니요 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;새 기한 승인&quot;,&quot;inputs&quot;:&quot;실행 권한 1 · 최초 범위 1 · 마지막 범위 1 · 재위임 허용 1 · 중간 범위 1 · 중간 위임 회수 0 · 실행 분 5 · 만료 분 7&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;중간 범위 예 · 중간 위임 회수 아니요 · 만료까지 남은 분 2&quot;,&quot;reference&quot;:&quot;실행&quot;,&quot;display&quot;:&quot;실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 5 · 만료 분 7&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

최초 요청과 마지막 업무 사이에 중간 위임을 하나 더 둡니다. 첫 검사는 실행자, 최초 범위, 마지막 범위, 재위임 허용만 봅니다. 다음은 중간 범위와 회수 상태를 확인하고 만료 시각부터 거절합니다. 시간 단위는 분입니다.

추가 시험 7건입니다. 사례 번호는 A부터 다시 시작합니다.

**양 끝의 권한 → 중간 위임 포함**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 정상 위임 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5 | 실행 → 실행 |
| B · 중간 범위 축소 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 아니요 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5 | 실행 → 거절 |
| C · 중간 기록 유실 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 미확인 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5 | 실행 → 판단 보류 |
| D · 중간 위임 회수 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 예 · 실행 분 2 · 만료 분 5 | 실행 → 거절 |
| E · 만료 시각 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 5 · 만료 분 5 | 실행 → 거절 |
| F · 재위임 금지 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 아니요 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 2 · 만료 분 5 | 거절 → 거절 |
| G · 새 기한 승인 | 실행 권한 있음 · 최초 범위 예 · 마지막 범위 예 · 재위임 허용 예 · 중간 범위 예 · 중간 위임 회수 아니요 · 실행 분 5 · 만료 분 7 | 실행 → 실행 |

</details>

</section>

B·C·D·E는 양 끝만 확인하면 실행됩니다. 중간 위임의 범위를 벗어난 B, 위임을 회수한 D, 기한이 지난 E는 거절했습니다. 위임 기록이 없는 C는 판단을 보류했습니다. 같은 5분에 실행한 G는 새 기한이 7분입니다.

위임 원장을 관리하는 서비스가 각 단계의 유효성을 별도로 확인합니다. 과거 실행자 목록만으로 현재 권한을 부여하지 않습니다. 여기서는 중간 위임 한 단계만 추가했고 취소가 전파되는 시간은 재지 않았습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="최초 요청 번호로 하위 작업을 찾아 단계마다 허용 범위와 만료·회수 시각을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**여러 에이전트가 일을 나눴다면 중간 단계에서 좁아진 권한을 마지막 도구에도 적용하세요.**

추가 실습에서 최초 요청과 마지막 실행자만 확인하면 중간에 범위를 줄이거나 위임을 회수한 작업도 실행됐습니다.

최초 요청 번호로 하위 작업을 찾아 위임 원장에서 단계별 범위와 기한을 대조하세요. 과거 실행자 목록만으로는 현재 권한을 알 수 없습니다. 어느 한 단계라도 권한이 끝났다면 거절하고, 중간 기록이 없다면 복구할 때까지 보류하세요.

재시도 때도 처음 요청한 계약서 번호를 유지하세요. 하위 에이전트의 검색 범위가 넓어져도 위임받은 계약서는 그대로입니다.

</aside>

```mermaid
flowchart TD
  A{"실행 권한과 재위임 허용을 확인했나?"} -->|예| D
  A -->|아니요| A2["하위 작업 거절"]
  A -->|미확인| A3["최초 요청과 위임 기록 확인"]
  D{"모든 단계에서 범위와 기한이 맞고 위임이 유효한가?"} -->|예| D1["위임된 작업만 실행"]
  D -->|아니요| D2["하위 작업 거절"]
  D -->|미확인| D3["중간 위임 기록 확인 전 보류"]
```

서비스 담당자는 최초 요청 번호와 하위 작업 번호를 연결하고 각 서비스가 자신의 실행 권한과 현재 위임을 확인하도록 합니다. 상위 작업을 취소한 뒤 진행 중인 하위 작업도 조회합니다.

이력에 과거 실행자가 적혀 있다는 이유만으로 현재 권한이 증명되지는 않습니다. 이 실습은 별도 위임 원장을 전제로 하며 토큰 교환 규격이 이 정책을 자동 적용한다고 가정하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

2026년 12월 19일 확인. AC-6과 AC-3을 바탕으로 이 실습에서는 단계별 위임장을 별도로 검사합니다. RFC 8693의 중첩된 과거 실행자 정보는 이력입니다. 그 이력 자체로 현재 실행 권한을 부여하지 마세요.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · 현재 실행 주체와 과거 위임 이력

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/29/run2.json)
