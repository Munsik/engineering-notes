---
title: "파일 전송에 성공했다면 정보 유출이 발생한 것일까?"
description: "송신 성공부터 수신, 열람, 재공유까지 확인한 사실을 단계별로 나눕니다."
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
  label: "04. 파일 전송에 성공했다면 정보 유출이 발생한 것일까?"
  order: 4
related:
  - security/data-loss/01-read-vs-send
  - security/data-loss/03-changed-file
tags: [protection, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

송신 프로그램이 성공을 기록했습니다. 수신자는 파일을 받은 기억이 없다고 합니다. 사고 보고서 첫 줄에 외부 전달, 열람, 재공유 중 어디까지 쓸 수 있을까요?

[사례별로 직접 판단하기](#decision-26) · [추가 실습](#recheck-26) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-26" data-reasons="{&quot;A&quot;:&quot;승인된 수신처입니다. 보내기에 성공했다는 기록만으로 범위 밖 저장을 주장할 수 없습니다.&quot;,&quot;B&quot;:&quot;중계는 성공했지만 수신처가 저장을 거절했습니다.&quot;,&quot;C&quot;:&quot;저장은 확인했지만 열람과 재공유는 아직 모릅니다.&quot;,&quot;D&quot;:&quot;저장과 열람은 확인했고 재공유는 없었습니다.&quot;,&quot;E&quot;:&quot;범위 밖 저장, 열람, 재공유를 모두 확인했습니다.&quot;,&quot;F&quot;:&quot;이번 전달의 수신 기록을 복구하세요.&quot;,&quot;G&quot;:&quot;송신 응답은 없지만 수신처에서 저장을 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;송신 성공&quot;, &quot;수신처 범위 추가&quot;, &quot;수신 원장 대조&quot;]" data-outcomes="[&quot;범위 밖 저장 확인&quot;, &quot;해당 없음&quot;, &quot;판단 보류&quot;]" data-start="0">

**수신처에서 저장을 확인했나?**

이 판단은 승인 범위 밖의 수신처에 파일이 저장됐는지에 한정합니다. 수신처와 자료 버전이 맞는 저장 기록을 요구합니다. 열람과 재공유는 별도 증거입니다. 수신 거절이 확인되면 저장은 0, 원장이 없으면 미확인입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 수신자 (A) | 송신 성공 예 · 범위 밖 아니요 · 저장 예 · 열람 예 · 재공유 아니요 |
| 중계 접수 뒤 거절 (B) | 송신 성공 예 · 범위 밖 예 · 저장 아니요 · 열람 아니요 · 재공유 아니요 |
| 수신만 확인 (C) | 송신 성공 예 · 범위 밖 예 · 저장 예 · 열람 미확인 · 재공유 미확인 |
| 열람 확인 (D) | 송신 성공 예 · 범위 밖 예 · 저장 예 · 열람 예 · 재공유 아니요 |
| 재공유 확인 (E) | 송신 성공 예 · 범위 밖 예 · 저장 예 · 열람 예 · 재공유 예 |
| 수신 기록 누락 (F) | 송신 성공 예 · 범위 밖 예 · 저장 미확인 · 열람 미확인 · 재공유 미확인 |
| 응답 유실 후 대사 (G) | 송신 성공 아니요 · 범위 밖 예 · 저장 예 · 열람 미확인 · 재공유 미확인 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 송신 응답과 수신처 저장 기록의 차이

첫 실습은 전송 일곱 건에서 승인 범위 밖에 복사본이 저장됐는지를 묻습니다. 열람하거나 다시 공유했는지는 따로 확인합니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 송신 성공 | 범위 밖 저장 확인 6 · 해당 없음 1 · 판단 보류 0 | A, B, F, G |
| 수신처 범위 추가 | 범위 밖 저장 확인 5 · 해당 없음 2 · 판단 보류 0 | B, F, G |
| 수신 원장 대조 | 범위 밖 저장 확인 4 · 해당 없음 2 · 판단 보류 1 | 없음 |

중계 접수 뒤 거절(B)은 송신 성공과 외부 주소만 보면 범위 밖 저장으로 보입니다. 반대 경우가 응답 유실(G)입니다. 성공 응답이 없어도 수신처가 이미 저장했다는 기록을 찾았습니다.

수신만 확인한 건(C), 열람한 건(D), 재공유한 건(E)은 같은 저장 판정을 받습니다. 응답이 유실된 G까지 포함하면 범위 밖 저장은 총 네 건입니다. C·D·E만 따로 보면 세 건의 저장 사실과 그중 두 건의 열람, 한 건의 재공유 근거를 따로 적습니다. 수신만 확인한 건의 열람 여부는 미확인입니다.

<span id="추가-실습--수신-기록이-이번-파일의-것일까"></span>

## 추가 실습 · 수신 기록과 파일 대조

<section id="recheck-26" data-recheck="{&quot;methods&quot;:[&quot;송신 측 추정&quot;,&quot;수신 기록 대조&quot;],&quot;outcomes&quot;:[&quot;범위 밖 저장&quot;,&quot;해당 없음&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;일치한 수신증&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 1 · 수신 기록 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 1 · 재공유 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 2 · 7&quot;,&quot;reference&quot;:&quot;범위 밖 저장&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 예&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;응답 유실&quot;,&quot;inputs&quot;:&quot;송신 성공 0 · 범위 밖 1 · 수신 기록 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 ? · 재공유 ?&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 2 · 7&quot;,&quot;reference&quot;:&quot;범위 밖 저장&quot;,&quot;display&quot;:&quot;송신 성공 아니요 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 미확인 · 재공유 미확인&quot;,&quot;target&quot;:&quot;1&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;이전 버전&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 1 · 수신 기록 번호 2 · 수신 버전 6 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 1 · 재공유 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 2 · 6&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 6 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;다른 수신처&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 1 · 수신 기록 번호 3 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 1 · 재공유 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 3 · 7&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 3 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요&quot;,&quot;target&quot;:&quot;?&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;원장 누락&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 1 · 수신 기록 번호 ? · 수신 버전 ? · 예정 수신처 번호 2 · 예정 버전 7 · 열람 ? · 재공유 ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 ? · ?&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 미확인 · 수신 버전 미확인 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 미확인 · 재공유 미확인&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;승인 범위 안&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 0 · 수신 기록 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 1 · 재공유 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 2 · 7&quot;,&quot;reference&quot;:&quot;해당 없음&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 아니요 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;열람 전 저장&quot;,&quot;inputs&quot;:&quot;송신 성공 1 · 범위 밖 1 · 수신 기록 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 0 · 재공유 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;기대 수신처·버전 2 · 7 / 관측 2 · 7&quot;,&quot;reference&quot;:&quot;범위 밖 저장&quot;,&quot;display&quot;:&quot;송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 아니요 · 재공유 아니요&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

송신 성공과 범위 이탈만 볼 때와 수신처 번호와 자료 버전까지 맞출 때를 비교합니다. 다른 수신 기록은 이번 파일이 저장되지 않았다는 증거가 될 수 없습니다.

추가 시험 7건입니다. 사례 번호는 A부터 다시 시작합니다.

**송신 측 추정 → 수신 기록 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 일치한 수신증 | 송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 예 | 범위 밖 저장 → 범위 밖 저장 |
| B · 응답 유실 | 송신 성공 아니요 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 미확인 · 재공유 미확인 | 해당 없음 → 범위 밖 저장 |
| C · 이전 버전 | 송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 6 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요 | 범위 밖 저장 → 판단 보류 |
| D · 다른 수신처 | 송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 3 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요 | 범위 밖 저장 → 판단 보류 |
| E · 원장 누락 | 송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 미확인 · 수신 버전 미확인 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 미확인 · 재공유 미확인 | 범위 밖 저장 → 판단 보류 |
| F · 승인 범위 안 | 송신 성공 예 · 범위 밖 아니요 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 예 · 재공유 아니요 | 해당 없음 → 해당 없음 |
| G · 열람 전 저장 | 송신 성공 예 · 범위 밖 예 · 실제 수신처 번호 2 · 수신 버전 7 · 예정 수신처 번호 2 · 예정 버전 7 · 열람 아니요 · 재공유 아니요 | 범위 밖 저장 → 범위 밖 저장 |

</details>

</section>

수신처와 버전이 맞는 A·B·G 세 건에서 범위 밖 저장을 확인했습니다. B는 송신 성공 표시가 없습니다. C와 D는 기록이 있어도 이번 전달을 입증할 수 없어 E와 함께 판단을 보류했습니다.

이 추가 시험은 앞의 일곱 사례와 별개입니다. 대응 담당자는 요청 번호와 수신증을 연결하고, 수신처가 다른 D는 별도 전달 가능성도 조사합니다. 열람과 재공유는 수신 건수와 따로 보고합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="수신 계정과 파일 버전, 접수 번호가 맞는지 확인한 뒤 열람과 재공유 기록을 따로 찾으세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**외부 저장 사실은 해당 전송과 일치하는 수신처 기록을 확인한 뒤 보고하세요.**

추가 실습에서 송신 성공 표시가 없는 파일도 승인 범위 밖에 저장됐습니다. 다른 버전의 저장 기록은 이번 전송의 증거로 쓸 수 없었습니다.

대응 담당자는 수신 계정과 버전, 접수 번호가 맞는 복사본부터 추가 공유를 제한하세요. 시도만으로도 보고해야 한다면 먼저 알리고 저장 여부는 확인되는 대로 갱신하세요.

접수 기록을 찾은 뒤에도 열람과 재공유는 각각 그 동작의 기록이 있어야 보고할 수 있습니다. 최초 보고의 범위를 넓힌 시각과 근거를 남기세요.

</aside>

```mermaid
flowchart TD
  A{"수신처가 승인 범위 밖인가?"} -->|예| D
  A -->|아니요| A2["범위 밖 저장에 해당하지 않음"]
  A -->|미확인| A3["승인된 수신처 확인"]
  D{"같은 수신처와 버전의 저장이 확인됐나?"} -->|예| D1["범위 밖 저장 확인"]
  D -->|수신 거절| D2["거절이 확인되면 저장 건수에서 제외"]
  D -->|미확인| D3["수신처와 버전이 맞는 기록 복구"]
```

대응 담당자는 수신 계정, 자료 버전, 접수 번호를 맞추고 추가 공유를 제한합니다. 이후 열람 이력과 전달 대상, 회수 가능한 복사본을 조사해 보고 범위를 갱신합니다.

외부 전달 시도만으로도 보고해야 하는 내부 규정이라면 저장 증거를 기다리지 않습니다. 법적 신고 대상이나 기한은 이 표로 판단하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run2/observations.csv)

2026년 12월 19일 확인. AU-3은 감사 기록에 담을 내용, AC-21은 공유 상대의 권한, IR-4는 사고 대응을 다룹니다. 이 사례에서는 수신처가 해당 버전을 저장했는지까지만 접수 기록으로 확인합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, IR-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/c9890f379acb10ac40ad6646d91090426f0a3c44/labs/security/rechecks/26/run2.json)
