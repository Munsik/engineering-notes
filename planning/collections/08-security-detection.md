# 8. 보안 탐지 설계

보안 영역(/security/)의 첫 시리즈다. 기존 /security-detection/ 주소를 유지한다. 접근 권한 설정은 access, Kibana 알림의 전달과 신뢰성은 detection, SIEM에서 조사할 행위를 고르고 검증하는 과정은 security-detection에서 다룬다.

## 8-1. 무엇을 탐지해야 하나?

- [x] 보호 대상, 허용 범위, 조사 근거와 개입 시점을 결정하는 트리
- [x] 외부 침입, 내부 반출, 에이전트 위임 범위의 차이와 경보 분류 실습
- [x] 차단 뒤 재시도, 승인 동기화 지연, 수신 계정 도용, 원본 로그 누락 구분
- [x] 가상 사례 20건, 정책과 추가 조건 32개 조합, Python과 브라우저 판정 비교
- [x] 한·영 개요와 본문, 관련 글, 실습과 재현 자료 연결

[한국어](../../src/content/docs/security-detection/01-what-to-detect.md) · [English](../../src/content/docs/en/security-detection/01-what-to-detect.md) · [실습](../../labs/security-detection/)

공식 문서와 연구 자료는 본문 각 절 및 두 부록에서 직접 연결한다. 수치는 정규화한 가상 입력의 조건식 결과다. SIEM 성능 또는 Elastic Security 룰 실행 실측으로 표시하지 않는다.

## 후속 원고와 실습

- [x] 8-2. [공격 경로가 길수록 더 위험할까?](../../src/content/docs/security-detection/02-path-length.md) · [English](../../src/content/docs/en/security-detection/02-path-length.md) · [실험](../../labs/security/decisions/03-path-length/)
- [x] 8-4. [단일 이벤트와 상관분석, 언제 어떤 것을 써야 할까?](../../src/content/docs/security-detection/04-event-link.md) · [English](../../src/content/docs/en/security-detection/04-event-link.md) · [실험](../../labs/security/decisions/08-event-link/)
