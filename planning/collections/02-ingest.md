# 2. 데이터를 어떻게 안정적으로 들여올 것인가

2026-12-22 [08 재검토](../reviews/evidence-103/batch-rollout-review.md). 07의 용량과 05의 순번 대조를 바탕으로 실제 배포를 확대할지 결정한다. 정책을 받았지만 저장량을 모르면 어떻게 할까? 합계나 호스트 수가 같아도 누락이 있는가? 마감 구간과 카나리별 중복·누락, 대조군 정책, 재확인 담당자와 시각을 남기고 확대 또는 보류를 결정하면 이 경로를 마친다.

수집 경로가 끊겼다가 복구된 날을 잡고, 송신과 저장을 같은 구간에서 맞춘다. 04의 경로 기록에서 05의 ID 차이를 구한 뒤 06의 지연을 보고 재집계할 시각을 정한다. 누락·중복·지연·미확인과 담당자를 남긴 인계 기록이 종료 과제다. [05의 실험 한계와 반례](../reviews/evidence-103/batch-ingest-review.md)를 확인한다.

데이터가 제대로 들어오지 않으면 그 뒤의 모든 기능이 의미가 없습니다.
도입 프로젝트마다 빠지지 않는 질문은 세 가지입니다. 무엇으로 받을지, 수집기가 멈춰도 끊기지 않게 하려면 어떻게 할지, 원본을 빠짐없이 받았다는 것을 어떻게 증명할지입니다.
이 컬렉션은 수집기 선택에서 시작해 무중단 구성, UDP syslog, 건수 정합성, 흐름 대시보드, 하드웨어 산정, 대규모 Fleet 운영까지 실무 순서대로 다룹니다.

- 폴더: `src/content/docs/ingest/`
- labs: `labs/ingest/`
- 공통 기준: Elastic Agent(Fleet 관리와 standalone), Logstash, Elasticsearch, Kibana 9.x. self-managed와 Elastic Cloud Hosted 기준. Serverless와 다른 점은 글마다 따로 적는다
- 공통 데이터: 순번(`seq`)과 송신 시각을 넣은 synthetic 로그. 송신 측에서 보낸 건수를 정확히 알 수 있어야 유실과 중복을 셀 수 있다. `labs/_datagen/loggen.py`를 확장하거나 `labs/ingest/_sender/`에 송신기를 둔다

## 수집 06 개정 · 2026-12-22

04의 수신 경계와 05의 송신 ID 대조를 거친 당직자는 어느 데이터셋이 조용한지, 증설 전에 어느 기록을 더 볼지 결정한다. [P7의 그룹 키](../../labs/ingest/flow-dashboard/panels.esql)와 [배포 패널](../../labs/ingest/flow-dashboard/dashboard.json)을 확인한다. 같은 호스트의 다른 데이터셋이 정상 수신되면 호스트 단위 표에서 누락이 가려진다. 소스별 마지막 수신 시각과 미결 ID, 담당자와 재점검 시각을 남긴다. 07에서 필요한 용량은 이 표만으로 결정하지 않는다.

## 진행 메모 (2026-11-26)

- 8편 모두 `draft: true`로 작성. 근거는 공식 문서, elastic/integrations와 Kibana 소스, rsyslog, nginx 공식 문서.
- 처리량 실측은 하지 않기로 결정. 환경과 데이터마다 결과가 달라 공개 수치로서 의미가 약함. 02의 실험 A와 07의 Logstash 처리량 실험은 "직접 재는 절차"로 대체
- 장애 주입(03, 04) 실측 수치도 넣지 않음. 송신기와 대조 쿼리를 labs에 두고 직접 재는 절차를 적음
- Kibana 화면 캡처는 별도 작업자가 진행해 발행 전에 모두 반영함(캡처 목록 파일은 2026-11-27 삭제)
- 공개 전 남은 일: 캡처 반영, `labs/ingest/` 쿼리와 설정의 lab 실행 확인, 본문의 "확인 필요" 해소, draft 제거와 index FAQ 점검

## 글 목록과 순서

| 순서 | 파일 | 제목(가제) | 한 줄 요지 |
| --- | --- | --- | --- |
| 01 | `ingest/01-choose-collector.md` | 수집기는 무엇으로 고를 것인가 | Agent, Logstash, EDOT Collector, Beats, Kafka, syslog relay의 역할과 decision tree |
| 02 | `ingest/02-where-to-parse.md` | 파싱은 어디서 할 것인가 | ingest pipeline, Logstash, integration `@custom` pipeline, failure store |
| 03 | `ingest/03-no-gap-ingest.md` | 수집기가 멈춰도 로그가 끊기지 않게 하려면 | Logstash와 Agent는 clustering이 없다는 전제에서 무중단 구성 패턴과 실측 |
| 04 | `ingest/04-syslog-udp.md` | UDP syslog를 유실 없이 받으려면 | UDP의 한계, 버퍼, relay, 부하 분산, drop 계측 |
| 05 | `ingest/05-count-reconciliation.md` | 수집 누락이 없다는 것을 어떻게 확인하는가 | 송신 건수와 저장 건수 대조, 중복 제거, 실패 문서 추적 |
| 06 | `ingest/06-flow-dashboard.md` | 수집 흐름을 대시보드로 어떻게 보는가 | Agent, Logstash, Elasticsearch 지표로 만드는 흐름 대시보드와 Streams |
| 07 | `ingest/07-collector-sizing.md` | 수집 계층에 자원은 얼마나 필요한가 | Agent, Logstash, Fleet Server의 CPU, 메모리, 디스크 산정 |
| 08 | `ingest/08-fleet-at-scale.md` | 수백에서 수만 대 Agent를 어떻게 운영할 것인가 | 정책 설계, 단계적 변경과 업그레이드, 인증서 교체 |

01은 나머지 글의 지도 역할을 한다. 03, 04, 05는 같은 송신기와 같은 측정 방법(순번 기반 유실, 중복 계산)을 공유하므로 이어서 쓴다.
기존 계획의 2-1은 02로, 2-2는 08로 옮겼다.

## 공통 labs 환경

- `labs/ingest/compose/`: Elasticsearch 1노드, Kibana, Fleet Server, Logstash 2대, Elastic Agent 2대, HAProxy(TCP, UDP), rsyslog relay. 필요한 글에서만 일부를 켠다
- `labs/ingest/_sender/`: TCP, UDP, HTTP, 파일 쓰기로 순번 붙은 로그를 정해진 속도로 보내는 송신기. 보낸 건수와 순번 범위를 결과 파일로 남긴다
- `labs/ingest/_verify/`: Elasticsearch에서 순번을 집계해 유실 구간, 중복 건수를 계산하는 스크립트와 ES|QL
- 측정 원칙: 같은 하드웨어, 같은 송신 속도로 패턴만 바꾼다. 실측 환경의 vCPU, 메모리를 글마다 밝힌다
- 제약: 이 저장소의 지난 실측은 vCPU 1개 컨테이너에서 했다. 03, 04의 장애 주입은 이 규모로도 의미가 있지만, 07의 처리량 수치는 더 큰 환경에서 다시 재야 한다(확인 필요)

