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
tags: [access, automation]
measuredVersions: []
lastReviewed: '2026-12-28'
---

야간 정산은 어젯밤에도 성공했습니다. 그런데 장애 연락망에 있는 담당자는 두 달 전 다른 부서로 옮겼습니다. 아무도 오류를 신고하지 않았다면 이 계정을 그대로 연장해도 될까요?

[사례별로 직접 판단하기](#decision-24) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-24" data-reasons="{&quot;A&quot;:&quot;최근 사용 기록이 있어도 새 담당자가 인수하지 않았습니다.&quot;,&quot;B&quot;:&quot;불필요한 쓰기 권한부터 정리하세요.&quot;,&quot;C&quot;:&quot;기존 인증 정보가 여전히 유효합니다.&quot;,&quot;D&quot;:&quot;최근 사용은 없지만 인수와 권한 검토, 교체 시험을 마쳤습니다.&quot;,&quot;E&quot;:&quot;새 인증 정보로 정기 작업을 실행하지 못했습니다.&quot;,&quot;F&quot;:&quot;이전 인증 정보로 접근이 거절됐는지 확인하세요.&quot;,&quot;G&quot;:&quot;재시험에서 새 인증 정보만 작동했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;최근 사용&quot;, &quot;인수와 권한 검토&quot;, &quot;교체 양쪽 검증&quot;]" data-outcomes="[&quot;갱신&quot;, &quot;시정 필요&quot;, &quot;판단 보류&quot;]" data-start="0">

**인수와 권한 검토가 끝났나?**

갱신 전에는 새 담당자가 업무를 인수했는지, 필요한 권한만 남겼는지 확인합니다. 새 인증 정보로 작업에 성공하고 이전 인증 정보로는 접근이 거절돼야 합니다. 최근 사용 기록은 참고만 합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 담당자 이동 (A) | 최근 사용 예 · 인수 확인 아니요 · 권한 정리 예 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 예 |
| 불필요한 쓰기 권한 (B) | 최근 사용 예 · 인수 확인 예 · 권한 정리 아니요 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 예 |
| 두 증명 모두 유효 (C) | 최근 사용 예 · 인수 확인 예 · 권한 정리 예 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 아니요 |
| 분기 시험 완료 (D) | 최근 사용 아니요 · 인수 확인 예 · 권한 정리 예 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 예 |
| 교체 후 작업 실패 (E) | 최근 사용 예 · 인수 확인 예 · 권한 정리 예 · 새 인증 정보로 작업 성공 아니요 · 이전 인증 정보로 접근 거절 예 |
| 이전 거절 기록 누락 (F) | 최근 사용 예 · 인수 확인 예 · 권한 정리 예 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 미확인 |
| 복구 후 재시험 (G) | 최근 사용 예 · 인수 확인 예 · 권한 정리 예 · 새 인증 정보로 작업 성공 예 · 이전 인증 정보로 접근 거절 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 담당자 인수와 인증 정보 교체의 확인 기준

일곱 상황 중 C와 G는 새 인증 정보로 작업을 실행할 수 있습니다. 기존 인증 정보가 계속 통하는지에 따라 갱신 판단이 갈립니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 최근 사용 | 갱신 6 · 시정 필요 1 · 판단 보류 0 | A, B, C, D, E, F |
| 인수와 권한 검토 | 갱신 5 · 시정 필요 2 · 판단 보류 0 | C, E, F |
| 교체 양쪽 검증 | 갱신 2 · 시정 필요 4 · 판단 보류 1 | 없음 |

담당자 이동(A)은 사용 이력만 보면 갱신됩니다. 같은 기준은 최근 운영 실행이 없는 분기 시험(D)을 놓칩니다. 분기 시험은 운영 이력과 별도로 교체 후 동작을 확인한 경우입니다.

기존 인증 정보와 새 인증 정보를 모두 쓸 수 있는 경우(C)에는 새 정보로만 시험하면 이전 권한이 남은 사실을 놓칩니다. 반대로 교체 실패(E)에서는 이전 인증 정보를 거절했지만 새 정보로 작업을 실행하지 못했습니다. 이전 인증 정보로 접근 거절 기록이 누락된 경우(F)는 복구 후 재시험(G)과 구분합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="인수 기록에 새 인증 정보로 작업에 성공한 시각과 이전 인증 정보로 접근을 거절한 시각을 남기세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**서비스 계정의 새 담당자는 이전 인증 정보로 더 이상 접근할 수 없는지 확인하세요.**

실습에서 최근 사용한 계정도 담당자가 바뀐 뒤 인수 기록이 없었습니다. 분기 작업은 최근 운영 이력이 없어도 교체 시험 결과가 있었습니다.

인수 기록에 새 인증 정보로 작업에 성공한 시각과 이전 인증 정보로 접근이 거절된 시각을 적으세요. 둘 다 허용하는 전환 기간이라면 종료 시각에 다시 시험한 뒤 교체를 마치세요.

전환 뒤 성공한 정산이 어느 인증 정보를 썼는지 확인하세요. 이전 인증 정보로 재시도한 결과라면 새 담당자의 운영 준비는 아직 검증되지 않았습니다.

</aside>

```mermaid
flowchart TD
  A{"인수와 권한 정리를 마쳤나?"} -->|예| D
  A -->|아니요| A2["책임자 지정과 권한 정리부터 진행"]
  A -->|미확인| A3["인수 기록과 권한 목록 대조"]
  D{"새 인증 정보로 성공하고 이전 정보로는 거절됐나?"} -->|예| D1["갱신 조건 충족"]
  D -->|아니요| D2["인증 정보 교체 후 양쪽 재시험"]
  D -->|미확인| D3["이전 인증 정보의 거절 기록 확인"]
```

서비스 책임자는 호출하는 작업 목록과 새 담당자의 인수 기록을 관리합니다. 계정 담당자는 변경한 증명의 식별자와 마지막 사용 시각만 기록하고, 장애 시 승인한 복구 수단으로 전환합니다.

무중단 교체를 위해 잠시 두 증명을 허용했다면 종료 시각을 정하고 그때 다시 시험합니다. 이 실습은 교체 완료 시점에 내리는 결정입니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/6adb35106c5ba908228c6a927ff18b9d29961cce/labs/security/decisions/24-service-owner/run2/observations.csv)

2026년 12월 19일 확인. AC-2와 IA-5는 계정과 인증 수단 관리를, PS-5는 인사 이동 시 권한 검토를 다룹니다. 새 인증 정보의 성공과 이전 인증 정보의 거절을 모두 보는 절차는 이관을 검증하기 위한 시험입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2, IA-5, PS-5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
