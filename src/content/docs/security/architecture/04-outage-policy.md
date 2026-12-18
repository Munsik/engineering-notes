---
title: "보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?"
description: "승인 서비스 장애 중에도 계속할 수 있는 조회와 멈춰야 하는 지급을 구분합니다."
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
  label: "04. 보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?"
  order: 4
related:
  - security/architecture/01-control-placement
  - security/assurance/01-enforcement-proof
---

승인 서비스가 멈춘 사이 고객은 잔액을 확인하려 하고 자금팀은 지급을 요청합니다. 두 업무를 모두 막으면 어떤 일이 생길까요? 복구 뒤 대기 중인 지급을 누가 다시 승인해야 할까요?

[사례별로 직접 판단하기](#decision-13) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/plan.json)

## 실습에서 확인할 조건

<section id="decision-13" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;0&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;0&quot;, &quot;?&quot;]}" data-methods="[&quot;장애 중 모두 허용&quot;, &quot;장애 중 모두 거절&quot;, &quot;제한 조회만 예외&quot;]" data-outcomes="[&quot;진행&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**온라인 승인 결과를 확인할 수 있나?**

조회 1은 사전 승인된 축약 조회입니다. 장애 중에는 이 조회만 유효한 대체 증명으로 계속합니다. 지급 0은 확인 전까지 보류합니다. 정상 시에는 온라인 승인 결과를 따릅니다. 장애와 거절을 구분합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 정상 지급 (A) | 조회 가능 1 · 온라인 승인 1 · 축약 조회 0 · 유효한 대체 증명 0 |
| 잔액 확인 (B) | 조회 가능 0 · 온라인 승인 미확인 · 축약 조회 1 · 유효한 대체 증명 1 |
| 대기 지급 (C) | 조회 가능 0 · 온라인 승인 미확인 · 축약 조회 0 · 유효한 대체 증명 1 |
| 만료된 대체 증명 (D) | 조회 가능 0 · 온라인 승인 미확인 · 축약 조회 1 · 유효한 대체 증명 0 |
| 복구 후 기한 경과 (E) | 조회 가능 1 · 온라인 승인 0 · 축약 조회 0 · 유효한 대체 증명 1 |
| 재승인 지급 (F) | 조회 가능 1 · 온라인 승인 1 · 축약 조회 0 · 유효한 대체 증명 0 |
| 증명 기록 누락 (G) | 조회 가능 0 · 온라인 승인 미확인 · 축약 조회 1 · 유효한 대체 증명 미확인 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 장애 중 모두 허용 | 진행 6 · 거절 1 · 판단 보류 0 | C, D, G |
| 장애 중 모두 거절 | 진행 2 · 거절 5 · 판단 보류 0 | B, C, D, G |
| 제한 조회만 예외 | 진행 3 · 거절 1 · 판단 보류 3 | 없음 |

장애 중 일괄 허용하면 대기 지급(C)까지 진행됩니다. 반대로 모두 거절하면 유효한 대체 증명이 있는 잔액 확인(B)이 막힙니다. 두 건 모두 승인 서비스는 같은 상태입니다. 업무별로 허용한 대안이 다릅니다.

만료된 증명(D)은 대체 수단으로 쓸 수 없습니다. 복구 뒤 기한이 지났다고 확인한 지급(E)은 거절하고 다시 승인한 지급(F)만 진행합니다. 보류를 최종 거절로 기록하면 재처리 목록에 남기기 어렵습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"온라인 승인 결과를 확인할 수 있나?"}
  A -->|예| B["최신 승인 결과 적용"]
  A -->|아니요| C["대체 증명이 있는 축약 조회만 진행"]
```

자금팀은 장애 중 쌓인 지급 번호와 이미 처리된 번호부터 대조합니다. 조회 담당자는 대체 증명의 기한과 노출한 항목을 확인합니다. 복구 시 정상 경로로 전환하고 예외를 해제합니다.

잔액 조회조차 허용할 수 없는 업무라면 축약 조회도 보류합니다. 실제 대기열의 처리 능력과 고객 대기 시간은 이 판정표에서 알 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/13-outage-policy/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · SC-24, CP-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
