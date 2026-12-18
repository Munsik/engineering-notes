---
title: "서비스 계정은 누가 책임져야 할까?"
description: "담당자 이름이 남아 있어도 새 책임자가 업무와 자격 증명을 인수했는지 확인합니다."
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
  label: "04. 서비스 계정은 누가 책임져야 할까?"
  order: 4
related:
  - security/identity/01-account-cutoff
  - security/identity/02-needed-rights
---

야간 정산은 어젯밤에도 성공했습니다. 그런데 장애 연락망에 있는 담당자는 두 달 전 다른 부서로 옮겼습니다. 아무도 오류를 신고하지 않았다면 이 계정을 그대로 연장해도 될까요?

[사례별로 직접 판단하기](#decision-24) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/plan.json)

## 실습에서 확인할 조건

<section id="decision-24" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;최근 사용&quot;, &quot;인수와 권한 검토&quot;, &quot;교체 양쪽 검증&quot;]" data-outcomes="[&quot;갱신&quot;, &quot;시정 필요&quot;, &quot;판단 보류&quot;]" data-start="0">

**인수와 권한 검토가 끝났나?**

이번 갱신에는 현 담당자의 인수 확인, 업무별 권한 검토, 교체한 자격 증명으로 작업 성공, 이전 증명 거절이 모두 필요합니다. 최근 사용은 참고 기록입니다. 미사용 권한은 정기 작업과 비상 작업까지 확인한 뒤 정리합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 담당자 이동 (A) | 최근 사용 1 · 인수 확인 0 · 권한 정리 1 · 새 증명 성공 1 · 이전 증명 거절 1 |
| 불필요한 쓰기 권한 (B) | 최근 사용 1 · 인수 확인 1 · 권한 정리 0 · 새 증명 성공 1 · 이전 증명 거절 1 |
| 두 증명 모두 유효 (C) | 최근 사용 1 · 인수 확인 1 · 권한 정리 1 · 새 증명 성공 1 · 이전 증명 거절 0 |
| 분기 시험 완료 (D) | 최근 사용 0 · 인수 확인 1 · 권한 정리 1 · 새 증명 성공 1 · 이전 증명 거절 1 |
| 교체 후 작업 실패 (E) | 최근 사용 1 · 인수 확인 1 · 권한 정리 1 · 새 증명 성공 0 · 이전 증명 거절 1 |
| 이전 거절 기록 누락 (F) | 최근 사용 1 · 인수 확인 1 · 권한 정리 1 · 새 증명 성공 1 · 이전 증명 거절 미확인 |
| 복구 후 재시험 (G) | 최근 사용 1 · 인수 확인 1 · 권한 정리 1 · 새 증명 성공 1 · 이전 증명 거절 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 사용 | 갱신 6 · 시정 필요 1 · 판단 보류 0 | A, B, C, D, E, F |
| 인수와 권한 검토 | 갱신 5 · 시정 필요 2 · 판단 보류 0 | C, E, F |
| 교체 양쪽 검증 | 갱신 2 · 시정 필요 4 · 판단 보류 1 | 없음 |

담당자 이동(A)은 사용 이력만 보면 갱신됩니다. 같은 기준은 최근 운영 실행이 없는 분기 시험(D)을 놓칩니다. 분기 시험은 운영 이력과 별도로 교체 후 동작을 확인한 경우입니다.

두 증명이 모두 유효한 경우(C)에는 새 증명으로 실행하는 시험만으로 부족합니다. 반대로 교체 실패(E)는 이전 증명을 거절해도 업무가 멈춥니다. 이전 증명 거절 기록이 누락된 경우(F)는 복구 후 재시험(G)과 구분합니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"인수와 권한 검토가 끝났나?"}
  A -->|예| B["새 작업 성공과 이전 증명 거절 시험"]
  A -->|아니요| C["업무 책임자 지정 후 재검토"]
```

서비스 책임자는 호출하는 작업 목록과 새 담당자의 인수 기록을 관리합니다. 계정 담당자는 변경한 증명의 식별자와 마지막 사용 시각만 기록하고, 장애 시 승인한 복구 수단으로 전환합니다.

무중단 교체를 위해 잠시 두 증명을 허용했다면 종료 시각을 정하고 그때 다시 시험합니다. 이 실습은 교체 완료 시점에 내리는 결정입니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2, IA-5, PS-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
