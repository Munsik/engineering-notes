---
title: "MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?"
description: "기법을 연결한 건수와 시험 실행, 룰 일치, 경보 수신을 구분해 보고합니다."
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
  label: "06. MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?"
  order: 6
related:
  - security-detection/04-event-link
  - security-detection/05-alert-exceptions
tags: [alerts, audit]
measuredVersions: []
lastReviewed: '2026-12-28'
---

관제팀이 탐지 현황을 보고하려고 합니다. 한 행위에 기법 이름이 여러 개 붙어 있고, 다른 행위에는 이름이 하나도 없습니다. 어느 행위에서 경보가 실제로 도착했는지는 무엇으로 확인할까요?

[사례별로 직접 판단하기](#decision-16) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 6건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-16" data-reasons="{&quot;A&quot;:&quot;룰이 반응했고 관제팀도 경보를 받았습니다.&quot;,&quot;B&quot;:&quot;기법 세 개를 연결했지만 위반 시험에서 룰이 반응하지 않았습니다.&quot;,&quot;C&quot;:&quot;기법 표시가 없어도 시험 경보가 관제팀에 도착했습니다.&quot;,&quot;D&quot;:&quot;시험을 실행한 뒤 판단하세요.&quot;,&quot;E&quot;:&quot;룰은 반응했지만 관제팀에 경보가 도착하지 않았습니다.&quot;,&quot;F&quot;:&quot;재시도에 해당하는 수신 기록을 복구하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;]}" data-methods="[&quot;매핑 존재&quot;, &quot;룰 판정까지&quot;, &quot;관제 도착까지&quot;]" data-outcomes="[&quot;검증됨&quot;, &quot;검증 실패&quot;, &quot;판단 보류&quot;]" data-start="1">

**행위별 시험 결과가 있나?**

ATT&CK 매핑은 탐지 규칙에 관련 공격 기법을 연결해 두는 일입니다. 여기서는 시험 대상으로 선정한 여섯 행위를 비교합니다. 시험 실행과 올바른 판정, 관제팀의 경보 수신까지 확인해야 검증한 것으로 봅니다. 실제 공격 기법을 실행하거나 제품 성능을 측정하지 않았습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 권한 변경 (A) | 연결한 기법 수 2 · 시험 실행 예 · 룰 일치 예 · 관제 도착 예 |
| 승인 누락 전송 (B) | 연결한 기법 수 3 · 시험 실행 예 · 룰 일치 아니요 · 관제 도착 아니요 |
| 계정 회수 뒤 사용 (C) | 연결한 기법 수 0 · 시험 실행 예 · 룰 일치 예 · 관제 도착 예 |
| 미실시 복구 시험 (D) | 연결한 기법 수 1 · 시험 실행 아니요 · 룰 일치 미확인 · 관제 도착 미확인 |
| 전달 실패 (E) | 연결한 기법 수 1 · 시험 실행 예 · 룰 일치 예 · 관제 도착 아니요 |
| 재시도 접수증 누락 (F) | 연결한 기법 수 1 · 시험 실행 예 · 룰 일치 예 · 관제 도착 미확인 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 기법을 연결한 행위와 경보를 받은 행위

여섯 행위 중 복구 시험(D)은 실행 전이고 재시도(F)는 경보 수신 기록이 없습니다. 두 경우 모두 경보 수신 여부를 확정할 수 없습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 매핑 존재 | 검증됨 5 · 검증 실패 1 · 판단 보류 0 | B, C, D, E, F |
| 룰 판정까지 | 검증됨 4 · 검증 실패 1 · 판단 보류 1 | E, F |
| 관제 도착까지 | 검증됨 2 · 검증 실패 2 · 판단 보류 2 | 없음 |

매핑은 모두 8개입니다. 기법 이름이 하나라도 붙은 행위는 여섯 개 중 다섯입니다. 관제팀이 경보를 받은 행위는 권한 변경(A)과 회수 뒤 사용(C) 두 개입니다. 후자에는 기법 이름조차 없었습니다.

승인 누락 전송(B)은 룰에서 놓쳤고 전달 실패(E)는 룰이 판정한 뒤에 끊겼습니다. D와 F를 미탐으로 합치면 시험을 하지 않은 경우와 전달 기록을 잃은 경우가 섞입니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="시험 번호별로 실행 기록, 룰 판정, 관제팀 수신 기록 중 어디까지 확인했는지 표시하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**기법 연결 8건을 탐지 8건으로 보고하지 마세요.**

가상 행위 6개에 기법을 8번 연결했습니다. 5개를 시험한 것으로 설정했고 그중 2개에서 경보 수신을 확인했습니다. 하나는 기법을 연결하지 않은 행위였습니다.

탐지 담당자는 시험 번호별로 룰 판정과 수신 기록을 대조하세요. 룰이 놓친 건과 전달에 실패한 건은 각각 수정한 뒤 재시험하세요. 미실시 1건은 일정을 잡고, 수신 여부를 모르는 1건은 기록을 복구한 뒤 판단하세요.

미실시 항목에는 시험 담당자를, 수신 여부가 불분명한 항목에는 전달 경로 담당자를 지정하세요. 재시험 전에 확보할 기록이 다릅니다.

</aside>

```mermaid
flowchart TD
  A{"해당 시험을 실행했나?"} -->|예| D
  A -->|아니요| A2["미실시로 남기고 시험 예약"]
  A -->|미확인| A3["실행 이력 복구"]
  D{"룰이 일치하고 관제팀이 경보를 받았나?"} -->|예| D1["해당 시험의 탐지 확인"]
  D -->|아니요| D2["판정과 전달 중 실패 지점 확인"]
  D -->|미확인| D3["관제 수신 기록 복구"]
```

재시험에는 이전에 경보를 받았던 권한 변경(A)도 포함하세요. 전달 경로를 고친 뒤 기존 경보가 계속 도착하는지 확인할 수 있습니다.

목적이 설계 문서의 빈칸을 찾는 일이라면 매핑이 없는 행위(C)부터 봅니다. 실제 경보 수신이 목적이라면 미탐과 전달 실패부터 고칩니다. 여섯 행은 전체 ATT&CK 모집단이 아닙니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run2/observations.csv)

2026년 12월 19일 확인. CA-2와 SI-4는 통제 평가와 시스템 감시를 다룹니다. 이 실습에서는 시험 실행, 규칙 일치, 관제팀 수신을 각각 확인합니다. 기법을 목록에 연결한 것만으로는 세 단계를 확인할 수 없습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [MITRE ATT&CK](https://attack.mitre.org/resources/pre-introduction/) · 전체 매핑을 목표로 삼을 때의 한계
