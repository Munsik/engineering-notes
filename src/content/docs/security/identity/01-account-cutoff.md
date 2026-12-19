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
---

09:00에 계약이 끝났습니다. 담당자가 새 로그인을 거절한 화면을 보여 줍니다. 그런데 08:55에 열어 둔 화면에서 09:01에 명세서를 다시 요청하면 어떻게 될까요? 09:04에 실행할 예약 작업은요?

[사례별로 직접 판단하기](#decision-04) · [추가 실습](#recheck-04) · [입력과 판정식](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/plan.json)

## 실습에서 확인할 조건

<section id="decision-04" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;E&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;F&quot;: [&quot;1&quot;, &quot;0&quot;, &quot;0&quot;, &quot;1&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;], &quot;H&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;]}" data-methods="[&quot;신규 로그인만 중지&quot;, &quot;실행마다 자격 조회&quot;, &quot;이관 승인까지 확인&quot;]" data-outcomes="[&quot;허용&quot;, &quot;거절&quot;, &quot;판단 보류&quot;]" data-start="2">

**개인 자격이 아직 유효한가?**

각 요청을 허용할지 결정합니다. 09:00부터 개인 권한은 끝납니다. 명시적으로 이관한 공용 업무만 계속합니다. 시각은 09:00 기준 분이고 음수는 중지 전입니다. 기존 증표는 해당 요청에 쓸 수 있는 세션이나 토큰을 뜻합니다. 현행 자격은 실행 시 조회한 값입니다.

표에서 사례를 고르고 아래에서 기준을 바꿔 보세요. 가상 기록을 사용합니다. 여부는 1이 예, 0이 아니요입니다. 미확인은 기록이 부족하다는 뜻입니다.

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 계약 중 조회 (A) | 상대 시각 -1 · 기존 증표 1 · 현행 자격 1 · 업무 이관 0 |
| 새 로그인 (B) | 상대 시각 0 · 기존 증표 0 · 현행 자격 0 · 업무 이관 0 |
| 기존 세션 (C) | 상대 시각 1 · 기존 증표 1 · 현행 자격 0 · 업무 이관 0 |
| 발급된 토큰 (D) | 상대 시각 2 · 기존 증표 1 · 현행 자격 0 · 업무 이관 0 |
| 개인 예약 작업 (E) | 상대 시각 4 · 기존 증표 1 · 현행 자격 0 · 업무 이관 0 |
| 이관한 결산 (F) | 상대 시각 4 · 기존 증표 0 · 현행 자격 0 · 업무 이관 1 |
| 재시도 중 조회 장애 (G) | 상대 시각 5 · 기존 증표 1 · 현행 자격 미확인 · 업무 이관 0 |
| 조회 복구 (H) | 상대 시각 6 · 기존 증표 1 · 현행 자격 0 · 업무 이관 0 |

<div class="not-content" data-console data-pagefind-ignore>아래 표에서 실행 결과를 비교할 수 있습니다.</div>

</section>

## 기준을 바꾼 결과

가상 사례 8건에 각 조건을 적용했습니다. 같은 사례를 다른 조건으로 다시 평가하므로 행별 건수를 합치지 않습니다. 보류를 포함해 사전에 정한 업무 판정과 다른 경우를 마지막 열에 표시했습니다.

