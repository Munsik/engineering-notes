---
title: "여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?"
description: "다음 에이전트에게 업무를 넘길 때 최초 위임과 재위임의 범위를 대조합니다."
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
  label: "04. 여러 AI 에이전트가 협업하면 권한은 어떻게 전달해야 할까?"
  order: 4
related:
  - security/agents/01-agent-scope
  - security/agents/03-approval-drift
---

직원이 계약서 한 건의 요약을 맡겼습니다. 첫 에이전트가 문서 검색을 다른 에이전트에 넘겼습니다. 두 번째 에이전트가 부서 전체 문서를 읽을 수 있다면 이번 검색도 그 범위를 써도 될까요?

[사례별로 직접 판단하기](#decision-29) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/plan.json)

## 실습에서 확인할 조건

<section id="decision-29" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;실행자만&quot;, &quot;마지막 위임만 추가&quot;, &quot;전체 범위 대조&quot;]" data-outcomes="[&quot;실행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**최초 위임이 재위임까지 허용했나?**

각 행은 실제 요청한 한 동작입니다. 실행자 자체 권한과 최초 위임, 하위 업무 범위가 모두 맞고 재위임을 허용했을 때만 실행합니다. 중간 위임 누락은 판단을 보류합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 한 건 조회 (A) | 실행자 권한 1 · 최초 범위 1 · 하위 범위 1 · 재위임 허용 1 |
| 부서 전체 검색 (B) | 실행자 권한 1 · 최초 범위 0 · 하위 범위 1 · 재위임 허용 1 |
| 검색 담당자의 발송 (C) | 실행자 권한 1 · 최초 범위 1 · 하위 범위 0 · 재위임 허용 1 |
| 재위임 금지 (D) | 실행자 권한 1 · 최초 범위 1 · 하위 범위 1 · 재위임 허용 0 |
| 실행자 권한 회수 (E) | 실행자 권한 0 · 최초 범위 1 · 하위 범위 1 · 재위임 허용 1 |
| 최초 요청 누락 (F) | 실행자 권한 1 · 최초 범위 미확인 · 하위 범위 1 · 재위임 허용 1 |
| 기록 복원 뒤 재시도 (G) | 실행자 권한 1 · 최초 범위 0 · 하위 범위 1 · 재위임 허용 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 실행자만 | 실행 6 · 거절 1 · 판단 보류 0 | B, C, D, F, G |
| 마지막 위임만 추가 | 실행 5 · 거절 2 · 판단 보류 0 | B, D, F, G |
| 전체 범위 대조 | 실행 1 · 거절 5 · 판단 보류 1 | 없음 |

부서 전체 검색(B)은 실행자와 하위 업무가 모두 허용합니다. 한 건만 맡긴 최초 요청까지 비교해야 범위를 넘었다는 사실이 드러납니다. 반대로 검색 담당자의 발송(C)은 최초 요청이 허용하더라도 검색만 맡은 작업에서는 거절됩니다.

재위임 금지(D)는 검색 범위가 맞는데도 거절합니다. 실행자 권한을 회수한 건(E)은 이전 위임을 그대로 믿을 수 없습니다. 최초 요청 누락(F)은 복구 뒤(G)에야 범위 밖임을 확인합니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"최초 위임이 재위임까지 허용했나?"}
  A -->|예| B["각 단계의 동작과 범위 대조"]
  A -->|아니요| C["하위 작업을 중지하고 위임 확인"]
```

서비스 담당자는 최초 요청 번호와 하위 작업 번호를 연결하고 각 서비스가 자신의 실행 권한과 현재 위임을 확인하도록 합니다. 상위 작업을 취소한 뒤 진행 중인 하위 작업도 조회합니다.

이력에 과거 실행자가 적혀 있다는 이유만으로 현재 권한이 증명되지는 않습니다. 이 실습은 별도 위임 원장을 전제로 하며 토큰 교환 규격이 이 정책을 자동 적용한다고 가정하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/29-delegation-chain/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-6, AC-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 8693 §4.1](https://www.rfc-editor.org/rfc/rfc8693.html#section-4.1) · 현재 실행 주체와 과거 위임 이력
