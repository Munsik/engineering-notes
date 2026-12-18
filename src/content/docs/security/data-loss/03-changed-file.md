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
---

외부 감사용 파일에서 오탈자를 고친 뒤 같은 이름으로 저장했습니다. 담당자는 원래 승인 번호로 전송을 다시 요청합니다. 파일 이름이 같으면 승인도 그대로 유효할까요?

[사례별로 직접 판단하기](#decision-14) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/plan.json)

## 실습에서 확인할 조건

<section id="decision-14" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;G&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;]}" data-methods="[&quot;파일 이름&quot;, &quot;내용과 수신처&quot;, &quot;기한까지 확인&quot;]" data-outcomes="[&quot;전송&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="1">

**승인된 내용과 수신처가 같은가?**

모든 행에 승인이 한 번씩 있었습니다. 승인 당시 내용과 수신처가 같고 기한이 남아야 전송합니다. 이름 변경만으로는 거절하지 않습니다. 내용 일치는 별도 대조 결과를 입력한 값입니다. 시간은 만료까지 남은 분이며 0분부터 거절합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 승인 원본 (A) | 이름 일치 1 · 내용 일치 1 · 수신처 일치 1 · 남은 분 2 |
| 같은 이름의 수정본 (B) | 이름 일치 1 · 내용 일치 0 · 수신처 일치 1 · 남은 분 2 |
| 이름만 변경 (C) | 이름 일치 0 · 내용 일치 1 · 수신처 일치 1 · 남은 분 2 |
| 외부 주소 변경 (D) | 이름 일치 1 · 내용 일치 1 · 수신처 일치 0 · 남은 분 2 |
| 만료 시각 재시도 (E) | 이름 일치 1 · 내용 일치 1 · 수신처 일치 1 · 남은 분 0 |
| 비교값 누락 (F) | 이름 일치 1 · 내용 일치 미확인 · 수신처 일치 1 · 남은 분 1 |
| 수정본 재승인 (G) | 이름 일치 1 · 내용 일치 1 · 수신처 일치 1 · 남은 분 5 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 파일 이름 | 전송 6 · 거절 1 · 판단 보류 0 | B, C, D, E, F |
| 내용과 수신처 | 전송 4 · 거절 2 · 판단 보류 1 | E |
| 기한까지 확인 | 전송 3 · 거절 3 · 판단 보류 1 | 없음 |

같은 이름의 수정본(B)은 이름 검사에서 통과합니다. 이름만 바꾼 원본(C)은 오히려 거절됩니다. 검토자가 승인한 것이 문서 내용이라면 파일 이름으로 두 상황을 구분할 수 없습니다.

내용과 수신처를 함께 봐도 기한이 막 끝난 재시도(E)는 통과합니다. 비교값이 누락된 경우(F)와 다른 내용임이 확인된 경우(B)는 조치가 다릅니다. 전자는 비교 근거를 복구하고 후자는 바뀐 내용을 다시 승인받습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"승인된 내용과 수신처가 같은가?"}
  A -->|예| B["남은 승인 시간 확인"]
  A -->|아니요| C["달라진 부분을 표시하고 재승인"]
```

전송 서비스는 승인 당시 자료 버전과 실제로 보낼 사본을 연결합니다. 전송 준비 중 변경될 수 있다면 검사한 사본을 그대로 보내는지도 수신 측 기록과 대조합니다.

표시 형식만 바뀌어도 매번 재승인할 필요가 없다면 허용할 변환을 먼저 정의하세요. 여기서는 파일 바이트나 검사와 전송 사이의 동시 변경을 시험하지 않았습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/14-changed-file/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-4, SI-10](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [OWASP §2.6, §2.8](https://cheatsheetseries.owasp.org/cheatsheets/Transaction_Authorization_Cheat_Sheet.html) · 거래 내용 변경과 실행 전 확인
