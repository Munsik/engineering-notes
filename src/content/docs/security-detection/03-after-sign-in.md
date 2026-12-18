---
title: "정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?"
description: "로그인에 성공한 뒤 새 권한으로 정산 자료를 읽었다면 어떤 기록을 더 확인해야 할까요?"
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
  label: "03. 정상 로그인인데 어떻게 계정 탈취를 의심할 수 있을까?"
  order: 3
related:
  - security-detection/04-event-link
  - security/identity/01-account-cutoff
---

정산팀 계정이 평소 쓰던 기기에서 인증을 마쳤습니다. 곧바로 담당 지점이 늘었고 다른 지점의 거래 내역을 열었습니다. 출장 중 새 기기로 로그인한 직원도 있습니다. 누구에게 먼저 사실을 확인할까요?

[사례별로 직접 판단하기](#decision-09) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/plan.json)

## 실습에서 확인할 조건

<section id="decision-09" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;?&quot;, &quot;0&quot;, &quot;1&quot;, &quot;?&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;1&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;새 기기&quot;, &quot;변경 후 사용&quot;, &quot;미승인 변경 후 사용&quot;]" data-outcomes="[&quot;우선 확인&quot;, &quot;일반 검토&quot;, &quot;판단 보류&quot;]" data-start="0">

**새 권한으로 실제 조회했나?**

모두 인증에 성공했습니다. 이번에는 승인 근거가 없는 권한 변경 직후 그 권한으로 자료를 읽은 건을 우선 확인합니다. 새 기기는 참고 정보입니다. 변경 승인 기록이 없어진 경우와 승인받지 않았다고 확인한 경우를 구분합니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 평소 기기에서 열람 (A) | 새 기기 0 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 1 |
| 출장 중 접속 (B) | 새 기기 1 · 권한 변경 0 · 변경 승인 0 · 새 권한 사용 0 |
| 승인된 지원 근무 (C) | 새 기기 1 · 권한 변경 1 · 변경 승인 1 · 새 권한 사용 1 |
| 권한 변경만 기록 (D) | 새 기기 0 · 권한 변경 1 · 변경 승인 0 · 새 권한 사용 0 |
| 결재 이력 누락 (E) | 새 기기 0 · 권한 변경 1 · 변경 승인 미확인 · 새 권한 사용 1 |
| 결재 복구 후 확인 (F) | 새 기기 0 · 권한 변경 1 · 변경 승인 1 · 새 권한 사용 1 |
| 기존 권한으로 재조회 (G) | 새 기기 0 · 권한 변경 0 · 변경 승인 0 · 새 권한 사용 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 7건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 새 기기 | 우선 확인 2 · 일반 검토 5 · 판단 보류 0 | A, B, C, E |
| 변경 후 사용 | 우선 확인 4 · 일반 검토 3 · 판단 보류 0 | C, E, F |
| 미승인 변경 후 사용 | 우선 확인 1 · 일반 검토 5 · 판단 보류 1 | 없음 |

평소 기기에서 열람한 건(A)은 기기만 보면 대기열에 오르지 않습니다. 출장 중 접속(B)과 승인된 지원 근무(C)는 반대로 새 기기라는 이유로 올라옵니다. 어떤 기록 하나를 더 볼 수 있다면 저는 지점 변경을 결재한 사람부터 확인합니다.

변경 후 사용 조건으로 좁혀도 승인된 지원 근무(C)가 남습니다. 결재 이력이 누락된 건(E)도 단정하기 어렵습니다. 결재를 복원한 상황(F)과 비교하면 언제 정상 근무를 의심하게 되는지 알 수 있습니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"새 권한으로 실제 조회했나?"}
  A -->|예| B["변경 결재와 작업 번호 연결"]
  A -->|아니요| C["사용되지 않은 권한도 별도 검토"]
```

관제 분석가는 로그인 세션, 권한을 부여한 주체, 조회에 사용한 권한을 연결합니다. 담당자에게 별도 채널로 근무 변경을 확인하고 무단 부여가 맞으면 새 권한을 회수한 뒤 기존 세션에서도 거절되는지 시험합니다.

기존 권한으로 재조회한 건(G)은 이 조건으로 탈취 여부를 알 수 없습니다. 변경 기록이 없더라도 피해 신고가 있으면 원래 권한으로 읽은 범위를 조사해야 합니다. 이 실습의 정답은 확인 순서입니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e88c1b3ed22906ee0d73f44c30e02d6a5dbcdf8f/labs/security/decisions/09-after-sign-in/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.12, AU-6.3](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
