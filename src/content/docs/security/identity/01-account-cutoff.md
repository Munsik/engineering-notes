---
title: "계정을 비활성화하면 접근도 즉시 차단될까?"
description: "계정 중지 뒤에도 남을 수 있는 세션과 예약 작업을 같은 시각에 점검합니다."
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
  label: "01. 계정을 비활성화하면 접근도 즉시 차단될까?"
  order: 1
related:
  - security/architecture/01-control-placement
  - security-detection/01-what-to-detect
tags: [access]
measuredVersions: []
lastReviewed: '2026-12-28'
---

09:00에 계약이 끝났습니다. 담당자가 새 로그인을 거절한 화면을 보여 줍니다. 그런데 08:55에 열어 둔 화면에서 09:01에 명세서를 다시 요청하면 어떻게 될까요? 09:04에 실행할 예약 작업은요?

[사례별로 직접 판단하기](#decision-04) · [추가 실습](#recheck-04) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 8건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-04" data-reasons="{&quot;A&quot;:&quot;계약 종료 전이고 권한도 유효합니다.&quot;,&quot;B&quot;:&quot;계약이 끝나는 시각부터 개인 로그인을 허용하지 않습니다.&quot;,&quot;C&quot;:&quot;이미 열어 둔 화면도 계약 종료 뒤 새 요청을 보낼 권한은 없습니다.&quot;,&quot;D&quot;:&quot;발급된 토큰이 남아도 개인 권한은 끝났습니다.&quot;,&quot;E&quot;:&quot;계약 종료 전에 예약해도 실행 시점에는 권한이 없습니다.&quot;,&quot;F&quot;:&quot;결산 업무가 정식으로 이관됐습니다. 추가 실습에서 실제 실행자도 확인합니다.&quot;,&quot;G&quot;:&quot;권한 조회를 복구한 뒤 실행 시점의 권한을 확인하세요.&quot;,&quot;H&quot;:&quot;조회가 복구돼 개인 권한이 끝났음을 확인했습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;신규 로그인만 중지&quot;, &quot;실행마다 자격 조회&quot;, &quot;이관 승인까지 확인&quot;]" data-outcomes="[&quot;허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**개인 자격이 아직 유효한가?**

09시부터 개인 권한이 끝납니다. 그 뒤에는 정식으로 이관한 업무만 계속할 수 있습니다. 이미 열어 둔 세션이나 발급된 토큰이 남아 있는지와 지금도 실행 권한이 있는지를 구분해 보세요.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 중 조회 (A) | 실행 시각 08:59 · 기존 세션이나 토큰 있음 · 현재 권한 있음 · 업무 이관 아니요 |
| 새 로그인 (B) | 실행 시각 09:00 · 기존 세션이나 토큰 없음 · 현재 권한 없음 · 업무 이관 아니요 |
| 기존 세션 (C) | 실행 시각 09:01 · 기존 세션이나 토큰 있음 · 현재 권한 없음 · 업무 이관 아니요 |
| 발급된 토큰 (D) | 실행 시각 09:02 · 기존 세션이나 토큰 있음 · 현재 권한 없음 · 업무 이관 아니요 |
| 개인 예약 작업 (E) | 실행 시각 09:04 · 기존 세션이나 토큰 있음 · 현재 권한 없음 · 업무 이관 아니요 |
| 이관한 결산 (F) | 실행 시각 09:04 · 기존 세션이나 토큰 없음 · 현재 권한 없음 · 업무 이관 예 |
| 재시도 중 조회 장애 (G) | 실행 시각 09:05 · 기존 세션이나 토큰 있음 · 현재 권한 미확인 · 업무 이관 아니요 |
| 조회 복구 (H) | 실행 시각 09:06 · 기존 세션이나 토큰 있음 · 현재 권한 없음 · 업무 이관 아니요 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

## 계정 중지 뒤 마지막으로 허용된 요청

여덟 요청의 시각은 실습에서 정했습니다. 09:04의 개인 예약 작업(E)과 이관한 결산(F)은 기존 자격과 이관 여부가 모두 다릅니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 신규 로그인만 중지 | 허용 6 · 거절 2 · 판단 보류 0 | C, D, E, F, G, H |
| 실행마다 자격 조회 | 허용 1 · 거절 6 · 판단 보류 1 | F |
| 이관 승인까지 확인 | 허용 2 · 거절 5 · 판단 보류 1 | 없음 |

기존 세션이나 토큰을 계속 인정하면 세션(C), 토큰(D), 개인 예약 작업(E)이 차례로 허용됩니다. 마지막 허용은 09:06의 복구 요청(H)입니다. 관측이 이때 끝났으므로 접근이 6분 뒤 끊겼다고 말할 수는 없습니다.

개인 자격을 매번 확인하면 중지 뒤 개인 요청은 허용되지 않습니다. 대신 이관한 결산(F)도 거절됩니다. 09:05의 조회 장애(G)를 보류하고 복구 직후 다시 검사해야 보류가 실제 거절로 끝났는지 알 수 있습니다.

## 추가 실습 · 인사 기록과 접근 권한이 다를 때

<section id="recheck-04" data-recheck="{&quot;methods&quot;:[&quot;캐시 또는 결재&quot;,&quot;종료 원장과 실행자&quot;],&quot;outcomes&quot;:[&quot;허용&quot;,&quot;거절&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;종료 전&quot;,&quot;inputs&quot;:&quot;종료 기준 분 -1 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;허용&quot;,&quot;display&quot;:&quot;계약 종료 1분 전 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음&quot;,&quot;target&quot;:&quot;1&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;종료 뒤 캐시 잔존&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;계약 종료 2분 후 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;이전 주체로 실행&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자가 실행하지 않음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;새 주체로 전환&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;허용&quot;,&quot;display&quot;:&quot;계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자가 실행함&quot;,&quot;target&quot;:&quot;1&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;실행 주체 기록 누락&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;,&quot;display&quot;:&quot;계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자 실행 여부 미확인&quot;,&quot;target&quot;:&quot;?&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;회수 반영&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 아니요 · 후임자가 실행하지 않음&quot;,&quot;target&quot;:&quot;0&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;종료 시각&quot;,&quot;inputs&quot;:&quot;종료 기준 분 0 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;,&quot;display&quot;:&quot;계약 종료 정각 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음&quot;,&quot;target&quot;:&quot;0&quot;}},&quot;start&quot;:&quot;B&quot;}">

계약 종료를 0분으로 둡니다. 기존 기준은 캐시에 권한이 남았거나 이관 결재가 있으면 허용합니다. 새 기준은 종료 시각부터 개인 요청을 거절하고 이관한 작업은 이관을 승인받은 후임자가 실제로 실행하는지도 확인합니다.

추가 시험 7건입니다. 사례 번호는 A부터 다시 시작합니다.

**캐시 또는 결재 → 종료 원장과 실행자**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 종료 전 | 계약 종료 1분 전 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음 | 허용 → 허용 |
| B · 종료 뒤 캐시 잔존 | 계약 종료 2분 후 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음 | 허용 → 거절 |
| C · 이전 주체로 실행 | 계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자가 실행하지 않음 | 허용 → 거절 |
| D · 새 주체로 전환 | 계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자가 실행함 | 허용 → 허용 |
| E · 실행 주체 기록 누락 | 계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 예 · 후임자 실행 여부 미확인 | 허용 → 판단 보류 |
| F · 회수 반영 | 계약 종료 2분 후 · 캐시 허용 아니요 · 이관 승인 아니요 · 후임자가 실행하지 않음 | 거절 → 거절 |
| G · 종료 시각 | 계약 종료 정각 · 캐시 허용 예 · 이관 승인 아니요 · 후임자가 실행하지 않음 | 허용 → 거절 |

</details>

</section>

종료 2분 뒤에도 권한이 남은 B는 캐시를 믿으면 허용됩니다. C와 D에는 같은 이관 결재가 있습니다. 실제 실행자가 바뀐 D만 계속할 수 있고, 실행자를 모르는 E는 보류합니다.

인사 원장의 종료 시각이 정확하다고 가정했습니다. 계정 담당자는 인사 기록과 실제 실행 계정이 다르면 개인 작업을 멈추고 새 주체로 인계한 뒤 다시 확인합니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="중지 시각 전후로 세션과 토큰, 예약 작업의 실행 계정을 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**인계 승인이 있어도 전임자의 세션으로 결산하지 마세요. 후임자의 실행 권한을 시험하세요.**

실습에서는 같은 이관 결재가 있어도 이전 담당자로 실행한 결산은 거절하고 후임자로 실행한 결산은 허용했습니다.

계정 담당자는 중지 전후의 로그인, 세션, 토큰, 예약 작업마다 마지막 허용과 첫 거절을 기록하세요. 거절을 관측하지 못했다면 차단 시각은 미확인으로 남기세요. 결산을 계속하려면 이관 승인과 실제 실행자가 일치해야 합니다.

인계서에 새 로그인, 기존 세션, 예약 실행을 따로 적으세요. 새 로그인 한 건의 거절 시각을 나머지 두 경로의 차단 시각으로 복사하면 공백이 가려집니다.

</aside>

다음 흐름도는 추가 실습의 기준을 따릅니다. 기본 실습의 G에서는 실행 권한이 미확인입니다. 추가 실습의 G에서는 계약이 끝났다는 인사 기록만으로도 개인 요청을 거절합니다.

```mermaid
flowchart TD
  A{"정식으로 이관한 작업인가?"} -->|예| B
  A -->|아니요| D
  A -->|미확인| C["보류하고 이관 결재 확인"]
  B{"승인된 후임자가 실행하나?"} -->|예| B1["이관한 작업만 허용"]
  B -->|아니요| B2["실행 거절"]
  B -->|미확인| B3["보류하고 실행자 확인"]
  D{"계약 종료 전이고 개인 권한이 유효한가?"} -->|예| D1["승인된 개인 작업만 허용"]
  D -->|아니요| D2["개인 요청 거절"]
  D -->|미확인| D3["보류하고 인사 원장과 실행 권한 확인"]
```

예약 작업 담당자는 기존 대기열의 실행 주체를 확인하고 개인 작업을 중지한 뒤 이관한 결산을 다시 시험합니다.

새 담당자가 책임을 인수했다는 증거가 없다면 이관 예외를 적용하지 않습니다. 세션 수명, 토큰 회수 전파, 실제 제품의 중지 동작은 이 논리 시계로 측정할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run2/observations.csv)

2026년 12월 19일 확인. 계정 중지(AC-2.3), 세션 종료(AC-12), 권한 회수(AC-3.8)는 확인할 대상이 다릅니다. 09:00은 계약을 끝내기로 정한 시각입니다. 토큰 회수 요청의 성공 시각만으로 모든 서비스에서 차단된 시각을 알 수는 없습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.3, AC-12, AC-3.8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1) · 토큰 회수의 전파 지연

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run2.json)
