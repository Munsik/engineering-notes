---
title: "유출된 파일의 접근 권한을 회수하면 대응이 끝날까?"
description: "링크를 닫은 뒤에도 남은 복사본과 재공유 기록을 따라갑니다."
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
  label: "06. 유출된 파일의 접근 권한을 회수하면 대응이 끝날까?"
  order: 6
related:
  - security/data-loss/04-receipt-evidence
  - security/identity/01-account-cutoff
tags: [protection, storage]
measuredVersions: []
lastReviewed: '2026-12-28'
---

외부에 잘못 전달한 공유 링크를 비활성화했습니다. 상대방은 어제 파일을 저장했고 팀원 한 명에게 전달했습니다. 지금 링크가 열리지 않는다는 화면만으로 회수 작업을 끝내도 될까요?

[사례별로 직접 판단하기](#decision-33) · [핵심 판단](#key-takeaway)

**실습 조건** · 2026년 12월 19일 · 합성 사례 7건 · 첫 실습은 [판정 기준과 입력](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/plan.json)을 고정하고 규칙별 결과를 비교합니다.

## 실습에서 확인할 조건

<section id="decision-33" data-reasons="{&quot;A&quot;:&quot;링크를 닫았고 저장된 복사본과 추가 전달이 없음을 확인했습니다.&quot;,&quot;B&quot;:&quot;이미 저장한 복사본이 남아 있습니다. 수신자에게 처리 결과를 확인하세요.&quot;,&quot;C&quot;:&quot;재공유한 대상에 대한 조치가 남았습니다.&quot;,&quot;D&quot;:&quot;수신자 목록을 복원해 추가 전달을 확인하세요.&quot;,&quot;E&quot;:&quot;알려진 복사본과 추가 수신자에 대한 조치를 확인했습니다.&quot;,&quot;F&quot;:&quot;원본 링크가 다시 열렸습니다. 접근부터 제한하세요.&quot;,&quot;G&quot;:&quot;다운로드 기록을 복구해야 복사본이 남았는지 알 수 있습니다.&quot;}" data-decisions="{&quot;A&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;B&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;0&quot;, &quot;0&quot;], &quot;C&quot;: [&quot;0&quot;, &quot;1&quot;, &quot;1&quot;, &quot;0&quot;], &quot;D&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;1&quot;, &quot;?&quot;], &quot;E&quot;: [&quot;1&quot;, &quot;1&quot;, &quot;1&quot;, &quot;1&quot;], &quot;F&quot;: [&quot;0&quot;, &quot;0&quot;, &quot;0&quot;, &quot;0&quot;], &quot;G&quot;: [&quot;?&quot;, &quot;1&quot;, &quot;?&quot;, &quot;?&quot;]}" data-methods="[&quot;링크만&quot;, &quot;첫 복사본 포함&quot;, &quot;전달 범위 포함&quot;]" data-outcomes="[&quot;범위 내 종결&quot;, &quot;조치 계속&quot;, &quot;판단 보류&quot;]" data-start="1">

**링크를 닫고 알려진 복사본과 추가 수신자까지 확인했는가?**

여기서는 확인한 전달 범위의 조치를 마칠 수 있는지 판단합니다. 링크가 닫히고 알려진 복사본과 재공유 대상의 조치가 확인돼야 합니다. 복사본이 없다고 확인된 경우에는 복사본 처리 여부를 묻지 않습니다. 추가 수신자가 없다고 확인한 경우도 후속 확인 완료로 셉니다.

<div class="not-content" data-console data-pagefind-ignore>전체 사례를 펼쳐 본 뒤 아래 결과표와 비교하세요.</div>

<details class="sd-all">
<summary>전체 사례와 입력 기록 보기</summary>

| 사례 | 판단에 쓸 기록 |
| --- | --- |
| 다운로드 없음 (A) | 링크 회수 예 · 복사본 존재 아니요 · 복사본 처리 미확인 · 후속 확인 완료 예 |
| 저장본 남음 (B) | 링크 회수 예 · 복사본 존재 예 · 복사본 처리 아니요 · 후속 확인 완료 예 |
| 재공유 미조치 (C) | 링크 회수 예 · 복사본 존재 예 · 복사본 처리 예 · 후속 확인 완료 아니요 |
| 수신자 목록 누락 (D) | 링크 회수 예 · 복사본 존재 예 · 복사본 처리 예 · 후속 확인 완료 미확인 |
| 후속 확인 완료 (E) | 링크 회수 예 · 복사본 존재 예 · 복사본 처리 예 · 후속 확인 완료 예 |
| 원본 링크 재활성 (F) | 링크 회수 아니요 · 복사본 존재 예 · 복사본 처리 예 · 후속 확인 완료 예 |
| 다운로드 기록 장애 (G) | 링크 회수 예 · 복사본 존재 미확인 · 복사본 처리 아니요 · 후속 확인 완료 예 |

</details>

</section>

<span id="기준을-바꾼-결과"></span>

<span id="공유를-끊은-뒤에도-남은-사본"></span>

## 공유를 끊은 뒤에도 남은 복사본

일곱 사례에서 확인한 범위의 조치를 끝낼 수 있는지 비교했습니다. 모든 복사본이 사라졌음을 입증하는 시험은 아닙니다.

| 비교 기준 | 판정 결과 (7건) | 업무 기준과 다른 사례 |
| --- | --- | --- |
| 링크만 | 범위 내 종결 6 · 조치 계속 1 · 판단 보류 0 | B, C, D, G |
| 첫 복사본 포함 | 범위 내 종결 4 · 조치 계속 2 · 판단 보류 1 | C, D |
| 전달 범위 포함 | 범위 내 종결 2 · 조치 계속 3 · 판단 보류 2 | 없음 |

링크가 닫힌 여섯 건 가운데 A와 E만 확인한 범위의 조치를 끝낼 수 있습니다. A는 내려받은 복사본이 없고, E는 이미 전달한 복사본까지 처리했습니다. 두 건은 같은 결론에 서로 다른 증거가 필요합니다.

B에서는 첫 수신자의 저장본이 남았습니다. C처럼 첫 수신자가 삭제해도 다음 수신자의 조치는 별개입니다. 수신자 명단이 빠진 D와 다운로드 이력이 끊긴 G는 확인할 대상부터 다릅니다.

## 업무에 적용할 때

<aside id="key-takeaway" data-next="파일 버전별로 다운로드와 재전달 기록을 따라가며 각 수신자의 처리 결과를 확인하세요." aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**공유 링크를 닫은 뒤에는 내려받은 복사본이 어디까지 전달됐는지 확인하세요.**

실습에서 링크가 닫힌 여섯 건 중 확인한 범위의 대응을 끝낼 수 있는 건은 두 건이었습니다. 한 건은 내려받은 복사본이 없었고 다른 한 건은 전달된 복사본까지 조치했습니다.

파일 버전별로 수신자와 복사본 처리 결과를 기록하세요. 새 수신자가 확인되면 조사를 다시 여세요. 처리 여부를 모르는 복사본은 미확인으로 남기고 사건을 종결하기 전에 업무 책임자가 남은 위험을 어떻게 처리하기로 했는지 기록하세요.

원래 수신자가 삭제를 확인해도 다시 전달받은 사람의 복사본은 별도 항목으로 남기세요. 두 복사본의 처리 책임자가 다를 수 있습니다.

</aside>

```mermaid
flowchart TD
  A{"링크를 닫고 알려진 복사본을 모두 처리했나?"} -->|예| D
  A -->|아니요| A2["남은 접근과 복사본 조치 계속"]
  A -->|미확인| A3["다운로드 기록과 복사본 위치 확인"]
  D{"추가 수신자가 없거나 후속 조치를 마쳤나?"} -->|예| D1["확인한 전달 범위만 종결"]
  D -->|아니요| D2["추가 수신자 조치 계속"]
  D -->|미확인| D3["공유 이력 복구"]
```

대응 담당자는 파일 버전과 수신자별 전달 시각을 적고 필요한 증거를 보존합니다. 자료 소유자와 각 수신자의 격리·삭제 또는 적법한 보존 상태를 확인합니다. 마지막으로 기존 링크를 다시 시험해 F처럼 재활성화됐는지 확인합니다.

오프라인 복사본이나 화면 촬영까지 배제할 수는 없습니다. 새로운 수신자를 찾으면 해당 경로를 다시 열어 조사합니다. 신고와 통지 여부는 확인한 영향과 적용 요건에 따라 별도로 판단합니다.

## 실험 기록과 근거

Python 3.12.16과 SQLite 3.55.0으로 두 번 실행했습니다. 두 회차의 CSV는 바이트 단위로 일치했습니다. 작성자가 사례와 기준을 함께 설계해 운영 환경에서의 정확도는 알 수 없습니다.

[재현 방법](https://github.com/Munsik/engineering-notes/tree/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions) · [1회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run1/observations.csv) · [2회 원본](https://github.com/Munsik/engineering-notes/blob/e307738ba9d984893c8ac35053dd69aeaede5812/labs/security/decisions/33-existing-copies/run2/observations.csv)

2026년 12월 19일 확인. AC-3.8은 접근 권한 회수, AC-21은 공유 권한, IR-4는 사고 대응을 다룹니다. 이 사례에서는 링크를 닫은 뒤에도 복사본과 재전달 이력을 계속 추적합니다.

[NIST SP 800-53 Rev. 5 (5.2.0) · AC-3.8, AC-21, IR-4](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final)
