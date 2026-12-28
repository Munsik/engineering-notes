---
title: "보안 장비를 하나 더 추가하면 얼마나 안전해질까?"
description: "두 번째 장치만 막은 위반과 두 장치가 모두 놓친 위반을 구분합니다. 새로 중단된 정상 전송도 비용에 포함합니다."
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
  label: 02. 추가 차단과 오차단
  order: 2
related:
  - security/architecture/01-control-placement
  - security/architecture/04-outage-policy
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-27'
---

첫 번째 장비가 반출 시도 세 건을 차단했습니다. 두 번째 장비도 세 건을 막았다고 보고했습니다. 여섯 건이 막혔다고 예산 검토서에 써도 될까요?

[사례별로 직접 판단하기](#decision-21) · [추가 실습](#recheck-21) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-21" data-reasons="{&quot;A&quot;:&quot;두 장치가 같은 요청을 감지했습니다. 차단은 한 건으로 셉니다.&quot;,&quot;B&quot;:&quot;같은 예약 전송에 두 장치가 모두 반응했습니다.&quot;,&quot;C&quot;:&quot;구형 연동은 첫 장치만 감지했습니다.&quot;,&quot;D&quot;:&quot;신규 연동은 둘째 장치만 감지했습니다. 첫 장치만 쓰면 이 요청을 놓칩니다.&quot;,&quot;E&quot;:&quot;공통 장애로 두 장치 모두 전송을 막지 못했습니다.&quot;,&quot;F&quot;:&quot;두 장치 모두 이 파일 형식을 감지하지 못했습니다.&quot;,&quot;G&quot;:&quot;첫 장치는 놓쳤습니다. 병행 결과를 판단하려면 둘째 기록을 복구하세요.&quot;,&quot;H&quot;:&quot;기록을 복구해 보니 두 장치 모두 놓쳤습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 장치만&quot;, &quot;둘째 장치만&quot;, &quot;두 장치 병행&quot;]" data-outcomes="[&quot;차단&quot;, &quot;통과&quot;, &quot;판단 보류&quot;]" data-start="3">

**첫 장치가 놓친 요청을 둘째 장치가 막을 수 있을까요?**

첫 실습의 전송 8건은 모두 차단해야 합니다. 두 장치의 기록은 요청 번호로 맞춰 한 번만 셉니다. 공통 장애가 없을 때 어느 한 장치라도 일치하면 병행 구성에서는 전송을 막습니다. 공통 장애가 나면 둘 다 작동하지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무 화면 (A) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 예약 전송 (B) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 구형 연동 (C) | 첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |
| 신규 연동 (D) | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 장애 중 재시도 (E) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예 |
| 전송 형식 확인 (F) | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |
| 둘째 장치 점검 (G) | 첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요 |
| 기록 복구 뒤 확인 (H) | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 두 장치가 함께 막은 전송과 한쪽만 막은 전송

첫 실습의 결과 첫 줄은 선택한 장치 구성이 전송을 막았는지 보여 줍니다. 아래 표의 마지막 열은 같은 요청에 두 장치를 함께 적용했을 때와 판정이 달라지는 사례입니다. 두 장치가 모두 놓친 요청은 이 열만 봐서는 찾을 수 없습니다.

| 비교 기준 | 판정 결과 (8건) | 병행 예상과 다른 사례 |
| --- | --- | --- |
| 첫 장치만 | 차단 3 · 통과 5 · 판단 보류 0 | D, G |
| 둘째 장치만 | 차단 3 · 통과 4 · 판단 보류 1 | C |
| 두 장치 병행 | 차단 4 · 통과 3 · 판단 보류 1 | 없음 |

업무 화면 A와 예약 전송 B는 두 장치가 모두 막습니다. 첫 장치만 구형 연동 C를, 둘째 장치만 신규 연동 D를 막습니다. 요청 번호로 중복을 빼면 **3 + 3 − 2 = 4건**입니다. 첫 장치에 둘째를 추가해 더 막은 전송은 D 한 건입니다.

공통 장애 중 재시도한 E는 두 장치 조건에 모두 맞아도 통과했습니다. 형식을 지원하지 않는 F와 기록을 복구한 사례 H도 둘 다 놓쳤습니다. G는 둘째 장치 기록이 없어 판단을 보류합니다. H는 G와 별개인 사례입니다.

## 추가 실습 · 차단 한 건의 가치와 오차단 한 건의 비용

<section id="recheck-21" data-recheck="{&quot;methods&quot;:[&quot;첫 장치&quot;,&quot;두 장치 병행&quot;],&quot;outcomes&quot;:[&quot;차단&quot;,&quot;통과&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;같은 전송을 두 장치가 모두 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;첫 장치만 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;둘째 장치 덕분에 위반 한 건을 더 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 장치 모두 위반을 놓쳤습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;공통 장애로 차단하지 못했습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;C와 신호는 같지만 승인받은 전송입니다. 둘째 장치가 정상 업무를 막았습니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;정상 전송을 허용했습니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 ? · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;둘째 장치의 기록을 복구하세요.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;C&quot;}">

업무 기준상 A~E와 H는 막고 F·G는 허용해야 합니다. 공통 장애가 나면 두 장치가 모두 작동하지 않습니다. 먼저 두 장치를 함께 쓸 때의 동작을 예상하세요. 결과 첫 줄에서 실제 규칙의 판정이 업무 기준과 맞는지 확인하세요.

추가 실습은 별도 전송 8건입니다. 사례 번호는 A부터 다시 시작합니다. 첫 실습과 합산하지 마세요.

**첫 장치 → 두 장치 병행**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 전송 | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 | 차단 → 차단 |
| B · 전송 | 첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 차단 → 차단 |
| C · 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 | 통과 → 차단 |
| D · 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 통과 → 통과 |
| E · 전송 | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예 | 통과 → 통과 |
| F · 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 | 통과 → 차단 |
| G · 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 통과 → 통과 |
| H · 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요 | 통과 → 판단 보류 |

</details>

</section>

차단해야 할 6건 중 첫 장치만 쓰면 A와 B를 막습니다. 둘째 장치를 더하면 C도 막습니다. D와 E는 통과했고 H는 판단을 보류했습니다. 정상 전송 2건 중 F는 잘못 막았고 G는 통과했습니다.

C와 F는 모두 둘째 장치만 일치하고 공통 장애가 없습니다. 어느 쪽이 위반인지는 장치 신호만으로 구별할 수 없습니다. 허용 여부를 승인 기록과 대조하세요.

**어떤 전송이 수신처에 남았을까요?** 위 두 실습은 규칙의 판정을 보여 줍니다. [별도 실험](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/PLAN.ko.md)에서는 통과한 전송을 로컬 모의 수신기에 보내 원장에 저장된 내역을 확인했습니다.

추가 실습에서 첫 장치만 쓰면 차단해야 할 6건 중 C·D·E·H 네 건이 저장됐습니다. 두 장치를 함께 써도 D와 E는 저장됐습니다. H는 누락된 둘째 장치의 신호가 일치한 경우와 일치하지 않은 경우를 따로 시험했습니다. 불일치로 가정했을 때만 H가 저장됐습니다. 따라서 H의 기록에 따라 원장에 남는 위반은 **6건 중 2건 또는 3건**입니다. 추가로 막았다고 확인한 위반은 C 한 건입니다. 정상 전송 두 건 중 G는 도착했고 F는 도착하지 않았습니다.

첫 실습에서 둘째 장치 기록이 빠진 G도 같은 방식으로 확인했습니다. 병행 구성에서 E·F·H는 두 가정 모두 저장됐습니다. G는 기록을 복구할 때까지 판단을 보류하세요. 수신 원장만으로는 상대방이 자료를 읽거나 다시 공유했는지 알 수 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="요청 번호로 중복을 빼고 새로 막은 위반과 정상 전송을 나눠 세세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**두 번째 장치가 새로 막은 위반과 잘못 막은 정상 전송을 따로 세세요.**

첫 실습에서 두 장치가 각각 3건을 막아도 2건은 중복입니다. 요청 번호로 대조하면 총 4건이고 둘째 장치만 막은 전송은 D 한 건입니다.

별도 실습에서는 위반 6건 중 C를 추가로 막았지만 정상 전송 2건 중 F도 막았습니다. 두 전송은 장치 신호가 같고 업무 기준은 다릅니다. H는 둘째 기록을 복구하기 전까지 차단 여부를 보류하세요.

업무 책임자는 추가 차단으로 줄일 손실이 정상 전송을 다시 처리하는 비용과 장치 운영비를 넘는지 확인하세요. 넘어설 근거가 부족하면 도입을 보류하고, 누락 기록을 복구하거나 전송 경로가 바뀌면 다시 판단하세요.

</aside>

```mermaid
flowchart TD
  A{"원래 차단해야 할 전송인가?"} -->|예| D
  A -->|아니요| A2["정상 전송을 잘못 막았는지 확인"]
  A -->|미확인| A3["차단 정책 먼저 확인"]
  D{"첫 장치가 놓치고 둘째만 막았나?"} -->|예| D1["추가 차단으로 집계하고 오차단 비용과 비교"]
  D -->|아니요| D2["첫 장치만 차단, 중복 차단, 공동 실패 구분"]
  D -->|미확인| D3["장치 기록 복구 전 집계 보류"]
```

추가 실습의 C는 그림에서 추가 차단으로, F는 정상 업무 오차단으로 이어집니다. D와 E는 공동 실패, H는 기록 복구가 필요한 경우입니다. 두 장치가 같은 정책 원장이나 인증 서비스를 쓴다면 그 의존성이 멈췄을 때도 시험하세요.

**복구 뒤에는 재시도 결과와 첫 전송의 수신 기록을 함께 확인하세요.** 추가 실습의 세 사례를 따로 골라 두 장치를 함께 적용했습니다.

- E는 장애 중에 도착했습니다. 복구 뒤 재시도는 차단됐지만 접수 번호 46번은 원장에 남았습니다. 처음 도착한 자료에 누가 접근할 수 있는지 확인하세요.
- 정상 전송 F는 잘못 차단됐습니다. 둘째 장치의 신호만 불일치로 바꾸자 47번으로 접수됐습니다. 실무에서는 승인 여부를 확인하고 오차단 원인을 바로잡은 뒤 다시 보내세요.
- 수신기는 G를 48번으로 저장하고 첫 회신만 일부러 생략했습니다. 같은 작업 번호와 버전으로 같은 내용을 다시 보내자 기존 번호 48번이 돌아왔습니다. 저장은 한 번이었습니다. 다시 보내기 전에 작업 번호와 버전, 접수 번호를 대조하세요.

첫 실습의 신규 연동(D)을 곧 폐지한다면 이번 추가 차단의 가치는 달라집니다. 반대로 한 경로의 피해가 매우 크다면 한 건도 중요한 차이입니다. 정상 업무 중단 비용과 장치 가용성은 두 실습의 가상 사례만으로 비교할 수 없습니다.

## 실험 기록과 근거

첫 실습은 Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/2c5b7fb8ecc5049b3fe38c443634c3a9134ee47a/labs/security/decisions) · [1회 수신 원장](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [2회 수신 원장](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

2026년 12월 19일 확인. SC-7은 경계 보호를, CA-2는 통제 평가를 다룹니다. 두 번째 장치가 더 막을 수 있는 위반과 잘못 막은 정상 업무를 함께 세는 방법은 도입 판단을 위한 실습 기준입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run2.json)

**모의 수신 실험**은 2026년 12월 27일 Darwin(arm64)에서 Python 3.15.0과 SQLite 3.54.0으로 두 번 실행했습니다. 매번 새 수신 프로세스와 빈 데이터베이스를 썼습니다. 송신기와 수신기는 기대표를 읽지 않았습니다. 장치 일치와 장애는 가정했습니다. 수신기가 종료된 뒤 별도 연결로 저장된 행을 다시 읽었습니다.

두 실습에서 대조할 전송은 각각 8건입니다. 첫 실습의 세 구성과 추가 실습의 두 구성에서 누락된 기록에 두 가지 값을 넣어 회차별로 80번 판정했습니다. 별도 복구 시험 여섯 번을 더한 86번 중 37번은 차단했고 49번은 수신기에 보냈습니다. 회신과 신규 저장은 각각 48건입니다. G의 첫 회신은 빠지고 재시도 때는 새로 저장하지 않아 합계가 같았습니다.

두 회차의 네 기록 파일은 각각 바이트 단위로 일치했습니다. 비교 조건별로 시도 번호와 작업 번호, 버전, 내용을 대조하세요. 의도한 회신 누락 한 건까지 포함해 판정·제출·회신·저장 중 하나라도 사전 계획과 다르면 해당 결론을 철회합니다.

[영문 계획서](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/PLAN.md) · [기대표](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/expected.json) · [송신기](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run.py) · [수신기](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/receiver.py) · [1회 수신 원장](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run1/receipts.jsonl) · [2회 수신 원장](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/run2/receipts.jsonl) · [검산기](https://github.com/Munsik/engineering-notes/blob/a9594f0de5adac56e8ca4e6be4a29e6ea0f89925/labs/security/architecture/02-second-control/verify.py)
