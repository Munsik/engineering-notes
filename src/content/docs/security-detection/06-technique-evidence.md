---
title: "MITRE ATT&CK 매핑이 많으면 탐지 범위도 넓을까?"
description: "기법 이름을 붙인 수와 실제 시험에서 경보가 도착한 행위를 따로 셉니다."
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
---

두 탐지 룰이 같은 행위에 서로 다른 기법 이름을 붙였습니다. 세 번째 룰은 아무 기법도 표시하지 않았지만 관제 화면에 정확한 경보를 보냈습니다. 다음 시험에서 빠진 행위는 무엇일까요?

[사례별로 직접 판단하기](#decision-16) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/plan.json)

## 실습에서 확인할 조건

<section id="decision-16" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;]}" data-methods="[&quot;매핑 존재&quot;, &quot;룰 판정까지&quot;, &quot;관제 도착까지&quot;]" data-outcomes="[&quot;검증됨&quot;, &quot;검증 실패&quot;, &quot;판단 보류&quot;]" data-start="1">

**행위별 시험 결과가 있나?**

분모는 서로 다른 방어 시험 여섯 건입니다. 각 행위에 시험 기록, 올바른 룰 판정, 관제 도착이 모두 있어야 검증으로 셉니다. 매핑은 연결한 기법 수입니다. 실제 ATT&CK 기법을 실행하거나 제품별 탐지율을 비교하지 않습니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 권한 변경 (A) | 매핑 수 2 · 시험 실행 1 · 룰 일치 1 · 관제 도착 1 |
| 승인 누락 전송 (B) | 매핑 수 3 · 시험 실행 1 · 룰 일치 0 · 관제 도착 0 |
| 계정 회수 뒤 사용 (C) | 매핑 수 0 · 시험 실행 1 · 룰 일치 1 · 관제 도착 1 |
| 미실시 복구 시험 (D) | 매핑 수 1 · 시험 실행 0 · 룰 일치 미확인 · 관제 도착 미확인 |
| 전달 실패 (E) | 매핑 수 1 · 시험 실행 1 · 룰 일치 1 · 관제 도착 0 |
| 재시도 접수증 누락 (F) | 매핑 수 1 · 시험 실행 1 · 룰 일치 1 · 관제 도착 미확인 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 6건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 매핑 존재 | 검증됨 5 · 검증 실패 1 · 판단 보류 0 | B, C, D, E, F |
| 룰 판정까지 | 검증됨 4 · 검증 실패 1 · 판단 보류 1 | E, F |
| 관제 도착까지 | 검증됨 2 · 검증 실패 2 · 판단 보류 2 | 없음 |

매핑은 모두 8개입니다. 기법 이름이 하나라도 붙은 행위는 여섯 개 중 다섯입니다. 관제 도착까지 확인한 행위는 권한 변경(A)과 회수 뒤 사용(C) 두 개입니다. 후자에는 기법 이름조차 없었습니다.

승인 누락 전송(B)은 룰에서 놓쳤고 전달 실패(E)는 룰이 판정한 뒤에 끊겼습니다. 복구 시험(D)은 미실시, 재시도(F)는 접수증 누락입니다. 확인하지 못한 두 건을 모두 미탐으로 합치지 않았습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"행위별 시험 결과가 있나?"}
  A -->|예| B["판정과 관제 접수 번호 연결"]
  A -->|아니요| C["미실시 항목으로 남김"]
```

탐지 담당자는 행위마다 입력과 기대 판정을 기록하고 관제 담당자는 도착한 경보 번호를 붙입니다. 전달 문제를 고친 뒤에는 이미 성공한 경로도 다시 확인합니다.

목적이 설계 문서의 빈칸을 찾는 일이라면 매핑이 없는 행위(C)부터 봅니다. 실제 경보 수신이 목적이라면 미탐과 전달 실패부터 고칩니다. 여섯 행은 전체 ATT&CK 모집단이 아닙니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/16-technique-evidence/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-2, SI-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [MITRE ATT&CK](https://attack.mitre.org/resources/pre-introduction/) · 전체 매핑을 목표로 삼을 때의 한계
