# 많은 job의 할당과 host별 분할을 독립 로컬 9.6.0 두 곳에서 반복하는 계획 (2026-12-27, 실행 전 기록)

대상: [이상 탐지 11](https://munsik.github.io/engineering-notes/ml/anomaly-detection/11-many-jobs/). ECH 9.5.5 할당 시험(`../results/ech-9.5.5.json`)은 콘솔로 한 번 실행한 손 요약이라 응답 원문이 없고, 로컬에 9.5.x 이미지도 없다. 이번 실행은 9.5.5 숫자를 대체하거나 채우지 않는다. 같은 원리를 9.6.0에서 축소해 확인하고, 12월 18일 로컬 분할 비교(`../../../repeat-96/local-ml.json`, macOS tar 노드 하나·한 프로세스·`filter_path` 조회)를 Linux 컨테이너에서 응답 원문과 함께 다시 남기는 것이 목적이다.

## 환경
- `docker.elastic.co/elasticsearch/elasticsearch:9.6.0` 로컬 이미지(`--pull never`), 단일 노드, trial, security 끔, cluster.name `notes-local-ad`, 힙 1 GB, 2 CPU, 컨테이너 메모리 3 GB, 루프백 포트, 볼륨 없음([node.sh](node.sh)).
- 환경 하나는 새 컨테이너 두 개다: 할당 시험용 하나, 분할 시험용 하나(설정이 섞이지 않게). env1의 두 컨테이너를 지운 뒤 env2를 만든다. 같은 호스트의 순차 실행이다.
- 모든 요청과 응답 원문을 `calls.jsonl`에 남기고 환경 응답(`GET /`, 라이선스, `_ml/info`, `_ml/memory/_stats`, 노드 OS·JVM, ML 설정 기본값)을 저장한다.

## E-A0 · 설정 범위 ([alloc.py](alloc.py))
- 기대: ML 설정 기본값 `max_open_jobs` 512, `max_machine_memory_percent` 30, `use_auto_machine_memory_percent` false, `node_concurrent_job_allocations` 2. `max_open_jobs: 600`은 HTTP 400이고 이유에 512가 나온다.
- 철회: 600이 받아들여지면 KO 41 / EN 38의 "최대값 512를 넘어 거부"를 "ECH 9.5.5에서"로 줄인다.

## E-A1 · 개수 한도에 걸린 할당 (축소)
- `xpack.ml.max_open_jobs: 12`. `../many_jobs.py alloc`의 job 본문(빈 `count` job, 16mb, datafeed 없음)으로 기존 job 3개를 먼저 열고, 시험 job 15개를 5개씩 세 묶음으로 동시에 연다. 묶음마다 30초 동안 2초 간격으로 할당을 기록한다.
- 원래 코드의 열기 `timeout`은 10m이다. 로컬에는 대기용 lazy 노드가 없어 할당되지 않는 요청이 오래 걸릴 수 있으므로 60s로 바꾼다(유일한 변경).
- 기대: 기존 3개 할당. 시험 job 할당이 묶음 1 뒤 5, 묶음 2 뒤 9(=12−3), 묶음 3 뒤 9. 노드 전체 할당 12. 할당되지 않은 시험 job 6개.
- 기록만: 할당되지 않은 열기 요청의 HTTP 상태와 오류 문구, `assignment_explanation`, `[0b] are available` 같은 문구가 나오는지, ML 메모리 응답.
- E-A1L(하나만 바꿈): `xpack.ml.max_lazy_ml_nodes: 1`로 바꾸고 job 하나를 더 연다. 가설: 오류 대신 노드 없이 `opening`으로 남고 설명에 개수 한도가 나온다. 어느 쪽이든 기록한다.
- 철회: 메모리가 충분한데 시험 job 할당이 9가 아니면 KO 60 / EN 57의 "101개가 기다린 이유를 설명할 수 있습니다"를 "9.5.5 요약의 개수와 맞습니다"로 줄이고, 핵심 판단 박스가 이 계산에 기대고 있음을 기록표에 남긴다(박스는 바꾸지 않는다).

## E-S · host별 분할 비교 재실행 ([split.py](split.py))
- `../../../repeat-96/ml.py`를 바꾸지 않고 모듈로 불러 실행한다. 바꾸는 것: 출력 파일 위치, 요청 로그, job 삭제 직전의 `filter_path` 없는 `_stats` 한 번. 실행 전에 `console.py`와 같은 입력 해시(`3f8ac25f…`)를 확인한다.
- 기대: `_count` 201,600. host별 job 처리 4,032건, partition 201,600건. `memory_status` ok. 한도 16 MiB / 256 MiB가 표시된다. `memory_status`가 ok가 아니면 `ml.py`가 멈추며, 그 자체를 결과로 기록한다.
- 경쟁 가설 둘(host별 `model_bytes` 중앙값으로 판단):
  - H-S1 macOS와 비슷함: 1 MiB 이하, 50개 합계가 2,301,766 B의 ±5% 이내.
  - H-S2 ECH·Linux와 비슷함: 50개 모두 16 MiB 이상.
  - 둘 다 아니면 세 번째 결과로 기록한다.
- 같은 환경의 두 회차와 env1·env2의 최대 상대 차이를 보고한다. 기대는 1% 이하.
- 판단:
  - H-S2이면 KO 131 / EN 126의 "차이의 원인은 확인하지 못했습니다"에 "Linux 컨테이너의 로컬 9.6.0에서도 50개 모두 16 MiB보다 컸다"를 원문 링크와 함께 덧붙인다. 원인(OS·빌드)을 단정하지는 않는다.
  - H-S1이면 문장은 두고 한도·최대값 필드가 있는 원문 링크만 덧붙인다.
  - env1과 env2가 1% 넘게 다르면 "로컬에서 0"을 같은 macOS 노드의 두 회차로 줄인다.

## 결과와 무관하게 범위를 표시할 곳
- KO 19 / EN 16: 9.5.5 할당 시험은 한 번.
- KO 39·89·215 / EN 36·86·210: "기록"을 "요약"으로.
- KO 96 / EN 93: 한 번의 관찰. EN은 1인칭 단수를 고친다.
- KO 104 / EN 101: 한 번 측정.
- KO 119 / EN 114: 두 9.6.0 비교는 각각 배포 하나·노드 하나에서 연달아 실행.

## 판정 기준
9.5.5 요약에 기대는 표와 숫자(KO 17–104, 110–117, 162–168, 219–225)는 이번 실행으로 바뀌지 않으므로 C12·C13은 보류로 남는다. 이번 결과는 9.6.0 로컬 부분의 근거만 더한다.

반복하지 않는 것: 600개 규모, 자동 확장, operator 권한 거부, Kibana 화면·동기화, upgrade mode, 재오픈 시간.

## 첫 실행 뒤 기록과 추가 계획 (2026-12-27, 추가 실행 전)
- E-A0: 두 환경 모두 `max_open_jobs: 600`이 HTTP 400(`must be <= 512`)이었다. 기본값 조회는 `filter_path`가 flat 키와 맞지 않아 비어 있었다.
- E-A1은 사전 기대(시험 job 5·9·9)와 달랐다. 두 환경 모두 묶음마다 다섯 요청 중 둘만 열렸고(누적 2·4·6, 노드 전체 8), 나머지는 HTTP 429였다. 이유: `Node exceeds [2] the maximum number of jobs [2] in opening state`. 로컬에는 lazy 노드가 없어 동시에 여는 요청이 `node_concurrent_job_allocations`(2)를 넘으면 기다리지 않고 거부됐다. 개수 한도 12에는 닿지 않았으므로 개수 원리는 시험되지 않았다. 이 결과는 그대로 남긴다. 사전 철회 기준에 따라 KO 60 / EN 57을 줄인다.
- E-A1L의 job은 노드 전체가 8개라 바로 열렸다. 가설을 시험하지 못했다.
- E-S는 `split.py`의 `ml.py` 경로가 한 단계 짧아(`parents[1]`) 시작 전에 멈췄다. 결과 폴더는 비어 있어 지웠다. `parents[2]`(HERE 기준)로 고쳐 새 컨테이너에서 다시 실행한다. 기대와 판단은 위와 같다.
- 추가 E-A1S([alloc_seq.py](alloc_seq.py)): E-A1과 같되 열기 요청을 하나씩 보낸다(바꾸는 것은 동시 요청 하나). 새 컨테이너, 두 환경.
  - 기대: 기존 3개 할당. 시험 job 할당은 묶음 1 뒤 5, 묶음 2 뒤 9, 묶음 3 뒤 9. 할당되지 않은 6개는 개수 한도를 이유로 거부된다.
  - lazy 대조: `max_lazy_ml_nodes: 1` 뒤 job 하나를 더 열면 노드 없이 `opening`으로 남는다는 가설. 기록만 한다.
  - E-A1S가 기대대로이면 9.6.0에서 개수 한도의 원리를 확인한 근거로 적는다. 9.5.5 숫자는 바꾸지 않는다. 기대와 다르면 결과만 기록한다.
