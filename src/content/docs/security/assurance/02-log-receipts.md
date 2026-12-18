---
title: "보안 로그가 수집되고 있다는 것을 어떻게 검증할까?"
description: "수집기와 저장소의 건수가 같아도 빠진 이벤트를 찾는 방법을 살펴봅니다."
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
  label: "02. 보안 로그가 수집되고 있다는 것을 어떻게 검증할까?"
  order: 2
related:
  - security/assurance/01-enforcement-proof
  - security-detection/04-event-link
---

테스트 이벤트 두 건을 발생시켰고 저장소에서도 두 줄이 검색됩니다. 그런데 두 줄의 이벤트 번호가 같습니다. 누락이 발생한 곳은 수집기 앞일까요, 뒤일까요?

[사례별로 직접 판단하기](#decision-12) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/plan.json)

## 실습에서 확인할 조건

<section id="decision-12" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;수집기 접수&quot;, &quot;검색 결과 존재&quot;, &quot;번호별 대사&quot;]" data-outcomes="[&quot;통과&quot;, &quot;조치 필요&quot;, &quot;판단 보류&quot;]" data-start="0">

**발행 번호가 수집기에도 있나?**

한 행은 발행 원장에 남긴 이벤트 번호 하나의 점검 결과입니다. 발생부터 5분 이내 수집기에서 확인하고 저장소에서 같은 번호를 정확히 한 번 찾아야 통과합니다. 시간은 발생부터 첫 검색까지의 분입니다. 0건은 마감 후 확인한 값입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 중복 재시도 (A) | 수집 확인 1 · 저장 건수 2 · 검색까지 분 1 |
| 저장 전 누락 (B) | 수집 확인 1 · 저장 건수 0 · 검색까지 분 미확인 |
| 수집 전 누락 (C) | 수집 확인 0 · 저장 건수 0 · 검색까지 분 미확인 |
| 기한 내 도착 (D) | 수집 확인 1 · 저장 건수 1 · 검색까지 분 5 |
| 늦은 도착 (E) | 수집 확인 1 · 저장 건수 1 · 검색까지 분 6 |
| 저장소 조회 장애 (F) | 수집 확인 1 · 저장 건수 미확인 · 검색까지 분 미확인 |
| 장애 후 기록 복원 (G) | 수집 확인 1 · 저장 건수 1 · 검색까지 분 3 |
| 승인된 시험 로그 (H) | 수집 확인 1 · 저장 건수 1 · 검색까지 분 2 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 수집기 접수 | 통과 7 · 조치 필요 1 · 판단 보류 0 | A, B, E, F |
| 검색 결과 존재 | 통과 5 · 조치 필요 2 · 판단 보류 1 | A, E |
| 번호별 대사 | 통과 3 · 조치 필요 4 · 판단 보류 1 | 없음 |

중복 재시도(A)와 저장 전 누락(B)만 합치면 원장은 두 번호, 검색 결과도 두 줄입니다. 실제로 찾을 수 있는 번호는 하나입니다. 수집기에는 두 번호가 모두 있으므로 저장 응답과 재시도 처리를 먼저 확인할 수 있습니다.

늦은 도착(E)은 검색되더라도 5분 안에 대응하는 업무에서는 늦습니다. 조회 장애(F)는 0건이라고 적을 수 없습니다. 복구 뒤의 기록(G)은 장애 전 첫 검색 시각까지 확인한 별도 상황입니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"발행 번호가 수집기에도 있나?"}
  A -->|예| B["최종 저장 건수와 첫 검색 시각 대조"]
  A -->|아니요| C["발행과 수집 사이 확인"]
```

수집 담당자는 발행 목록에서 시작해 단계마다 사라진 번호와 두 번 이상 나타난 번호를 따로 뽑습니다. 재처리할 때는 누락된 번호부터 좁혀 보내고 중복과 지연을 다시 셉니다.

발행 프로그램 자체가 기록을 남기지 못했다면 이 대사에는 들어오지 않습니다. 중요한 업무는 주문 원장 같은 별도 기록에서 역으로 확인하세요. 입력한 시간은 실제 수집 지연 측정값이 아닙니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-5, AU-12, AU-8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
