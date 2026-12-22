# 검색 반영 시점과 롤오버 뒤 재시도

[English](README.md) · [실행 전 계획](plan.ko.md) · [1회](run1.json) · [2회](run2.json)

이 폴더에서 `python3 -B check.py`로 저장 응답을 검증한다. 새 실행은 JSON을 제외한 사본 옆에 [공통 실행 코드](../forecast-and-limits/trial.py)를 같은 상대 경로로 두고 지정 Docker 이미지를 미리 준비한 뒤 `python3 -B check.py --capture`로 한다. 외부 네트워크 없이 자체 관리형 Elasticsearch 9.6.0 Trial 새 노드를 한 번에 하나씩 두 번 띄운다. 각 노드는 CPU 1개, 힙 768 MiB다. 각 파일에 이미지 ID, 플랫폼, Python 버전과 요청·응답 순서가 있다. Bulk 항목 충돌은 의도한 조건이다.

두 회차의 건수와 상태 코드 차이는 0이다. 자동 refresh를 끄면 end를 실시간 GET으로 전후 모두 찾았고 검색은 refresh 후에만 찾았다. UTC 01시로 NOW를 고정했을 때 시작 시각 초과 조건만 쓰면 end와 future가 남고 종료 시각 이하도 요구하면 end만 남았다. 실제 시계 호출은 문법 확인용이다. 합성 사건 하나의 Bulk create 세 항목은 차례로 201, 409, 201이었다. 롤오버 뒤에는 서로 다른 두 인덱스에 a-42가 남았다. 룰 실행이나 수집기 동작, 처리량은 측정하지 않았다.
