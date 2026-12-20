---
title: "로그 수집 설계에서 Elastic Agent·Logstash·Kafka 선택 기준"
description: "소스가 전송을 다시 시도할 수 있는지, 중간 변환과 버퍼가 필요한지 확인합니다. 이 조건에 따라 Agent 직접 전송과 Logstash, Kafka를 거치는 구성을 비교합니다."
related:
  - ingest/02-where-to-parse
  - ingest/03-no-gap-ingest
  - ingest/07-collector-sizing
sidebar:
  label: 01. 수집기 선택
  order: 1
---

전송 대상이 한 시간 멈춘다고 가정합니다. 원본 파일을 다시 읽을 수 있는 서버와 한 번만 전송하는 네트워크 장비에 같은 수집 경로를 써도 될까요? Logstash나 메시지 큐를 추가할 위치는 어느 단계부터 재전송할 수 있는지에 따라 달라집니다.

:::note[기준]
- Elastic Agent, Fleet, Logstash 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- Agent에 내장된 OpenTelemetry Collector는 Stack 9.5부터 Agent의 일부로 GA입니다. 그 전에는 EDOT Collector라는 별도 제품이었습니다([Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)).
- 직접 전송과 중간 큐를 비교한 로컬 실험을 아래에 실었습니다. 장애 유형별 검증은 03부터 07까지 이어집니다.

[수집 경로 비교 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)
:::