---

## 2-1. 수집기는 무엇으로 고를 것인가

2026-12-22 개정 검토. [01](../reviews/evidence-103/batch-retryitem-review.md)에서 파일 공개와 전송 재개 시점을 구별했다. 전송 경로를 정할 때 항목별 실패와 재전송 뒤 중복까지 확인한다.

2026-12-21 [수집 01 재심](../reviews/evidence-103/batch-collect-review.md). 송신 측이 원본을 지우기 전에 어디까지 확인해야 할까? 기존 수신기를 교체할 때 어느 사본을 재생할 수 있을까? [메모리와 디스크 큐](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison), [PQ의 한계](https://www.elastic.co/docs/reference/logstash/persistent-queues), [통합별 출력](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)을 대조했다. 버퍼 앞의 누락과 받은 뒤의 중복을 [동일 건수 비교](../../labs/editorial-103/record-sets/)로 구분한다. 수신 경로별 원본 보관과 재전송 주체를 남기고 상세 대조는 05에서 다룬다.

상태: `발행` (2026-11-26, lab 9.5.5 확인)
예정 파일: `ingest/01-choose-collector.md`

### 이 글이 답하는 질문

- Elastic Agent만으로 충분한 경우와 Logstash를 꼭 넣어야 하는 경우는 언제인가
- Fleet 관리 Agent와 standalone Agent, Beats는 어떻게 다른가
- Kafka 같은 message queue는 언제 넣는가
- 네트워크 장비 syslog, 클라우드 로그, API 수집, OpenTelemetry 데이터는 각각 무엇으로 받는가
- EDOT(Elastic Distribution of OpenTelemetry) Collector는 어디에 들어가는가

### 범위

다룸:

- 수집 구성 요소별 역할: Agent(integration), Logstash(변환, 다중 출력, persistent queue), Kafka(분리와 재처리), syslog relay(rsyslog, syslog-ng), EDOT Collector
- 공식 reference architecture 표(Agent to ES, Agent to Logstash, Agent to Kafka, Logstash for input, air-gapped)와 각각을 고르는 조건
- 데이터 원천별(서버 파일 로그, Windows 이벤트, 네트워크 장비 syslog, 클라우드 서비스, API, 애플리케이션 trace) 권장 경로 표
- decision tree(mermaid): 원천 → 변환 필요성 → 버퍼링, 재처리 필요성 → 출력 수 → 관리 방식
- Agent의 제약: 사용자가 disk queue를 설정할 수 없음(memory queue만), clustering 없음. Logstash의 제약: clustering 없음, persistent queue는 노드 로컬

다루지 않음:

- Kafka, rsyslog 자체의 운영 상세

### 목차 초안

1. 업무 문제: "Logstash를 꼭 써야 하나요"라는 질문이 매 프로젝트 나온다
2. 구성 요소별 역할과 할 수 없는 것
3. 데이터 원천별 권장 경로
4. decision tree
5. 자주 보는 잘못된 조합(예: 변환이 없는데 Logstash를 단일 노드로 끼워 넣어 단일 장애점을 만든 구성)
6. 판단 기준 요약

### 그림

- mermaid: decision tree, 원천별 경로 개념도
- 실측 없음. 03에서 07까지의 실측 결과를 링크로 연결

### 공식 출처

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)

### 확인할 사실

- [x] Agent는 memory queue만 사용자가 설정 가능, disk queue는 불가(Beats and Elastic Agent capabilities 표)
- [x] EDOT Collector의 Stack 9.x GA 상태와 log 수집 범위, Fleet 관리 여부
- [x] Elastic Agent의 OpenTelemetry 기반 실행 모드(hybrid, otel mode) 상태
- [x] Kibana의 Logstash 중앙 관리(Logstash central pipeline management) 라이선스 조건
- [x] 2026-12-21 전용 integration이 없을 때 쓰는 Filestream, HTTP Endpoint, CEL의 패키지 조건과 적용 예를 한영 본문에서 대조했다.

---

## 2-2. 파싱은 어디서 할 것인가

2026-12-21 [롤백 재심](../reviews/evidence-103/batch-parse-review.md). 통합 업그레이드 전에 정책 접근 권한과 패키지 롤백 구독을 따로 점검한다. Agent 실행 파일 복구와 구분한다.

2026-12-21 [개정 검토](../reviews/evidence-103/batch-parse-review.md). 수집 경로를 정한 뒤 기대 ID별로 필수 값까지 검색되는지 확인한다. 다음 글에서 경로 중단과 복구를 점검한다. 처리량 비교는 유보한다.

상태: `발행` (2026-11-26, lab 9.5.5 확인) (기존 2-1 계획을 옮김)
예정 파일: `ingest/02-where-to-parse.md`, `labs/ingest/where-to-parse/`

### 이 글이 답하는 질문

- Logstash가 꼭 필요한가. ingest pipeline만으로 충분한 경우는 언제인가
- integration이 제공하는 파싱이 우리 로그와 안 맞으면 어떻게 고치나. 업그레이드해도 수정이 남게 하려면
- 파싱이 실패한 문서는 어디로 가고, 어떻게 알아채나
- 날짜, 다중 행, 비정형 로그에서 자주 깨지는 지점은 어디인가

### 범위

다룸:

- Agent integration, ingest pipeline, Logstash의 역할 구분과 선택 기준
- 같은 grok 패턴을 ingest pipeline과 Logstash에서 돌렸을 때의 처리량 비교(직접 측정). grok 대신 dissect도 비교
- `@custom` pipeline으로 integration 파싱을 보완하는 방법
- `on_failure`, `ignore_missing`, failure store로 실패를 다루는 방법. Streams(9.2 GA)의 Processing, Data quality 탭
- 날짜 형식, 연도 없는 syslog timestamp, 다중 행 처리의 함정

다루지 않음:

- Kafka 등 메시지 큐 운영 상세

### labs 실험 설계

- 실험 A, 처리량: 같은 grok 패턴, 같은 하드웨어. 입력 → 파싱 → 버림 구성으로 저장 비용 제외. ingest pipeline은 실제 bulk로, Logstash는 `pipeline.workers`를 바꿔 가며
- 실험 B, 실패 처리: 잘못된 날짜와 누락 필드를 섞고 `on_failure` 유무, failure store 사용 시 결과 비교

### 공식 출처

