# 발행 순서 31~36편 추가 검증과 재심

2026-12-19 KST · [검증 기준](../SECURITY-VALIDATION.md) · [재실행 방법](../../labs/security/rechecks/README.md) · [첫 실험 검토와 근거 절](security-31-36.md)

이 기록은 아래 글의 수정된 주장에 대한 최신 판정이다. 첫 실험의 원본은 그대로 보존했다. 각 추가 실습의 사례는 A부터 새로 시작한다. 두 실험의 분모를 합치지 않는다.

집필 후 CISO와 시니어 실무자의 관점에서 작성자가 다시 검토했다. 외부 전문가 심사나 독립적인 운영 효과 평가는 받지 않았다. 아래에서 1과 0은 각 글에 적은 두 판정을 뜻하며 ?는 판단 보류다. 기대값은 실행 전에 고정한 합성 업무 기준이다. 프로그램이 명세대로 동작해도 업무 기준과 다를 수 있다.

원본 두 회차와 새 실행을 대조했다. 같은 입력에서 출력 차이는 없었다. 한영 원고와 실습을 320·390·768·1280px Chromium에서 확인했다. 통과는 아래 범위로 좁힌 결론에 대한 편집 판정이다. 병합과 배포는 별도다.

## 31편 · 같은 이벤트로 수신처 필드만 바꿔 보기

[한국어](../../src/content/docs/security-detection/07-rule-lifetime.md) · [English](../../src/content/docs/en/security-detection/07-rule-lifetime.md) · [계획](../../labs/security/rechecks/31/plan.json) · [기대값](../../labs/security/rechecks/31/expected.json) · [실행 코드](../../labs/security/rechecks/31/trial.py) · [1차](../../labs/security/rechecks/31/run1.json) · [2차](../../labs/security/rechecks/31/run2.json)

3건, A~C 순서. 1은 통과, 0은 재시험.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `101` | `111` | `101` |

- **CISO 반론** 정상 사건에 경보가 없다는 사실만으로 변경을 승인해도 되는가?
- **실무 반례** 동일한 JSON 두 건에 적용한 추출 키를 dest에서 recipient로 바꿨다. B에서는 두 값이 모두 사라져 정상 N과 위반 V 모두 조용했다. 복원한 C에서는 V만 다시 잡혔다.
- **재심 통과 범위** 경보 ID가 [V] → [] → [V]로 바뀐다. N만 보는 검사는 세 번 다 통과한다. 위반 대조군과 필드 검사를 포함해야 이 실패를 찾는다. 로컬 추출과 SQL의 사례로만 보류를 해제한다. 운영 룰 실행 주기와 지연은 미검증이다.

## 34편 · 대기열이 비었는데 작업이 끝나지 않았다면

[한국어](../../src/content/docs/security/agents/06-agent-stop.md) · [English](../../src/content/docs/en/security/agents/06-agent-stop.md) · [계획](../../labs/security/rechecks/34/plan.json) · [기대값](../../labs/security/rechecks/34/expected.json) · [실행 코드](../../labs/security/rechecks/34/trial.py) · [1차](../../labs/security/rechecks/34/run1.json) · [2차](../../labs/security/rechecks/34/run2.json)

6건, A~F 순서. 1은 정리 완료, 0은 대응 계속.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `10010?` | `110111` | `10010?` |

- **CISO 반론** 되돌릴 수 없는 외부 처리가 있으면 언제까지 업무를 중단해야 하는가?
- **실무 반례** B의 작업자는 대기열에서 요청을 가져간 뒤 검사 시점을 지나서 원장에 반영했다. C와 D는 정정 유무, D와 E는 재시도 예약 유무로 결론이 바뀐다.
- **재심 통과 범위** 확인 시점에 A·D만 정리됐다. F는 수신 증거가 필요하다. 업무 재개와 잔여 위험 수용은 별도로 결정한다. 순서를 고정한 로컬 작업자 실험으로 보류를 해제한다. 실제 외부 시스템 회수나 발생 빈도는 검증하지 않았다.

## 35편 · 잔액도 건수도 같은데 거래가 다르다면

[한국어](../../src/content/docs/security/architecture/06-restore-test.md) · [English](../../src/content/docs/en/security/architecture/06-restore-test.md) · [계획](../../labs/security/rechecks/35/plan.json) · [기대값](../../labs/security/rechecks/35/expected.json) · [실행 코드](../../labs/security/rechecks/35/trial.py) · [1차](../../labs/security/rechecks/35/run1.json) · [2차](../../labs/security/rechecks/35/run2.json)

3건, A~C 순서. 1은 재개 조건 충족, 0은 재개 보류.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `101` | `111` | `101` |

- **CISO 반론** 복구 기한이 촉박하면 건수와 잔액, 시험 쓰기만 맞아도 재개할 수 있는가?
- **실무 반례** A의 +100·−20을 B의 +90·−10으로 바꾸면 두 건, 잔액 80이 유지된다. −5를 기록하고 다시 열어도 75다. C는 올바른 원본으로 다시 시도했다.
- **재심 통과 범위** 새 SQLite 파일 세 개에서 요약 검사는 모두 통과했다. 거래별 대조는 B에서만 재개를 보류했다. 비교 원본 자체가 잘못되면 이 검사도 통과할 수 있다. 실제 복구 시간과 전체 서비스 정합성은 확인하지 않았다.

## 36편 · 잘못된 승인대로 처리해도 두 기록은 일치한다

[한국어](../../src/content/docs/security/assurance/06-quarter-evidence.md) · [English](../../src/content/docs/en/security/assurance/06-quarter-evidence.md) · [계획](../../labs/security/rechecks/36/plan.json) · [기대값](../../labs/security/rechecks/36/expected.json) · [실행 코드](../../labs/security/rechecks/36/trial.py) · [1차](../../labs/security/rechecks/36/run1.json) · [2차](../../labs/security/rechecks/36/run2.json)

8건, A~H 순서. 1은 입증, 0은 불일치.

| 업무 기준 | 첫 기준 관측 | 변경 후 관측 |
|---|---|---|
| `10100?11` | `11100?11` | `10100?11` |

- **CISO 반론** 판정과 저장이 일치한 구간을 그대로 경영진에게 보고해도 되는가?
- **실무 반례** B와 G는 같은 120을 허용해 저장했다. 유효한 한도가 각각 100과 150이다. F는 주문이 있어도 판정이 빠졌다. 로그만 세면 F가 빠진다.
- **재심 통과 범위** 주문 목록에서 시작해 유효한 한도를 다시 적용하면 입증 구간은 8개 중 5개에서 4개로 줄어든다. B는 불일치, G는 입증, F는 보류다. 구간당 한 주문인 로컬 대조에 한해 보류를 해제한다. 여러 거래가 섞인 분기 전체로 확대할 수 없다.

## 한영 합본 재검토

6·9·31·35·36편의 적용 문단에 첫 실습을 명시했다. 가령 36편 첫 실습 F는 6월 말 재시도 오류이고 추가 실습 F는 판정 기록 누락이다. 두 원장의 사례 번호만으로 판단을 옮겨서는 안 된다. 34편은 진행 중인 작업과 외부 결과를, 36편은 두 기록의 일치와 정책에 따른 판정의 일치를 별도 분기로 확인한다. 변경 후 입력과 관측값은 동일하다.
