# 발행 순서 9~20편 추가 검증과 재심

2026-12-19 KST · [검증 기준](../SECURITY-VALIDATION.md) · [재실행 방법](../../labs/security/rechecks/README.md) · [첫 실험 검토와 근거 절](security-09-20.md)

이 기록은 아래 글의 수정된 주장에 대한 최신 판정이다. 첫 실험의 원본은 그대로 보존했다. 각 추가 실습의 사례는 A부터 새로 시작한다. 두 실험의 분모를 합치지 않는다.

집필 후 CISO와 시니어 실무자의 관점에서 작성자가 다시 검토했다. 외부 전문가 심사나 독립적인 운영 효과 평가는 받지 않았다. 아래에서 1과 0은 각 글에 적은 두 판정을 뜻하며 ?는 판단 보류다. 기대값은 실행 전에 고정한 합성 업무 기준이다. 프로그램이 명세대로 동작해도 업무 기준과 다를 수 있다.

원본 두 회차와 새 실행을 대조했다. 같은 입력에서 출력 차이는 없었다. 한영 원고와 실습을 320·390·768·1280px Chromium에서 확인했다. 통과는 아래 범위로 좁힌 결론에 대한 편집 판정이다. 병합과 배포는 별도다.

## 09편 · 두 기록이 같은 로그인에서 나왔을까

[한국어](../../src/content/docs/security-detection/03-after-sign-in.md) · [English](../../src/content/docs/en/security-detection/03-after-sign-in.md) · [계획](../../labs/security/rechecks/09/plan.json) · [기대값](../../labs/security/rechecks/09/expected.json) · [실행 코드](../../labs/security/rechecks/09/../replay.py) · [1차](../../labs/security/rechecks/09/run1.json) · [2차](../../labs/security/rechecks/09/run2.json)

8건, A~H 순서. 1은 우선 확인, 0은 별도 검토.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `10010?00` | `11111100` | `10010?00` |

- **CISO 반론** 다른 세션에서 이어진 고위험 조회를 뒤로 밀어도 되는가?
- **실무 반례** A와 B는 조회 세션만 다르다. C는 순서가 거꾸로이고 D와 E는 10분과 11분이다. F는 연결할 수 없다.
- **재심 통과 범위** 세션과 시각은 우선 확인 대상을 좁힐 때만 쓴다. 세션이 자주 바뀌는 업무는 다른 식별자로 다시 추적한다. 10분을 최적값으로 볼 근거는 없다.

## 12편 · 검색이 수집보다 빨랐다면

[한국어](../../src/content/docs/security/assurance/02-log-receipts.md) · [English](../../src/content/docs/en/security/assurance/02-log-receipts.md) · [계획](../../labs/security/rechecks/12/plan.json) · [기대값](../../labs/security/rechecks/12/expected.json) · [실행 코드](../../labs/security/rechecks/12/../replay.py) · [1차](../../labs/security/rechecks/12/run1.json) · [2차](../../labs/security/rechecks/12/run2.json)

9건, A~I 순서. 1은 통과, 0은 조치 필요.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `1??10?000` | `111101000` | `1??10?000` |

- **CISO 반론** 관측 시스템의 시계 오차 때문에 정상 업무까지 멈춰야 하는가?
- **실무 반례** B는 발행 전, C는 접수 전에 검색한 것으로 나온다. D와 E는 검색 시각만 다르다. F는 접수 기록이 없다.
- **재심 통과 범위** B·C·F의 지연 판정을 유보하고 기준 시계를 대조한다. D는 경계 통과, E는 기한 초과다. 시각 순서가 맞으면 검색 기한에 접수 기한이 포함된다. 두 조건의 효과를 중복 산정할 수 없다. 실제 전송 지연은 측정하지 않았다.

## 19편 · 승인 뒤 실행자의 권한이 사라졌다면

[한국어](../../src/content/docs/security/agents/03-approval-drift.md) · [English](../../src/content/docs/en/security/agents/03-approval-drift.md) · [계획](../../labs/security/rechecks/19/plan.json) · [기대값](../../labs/security/rechecks/19/expected.json) · [실행 코드](../../labs/security/rechecks/19/../replay.py) · [1차](../../labs/security/rechecks/19/run1.json) · [2차](../../labs/security/rechecks/19/run2.json)

6건, A~F 순서. 1은 실행, 0은 실행 중지.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `10?000` | `111000` | `10?000` |

- **CISO 반론** 이미 결재한 긴급 전송을 매번 재확인하다 마감이 지나면 어떻게 하는가?
- **실무 반례** A·B·C의 승인 내용은 같다. 실행 시점 권한만 유효, 회수, 미확인으로 바꿨다.
- **재심 통과 범위** 실행자의 현재 권한도 필요한 업무에서 B는 중지, C는 확인 전까지 보내지 않는다. 독립 집행 권한이 있는 별도 주체가 맡으면 그 주체의 정책으로 다시 평가한다. 실제 권한 회수 전파는 시험하지 않았다.

## 10편 · 기존 실습의 용어 정정

[한국어](../../src/content/docs/security-detection/05-alert-exceptions.md) · [English](../../src/content/docs/en/security-detection/05-alert-exceptions.md)

구현이 예상대로 작동해도 위반을 놓칠 수 있다. 기존 실습의 비교 대상을 구현의 예상 동작으로 명시했다. 기존 입력과 관측값을 유지했으며 추가 실험 수에 포함하지 않는다.
