---
title: "보안 정책이 설정되어 있으면 통제도 작동하고 있을까?"
description: "차단 규칙이 켜진 시간과 실제 주문이 저장된 시간을 대조합니다."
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
  label: "01. 보안 정책이 설정되어 있으면 통제도 작동하고 있을까?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/02-path-length
---

감사인이 승인 한도를 넘은 주문 한 건을 골랐습니다. 관리 화면에서는 차단 규칙이 켜져 있고 정책 서버도 거절을 기록했습니다. 주문 번호가 발급됐다면 어느 기록까지 확인해야 할까요?

[사례별로 직접 판단하기](#decision-06) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/plan.json)

## 실습에서 확인할 조건

<section id="decision-06" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;설정 화면&quot;, &quot;설정과 판정&quot;, &quot;주문 원장 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**해당 시도의 판정 기록이 있나?**

주문 시도별로 당시 규칙이 켜져 있었고, 승인 여부에 맞는 판정이 있었으며, 최종 저장 결과까지 일치해야 작동을 입증한 것으로 봅니다. 미저장은 마감된 원장의 확인값입니다. 원장을 열 수 없으면 미확인으로 둡니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 한도 초과 차단 (A) | 규칙 켜짐 1 · 주문 승인 0 · 허용 판정 0 · 최종 저장 0 |
| 거절 뒤 주문 저장 (B) | 규칙 켜짐 1 · 주문 승인 0 · 허용 판정 0 · 최종 저장 1 |
| 추가 승인 주문 (C) | 규칙 켜짐 1 · 주문 승인 1 · 허용 판정 1 · 최종 저장 1 |
| 정상 주문 차단 (D) | 규칙 켜짐 1 · 주문 승인 1 · 허용 판정 0 · 최종 저장 0 |
| 판정 기록 누락 (E) | 규칙 켜짐 1 · 주문 승인 0 · 허용 판정 미확인 · 최종 저장 0 |
| 원장 조회 장애 (F) | 규칙 켜짐 1 · 주문 승인 0 · 허용 판정 0 · 최종 저장 미확인 |
| 마감 후 재확인 (G) | 규칙 켜짐 1 · 주문 승인 0 · 허용 판정 0 · 최종 저장 0 |
| 다른 장치가 차단 (H) | 규칙 켜짐 0 · 주문 승인 0 · 허용 판정 0 · 최종 저장 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 설정 화면 | 입증 7 · 불일치 1 · 판단 보류 0 | B, D, E, F |
| 설정과 판정 | 입증 5 · 불일치 2 · 판단 보류 1 | B, F |
| 주문 원장 대조 | 입증 3 · 불일치 3 · 판단 보류 2 | 없음 |

한도 초과 차단(A)과 거절 뒤 저장(B)은 정책 서버에서 똑같이 보입니다. 거절 로그만 모아 차단 건수를 보고하면 두 번째 주문이 실제로 생성됐다는 사실이 빠집니다.

원장 조회 장애(F)도 설정과 판정까지는 맞습니다. 마감 후 재확인(G)에서 미저장을 확인해야 한 건을 설명할 수 있습니다. 두 시점을 서로 다른 주문으로 합산해 차단율을 내면 안 됩니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"해당 시도의 판정 기록이 있나?"}
  A -->|예| B["주문 원장의 최종 상태 대조"]
  A -->|아니요| C["없으면 기록 복원 후 다시 판정"]
```

주문 운영자는 주문 번호와 재시도 번호를 분리해 결재, 판정, 저장 기록을 연결합니다. 거절 뒤 저장된 주문의 후속 처리를 멈추고 취소 권한자와 정정 내역을 확인합니다.

다른 장치가 차단한 주문(H)은 피해를 막았어도 이 규칙이 작동했다는 증거가 아닙니다. 주문을 되돌린 뒤 정상 주문도 통과하는지 재시험합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/06-enforcement-proof/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, AU-3, AU-6](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
