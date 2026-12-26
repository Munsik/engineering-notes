---
title: "보안 장비를 하나 더 추가하면 얼마나 안전해질까?"
description: "두 번째 장치가 새로 막은 경로와 두 장치가 함께 놓친 경로를 구분합니다."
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
  label: "02. 보안 장비를 하나 더 추가하면 얼마나 안전해질까?"
  order: 2
related:
  - security/architecture/01-control-placement
  - security/architecture/04-outage-policy
---

첫 번째 장비가 반출 시도 세 건을 차단했습니다. 두 번째 장비도 세 건을 막았다고 보고했습니다. 여섯 건이 막혔다고 예산 검토서에 써도 될까요?

[사례별로 직접 판단하기](#decision-21) · [추가 실습](#recheck-21) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-21" data-reasons="{&quot;A&quot;:&quot;두 장치가 같은 요청을 감지했습니다. 차단은 한 건으로 셉니다.&quot;,&quot;B&quot;:&quot;같은 예약 전송에 두 장치가 모두 반응했습니다.&quot;,&quot;C&quot;:&quot;구형 연동은 첫 장치만 감지했습니다.&quot;,&quot;D&quot;:&quot;신규 연동은 둘째 장치만 감지했습니다. 첫 장치만 쓰면 이 요청을 놓칩니다.&quot;,&quot;E&quot;:&quot;공통 장애로 두 장치 모두 전송을 막지 못했습니다.&quot;,&quot;F&quot;:&quot;두 장치 모두 이 파일 형식을 감지하지 못했습니다.&quot;,&quot;G&quot;:&quot;첫 장치는 놓쳤습니다. 병행 결과를 판단하려면 둘째 기록을 복구하세요.&quot;,&quot;H&quot;:&quot;기록을 복구해 보니 두 장치 모두 놓쳤습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 장치만&quot;, &quot;둘째 장치만&quot;, &quot;두 장치 병행&quot;]" data-outcomes="[&quot;차단&quot;, &quot;통과&quot;, &quot;판단 보류&quot;]" data-start="3">

**둘째 장치가 첫 장치에서 빠진 요청을 막았나?**

첫 실습의 전송 8건은 모두 차단 대상입니다. 요청 번호가 같은 기록을 한 건으로 셉니다. 병행 구성에서는 어느 한 장치라도 막으면 전송이 멈춥니다. 공통 장애가 나면 둘 다 작동하지 않습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무 화면 (A) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 예약 전송 (B) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 구형 연동 (C) | 첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |
| 신규 연동 (D) | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 |
| 공통 장애 중 재시도 (E) | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예 |
| 미지원 형식 (F) | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |
| 둘째 기록 누락 (G) | 첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요 |
| 기록 복구 뒤 확인 (H) | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 두 장치가 함께 막은 전송과 한쪽만 막은 전송

첫 실습의 여덟 전송은 모두 차단 대상입니다. 마지막 열은 두 장치를 함께 쓸 때의 예상과 다른 사례입니다. 두 장치가 함께 놓친 전송은 이 열에 나타나지 않을 수 있습니다.

| 비교 기준 | 판정 결과 (8건) | 병행 예상과 다른 사례 |
| --- | --- | --- |
| 첫 장치만 | 차단 3 · 통과 5 · 판단 보류 0 | D, G |
| 둘째 장치만 | 차단 3 · 통과 4 · 판단 보류 1 | C |
| 두 장치 병행 | 차단 4 · 통과 3 · 판단 보류 1 | 없음 |

업무 화면(A)과 예약 전송(B)을 두 장치가 모두 막습니다. 첫 장치만 막은 구형 연동(C), 둘째만 막은 신규 연동(D)을 더하면 두 장치를 함께 쓸 때 차단으로 판정한 요청은 네 건입니다. 첫 장치에 둘째를 추가해 새로 막은 요청은 한 건입니다.

공통 장애가 난 재시도(E)는 두 장치의 조건에 모두 맞아도 통과합니다. 둘째 장치 기록이 빠진 요청(G)은 복구 전까지 차단 건수에 넣지 않습니다. 복구된 사례(H)에서는 둘 다 막지 못했습니다.

## 추가 실습 · 차단 한 건의 가치와 오차단 한 건의 비용

<section id="recheck-21" data-recheck="{&quot;methods&quot;:[&quot;첫 장치&quot;,&quot;두 장치 병행&quot;],&quot;outcomes&quot;:[&quot;차단&quot;,&quot;통과&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;공통 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;같은 전송을 두 장치가 모두 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;첫 장치만 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;첫 장치만 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;둘째 장치만 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;둘째 장치 덕분에 위반 한 건을 더 막았습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;공통 누락&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 장치 모두 위반을 놓쳤습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;공통 장애&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;공통 장애로 차단하지 못했습니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예&quot;,&quot;target&quot;:&quot;1&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;승인된 전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;C와 신호는 같지만 승인받은 전송입니다. 둘째 장치가 정상 업무를 막았습니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;정상 통과&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;정상 전송을 허용했습니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;둘째 기록 누락&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 ? · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;둘째 장치의 기록을 복구하세요.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;,&quot;display&quot;:&quot;첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;C&quot;}">

A~E와 H는 막아야 하고 F·G는 허용해야 합니다. 첫 장치만 쓰는 경우와 두 장치 중 하나라도 일치하면 막는 경우를 비교합니다. 공통 장애가 나면 둘 다 멈춥니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다.

**첫 장치 → 두 장치 병행**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 공통 일치 | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 아니요 | 차단 → 차단 |
| B · 첫 장치만 일치 | 첫 장치 일치 예 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 차단 → 차단 |
| C · 둘째 장치만 일치 | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 | 통과 → 차단 |
| D · 공통 누락 | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 통과 → 통과 |
| E · 공통 장애 | 첫 장치 일치 예 · 둘째 장치 일치 예 · 공통 장애 예 | 통과 → 통과 |
| F · 승인된 전송 | 첫 장치 일치 아니요 · 둘째 장치 일치 예 · 공통 장애 아니요 | 통과 → 차단 |
| G · 정상 통과 | 첫 장치 일치 아니요 · 둘째 장치 일치 아니요 · 공통 장애 아니요 | 통과 → 통과 |
| H · 둘째 기록 누락 | 첫 장치 일치 아니요 · 둘째 장치 일치 미확인 · 공통 장애 아니요 | 통과 → 판단 보류 |

</details>

</section>

두 번째 장치를 더하면 위반 C를 추가로 막지만 정상 전송 F도 막습니다. 병행 결과는 차단해야 할 6건 중 차단 3건, 통과 2건, 미확인 1건입니다. 정상 2건 중 1건은 오차단입니다.

추가 실습 C에서 줄일 수 있는 손실과 F의 업무 중단 비용, 장치 운영비를 비교합니다. 둘째 장치의 기록이 없는 H를 확인한 뒤 판단을 다시 합니다. 장치 일치 여부는 가정한 값입니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="요청 번호로 중복을 빼고 새로 막은 위반과 정상 전송을 나눠 세세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**두 번째 장치의 도입 비용을 따질 때는 새로 막은 위반과 함께 중단된 정상 전송도 세세요.**

추가 실습에서 위반 6건 중 한 건을 더 막았지만 정상 전송 2건 중 한 건도 막았습니다. 위반 한 건은 두 번째 장치의 기록이 없어 차단 여부를 모릅니다.

요청 번호로 두 장치의 기록을 맞추고 누락된 기록을 복구하세요. 업무 책임자는 추가로 막을 수 있는 피해가 정상 업무 중단 비용과 운영비를 넘는지 판단하세요. 경로가 바뀌면 다시 시험하세요.

추가 실습에서 C와 F는 두 장비의 입력이 같은데 업무 기준은 반대입니다. C를 더 막는 비용에는 정상인 F를 다시 처리할 시간도 들어갑니다.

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

설계 담당자는 첫 장치에서 빠진 경로를 먼저 재생합니다. 두 장치가 같은 정책 원장이나 인증 서비스를 쓴다면 그 의존성이 멈춘 경우도 시험하고, 복구 뒤 정상 전송이 가능한지 따로 확인합니다.

첫 실습의 신규 연동(D)을 곧 폐지한다면 이번 추가 차단의 가치는 달라집니다. 반대로 한 경로의 피해가 매우 크다면 한 건도 중요한 차이입니다. 정상 업무 중단 비용과 장치 가용성은 두 실습의 가상 사례만으로 비교할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

2026년 12월 19일 확인. SC-7은 경계 보호를, CA-2는 통제 평가를 다룹니다. 두 번째 장치가 더 막을 수 있는 위반과 잘못 막은 정상 업무를 함께 세는 방법은 도입 판단을 위한 실습 기준입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run2.json)
