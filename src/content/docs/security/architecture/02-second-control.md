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

[사례별로 직접 판단하기](#decision-21) · [추가 실습](#recheck-21) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/plan.json)

## 실습에서 확인할 조건

<section id="decision-21" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;첫 장치만&quot;, &quot;둘째 장치만&quot;, &quot;두 장치 병행&quot;]" data-outcomes="[&quot;차단&quot;, &quot;통과&quot;, &quot;판단 보류&quot;]" data-start="3">

**둘째 장치가 첫 장치에서 빠진 요청을 막았나?**

두 장치를 따로 시험하고 같은 요청 번호끼리 맞췄다고 가정합니다. 각 행은 차단해야 할 한 건입니다. 이번에는 둘 중 하나만 막아도 전송이 멈추는 구성에서 차단 여부를 확인합니다. 공통 장애 때 둘 다 동작하지 않는다고 정했습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 업무 화면 (A) | 첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0 |
| 예약 전송 (B) | 첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0 |
| 구형 연동 (C) | 첫 장치 일치 1 · 둘째 장치 일치 0 · 공통 장애 0 |
| 신규 연동 (D) | 첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0 |
| 공통 장애 중 재시도 (E) | 첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 1 |
| 미지원 형식 (F) | 첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0 |
| 둘째 기록 누락 (G) | 첫 장치 일치 0 · 둘째 장치 일치 미확인 · 공통 장애 0 |
| 기록 복구 뒤 확인 (H) | 첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 마지막 열은 병행 구성의 예상 동작과 다른 사례입니다. 통과는 차단 실패입니다.

| 비교 기준 | 판정 결과 (8건) | 병행 예상과 다른 사례 |
| --- | --- | --- |
| 첫 장치만 | 차단 3 · 통과 5 · 판단 보류 0 | D, G |
| 둘째 장치만 | 차단 3 · 통과 4 · 판단 보류 1 | C |
| 두 장치 병행 | 차단 4 · 통과 3 · 판단 보류 1 | 없음 |

업무 화면(A)과 예약 전송(B)을 두 장치가 모두 막습니다. 첫 장치만 막은 구형 연동(C), 둘째만 막은 신규 연동(D)을 더하면 확인된 차단은 서로 다른 네 건입니다. 첫 장치에 둘째를 추가해 새로 막은 요청은 한 건입니다.

공통 장애가 난 재시도(E)는 두 장치의 조건에 모두 맞아도 통과합니다. 둘째 장치 기록이 빠진 요청(G)은 복구 전까지 차단 건수에 넣지 않습니다. 복구된 사례(H)에서는 둘 다 막지 못했습니다.

## 추가 실습 · 차단 한 건의 가치와 오차단 한 건의 비용

<section id="recheck-21" data-recheck="{&quot;methods&quot;:[&quot;첫 장치&quot;,&quot;두 장치 병행&quot;],&quot;outcomes&quot;:[&quot;차단&quot;,&quot;통과&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;공통 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;첫 장치만 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;둘째 장치만 일치&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;공통 누락&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;공통 장애&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;승인된 전송&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;정상 통과&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;허용 필요&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;둘째 기록 누락&quot;,&quot;inputs&quot;:&quot;첫 장치 일치 0 · 둘째 장치 일치 ? · 공통 장애 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;두 장치 모두 공통 장애의 영향을 받습니다. 예상한 통과와 업무상 허용은 구분합니다.&quot;,&quot;reference&quot;:&quot;차단 필요&quot;}},&quot;start&quot;:&quot;C&quot;}">

A~E와 H는 막아야 하고 F·G는 허용해야 합니다. 첫 장치만 쓰는 경우와 두 장치 중 하나라도 일치하면 막는 경우를 비교합니다. 공통 장애가 나면 둘 다 멈춥니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다. 1은 예, 0은 아니요, ?는 미확인입니다.

**첫 장치 → 두 장치 병행**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 공통 일치 | 첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 0 | 차단 → 차단 |
| B · 첫 장치만 일치 | 첫 장치 일치 1 · 둘째 장치 일치 0 · 공통 장애 0 | 차단 → 차단 |
| C · 둘째 장치만 일치 | 첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0 | 통과 → 차단 |
| D · 공통 누락 | 첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0 | 통과 → 통과 |
| E · 공통 장애 | 첫 장치 일치 1 · 둘째 장치 일치 1 · 공통 장애 1 | 통과 → 통과 |
| F · 승인된 전송 | 첫 장치 일치 0 · 둘째 장치 일치 1 · 공통 장애 0 | 통과 → 차단 |
| G · 정상 통과 | 첫 장치 일치 0 · 둘째 장치 일치 0 · 공통 장애 0 | 통과 → 통과 |
| H · 둘째 기록 누락 | 첫 장치 일치 0 · 둘째 장치 일치 ? · 공통 장애 0 | 통과 → 판단 보류 |

</details>

</section>

두 번째 장치를 더하면 위반 C를 추가로 막지만 정상 전송 F도 막습니다. 병행 결과는 차단해야 할 6건 중 차단 3건, 통과 2건, 미확인 1건입니다. 정상 2건 중 1건은 오차단입니다.

C에서 줄일 수 있는 손실과 F의 업무 중단 비용, 장치 운영비를 비교합니다. H의 결과가 확인되거나 C 경로가 폐지되면 투자 판단을 다시 합니다. 장치 일치 여부는 가정한 값입니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"둘째 장치가 첫 장치에서 빠진 요청을 막았나?"}
  A -->|예| B["새로 보호한 경로인지 확인"]
  A -->|아니요| C["중복과 공통 장애 분리"]
```

설계 담당자는 첫 장치에서 빠진 경로를 먼저 재생합니다. 두 장치가 같은 정책 원장이나 인증 서비스를 쓴다면 그 의존성이 멈춘 경우도 시험하고, 복구 뒤 정상 전송이 가능한지 따로 확인합니다.

신규 연동을 곧 폐지한다면 이번 추가 차단의 가치는 달라집니다. 반대로 한 경로의 피해가 매우 크다면 한 건도 중요한 차이입니다. 정상 업무 중단 비용과 장치 가용성은 이 여덟 건으로 비교할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/21-second-control/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-7, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/21/run2.json)
