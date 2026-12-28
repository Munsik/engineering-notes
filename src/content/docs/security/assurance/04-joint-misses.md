---
title: "보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?"
description: "겹치는 경보와 두 번째 시스템만 찾은 사건, 둘 다 놓친 사건을 구분합니다."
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
  label: "04. 단독 경보와 공동 미탐"
  order: 4
related:
  - security-detection/05-alert-exceptions
  - security/assurance/03-denominator
tags: [audit, alerts]
measuredVersions: []
lastReviewed: '2026-12-27'
---

모의훈련에서 두 보안 시스템이 각각 네 건의 사건에 경보를 냈습니다. 관제팀은 두 시스템 모두 경보를 낸 사건만 조사하자고 합니다. 한쪽에서만 경보가 온 사건을 빼면 무엇을 놓칠까요?

[사례별로 직접 판단하기](#decision-28) · [추가 실습](#recheck-28) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-28" data-reasons="{&quot;A&quot;:&quot;두 시스템이 같은 위반 한 건을 탐지했습니다.&quot;,&quot;B&quot;:&quot;재시도 경보는 같은 사건 한 건으로 셉니다.&quot;,&quot;C&quot;:&quot;첫 시스템만 이 위반을 탐지했습니다.&quot;,&quot;D&quot;:&quot;둘째 시스템만 탐지했습니다. 첫 경보를 필수로 두면 이 사건을 놓칩니다.&quot;,&quot;E&quot;:&quot;공통 수집이 중단돼 두 시스템 모두 위반을 놓쳤습니다.&quot;,&quot;F&quot;:&quot;복구 뒤에도 두 시스템 모두 이 위반을 놓쳤습니다.&quot;,&quot;G&quot;:&quot;별도 확인한 정상 조회에 첫 시스템만 경보를 냈습니다.&quot;,&quot;H&quot;:&quot;승인된 변경에 둘째 시스템만 경보를 냈습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 시스템만&quot;, &quot;둘 중 하나&quot;, &quot;두 곳 모두&quot;]" data-outcomes="[&quot;경보&quot;, &quot;제외&quot;, &quot;판단 보류&quot;]" data-start="3">

**두 시스템이 같은 사건을 가리키나?**

별도 원장으로 확인한 위반 6건과 정상 업무 2건을 비교합니다. 두 시스템의 경보 기록은 모두 있습니다. 같은 시스템이 한 사건에 경보를 여러 번 보내도 한 건으로 셉니다. 선택한 기준에 따라 어느 사건이 조사 대상에 드는지 예상해 보세요.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 경보 대조 (A) | 첫 경보 있음 · 둘째 경보 있음 · 공통 수집원 예 |
| 재시도 대조 (B) | 첫 경보 있음 · 둘째 경보 있음 · 공통 수집원 예 |
| 첫 시스템 기록 (C) | 첫 경보 있음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 둘째 시스템 기록 (D) | 첫 경보 없음 · 둘째 경보 있음 · 공통 수집원 아니요 |
| 공통 수집원 점검 (E) | 첫 경보 없음 · 둘째 경보 없음 · 공통 수집원 예 |
| 복구 후 점검 (F) | 첫 경보 없음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 대량 조회 (G) | 첫 경보 있음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 변경 작업 (H) | 첫 경보 없음 · 둘째 경보 있음 · 공통 수집원 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 두 시스템이 함께 놓친 사건과 한쪽만 찾은 사건

첫 실습에서 각 기준이 골라낸 사건을 원장과 대조했습니다. 마지막 열은 정상 업무를 조사 대상으로 고른 오탐과 위반을 놓친 미탐의 사건 번호입니다.

| 비교 기준 | 판정 결과 (8건) | 오탐과 미탐 |
| --- | --- | --- |
| 첫 시스템만 | 경보 4 · 제외 4 · 판단 보류 0 | D, E, F, G |
| 둘 중 하나 | 경보 6 · 제외 2 · 판단 보류 0 | E, F, G, H |
| 두 곳 모두 | 경보 2 · 제외 6 · 판단 보류 0 | C, D, E, F |

첫 시스템은 위반 A·B·C와 정상 업무 G에 경보를 냈습니다. 둘째 시스템은 위반 A·B·D와 정상 업무 H에 경보를 냈습니다. 한쪽에서만 경보가 와도 조사하면 첫 시스템만 볼 때보다 위반 D를 하나 더 찾고 오탐 H도 한 건 늘어납니다.

두 시스템 모두 경보를 낸 A와 B만 조사하면 오탐은 없지만 C와 D도 빠집니다. 위반 E와 F는 어느 시스템도 잡지 못했습니다. E에서는 수집원을 공유했고 F에서는 공유하지 않았습니다. 이 차이만으로 두 미탐의 원인을 확정할 수 없습니다.

첫 실습에서 경보 두 열과 공통 수집원 열이 같은 사건끼리 비교해 보세요. C와 G는 세 값이 같지만 C만 위반입니다. D와 H도 세 값이 같고 D만 위반입니다. 이 세 값이 같으면 항상 같은 결론을 내리는 이진 규칙은 여덟 건 중 적어도 두 건을 틀립니다. 판단 보류는 따로 셉니다.

[기존 두 회차의 결과](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py)에서 G의 분류만 정상에서 위반으로 바꿔 다시 계산하면 한 곳 이상에서 경보가 온 위반은 4건에서 5건으로 늘어납니다. E와 F는 여전히 미탐입니다. 이 계산에서는 원장의 분류만 바꿨고 경보는 새로 발생시키지 않았습니다.

<span id="추가-실습--경보가-없었던-걸까-기록을-잃은-걸까"></span>

## 추가 실습 · 경보가 없는 경우와 기록이 누락된 경우

<section id="recheck-28" data-recheck="{&quot;methods&quot;:[&quot;두 곳 모두&quot;,&quot;한 곳 이상&quot;],&quot;outcomes&quot;:[&quot;경보&quot;,&quot;경보 없음&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;시험 원장&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;두 경보&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;첫 경보만&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;둘째 경보만&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;두 곳 모두 무경보&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;첫 경보와 누락&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;첫 무경보와 누락&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;누락과 둘째 경보&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;누락과 둘째 무경보&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;모두 미확인&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

이번에는 두 시스템의 경보 기록을 각각 ‘있음’, ‘없음’, ‘미확인’으로 나눠 아홉 가지 조합을 비교합니다. ‘없음’은 기록을 확인했지만 경보가 없었던 경우입니다. ‘미확인’은 기록을 읽을 수 없는 경우입니다.

첫 실습과 다른 사건입니다. 사례 번호는 A부터 다시 시작합니다. 한 곳 이상에서 경보가 오면 조사하는 두 번째 기준의 결과를 예상해 보세요.

**두 곳 모두 → 한 곳 이상**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 두 경보 | 첫 경보 있음 · 둘째 경보 있음 | 경보 → 경보 |
| B · 첫 경보만 | 첫 경보 있음 · 둘째 경보 없음 | 경보 없음 → 경보 |
| C · 둘째 경보만 | 첫 경보 없음 · 둘째 경보 있음 | 경보 없음 → 경보 |
| D · 두 곳 모두 무경보 | 첫 경보 없음 · 둘째 경보 없음 | 경보 없음 → 경보 없음 |
| E · 첫 경보와 누락 | 첫 경보 있음 · 둘째 경보 미확인 | 판단 보류 → 경보 |
| F · 첫 무경보와 누락 | 첫 경보 없음 · 둘째 경보 미확인 | 경보 없음 → 판단 보류 |
| G · 누락과 둘째 경보 | 첫 경보 미확인 · 둘째 경보 있음 | 판단 보류 → 경보 |
| H · 누락과 둘째 무경보 | 첫 경보 미확인 · 둘째 경보 없음 | 경보 없음 → 판단 보류 |
| I · 모두 미확인 | 첫 경보 미확인 · 둘째 경보 미확인 | 판단 보류 → 판단 보류 |

</details>

</section>

추가 실습에서 두 경보를 모두 요구하면 경보 1건, 무경보 5건, 보류 3건입니다. 한 곳 이상이면 경보 5건, 무경보 1건, 보류 3건입니다. 보류한 사례는 첫 기준에서 E·G·I, 둘째 기준에서 F·H·I입니다.

추가 실습 E에서 둘째 시스템의 기록은 없지만 첫 시스템에서 경보가 왔습니다. F에서는 첫 시스템에 경보가 없었고 둘째 기록이 빠졌습니다. 두 경보를 모두 요구하면 F는 무경보로 판정되지만, 한 곳의 경보로 충분한 기준에서는 둘째 기록을 찾아야 합니다.

결과 첫 줄에서 두 번째 기준의 판정을 시험 원장과 대조할 수 있습니다. 사례별로 조사할 일과 누락된 기록을 복구할 일을 따로 배정하세요.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="사건 번호로 두 경보 목록을 맞추고 수집 장애가 있었다면 원본부터 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**한쪽에서만 경보가 온 사건도 조사하세요. 두 경보를 모두 요구하면 위반 C와 D를 추가로 놓칩니다.**

첫 실습에서 두 시스템이 모두 경보를 낸 위반은 A와 B입니다. C는 첫째 시스템만, D는 둘째 시스템만 경보를 냈습니다. 한쪽 경보만으로도 조사하면 위반 6건 중 4건을 찾습니다. 양쪽 경보를 요구하면 오탐은 2건에서 0건으로 줄지만 찾는 위반도 4건에서 2건으로 줄어듭니다. E와 F는 어느 쪽도 경보를 내지 않아 두 방식 모두 놓칩니다.

관제 담당자는 사건 번호로 양쪽 경보를 원장과 대조하세요. 한쪽에서 경보가 왔다면 조사를 시작하세요. 어느 쪽에서도 경보를 확인하지 못했고 기록이 빠졌다면 원본과 수신 기록을 복구한 뒤 경보 여부를 다시 판정하세요.

추가 실습 G는 둘째 경보로 조사를 시작할 수 있지만 원장에서는 정상입니다. H는 첫 시스템의 기록이 없고 둘째는 경보를 내지 않았습니다. 원장이 위반으로 확인한 H는 기록 복구를 기다리지 말고 조사하세요.

</aside>

```mermaid
flowchart TD
  A{"한 곳이라도 경보를 냈나?"} -->|예| A1["같은 사건의 경보만 묶고 원본 보존"]
  A -->|경보 확인 안 됨| D
  D{"두 곳 모두 무경보로 확인됐나?"} -->|예| D1["무경보 사건도 위반 원장과 대조"]
  D -->|아니요| D2["누락된 기록 복구 전 판단 보류"]
```

그림에서 첫 실습의 C·D와 추가 실습의 G는 경보가 확인된 경로로 갑니다. 첫 실습의 E·F는 양쪽 무경보가 확인된 경로입니다. 추가 실습의 H에서 보류하는 것은 경보 여부입니다. 원장의 위반 기록은 유효합니다.

원장에만 남은 사건은 수집, 룰 조건, 경보 전달을 차례로 점검하세요. 복구 뒤 같은 시험을 반복해 빠졌던 경보가 도착하는지 확인하세요. 자동 차단으로 정상 업무가 중단될 위험이 크면 차단에 두 신호를 요구하더라도 단독 경보를 조사할 경로는 유지하세요. 첫 실습의 여덟 건으로는 두 시스템이 통계적으로 독립적인지 판단할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

2026년 12월 19일 확인. SI-4와 CA-2는 감시와 평가를 다룹니다. 이 실습은 사건 원장을 별도로 두고 두 시스템 모두 경보를 내지 않은 사건까지 평가합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run2.json)
