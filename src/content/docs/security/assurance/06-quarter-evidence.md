---
title: "지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?"
description: "분기 말 화면과 기간 중 변경, 예외, 누락된 거래 기록을 함께 대조합니다."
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
  label: "06. 지난 분기 동안 보안 통제가 정상적으로 작동했다고 어떻게 입증할까?"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
---

분기 마지막 날에는 모든 승인 규칙이 켜져 있습니다. 그런데 5월에 한 번 배포가 실패했고 6월에는 예외를 연장했습니다. 감사인이 4월부터 6월까지 계속 작동했는지 묻는다면 어떤 자료를 내시겠습니까?

[사례별로 직접 판단하기](#decision-36) · [추가 실습](#recheck-36) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)

## 실습에서 확인할 조건

<section id="decision-36" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;분기 말 화면&quot;, &quot;기간별 통제 이력&quot;, &quot;거래까지 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**해당 구간에서 판정과 처리 결과가 일치하는가?**

가상의 한 분기를 서로 겹치지 않는 구간 여섯 개로 나눴습니다. 각 구간에서 정책이나 승인된 대체 절차가 유효하고 거래 목록이 완전해야 합니다. 여기에 판정과 처리 결과까지 일치하면 이 표에서는 입증으로 표시합니다. 이는 두 기록의 일치에 한정됩니다. 정책에 맞는 판정이었는지는 다음 시험에서 따로 확인합니다. 첫 열은 모든 행에 같은 분기 말 화면을 붙인 값입니다.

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

## 추가 실습 · 잘못된 승인대로 처리해도 두 기록은 일치한다

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;판정과 저장 대조&quot;,&quot;기대 판정까지 대조&quot;],&quot;outcomes&quot;:[&quot;입증&quot;,&quot;불일치&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;정상 주문&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;입증&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;잘못된 허용&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 0 → 1 → 1&quot;,&quot;reference&quot;:&quot;불일치&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;한도 초과 차단&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 0 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 0 → 0 → 0&quot;,&quot;reference&quot;:&quot;입증&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;허용 후 미저장&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 1 → 1 → 0&quot;,&quot;reference&quot;:&quot;불일치&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;무효 정책&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 0 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;불일치&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;판정 기록 누락&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 1 · 대체 한도 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 1 → ? → 1&quot;,&quot;reference&quot;:&quot;판단 보류&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;승인된 대체 절차&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;적용 한도 150 · 기대 허용 → 실제 허용 → 저장 · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;입증&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;한도 경계&quot;,&quot;inputs&quot;:&quot;금액 100 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;적용 한도 100 · 기대 허용 → 실제 허용 → 저장 · 1 → 1 → 1&quot;,&quot;reference&quot;:&quot;입증&quot;}},&quot;start&quot;:&quot;B&quot;}">

구간마다 주문 한 건을 두고 주문·정책·판정·저장 원장을 따로 만들었습니다. 유효한 정책이 있어야 하며 100 이하만 승인합니다. G에만 승인된 대체 한도 150을 적용합니다. 첫 기준은 판정과 저장을 맞춥니다. 다음은 주문 금액으로 기대 판정을 다시 계산합니다. 판정 누락이 1이면 원래 값과 관계없이 해당 판정 기록을 제외합니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다. 1은 예, 0은 아니요, ?는 미확인입니다.

**판정과 저장 대조 → 기대 판정까지 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 정상 주문 | 금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0 | 입증 → 입증 |
| B · 잘못된 허용 | 금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0 | 입증 → 불일치 |
| C · 한도 초과 차단 | 금액 120 · 입력 허용 0 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0 | 입증 → 입증 |
| D · 허용 후 미저장 | 금액 80 · 입력 허용 1 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0 | 불일치 → 불일치 |
| E · 무효 정책 | 금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 0 · 판정 누락 0 · 대체 한도 0 | 불일치 → 불일치 |
| F · 판정 기록 누락 | 금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 1 · 대체 한도 0 | 판단 보류 → 판단 보류 |
| G · 승인된 대체 절차 | 금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 1 | 입증 → 입증 |
| H · 한도 경계 | 금액 100 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0 | 입증 → 입증 |

</details>

</section>

B와 G는 모두 120을 승인하고 저장했습니다. 기본 한도 100을 적용한 B는 불일치이고, 승인된 한도 150을 적용한 G는 일치합니다. 여덟 구간 중 입증한 구간은 5개에서 4개로 줄었습니다. F는 주문 원장에 있지만 판정 기록을 찾지 못했습니다.

구간당 한 건인 합성 시험입니다. 주문 원장은 완전하다고 가정했고 별도 기관이 작성한 자료는 아닙니다. 감사 대응 담당자는 실제 대상 목록이 빠짐없는지 다른 업무 기록과 맞춘 뒤 당시 한도와 예외 번호까지 확인합니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"해당 구간에서 판정과 처리 결과가 일치하는가?"}
  A -->|예| D{"당시 유효한 정책으로 다시 계산한 판정과도 일치하는가?"}
  D -->|예| B["해당 구간의 근거로 채택"]
  D -->|아니요| C
  A -->|아니요| C["차이가 시작된 시점과 영향 확인"]
```

감사 대응 담당자는 배포·예외·복구 시각을 경계로 기간을 나누고 각 구간에 규칙 버전과 결재 번호를 붙입니다. 독립 원장에서 대상 거래를 뽑아 처리 기록과 맞춥니다. 첫 실습의 여섯 구간으로 돌아가 보겠습니다. 5월 배포 장애(B)와 6월 말 재시도 오류(F)의 영향을 받은 거래를 정정하고 6월 초 수집 공백(D)을 복구한 뒤 같은 범위를 다시 대조합니다.

6월의 예외 구간(E)은 승인된 대체 절차도 허용한다는 조건에서 통과했습니다. 원래 자동 통제가 계속 실행됐는지를 묻는 감사라면 대체 절차의 기록은 따로 제출해야 합니다. 사후에 복구한 C가 장애 구간 B의 기록을 대신할 수도 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
