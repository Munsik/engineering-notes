---
title: "조회할 수 있는 정보는 외부로 보내도 될까?"
description: "화면 조회, 사내 파일 저장, 외부 전달에 필요한 승인을 따로 확인합니다."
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
  label: "01. 조회할 수 있는 정보는 외부로 보내도 될까?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security/identity/01-account-cutoff
---

정산 담당자가 화면에서 거래를 확인한 뒤 같은 내역을 감사인에게 보내려 합니다. 사내에 파일을 저장해도 된다는 승인이 있습니다. 감사인 주소를 알고 있다면 바로 첨부해도 될까요?

[사례별로 직접 판단하기](#decision-05) · [핵심 판단](#key-takeaway) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json)

## 실습에서 확인할 조건

<section id="decision-05" data-reasons="{&quot;A&quot;:&quot;화면에서 읽기만 하므로 조회 권한으로 충분합니다.&quot;,&quot;B&quot;:&quot;해당 버전을 사내에 저장할 권한이 있습니다.&quot;,&quot;C&quot;:&quot;사내 저장 승인은 감사인에게 보낼 권한까지 주지 않습니다.&quot;,&quot;D&quot;:&quot;수신처와 버전이 맞아 직접 보낼 수 있습니다.&quot;,&quot;E&quot;:&quot;수정한 버전은 새로 승인받아야 합니다.&quot;,&quot;F&quot;:&quot;승인된 수신처를 확인한 뒤 전송하세요.&quot;,&quot;G&quot;:&quot;복원한 승인서에서 수신처와 버전이 일치합니다.&quot;,&quot;H&quot;:&quot;임시 사본도 저장 권한이 있어야 합니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;조회권만 확인&quot;, &quot;작업별 승인&quot;, &quot;작업과 버전&quot;]" data-outcomes="[&quot;허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**자료를 어디에 남기려 하나?**

모든 작업에 조회 권한이 필요합니다. 사내에 저장하려면 저장 승인을, 외부로 보내려면 해당 수신처에 대한 승인을 받아야 합니다. 두 경우 모두 승인한 버전만 허용합니다. 바로 보내는 파일은 사내에 저장할 필요가 없습니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 화면 확인 (A) | 조회 · 조회권 있음 · 저장권 없음 · 수신처 승인 아니요 · 버전 일치 아니요 |
| 사내 보관 (B) | 사내 저장 · 조회권 있음 · 저장권 있음 · 수신처 승인 아니요 · 버전 일치 예 |
| 감사인 첨부 (C) | 외부 전송 · 조회권 있음 · 저장권 있음 · 수신처 승인 아니요 · 버전 일치 예 |
| 승인된 직접 전송 (D) | 외부 전송 · 조회권 있음 · 저장권 없음 · 수신처 승인 예 · 버전 일치 예 |
| 수정본 재전송 (E) | 외부 전송 · 조회권 있음 · 저장권 있음 · 수신처 승인 예 · 버전 일치 아니요 |
| 수신처 기록 누락 (F) | 외부 전송 · 조회권 있음 · 저장권 있음 · 수신처 승인 미확인 · 버전 일치 예 |
| 승인 원장 복원 (G) | 외부 전송 · 조회권 있음 · 저장권 있음 · 수신처 승인 예 · 버전 일치 예 |
| 전송용 임시 사본 (H) | 사내 저장 · 조회권 있음 · 저장권 없음 · 수신처 승인 예 · 버전 일치 예 |

</details>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 마지막 열에는 업무 기준과 결과가 다른 사례를 표시했습니다. 한쪽만 판단을 보류해도 차이로 셉니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 조회권만 확인 | 허용 8 · 거절 0 · 판단 보류 0 | C, E, F, H |
| 작업별 승인 | 허용 5 · 거절 2 · 판단 보류 1 | E |
| 작업과 버전 | 허용 4 · 거절 3 · 판단 보류 1 | 없음 |

사내 보관(B)과 감사인 첨부(C)는 작업 번호만 다릅니다. 조회권만 보면 둘 다 통과합니다. 반대로 사내 저장권을 필수로 두면 승인된 직접 전송(D)을 막습니다.

작업에 맞는 권한을 확인해도 수정본 재전송(E)이 남습니다. 수신처를 승인한 뒤 파일이 바뀌었기 때문입니다. 반면 임시 사본(H)은 외부 전송에 문제가 없어도 사내에 남겨 둘 권한이 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**반출 승인서에 파일이 거치는 저장 위치를 표시하세요.**

실습에서는 감사인에게 직접 보낼 수 있는 파일도 사내에 임시 사본을 남길 권한은 없었습니다.

정산 담당자는 발송 경로에 임시 저장이 있는지 확인하세요. 사본을 만들면 저장 권한까지 확인하고, 직접 보내는 경우에는 조회 권한과 승인된 수신처·버전을 대조하세요.

</aside>

```mermaid
flowchart TD
  A{"무슨 작업을 요청했나?"} -->|조회| A1["조회 권한 확인"]
  A -->|사내 저장| A2["조회권과 저장 승인 및 버전 확인"]
  A -->|외부 전송| A3["조회권과 수신처 승인 및 버전 확인"]
```

정산 담당자는 조회 이력, 저장 위치, 발송 승인서의 자료 번호를 차례로 맞춥니다. 수신처가 불명확하면 보류하고 승인 내역을 복원한 뒤 같은 버전으로 다시 판단합니다.

저장이 필수인 전송 경로라면 두 권한이 모두 필요합니다. 이미 저장된 사본은 권한을 회수해도 남을 수 있으므로 보관 담당자가 삭제 결과를 확인합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