[핵심 판단](#key-takeaway)

## 구성 요소별로 하는 일과 하지 못하는 일

| 구성 요소 | 하는 일 | 하지 못하는 일 |
| --- | --- | --- |
| Elastic Agent(Fleet 관리) | 호스트 로그, 메트릭, 보안 이벤트 수집. integration이 파싱, mapping, dashboard를 함께 설치. Fleet에서 정책으로 중앙 관리 | 사용자가 disk queue를 설정할 수 없음(memory queue만). Agent끼리 묶이는 clustering 없음 |
| Elastic Agent(standalone) | Fleet 없이 YAML로 같은 수집. 폐쇄망이나 Kubernetes에서 흔히 씀 | 중앙 관리, 원격 업그레이드가 없음. 나머지 제약은 위와 같음 |
| Logstash | 복잡한 변환, 여러 출력으로 나누기, 외부 조회로 enrich, persistent queue(PQ)로 디스크 버퍼링 | clustering 없음. PQ는 그 노드의 디스크에만 있음. 다른 노드가 이어받지 못함 |
| Kafka | 수신과 처리를 분리. 보존 기간 안에서 다시 읽기(replay). consumer group으로 처리 노드를 자유롭게 늘리고 줄임 | 그 자체가 운영해야 하는 클러스터. 파싱은 하지 않음 |
| syslog relay(rsyslog, syslog-ng) | 네트워크 장비 가까이에서 UDP를 받아 disk-assisted queue에 두고 TCP로 넘김 | 파싱, mapping은 뒤 계층의 일. UDP 구간 자체의 유실은 막지 못함 |
| Agent 내장 OpenTelemetry Collector | OTLP 수신, OpenTelemetry receiver로 수집. Fleet 정책에 OpenTelemetry input package를 ECS integration과 함께 넣을 수 있음 | input package는 9.2 이후 Agent, 기본 모드에서만. otel 모드로 띄운 standalone Agent는 Fleet에 등록할 수 없음 |

표의 제약은 공식 문서로 확인했습니다.

- Agent는 Fleet 관리든 standalone이든 memory queue만 사용자가 설정할 수 있고, disk queue는 설정할 수 없습니다([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)).
- Logstash는 같은 pipeline을 여러 노드에서 돌려 수평 확장하고, 고가용성을 위해 최소 2노드를 권합니다. TCP, UDP 입력은 애플리케이션 수준의 ack가 없어서 연결 문제가 생기면 데이터를 잃을 수 있다고 설명합니다([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- PQ는 노드 디스크에 쌓이므로, 공식 문서는 디스크 이중화(온프레미스는 RAID)를 함께 권합니다(같은 문서).
- Agent는 9.2부터 OpenTelemetry Collector를 내장 runtime으로 씁니다. 기존 integration은 단계적으로 Beat receiver로 바뀌며 같은 ECS 데이터를 냅니다. 9.2는 Agent self-monitoring, 9.3은 일부 metrics input, 9.4부터 모든 metrics input이 기본으로 Beat receiver를 쓰고, 로그 input(filestream 등)의 전환 시점은 문서에 아직 없습니다. OpenTelemetry receiver로 받은 데이터는 ingest pipeline을 거치지 않고 OpenTelemetry 전용 data stream에 저장됩니다([Elastic Agent as an OpenTelemetry Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)).
- Fleet에서 OpenTelemetry receiver를 관리하려면 OpenTelemetry input package를 씁니다. Stack 9.2부터 preview이고, 9.2 이후 Agent가 기본 모드로 돌 때만 동작합니다. otel 모드로 띄운 Agent에는 쓸 수 없습니다([Collect OpenTelemetry data with Elastic Agent integrations](https://www.elastic.co/docs/reference/fleet/otel-integrations)). otel 모드의 standalone Agent와 upstream Collector는 Fleet 중앙 관리가 아직 계획 단계입니다(같은 [비교 표](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison)).

## 공식 reference architecture

Elastic이 공개한 수집 구성은 아래와 같습니다([Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)).

| 구성 | 고르는 조건 |
| --- | --- |
| Agent → Elasticsearch | 기본. integration이 있고 변환이 ingest pipeline으로 충분할 때 |
| Agent → Logstash → Elasticsearch | Logstash에서만 되는 변환, 여러 출력, PQ 버퍼가 필요할 때 |
| Agent → Logstash(PQ) → Elasticsearch | Elasticsearch가 잠시 멈춰도 소스 쪽에 압력을 주지 않고 버텨야 할 때 |
| Agent → Kafka → Agent → Elasticsearch | 이미 Kafka가 있거나, 수신과 처리를 분리하고 다시 읽기가 필요할 때. 앞뒤 모두 Fleet으로 관리하고, ingest pipeline으로 안 되는 변환이 있을 때만 소비 쪽을 Logstash로([03](../03-no-gap-ingest/#패턴-3-kafka로-수신과-처리를-나누기)) |
| Logstash가 직접 수신 → Elasticsearch | Agent integration이 없는 소스, 특수 프로토콜 |
| 폐쇄망 구성 | 인터넷 없이 package registry, artifact를 내부에서 제공해야 할 때 |

## 데이터 소스별 권장 경로

아래 표는 위 사실을 바탕으로 한 제 기준입니다.

| 소스 | 1순위 | 이렇게 바꾸는 조건 |
| --- | --- | --- |
| 서버 파일 로그(Linux, Windows) | 호스트마다 Agent, integration | 변환이 무겁거나 출력이 여러 곳이면 Agent → Logstash 2대 이상 |
| Windows 이벤트 로그 | 호스트마다 Agent | 수집 대상이 수천 대면 08의 정책 분리 기준을 먼저 적용 |
| 네트워크 장비, 보안 장비 syslog | 장비 가까이 syslog relay 또는 수신 전용 Agent 2대 이상, TCP 우선 | UDP만 되는 장비는 04의 계측과 relay 구성 |
| 클라우드 서비스 로그(S3, Pub/Sub, Event Hub) | Agent integration이 큐나 버킷에서 당겨 옴 | 처리량이 크면 수집 Agent를 늘리되 같은 큐를 나눠 읽는지 확인 |
| API 폴링(SaaS 감사 로그 등) | Agent의 해당 integration 또는 CEL input | 같은 API를 여러 Agent가 동시에 폴링하지 않도록 전용 정책으로 분리 |
| 애플리케이션 trace, OpenTelemetry 계측 | Agent 내장 OpenTelemetry Collector | 이미 upstream OpenTelemetry Collector가 있으면 Agent를 gateway로 |
| 이미 운영 중인 Kafka 토픽 | Agent Kafka Log Consumer integration | 같은 group_id로 Agent 여러 대. ingest pipeline으로 안 되는 변환이 필요할 때만 Logstash Kafka input |

폴링형 소스는 Agent 여러 대에 같은 정책을 걸면 같은 데이터를 여러 번 가져옵니다. Agent끼리는 서로를 모르기 때문입니다. 폴링 정책은 전용 Agent 정책으로 분리하고, 그 정책에 들어가는 Agent 수를 제한합니다.

## Decision tree

```mermaid
flowchart TD
    A["소스는 무엇인가?"] --> B{"Agent integration이<br/>있나?"}
    B -- 없음 --> L1["Logstash 입력 또는<br/>Agent 범용 input(CEL, HTTP, custom logs)"]
    B -- 있음 --> C{"Logstash에서만 되는 변환이나<br/>여러 출력이 필요한가?"}
    C -- 예 --> L2["Agent → Logstash 2대 이상<br/>(03 참고)"]
    C -- 아니오 --> D{"소스가 재전송할 수 있나?<br/>(파일, 큐, 폴링)"}
    D -- 예 --> E["Agent → Elasticsearch"]
    D -- "아니오<br/>(TCP, UDP, HTTP push)" --> F{"수집 계층이 멈추는 동안<br/>버퍼가 필요한가?"}
    F -- 예 --> G["앞단에 relay나 Kafka,<br/>또는 Logstash PQ 2대 이상"]
    F -- 아니오 --> H["수신 Agent 2대 이상 +<br/>L4 부하 분산"]
    E --> I{"Kafka가 이미 있거나<br/>다시 읽기가 필요한가?"}
    I -- 예 --> K["Agent → Kafka → 처리 계층"]
    I -- 아니오 --> E2["그대로 둔다"]
```

이 tree에서 가장 중요한 분기는 "소스가 재전송할 수 있는가"입니다. 파일, 클라우드 큐, API처럼 소스가 데이터를 보관하고 있으면 수집기가 잠시 멈춰도 다시 읽으면 됩니다. TCP, UDP, HTTP로 밀어 넣는 소스는 수집기가 멈춘 동안의 데이터를 다시 받을 방법이 없어서, 앞단에 버퍼를 두거나 수신기를 이중화해야 합니다. 자세한 구성은 [03](../03-no-gap-ingest/)과 [04](../04-syslog-udp/)에서 다룹니다.

## 자주 보는 잘못된 조합

- **변환이 없는 Logstash 단일 노드.** 변환이 없으면 Logstash가 할 일이 없고, 단일 노드라 장애점만 하나 늘어납니다. Agent → Elasticsearch로 바꾸거나 2대 이상으로 늘립니다.
- **PQ를 켰으니 무중단이라는 생각.** PQ에 쌓인 데이터는 그 노드가 다시 살아나야 처리됩니다. 노드가 멈춘 동안 새로 들어오는 데이터는 다른 노드가 받아야 합니다.
- **폴링 정책을 여러 Agent에 복제.** 같은 데이터가 여러 번 들어옵니다.
- **UDP 수신기를 LB 뒤에 하나만.** LB가 이중화돼도 수신기가 하나면 재시작 동안 받을 곳이 없습니다.
- **Kafka를 버퍼로만 넣고 보존 기간을 짧게.** 처리 계층 장애가 보존 기간보다 길면 데이터가 사라집니다.

## 같은 로그 16,000건을 네 경로로 보냈습니다

2026년 12월 18일 Rancher Desktop(arm64, 2 vCPU, 5.79 GiB)에서 Agent 9.5.5가 512바이트짜리 합성 로그 16,000줄을 읽고 Elasticsearch 9.6.0에 넣었습니다. 변환은 생략했습니다. 중간에 Logstash 9.5.5를 두고 큐를 바꿔 봤고, 마지막에는 그 앞에 Kafka 3.9.1을 추가했습니다. 각 조건을 두 번씩 실행했습니다.

| Agent에서 출발하는 경로 | 정상 완료(초) 1회 / 2회 | 두 회차 차이(초) | Elasticsearch 재개 후 완료(초) 1회 / 2회 |
| --- | --- | --- | --- |
| 직접 전송(balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash 메모리 큐 | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash 영속 큐 | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash 메모리 큐 | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

정상 완료 시간은 파일을 공개한 뒤 `_count`가 처음 16,000에 도달할 때까지입니다. 장애 실험에서는 로컬 Elasticsearch 컨테이너를 일시 정지하고 파일을 넣은 뒤 10.25–10.52초에 재개했습니다. 마지막 열은 전체 경과 시간에서 재개까지 걸린 시간을 뺐습니다. 대기 중에도 파일 읽기와 버퍼링이 가능해 정상 완료보다 짧게 나올 수 있습니다. 복구가 늦으면 출력 재시도와 큐 적체를 함께 봅니다.

정상·중단 16회 모두 완료 관측 3초 뒤 다시 읽었을 때 빠진 순번과 중복이 각각 0건이었습니다. 누락은 기대 순번 중 없는 수, 중복은 전체 문서 수에서 고유 순번 수를 뺀 값입니다. 원본 파일을 유지했고 프로세스를 종료하지 않았습니다. 이 결과로 메모리 큐가 강제 종료를 견딘다고 판단할 수 없습니다.

전량을 처음 확인한 시각은 직접 전송이 두 번 모두 가장 빨랐습니다. Kafka를 거친 경로도 메모리 큐만 쓴 경로보다 먼저 확인됐습니다. 그런데 2회차에서 Kafka 경로의 마지막 두 조회는 파일 공개 후 2.8861초와 3.3520초, 메모리 큐 경로는 3.2600초와 3.7025초였습니다. 두 구간이 겹칩니다. 실제로 어느 쪽에서 먼저 전량을 검색할 수 있었는지는 알 수 없습니다.

이 실험에서 Kafka는 브로커 한 대, 파티션 하나, 복제 계수 1이었습니다. 입력 플러그인과 배치 방식도 달랐습니다. 재처리나 소비자 분리가 필요한지부터 판단하고, 장기 장애를 견뎌야 한다면 보존 용량과 복구 속도를 따로 재세요.

[환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [경로별 설정](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [원본](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash 영속 큐](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**버퍼에 도달하기 전에 사라진 이벤트는 송신 측에서 다시 보낼 수 있어야 복구할 수 있습니다.**

수집 담당자가 출력을 멈췄다 복구한 뒤 빠진 순번이 있으면 버퍼 위치와 재전송 범위를 다시 정하세요.

</aside>

| 질문 | 기준 |
| --- | --- |
| Logstash를 넣을까 | Logstash에서만 되는 변환, 여러 출력, PQ 버퍼 중 하나라도 필요할 때만. 넣으면 처음부터 2대 이상 |
| Kafka를 넣을까 | 이미 운영 중이거나, 수신과 처리를 분리해 처리 계층을 자유롭게 재시작해야 하거나, 다시 읽기가 필요할 때 |
| syslog relay를 넣을까 | UDP만 보내는 장비가 많고, 수집 계층을 자주 바꿔야 할 때 |
| Fleet 관리와 standalone | 기본은 Fleet. 폐쇄망이나 GitOps로 설정을 관리하는 Kubernetes는 standalone도 검토 |

## 참고 문서

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
