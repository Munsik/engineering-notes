# Elasticsearch 9.6.0 · ML 작업 할당 / Job assignment

[입력 / Inputs](cases.py) · [1회 / Run 1](run1.ndjson) · [2회 / Run 2](run2.ndjson) · [환경과 명령 / Reproduction](../README.md#repeat)

ML 역할을 뺀 단일 노드에 새 작업을 순서대로 만들었습니다. 클러스터 설정을 먼저 바꾸고 새 job을 연 직후 상태를 한 번 조회했습니다. 두 회차의 관측은 아래와 같습니다.

| Lines | max_lazy_ml_nodes | allow_lazy_open | Open | First stats |
|---|---:|---|---|---|
| 5–8 | 0 | true | HTTP 200, opened true, empty node | opening |
| 9–12 | 1 | false | HTTP 200, opened true, empty node | opening |
| 13–16 | 1 | true | HTTP 200, opened true, empty node | opening |
| 17–20 | 0 | false | HTTP 429, insufficient capacity | closed |

각각 한 옵션만 설정한 두 조건에서도 대기 응답이 왔습니다. 처음 두 준비 실행에서는 이 조건을 각각 거절로 예상해 검사를 중단했습니다. 이후 두 번 새로 실행해 상태와 할당 설명을 함께 확인했습니다.

The first two exploratory attempts expected rejection with only one option enabled. Both observations contradicted that expectation. Each recorded run used a fresh cluster. New jobs shared the node and earlier pending jobs remained in place. We checked initial state only. No ML node was added, no datafeed ran and no autoscaler was present. Do not infer assignment latency, final state or behavior on a full ML node.
