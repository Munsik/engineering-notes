# 안정성 운영 labs

2026-12-18 추가 실측 · 03·04·05·07·09의 장애 재현과 수집 스크립트 실행을 [9.6.0 로컬 실험과 원본 결과](../ops-checks/)에서 확인할 수 있습니다.

[안정성 운영 컬렉션](https://munsik.github.io/engineering-notes/operations/)의 진단 명령 모음입니다. Kibana Dev Tools에 붙여 넣어 씁니다.

| 파일 | 글 |
| --- | --- |
| [`daily-checks.console`](daily-checks.console) | 01. 평소 점검 |
| [`red-yellow.console`](red-yellow.console) | 02. RED와 YELLOW |
| [`node-triage.console`](node-triage.console) | 03. 노드 장애 |
| [`disk-full.console`](disk-full.console) | 04. 디스크 부족 |
| [`slow-cluster.console`](slow-cluster.console) | 05. 성능 저하 |
| [`expensive-queries.console`](expensive-queries.console) | 06. 무거운 query |
| [`unstable-cluster.console`](unstable-cluster.console) | 07. 불안정한 클러스터 |
| [`recoverability.console`](recoverability.console) | 08. 복구 가능성 |
| [`offline-collect.sh`](offline-collect.sh) | 09. 폐쇄망 점검. 쉘에서 실행하는 GET 수집 스크립트 |
| [`incident-first-30min.console`](incident-first-30min.console) | 10. 첫 30분 |

## 2026년 12월 20일 · 운영 03

[노드 기동과 메모리 한도](node-exit/README.ko.md)에서 9.6.0 Basic으로 최신 `node-triage.console`의 일곱 요청을 두 번 확인했다. 11월 Hosted 요약이나 12월 18일의 강제 종료 시험과 분리했다.

## 2026년 12월 20일 · 운영 02

[쓰기 전 활성 사본 수 비교](yellow-write/README.ko.md)는 로컬 9.6.0 Basic에서 두 차례 실행했다. 현재 `red-yellow.console`은 조회만 수행한다. 실행 전에 예시의 인덱스와 샤드 번호, 기본 샤드 여부를 실제 미할당 행에 맞춘다. 아래 11월 기록은 당시 명령 모음의 요약이며 현재 파일의 검증 결과로 사용할 수 없다.

## 2026년 12월 20일 · 운영 09와 10

[두 회차의 원본과 검산 방법](incident-evidence/README.ko.md)을 참고하세요. 수집기는 새 출력 디렉터리만 사용합니다. 콘솔 요청은 설정 확인을 두 번 포함해 12건입니다. 11월 Hosted 실행의 요청별 원본은 확인할 수 없어 이번 판정에 사용하지 않았습니다.

## 2026년 12월 20일 · 운영 06

[검색 제한과 매핑 비교](query-guard/README.ko.md)는 회차별로 격리 노드를 새로 만들고 종료합니다. `expensive-queries.console`은 같은 매핑과 데이터를 별도로 준비한 환경에서 사용하는 예시입니다. 실행기가 종료되면 시험 인덱스도 사라집니다. 기존 클러스터의 설정을 바꾸거나 실행 중인 작업을 취소하는 명령은 예제에서 뺐습니다.

## 2026년 12월 20일 · 운영 08

[주문 복원 실험](restore-gap/README.ko.md)은 SLM을 수동 실행한 두 회차의 원본을 남겼다. 현재 명령 모음은 조회용이며 아래 Hosted 요약에서 요청별 응답을 확인할 수 없어 새 실험과 분리했다.

## 2026년 12월 20일 · 운영 01

[요청 차단기와 검색 거부 비교](breaker-check/README.ko.md)에서 현재 daily-checks.console의 조회 12개를 새 노드 두 대에서 각각 확인했다. 아래 과거 Hosted 요약과 구분한다.

## 2026년 12월 20일 · 운영 05

[동시 요청과 설정 비교](search-burst/README.ko.md)에서 9.6.0 Basic으로 조회 여덟 건을 두 번씩 실행했다. 과거 Hosted 실행의 요청별 원본이 없어 별도로 기록한다. 현재 명령 모음은 조회 전용이다.

## 과거 실행 요약

2026년 11월 30일 Elastic Cloud Hosted 9.5.5 실험에 남아 있는 요약입니다(`.console` 84건, `offline-collect.sh`의 요청 37개). 공용 lab이라 클러스터 설정을 바꾸는 요청은 값 대신 `null`로 보내 설정 이름이 받아지는지만 확인했습니다. 존재하지 않는 설정 이름은 `null`이어도 400(`not recognized`)이 돌아오므로 이름 확인에는 충분합니다.

| 결과 | 요청 | 이유 |
| --- | --- | --- |
| 400 | `GET _cluster/allocation/explain`(body 없이) | 당시 요약에 기록된 사유는 미할당 shard 없음 |
| 403 | `GET _nodes/shutdown`(`offline-collect.sh`) | 당시 응답 요약만 남아 있어 거부 원인은 미확인 |
| 그 밖 | 모두 200 | 저장소 이름은 `found-snapshots`, 노드 제외는 존재하지 않는 이름으로 넣었다가 바로 지움 |

OS 명령(`dmesg`, `sysctl`, `journalctl` 등)은 lab에서 실행할 수 없어 확인하지 않았습니다.

2026-12-18에 02·06·08의 노드 중단, 재합류, 검색 설정 적용을 격리된 로컬 9.6.0에서 두 번씩 확인했습니다. [재현 절차](../repeat-96/)와 [응답](../repeat-96/local-restart.json)을 참고하세요.
