---
title: "지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?"
description: "분기 말 화면과 기간 중 변경, 예외, 누락된 거래 기록을 함께 대조합니다."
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
  label: "06. 지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
---

분기 마지막 날에는 모든 승인 규칙이 켜져 있습니다. 그런데 5월에 한 번 배포가 실패했고 6월에는 예외를 연장했습니다. 감사인이 4월부터 6월까지 계속 작동했는지 묻는다면 어떤 자료를 내시겠습니까?

[사례별로 직접 판단하기](#decision-36) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)

## 실습에서 확인할 조건

<section id="decision-36" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;분기 말 화면&quot;, &quot;기간별 통제 이력&quot;, &quot;거래까지 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**해당 구간의 통제와 전체 거래의 실제 결과를 대조할 수 있고 서로 일치하는가?**

가상의 한 분기를 서로 겹치지 않는 구간 여섯 개로 나눴습니다. 각 구간에서 적용한 정책 또는 승인된 대체 절차가 유효하고, 거래 목록이 완전하며, 판정과 처리 결과가 일치해야 입증으로 셉니다. 첫 열은 모든 행에 같은 분기 말 화면을 붙인 값입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 4월 정기 운영 (A) | 분기 말 활성 1 · 당시 통제 유효 1 · 목록 완전 1 · 결과 일치 1 |
| 5월 배포 장애 (B) | 분기 말 활성 1 · 당시 통제 유효 0 · 목록 완전 1 · 결과 일치 0 |
| 5월 복구 뒤 (C) | 분기 말 활성 1 · 당시 통제 유효 1 · 목록 완전 1 · 결과 일치 1 |
| 6월 초 수집 공백 (D) | 분기 말 활성 1 · 당시 통제 유효 1 · 목록 완전 미확인 · 결과 일치 1 |
| 6월 승인 예외 (E) | 분기 말 활성 1 · 당시 통제 유효 1 · 목록 완전 1 · 결과 일치 1 |
| 6월 말 재시도 오류 (F) | 분기 말 활성 1 · 당시 통제 유효 1 · 목록 완전 1 · 결과 일치 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 6건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 분기 말 화면 | 입증 6 · 불일치 0 · 판단 보류 0 | B, D, F |
| 기간별 통제 이력 | 입증 5 · 불일치 1 · 판단 보류 0 | D, F |
| 거래까지 대조 | 입증 3 · 불일치 2 · 판단 보류 1 | 없음 |

분기 말 설정을 여섯 구간에 그대로 적용하면 모두 통과합니다. 5월 배포가 실패한 B는 변경 이력을 보면 드러납니다. 6월 말 F에서는 정책이 유효했지만 재시도 결과가 달랐습니다. 설정 이력만 봤다면 이 차이는 남습니다.

확인한 구간은 A·C·E 세 곳이고 불일치는 B·F 두 곳입니다. D는 거래 목록의 완전성을 확인할 수 없어 보류했습니다. 구간마다 길이와 거래량이 다를 수 있어 여섯 구간 중 세 곳을 입증했다고 분기 통제 효과가 50%라는 뜻은 아닙니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"해당 구간의 통제와 전체 거래의 실제 결과를 대조할 수 있고 서로 일치하는가?"}
  A -->|예| B["해당 구간의 근거 보존"]
  A -->|아니요| C["차이가 시작된 시점과 영향 확인"]
```

감사 대응 담당자는 배포·예외·복구 시각을 경계로 기간을 나누고 각 구간에 규칙 버전과 결재 번호를 붙입니다. 독립 원장에서 대상 거래를 뽑아 처리 기록과 맞춥니다. B와 F의 영향 거래를 정정하고 D의 원장을 복원한 뒤 같은 범위를 다시 대조합니다.

E는 승인된 대체 절차도 허용한다는 조건에서 통과했습니다. 원래 자동 통제가 계속 실행됐는지를 묻는 감사라면 대체 절차의 기록은 따로 제출해야 합니다. 사후에 복구한 C가 장애 구간 B의 기록을 대신할 수도 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
