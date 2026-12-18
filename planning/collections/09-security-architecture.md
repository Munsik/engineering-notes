# 9. 보안 아키텍처

[전체 순서와 후속 9-2~9-6](../SECURITY.md) · 보안 영역 /security/architecture/

## 9-1. 가장 중요한 서버부터 보호하면 될까?

전체 02. 전송 시점에 유효한 승인이 필요할 때 재검사를 한 곳에만 추가한다면 어디를 고를까?

- 원장 추출 뒤 대기하면 어떤 요청이 만료되는가?
- 공통 서비스를 거치지 않는 전송을 어떤 기록으로 찾는가?
- 직접 연동만 더 민감하거나 조회 장애가 발생하면 선택이 바뀌는가?
- 복구 뒤 재시도할 때 무엇을 다시 확인하는가?

8-1은 조사 조건, 8-2는 권한 변화와 조사 순서다. 여기서는 전송 전 개입 위치를 바꾼다. 실제 침입 확률, DB 강화 효과, 상용 제품 성능은 범위 밖이다.

[한국어](../../src/content/docs/security/architecture/01-control-placement.md) · [English](../../src/content/docs/en/security/architecture/01-control-placement.md) · [실험](../../labs/security/architecture/01-control-placement/) · [검토 기록](../reviews/09-01.md)

## 후속 원고와 실습

- [x] 9-2. [보안 장비를 하나 더 추가하면 얼마나 안전해질까?](../../src/content/docs/security/architecture/02-second-control.md) · [English](../../src/content/docs/en/security/architecture/02-second-control.md) · [실험](../../labs/security/decisions/21-second-control/)
- [x] 9-3. [네트워크를 분리하면 어디까지 보호할 수 있을까?](../../src/content/docs/security/architecture/03-network-boundary.md) · [English](../../src/content/docs/en/security/architecture/03-network-boundary.md) · [실험](../../labs/security/decisions/22-network-boundary/)
- [x] 9-4. [보안 시스템이 장애를 일으키면 업무를 멈춰야 할까?](../../src/content/docs/security/architecture/04-outage-policy.md) · [English](../../src/content/docs/en/security/architecture/04-outage-policy.md) · [실험](../../labs/security/decisions/13-outage-policy/)
- [x] 9-5. [차단해야 할까, 탐지하고 조사해야 할까?](../../src/content/docs/security/architecture/05-intervene.md) · [English](../../src/content/docs/en/security/architecture/05-intervene.md) · [실험](../../labs/security/decisions/20-intervene/)
- [x] 9-6. [백업에 성공했다면 복구도 가능할까?](../../src/content/docs/security/architecture/06-restore-test.md) · [English](../../src/content/docs/en/security/architecture/06-restore-test.md) · [실험](../../labs/security/decisions/35-restore-test/)
