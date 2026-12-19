# 발행 순서 3~8편 추가 검증과 재심

2026-12-19 KST · [검증 기준](../SECURITY-VALIDATION.md) · [재실행 방법](../../labs/security/rechecks/README.md) · [첫 실험 검토와 근거 절](security-03-08.md)

이 기록은 아래 글의 수정된 주장에 대한 최신 판정이다. 첫 실험의 원본은 그대로 보존했다. 각 추가 실습의 사례는 A부터 새로 시작한다. 두 실험의 분모를 합치지 않는다.

집필 후 CISO와 시니어 실무자의 관점에서 작성자가 다시 검토했다. 외부 전문가 심사나 독립적인 운영 효과 평가는 받지 않았다. 아래에서 1과 0은 각 글에 적은 두 판정을 뜻하며 ?는 판단 보류다. 기대값은 실행 전에 고정한 합성 업무 기준이다. 프로그램이 명세대로 동작해도 업무 기준과 다를 수 있다.

원본 두 회차와 새 실행을 대조했다. 같은 입력에서 출력 차이는 없었다. 한영 원고와 실습을 320·390·768·1280px Chromium에서 확인했다. 통과는 아래 범위로 좁힌 결론에 대한 편집 판정이다. 병합과 배포는 별도다.

## 04편 · 인사 기록과 접근 권한이 다를 때

[한국어](../../src/content/docs/security/identity/01-account-cutoff.md) · [English](../../src/content/docs/en/security/identity/01-account-cutoff.md) · [계획](../../labs/security/rechecks/04/plan.json) · [기대값](../../labs/security/rechecks/04/expected.json) · [실행 코드](../../labs/security/rechecks/04/../replay.py) · [1차](../../labs/security/rechecks/04/run1.json) · [2차](../../labs/security/rechecks/04/run2.json)

7건, A~G 순서. 1은 허용, 0은 거절.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `1001?00` | `1111101` | `1001?00` |

- **CISO 반론** 계약 종료 시점에 모두 차단하면 인수인계까지 멈추지 않는가?
- **실무 반례** B와 G는 종료 이후와 경계에서 캐시가 남았다. C와 D는 이관 결재가 같아도 실행자가 다르다. E처럼 새 실행자를 모르면 어떻게 할 것인가?
- **재심 통과 범위** 이관된 업무는 확인된 후임자 D만 계속한다. E는 담당자가 원장을 확인할 때까지 보류한다. 별도 서비스 계정의 유효 기간과 실제 캐시 전파 시간은 측정하지 않았다.

## 06편 · 판정대로 저장했는데도 잘못된 주문이라면

[한국어](../../src/content/docs/security/assurance/01-enforcement-proof.md) · [English](../../src/content/docs/en/security/assurance/01-enforcement-proof.md) · [계획](../../labs/security/rechecks/06/plan.json) · [기대값](../../labs/security/rechecks/06/expected.json) · [실행 코드](../../labs/security/rechecks/06/../replay.py) · [1차](../../labs/security/rechecks/06/run1.json) · [2차](../../labs/security/rechecks/06/run2.json)

8건, A~H 순서. 1은 일치, 0은 불일치.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `1001???1` | `110111?1` | `1001???1` |

- **CISO 반론** 거절된 주문이 저장되지 않았다는 사실만으로 통제 투자를 정당화할 수 있는가?
- **실무 반례** B에서는 110을 잘못 허용하고 그대로 저장해도 두 기록은 맞는다. D에서 버전만 바꾼 E와 시도만 바꾼 F도 단순 대조를 통과한다.
- **재심 통과 범위** 한도 100을 별도로 적용하면 B는 불일치다. H의 100은 허용된다. E·F와 저장 기록이 없는 G는 보류한다. 다른 장애가 거절된 주문의 저장을 막았을 가능성은 남는다.
