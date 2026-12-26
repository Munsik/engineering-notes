# 검색 문서와 예외 목록의 변경 확인

[English](README.md) · [실행 전 계획](plan.ko.md) · [요청과 검산](check.py) · [첫 회차](run1.json) · [두 번째 회차](run2.json)

이 폴더에서 `python3 -B check.py`로 저장 응답을 검산한다. 새 시험은 forecast-and-limits 옆에 빈 폴더를 만들어 check.py만 복사한다. Docker에 Elasticsearch 9.6.0 이미지를 준비하고 새 폴더에서 `python3 -B check.py --capture`를 실행한다. [실행 코드](../forecast-and-limits/trial.py)가 외부 통신을 차단한 Trial 단일 노드 두 곳을 차례로 만들고 제거한다. CPU 1개, 힙 768 MiB, 메모리 한도 3400 MiB다. 각 JSON에 합성 입력과 이미지 ID, 플랫폼, Python 버전, 28개 호출을 담았다. 호출별로 메서드, 경로, 본문, 단계, 상태 코드와 응답 순이다.

두 회차 모두 ID는 42지만 인덱스는 logs-a, logs-b, logs-a 순이다. 같은 순서로 took은 518/27/11ms와 459/28/8ms였다. 입력이 두 건뿐이고 순서가 고정됐으며 검색 대상도 바뀌었다. 속도 개선을 판정할 수 없다. 작업 설정과 목록을 다섯 번 대조했다. 공유 목록을 바꿨을 때만 기준 작업이 참조한 목록에 orders가 추가됐다. 제거 후 두 목록 모두 batch만 남았다. 작업을 열지 않아 반영 시간, 이상 레코드와 알림 변화는 알 수 없다.