| 비교 기준 | 판정 결과 (8건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 신규 로그인만 중지 | 허용 6 · 거절 2 · 판단 보류 0 | C, D, E, F, G, H |
| 실행마다 자격 조회 | 허용 1 · 거절 6 · 판단 보류 1 | F |
| 이관 승인까지 확인 | 허용 2 · 거절 5 · 판단 보류 1 | 없음 |

기존 증표를 계속 인정하면 세션(C), 토큰(D), 개인 예약 작업(E)이 차례로 허용됩니다. 마지막 허용은 09:06의 복구 요청(H)입니다. 관측이 이때 끝났으므로 접근이 6분 뒤 끊겼다고 말할 수는 없습니다.

개인 자격을 매번 확인하면 중지 뒤 개인 요청은 허용되지 않습니다. 대신 이관한 결산(F)도 거절됩니다. 09:05의 조회 장애(G)를 보류하고 복구 직후 다시 검사해야 보류가 실제 거절로 끝났는지 알 수 있습니다.

## 추가 실습 · 인사 기록과 접근 권한이 다를 때

<section id="recheck-04" data-recheck="{&quot;methods&quot;:[&quot;캐시 또는 결재&quot;,&quot;종료 원장과 실행자&quot;],&quot;outcomes&quot;:[&quot;허용&quot;,&quot;거절&quot;,&quot;판단 보류&quot;],&quot;reference&quot;:&quot;업무 기준&quot;,&quot;rows&quot;:{&quot;A&quot;:{&quot;name&quot;:&quot;종료 전&quot;,&quot;inputs&quot;:&quot;종료 기준 분 -1 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;허용&quot;},&quot;B&quot;:{&quot;name&quot;:&quot;종료 뒤 캐시 잔존&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;},&quot;C&quot;:{&quot;name&quot;:&quot;이전 주체로 실행&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;},&quot;D&quot;:{&quot;name&quot;:&quot;새 주체로 전환&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 1&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;1&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;허용&quot;},&quot;E&quot;:{&quot;name&quot;:&quot;실행 주체 기록 누락&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 ?&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;?&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;판단 보류&quot;},&quot;F&quot;:{&quot;name&quot;:&quot;회수 반영&quot;,&quot;inputs&quot;:&quot;종료 기준 분 2 · 캐시 허용 0 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;0&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;},&quot;G&quot;:{&quot;name&quot;:&quot;종료 시각&quot;,&quot;inputs&quot;:&quot;종료 기준 분 0 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0&quot;,&quot;before&quot;:&quot;1&quot;,&quot;after&quot;:&quot;0&quot;,&quot;trace&quot;:&quot;종료 시각부터 개인 자격은 끝납니다. 이관된 일이라도 새 실행자를 확인해야 합니다.&quot;,&quot;reference&quot;:&quot;거절&quot;}},&quot;start&quot;:&quot;B&quot;}">

계약 종료를 0분으로 둡니다. 기존 기준은 캐시에 권한이 남았거나 이관 결재가 있으면 허용합니다. 새 기준은 종료 시각부터 개인 요청을 거절하고 이관한 작업은 새 실행 주체까지 확인합니다.

추가 시험 7건입니다. 사례 번호는 A부터 다시 시작합니다. 1은 예, 0은 아니요, ?는 미확인입니다.

**캐시 또는 결재 → 종료 원장과 실행자**

<div class="not-content" data-replay data-pagefind-ignore>아래 표를 열어 입력과 결과를 비교하세요.</div>

<details>
<summary>모든 추가 입력과 두 결과 보기</summary>

| 사례 | 입력 | 두 기준의 결과 |
| --- | --- | --- |
| A · 종료 전 | 종료 기준 분 -1 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0 | 허용 → 허용 |
| B · 종료 뒤 캐시 잔존 | 종료 기준 분 2 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0 | 허용 → 거절 |
| C · 이전 주체로 실행 | 종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 0 | 허용 → 거절 |
| D · 새 주체로 전환 | 종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 1 | 허용 → 허용 |
| E · 실행 주체 기록 누락 | 종료 기준 분 2 · 캐시 허용 0 · 이관 승인 1 · 새 주체 확인 ? | 허용 → 판단 보류 |
| F · 회수 반영 | 종료 기준 분 2 · 캐시 허용 0 · 이관 승인 0 · 새 주체 확인 0 | 거절 → 거절 |
| G · 종료 시각 | 종료 기준 분 0 · 캐시 허용 1 · 이관 승인 0 · 새 주체 확인 0 | 허용 → 거절 |

</details>

</section>

종료 2분 뒤에도 권한이 남은 B는 캐시를 믿으면 허용됩니다. C와 D에는 같은 이관 결재가 있습니다. 실제 실행자가 바뀐 D만 계속할 수 있고, 실행자를 모르는 E는 보류합니다.

인사 원장의 종료 시각이 정확하다고 가정했습니다. 계정 담당자는 인사 기록과 실제 실행 계정이 다르면 개인 작업을 멈추고 새 주체로 인계한 뒤 다시 확인합니다.

## 업무에 적용할 때

```mermaid
flowchart TD
  Z{"판단할 근거가 충분한가?"} -->|아니요| W["보류 후 기록 확인"]
  Z -->|예| A{"개인 자격이 아직 유효한가?"}
  A -->|예| B["허용된 개인 업무만 계속"]
  A -->|아니요| C["이관 결재와 새 실행 주체 확인"]
```

계정 담당자는 중지 시각과 마지막 허용, 첫 거절을 경로별로 기록합니다. 예약 작업 담당자는 기존 대기열의 실행 주체를 확인하고 개인 작업을 중지한 뒤 이관한 결산을 다시 시험합니다.

새 담당자가 책임을 인수했다는 증거가 없다면 이관 예외를 적용하지 않습니다. 세션 수명, 토큰 회수 전파, 실제 제품의 중지 동작은 이 논리 시계로 측정할 수 없습니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/079f5c3822c58e666967bac17aa87498c6be7e3c/labs/security/decisions/04-account-cutoff/run2/observations.csv)

2026년 12월 19일 확인. 아래 자료는 설계 근거입니다. 이 글의 사례와 판정 조건은 실습을 위해 정했습니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-2.3, AC-12, AC-3.8](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final) · [RFC 7009 §2.1](https://www.rfc-editor.org/rfc/rfc7009.html#section-2.1) · 토큰 회수의 전파 지연

추가 시험은 별도 프로세스에서 두 번 실행했습니다. 두 결과 파일이 일치했습니다. 화면에서 선택하면 저장된 관측값을 보여 줍니다.

[실행 방법](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/README.md) · [실행기](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/replay.py) · [입력](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/plan.json) · [기대값](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/expected.json) · [첫 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run1.json) · [반복 실행](https://github.com/Munsik/engineering-notes/blob/9895c29f6f7bb40d0060a165be5cb01f4f9d2f8b/labs/security/rechecks/04/run2.json)
