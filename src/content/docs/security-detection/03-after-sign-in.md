---
title: "정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?"
description: "익숙한 기기에서 로그인해도 다른 지점의 정산 자료를 읽었다면 해당 세션의 권한 변경과 승인 범위를 대조합니다."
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
  label: "03. 정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?"
  order: 3
related:
  - security-detection/04-event-link
  - security/identity/01-account-cutoff
tags: [access, alerts]
measuredVersions: []
lastReviewed: '2026-12-28'
---

정산팀 계정이 평소 쓰던 기기에서 인증을 마쳤습니다. 곧바로 담당 지점이 늘었고 다른 지점의 거래 내역을 열었습니다. 출장 중 새 기기로 로그인한 직원도 있습니다. 누구에게 먼저 사실을 확인할까요? 우선 확인 대상으로 골랐다고 해서 계정 탈취가 확정되는 것은 아닙니다.

[사례별로 직접 판단하기](#decision-09) · [추가 실습](#recheck-09) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-09" data-reasons="{&quot;A&quot;:&quot;평소 기기에서도 승인 없이 늘어난 권한을 실제 사용했습니다.&quot;,&quot;B&quot;:&quot;새 기기만으로 권한 오용을 단정할 수 없습니다.&quot;,&quot;C&quot;:&quot;지원 업무에 추가 권한을 쓰도록 승인받았습니다.&quot;,&quot;D&quot;:&quot;실제 사용은 없었습니다. 권한 부여는 따로 검토하세요.&quot;,&quot;E&quot;:&quot;변경 결재 이력을 복구하세요.&quot;,&quot;F&quot;:&quot;복구한 기록에서 변경 승인을 확인했습니다.&quot;,&quot;G&quot;:&quot;기존 권한으로 읽었습니다. 다른 이상 징후는 별도로 확인하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;새 기기&quot;, &quot;변경 후 사용&quot;, &quot;미승인 변경 후 사용&quot;]" data-outcomes="[&quot;우선 확인&quot;, &quot;일반 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**새 권한으로 실제 조회했나?**

모두 인증에 성공했습니다. 이 표에서는 변경과 조회를 연결했다고 가정합니다. 이번에는 승인받지 않은 권한 변경 직후 그 권한으로 자료를 읽은 건을 우선 확인합니다. 새 기기는 참고 정보입니다. 변경 승인 기록이 없어진 경우와 승인받지 않았다고 확인한 경우를 구분합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 평소 기기에서 열람 (A) | 새 기기 아니요 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 예 |
| 출장 중 접속 (B) | 새 기기 예 · 권한 변경 아니요 · 변경 승인 아니요 · 새 권한 사용 아니요 |
| 승인된 지원 근무 (C) | 새 기기 예 · 권한 변경 예 · 변경 승인 예 · 새 권한 사용 예 |
| 권한 변경만 기록 (D) | 새 기기 아니요 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 아니요 |
| 결재 이력 누락 (E) | 새 기기 아니요 · 권한 변경 예 · 변경 승인 미확인 · 새 권한 사용 예 |
| 결재 복구 후 확인 (F) | 새 기기 아니요 · 권한 변경 예 · 변경 승인 예 · 새 권한 사용 예 |
| 기존 권한으로 재조회 (G) | 새 기기 아니요 · 권한 변경 아니요 · 변경 승인 아니요 · 새 권한 사용 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 새 기기와 승인받지 않은 지점 조회

일곱 건 중 A와 F는 모두 평소 기기에서 새 권한을 사용했습니다. 두 사례에서 달라진 값은 승인 여부입니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 새 기기 | 우선 확인 2 · 일반 검토 5 · 판단 보류 0 | A, B, C, E |
| 변경 후 사용 | 우선 확인 4 · 일반 검토 3 · 판단 보류 0 | C, E, F |
| 미승인 변경 후 사용 | 우선 확인 1 · 일반 검토 5 · 판단 보류 1 | 없음 |

평소 기기로 다른 지점의 내역을 읽은 사례(A)는 기기만 보면 대기열에 오르지 않습니다. 출장 중 접속(B)과 승인된 지원 근무(C)는 반대로 새 기기라는 이유로 올라옵니다. 지점 변경 결재서에서 승인자와 적용 기간을 확인하면 두 경우를 구분하는 데 도움이 됩니다.

변경 후 사용 조건으로 좁혀도 승인된 지원 근무(C)가 남습니다. 결재 이력이 누락된 건(E)도 단정하기 어렵습니다. 결재를 복원한 상황(F)과 비교하면 언제 정상 근무를 의심하게 되는지 알 수 있습니다.

<span id="추가-실습--두-기록이-같은-로그인에서-나왔을까"></span>

## 추가 실습 · 두 기록의 로그인 세션 대조

<section id="recheck-09" data-recheck="{&quot;methods&quot;:[&quot;사용 표시&quot;,&quot;세션과 시각 대조&quot;],&quot;outcomes&quot;:[&quot;우선 확인&quot;,&quot;별도 검토&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;동일 세션&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 2분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;우선 확인&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;다른 세션&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 12 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 2분입니다. 세션이 다릅니다.&quot;,&quot;reference&quot;:&quot;별도 검토&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 12 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;순서 반대&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 -1 · 변경 세션 11 · 조회 세션 11 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 -1분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;별도 검토&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 -1 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;10분 경계&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 10 · 변경 세션 11 · 조회 세션 11 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 10분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;우선 확인&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 10 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;11분 경과&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 11 · 변경 세션 11 · 조회 세션 11 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 11분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;별도 검토&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 11 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;세션 누락&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 ? · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 2분입니다. 세션을 확인할 수 없습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 미확인 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;승인된 변경&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 1 · 변경 승인 1 · 새 권한 사용 표시 1&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 2분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;별도 검토&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 예 · 새 권한 사용 표시 예&quot;,&quot;target&quot;:&quot;0&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;기존 권한&quot;,&quot;inputs&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 0 · 변경 승인 0 · 새 권한 사용 표시 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;두 기록의 시각 차이는 2분입니다. 같은 세션입니다.&quot;,&quot;reference&quot;:&quot;별도 검토&quot;,&quot;display&quot;:&quot;변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 아니요 · 변경 승인 아니요 · 새 권한 사용 표시 아니요&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

처음에는 승인 없이 바꾼 권한의 사용 표시만 봅니다. 추가로 같은 세션에서 변경한 뒤 0~10분 이내에 조회했는지 확인합니다. 시간은 같은 기준점부터 지난 분이며 양 끝을 포함합니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다.

**사용 표시 → 세션과 시각 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 동일 세션 | 변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 우선 확인 |
| B · 다른 세션 | 변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 12 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 별도 검토 |
| C · 순서 반대 | 변경 분 0 · 조회 분 -1 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 별도 검토 |
| D · 10분 경계 | 변경 분 0 · 조회 분 10 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 우선 확인 |
| E · 11분 경과 | 변경 분 0 · 조회 분 11 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 별도 검토 |
| F · 세션 누락 | 변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 미확인 · 권한 변경 예 · 변경 승인 아니요 · 새 권한 사용 표시 예 | 우선 확인 → 판단 보류 |
| G · 승인된 변경 | 변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 예 · 변경 승인 예 · 새 권한 사용 표시 예 | 별도 검토 → 별도 검토 |
| H · 기존 권한 | 변경 분 0 · 조회 분 2 · 변경 세션 11 · 조회 세션 11 · 권한 변경 아니요 · 변경 승인 아니요 · 새 권한 사용 표시 아니요 | 별도 검토 → 별도 검토 |

</details>

</section>

A와 B는 모두 2분 뒤의 조회입니다. B의 세션은 11에서 12로 달라집니다. C는 조회가 먼저였고 D는 정확히 10분이라 포함됐습니다. 세션을 찾을 수 없는 F는 연결 여부를 보류했습니다.

세션이 바뀌어도 같은 사람이 작업을 이어 갈 수 있습니다. 관제 분석가는 이번 조건에서 빠진 요청을 별도로 추적하고 업무 지연을 확인한 뒤 시간 범위를 조정합니다. 탈취 여부를 확정하는 시험은 아닙니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="지점 변경 결재와 조회 세션을 대조하고 계정 소유자에게 별도 채널로 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**평소 쓰던 기기라도 다른 지점의 자료를 읽었다면 승인 범위를 확인하세요.**

실습에서는 평소 기기로도 다른 지점의 자료를 읽었습니다. 반대로 변경 2분 뒤의 조회라도 세션이 다르면 같은 작업으로 연결할 근거가 부족했습니다.

관제 분석가는 변경 결재와 조회 세션을 맞추고 담당자에게 별도 채널로 확인하세요. 세션이 다르면 연속 동작이라는 판단은 미루되, 피해 신고가 있다면 조회 범위는 계속 조사하세요.

본인이 출장 중 로그인을 확인해 줘도 담당 지점 변경까지 승인한 것은 아닙니다. 확인한 사실과 추가로 검토할 권한 변경을 구분해 인계하세요.

</aside>

아래 순서는 추가 실습에서 두 기록을 한 사건으로 묶을 때 씁니다. 연결이 끊겨도 지점 밖의 조회가 따로 확인됐다면 그 조회는 즉시 조사합니다.

```mermaid
flowchart TD
  A{"같은 세션에서 권한 변경 후 0~10분 안에 새 권한을 썼나?"} -->|예| D
  A -->|아니요| A2["별개로 검토하고 단독 위반은 조사"]
  A -->|미확인| A3["세션과 변경·조회 시각 대조"]
  D{"권한 변경을 승인받았나?"} -->|예| D1["일반 검토"]
  D -->|아니요| D2["미승인 권한 사용부터 확인"]
  D -->|미확인| D3["변경 결재 복구"]
```

관제 분석가는 로그인 세션, 권한을 부여한 주체, 조회에 사용한 권한을 연결합니다. 담당자에게 별도 채널로 근무 변경을 확인하고 무단 부여가 맞으면 새 권한을 회수한 뒤 기존 세션에서도 거절되는지 시험합니다.

첫 실습에서 기존 권한으로 다시 조회한 사례(G)은 이 조건으로 탈취 여부를 알 수 없습니다. 변경 기록이 없더라도 피해 신고가 있으면 원래 권한으로 읽은 범위를 조사해야 합니다. 이 실습의 정답은 확인 순서입니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run2/observations.csv)

2026년 12월 19일 확인. 계정의 이례적 사용(AC-2.12)을 살피고 서로 다른 기록을 연결(AU-6.3)할 때 무엇을 같은 사건으로 볼지 정해야 합니다. 추가 실습은 같은 세션에서 10분 이내에 권한을 쓴 경우를 비교합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.12, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/34badee6a6ef4c60014de94b0b2ca95ea996edb2/labs/security/rechecks/09/run2.json)
