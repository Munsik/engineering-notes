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

[사례별로 직접 판단하기](#decision-36) · [추가 실습](#recheck-36) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 6건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-36" data-reasons="{&quot;A&quot;:&quot;4월 거래 목록이 완전하고 당시 판정과 처리 결과가 일치합니다.&quot;,&quot;B&quot;:&quot;분기 말에는 규칙이 켜져 있었지만 5월 배포 장애 구간에는 유효한 통제가 없었습니다.&quot;,&quot;C&quot;:&quot;복구 이후의 기록만 일치합니다. 앞선 장애 구간은 별도로 확인하세요.&quot;,&quot;D&quot;:&quot;6월 초 거래 목록이 완전한지 확인할 기록을 복구하세요.&quot;,&quot;E&quot;:&quot;이번 기준은 승인된 대체 절차를 인정합니다. 자동 통제가 계속 작동했다는 뜻은 아닙니다.&quot;,&quot;F&quot;:&quot;6월 말 재시도에서 판정과 처리 결과가 다릅니다. 해당 거래를 다시 대조하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;분기 말 화면&quot;, &quot;기간별 통제 이력&quot;, &quot;거래까지 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**해당 구간에서 판정과 처리 결과가 일치하는가?**

첫 실습은 한 분기를 여섯 구간으로 나눕니다. 당시 정책이나 승인된 대체 절차가 유효하고, 거래 목록이 완전하며, 판정과 실제 처리가 일치해야 해당 구간의 기록을 인정합니다. 같은 분기 말 화면을 여섯 구간에 적용해 본 뒤, 추가 실습에서 판정 자체도 다시 계산합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 4월 정기 운영 (A) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 5월 배포 장애 (B) | 분기 말 규칙 활성화 예 · 당시 통제 유효 아니요 · 전체 거래 확인 예 · 판정과 처리 일치 아니요 |
| 5월 복구 뒤 (C) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 6월 초 수집 공백 (D) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 미확인 · 판정과 처리 일치 예 |
| 6월 승인 예외 (E) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 6월 말 재시도 오류 (F) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 분기 말 설정으로 설명할 수 없는 기간

첫 실습의 여섯 구간은 분기 말 설정이 모두 같습니다. 각 구간의 정책 이력과 거래를 대조했을 때 달라지는 결과를 비교했습니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 분기 말 화면 | 입증 6 · 불일치 0 · 판단 보류 0 | B, D, F |
| 기간별 통제 이력 | 입증 5 · 불일치 1 · 판단 보류 0 | D, F |
| 거래까지 대조 | 입증 3 · 불일치 2 · 판단 보류 1 | 없음 |

분기 말 설정을 여섯 구간에 그대로 적용하면 모두 통과합니다. 5월 배포가 실패한 B는 변경 이력을 보면 드러납니다. 6월 말 F에서는 정책이 유효했지만 재시도 결과가 달랐습니다. 설정 이력만 봤다면 이 오류를 놓쳤을 겁니다.

확인한 구간은 A·C·E 세 곳이고 불일치는 B·F 두 곳입니다. D는 거래 목록의 완전성을 확인할 수 없어 보류했습니다. 구간마다 길이와 거래량이 다를 수 있어 여섯 구간 중 세 곳을 입증했다고 분기 통제 효과가 50%라는 뜻은 아닙니다.

<span id="추가-실습--잘못된-승인도-그대로-처리하면-두-기록이-일치합니다"></span>

## 추가 실습 · 주문 당시의 한도로 다시 판단하기

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;판정과 저장 대조&quot;,&quot;기대 판정까지 대조&quot;],&quot;outcomes&quot;:[&quot;입증&quot;,&quot;불일치&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;정상 주문&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;기본 한도 안에서 승인하고 저장했습니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;잘못된 허용&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;기본 한도 100을 넘은 120을 승인하고 저장했습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;한도 초과 차단&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 0 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;한도를 넘은 주문을 거절했고 저장하지 않았습니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 아니요 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;허용 후 미저장&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인했지만 저장되지 않았습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;무효 정책&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 0 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;당시 유효한 정책이 없었습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 아니요 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;판정 기록 누락&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 1 · 대체 한도 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;판정 기록이 없어 주문 원장과 연결할 수 없습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;금액 80 · 판정 기록 없음 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;승인된 대체 절차&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;승인된 대체 한도 150에서는 120을 허용합니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 150&quot;,&quot;target&quot;:&quot;1&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;한도 경계&quot;,&quot;inputs&quot;:&quot;금액 100 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;100은 한도에 포함됩니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 100 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

앞의 여섯 구간과 별개로 여덟 구간을 새로 만들었습니다. 구간마다 주문 한 건을 두고 주문·정책·판정·저장 원장을 따로 만들었습니다. 유효한 정책이 있어야 하며 100 이하만 승인합니다. G에만 승인된 대체 한도 150을 적용합니다. 첫 기준은 판정과 저장을 맞춥니다. 다음은 주문 금액으로 기대 판정을 다시 계산합니다. 판정 기록을 찾을 수 없으면 결과를 보류합니다.

추가 시험 8건입니다. 사례 번호는 A부터 다시 시작합니다.

**판정과 저장 대조 → 기대 판정까지 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 정상 주문 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |
| B · 잘못된 허용 | 금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 불일치 |
| C · 한도 초과 차단 | 금액 120 · 서버의 허용 판정 아니요 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |
| D · 허용 후 미저장 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100 | 불일치 → 불일치 |
| E · 무효 정책 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 아니요 · 적용 한도 100 | 불일치 → 불일치 |
| F · 판정 기록 누락 | 금액 80 · 판정 기록 없음 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 판단 보류 → 판단 보류 |
| G · 승인된 대체 절차 | 금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 150 | 입증 → 입증 |
| H · 한도 경계 | 금액 100 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |

</details>

</section>

두 기준에서 판정이 달라진 주문은 잘못된 승인(B) 한 건입니다. 여덟 구간 중 입증한 구간은 5개에서 4개로 줄었습니다. F는 주문 원장에 있지만 판정 기록을 찾지 못했습니다.

구간당 한 건인 합성 시험입니다. 주문 원장은 완전하다고 가정했고 별도 기관이 작성한 자료는 아닙니다. 감사 대응 담당자는 실제 대상 목록이 빠짐없는지 다른 업무 기록과 맞춘 뒤 당시 한도와 예외 번호까지 확인합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="배포와 예외 적용 시각으로 기간을 나누고 주문별 한도와 판정, 저장 결과를 대조하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**분기 말 설정 화면만으로는 분기 내내 통제가 작동했음을 입증할 수 없습니다. 주문마다 당시 한도와 승인 판정, 저장 결과를 대조하세요.**

추가 실습에서 금액이 120인 두 주문을 모두 승인하고 저장했습니다. 기본 한도 100을 적용한 주문(B)은 거절해야 했고, 예외 한도 150을 승인받은 주문(G)은 허용할 수 있었습니다.

감사 담당자는 잘못 처리된 주문과 판정 기록이 없는 주문을 구분하세요. 기록이 빠진 구간은 판단을 보류하고, 복구한 뒤 해당 기간의 주문 목록과 다시 대조하세요.

5월 배포 실패 구간과 6월 예외 연장 구간을 보고서에서 나누세요. 한 구간의 증거를 복원해도 다른 구간의 판단 근거는 그대로 비어 있을 수 있습니다.

</aside>

```mermaid
flowchart TD
  A{"당시 정책이나 승인된 대체 절차가 유효했나?"} -->|예| D
  A -->|아니요| A2["해당 구간은 입증 불가"]
  A -->|미확인| A3["정책과 예외 이력 복구"]
  D{"거래 목록이 완전하고 판정과 처리가 일치하나?"} -->|예| G
  D -->|아니요| D2["누락 또는 불일치 구간 조사"]
  D -->|미확인| D3["거래 목록과 처리 기록 복구"]
  G{"당시 정책으로 다시 계산해도 판정이 맞나?"} -->|예| G1["해당 구간의 근거로 채택"]
  G -->|아니요| G2["잘못된 판정과 처리 범위 조사"]
  G -->|미확인| G3["해당 시점의 정책과 입력 복구"]
```

감사 대응 담당자는 배포·예외·복구 시각을 경계로 기간을 나누고 각 구간에 규칙 버전과 결재 번호를 붙입니다. 독립 원장에서 대상 거래를 뽑아 처리 기록과 맞춥니다. 첫 실습의 여섯 구간으로 돌아가 보겠습니다. 5월 배포 장애(B)와 6월 말 재시도 오류(F)의 영향을 받은 거래를 정정하고 6월 초 수집 공백(D)을 복구한 뒤 같은 범위를 다시 대조합니다.

6월의 예외 구간(E)은 승인된 대체 절차도 허용한다는 조건에서 통과했습니다. 원래 자동 통제가 계속 실행됐는지를 묻는 감사라면 대체 절차의 기록은 따로 제출해야 합니다. 사후에 복구한 C가 장애 구간 B의 기록을 대신할 수도 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

2026년 12월 19일 확인. CA-7의 지속적인 감시, AU-6의 감사 기록 검토, CA-2의 통제 평가를 분기 단위 사례에 적용했습니다. 기간을 나누고 당시 한도로 주문을 재계산하는 절차는 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
