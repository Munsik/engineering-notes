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

[사례별로 직접 판단하기](#decision-05) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/plan.json)

## 실습에서 확인할 조건

<section id="decision-05" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;조회권만 확인&quot;, &quot;작업별 승인&quot;, &quot;작업과 버전&quot;]" data-outcomes="[&quot;허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**자료를 어디에 남기려 하나?**

자료를 읽을 권한이 있어야 합니다. 사내 저장은 저장 승인이, 외부 전송은 수신처가 지정된 별도 승인이 필요합니다. 두 작업 모두 승인한 버전만 허용합니다. 작업 번호 1은 조회, 2는 저장, 3은 외부 전송입니다. 전송은 사내 저장을 거치지 않아도 됩니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 화면 확인 (A) | 작업 번호 1 · 조회권 1 · 저장권 0 · 수신처 승인 0 · 버전 일치 0 |
| 사내 보관 (B) | 작업 번호 2 · 조회권 1 · 저장권 1 · 수신처 승인 0 · 버전 일치 1 |
| 감사인 첨부 (C) | 작업 번호 3 · 조회권 1 · 저장권 1 · 수신처 승인 0 · 버전 일치 1 |
| 승인된 직접 전송 (D) | 작업 번호 3 · 조회권 1 · 저장권 0 · 수신처 승인 1 · 버전 일치 1 |
| 수정본 재전송 (E) | 작업 번호 3 · 조회권 1 · 저장권 1 · 수신처 승인 1 · 버전 일치 0 |
| 수신처 기록 누락 (F) | 작업 번호 3 · 조회권 1 · 저장권 1 · 수신처 승인 미확인 · 버전 일치 1 |
| 승인 원장 복원 (G) | 작업 번호 3 · 조회권 1 · 저장권 1 · 수신처 승인 1 · 버전 일치 1 |
| 전송용 임시 사본 (H) | 작업 번호 2 · 조회권 1 · 저장권 0 · 수신처 승인 1 · 버전 일치 1 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 조회권만 확인 | 허용 8 · 거절 0 · 판단 보류 0 | C, E, F, H |
| 작업별 승인 | 허용 5 · 거절 2 · 판단 보류 1 | E |
| 작업과 버전 | 허용 4 · 거절 3 · 판단 보류 1 | 없음 |

사내 보관(B)과 감사인 첨부(C)는 작업 번호만 다릅니다. 조회권만 보면 둘 다 통과합니다. 반대로 사내 저장권을 필수로 두면 승인된 직접 전송(D)을 막습니다.

작업에 맞는 권한을 확인해도 수정본 재전송(E)이 남습니다. 수신처를 승인한 뒤 파일이 바뀌었기 때문입니다. 반면 임시 사본(H)은 외부 전송에 문제가 없어도 사내에 남겨 둘 권한이 없습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"자료를 어디에 남기려 하나?"}
  A -->|내부| B["저장은 보관 위치 확인"]
  A -->|외부| C["전송은 수신처와 버전 대조"]
```

정산 담당자는 조회 이력, 저장 위치, 발송 승인서의 자료 번호를 차례로 맞춥니다. 수신처가 불명확하면 보류하고 승인 내역을 복원한 뒤 같은 버전으로 다시 판단합니다.

저장이 필수인 전송 경로라면 두 권한이 모두 필요합니다. 이미 저장된 사본은 권한을 회수해도 남을 수 있으므로 보관 담당자가 삭제 결과를 확인합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/05-read-vs-send/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3, AC-4, AC-21](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
