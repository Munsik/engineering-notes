---
title: "보안 로그가 수집되고 있다는 것을 어떻게 검증할까?"
description: "수집기와 저장소의 건수가 같아도 중복이 누락을 가릴 수 있습니다. 이벤트 ID별로 대조하고 룰 실행 시점에 조회할 수 있었는지도 확인합니다."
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
  label: "02. 로그 수신과 검색 시각"
  order: 2
related:
  - security/assurance/01-enforcement-proof
  - security-detection/04-event-link
tags: [audit, ingest]
measuredVersions: []
lastReviewed: '2026-12-27'
---

테스트 이벤트 두 건을 발생시켰고 저장소에서도 두 줄이 검색됩니다. 그런데 두 줄의 이벤트 번호가 같습니다. 누락이 발생한 곳은 수집기 앞일까요, 뒤일까요?

[사례별로 직접 판단하기](#decision-12) · [추가 실습](#recheck-12) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-12" data-reasons="{&quot;A&quot;:&quot;같은 번호로 두 건이 검색됐습니다. 재시도 기록을 확인하세요.&quot;,&quot;B&quot;:&quot;접수한 번호가 저장소에 없습니다.&quot;,&quot;C&quot;:&quot;발행부터 수집기 접수까지의 경로를 확인하세요.&quot;,&quot;D&quot;:&quot;정확히 5분에 한 건이 검색돼 기한을 지켰습니다.&quot;,&quot;E&quot;:&quot;6분 뒤 검색돼 기한을 넘겼습니다.&quot;,&quot;F&quot;:&quot;저장소 조회를 복구한 뒤 같은 번호를 다시 찾으세요.&quot;,&quot;G&quot;:&quot;복구한 기록에서 3분 안에 한 건이 검색됐습니다.&quot;,&quot;H&quot;:&quot;접수 뒤 한 건만 검색됐고 기한도 지켰습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;수집기 접수&quot;, &quot;검색 결과 존재&quot;, &quot;번호별 대사&quot;]" data-outcomes="[&quot;통과&quot;, &quot;조치 필요&quot;, &quot;판단 보류&quot;]" data-start="0">

**발행 번호가 수집기에도 있나?**

한 행은 발행 원장에 남긴 이벤트 번호 하나의 점검 결과입니다. 첫 표는 수집기 접수 여부, 저장된 복사본 수, 발행 후 처음 검색되기까지 걸린 시간을 비교합니다. 접수 기록이 있고 발생 후 5분 이내에 같은 번호가 정확히 한 번 검색돼야 합니다. 시간은 발생부터 첫 검색까지의 분입니다. 0건은 마감 후 확인한 값입니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 중복 재시도 (A) | 수집 확인 예 · 저장 건수 2 · 검색까지 걸린 시간(분) 1 |
| 저장 전 누락 (B) | 수집 확인 예 · 저장 건수 0 · 검색까지 걸린 시간(분) 미확인 |
| 수집 전 누락 (C) | 수집 확인 아니요 · 저장 건수 0 · 검색까지 걸린 시간(분) 미확인 |
| 기한 내 도착 (D) | 수집 확인 예 · 저장 건수 1 · 검색까지 걸린 시간(분) 5 |
| 늦은 도착 (E) | 수집 확인 예 · 저장 건수 1 · 검색까지 걸린 시간(분) 6 |
| 저장소 조회 장애 (F) | 수집 확인 예 · 저장 건수 미확인 · 검색까지 걸린 시간(분) 미확인 |
| 장애 후 기록 복원 (G) | 수집 확인 예 · 저장 건수 1 · 검색까지 걸린 시간(분) 3 |
| 승인된 시험 로그 (H) | 수집 확인 예 · 저장 건수 1 · 검색까지 걸린 시간(분) 2 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 검색 결과 두 줄에 남은 이벤트 번호

여덟 사례 중 D와 E는 각각 한 번씩 검색됩니다. 첫 검색까지 각각 5분과 6분이 걸린 것으로 설정했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 수집기 접수 | 통과 7 · 조치 필요 1 · 판단 보류 0 | A, B, E, F |
| 검색 결과 존재 | 통과 5 · 조치 필요 2 · 판단 보류 1 | A, E |
| 번호별 대사 | 통과 3 · 조치 필요 4 · 판단 보류 1 | 없음 |

중복 재시도(A)와 저장 전 누락(B)만 합치면 원장은 두 번호, 검색 결과도 두 줄입니다. 실제로 찾을 수 있는 번호는 하나입니다. 두 이벤트가 모두 수집기에 도착했으므로 저장 응답과 재시도 처리를 먼저 확인할 수 있습니다.

늦은 도착(E)은 검색되더라도 5분 안에 대응하는 업무에서는 늦습니다. 조회 장애(F)는 0건이라고 적을 수 없습니다. 복구 뒤의 기록(G)은 장애 전 첫 검색 시각까지 확인한 별도 상황입니다.

## 추가 실습 · 검색이 수집보다 빨랐다면

<section id="recheck-12" data-recheck="{&quot;methods&quot;:[&quot;건수와 상한&quot;,&quot;순서와 단계별 기한&quot;],&quot;outcomes&quot;:[&quot;통과&quot;,&quot;조치 필요&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;접수 1분 · 검색 3분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 1 → 3 · 저장 건수 1&quot;,&quot;reference&quot;:&quot;통과&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;검색 −1분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 -1 · 저장 건수 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;발행 1분 전에 검색됐다는 기록입니다. 5분을 넘었는지만 보면 통과합니다. 지연을 계산하기 전에 시계와 시각 기록을 확인하세요.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 -1 · 저장 건수 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;접수 4분 · 검색 3분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 4 · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;3분에 검색됐는데 접수는 4분입니다. 두 시각 모두 5분 이내지만 순서가 뒤집혔습니다. 시계와 이벤트 번호를 확인하세요.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;수집기 접수 분 4 · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;검색 5분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 5 · 저장 건수 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 1 → 5 · 저장 건수 1&quot;,&quot;reference&quot;:&quot;통과&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 5 · 저장 건수 1&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;검색 6분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 6 · 저장 건수 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 1 → 6 · 저장 건수 1&quot;,&quot;reference&quot;:&quot;조치 필요&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 6 · 저장 건수 1&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;접수 시각 미확인&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 ? · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → ? → 3 · 저장 건수 1&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;수집기 접수 분 미확인 · 최초 검색 분 3 · 저장 건수 1&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;저장 2건&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 2&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 1 → 3 · 저장 건수 2&quot;,&quot;reference&quot;:&quot;조치 필요&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 2&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;저장 0건&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 ? · 저장 건수 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 1 → ? · 저장 건수 0&quot;,&quot;reference&quot;:&quot;조치 필요&quot;,&quot;display&quot;:&quot;수집기 접수 분 1 · 최초 검색 분 미확인 · 저장 건수 0&quot;,&quot;target&quot;:&quot;0&quot;},&quot;I&quot;:{&quot;name&quot;:&quot;접수 6분 · 검색 7분&quot;,&quot;inputs&quot;:&quot;수집기 접수 분 6 · 최초 검색 분 7 · 저장 건수 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;발행 → 접수 → 검색 순서(분) · 0 → 6 → 7 · 저장 건수 1&quot;,&quot;reference&quot;:&quot;조치 필요&quot;,&quot;display&quot;:&quot;수집기 접수 분 6 · 최초 검색 분 7 · 저장 건수 1&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

발행 시각을 0분으로 둡니다. 첫 기준은 검색된 복사본이 한 건이고 검색 시각이 5분 이내인지만 봅니다. 두 번째 기준에서는 발행, 수집기 접수, 검색 순서도 확인합니다. 두 단계 모두 발행 후 5분 안에 끝나야 합니다.

추가 시험 9건입니다. 사례 번호는 A부터 다시 시작합니다.

**건수와 상한 → 순서와 단계별 기한**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 접수 1분 · 검색 3분 | 수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 1 | 통과 → 통과 |
| B · 검색 −1분 | 수집기 접수 분 1 · 최초 검색 분 -1 · 저장 건수 1 | 통과 → 판단 보류 |
| C · 접수 4분 · 검색 3분 | 수집기 접수 분 4 · 최초 검색 분 3 · 저장 건수 1 | 통과 → 판단 보류 |
| D · 검색 5분 | 수집기 접수 분 1 · 최초 검색 분 5 · 저장 건수 1 | 통과 → 통과 |
| E · 검색 6분 | 수집기 접수 분 1 · 최초 검색 분 6 · 저장 건수 1 | 조치 필요 → 조치 필요 |
| F · 접수 시각 미확인 | 수집기 접수 분 미확인 · 최초 검색 분 3 · 저장 건수 1 | 통과 → 판단 보류 |
| G · 저장 2건 | 수집기 접수 분 1 · 최초 검색 분 3 · 저장 건수 2 | 조치 필요 → 조치 필요 |
| H · 저장 0건 | 수집기 접수 분 1 · 최초 검색 분 미확인 · 저장 건수 0 | 조치 필요 → 조치 필요 |
| I · 접수 6분 · 검색 7분 | 수집기 접수 분 6 · 최초 검색 분 7 · 저장 건수 1 | 조치 필요 → 조치 필요 |

</details>

</section>

B의 검색 시각은 발행 1분 전이고 C는 접수보다 1분 빠릅니다. 두 건 모두 첫 검사에서 통과했지만 시각 순서를 넣으면 보류됩니다. D는 5분에 검색됐고 E는 6분이 걸렸습니다.

수집 담당자는 시계 오차와 이벤트 번호 재사용부터 확인합니다. 접수 이력이 없는 F를 복원하기 전에 재전송하면 중복이 생길 수 있습니다. 시간은 합성 입력이며 실제 pipeline의 지연을 재지 않았습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="원본 이벤트 번호로 수집기 접수와 첫 검색 시각을 찾고 시각이 뒤집힌 경우 시계를 점검하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**지금 검색된다는 사실만으로는 룰 실행 당시에도 보였는지 알 수 없습니다. 그때의 조회 기록을 확인하세요.**

검색 결과가 두 줄이어도 같은 번호가 두 번 나오면 다른 이벤트의 누락을 가립니다. 실습에서는 접수보다 검색 시각이 빠른 기록도 있었습니다.

시험 이벤트 번호별로 접수 시각, 처음 검색 결과에 나타난 시각, 저장 건수를 기록하세요. 이 실습의 목표는 한 건만 저장되고 발행 후 5분 안에 검색되는 것입니다. 누락과 중복은 경로를 추적하세요. 시각 순서가 뒤집히면 시계와 기록을 먼저 확인한 뒤 지연을 계산하세요.

이벤트가 나중에 검색되면 처음 조회했을 때 빠졌다는 기록과 처음 검색 결과에 나타난 시각을 함께 남기세요. 당시의 조회 기록이 없으면 룰 실행 시점에 보였는지는 미확인으로 두세요.

</aside>

아래는 접수 시각까지 확인하는 추가 실습의 흐름입니다. 기본 실습의 접수 여부만으로는 시각 역전을 찾을 수 없습니다.

```mermaid
flowchart TD
  A{"마감 후 같은 번호가 한 번만 검색됐나?"} -->|예| B
  A -->|아니요| A1["누락 또는 중복 조사"]
  A -->|미확인| A2["검색 복구 후 재조회"]
  B{"발행, 접수, 첫 검색 시각이 순서대로인가?"} -->|예| C
  B -->|역전| B1["판단 보류 후 시계와 기록 확인"]
  B -->|미확인| B2["판단 보류 후 누락된 시각 복구"]
  C{"발행부터 첫 검색까지 5분 이내인가?"} -->|예| C1["이번 시험 통과"]
  C -->|아니요| C2["단계별 지연 조사"]
```

수집 담당자는 발행 목록에서 시작해 단계마다 사라진 번호와 두 번 이상 나타난 번호를 따로 뽑습니다. 재처리할 때는 누락된 번호부터 좁혀 보내고 중복과 지연을 다시 셉니다.

발행 프로그램 자체가 기록을 남기지 못했다면 이 대사에는 들어오지 않습니다. 중요한 업무는 주문 원장 같은 별도 기록에서 역으로 확인하세요. 입력한 시간은 실제 수집 지연 측정값이 아닙니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/12-log-receipts/run2/observations.csv)

2026년 12월 19일 확인. AU-12는 감사 기록 생성, AU-8은 시각 기록, AU-5는 기록 과정의 장애 대응을 다룹니다. 발행 후 5분 이내에 한 번만 검색돼야 한다는 목표는 이 사례에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AU-5, AU-12, AU-8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/12/run2.json)
