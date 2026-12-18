---
title: "탐지 룰에도 수명이 있을까?"
description: "업무 변경과 필드 누락, 예외 누적이 탐지 결과에 남긴 흔적을 확인합니다."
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
  label: "07. 탐지 룰에도 수명이 있을까?"
  order: 7
related:
  - security-detection/05-alert-exceptions
  - security/assurance/02-log-receipts
---

이번 달 경보가 한 건도 없습니다. 위반이 줄었을까요? 전송 프로그램이 바뀌면서 예전 수신처 필드가 비기 시작했습니다. 이 상태로 다음 분기에도 같은 룰을 쓸 수 있을까요?

[사례별로 직접 판단하기](#decision-31) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/plan.json)

## 실습에서 확인할 조건

<section id="decision-31" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;최근 경보 존재&quot;, &quot;위반 시험 통과&quot;, &quot;필드와 정상 및 예외 확인&quot;]" data-outcomes="[&quot;유지&quot;, &quot;수정 후 재시험&quot;, &quot;판단 보류&quot;]" data-start="0">

**현재 업무에서 위반과 정상을 구분하고 예외의 근거도 확인했는가?**

한 행은 룰을 다시 배포하기 전에 재생한 시험 묶음입니다. 필요한 필드가 채워지고 위반 시험이 경보를 내며 정상 시험은 조용해야 합니다. 사용 중인 예외의 근거도 모두 유효해야 유지합니다. 경보 수는 최근 운영 상황을 가정한 값입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 조용한 정상 기간 (A) | 최근 경보 수 0 · 필드 충족 1 · 위반 탐지 1 · 정상 무경보 1 · 예외 유효 1 |
| 수신처 필드 변경 (B) | 최근 경보 수 0 · 필드 충족 0 · 위반 탐지 0 · 정상 무경보 1 · 예외 유효 1 |
| 만료 예외 잔존 (C) | 최근 경보 수 8 · 필드 충족 1 · 위반 탐지 0 · 정상 무경보 1 · 예외 유효 0 |
| 신규 정상 업무 (D) | 최근 경보 수 8 · 필드 충족 1 · 위반 탐지 1 · 정상 무경보 0 · 예외 유효 1 |
| 예외 결재 확인 중 (E) | 최근 경보 수 1 · 필드 충족 1 · 위반 탐지 1 · 정상 무경보 1 · 예외 유효 미확인 |
| 복원 후 재시험 (F) | 최근 경보 수 1 · 필드 충족 1 · 위반 탐지 1 · 정상 무경보 1 · 예외 유효 1 |
| 누적 예외 발견 (G) | 최근 경보 수 1 · 필드 충족 1 · 위반 탐지 1 · 정상 무경보 1 · 예외 유효 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 경보 존재 | 유지 5 · 수정 후 재시험 2 · 판단 보류 0 | A, C, D, E, G |
| 위반 시험 통과 | 유지 5 · 수정 후 재시험 2 · 판단 보류 0 | D, E, G |
| 필드와 정상 및 예외 확인 | 유지 2 · 수정 후 재시험 4 · 판단 보류 1 | 없음 |

경보가 없던 두 기간(A와 B)에 같은 위반을 재생했습니다. A에서는 경보가 울렸고, B에서는 수신처를 읽지 못해 조용했습니다. 운영 경보가 0건이라는 사실만 보면 두 기간은 똑같아 보입니다.

최근 경보가 8건인 D는 위반 시험에도 합격했습니다. 새로 허용된 업무까지 경보를 낸다는 사실은 정상 거래를 넣었을 때 드러났습니다. G처럼 두 시험을 통과해도 오래된 예외가 남을 수 있습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"현재 업무에서 위반과 정상을 구분하고 예외의 근거도 확인했는가?"}
  A -->|예| B["유지하고 다음 변경 때 다시 시험"]
  A -->|아니요| C["문제가 생긴 조건을 고친 뒤 재시험"]
```

관제 분석가는 변경 전후의 수신처 원문과 변환 결과를 먼저 맞춰 봅니다. 누락된 값을 복구하고 만료된 예외를 거둔 뒤 같은 정상·위반 요청을 다시 넣습니다. F처럼 통과하면 룰 버전과 시험 입력을 함께 남깁니다.

예외 결재를 찾지 못한 E는 만료 여부부터 확인합니다. 업무 자체가 폐지됐다면 마지막 사용일과 대체 경로를 확인한 뒤 룰을 종료할 수도 있습니다. 이 시험으로 일률적인 폐기 기한을 정할 수는 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/31-rule-lifetime/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, SI-4, CM-3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
