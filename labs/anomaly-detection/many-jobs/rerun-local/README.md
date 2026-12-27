# 많은 job의 할당과 host별 분할을 독립 로컬 9.6.0 두 곳에서 반복 (2026-12-27)

[이상 탐지 11](https://munsik.github.io/engineering-notes/ml/anomaly-detection/11-many-jobs/)의 ECH 9.5.5 할당 시험은 콘솔로 한 번 실행한 손 요약이라 원문이 없습니다. 이번 실행은 그 숫자를 대체하지 않습니다. 같은 원리를 9.6.0에서 축소해 확인하고, 12월 18일 로컬 분할 비교를 Linux 컨테이너에서 응답 원문과 함께 다시 남겼습니다. 기대값과 철회 기준, 첫 실행 뒤 추가한 계획은 [PLAN.md](PLAN.md)에 있습니다.

- 환경: Elasticsearch 9.6.0 로컬 이미지(`--pull never`), 단일 노드, trial, security 끔, 힙 1 GB, 2 CPU, 컨테이너 3 GB, Linux aarch64([node.sh](node.sh)). 시험마다 새 컨테이너를 만들었고, env1의 컨테이너를 모두 지운 뒤 env2를 실행했습니다. ML 메모리 한도(`max_in_bytes`)는 966,367,641 B였습니다.
- 원문: `results/envN/*/calls.jsonl`(모든 요청과 응답), `alloc.json`, `alloc_seq.json`, `split/local-ml.json`, `split/stats-unfiltered.json`, `split/environment.json`. 요약: [analyze.py](analyze.py) → `results/summary.json`(두 번 실행해 같은 출력).

## 결과

| 시험 | env1 | env2 |
| --- | --- | --- |
| E-A0 `max_open_jobs: 600` | 400, `must be <= 512` | 같음 |
| E-A1 동시에 5개씩 열기(`max_open_jobs` 12, 기존 3개) | 묶음마다 2개만 열림(누적 2·4·6). 나머지는 429 `Node exceeds [2] the maximum number of jobs [2] in opening state` | 같음 |
| E-A1S 하나씩 열기(추가 계획) | 시험 job 5 → 9 → 9, 노드 전체 12. 나머지 6개는 429 `This node is full. Number of opened jobs and allocated native inference processes [12], xpack.ml.max_open_jobs [12].` | 같음 |
| `max_lazy_ml_nodes: 1` 뒤 하나 더 열기 | 429, `closed`(대기 상태로 남지 않음) | 같음 |
| E-S host별 50개 합계 / partition / 배율 | 1,198.29 / 25.88 MiB / 46.31배, 1,194.88 / 25.88 MiB / 46.18배 | 1,196.41 / 25.87 MiB / 46.25배, 1,194.38 / 25.84 MiB / 46.23배 |
| E-S host별 job 16 MiB 초과 | 50/50, 50/50 | 50/50, 50/50 |

- E-A1의 사전 기대(5·9·9)는 맞지 않았습니다. 로컬에는 lazy 노드가 없어 동시 요청이 `node_concurrent_job_allocations`(2)를 넘으면 기다리지 않고 거부됐습니다. 그 뒤 하나씩 여는 추가 시험을 등록하고 실행했고, 기대와 같았습니다.
- E-S: 입력 해시 `3f8ac25f…` 확인. 모든 job이 예상 건수(4,032 / 201,600)를 처리했고 `memory_status` ok였습니다.
  - `filter_path` 없는 통계에서 host별 한도는 16,777,216 B, partition 한도는 268,435,456 B였습니다. `model_bytes_exceeded`는 110개 모두 0이고 `peak_model_bytes`는 `model_bytes`와 같았습니다.
  - 사전 경쟁 가설 중 H-S2(ECH·Linux와 비슷함)가 맞았습니다. 12월 18일 macOS tar 노드의 값(합계 2.20 MiB)과 다릅니다. 원인이 OS인지 빌드인지는 이 시험으로 나누지 못합니다.
  - 편차: 합계 차이는 0.33% 이내였지만 job별 `model_bytes`는 회차·환경 사이에 최대 7.34% 달랐습니다(사전 기대 1% 이하와 다름).

반복하지 않은 것: 600개 규모, 자동 확장, operator 권한 거부, Kibana, upgrade mode, 재오픈 시간, 9.5.5.
