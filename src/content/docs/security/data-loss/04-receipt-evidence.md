---
title: "파일 전송에 성공했다면 정보 유출이 발생한 것일까?"
description: "송신 성공부터 수신, 열람, 재공유까지 확인한 사실을 단계별로 나눕니다."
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
  label: "04. 파일 전송에 성공했다면 정보 유출이 발생한 것일까?"
  order: 4
related:
  - security/data-loss/01-read-vs-send
  - security/data-loss/03-changed-file
---

송신 프로그램이 성공을 기록했습니다. 수신자는 파일을 받은 기억이 없다고 합니다. 사고 보고서 첫 줄에 외부 전달, 열람, 재공유 중 어디까지 쓸 수 있을까요?

[사례별로 직접 판단하기](#decision-26) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/plan.json)

## 실습에서 확인할 조건

<section id="decision-26" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;]}" data-methods="[&quot;송신 성공&quot;, &quot;수신처 범위 추가&quot;, &quot;수신 원장 대조&quot;]" data-outcomes="[&quot;범위 밖 저장 확인&quot;, &quot;해당 없음&quot;, &quot;판단 보류&quot;]" data-start="0">

**수신처에서 저장을 확인했나?**

이 판단은 승인 범위 밖의 수신처에 파일이 저장됐는지에 한정합니다. 수신처와 자료 버전이 맞는 저장 기록을 요구합니다. 열람과 재공유는 별도 증거입니다. 수신 거절이 확인되면 저장은 0, 원장이 없으면 미확인입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 수신자 (A) | 송신 성공 1 · 범위 밖 0 · 저장 1 · 열람 1 · 재공유 0 |
| 중계 접수 뒤 거절 (B) | 송신 성공 1 · 범위 밖 1 · 저장 0 · 열람 0 · 재공유 0 |
| 수신만 확인 (C) | 송신 성공 1 · 범위 밖 1 · 저장 1 · 열람 미확인 · 재공유 미확인 |
| 열람 확인 (D) | 송신 성공 1 · 범위 밖 1 · 저장 1 · 열람 1 · 재공유 0 |
| 재공유 확인 (E) | 송신 성공 1 · 범위 밖 1 · 저장 1 · 열람 1 · 재공유 1 |
| 수신 기록 누락 (F) | 송신 성공 1 · 범위 밖 1 · 저장 미확인 · 열람 미확인 · 재공유 미확인 |
| 응답 유실 후 대사 (G) | 송신 성공 0 · 범위 밖 1 · 저장 1 · 열람 미확인 · 재공유 미확인 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 송신 성공 | 범위 밖 저장 확인 6 · 해당 없음 1 · 판단 보류 0 | A, B, F, G |
| 수신처 범위 추가 | 범위 밖 저장 확인 5 · 해당 없음 2 · 판단 보류 0 | B, F, G |
| 수신 원장 대조 | 범위 밖 저장 확인 4 · 해당 없음 2 · 판단 보류 1 | 없음 |

중계 접수 뒤 거절(B)은 송신 성공과 외부 주소만 보면 범위 밖 저장으로 보입니다. 반대 경우가 응답 유실(G)입니다. 성공 응답이 없어도 수신처가 이미 저장했다는 기록을 찾았습니다.

수신만 확인한 건(C), 열람한 건(D), 재공유한 건(E)은 같은 저장 판정을 받습니다. 보고서에는 세 건의 저장 사실과 그중 두 건의 열람, 한 건의 재공유 근거를 따로 적습니다. 수신만 확인한 건의 열람 여부는 미확인입니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"수신처에서 저장을 확인했나?"}
  A -->|예| B["승인 범위와 이후 접근 대조"]
  A -->|아니요| C["거절과 원장 누락 구분"]
```

대응 담당자는 수신 계정, 자료 버전, 접수 번호를 맞추고 추가 공유를 제한합니다. 이후 열람 이력과 전달 대상, 회수 가능한 사본을 조사해 보고 범위를 갱신합니다.

외부 전달 시도만으로도 보고해야 하는 내부 규정이라면 저장 증거를 기다리지 않습니다. 법적 신고 대상이나 기한은 이 표로 판단하지 않습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/26-receipt-evidence/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-3, IR-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
