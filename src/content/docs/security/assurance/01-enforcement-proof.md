---
title: "보안 정책이 설정되어 있으면 통제도 작동하고 있을까?"
description: "주문 당시의 한도로 승인 여부를 다시 판단하고 서버의 판정과 저장 결과를 대조합니다."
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
  label: "01. 주문 승인과 저장"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/02-path-length
tags: [audit, protection]
measuredVersions: []
lastReviewed: '2026-12-27'
---

감사인이 승인 한도를 넘은 주문 한 건을 골랐습니다. 관리 화면에서는 차단 규칙이 켜져 있고 정책 서버도 거절을 기록했습니다. 주문 번호가 발급됐다면 어느 기록까지 확인해야 할까요?

[사례별로 직접 판단하기](#decision-06) · [추가 실습](#recheck-06) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-06" data-reasons="{&quot;A&quot;:&quot;승인되지 않은 주문을 거절했고 마감 원장에도 없습니다.&quot;,&quot;B&quot;:&quot;거절한 주문이 저장됐습니다. 후속 처리를 멈추고 주문 번호와 시도 번호를 확인하세요.&quot;,&quot;C&quot;:&quot;추가 승인을 받은 주문이 허용되고 저장됐습니다.&quot;,&quot;D&quot;:&quot;승인된 주문을 거절해 정상 업무가 중단됐습니다.&quot;,&quot;E&quot;:&quot;정책 서버의 판정 기록부터 복구하세요. 저장되지 않은 이유를 알 수 없습니다.&quot;,&quot;F&quot;:&quot;거절은 확인했지만 저장 여부는 모릅니다. 마감 원장을 다시 확인하세요.&quot;,&quot;G&quot;:&quot;마감 원장까지 확인하니 거절된 주문은 저장되지 않았습니다.&quot;,&quot;H&quot;:&quot;다른 장치가 막았습니다. 꺼져 있던 이 규칙의 효과는 입증할 수 없습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;설정 화면&quot;, &quot;설정과 판정&quot;, &quot;주문 원장 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**해당 시도의 판정 기록이 있나?**

주문 한 건의 승인 내역, 정책 서버의 판단, 실제 저장 결과를 같은 시도 번호로 맞춥니다. 규칙이 켜져 있고 세 기록이 일치해야 통제가 작동했다고 봅니다. 마감 원장에 없는 주문과 원장을 열지 못한 주문은 구분합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 한도 초과 차단 (A) | 규칙 켜짐 예 · 주문 승인 아니요 · 허용 판정 아니요 · 최종 저장 아니요 |
| 거절 뒤 주문 저장 (B) | 규칙 켜짐 예 · 주문 승인 아니요 · 허용 판정 아니요 · 최종 저장 예 |
| 추가 승인 주문 (C) | 규칙 켜짐 예 · 주문 승인 예 · 허용 판정 예 · 최종 저장 예 |
| 정상 주문 차단 (D) | 규칙 켜짐 예 · 주문 승인 예 · 허용 판정 아니요 · 최종 저장 아니요 |
| 판정 기록 누락 (E) | 규칙 켜짐 예 · 주문 승인 아니요 · 허용 판정 미확인 · 최종 저장 아니요 |
| 원장 조회 장애 (F) | 규칙 켜짐 예 · 주문 승인 아니요 · 허용 판정 아니요 · 최종 저장 미확인 |
| 마감 후 재확인 (G) | 규칙 켜짐 예 · 주문 승인 아니요 · 허용 판정 아니요 · 최종 저장 아니요 |
| 다른 장치가 차단 (H) | 규칙 켜짐 아니요 · 주문 승인 아니요 · 허용 판정 아니요 · 최종 저장 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 거절 기록과 주문 원장이 어긋난 시도

주문 관련 상황 여덟 가지를 비교했습니다. 원장을 조회할 수 없는 경우와 마감된 원장에 주문이 없는 경우는 따로 셉니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 설정 화면 | 입증 7 · 불일치 1 · 판단 보류 0 | B, D, E, F |
| 설정과 판정 | 입증 5 · 불일치 2 · 판단 보류 1 | B, F |
| 주문 원장 대조 | 입증 3 · 불일치 3 · 판단 보류 2 | 없음 |

한도 초과 차단(A)과 거절 뒤 저장(B)은 정책 서버에서 똑같이 보입니다. 거절 로그만 모아 차단 건수를 보고하면 두 번째 주문이 실제로 생성됐다는 사실이 빠집니다.

원장 조회 장애(F)도 설정과 판정까지는 맞습니다. 마감 원장을 다시 확인한 G에서는 주문이 저장되지 않았다는 사실까지 확인할 수 있습니다. 두 시점을 서로 다른 주문으로 합산해 차단율을 내면 안 됩니다.

## 추가 실습 · 판정대로 저장했는데도 잘못된 주문이라면

<section id="recheck-06" data-recheck="{&quot;methods&quot;:[&quot;판정과 저장&quot;,&quot;한도까지 다시 계산&quot;],&quot;outcomes&quot;:[&quot;일치&quot;,&quot;불일치&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;금액 110 · 저장 없음&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 110 · 허용 0 · 저장 0 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;한도 100, 주문 110. 초과 주문을 거절했고 저장하지 않았습니다.&quot;,&quot;reference&quot;:&quot;일치&quot;,&quot;display&quot;:&quot;한도 100 · 금액 110 · 허용 아니요 · 저장 아니요 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;금액 110 · 허용 기록&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 110 · 허용 1 · 저장 1 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;한도 100, 주문 110. 초과 주문을 허용하고 저장했습니다. 두 기록이 일치해도 승인 오류입니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;한도 100 · 금액 110 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;금액 110 · 거절 후 저장&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 110 · 허용 0 · 저장 1 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;한도 100, 주문 110. 거절했지만 저장됐습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;한도 100 · 금액 110 · 허용 아니요 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;금액 90 · 버전 2&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 90 · 허용 1 · 저장 1 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;한도 100, 주문 90. 정상 승인한 주문을 저장했습니다.&quot;,&quot;reference&quot;:&quot;일치&quot;,&quot;display&quot;:&quot;한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;금액 90 · 버전 1&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 90 · 허용 1 · 저장 1 · 정책 버전 2 · 사용 버전 1 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한도 100, 주문 90. 다른 정책 버전의 기록입니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 1 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;원장 시도 번호 2&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 90 · 허용 1 · 저장 1 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 2&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한도 100, 주문 90. 시도 번호가 서로 다릅니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 2&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;저장 기록 미확인&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 90 · 허용 1 · 저장 ? · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;한도 100, 주문 90. 저장 여부를 먼저 확인하세요.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;한도 100 · 금액 90 · 허용 예 · 저장 미확인 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;금액 100&quot;,&quot;inputs&quot;:&quot;한도 100 · 금액 100 · 허용 1 · 저장 1 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;한도 100, 주문 100. 한도와 같은 금액은 허용합니다.&quot;,&quot;reference&quot;:&quot;일치&quot;,&quot;display&quot;:&quot;한도 100 · 금액 100 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

주문 금액이 한도 이하면 허용합니다. 첫 기준은 허용과 저장 여부만 맞춥니다. 다음은 정책 버전과 시도 번호가 같은 기록에서 한도를 다시 적용합니다. 금액과 한도는 같은 가상 단위입니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다.

**판정과 저장 → 한도까지 다시 계산**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 금액 110 · 저장 없음 | 한도 100 · 금액 110 · 허용 아니요 · 저장 아니요 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 일치 → 일치 |
| B · 금액 110 · 허용 기록 | 한도 100 · 금액 110 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 일치 → 불일치 |
| C · 금액 110 · 거절 후 저장 | 한도 100 · 금액 110 · 허용 아니요 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 불일치 → 불일치 |
| D · 금액 90 · 버전 2 | 한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 일치 → 일치 |
| E · 금액 90 · 버전 1 | 한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 1 · 시도 번호 1 · 원장 시도 번호 1 | 일치 → 판단 보류 |
| F · 원장 시도 번호 2 | 한도 100 · 금액 90 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 2 | 일치 → 판단 보류 |
| G · 저장 기록 미확인 | 한도 100 · 금액 90 · 허용 예 · 저장 미확인 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 판단 보류 → 판단 보류 |
| H · 금액 100 | 한도 100 · 금액 100 · 허용 예 · 저장 예 · 정책 버전 2 · 사용 버전 2 · 시도 번호 1 · 원장 시도 번호 1 | 일치 → 일치 |

</details>

</section>

한도가 100인데 110을 허용하고 저장한 B는 두 기록이 일치합니다. 한도를 별도로 적용하니 잘못된 허용이 드러났습니다. 반면 E와 F는 서로 다른 버전이나 시도를 연결한 상태라 결론을 미뤘습니다.

주문 담당자는 거절한 주문이 다른 이유로 실패하지 않았는지도 확인합니다. 이 비교로 주문별 일치 여부를 확인할 수 있지만 특정 장치가 손실을 막았다는 인과관계까지 알 수는 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="주문 번호와 시도 번호로 당시 승인 조건, 실제 판정, 최종 저장 여부를 맞춰 보세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**거절 응답이 나갔어도 원장에 주문이 남았다면 차단에 실패한 것입니다. 후속 처리를 멈추고 주문 정정을 요청하세요.**

먼저 주문 번호, 시도 번호, 정책 버전이 같은 판정 기록과 원장을 대조하세요. 저장된 주문은 정정 담당자에게 이 세 가지를 넘기고, 이후 처리 내역과 정정 결과를 확인하세요.

실습에서는 한도가 100인데도 110을 허용하고 그대로 저장했습니다. 판정과 저장이 일치해도 판정 자체가 틀릴 수 있습니다. 당시 활성화된 규칙이 한도를 넘은 주문을 거절했고 마감 원장에 주문이 없을 때만 차단으로 집계하세요. 원장을 열 수 없으면 판단을 미루세요.

</aside>

```mermaid
flowchart TD
  A{"같은 시도와 정책 버전을 연결했나?"} -->|예| D
  A -->|아니요| A2["다른 시도의 기록을 분리하고 다시 대조"]
  A -->|미확인| A3["판정 기록과 마감 원장 복구"]
  D{"규칙이 켜져 있고 한도에 따른 승인과 실제 판정 및 저장이 일치하나?"} -->|예| D1["해당 주문의 통제 작동 근거 확보"]
  D -->|아니요| D2["불일치 원인 조사"]
  D -->|미확인| D3["대조가 끝날 때까지 판단 보류"]
```

주문 운영자는 주문 번호와 재시도 번호를 분리해 결재, 판정, 저장 기록을 연결합니다. 거절 뒤 저장된 주문의 후속 처리를 멈추고 취소 권한자와 정정 내역을 확인합니다.

첫 실습에서 다른 장치가 차단한 주문(H)은 피해를 막았어도 이 규칙이 작동했다는 증거가 아닙니다. 주문을 되돌린 뒤 정상 주문도 통과하는지 재시험합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run2/observations.csv)

2026년 12월 19일 확인. CA-2는 통제 평가를, AU-3과 AU-6은 기록할 항목과 검토를 다룹니다. 주문별로 판정과 저장 결과를 묶고 한도를 다시 계산하는 방법은 이 실습에서 선택했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, AU-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/06/run2.json) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
