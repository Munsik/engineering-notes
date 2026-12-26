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
  label: "04. 보안 시스템 두 개가 같은 위협을 탐지하면 더 안전할까?"
  order: 4
related:
  - security-detection/05-alert-exceptions
  - security/assurance/03-denominator
---

한 시스템은 시험 사건 네 건을 잡았고 다른 시스템도 네 건을 잡았습니다. 관제팀은 두 곳에서 모두 경보가 온 사건만 조사하자고 합니다. 한쪽에만 기록이 남는 사건은 어떻게 될까요?

[사례별로 직접 판단하기](#decision-28) · [추가 실습](#recheck-28) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-28" data-reasons="{&quot;A&quot;:&quot;두 시스템이 같은 위반 한 건을 탐지했습니다.&quot;,&quot;B&quot;:&quot;재시도 경보는 같은 사건 한 건으로 셉니다.&quot;,&quot;C&quot;:&quot;첫 시스템만 이 위반을 탐지했습니다.&quot;,&quot;D&quot;:&quot;둘째 시스템만 탐지했습니다. 첫 경보를 필수로 두면 이 사건을 놓칩니다.&quot;,&quot;E&quot;:&quot;공통 수집이 중단돼 두 시스템 모두 위반을 놓쳤습니다.&quot;,&quot;F&quot;:&quot;복구 뒤에도 두 시스템 모두 이 위반을 놓쳤습니다.&quot;,&quot;G&quot;:&quot;별도 확인한 정상 조회에 첫 시스템만 경보를 냈습니다.&quot;,&quot;H&quot;:&quot;승인된 변경에 둘째 시스템만 경보를 냈습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 시스템만&quot;, &quot;둘 중 하나&quot;, &quot;두 곳 모두&quot;]" data-outcomes="[&quot;경보&quot;, &quot;제외&quot;, &quot;판단 보류&quot;]" data-start="3">

**두 시스템이 같은 사건을 가리키나?**

첫 실습은 별도 기록으로 확인한 위반 6건과 정상 업무 2건을 다룹니다. 같은 시스템에서 같은 사건에 경보가 여러 번 와도 한 건으로 셉니다. 두 시스템의 기록은 모두 있습니다. 기록이 빠진 경우는 추가 실습에서 다룹니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 공통 탐지 (A) | 첫 경보 있음 · 둘째 경보 있음 · 공통 수집원 예 |
| 재시도 통합 (B) | 첫 경보 있음 · 둘째 경보 있음 · 공통 수집원 예 |
| 첫 시스템 전용 기록 (C) | 첫 경보 있음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 둘째 시스템 전용 기록 (D) | 첫 경보 없음 · 둘째 경보 있음 · 공통 수집원 아니요 |
| 공통 수집 중단 (E) | 첫 경보 없음 · 둘째 경보 없음 · 공통 수집원 예 |
| 복구 뒤에도 미탐 (F) | 첫 경보 없음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 정상 대량 조회 (G) | 첫 경보 있음 · 둘째 경보 없음 · 공통 수집원 아니요 |
| 승인된 변경 (H) | 첫 경보 없음 · 둘째 경보 있음 · 공통 수집원 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 두 시스템이 함께 놓친 사건과 한쪽만 찾은 사건

첫 실습의 여덟 사건은 두 시스템의 경보 이력을 모두 확인할 수 있습니다. 마지막 열은 별도 조사 결과와 대조한 오탐과 미탐입니다.

| 비교 기준 | 판정 결과 (8건) | 오탐과 미탐 |
| --- | --- | --- |
| 첫 시스템만 | 경보 4 · 제외 4 · 판단 보류 0 | D, E, F, G |
| 둘 중 하나 | 경보 6 · 제외 2 · 판단 보류 0 | E, F, G, H |
| 두 곳 모두 | 경보 2 · 제외 6 · 판단 보류 0 | C, D, E, F |

각 시스템의 경보 네 건에는 위반 세 건과 정상 한 건이 섞여 있습니다. 첫 시스템에 둘째를 더하면 위반 여섯 건 중 탐지한 사건이 세 건에서 네 건으로 늘어납니다. 동시에 정상 경보도 한 건에서 두 건으로 늘어납니다.

두 곳 모두 울린 사건만 조사하면 오탐은 사라지지만 위반도 두 건만 남습니다. 공통 수집 중단(E)과 복구 뒤 미탐(F)은 어느 쪽에서도 경보가 없었습니다. 수집원 공유 여부만으로 두 미탐의 원인이 같다고 할 수 없습니다.

<span id="추가-실습--경보가-없었던-걸까-기록을-잃은-걸까"></span>

## 추가 실습 · 경보가 없는 경우와 기록이 누락된 경우

<section id="recheck-28" data-recheck="{&quot;methods&quot;:[&quot;두 곳 모두&quot;,&quot;한 곳 이상&quot;],&quot;outcomes&quot;:[&quot;경보&quot;,&quot;경보 없음&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;시험 원장&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;두 경보&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;첫 경보만&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;둘째 경보만&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;두 곳 모두 무경보&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;첫 경보와 누락&quot;,&quot;inputs&quot;:&quot;첫 경보 1 · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 있음 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;첫 무경보와 누락&quot;,&quot;inputs&quot;:&quot;첫 경보 0 · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 없음 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;누락과 둘째 경보&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 신호를 모두 요구하면 하나라도 무경보일 때 제외합니다. 하나만 요구하면 한쪽의 경보로 충분합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 있음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;누락과 둘째 무경보&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;위반&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 없음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;모두 미확인&quot;,&quot;inputs&quot;:&quot;첫 경보 ? · 둘째 경보 ?&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한쪽에서라도 경보가 울렸는지 확인하려면 누락된 기록이 필요합니다.&quot;,&quot;reference&quot;:&quot;정상&quot;,&quot;display&quot;:&quot;첫 경보 미확인 · 둘째 경보 미확인&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

첫 실습의 사건 8건과 별도로 경보가 울림, 울리지 않음, 기록 미확인을 두 시스템에 조합해 9가지 경우를 만들었습니다. 두 곳 모두 경보가 필요한 기준과 한 곳만 울려도 되는 기준을 비교합니다.

추가 시험 9건입니다. 사례 번호는 A부터 다시 시작합니다.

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

아홉 조합에서 두 곳 모두 요구하면 경보 1건, 무경보 5건, 보류 3건입니다. 한 곳 이상이면 각각 5건, 1건, 3건입니다. 보류 건수는 같아도 어떤 조합에서 판단을 미루는지는 달라집니다. E에서는 한 곳의 경보로 충분하지만 F에서는 나머지 기록이 필요합니다.

앞 실습에서 첫 시스템에 둘째를 더해 새로 찾은 위반 D와 새 오탐 H의 비용을 따져 봅니다. 이번 아홉 조합은 누락 처리 방식을 비교하기 위한 입력입니다. 관제팀은 증거 복구 작업도 별도로 배정합니다.

**같은 입력으로 다른 판단을 할 수 있을까요?** C와 G의 세 입력은 서로 같고 D와 H도 마찬가지입니다. 각 쌍에서 한 건만 위반입니다. 따라서 세 입력만으로 매번 같은 답을 내는 이진 규칙은 여덟 건 중 적어도 두 건을 틀립니다. [두 회차를 다시 계산해](https://github.com/Munsik/engineering-notes/blob/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/labels.py) G만 위반이라고 가정하면 한쪽 경보라도 받는 방식의 적중은 4건에서 5건으로 늘지만, 두 시스템이 함께 놓친 E와 F는 그대로입니다. 이 한계는 합성 사례에만 적용됩니다. 판정을 보류한 사건은 별도로 세세요.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="사건 번호로 두 경보 목록을 맞추고 수집 장애가 있었다면 원본부터 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**양쪽 경보를 모두 요구했더니 한쪽에서만 잡은 실제 위반 두 건이 조사에서 빠졌습니다.**

위반 6건 중 한쪽이라도 경보를 낸 건은 4건, 양쪽 모두 경보를 낸 건은 2건이었습니다. 오탐은 2건에서 0건으로 줄었습니다.

관제팀은 한쪽에서만 잡힌 사건을 추려 놓치면 어떤 피해가 생길지 확인하세요. 한쪽에서 경보가 없었다는 사실과 그쪽 기록을 열 수 없는 상황을 구분하세요. 수집 장애가 의심되면 원본과 수신 기록을 대조하세요.

추가 실습에서 G는 두 번째 경보로 조사를 시작할 수 있지만 원장과 대조하면 오탐입니다. 반대로 H는 확인한 쪽에 경보가 없고 다른 기록이 빠졌지만 실제 위반입니다.

</aside>

```mermaid
flowchart TD
  A{"한 곳이라도 경보를 냈나?"} -->|예| A1["같은 사건의 경보만 묶고 원본 보존"]
  A -->|경보 확인 안 됨| D
  D{"두 곳 모두 무경보로 확인됐나?"} -->|예| D1["무경보 사건도 위반 원장과 대조"]
  D -->|아니요| D2["누락된 기록 복구 전 판단 보류"]
```

관제 담당자는 원장에만 있는 사건부터 찾아 수집 누락, 룰 조건, 경보 전달을 따로 확인합니다. 복구 후 첫 시스템만 잡은 사건과 둘째만 잡은 사건도 다시 실행합니다.

비용이 큰 자동차단은 두 신호를 요구하더라도 단독 신호의 조사 경로를 남길 수 있습니다. 여덟 건은 결과를 알고 있는 비교용 입력으로, 두 시스템의 통계적 독립성을 보여 주지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/28-joint-misses/run2/observations.csv)

2026년 12월 19일 확인. SI-4와 CA-2는 감시와 평가를 다룹니다. 이 실습은 사건 원장을 별도로 두고 두 시스템 모두 경보를 내지 않은 사건까지 평가합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SI-4, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/28/run2.json)
