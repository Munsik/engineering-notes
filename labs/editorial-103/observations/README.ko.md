# 집계값만 남았을 때 놓치는 것

[English](README.md) · [1회차](run1.jsonl) · [2회차](run2.jsonl) · [입력 생성과 요청](run.py) · [검산](check.py)

2026년 12월 20일 한국 시각 기준으로 Rancher Desktop에서 [Elasticsearch 9.6.0](https://www.docker.elastic.co/r/elasticsearch/elasticsearch:9.6.0) Basic 노드를 한 대씩 새로 띄워 두 번 확인했습니다. 각 노드에 CPU 2개, 메모리 2,160 MiB, 힙 768 MiB를 할당했습니다. 시작 확인 후 회차당 요청은 83개입니다. 외부 네트워크와 호스트 포트를 쓰지 않고 직접 만든 컨테이너만 정리합니다. 재실행하려면 새 출력 경로, 로컬 이미지와 [Nori 플러그인](https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip)을 준비하세요. 실행 전에 ZIP을 [공개된 SHA-512](https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip.sha512)와 비교합니다.

```sh
python3 -B check.py
# Optional fresh runs on two disposable nodes
python3 -B run.py /tmp/observations-new /path/to/analysis-nori-9.6.0.zip
python3 -B check.py /tmp/observations-new
```

## 정답이 1위인 질의가 늘었어도 두 질의의 순위는 떨어졌습니다

검색 06과 같은 [65개 절과 정답을 표시한 질의 36개](../../search/retrieval-layer/corpus.json)를 썼습니다. [multi_match](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-multi-match-query)에서 절 제목의 가중치만 1에서 2로 바꿨습니다. 질의마다 두 조건의 순서를 번갈아 적용하고 2회차에는 순서를 뒤집었습니다. 두 조건 모두 본문에 문서 제목과 절 제목을 포함했습니다. 기본 샤드 1개에 복제본 없이 Nori를 사용했습니다. 모델 추론이나 재정렬은 실행하지 않았습니다.

| 절 제목 가중치 | 정답 절 1위 | MRR@10 | 서버 중앙값(ms) 1회 / 2회 | 클라이언트 중앙값(ms) 1회 / 2회 |
| --- | --- | --- | --- | --- |
| 1 | 30/36 | 0.8912 | 3 / 3 | 53.405 / 51.704 |
| 2 | 31/36 | 0.9014 | 3 / 3 | 54.547 / 51.458 |

MRR@10은 첫 정답 순위의 역수를 평균한 값입니다. 상위 10개에 정답이 없으면 0점입니다. 높을수록 정답을 앞에서 찾았습니다. 두 회차의 순위는 같았습니다. 19번은 2위에서 1위가 됐지만 20번은 4위에서 5위로, 23번은 3위에서 4위로 내려갔습니다. 가중치를 적용하기 전에 이 질의들을 먼저 살펴보세요. 시간은 각각 정렬한 뒤 18번째와 19번째의 평균을 구했습니다. 서버는 [`took`](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search)을 읽고, 클라이언트는 Docker exec와 curl 실행 시간까지 쟀습니다. 클라이언트에서 더 빨랐던 조건은 회차마다 달랐습니다. 운영 지연을 추정하거나 [이전 EIS 집계](../../search/retrieval-layer/results/ech-9.5.5.json)에서 빠진 요청 시간을 복원할 수 없습니다.

## 무엇을 한 건으로 세는가

- **알림.** [기존 분 단위 기록](../../detection/silencing/results/ech-9.6.0.json)에서 가능한 두 가지 수신 내역을 만들고 추가한 7건의 시각만 1분씩 옮겼습니다. Elasticsearch로 집계하니 양쪽 모두 문서 97건, 서비스와 분의 조합 90개였습니다. 54분에만 한쪽은 8건, 다른 쪽은 4건이었습니다. 두 번 모두 같았습니다. [기존 합계](../notifications.py)로 실제 내역을 특정할 수 없습니다. 알림을 보내거나 받지는 않았습니다.
- **대화 시간.** 가상 대화 100건에 100~10,000ms를 부여했습니다. 가장 느린 대화 한 건의 시간만 20행에 반복했습니다. 오름차순으로 세어 전체 건수의 95%를 올림한 위치의 값을 p95로 정했습니다. 대화마다 한 번씩 세면 9,500ms, 총 119행을 세면 10,000ms였습니다. 두 회차의 차이는 없었습니다. p95가 높으면 느린 쪽의 대기 시간이 깁니다. 임계값을 바꾸기 전에 대화 ID와 중복된 시간을 확인하세요. Elasticsearch에서 집계한 버킷으로 Python에서 순위를 계산했습니다. [이전 Hosted 화면](../../search/agent-traces/results/ech-9.6.0.json)의 계산 알고리즘이나 대화별 지연을 복원한 결과는 아닙니다.
