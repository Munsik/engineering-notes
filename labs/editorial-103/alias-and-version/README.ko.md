# 전환 직후 확인할 값

[English](README.md)

이 디렉터리에서 `python3 -B check.py`로 두 회차 응답을 오프라인 검산한다. 새로 실행하려면 별도 빈 경로에 이 디렉터리와 이웃 디렉터리의 이름을 그대로 만들고 check.py와 [trial.py](../forecast-and-limits/trial.py)만 각각 복사한다. docker.elastic.co/elasticsearch/elasticsearch:9.6.0 이미지를 미리 받은 뒤 새 alias-and-version에서 `python3 -B check.py --capture`를 실행한다. 외부 네트워크를 끄고 CPU 1개, 메모리 3400m, 힙 768m로 단일 노드를 한 번에 하나씩 만들고 지운다. 두 JSON에 이미지 ID, 플랫폼, Python 버전, 합성 입력과 HTTP 요청·응답이 있다. 기존 파일은 덮어쓰지 않는다.

[이번 비교의 예상 결과](plan.ko.md)를 먼저 정했다. 첫 수집 뒤 GET의 생성·수정 시각 때문에 객체 전체 비교가 실패했다. 응답은 보존하고 버전과 프로세서를 따로 비교했다. 두 번 모두 기준선에는 v2만, 추가 연결 뒤에는 v2와 v3가 남았다. 버전 충돌 뒤 stage의 버전은 1, 이벤트 처리값은 old였다. 조건을 고쳐 등록하니 버전 2와 new가 됐다. 시뮬레이션은 응답에서 문서 원본 전체만 골랐다. 색인과 동시 부하는 측정하지 않았다.

별도 프로세스에서 `python3 -IB targets.py`와 `python3 -IB decision.py`를 각각 두 번 실행한다. 표준 출력을 각각 targets1.jsonl·targets2.jsonl, run-1.jsonl·run-2.jsonl과 비교한다. 각 모형은 합성 사례 다섯 건을 예상 판단과 대조한다. 배포 모형은 제품 시험과 다른 입력 필드를 쓴다. 두 모형 모두 제품에 접속하지 않는다.