- [Ingest pipelines](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Using Logstash with Elastic integrations](https://www.elastic.co/docs/reference/logstash/using-logstash-with-elastic-integrations)
- [Streams: Manage data quality](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)

### 확인할 사실

- [x] failure store의 버전별 상태(GA 여부)와 기본 동작
- [x] integration pipeline에서 `@custom` pipeline이 호출되는 위치와 이름 규칙
- [x] Logstash `filter-elastic_integration`의 요구 조건
- [x] 2026-12-21 기존 classic의 품질을 확인하는 Streams UI와 wired 신규 수집을 구분했다. [Get data into Streams](https://www.elastic.co/docs/solutions/observability/streams/get-data-in)에서 Stack 9.2+ 화면은 GA, Ingest new data with wired streams는 preview다.

---

## 2-3. 수집기가 멈춰도 로그가 끊기지 않게 하려면

2026-12-23 개정 범위. 출력 재시도 때 같은 ID면 충분한지, 롤오버 뒤 어디까지 셀지 묻는다. 수집 담당자는 [같은 사건의 쓰기 대상](../../labs/editorial-103/visibility-and-rollover/plan.ko.md)과 사본별 내용을 중지 판단에 추가하고 05에서 송신 목록과 대조한다. 입력별 포화 시 동작, 재시작 시간과 PQ 손상 시 복구 범위는 확인 필요.

2026-12-21 [개정 검토](../reviews/evidence-103/batch-delivery-review.md). 다음 노드를 멈추기 전에 송신 목록과 저장 순번을 대조해 누락과 초과 사본을 따로 남긴다. 2-4의 UDP 수신 경계와 2-5의 대사 절차로 이어진다. 출력 합계만으로 중복을 세지 않는다.

2026-12-22. 수집 담당자는 ACK가 앞서면 언제 다시 셀지, 순번이 다시 시작되면 어느 로그를 재생할지 결정한다. 고정한 송신 구간, 검색 반영 뒤의 누락과 중복, [실행별 ID 비교](../../labs/editorial-103/retries-and-revisions/README.ko.md)를 중지 승인 기록에 남긴다. 초기 실험안의 장애 조합은 실제로 확인한 범위와 구분한다.

상태: `발행` (2026-11-26, lab 9.5.5 확인) (신규)
예정 파일: `ingest/03-no-gap-ingest.md`, `labs/ingest/no-gap/`

### 이 글이 답하는 질문

- Logstash와 Elastic Agent는 clustering이 없다. 업그레이드나 장애로 한 대가 멈추는 동안 로그를 어떻게 계속 받나
- 송신 측(Agent, Beats)이 Logstash 여러 대로 나눠 보내면 한 대가 죽었을 때 무슨 일이 생기나. 유실인가, 중복인가
- TCP, HTTP로 밀어 넣는 원천(네트워크 장비, 애플리케이션)은 어떻게 이중화하나
- 수집기를 무중단으로 순차 업그레이드하는 절차는
- persistent queue만 켜면 되나. 디스크가 죽으면

### 해결하려는 업무 문제

- 수집기 업그레이드, 설정 반영, 재시작 때마다 몇 분씩 로그가 비는데 감사, 보안 관제 요구사항은 "무중단"이다
- "Logstash를 cluster로 묶어 달라"는 요구를 받지만 그런 기능은 없다. 구성으로 풀어야 한다

### 범위

다룸:

- 끊김의 세 가지 종류: 송신 측이 재전송할 수 있는 경우(Agent, Beats의 ack 기반 프로토콜, 파일 수집의 registry), 재전송할 수 없는 경우(TCP, UDP, HTTP push), 수집기 안에 쌓여 있던 이벤트를 잃는 경우(memory queue)
- 패턴 1, 송신 측 부하 분산: Agent Logstash output의 `hosts` 여러 개와 `loadbalance`. 한 대가 죽을 때의 재연결, 재전송, 중복
- 패턴 2, L4 부하 분산: TCP, HTTP 원천 앞의 HAProxy, keepalived. health check와 연결 drain
- 패턴 3, Kafka 분리: 수신 계층과 처리 계층을 나눠 처리 계층을 자유롭게 재시작
- 패턴 4, 파일 기반 원천: 수집기를 재시작해도 registry 위치부터 다시 읽음. 대신 로그 회전(rotation)과 보존 기간이 버퍼 역할
- Logstash persistent queue: 기본값(`queue.type: memory`, `queue.max_bytes` 1024mb, `queue.checkpoint.writes` 1024), at-least-once를 위한 `queue.checkpoint.writes: 1`의 비용, `queue.drain`, 디스크 이중화(RAID) 권고
- 순차 업그레이드 절차: Logstash N대, Agent(Fleet 업그레이드 시 재시작 구간), Fleet Server
- 중복을 받아들이고 제거하는 방법: fingerprint 기반 `_id`(05와 연결)

다루지 않음:

- Kafka cluster 자체의 이중화 상세

### 목차 초안

1. 업무 문제: "업그레이드할 때마다 3분씩 비어요"
2. 끊김은 어디서 생기나: 재전송 가능 원천, 불가 원천, 수집기 내부 queue
3. 패턴별 구성과 trade-off(표)
4. 구현: Agent output 설정, HAProxy 설정, Logstash PQ 설정, 순차 업그레이드 절차
5. 검증: 장애 주입 실측
6. 운영: 지표로 끊김 알아채기(06과 연결), 디스크 용량 산정(07과 연결)
7. 판단 기준 요약

### labs 실험 설계

- 환경: Logstash 2대(PQ 켬, 끔), Agent 1대(Logstash output, `loadbalance` 켬, 끔), HAProxy, Elasticsearch
- 송신: 순번 붙은 로그를 초당 1,000에서 5,000건(환경에 맞춰 조정)으로 10분간
- 장애 주입: 송신 중 Logstash 1대를 `SIGTERM`, `SIGKILL`, 네트워크 차단(iptables), 순차 업그레이드
- 측정: 송신 건수, 저장 건수, 유실 순번 구간, 중복 건수, 복구 시간, Agent와 Logstash의 events in, out
- 비교 조합:

| 조합 | 원천 | 수집기 |
| --- | --- | --- |
| A | 파일 → Agent | Logstash 1대, memory queue |
| B | 파일 → Agent | Logstash 2대, `loadbalance`, memory queue |
| C | 파일 → Agent | Logstash 2대, `loadbalance`, PQ |
| D | TCP push | Logstash 1대 |
| E | TCP push | HAProxy + Logstash 2대 |
| F | TCP push | Logstash 2대(수신) → Kafka → Logstash(처리) |

- 산출물: compose 파일, Logstash, HAProxy, Agent 설정, 장애 주입 스크립트, 결과 CSV

### 공식 출처

- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash): 최소 2노드 권장, Beats load balance, TCP와 UDP는 application-level ack 없음, HAProxy 권장, Kafka 패턴
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Elastic Agent Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), [Logstash output settings](https://www.elastic.co/docs/reference/fleet/ls-output-settings)
- [Reference architecture: Agent to Logstash PQ](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/lspq), [Agent to Kafka](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)

### 확인할 사실

- [x] Logstash PQ 기본값과 `queue.checkpoint.writes: 1` 권고(Persistent queues, Deploying and scaling)
- [x] TCP, UDP input은 application-level ack가 없음(Deploying and scaling)
- [x] Agent Logstash output: `loadbalance`를 끄면 여러 host 중 하나를 무작위로 고르고, 끊기면 다른 host를 고름
- [x] Agent가 Logstash 연결이 끊긴 동안 memory queue가 차면 입력별로 무엇이 멈추는가(파일은 읽기를 멈춤, 네트워크 input은 drop인가)
- [x] Agent 업그레이드 중 재시작 구간의 길이와 그동안 네트워크 input 상태
- [x] Logstash `queue.drain`과 정상 종료 순서, PQ 페이지 손상 시 동작
- [x] Logstash 9.x에서 Agent의 lumberjack(Beats) 프로토콜 ack 시점(PQ에 쓴 뒤인가, 출력 뒤인가)

---

## 2-4. UDP syslog를 유실 없이 받으려면

2026-12-23 [04편 대조](../reviews/evidence-103/batch-packet-review.md). 순번을 받은 뒤에는 원문 길이와 끝 표시도 비교한다. 메시지 단위 한도와 소켓 대기열을 별도로 기록한다.

2026-12-21 [개정 검토](../reviews/evidence-103/batch-packet-review.md). 전체 경로에서 누락을 셀 때는 송신 순번과 저장된 고유 순번을 대조한다. 소켓 드롭과 일치해도 두 번의 버퍼 조정 결과가 뒤집히면 일괄 확대를 보류한다. 재시작과 VIP 시험은 아래 초기 설계에 있던 과제다.

상태: `발행` (2026-11-26, lab 9.5.5 확인) (신규)
예정 파일: `ingest/04-syslog-udp.md`, `labs/ingest/syslog-udp/`

2026-12-22 개정. 수신기 건수와 송신 성공 순번을 대조해 누락률 보고를 보류할 조건을 정한다. 같은 수신 목록에서 송신 범위와 지연 도착을 달리한 [04편 검토](../reviews/evidence-103/batch-packet-review.md)를 추가했다.

### 이 글이 답하는 질문

- UDP syslog는 왜 유실이 생기고, 어디서 버려지나(송신 장비, 네트워크, 수신 OS 버퍼, 수집기)
- 유실이 생겼는지 어떻게 아나
- 수신 서버를 재시작하는 동안의 로그는 어떻게 하나
- UDP를 TCP나 RELP로 바꿀 수 없는 장비는 어떻게 하나

### 해결하려는 업무 문제

- 방화벽, 스위치, 보안 장비가 UDP 514로만 보내는데, 감사 요구는 "유실 없음"이다
- 피크 시간에만 건수가 줄어드는데 원인을 모른다

### 범위

다룸:

- UDP에서 유실이 생기는 지점과 각각의 계측 방법: `netstat -su`, `/proc/net/snmp`의 `RcvbufErrors`, `InErrors`, Agent UDP input 지표(`system_packet_drops`, `receive_queue_length`, `udp_read_buffer_length_gauge`)
- 수신 버퍼 조정: Agent UDP input `read_buffer`, `max_message_size`, OS `net.core.rmem_max`, `net.core.rmem_default`
- 수신 구조 패턴:
  - 장비에서 가까운 rsyslog, syslog-ng relay가 받아 disk-assisted queue에 두고 TCP, RELP로 전달
  - UDP 부하 분산(keepalived, LVS, HAProxy UDP 또는 네트워크 장비)과 VIP 전환
  - 장비가 두 곳으로 동시에 보내고 저장 단계에서 중복 제거
- 수신기 재시작 구간을 줄이는 방법: relay는 단순하게 두고 자주 바꾸지 않음, 변환은 뒤 계층에서
- syslog 형식: RFC 3164와 5424, 연도 없는 timestamp, timezone(02와 연결). Filebeat syslog input은 8.14부터 deprecated, syslog processor 사용

다루지 않음:

- 장비별 syslog 설정 방법

### 목차 초안

1. 업무 문제: "피크 때만 로그가 빈다"
2. UDP 유실이 생기는 네 지점과 계측
3. 버퍼 조정의 효과와 한계
4. 구조 패턴: relay, 부하 분산, 이중 송신(표와 mermaid)
5. 구현: rsyslog relay 설정, Agent UDP input 설정, sysctl
6. 검증: 송신 속도별 drop 실측
7. 판단 기준 요약

### labs 실험 설계

- 송신: 순번 붙은 syslog를 UDP로 초당 1만에서 10만 건(환경 한도까지 단계적으로)
- 실험 A, 버퍼: `read_buffer` 기본, 크게, OS `rmem_max` 조정 전후의 drop 비율과 커널 카운터
- 실험 B, 재시작: 수신 Agent를 재시작하는 동안 직접 수신과 rsyslog relay(disk-assisted queue, TCP 전달) 경유의 유실 비교
- 실험 C, 부하 분산: keepalived VIP 전환이나 HAProxy UDP 뒤 수신기 2대에서 한 대 중단 시 유실
- 측정: 송신 건수, 저장 건수, 유실 순번 구간, 커널 카운터, Agent 지표

### 공식 출처

- [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp): `read_buffer`, `max_message_size`, 지표 목록
- [Filebeat syslog input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog)(8.14 deprecated), [syslog processor](https://www.elastic.co/docs/reference/beats/filebeat/syslog)
- [Deploying and scaling Logstash: Centralized syslog servers](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- rsyslog 공식 문서(queue, omrelp, omfwd), Linux kernel 네트워크 sysctl 문서

### 확인할 사실

- [x] UDP input 지표 `system_packet_drops`, `receive_queue_length`는 Linux 전용
- [x] Filebeat syslog input deprecated 8.14.0
- [x] Custom UDP Logs 2.5.1의 `read_buffer_size`가 입력의 `read_buffer`에 전달되는지 확인
- [ ] System 통합의 syslog 입력에서 설정 위치 확인 필요
- [ ] 과거 모니터링 인덱스에서 UDP 지표별 저장 여부와 필드 형식 확인 필요
- [x] HAProxy의 UDP 지원 범위(버전, 에디션). 대안으로 nginx stream, LVS
- [x] rsyslog disk-assisted queue 설정과 정상 종료 시 저장 조건을 문서로 확인
- [ ] relay 재시작과 VIP 전환 뒤 순번 대조 필요

---

## 2-5. 수집 누락이 없다는 것을 어떻게 확인하는가

2026-12-21 [개정 검토](../reviews/evidence-103/batch-ledger-review.md). 마감 때 송신에 실패한 ID와 성공했지만 저장되지 않은 ID를 분리한다. 저장 건수가 같아도 성공 목록이 없으면 재처리 대상과 수집률을 확정할 수 없다. 06에서 재조회 시각을 정한다.

상태: `발행` (2026-11-26, lab 9.5.5 확인) (신규)
예정 파일: `ingest/05-count-reconciliation.md`, `labs/ingest/reconciliation/`

### 이 글이 답하는 질문

- 원천에서 보낸 건수와 Elasticsearch에 저장된 건수를 어떻게 맞춰 보나
- 시간대를 어떻게 잘라 비교해야 늦게 도착한 데이터 때문에 틀리지 않나
- 중복은 어떻게 세고 막나
- 파싱 실패, mapping 충돌로 저장되지 않은 문서는 어디서 세나
- 이 대조를 매일 자동으로 돌리고 어긋나면 알리려면

### 해결하려는 업무 문제

- 감사, 보안 관제 계약에 "수집률 99.9% 이상"이 들어가는데 근거를 낼 방법이 없다
- 원천 시스템 담당자가 "보냈다"고 하고, 수집 담당자는 "안 왔다"고 할 때 어느 구간에서 사라졌는지 가릴 방법이 없다

### 범위

다룸:

- 대조의 기준점 세 가지: 원천 자체 카운터(장비 통계, 파일 줄 수, 애플리케이션 순번), 수집기 카운터(Agent, Logstash events in, out, dropped, filtered), Elasticsearch 저장 건수
- 구간별 대조표: 원천 → 수집기 입력 → 수집기 출력 → Elasticsearch 수신(성공, 실패) → 저장. 어긋난 구간이 원인 위치
- 시간 기준: `@timestamp`(이벤트 시각)와 `event.ingested`(수신 시각). 늦게 도착하는 데이터를 감안한 대조 창
- 순번이나 원천 ID가 있을 때: ES|QL로 유실 구간 찾기
- 순번이 없을 때: 원천별, 호스트별, 시간대별 건수 비교와 허용 오차
- 중복: at-least-once 구성에서 생기는 중복, fingerprint로 `_id` 고정(Logstash fingerprint filter, ingest pipeline fingerprint processor)과 그 비용
- 저장되지 않은 문서: Logstash DLQ, failure store, `_ignored`로 표시된 degraded document, Data Set Quality 페이지(beta), Streams Data quality 탭
- 자동화: ES|QL 기반 alert rule이나 Workflows로 매일 대조, 결과를 별도 index에 기록

### 목차 초안

1. 업무 문제: "보냈다"와 "안 왔다"
2. 대조 구간과 각 구간의 카운터
3. 시간 기준과 대조 창
4. 유실 찾기: 순번 기반, 건수 기반
5. 중복 찾기와 막기
6. 저장되지 않은 문서 세기
7. 자동 대조와 알림
8. 검증: 03, 04 실험 결과를 이 방법으로 다시 계산
9. 판단 기준 요약

### labs 실험 설계

- 03, 04의 장애 주입 결과를 입력으로 써서, 이 글의 ES|QL과 대조 스크립트가 유실 구간과 중복 건수를 정확히 찾는지 확인
- fingerprint `_id` 적용 전후로 같은 장애를 주입해 중복 건수와 적재 비용 비교
- 잘못된 날짜, mapping 충돌 문서를 섞어 failure store, `_ignored` 집계가 맞는지 확인

### 공식 출처

- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring) (Stack, Serverless 모두 beta)
- [`_ignored` field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field)
- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent), [Logstash node stats API](https://www.elastic.co/docs/api/doc/logstash/operation/operation-nodestats)
- ES|QL, Kibana alerting rule 문서

### 확인할 사실

- [x] Data Set Quality는 Stack, Serverless 모두 beta. degraded document는 `_ignored`가 있는 문서
- [x] `event.ingested`가 integration pipeline에서 기본으로 채워지는지, 직접 넣어야 하는 경우
- [x] Agent 모니터링 지표 중 출력 성공, 실패, drop을 나타내는 필드 이름(`metrics-elastic_agent.*`)
- [x] Logstash 9.x DLQ가 Elasticsearch output에서 받는 오류 종류(400, 404 등)
- [x] failure store에 들어가는 오류 범위(ingest pipeline 오류, mapping 오류)와 Stack GA 버전
- [x] fingerprint `_id`를 data stream에서 쓸 때 제약(create만 허용, 중복 시 409 처리)

---

### 2026-12-22 요점 재심

수신 경로를 정한 뒤 같은 실행의 송신 성공 목록과 마감 시각의 순번별 건수를 대조한다. 누락을 복구해도 초과분이 남는 경우를 구분한다. 06의 대시보드에는 이 대조가 끝난 범위만 보고한다. [후속 검증](../reviews/evidence-103/batch-ledger-review.md)

## 2-6. 수집 흐름을 대시보드로 어떻게 보는가

2026-12-23 · 수집 05에서 빠진 송신 ID를 구분한 당직자는 등록 목록에서 무수신 표와 시각 이상 목록을 나눠 남긴다. 같은 소스의 미래 시각이 정상 기록을 가리는가? 조회 종료 시각을 바꿔도 표가 비는가? [시간 상한 시험](../../labs/editorial-103/clock-and-arrays/)은 색인된 단일 시각만 다룬다. 07의 증설 판단은 보류한다. [공식 출처와 확인 필요 항목](../reviews/evidence-103/batch-flow-review.md)

2026-12-21 재심. 수신 대비 ACK와 송신 대비 고유 저장을 분리한다. 마지막 수신 시각이 없는 소스까지 등록 목록과 대조하고 미확인 대상과 재점검 시각을 기록한다. [대조 기록](../reviews/evidence-103/batch-flow-review.md)

상태: `발행` (2026-11-26, lab 9.5.5 확인) (신규)
예정 파일: `ingest/06-flow-dashboard.md`, `labs/ingest/flow-dashboard/`

2026-12-22 개정. 입력과 처리량이 함께 줄면 증설할 것인가? 같은 두 지표에서 송신 기록만 바꿔 [먼저 조사할 구간](../reviews/evidence-103/batch-flow-review.md)을 정한다.

### 이 글이 답하는 질문

- 원천에서 Agent, Logstash, Elasticsearch까지 각 단계의 처리량과 지연, 적체를 한 화면에서 볼 수 있나
- Kibana 기본 제공 화면(Fleet, Stack Monitoring, Logstash pipeline viewer, Streams)으로 어디까지 되나
- 최신 dashboard 기능(ES|QL 차트, ES|QL control, Lens)으로 흐름 대시보드를 직접 만들려면
- 흐름이 멈추거나 줄었을 때 바로 알려면

### 범위

다룸:

- 기본 제공 화면과 상태: Fleet Agent 모니터링 대시보드, Logstash integration 대시보드와 pipeline viewer, Streams(Stack 9.2 GA)의 Data quality 탭
- Streams Map(데이터 흐름 지도)은 Serverless private preview, Stack unavailable이라는 점을 밝힘
- 흐름 지표 원천: Agent self-monitoring, Logstash flow metrics(`input_throughput`, `worker_utilization`, `queue_backpressure`, `worker_concurrency`), Elasticsearch indexing 통계, data stream별 건수
- 직접 만드는 흐름 대시보드: 단계별 처리량 비교 차트, 단계 사이 차이(유실, 적체) 지표, 원천별 마지막 수신 시각 표, 지연(`event.ingested` - `@timestamp`) 분포
- Lens에 흐름(sankey) 차트가 없어서 단계 비교를 막대와 표로 구성. 꼭 흐름 그림이 필요하면 Vega(유지 비용을 함께 설명)
- "로그가 끊겼다" 알림: 원천별 무수신 감지(ES|QL rule), 흐름 지표 급감

다루지 않음:

- 대시보드 디자인 일반론

### 목차 초안

1. 업무 문제: "어디서 막혔는지 모르겠다"
2. 단계별로 무엇을 재는가
3. 기본 제공 화면으로 되는 것과 안 되는 것
4. 직접 만드는 흐름 대시보드(실제 화면 캡처)
5. 알림 연결
6. 판단 기준 요약

### 그림과 산출물

- Kibana 실제 화면 캡처: Fleet Agent 모니터링, Logstash pipeline viewer, Streams Data quality 탭, 직접 만든 흐름 대시보드
- `labs/ingest/flow-dashboard/`: 대시보드 saved object(ndjson), ES|QL query 모음, alert rule 정의

### 공식 출처

- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Monitoring Logstash](https://www.elastic.co/docs/reference/logstash/monitoring-logstash), Logstash node stats API의 flow metrics
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams) (Stack 9.1 preview, 9.2 GA)
- [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map) (Serverless preview, Stack unavailable)
- Kibana dashboards, ES|QL visualization 문서

### 확인할 사실

- [x] Streams의 Stack GA는 9.2부터다. Data Set Quality는 별도 베타 기능이다.
- [x] Streams Map은 Serverless preview로 표기되며 수집 전 처리는 private preview다.
- [x] Logstash 패키지에서 Metrics (Elastic Agent)와 Metrics (Stack Monitoring)의 UI가 다르다.
- [x] 배포용 P7의 하한만 적용한 경우와 종료 시각을 포함한 예제의 차이를 대조했다.
- [ ] 확인 필요. Streams 최초 미리 보기 시점, Map의 Stack 제공 여부와 sources·destinations별 단계, Lens의 Sankey 지원 범위, pipeline viewer와 설치된 패키지별 flow 필드, ES|QL control·차트 최초 GA, 실제 대시보드 필터의 영향은 별도 확인한다.

---


## 2-7. 수집 계층에 자원은 얼마나 필요한가

상태: `발행` (2026-11-26, lab 9.5.5 확인) (신규)
예정 파일: `ingest/07-collector-sizing.md`, `labs/ingest/collector-sizing/`

### 이 글이 답하는 질문

- 호스트마다 설치하는 Agent는 CPU, 메모리를 얼마나 쓰나
- Logstash는 초당 몇 건에 몇 core, heap 몇 GB가 필요하나
- persistent queue 디스크는 얼마나 잡나
- Fleet Server는 Agent 수에 따라 얼마나 필요한가
- syslog relay, Kafka를 넣으면 무엇을 더 잡아야 하나

### 범위

다룸:

- Agent: 공식 문서의 측정값(m7i.large, throughput preset에서 CPU 약 67%, RSS 약 280MB, scale preset에서 CPU 약 20%, RSS 약 220MB), 디스크(Linux 9.0 기준 1.5GB, 업그레이드 중 두 배). integration 수에 따른 증가
- Agent output performance preset(`balanced` 기본, `throughput`, `scale`, `latency`)의 의미와 고르는 기준
- Logstash: heap 4GB에서 8GB 권장, Xms와 Xmx 동일, 물리 메모리의 50%에서 75% 이내, `pipeline.workers` 기본(core 수), `pipeline.batch.size`, inflight count, `worker_utilization` 기반 조정
- Logstash PQ 디스크: 버틸 장애 시간 x 초당 수신량 x 이벤트 크기에 여유를 더하는 계산(공식 문서 예시: 1,000 EPS, 1KB, 12시간)
- Fleet Server: 공식 scalability 표(ECH에서 2,000대는 2 GiB와 8 vCPU, 100,000대는 32 GiB와 24 vCPU)와 Elasticsearch hot tier 권장
- 실측: 같은 파싱 파이프라인에서 core당 처리량, worker 수와 batch 크기에 따른 변화, PQ 켬과 끔의 처리량 차이, `queue.checkpoint.writes: 1`의 비용
- 산정 표와 예시: 하루 1TB, 5TB 로그에서 Logstash 대수(N+1 포함)

다루지 않음:

- Elasticsearch 클러스터 sizing(설계 컬렉션과 별도 sizing 자료로 연결)

### labs 실험 설계

2026년 12월 20일 재검토. 아래는 최초 계획이다. 실제로 확인한 범위는 [두 번의 프리셋과 큐 비교](../../labs/field-validation/)다. 코어별 한계와 체크포인트 쓰기 비용은 미측정이다. [공식 프리셋 표](https://www.elastic.co/docs/reference/fleet/es-output-settings#es-output-settings-performance-tuning-settings)와 로컬 조건을 구분했다.

- Logstash 1대, 고정 파이프라인(dissect, date, mutate), 입력은 generator나 송신기, 출력은 Elasticsearch와 null 두 가지
- 변수: `pipeline.workers`(1, 2, 4, core 수), `pipeline.batch.size`(125, 500, 1,000), queue(memory, PQ, PQ + `checkpoint.writes: 1`)
- 측정: 초당 이벤트, CPU 사용률, heap 사용량, PQ 디스크 쓰기량
- 환경 제약: core당 수치를 얻으려면 최소 4 vCPU 환경이 필요. 이 저장소의 1 vCPU 환경에서는 상대 비교만(확인 필요)

### 공식 출처

- [Elastic Agent resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output performance tuning](https://www.elastic.co/docs/reference/fleet/elasticsearch-output#output-elasticsearch-performance-tuning-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings), [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues: sizing](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)

### 확인할 사실

- [x] Agent 리소스 측정값과 디스크 표(install-elastic-agents의 Resource requirements)
- [x] Logstash heap 4GB에서 8GB, 50%에서 75% 이내 권장
- [x] Fleet Server scalability 표의 값. 내부 sizing 기준(2,000대 4GB, 4 vCPU 등)과 다르므로 공식 표를 기준으로 쓰고 차이를 설명
- [x] performance preset별 실제 설정값 표(`bulk_max_size`, `worker`, `queue.mem.events` 등)
- [x] [배치 크기 표본 설정](https://www.elastic.co/docs/reference/logstash/logstash-settings-file)의 기술 미리 보기 상태와 기본값 `minimal` 확인. 이번 실험은 외부 CPU 카운터와 전량 검색 시각을 사용했다. 이 옵션의 성능 영향은 측정하지 않았다.

---

## 2-8. 수백에서 수만 대 Agent를 어떻게 운영할 것인가

상태: `발행` (2026-11-26, lab 9.5.5 확인) (기존 2-2 계획을 옮김)
예정 파일: `ingest/08-fleet-at-scale.md`, `labs/ingest/fleet-at-scale/`

### 이 글이 답하는 질문

- 정책을 바꿨더니 agent가 offline이 됐다. 변경을 어떻게 단계적으로 적용하나
- Fleet Server 인증서나 CA를 교체할 때 agent가 끊기지 않게 하려면
- OS, 역할, 네트워크 환경이 다른 호스트를 정책 하나로 묶어도 되나
- agent 업그레이드는 몇 대씩, 어떤 순서로 하나
- 네트워크가 끊긴 동안의 로그는 얼마나 보존되나

### 범위

다룸:

- 정책 설계: 이기종 호스트 분리 기준, 공통 설정과 개별 설정 나누기
- 변경 적용 순서: 테스트 정책 → 소수 canary → 단계적 확대
- 인증서와 CA 교체 절차와 공식 문서의 제약
- agent 업그레이드: 배치 단위, rollout 기간 설정, 실패 시 되돌리기
- Fleet Server 가용성 구성(03의 무중단 구성과 연결)
- output queue와 offline 시 데이터 보존 범위(Agent는 memory queue만 설정 가능하다는 점과 파일 원천의 registry)

### labs 실험 설계

- 환경: Elasticsearch, Kibana, Fleet Server, agent 3에서 5대 docker compose
- 실험: 공식 절차대로 CA 교체, 절차를 빠뜨렸을 때 agent 상태 변화. 업그레이드를 배치와 rollout 기간으로 나눠 수행. Elasticsearch 연결을 끊었다가 복구하고 그동안 생성한 이벤트의 도착 여부 확인

### 공식 출처

- [Rotate SSL/TLS CA certificates](https://www.elastic.co/docs/reference/fleet/certificates-rotation)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
- [Fleet Server known issues](https://www.elastic.co/docs/release-notes/fleet-server/known-issues)

### 확인할 사실

- [x] CA 교체 시 agent 재시작이 필요한 조건
- [x] 업그레이드 API의 rollout 기간, 배치 관련 옵션
- [x] Fleet Server 확장과 이중화에 대한 공식 권장
- [x] agent 상태(healthy, unhealthy, offline) 판정 기준

### 2026-12-22 재검토 · 수집 08

07에서 확보한 처리 여유가 정책 반영이나 수집 완료를 보장하지는 않는다. 배포 책임자는 작은 그룹의 정책 ID와 목표 revision, 대조군의 변경 여부, 같은 마감 구간의 송신·저장 순번을 남긴다. 공유 설정이 함께 바뀌거나 순번이 어긋나면 다음 그룹을 보류한다. 구간을 다시 대조하고 문제가 해소되면 확대한다. 송신 근거 자체가 없으면 05·06으로 돌아간다.

[정책과 이미지 교체](../../labs/field-validation/)는 위의 계획과 달리 Agent 두 대에서 측정했다. [별도 합성 조회](../../labs/editorial-103/receipt-windows/)는 대상별 수신 차이만 확인했다. 실제 CA 교체와 단절, Fleet 명령에 의한 롤백, 대규모 소요 시간은 미확인이다. [대조 근거](../reviews/evidence-103/batch-fleet-review.md)

### 08 개정 검토 · 2026-12-22

배포 담당자가 예정된 송신자와 파일별 순번을 대조하고 다음 그룹 배포 여부를 남긴다. A와 B가 각각 1번을 보낼 때는 순번 두 개만으로 B의 누락을 찾을 수 없다. [근거](../reviews/evidence-103/batch-fleetcheck-review.md)

### 수집 02 개정 검토 · 2026-12-22

당직 수집 엔지니어가 01의 전송 경로를 고른 뒤 실패한 문서를 다시 넣을지 정한다. 요청 실패와 개별 문서 실패는 같은가? 실패 저장소에 60건이 남았다면 다시 넣을까? 05의 ID별 건수 대조보다 앞서 문서별 응답과 필수 필드 복구를 기록한다. 같은 상태 코드라도 실패 단계가 다르면 조치가 달라진다. 보관 응답으로 과거 화면의 모든 수치와 실제 통지, 처리 성능을 예측하지 않는다.

### 수집 05 개정 검토 · 2026-12-23

04에서 송신 성공 범위를 확보한 당직자는 순번 없는 문서가 있으면 원문과 추출 결과를 먼저 대조한다. 2번을 확인하지 못한 상태에서 재전송해도 되는가? 마감 후 무엇을 보고 수집률을 확정할까? 06의 지연 기록과 대조해 미확인 ID, 담당자와 다음 확인 시각을 남긴다. [근거](../reviews/evidence-103/batch-ledger-review.md)

### 2-1 개정 검토 · 2026-12-23

[경로별 재전송 판단](../reviews/evidence-103/batch-retryitem-review.md). 송신 기록을 지워도 될지 결정하는 운영자를 위해 수집 03의 롤오버와 구분해 일반 인덱스와 라우팅을 고정했다. ID가 있으면 원본도 같을까? 같은 409 중 어느 건이 다른가? 항목 응답과 저장 값, 정정할 원본을 함께 남겨 05의 누락 확인에 쓴다.

- [x] 사용자 설정 가능 큐, 9.2 자체 모니터링과 Collector 전용 모드의 Fleet 등록 제한, 패키지별 최소 버전, integration별 출력과 Kibana의 중앙 관리 구독을 구분했다. 기존 목록의 Logstash 중앙 관리 주체를 Kibana로 정정한다.
- [ ] 확인 필요. Collector 자체 GA 표시는 모든 로그 입력의 GA를 뜻하지 않는다. 과거 hybrid 명칭별 최초 도입판, 개별 배포의 패키지 지원, 강제 종료 뒤 재시도와 보관 기한은 별도 확인한다.

### 2-8 재등록 뒤 배포 확대 · 2026-12-23

07의 용량 판단에 이어 배포 담당자가 새 등록으로 수집이 넘어갔는지 판단한다. 같은 호스트가 두 번 보일 때 누가 새 파일을 읽었는가? 순번이 맞아도 다음 그룹으로 넘어갈 수 없는 경우는 무엇인가? 05의 누락 대조에 실행 구간과 수집자 확인을 더해 기존 08을 개정했다. 수집자가 바뀌면 버전별 총량만으로는 판단할 수 없다. 이전 ID와 ID 누락을 구분하고 새 구간에서 매핑, 목표 정책과 대조군, 순번 대조 결과를 남긴다. 전환이 확인되지 않으면 보류하고 입력과 등록을 재확인한다. 대규모 배포 시간은 추정하지 않는다. [사실 목록과 근거](../reviews/evidence-103/batch-fleetcheck-review.md)

### 2026-12-24 개정 범위

03의 중단 판단은 송신 원장과 사본 수, 05의 대조는 원장 범위 밖의 순번까지 남긴다. 06에서는 송신량과 수신량을 먼저 대조하고 ACK 대상까지 경로에 표시한다. [대조 근거](../reviews/evidence-103/batch64-review.md)

### 2026-12-24 후속 점검

04에서 수신 프로세스가 쓰는 주소 계열과 소켓을 먼저 확인한다. 05로 넘길 기록은 같은 시간대의 송신 성공 순번과 소켓별 증가량이다. [근거와 반례](../reviews/evidence-103/batch69-review.md)

### 2026-12-24 후속 점검

05에서 같은 실행의 송신 성공 순번과 대조하기 전에 문서마다 순번이 하나인지 확인한다. 누락 후보와 지연 도착을 나눠 06에서 관찰할 항목을 남긴다. [근거와 반례](../reviews/evidence-103/batch71-review.md)

### 수집 02 · 2026-12-24 개정 기록

01에서 수집 경로를 고른 운영자가 파싱 실패 후 분류를 계속할지 결정한다. 원문만으로도 분류할 수 있는가? 후속 표시가 있다면 이름까지 복원됐는가? 03의 전달 확인이나 05의 건수 대조에 앞서 02에 [처리 위치](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/error-handling)별 반례를 추가했다. 실패한 ID의 오류 표시, 후속 처리, 필수 필드 유무를 따로 남긴다. [모의 결과](../reviews/evidence-103/batch83-review.md)로 적재 여부는 결정할 수 없다.

[04 계측 예시 개정](../reviews/evidence-103/batch85-review.md) · 누락을 소켓에 귀속하기 전에 매핑과 표본 시각을 확인한다. 수신기별로 송신 순번과 소켓 증가량, 쿼리 구간을 나란히 남겨 05에서 저장 ID와 대조한다.

### 2026-12-24 · 05 후속 검토

04의 수신량을 확인한 뒤 05에서는 송신 성공 순번마다 저장 건수를 대조한다. 원문 배열과 매핑에 따라 값 수가 달라질 수 있어 마감 전에 순번 추출을 검증한다. 성공 목록이 없으면 복구 대상 확정을 미룬다. [보관과 재시도, 대조 결과](../reviews/evidence-103/batch87-review.md)

### 2026-12-24 · 06 후속 검토

05의 송신 성공 목록에 지점을 붙여 06에서 같은 호스트의 수신 시각이 섞이는지 확인한다. 등록했지만 수신을 확인하지 못한 지점은 별도로 남긴다. 07의 증설 판단 전에 출력 대기와 입력 감소를 구별한다. [지점별 수신 경계](../reviews/evidence-103/batch88-review.md)

### 2026-12-25 · 03 수집기 중단 결정

02에서 정한 처리 위치를 옮길 때 정책과 통합별 출력 자격을 확인한다. 송신 실행과 순번별로 누락·초과를 남긴 뒤 다음 중단을 결정한다. 04에서 UDP 수신 경계를, 05에서 저장 내역을 좁힌다. [실행이 바뀐 반례](../reviews/evidence-103/batch90-review.md)

### 수집 01 · 2026-12-25 개정

파일 끝까지 읽었으면 삭제해도 될까? 뒤쪽 큐가 원본을 대신할 수 있을까? 수집기 교체 담당자는 사본 위치와 만료 시각, 재전송 담당자를 기록한다. 오류 표시가 없어도 파이프라인이 보관 대상 한 건을 버린 [비교](../reviews/evidence-103/batch95-review.md)를 확인하고 02에서 처리 위치를 정한다.

### 2026-12-25 · 08 정책 전달 뒤의 수집자

07에서 용량을 정한 운영자가 05의 송신 목록을 이용해 카나리별로 다음 그룹을 배포할지 정한다. 정책을 받았다는 기록만으로 확대할 수 있을까? 두 등록의 태그가 같으면 어떤 기록이 더 필요할까? 정책 재할당과 버전별 적용 조건, 순번과 등록의 조합을 [1385·445·1766·1767 및 구독표](../reviews/evidence-103/batch96-review.md)에서 대조했다. 실제 수집자나 전환 후 구간이 미확인이면 재확인 담당자와 시각을 남긴다.

### 2026-12-25 · 06의 증설 재검토

수집 당직자는 송신량이 유지됐는지, ACK와 문서 수가 맞아도 누락된 ID가 있는지 묻는다. 04의 수신 경계와 05의 송신 구간을 가져와 06에서 수신 시각 누락과 중복 ID를 확인한다. 담당자가 미확인 ID와 다음 대조 시각을 기록하고 입력 포화가 반복되는지 확인한 뒤 07의 용량 산정으로 넘어간다. [검산과 반례](../reviews/evidence-103/batch101-review.md)

### 2026-12-25 · 수집 04 개정

03의 송신 확인 범위에서 출발한다. 수신 지표가 0이면 누락이 없는가? 끝이 잘린 메시지도 버퍼를 키우면 되는가? 당직자는 실행별 송신 대장과 원문 길이, 소켓 드롭의 같은 구간 증감을 남긴다. 메시지 한도와 큐 정체를 분리한 뒤 수신 버퍼 변경을 결정하고 05에서 저장 ID를 대조한다. [순번 재사용과 지연 도착](../reviews/evidence-103/batch102-review.md)

### 2026-12-25 · 수집 01 개정

파일을 닫으면 수집이 끝나는가? 기존 수집기를 교체하면 누가 다시 보낼 수 있는가? 운영자는 복구 가능한 사본과 만료 시각, 송신 ID를 먼저 기록한다. 이후 02에서 파싱 위치를 정하고 05에서 저장 결과를 대조한다. [파일 크기가 같아도 달랐던 첫 출력](../reviews/evidence-103/batch103-review.md)
