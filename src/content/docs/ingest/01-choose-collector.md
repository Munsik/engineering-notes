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

Elasticsearch가 한 시간 멈춘 사이 서버에서는 로그 파일을 교체하고, 방화벽은 UDP로 이벤트를 한 번씩 보냅니다. 복구할 때 서버의 이전 파일과 방화벽의 첫 이벤트를 각각 어디에서 찾을 수 있을까요? 같은 장비로 수집하더라도 두 경로를 따로 그려 보세요.

:::note[기준]
- 2026년 12월 21일에 Elastic Stack 9.x 문서를 확인했습니다. 자체 운영 환경과 Elastic Cloud Hosted가 대상입니다. 수집기는 직접 운영한다고 가정합니다.
- [수집 경로 비교 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)에서는 합성 파일을 사용했습니다. 한 시간 중단과 UDP 전송은 설계 예시입니다.
:::

[핵심 판단](#key-takeaway)

## 구성 요소별로 하는 일과 하지 못하는 일

| 구성 요소 | 하는 일 | 선택 전에 확인할 조건 |
| --- | --- | --- |
| Fleet 관리 Elastic Agent | Fleet에서 수집 정책과 업그레이드를 관리합니다. | integration이 해당 출력을 지원하는지 확인합니다. Elastic Defend와 APM Server는 지원 범위가 다릅니다. |
| standalone Elastic Agent | 운영팀이 YAML로 수집 정책을 배포합니다. | 실행 파일 업그레이드도 운영팀이 맡습니다. |
| Filebeat | 파일을 읽고 전송을 기다리는 이벤트를 디스크에 저장할 수 있습니다. | 디스크 큐를 켜면 읽기와 쓰기가 늘어납니다. |
| Logstash | 외부 조회, 조건별 라우팅, 여러 목적지로 복사, persistent queue(PQ)를 지원합니다. | 다른 노드가 로컬 PQ를 자동으로 넘겨받지 않습니다. |
| Kafka | 보관 중인 레코드를 여러 소비자 그룹이 각자 읽습니다. | 다시 읽을 시점의 레코드가 남아 있어야 합니다. |
| syslog relay | 장비 가까이에서 UDP를 받아 큐에 저장하고 전달하도록 구성할 수 있습니다. | relay에 도착하기 전에 빠진 패킷은 복구하지 못합니다. |
| Agent 내장 OpenTelemetry Collector | 호스트에서 직접 수집하거나 여러 수집기의 데이터를 모으는 gateway로 쓸 수 있습니다. | 실행 방식에 따라 Fleet 등록과 input package 사용 여부가 달라집니다. |

[Agent와 Beats 비교표](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)의 Internal queues 항목에 따르면 두 Agent 관리 방식 모두 사용자가 내부 메모리 큐만 설정할 수 있습니다. 호스트에 대기 중인 로그를 디스크로 남겨야 한다면 [Filebeat 디스크 큐](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue)도 검토하세요.

Logstash의 기본값은 `queue.type: memory`입니다. [PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues)를 쓰려면 `persisted`로 바꿉니다. 강제 종료 시 마지막 체크포인트 이후 데이터를 잃을 수 있습니다. `queue.checkpoint.writes`를 기본값 1024에서 1로 낮추면 이벤트마다 체크포인트를 남겨 처리량이 떨어질 수 있습니다. [고가용성 권장 구성](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)은 최소 2대입니다. 한 대를 멈추고 나머지가 새 입력을 감당하는지 확인하세요.

Agent는 [9.2부터 내장 Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)를 자체 모니터링에 기본으로 사용합니다. [OpenTelemetry input package](https://www.elastic.co/docs/reference/fleet/otel-integrations)는 Fleet 관리 Agent나 `elastic-agent.yml`을 쓰는 standalone Agent에 적용합니다. [Collector 전용 구성](https://www.elastic.co/docs/reference/edot-collector)에서는 이 패키지를 쓸 수 없고 [Fleet에도 등록할 수 없습니다](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison). 필요한 패키지의 정식 출시 여부를 개별 확인하세요.

## 공식 reference architecture

[Elastic 수집 구성](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)을 기준으로 경로를 좁힙니다.

| 경로 | 고르는 조건 |
| --- | --- |
| Agent → Elasticsearch | 필요한 integration이 있고 ingest pipeline으로 처리를 마칠 수 있습니다. |
| Agent → Logstash → Elasticsearch | 외부 조회, 이벤트별 목적지 선택, 같은 이벤트 복사 또는 로컬 PQ가 필요합니다. |
| Agent → 프록시 → Elasticsearch | 네트워크 정책 때문에 직접 연결할 수 없습니다. |
| Agent → Kafka → 처리 계층 → Elasticsearch | 독립적인 소비나 재처리가 필요합니다. Logstash나 Kafka용 Elasticsearch sink connector를 검토합니다. [03의 Kafka 구성](../03-no-gap-ingest/#패턴-3-kafka로-수신과-처리를-나누기)도 비교하세요. |
| Logstash → Elasticsearch | Agent가 읽을 수 없는 소스에 맞는 Logstash input이 있습니다. |
| 폐쇄망 | Fleet을 유지하려면 패키지와 업그레이드 파일을 내부에서 공급할 방법을 정합니다. |

보안 로그와 일반 로그를 서로 다른 클러스터로 보내려면 [Fleet의 integration별 출력](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)을 먼저 확인하세요. [자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 이 기능은 Enterprise에 포함되며 대상 클러스터의 구독 등급도 같아야 합니다. 이 설정은 정책마다 출력 하나를 선택합니다. 같은 이벤트를 양쪽에 복사하려면 Logstash의 다중 출력을 검토하세요.

[Agent의 Logstash 출력](https://www.elastic.co/docs/reference/fleet/logstash-output)을 쓸 때는 integration의 ingest pipeline이 읽을 필드를 유지하세요. Kibana에서 [Logstash pipeline을 중앙 관리](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management)하는 기능은 자체 관리형 구독표의 Platinum과 Enterprise에 포함됩니다. 판매가 종료된 Gold도 표에 포함되므로 기존 계약을 확인하세요.

## 데이터 소스별 권장 경로

| 소스 | 먼저 검토할 경로 | 확인할 기록 |
| --- | --- | --- |
| 서버 파일 | 호스트 Agent와 [Custom Logs](https://www.elastic.co/docs/reference/integrations/filestream) | 교체한 파일의 삭제 시각과 마지막으로 읽은 위치 |
| Windows 이벤트 | 호스트 Agent | 이벤트 로그를 덮어쓰기까지 남은 시간 |
| 장비 syslog | 장비 가까이에 relay 배치 | 장비 송신 순번, relay 수신 순번, UDP drop |
| 클라우드 큐 | 소스별 integration | 보존 기간과 처리 확인 시점, 여러 수집기의 작업 분배 방식 |
| API 폴링 | 전용 integration 또는 [CEL](https://www.elastic.co/docs/reference/integrations/cel) | 마지막 커서와 과거 데이터의 조회 가능 기간 |
| HTTP POST | [Custom HTTP Endpoint](https://www.elastic.co/docs/reference/integrations/http_endpoint) | 응답이 없을 때 송신자가 같은 ID를 재전송하는지 |
| OpenTelemetry 트레이스 | 기존 Collector 또는 Agent 내장 Collector | 수신기와 exporter 설정, 실패한 전송 기록 |
| 기존 Kafka 토픽 | [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log) | 소비자 그룹별 offset과 토픽에서 가장 오래된 레코드 |

## Decision tree

```mermaid
flowchart TD
    A{"복구가 끝날 때까지 원본을 다시 읽을 수 있나?"} -->|아니요| B["송신 측 저장 또는 가까운 수신 큐 검토"]
    A -->|예| C{"독립적인 소비나 반복 재처리가 필요한가?"}
    B --> D{"첫 저장 전 유실을 허용하나?"}
    D -->|아니요| E["송신 측 보관과 수신 확인부터 재설계"]
    D -->|예| C
    C -->|예| F["Kafka 보존 기간과 소비 경로 검증"]
    C -->|아니요| G{"외부 조회, 이벤트 복사, PQ가 필요한가?"}
    G -->|예| H["Logstash 검토"]
    G -->|아니요| I["직접 전송 검증"]
```

한 시간 중단 뒤 밀린 로그를 처리하는 데 20분이 걸린다고 가정합니다. 중단 직후 생긴 파일을 70분 뒤에 지우면 복구가 끝나기 10분 전에 사라집니다. 그 파일을 삭제 전에 읽었는지 확인하세요. [수집 중단과 복구](../03-no-gap-ingest/)에서는 파일과 큐를, [UDP syslog](../04-syslog-udp/)에서는 수신 전 유실을 확인합니다.

## 자주 보는 잘못된 조합

- **수신기 두 대를 둔 뒤 기존 큐를 폐기합니다.** 새 이벤트가 두 번째 노드에 도착해도 첫 노드의 PQ에 미전송 건이 남을 수 있습니다. 교체 전에 큐 잔량과 저장 ID를 확인하세요.
- **API 폴링 정책을 그대로 복사합니다.** 두 Agent가 같은 범위를 독립적으로 읽으면 중복이 생깁니다. 담당 범위를 나누거나 한 대만 활성화하세요.
- **HTTP 응답이나 TCP 연결만으로 저장을 확정합니다.** 수신 확인이 어느 단계에서 나오는지 확인하고 [송신 ID와 저장 ID](../05-count-reconciliation/)를 대조하세요.

## 같은 로그 16,000건을 네 경로로 보냈습니다

2026년 12월 18일 Rancher Desktop(arm64, 2 vCPU, 5.79 GiB)에서 Agent 9.5.5가 512바이트짜리 합성 로그 16,000줄을 읽고 Elasticsearch 9.6.0(trial) 한 노드에 넣었습니다. 변환은 생략했습니다. 중간에 Logstash 9.5.5를 두고 큐를 바꿔 봤고, 마지막에는 그 앞에 Kafka 3.9.1을 추가했습니다. 각 조건을 두 번씩 실행했습니다.

| Agent에서 출발하는 경로 | 정상 완료(초) 1회 / 2회 | 두 회차 차이(초) | Elasticsearch 재개 후 완료(초) 1회 / 2회 |
| --- | --- | --- | --- |
| 직접 전송(balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash 메모리 큐 | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash PQ | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash 메모리 큐 | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

두 회차 차이는 반올림 전 정상 완료 시간의 차이에 절댓값을 취했습니다. 예를 들어 PQ는 4.7758초와 3.7918초로 0.9840초 차이입니다. 정상 완료 시간은 파일을 공개한 뒤 `_count`가 처음 16,000에 도달할 때까지입니다. 장애 실험에서는 로컬 Elasticsearch 컨테이너를 일시 정지하고 파일을 넣은 뒤 10.25–10.52초에 재개했습니다. 마지막 열은 전체 경과 시간에서 재개까지 걸린 시간을 뺐습니다. 대기 중에도 파일 읽기와 버퍼링이 가능해 정상 완료보다 짧게 나올 수 있습니다. 실험 순서는 고정했습니다.

정상·중단 16회 모두 완료 관측 3초 뒤 다시 읽었을 때 빠진 순번과 중복이 각각 0건이었습니다. 누락은 기대 순번 중 없는 수, 중복은 전체 문서 수에서 고유 순번 수를 뺀 값입니다. 이후에 도착한 재시도 건은 집계에서 빠집니다. 원본 파일을 유지했고 프로세스를 종료하지 않았습니다. 이 결과로 메모리 큐가 강제 종료를 견딘다고 판단할 수 없습니다.

전량을 처음 확인한 시각은 직접 전송이 두 번 모두 가장 빨랐습니다. Kafka를 거친 경로도 메모리 큐만 쓴 경로보다 먼저 확인됐습니다. 그런데 2회차에서 Kafka 경로의 마지막 두 조회는 파일 공개 후 2.8861초와 3.3520초, 메모리 큐 경로는 3.2600초와 3.7025초였습니다. 두 구간이 겹칩니다. 실제로 어느 쪽에서 먼저 전량을 검색할 수 있었는지는 알 수 없습니다.

이 실험에서 Kafka는 브로커 한 대, 파티션 하나, 복제 계수 1이었습니다. 입력 플러그인과 배치 방식도 달랐습니다. 재처리나 소비자 분리가 필요한지부터 판단하고, 장기 장애를 견뎌야 한다면 보존 용량과 복구 속도를 따로 재세요.

[환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [경로별 설정](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [원본](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## 두 건을 받았는데 하나가 빠졌다면

송신 목록에는 a와 b가 한 번씩 있습니다. 수신 문서 두 건이 검색되면 원본을 지워도 될까요?

[별도 실험](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets)에서 자체 관리형 Elasticsearch 9.6.0 Basic의 일반 인덱스에 수신 문서 두 건을 만들었습니다. 저장 위치를 구분하는 문서 ID는 1과 2이고, 송신 순번은 문서 안의 `event` 값입니다. [색인 API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)로 두 번째 문서만 다시 썼습니다.

두 환경 모두 순번이 a와 b, a와 a, 다시 a와 b로 바뀌었습니다. 매번 두 건이었지만 가운데 상태에서는 b 한 건이 빠지고 a 한 건이 중복됐습니다. 마지막에는 보관한 b를 다시 써서 복구했습니다. 수신 내역을 의도적으로 바꿨으므로 이 결과만으로 전송 중 어디서 문제가 생겼는지 알 수 없습니다.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**송신 단계에서 잃은 이벤트를 복구하려면 원본이나 재전송할 사본이 필요합니다.**

중간 버퍼는 도착한 이벤트만 보관합니다. a를 두 번 받고 b를 받지 못했다면 버퍼를 늘려도 b는 돌아오지 않습니다. 수집 담당자는 같은 시간대의 송신 순번과 저장된 순번을 대조하세요. b를 다시 보내고 a의 중복을 해소한 뒤 완료로 처리하세요. 사본이 없으면 누락으로 기록하고 원본 보관 기간과 버퍼 위치를 조정하세요.

</aside>

| 질문 | 기준 |
| --- | --- |
| Logstash가 필요한가 | 외부 조회, 이벤트 복사, 프록시, PQ 중 필요한 역할과 중단 허용 시간을 적습니다. |
| Kafka가 필요한가 | 독립적으로 다시 읽을 소비자와 가장 오래 보관할 레코드의 시점을 적습니다. |
| relay를 어디에 둘까 | 장비와 첫 수신기 사이에서 누락을 측정할 수 있는 위치를 고릅니다. |
| 누가 설정을 관리할까 | Fleet에서 정책과 업그레이드를 관리할지 운영팀이 YAML과 실행 파일을 배포할지 정합니다. |

## 참고 문서

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
