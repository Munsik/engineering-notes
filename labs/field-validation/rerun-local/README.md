# MES 이상 탐지 시험을 독립 9.6.0 노드 두 곳에서 반복 (2026-12-27)

[이상 탐지 09](https://munsik.github.io/engineering-notes/ml/anomaly-detection/09-manufacturing-aiops/)의 A2 시험(2026-12-18, ECH 9.6.0 배포 한 곳, job 두 개)의 ML 부분을 서로 독립인 새 로컬 노드 두 곳에서 한 번씩 반복했습니다. 기대값과 철회 기준은 실행 전에 [PLAN.md](PLAN.md)에 적었습니다. 원래 결과(`../mes.json`, `../steps.json`)는 바꾸지 않았습니다.

- 환경: `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`(로컬 이미지, `--pull never`), 단일 노드, trial, security 끔, 힙 1g, 루프백 포트, 볼륨 없음([node.sh](node.sh)). aarch64.
- 요청: [run.py](run.py)가 `node ../mes.mjs load|start|reads`의 출력을 그대로 보내고(해시 7개 확인), 각 조회를 `filter_path` 없이 한 번 더 보냅니다. 버킷, 기여도, 스냅샷, job 설정, 환경 응답도 저장했습니다.
- 결과: `results/run1/`, `results/run2/`(`requests.json`에 모든 요청과 응답, `results.json`, `environment.json`), `results/offline.txt`(오프라인 재확인).

## 결과

| # | 기대값 | run1 | run2 |
| --- | --- | --- | --- |
| 1 | bulk 1,352건 오류 없음, 두 job `closed`·1,352건·`ok` | 일치 | 일치 |
| 2 | 2026-11-14 00:00 구간 0건 | 두 job 0건 | 두 job 0건 |
| 3 | 2026-11-15 00:00 구간 4건, 탐지기 0–3, actual 600000·10·35·150 | 일치 | 일치 |
| 4 | typical ±2%, 점수 90 이상 | typical은 원본의 끝자리에서 차이가 있지만 표의 단위로 소수 둘째 자리까지 반올림하면 ECH와 같음. 점수 네 건 모두 94.8922970051572(ECH와 같음) | run1과 같음 |
| 5 | 기록만 | job 1과 job 2, run1과 run2의 축약 응답이 서로 완전히 같음 | |

ECH 축약 응답과 다른 곳은 typical의 마지막 자릿수뿐이었습니다. index는 `number_of_replicas: 1`이라 단일 노드에서 yellow였습니다(그대로 둠).

오프라인 재확인: `node mes.mjs`와 본문이 인용한 editorial-103 검사 7개를 두 번씩 실행해 모두 종료 코드 0, 같은 출력이었습니다. `targets-and-routing/compare.py`는 새 노드를 띄우는 수집 전용이라 다시 돌리지 않았고, 저장된 run1·run2 원본을 그대로 둡니다.

반복하지 않은 것: workflow(`mes.yaml`)의 `ai.prompt` 단계는 ECH 관리형 커넥터의 유료 추론을 써서 로컬에서 같은 조건을 만들 수 없습니다. AI 단계와 승인 분기는 ECH 배포 한 곳의 관측으로 남습니다.
