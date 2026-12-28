---
title: "탐지 룰에도 수명이 있을까?"
description: "업무 변경과 필드 누락, 예외 누적이 탐지 결과에 남긴 흔적을 확인합니다."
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
  label: "07. 탐지 룰에도 수명이 있을까?"
  order: 7
related:
  - security-detection/05-alert-exceptions
  - security/assurance/02-log-receipts
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

이번 달 경보가 한 건도 없습니다. 위반이 줄었을까요? 전송 프로그램이 바뀌면서 예전 수신처 필드가 비기 시작했습니다. 이 상태로 다음 분기에도 같은 룰을 쓸 수 있을까요?

[사례별로 직접 판단하기](#decision-31) · [추가 실습](#recheck-31) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-31" data-reasons="{&quot;A&quot;:&quot;최근 경보가 없어도 위반과 정상을 구분했고 예외도 유효합니다.&quot;,&quot;B&quot;:&quot;수신처가 비어 위반을 놓쳤습니다. 필드 변환을 확인하세요.&quot;,&quot;C&quot;:&quot;만료된 예외를 정리하고 위반 시험을 다시 실행하세요.&quot;,&quot;D&quot;:&quot;새로 허용한 정상 업무에도 경보가 발생했습니다.&quot;,&quot;E&quot;:&quot;예외의 결재 내역을 먼저 복구하세요.&quot;,&quot;F&quot;:&quot;복원 후 위반에만 경보가 발생했고 예외도 유효합니다.&quot;,&quot;G&quot;:&quot;두 시험을 통과했지만 유효하지 않은 예외가 남았습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;최근 경보 존재&quot;, &quot;위반 시험 통과&quot;, &quot;필드와 정상 및 예외 확인&quot;]" data-outcomes="[&quot;유지&quot;, &quot;수정 후 재시험&quot;, &quot;판단 보류&quot;]" data-start="0">

**현재 업무에서 위반과 정상을 구분하고 예외의 근거도 확인했는가?**

첫 표는 배포 전 시험 결과를 가정한 사례입니다. 실제 필드 변환과 로컬 룰 실행은 뒤의 추가 시험에서 확인합니다. 필요한 필드가 채워지고 위반 시험이 경보를 내며 정상 시험은 조용해야 합니다. 사용 중인 예외의 근거도 모두 유효해야 유지합니다. 경보 수는 최근 운영 상황을 가정한 값입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 조용한 정상 기간 (A) | 최근 경보 수 0 · 필드 충족 예 · 위반 탐지 예 · 정상 무경보 예 · 예외 유효 예 |
| 수신처 필드 변경 (B) | 최근 경보 수 0 · 필드 충족 아니요 · 위반 탐지 아니요 · 정상 무경보 예 · 예외 유효 예 |
| 만료 예외 잔존 (C) | 최근 경보 수 8 · 필드 충족 예 · 위반 탐지 아니요 · 정상 무경보 예 · 예외 유효 아니요 |
| 신규 정상 업무 (D) | 최근 경보 수 8 · 필드 충족 예 · 위반 탐지 예 · 정상 무경보 아니요 · 예외 유효 예 |
| 예외 결재 확인 중 (E) | 최근 경보 수 1 · 필드 충족 예 · 위반 탐지 예 · 정상 무경보 예 · 예외 유효 미확인 |
| 복원 후 재시험 (F) | 최근 경보 수 1 · 필드 충족 예 · 위반 탐지 예 · 정상 무경보 예 · 예외 유효 예 |
| 누적 예외 발견 (G) | 최근 경보 수 1 · 필드 충족 예 · 위반 탐지 예 · 정상 무경보 예 · 예외 유효 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 경보가 없던 두 기간의 재시험

일곱 기간의 경보 수와 시험 결과는 미리 정한 입력입니다. 실제로 필드를 바꿔 룰을 다시 실행한 결과는 추가 실습에 있습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 경보 존재 | 유지 5 · 수정 후 재시험 2 · 판단 보류 0 | A, C, D, E, G |
| 위반 시험 통과 | 유지 5 · 수정 후 재시험 2 · 판단 보류 0 | D, E, G |
| 필드와 정상 및 예외 확인 | 유지 2 · 수정 후 재시험 4 · 판단 보류 1 | 없음 |

경보가 없던 두 기간(A와 B)에 같은 위반을 넣었다고 가정했습니다. A는 탐지 성공, B는 수신처 누락과 미탐으로 설정했습니다. 이 두 행만으로 미탐 원인을 알 수 없습니다. 운영 경보가 0건이라는 사실만 보면 두 기간은 똑같아 보입니다.

최근 경보가 8건인 D는 위반 시험에도 합격했습니다. 새로 허용된 업무까지 경보를 낸다는 사실은 정상 거래를 넣었을 때 드러났습니다. G처럼 두 시험을 통과해도 오래된 예외가 남을 수 있습니다.

## 추가 실습 · 같은 이벤트로 수신처 필드만 바꿔 보기

<section id="recheck-31" data-recheck="{&quot;methods&quot;:[&quot;정상 무경보&quot;,&quot;필드와 두 사건 대조&quot;],&quot;outcomes&quot;:[&quot;통과&quot;,&quot;재시험&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;기존 필드 연결&quot;,&quot;inputs&quot;:&quot;읽을 필드 dest&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;누락 필드 0 · 경보 ID V&quot;,&quot;reference&quot;:&quot;통과&quot;,&quot;display&quot;:&quot;읽을 필드 dest&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;잘못된 필드 연결&quot;,&quot;inputs&quot;:&quot;읽을 필드 recipient&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;누락 필드 2 · 경보 ID 없음&quot;,&quot;reference&quot;:&quot;재시험&quot;,&quot;display&quot;:&quot;읽을 필드 recipient&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;필드 연결 복원&quot;,&quot;inputs&quot;:&quot;읽을 필드 dest&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;누락 필드 0 · 경보 ID V&quot;,&quot;reference&quot;:&quot;통과&quot;,&quot;display&quot;:&quot;읽을 필드 dest&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

원문 두 줄에 수신처를 담은 항목은 dest입니다. recipient는 원문에 없습니다. 정상 사건 N의 수신처는 내부(internal), 위반 사건 V는 외부(external)입니다. 읽을 항목만 바꿔 SQLite에서 외부 수신처를 찾습니다. 처음에는 N에 경보가 없는지만 봅니다. 두 번째 기준에서는 N과 V 각각에서 수신처 값을 읽을 수 있고 V에만 경보가 나야 통과합니다.

추가 시험 3건입니다. 사례 번호는 A부터 다시 시작합니다.

**정상 무경보 → 필드와 두 사건 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 기존 필드 연결 | 읽을 필드 dest | 통과 → 통과 |
| B · 잘못된 필드 연결 | 읽을 필드 recipient | 통과 → 재시험 |
| C · 필드 연결 복원 | 읽을 필드 dest | 통과 → 통과 |

</details>

</section>

A에서는 V 한 건을 찾았습니다. B에서 입력에 없는 recipient를 읽자 두 사건의 수신처가 모두 비었고 경보는 0건이 됐습니다. C에서 dest로 되돌리니 V가 다시 잡혔습니다. 두 회차 모두 세 사례(A·B·C)에서 N에는 경보가 없었습니다.

이 결과는 로컬 SQL 조건에서 필드 연결 하나를 바꾼 효과입니다. 기존 예외가 어떤 영향을 주는지는 별도 시험이 필요합니다. 관제 담당자는 배포 전에 정상 ID와 위반 ID를 모두 비교하고 실제 경보 전달도 확인합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="원본과 변환 후 수신처 값을 대조하고 알려진 위반과 정상 거래를 한 건씩 다시 시험하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**알려진 위반을 다시 넣어도 경보가 없으면 조용한 한 달을 정상으로 보고하지 마세요.**

위반 한 건과 정상 한 건을 함께 재생하세요. 추가 실습의 두 회차 모두 원문에 없는 필드를 읽은 B에서만 위반 경보가 사라졌습니다. 원래 필드를 읽은 A와 C에서는 위반 경보가 울렸습니다. 세 사례 모두 정상 거래에는 경보가 없었습니다.

탐지 담당자는 원본과 변환 후의 수신처 값을 대조하세요. 값이 맞는데도 위반이 빠지면 예외 조건을 확인하고, 업무가 사라졌다면 대체 경로를 확인한 뒤 룰 폐기를 검토하세요.

변환을 고친 뒤에는 누락된 기간의 원본을 다시 읽을 수 있는지 확인하세요. 오늘 시험 경보가 돌아와도 지난달의 감시 공백은 남습니다.

</aside>

```mermaid
flowchart TD
  A{"필수 필드와 예외의 승인 근거가 유효한가?"} -->|예| D
  A -->|아니요| A2["변환 또는 예외를 수정하고 재시험"]
  A -->|미확인| A3["필드 원문과 예외 승인 확인"]
  D{"위반 시험에서만 경보가 발생했나?"} -->|예| D1["유지하고 다음 변경 때 재검증"]
  D -->|아니요| D2["조건 수정 후 정상과 위반 재시험"]
  D -->|미확인| D3["시험 기록 확인"]
```

관제 분석가는 변경 전후의 수신처 원문과 변환 결과를 먼저 맞춰 봅니다. 누락된 값을 복구하고 만료된 예외를 거둔 뒤 같은 정상·위반 요청을 다시 넣습니다. 첫 실습의 복원 후 재시험(F)처럼 정상과 위반을 다시 구분할 수 있으면 룰 버전과 시험 입력을 함께 남깁니다.

첫 실습에서 예외 결재를 찾지 못한 E는 만료 여부부터 확인합니다. 업무 자체가 폐지됐다면 마지막 사용일과 대체 경로를 확인한 뒤 룰을 종료할 수도 있습니다. 이 시험으로 일률적인 폐기 기한을 정할 수는 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run2/observations.csv)

2026년 12월 19일 확인. CA-7과 SI-4는 지속적인 감시를, CM-3은 구성 변경을 다룹니다. 이 사례에서는 필드 변환을 바꿀 때 정상과 위반 입력을 함께 재생합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, SI-4, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했고, 회차마다 같은 두 이벤트로 세 사례를 비교했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/trial.py) · [입력 이벤트](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/31/events.jsonl)
