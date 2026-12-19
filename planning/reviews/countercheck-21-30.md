# 발행 순서 21~30편 추가 검증과 재심

2026-12-19 KST · [검증 기준](../SECURITY-VALIDATION.md) · [재실행 방법](../../labs/security/rechecks/README.md) · [첫 실험 검토와 근거 절](security-21-30.md)

이 기록은 아래 글의 수정된 주장에 대한 최신 판정이다. 첫 실험의 원본은 그대로 보존했다. 각 추가 실습의 사례는 A부터 새로 시작한다. 두 실험의 분모를 합치지 않는다.

집필 후 CISO와 시니어 실무자의 관점에서 작성자가 다시 검토했다. 외부 전문가 심사나 독립적인 운영 효과 평가는 받지 않았다. 아래에서 1과 0은 각 글에 적은 두 판정을 뜻하며 ?는 판단 보류다. 기대값은 실행 전에 고정한 합성 업무 기준이다. 프로그램이 명세대로 동작해도 업무 기준과 다를 수 있다.

원본 두 회차와 새 실행을 대조했다. 같은 입력에서 출력 차이는 없었다. 한영 원고와 실습을 320·390·768·1280px Chromium에서 확인했다. 통과는 아래 범위로 좁힌 결론에 대한 편집 판정이다. 병합과 배포는 별도다.

## 21편 · 차단 한 건의 가치와 오차단 한 건의 비용

[한국어](../../src/content/docs/security/architecture/02-second-control.md) · [English](../../src/content/docs/en/security/architecture/02-second-control.md) · [계획](../../labs/security/rechecks/21/plan.json) · [기대값](../../labs/security/rechecks/21/expected.json) · [실행 코드](../../labs/security/rechecks/21/../replay.py) · [1차](../../labs/security/rechecks/21/run1.json) · [2차](../../labs/security/rechecks/21/run2.json)

8건, A~H 순서. 1은 차단, 0은 통과.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `11111001` | `11000000` | `1110010?` |

- **CISO 반론** 두 번째 장치가 정상 업무도 막는다면 추가 투자의 근거가 있는가?
- **실무 반례** C와 F는 입력이 같고 정책이 반대다. 병행하면 C를 더 막지만 F도 막는다. D는 미탐, E는 공통 장애, H는 두 번째 기록 누락이다.
- **재심 통과 범위** 위반 6건 중 3건 차단, 2건 통과, 1건 미확인이다. 정상 2건 중 1건을 막았다. 추가 차단으로 줄일 손실보다 중단·조사·도입 비용이 크면 권고가 바뀐다. 두 장치의 실효성이나 독립성은 입증하지 않았다.

## 26편 · 수신 기록이 이번 파일의 것일까

[한국어](../../src/content/docs/security/data-loss/04-receipt-evidence.md) · [English](../../src/content/docs/en/security/data-loss/04-receipt-evidence.md) · [계획](../../labs/security/rechecks/26/plan.json) · [기대값](../../labs/security/rechecks/26/expected.json) · [실행 코드](../../labs/security/rechecks/26/../replay.py) · [1차](../../labs/security/rechecks/26/run1.json) · [2차](../../labs/security/rechecks/26/run2.json)

7건, A~G 순서. 1은 범위 밖 저장, 0은 해당 없음.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `11???01` | `1011101` | `11???01` |

- **CISO 반론** 수신 이력만으로 피해 범위와 후속 조치를 확정할 수 있는가?
- **실무 반례** B는 송신 성공 표시가 없어도 대상과 버전이 맞는다. C는 버전, D는 수신처가 달라 A와 다른 결론이 난다. G는 저장과 열람이 갈린다.
- **재심 통과 범위** 일치하는 수신 증거 A·B·G까지만 범위 밖 저장을 확인한다. C·D·E는 추가 대조한다. 동일 수신처·버전에 여러 번 전달했다면 전송 식별자도 필요하다. 열람과 재전달은 따로 확인한다.

## 28편 · 경보가 없었던 걸까, 기록을 잃은 걸까

[한국어](../../src/content/docs/security/assurance/04-joint-misses.md) · [English](../../src/content/docs/en/security/assurance/04-joint-misses.md) · [계획](../../labs/security/rechecks/28/plan.json) · [기대값](../../labs/security/rechecks/28/expected.json) · [실행 코드](../../labs/security/rechecks/28/../replay.py) · [1차](../../labs/security/rechecks/28/run1.json) · [2차](../../labs/security/rechecks/28/run2.json)

9건, A~I 순서. 1은 경보, 0은 경보 없음.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `111010010` | `1000?0?0?` | `11101?1??` |

- **CISO 반론** 추가 경보가 조사 부담을 늘려 더 중요한 사건을 지연시키지 않는가?
- **실무 반례** 두 신호의 9개 조합을 모두 실행했다. E는 한 신호가 참이어서 OR은 경보가 난다. F는 한 신호가 거짓이고 다른 쪽은 누락돼 OR을 확정할 수 없다.
- **재심 통과 범위** AND에서 OR로 바꾸면 경보는 1건에서 5건으로 늘지만 정상 G도 포함된다. 사건 H는 OR에서도 보류다. 세 건씩 보류되더라도 구성은 다르다. 사건 분포와 조사 비용이 달라지면 선택이 바뀐다.

## 29편 · 중간 위임이 끊긴 경우

[한국어](../../src/content/docs/security/agents/04-delegation-chain.md) · [English](../../src/content/docs/en/security/agents/04-delegation-chain.md) · [계획](../../labs/security/rechecks/29/plan.json) · [기대값](../../labs/security/rechecks/29/expected.json) · [실행 코드](../../labs/security/rechecks/29/../replay.py) · [1차](../../labs/security/rechecks/29/run1.json) · [2차](../../labs/security/rechecks/29/run2.json)

7건, A~G 순서. 1은 실행, 0은 거절.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `10?0001` | `1111101` | `10?0001` |

- **CISO 반론** 중간 위임을 확인할 수 없을 때 정상 주문이 지연되는 비용은 감수할 만한가?
- **실무 반례** A에서 중간 범위만 좁힌 B, 원장이 빠진 C, 회수된 D를 나눴다. E와 G는 실행 시각이 같고 만료 시각만 다르다.
- **재심 통과 범위** 중간 위임도 필요한 정책에서 B·D·E는 거절하고 C는 보류한다. 새 기한을 적용한 G는 허용한다. 별도 직접 권한이 있으면 경로를 다시 판단한다. 실제 토큰 연쇄 회수 동작으로 일반화할 수 없다.
