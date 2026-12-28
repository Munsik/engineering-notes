---
title: "승인받은 파일인데 왜 반출을 차단해야 할까?"
description: "승인 시점과 전송 직전의 파일 내용, 수신처, 승인 기한을 비교합니다."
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
  label: "03. 승인받은 파일인데 왜 반출을 차단해야 할까?"
  order: 3
related:
  - security/data-loss/01-read-vs-send
  - security/architecture/01-control-placement
tags: [protection]
measuredVersions: []
lastReviewed: '2026-12-28'
---

외부 감사용 파일에서 오탈자를 고친 뒤 같은 이름으로 저장했습니다. 담당자는 원래 승인 번호로 전송을 다시 요청합니다. 파일 이름이 같으면 승인도 그대로 유효할까요?

[사례별로 직접 판단하기](#decision-14) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-14" data-reasons="{&quot;A&quot;:&quot;내용과 수신처가 승인 내역과 같고 기한도 남았습니다.&quot;,&quot;B&quot;:&quot;파일 이름은 같지만 내용이 바뀌었습니다. 다시 승인받으세요.&quot;,&quot;C&quot;:&quot;이름만 바뀌었고 승인한 내용과 수신처는 같습니다.&quot;,&quot;D&quot;:&quot;주소가 달라졌으므로 수신처를 다시 승인받으세요.&quot;,&quot;E&quot;:&quot;재시도 시각에 승인이 만료됐습니다.&quot;,&quot;F&quot;:&quot;승인 당시 복사본과 내용을 다시 비교하세요.&quot;,&quot;G&quot;:&quot;수정한 파일에 새 승인을 받았습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;파일 이름&quot;, &quot;내용과 수신처&quot;, &quot;기한까지 확인&quot;]" data-outcomes="[&quot;전송&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**승인된 내용과 수신처가 같은가?**

모든 행에 승인이 한 번씩 있었습니다. 승인 당시 내용과 수신처가 같고 기한이 남아야 전송합니다. 이름 변경만으로는 거절하지 않습니다. 내용 일치는 별도 대조 결과를 입력한 값입니다. 시간은 만료까지 남은 분이며 0분부터 거절합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 원본 (A) | 이름 일치 예 · 내용 일치 예 · 수신처 일치 예 · 2분 남음 |
| 같은 이름의 수정본 (B) | 이름 일치 예 · 내용 일치 아니요 · 수신처 일치 예 · 2분 남음 |
| 이름만 변경 (C) | 이름 일치 아니요 · 내용 일치 예 · 수신처 일치 예 · 2분 남음 |
| 외부 주소 변경 (D) | 이름 일치 예 · 내용 일치 예 · 수신처 일치 아니요 · 2분 남음 |
| 만료 시각 재시도 (E) | 이름 일치 예 · 내용 일치 예 · 수신처 일치 예 · 승인 기한 만료 |
| 비교값 누락 (F) | 이름 일치 예 · 내용 일치 미확인 · 수신처 일치 예 · 1분 남음 |
| 수정본 재승인 (G) | 이름 일치 예 · 내용 일치 예 · 수신처 일치 예 · 5분 남음 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 이름이 같은 수정본과 이름만 바꾼 원본

일곱 전송의 기준 시점은 발송 직전입니다. 파일명, 내용, 수신처가 모두 같아도 재시도 시각에 따라 승인이 만료될 수 있습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 파일 이름 | 전송 6 · 거절 1 · 판단 보류 0 | B, C, D, E, F |
| 내용과 수신처 | 전송 4 · 거절 2 · 판단 보류 1 | E |
| 기한까지 확인 | 전송 3 · 거절 3 · 판단 보류 1 | 없음 |

같은 이름의 수정본(B)은 이름 검사에서 통과합니다. 이름만 바꾼 원본(C)은 오히려 거절됩니다. 검토자가 승인한 것이 문서 내용이라면 파일 이름으로 두 상황을 구분할 수 없습니다.

내용과 수신처를 함께 봐도 기한이 막 끝난 재시도(E)는 통과합니다. 비교값이 누락된 경우(F)와 다른 내용임이 확인된 경우(B)는 조치가 다릅니다. 전자는 비교 근거를 복구하고 후자는 바뀐 내용을 다시 승인받습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="발송할 복사본의 내용과 수신처, 전송 시각을 승인서와 맞춰 보세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**파일 이름만 같다면 발송을 보류하고 대기 중인 복사본과 승인한 버전을 대조하세요.**

실습에서 이름을 그대로 둔 수정본은 이름 검사를 통과했고, 이름만 바꾼 원본은 거절됐습니다.

전송 직전에 실제 복사본의 버전, 수신처, 승인 기한을 대조하세요. 수신처와 기한이 맞고 파일 이름에 제한이 없다면 이름만 바꾼 원본은 보낼 수 있습니다. 내용이 바뀌었다면 다시 승인받으세요.

재승인을 받았다면 전송 대기열에 남은 복사본도 대조하세요. 승인한 버전과 실제 발송할 버전이 다르면 대기 항목부터 교체해야 합니다.

</aside>

```mermaid
flowchart TD
  A{"내용과 수신처가 승인 당시와 같나?"} -->|예| D
  A -->|아니요| A2["변경 내용을 확인하고 재승인 요청"]
  A -->|미확인| A3["승인 당시 복사본과 대조"]
  D{"승인 만료까지 시간이 남았나?"} -->|예| D1["승인한 파일 전송"]
  D -->|아니요| D2["만료 시각부터 전송 거절"]
  D -->|미확인| D3["기한 확인 전 보류"]
```

전송 서비스는 승인 당시 자료 버전과 실제로 보낼 복사본을 연결합니다. 전송 준비 중 변경될 수 있다면 검사한 복사본을 그대로 보내는지도 수신 측 기록과 대조합니다.

표시 형식만 바뀌어도 매번 재승인할 필요가 없다면 허용할 변환을 먼저 정의하세요. 여기서는 파일 바이트나 검사와 전송 사이의 동시 변경을 시험하지 않았습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run2/observations.csv)

2026년 12월 19일 확인. AC-4와 SI-10은 정보 흐름과 입력값 검증의 근거입니다. 이 사례는 승인한 내용과 수신처를 대조합니다. 파일 이름까지 고정해야 하는지는 승인서의 범위를 확인하세요.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-4, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · 거래 내용 변경과 실행 전 확인
