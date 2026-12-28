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
tags: [protection, access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

정산 담당자가 화면에서 거래를 확인한 뒤 같은 내역을 감사인에게 보내려 합니다. 사내에 파일을 저장해도 된다는 승인이 있습니다. 감사인 주소를 알고 있다면 바로 첨부해도 될까요?

[사례별로 직접 판단하기](#decision-05) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-05" data-reasons="{&quot;A&quot;:&quot;화면에서 읽기만 하므로 조회 권한으로 충분합니다.&quot;,&quot;B&quot;:&quot;해당 버전을 사내에 저장할 권한이 있습니다.&quot;,&quot;C&quot;:&quot;사내 저장 승인은 감사인에게 보낼 권한까지 주지 않습니다.&quot;,&quot;D&quot;:&quot;수신처와 버전이 맞아 직접 보낼 수 있습니다.&quot;,&quot;E&quot;:&quot;수정한 버전은 새로 승인받아야 합니다.&quot;,&quot;F&quot;:&quot;승인된 수신처를 확인한 뒤 전송하세요.&quot;,&quot;G&quot;:&quot;복원한 승인서에서 수신처와 버전이 일치합니다.&quot;,&quot;H&quot;:&quot;임시 복사본도 저장 권한이 있어야 합니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;조회권만 확인&quot;, &quot;작업별 승인&quot;, &quot;작업과 버전&quot;]" data-outcomes="[&quot;허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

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
| 전송용 임시 복사본 (H) | 사내 저장 · 조회권 있음 · 저장권 없음 · 수신처 승인 예 · 버전 일치 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

<span id="직접-전송과-임시-사본의-권한-차이"></span>

## 직접 전송과 임시 복사본의 권한 차이

여덟 요청 모두 조회 권한이 있습니다. 이 비교에서는 조회를 허용한 뒤 저장과 전송에서 어떤 차이가 생기는지 봅니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 조회권만 확인 | 허용 8 · 거절 0 · 판단 보류 0 | C, E, F, H |
| 작업별 승인 | 허용 5 · 거절 2 · 판단 보류 1 | E |
| 작업과 버전 | 허용 4 · 거절 3 · 판단 보류 1 | 없음 |

사내 보관(B)과 감사인 첨부(C)는 요청한 작업만 다릅니다. 저장 권한은 있지만 감사인에게 보낼 승인은 없습니다. 조회권만 보면 둘 다 통과합니다. 반대로 사내 저장권을 필수로 두면 승인된 직접 전송(D)을 막습니다.

작업에 맞는 권한을 확인해도 수정본 재전송(E)이 남습니다. 수신처를 승인한 뒤 파일이 바뀌었기 때문입니다. 반면 임시 복사본(H)은 외부 전송에 문제가 없어도 사내에 남겨 둘 권한이 없습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="전송 경로에서 복사본이 남는 곳을 찾고 그 위치에 저장할 권한이 있는지 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**감사인에게 보내기 전에 반출 승인서에서 수신처와 자료 버전을 확인하세요.**

실습의 정산 담당자는 사내에 복사본을 저장할 수 있었지만 감사인에게 파일을 보낼 승인은 받지 않았습니다. 반대로 직접 전송을 승인받은 다른 요청에는 임시 저장 권한이 없었습니다.

조회 권한을 확인한 뒤 실제 전송 경로를 따라가세요. 임시 복사본을 만드는 경로라면 해당 위치의 저장 권한도 필요합니다. 수신처 승인 기록이 없으면 확인할 때까지 발송을 보류하세요.

승인서에 사내 저장만 적혀 있다면 감사인의 주소를 확인해도 발송 근거는 생기지 않습니다. 누가 외부 전달을 승인했는지 따로 남기세요.

</aside>

```mermaid
flowchart TD
  A{"조회 권한이 있나?"} -->|예| B
  A -->|아니요| A1["모든 작업 거절"]
  A -->|미확인| A2["보류하고 조회 권한 확인"]
  B{"어떤 작업인가?"} -->|조회| B1["조회만 허용"]
  B -->|저장| C{"저장 승인과 버전이 맞나?"}
  B -->|전송| D{"수신처 승인과 버전이 맞나?"}
  C -->|예| C1["저장 허용"]
  D -->|예| D1["전송 허용"]
  C -->|아니요| E["해당 작업 거절"]
  D -->|아니요| E
  C -->|미확인| F["보류하고 승인 기록 복구"]
  D -->|미확인| F
```

정산 담당자는 조회 이력, 저장 위치, 발송 승인서의 자료 번호를 차례로 맞춥니다. 수신처가 불명확하면 보류하고 승인 내역을 복원한 뒤 같은 버전으로 다시 판단합니다.

저장이 필수인 전송 경로라면 두 권한이 모두 필요합니다. 이미 저장된 복사본은 권한을 회수해도 남을 수 있으므로 보관 담당자가 삭제 결과를 확인합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

2026년 12월 19일 확인. AC-3은 접근 권한, AC-4는 정보 흐름, AC-21은 공유 상대의 권한을 다룹니다. 자료를 저장하거나 보낼 때 버전을 다시 확인하는 절차는 이 사례의 업무 규칙입니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
