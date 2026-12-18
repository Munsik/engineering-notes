# 수집 컬렉션 labs

2026-12-18 추가 실측 · 05의 DLQ 재처리와 06의 시계열 집계를 [9.6.0 로컬 실험과 원본 결과](../ops-checks/)에서 확인할 수 있습니다.

[수집 컬렉션](https://munsik.github.io/engineering-notes/ingest/)의 설정 예시와 검증 도구입니다. 값은 예시이므로 환경에 맞춰 바꿉니다.

| 경로 | 내용 | 글 | 상태 |
| --- | --- | --- | --- |
| [후속 실험](../field-validation/) | Agent 직접 전송, Logstash, Kafka, 프리셋과 Fleet 배포 | 01, 07, 08 | 2026-12-18 Rancher Desktop, Stack 9.6.0과 수집기 9.5.x. 아래 기존 lab과 별도 구성 |
| [`_sender/`](_sender/) | 순번(`labels.seq`)과 시험 이름(`labels.run`)을 붙인 syslog를 TCP, UDP로 보내는 송신기, 순번을 뽑는 ingest pipeline | 03, 04, 05 | 송신기: Linux에서 UDP 송신 확인. pipeline: lab 9.5.5에서 simulate와 bulk로 확인(기존 `kv` 방식은 메시지 앞부분 때문에 실패해 `grok`으로 바꿈) |
| [`compose/`](compose/) | Agent 3대, Logstash 2대, 송신기를 Docker로 띄우는 lab과 캡처 시나리오 | 03, 04, 05, 06, 08 | 2026-11-26 실행(Elastic Cloud 9.5.5, Agent 9.5.4, Logstash 9.5.5). 결과는 각 글의 실측 표 |
| [`no-gap/`](no-gap/) | Logstash PQ, Beats 입력 pipeline, HAProxy TCP 부하 분산, Agent Logstash output 설정, Kafka 소비 Agent용 unwrap pipeline(`kafka-agent-unwrap.console`), Logstash Kafka input | 03 | Fleet Logstash 출력(hosts 2개, `loadbalance: true`)으로 한 대 정지 시험까지 확인(`compose/`). PQ, HAProxy, Logstash Kafka input은 문서 기준이며 실행하지 않음. `beats-in.conf`는 공식 Logstash output 예시에 맞춰 `enrich => none`, mTLS, `@metadata._id` 분기를 넣음(실행하지 않음). `kafka-agent-unwrap.console`은 로컬 Elasticsearch 9.5.5에서 bulk create로 `_id` 이전과 409 확인 |
| [`syslog-udp/`](syslog-udp/) | rsyslog relay, nginx UDP 부하 분산, sysctl, Custom UDP Logs 고급 설정, 커널 drop 확인 스크립트 | 04 | `check-drops.sh`: Linux에서 느린 수신기로 drop을 일으켜 `RcvbufErrors` 증가 확인. 나머지는 문서 기준이며 실행하지 않음 |
| [`reconciliation/`](reconciliation/) | 유실, 중복, 실패 문서를 세는 ES\|QL, fingerprint 설정 | 05 | query 4개 lab 9.5.5에서 실행 확인(순번 query, failure store query 수정). fingerprint 설정은 문서 기준 |
| [`flow-dashboard/`](flow-dashboard/) | 흐름 dashboard 패널 정의(ES\|QL), Dashboards API JSON | 06 | lab 9.5.5에서 dashboard 생성 확인. 패널별 상태는 폴더 README |
| [`failure-remediation/`](failure-remediation/) | failure store에 쌓인 mapping 실패와 pipeline 실패를 고쳐 원래 data stream으로 되돌리는 절차(`remediate.console`, `run.py`) | 02 | 로컬 Elasticsearch 9.5.5(trial)에서 실행. 결과는 `results/remediation.json` |

기존 lab은 Elastic Cloud Hosted 9.5.5와, Mac의 Rancher Desktop에 띄운 `compose/` 구성입니다. 위 표에서 "문서 기준"으로 적은 것은 실행하지 않은 설정입니다.
