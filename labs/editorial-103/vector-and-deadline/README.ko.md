# 벡터 입력과 판정 기한

[English](README.md)

여기서 `python3 -B check.py`로 두 원본을 검산한다. 새로 실행할 때는 빈 경로에 각 상위 폴더 이름을 유지해 check.py와 [trial.py](../forecast-and-limits/trial.py)만 복사한다. docker.elastic.co/elasticsearch/elasticsearch:9.6.0을 미리 받은 뒤 새 vector-and-deadline에서 `python3 -B check.py --capture`를 실행한다. 네트워크를 끄고 CPU 1개, 메모리 3400m, 힙 768m로 Trial 노드를 한 번에 하나씩 만들고 지운다. 두 JSON에는 이미지 ID, 플랫폼, Python 버전과 요청·응답이 있다. 기존 원본은 덮어쓰지 않는다.

[계획](plan.ko.md)에 따라 네 좌표가 모두 0.5인 float 벡터를 색인했다. 두 번 모두 양쪽에서 성공했고 두 배로 키우면 cosine에서만 성공했다. 영벡터는 모두 거절됐고 원복 뒤 다시 성공했다. 별도 383·384차원 필드의 기본값은 각각 int8_hnsw와 bbq_hnsw였다. 임베딩 모델은 실행하지 않았다.

경보 ID 다섯 개로 제한하면 1,000ms 이하인 ID는 a, b, d다. 색인 전에 초 아래를 버리면 두 번 모두 c가 추가됐다. 시각 필드가 없는 ID는 별도 조회에서 매번 e였다. 실제 규칙, 전달과 Workflow는 실행하지 않았다.

별도 프로세스에서 `python3 -IB rank-check.py`와 `python3 -IB response-check.py`를 각각 두 번 실행한다. 표준 출력을 같은 접두어의 run1.jsonl과 run2.jsonl에 대조한다. 검색 판단과 저장 시각에 관한 재시도 등 각 다섯 사례를 모의한다. 저장 모형은 지연과 정밀도를 함께 바꾼다. Elasticsearch 시험은 정밀도만 바꾼다.
