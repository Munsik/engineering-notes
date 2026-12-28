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
  label: "06. 분기별 통제 증거"
  order: 6
related:
  - security/assurance/01-enforcement-proof
  - security/assurance/02-log-receipts
tags: [audit]
measuredVersions: []
lastReviewed: '2026-12-27'
---

분기 마지막 날, 화면에는 모든 승인 규칙이 켜져 있습니다. 5월에는 배포가 실패했고 6월에는 예외를 연장했습니다. 감사인이 4월부터 6월까지 통제가 계속 작동했는지 묻습니다. 어떤 기록을 내시겠습니까?

[사례별로 직접 판단하기](#decision-36) · [추가 실습](#recheck-36) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 6건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-36" data-reasons="{&quot;A&quot;:&quot;4월 거래 목록이 완전하고 당시 판정과 처리 결과가 일치합니다.&quot;,&quot;B&quot;:&quot;분기 말에는 규칙이 켜져 있었지만 5월 배포 장애 구간에는 유효한 통제가 없었습니다.&quot;,&quot;C&quot;:&quot;복구 이후의 기록만 일치합니다. 앞선 장애 구간은 별도로 확인하세요.&quot;,&quot;D&quot;:&quot;6월 초 거래 목록이 완전한지 확인할 기록을 복구하세요.&quot;,&quot;E&quot;:&quot;이번 기준은 승인된 대체 절차를 인정합니다. 자동 통제가 계속 작동했다는 뜻은 아닙니다.&quot;,&quot;F&quot;:&quot;6월 말 재시도에서 판정과 처리 결과가 다릅니다. 해당 거래를 다시 대조하세요.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;]}" data-methods="[&quot;분기 말 화면&quot;, &quot;기간별 통제 이력&quot;, &quot;거래까지 대조&quot;]" data-outcomes="[&quot;입증&quot;, &quot;불일치&quot;, &quot;판단 보류&quot;]" data-start="1">

**어느 구간에서 통제가 작동했음을 입증할 수 있나요?**

한 분기를 서로 겹치지 않는 여섯 구간으로 나눴습니다. 첫 실습에서는 당시 정책이나 승인된 대체 절차가 유효해야 합니다. 거래 목록이 완전하고 판정과 처리 결과도 일치해야 해당 구간을 입증한 것으로 봅니다. 판정 자체가 당시 한도에 맞았는지는 추가 실습에서 확인합니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 4월 정기 운영 (A) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 5월 배포 (B) | 분기 말 규칙 활성화 예 · 당시 통제 유효 아니요 · 전체 거래 확인 예 · 판정과 처리 일치 아니요 |
| 5월 복구 뒤 (C) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 6월 초 거래 (D) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 미확인 · 판정과 처리 일치 예 |
| 6월 대체 절차 (E) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 예 |
| 6월 말 재시도 (F) | 분기 말 규칙 활성화 예 · 당시 통제 유효 예 · 전체 거래 확인 예 · 판정과 처리 일치 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 분기 말 설정으로 설명할 수 없는 기간

첫 기준은 같은 분기 말 화면을 여섯 구간에 적용합니다. 두 번째는 당시 통제가 유효했는지만 봅니다. 세 번째는 당시 통제와 거래 목록의 완전성을 확인하고 판정과 처리 결과를 대조합니다.

| 비교 기준 | 판정 결과 (6건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 분기 말 화면 | 입증 6 · 불일치 0 · 판단 보류 0 | B, D, F |
| 기간별 통제 이력 | 입증 5 · 불일치 1 · 판단 보류 0 | D, F |
| 거래까지 대조 | 입증 3 · 불일치 2 · 판단 보류 1 | 없음 |

분기 말 화면만 보면 여섯 구간이 모두 통과합니다. 5월 배포에 실패한 B에서는 유효한 통제가 없었고 판정과 처리 결과도 달랐습니다. 6월 말 F에서는 통제가 유효했지만 재시도 결과가 판정과 달랐습니다. 설정 이력만으로는 F의 오류를 찾을 수 없습니다.

기록이 뒷받침하는 구간은 4월 A, 5월 복구 뒤 C, 6월에 승인된 대체 절차를 쓴 E입니다. 6월 초 D는 거래 목록이 완전한지 몰라 보류했습니다. 구간의 길이와 거래량이 다를 수 있어 세 구간을 입증했다고 통제 효과가 50%라고 말할 수는 없습니다.

<span id="추가-실습--잘못된-승인도-그대로-처리하면-두-기록이-일치합니다"></span>

## 추가 실습 · 주문 당시의 한도로 다시 판단하기

<section id="recheck-36" data-recheck="{&quot;methods&quot;:[&quot;판정과 저장 대조&quot;,&quot;기대 판정까지 대조&quot;],&quot;outcomes&quot;:[&quot;입증&quot;,&quot;불일치&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;금액 80 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;기본 한도 안에서 승인하고 저장했습니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;금액 120 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;기본 한도 100을 넘은 120을 승인하고 저장했습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;금액 120 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 0 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;한도를 넘은 주문을 거절했고 저장하지 않았습니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 아니요 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;금액 80 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 0 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;승인했지만 저장되지 않았습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;금액 80 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 0 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;당시 유효한 정책이 없었습니다.&quot;,&quot;reference&quot;:&quot;불일치&quot;,&quot;display&quot;:&quot;금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 아니요 · 적용 한도 100&quot;,&quot;target&quot;:&quot;0&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;금액 80 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 80 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 1 · 대체 한도 0&quot;,&quot;before&quot;:&quot;?&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;판정 기록이 없어 주문 원장과 연결할 수 없습니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;금액 80 · 판정 기록 없음 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;?&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;금액 120 · 적용 한도 150&quot;,&quot;inputs&quot;:&quot;금액 120 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;승인된 대체 한도 150에서는 120을 허용합니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 150&quot;,&quot;target&quot;:&quot;1&quot;},&quot;H&quot;:{&quot;name&quot;:&quot;금액 100 · 적용 한도 100&quot;,&quot;inputs&quot;:&quot;금액 100 · 입력 허용 1 · 최종 저장 1 · 정책 유효 1 · 판정 누락 0 · 대체 한도 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;100은 한도에 포함됩니다.&quot;,&quot;reference&quot;:&quot;입증&quot;,&quot;display&quot;:&quot;금액 100 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100&quot;,&quot;target&quot;:&quot;1&quot;}},&quot;start&quot;:&quot;B&quot;}">

앞의 여섯 구간과 별개로 여덟 구간에 주문을 한 건씩 뒀습니다. 주문·정책·판정·저장 기록은 각각 다른 표에 있습니다. 두 기준 모두 유효한 정책이 있어야 합니다. 먼저 서버의 허용 판정과 최종 저장 여부를 대조합니다. 두 번째 기준은 주문 금액과 당시 한도로 승인 여부를 다시 계산해 서버 판정과도 대조합니다.

사례 번호는 A부터 다시 시작합니다. 기본 한도는 100이고 G에만 승인된 대체 한도 150을 적용합니다. 한도와 같은 금액도 허용합니다. 판정 기록이 없으면 판단을 보류합니다.

**판정과 저장 대조 → 기대 판정까지 대조**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 금액 80 · 적용 한도 100 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |
| B · 금액 120 · 적용 한도 100 | 금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 불일치 |
| C · 금액 120 · 적용 한도 100 | 금액 120 · 서버의 허용 판정 아니요 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |
| D · 금액 80 · 적용 한도 100 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 아니요 · 정책 유효 예 · 적용 한도 100 | 불일치 → 불일치 |
| E · 금액 80 · 적용 한도 100 | 금액 80 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 아니요 · 적용 한도 100 | 불일치 → 불일치 |
| F · 금액 80 · 적용 한도 100 | 금액 80 · 판정 기록 없음 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 판단 보류 → 판단 보류 |
| G · 금액 120 · 적용 한도 150 | 금액 120 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 150 | 입증 → 입증 |
| H · 금액 100 · 적용 한도 100 | 금액 100 · 서버의 허용 판정 예 · 최종 저장 예 · 정책 유효 예 · 적용 한도 100 | 입증 → 입증 |

</details>

</section>

당시 한도로 승인 여부를 다시 계산하면 입증한 주문은 8건 중 5건에서 4건으로 줄어듭니다. 결과가 바뀐 주문은 B뿐입니다. 같은 금액 120인 C는 거절했고 저장하지 않았습니다. G는 대체 한도 안에서 승인하고 저장했습니다.

기본 한도보다 금액이 작은 A와 정확히 100인 H는 모두 저장했습니다. D는 승인 뒤 저장되지 않았고 E는 정책이 유효하지 않았습니다. F는 저장 기록은 있지만 판정 기록이 없어 두 기준 모두 보류했습니다. 이 합성 실습에서는 작성자가 네 표를 모두 만들고 주문 목록이 완전하다고 가정했습니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="배포와 예외 적용 시각으로 기간을 나누고 주문별 한도와 판정, 저장 결과를 대조하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**주문 금액과 저장 결과가 같아도 당시 한도에 따라 한쪽만 오처리일 수 있습니다.**

추가 실습에서 B와 G는 모두 금액 120으로 승인하고 저장했습니다. B는 기본 한도 100을 넘었으므로 잘못 승인한 주문입니다. G는 승인된 대체 한도 150 안에 있어 승인이 맞습니다.

분기 말 설정 화면만으로는 분기 내내 통제가 작동했음을 입증할 수 없습니다. 감사 담당자는 구간별로 주문 당시의 한도와 판정, 저장 결과를 대조하세요. 오처리는 정정을 요청하고, 판정 기록이 없으면 판단을 보류한 뒤 기록을 복구해 주문 목록과 다시 맞춰 보세요.

5월 배포 실패와 6월 예외 연장은 따로 보고하세요. 5월 기록을 복구해도 6월 예외의 적용 기간과 범위는 별도로 확인해야 합니다.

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

배포·예외·복구 시각으로 기간을 나누고 구간마다 규칙 버전과 결재 번호를 남기세요. 별도 업무 원장으로 대상 주문이 빠짐없는지 확인하세요. 첫 실습에서 5월 배포 실패(B)와 6월 말 재시도 오류(F)의 영향을 받은 거래는 찾아 정정합니다. 6월 초(D)의 누락 기록도 복구합니다. 이후 세 구간을 다시 대조합니다.

첫 실습의 E는 감사 기준이 승인된 대체 절차를 인정해 통과했습니다. 자동 통제가 한 번도 끊기지 않았는지가 질문이라면 대체 절차를 쓴 구간을 따로 밝혀야 합니다. 복구 뒤 C의 기록도 장애가 있던 B의 근거로 쓸 수 없습니다.

도식의 마지막 질문에 답하려면 주문별 금액과 당시 한도가 필요합니다. 첫 실습에는 이 두 값이 없습니다. 추가 실습의 G와 B는 모두 판정과 저장 결과가 같지만 당시 한도로 다시 계산하면 G만 통과합니다.

## 실험 기록과 근거

첫 실습은 Python 3.12.16과 SQLite 3.55.0으로 두 번 실행해 같은 CSV를 얻었습니다. 작성자가 합성 사례와 기준을 함께 정했으므로 운영 환경의 정확도를 추정할 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/36-quarter-evidence/run2/observations.csv)

2026년 12월 19일 확인. CA-7은 지속적인 모니터링, AU-6은 감사 기록 검토·분석·보고, CA-2는 통제 평가를 다룹니다. 분기를 나누는 기준과 주문 한도 100·150, 판정 재계산 절차는 이 실습에서 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · CA-7, AU-6, CA-2](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/run2.json) · [시험 코드](https://github.com/Munsik/engineering-notes/blob/ccdeb13c25fe7f6461bcd33661d6310184642f74/labs/security/rechecks/36/trial.py) · [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/a/r5/final)
