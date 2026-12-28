---
title: "로그 수집 설계에서 Elastic Agent·Logstash·Kafka 선택 기준"
description: "장애 중 로그 파일이 삭제되면 어디서 다시 읽을 수 있을까요? 송신 기록과 복구 가능한 복사본을 기준으로 Elastic Agent 직접 전송, Logstash 큐, Kafka를 비교합니다."
related:
  - ingest/02-where-to-parse
  - ingest/03-no-gap-ingest
  - ingest/07-collector-sizing
sidebar:
  label: 01. 수집기 선택
  order: 1
tags: [ingest]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Elasticsearch가 한 시간 멈췄습니다. 서버 운영팀은 수집기가 끝까지 읽은 로그 파일을 지워도 되는지 묻습니다. 방화벽은 같은 시간에 UDP로 이벤트를 한 번씩만 보냈습니다. 수집기를 지금 교체한다면 각 경로에서 누가 어떤 로그를 다시 보낼 수 있을까요?

:::note[기준]
- 2026년 12월 25일에 Elastic Stack 9.x 문서를 확인했습니다. 자체 운영 환경과 Elastic Cloud Hosted가 대상입니다. 수집기는 직접 운영한다고 가정합니다.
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

Logstash의 기본값은 `queue.type: memory`입니다. 정식 출시된 [PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues)를 쓰려면 `persisted`로 바꿉니다. 강제 종료 시 마지막 체크포인트 이후 데이터를 잃을 수 있습니다. PQ는 다른 노드에 복제되지 않아 디스크를 잃으면 그 안의 미전송 건도 복구할 수 없습니다. `queue.checkpoint.writes`를 기본값 1024에서 1로 낮추면 이벤트마다 체크포인트를 남겨 처리량이 떨어질 수 있습니다. [고가용성 권장 구성](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)은 최소 2대입니다. 한 대를 멈추고 나머지가 새 입력을 감당하는지 확인하세요.

[Agent 내장 Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)는 Stack 9.2부터 정식 출시(GA)됐습니다. 9.2에서는 Elasticsearch 출력으로 자체 모니터링 데이터를 보낼 때 기본으로 사용합니다. [OpenTelemetry input package](https://www.elastic.co/docs/reference/fleet/otel-integrations)는 Stack 9.2부터 미리 보기(Preview) 기능입니다. Fleet 관리 Agent나 `elastic-agent.yml`을 쓰는 standalone Agent에 적용합니다. [Collector 전용 구성](https://www.elastic.co/docs/reference/edot-collector)에서는 이 패키지를 쓸 수 없고 [Fleet에도 등록할 수 없습니다](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison). Collector 전용 구성의 syslog receiver는 [Agent 9.6.0](https://www.elastic.co/docs/release-notes/elastic-agent)에서 추가됐습니다.

## 어떤 경로를 고를까

[Elastic 수집 구성](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)을 기준으로 경로를 좁힙니다.

| 경로 | 고르는 조건 |
| --- | --- |
| Agent → Elasticsearch | 필요한 integration이 있고 ingest pipeline으로 처리를 마칠 수 있습니다. |
| Agent → Logstash → Elasticsearch | 외부 조회, 이벤트별 목적지 선택, 같은 이벤트 복사 또는 로컬 PQ가 필요합니다. |
| Agent → 프록시 → Elasticsearch | 네트워크 정책 때문에 직접 연결할 수 없습니다. |
| Agent → Kafka → 처리 계층 → Elasticsearch | Kafka를 중간 메시지 큐로 쓰거나 독립적인 소비나 재처리가 필요합니다. Logstash나 Kafka용 Elasticsearch sink connector를 검토합니다. [03의 Kafka 구성](../03-no-gap-ingest/#패턴-3-kafka로-수신과-처리를-나누기)도 비교하세요. |
| Logstash → Elasticsearch | Agent가 읽을 수 없는 소스에 맞는 Logstash input이 있습니다. |
| 폐쇄망 | Fleet을 유지하려면 패키지와 업그레이드 파일을 내부에서 공급할 방법을 정합니다. |

보안 로그와 일반 로그를 분리하려면 [Fleet의 integration별 출력](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)(GA)을 확인하세요. integration 정책의 출력이 Agent 정책의 출력보다 우선하고, 둘 다 지정하지 않으면 Fleet의 기본 출력을 씁니다. 대상 클러스터의 구독 등급은 같아야 합니다. 같은 이벤트를 두 곳에 복사하려면 Logstash 다중 출력을 검토하세요.

[Agent의 Logstash 출력](https://www.elastic.co/docs/reference/fleet/logstash-output)을 쓰면 integration의 ingest pipeline이 문서를 처리할 때까지 문서 구조와 필드 값을 유지하세요. integration별 출력과 Kibana의 [Logstash pipeline 중앙 관리](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management)는 별도 구독 항목입니다. [자체 관리형 구독표](https://www.elastic.co/subscriptions)에서 두 기능의 사용 권한을 각각 확인하세요. 이 표에서 integration별 출력은 Enterprise, 중앙 관리는 Enterprise와 신규 고객 판매가 중단된 Platinum·Gold에 표시됩니다. [Elastic Cloud Hosted 구독표](https://www.elastic.co/subscriptions/cloud)에서는 integration별 출력은 Enterprise, 중앙 관리는 모든 등급에 표시됩니다.

## 데이터 소스별 권장 경로

| 소스 | 먼저 검토할 경로 | 확인할 기록 |
| --- | --- | --- |
| 서버 파일 | 호스트 Agent와 [Custom Logs (Filestream)](https://www.elastic.co/docs/reference/integrations/filestream) | 교체한 파일의 삭제 시각, 마지막으로 읽은 위치, 저장된 순번 |
| Windows 이벤트 | 호스트 Agent | 이벤트 로그를 덮어쓰기까지 남은 시간 |
| 장비 syslog | 장비 가까이에 relay 배치 | 장비 송신 순번, relay 수신 순번, UDP drop |
| 클라우드 큐 | 소스별 integration | 보존 기간과 처리 확인 시점, 여러 수집기의 작업 분배 방식 |
| API 폴링 | 전용 integration 또는 [CEL](https://www.elastic.co/docs/reference/integrations/cel) | 마지막 커서와 과거 데이터의 조회 가능 기간 |
| HTTP POST | [Custom HTTP Endpoint](https://www.elastic.co/docs/reference/integrations/http_endpoint) | 응답이 없을 때 송신자가 같은 ID를 재전송하는지 |
| OpenTelemetry 트레이스 | 기존 Collector 또는 Agent 내장 Collector | 수신기와 exporter 설정, 실패한 전송 기록 |
| 기존 Kafka 토픽 | [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log) | 소비자 그룹별 offset과 토픽에서 가장 오래된 레코드 |

위 표에서 링크한 네 패키지의 구독 등급은 Basic입니다. Kibana 9.x의 최소 버전은 Filestream 2.5.1이 9.4.0, HTTP Endpoint 2.5.1과 Kafka Log Consumer 2.1.3이 9.0.0입니다. CEL 1.21.1은 9.3 계열에서 9.3.6, 9.4 계열에서 9.4.2부터 사용할 수 있습니다.

서버 파일을 수집한다면 [Filestream의 파일 식별 조건과 전환 주의 사항](https://www.elastic.co/docs/reference/integrations/filestream)을 먼저 보세요. 기본 설정에서는 파일이 1,024바이트 이상이 돼야 읽기 시작합니다. 줄바꿈까지 512바이트인 로그 한 줄만 쓰고 닫은 파일이라면 수집 큐에 들어가기 전부터 빠질 수 있습니다. 짧은 파일을 얼마나 자주 교체하는지 확인하세요. `Fingerprint length`를 바꾸면 파일을 식별하는 기준도 달라집니다.

[독립형 Filebeat 9.5.5 시험](https://github.com/Munsik/engineering-notes/tree/f72ed2c811cf76d6b420bf588a6972df3c677563/labs/editorial-103/rules-and-short-files)에서는 기본 파일 식별과 1초 스캔 주기를 고정했습니다. 같은 파일에 개행 포함 512바이트씩 세 줄을 쓰면서 매번 약 6초 뒤 콘솔을 봤습니다. 512·1,024·1,536바이트에서 누적 0·2·3줄을 예상했지만 첫 회차는 0·2·2줄, 둘째는 0·1·1줄이었습니다. 파일 크기가 읽기 기준에 닿았다는 이유로 삭제 시각을 정할 수 없습니다.

두 번의 후속 시험에서는 같은 세 시점에 모두 0·1·1줄이었고, 마지막 줄을 쓴 지 약 18초 뒤에는 세 줄이 모두 보였습니다. 처음 두 회차는 그때까지 관찰하지 않았습니다. 콘솔 표본으로 지연 원인이나 최종 저장 여부는 알 수 없습니다. 파일을 지우기 전 목적지에서 해당 순번을 확인하세요.

기존 Custom Logs(Deprecated)에서 옮길 때는 읽은 위치가 넘어오지 않아 같은 파일을 다시 읽을 수 있습니다. 한 번의 정책 변경으로 기존 입력을 빼고 새 입력을 추가하면 전환 중에 일부 로그가 빠질 수도 있습니다. 원본을 남겨 두고 전환 전후의 송신 순번을 저장된 순번과 대조하세요.

Kafka에서 두 수집기가 같은 `group_id`를 쓰면 파티션을 나눠 읽습니다. 양쪽이 과거 기록까지 모두 읽어야 한다면 그룹을 분리하고 [각 그룹의 시작 위치](https://www.elastic.co/docs/reference/integrations/kafka_log)와 파티션별로 남아 있는 가장 오래된 레코드를 확인하세요. [Agent의 Kafka 출력](https://www.elastic.co/docs/reference/fleet/kafka-output)에서 이벤트 생성 시각을 보존 기준으로 쓰면 오래 밀린 로그가 도착 직후 보존 기한을 넘길 수 있습니다. 가장 오래된 미전송 이벤트로 재생 범위를 확인하세요.

## 복구 조건으로 경로 좁히기

```mermaid
flowchart TD
    A{"복구할 때 원본이나 복사본을 다시 읽을 수 있나?"} -->|아니요| B{"첫 저장 전 유실을 허용하나?"}
    B -->|아니요| D["송신 측 보관과 수신 확인부터 설계"]
    B -->|예| E["장비 가까이에 수신 큐 검토"]
    E --> C
    A -->|예| C{"독립적인 소비나 반복 재처리가 필요한가?"}
    C -->|예| F["Kafka 보존 기간과 소비 경로 검증"]
    C -->|아니요| G{"외부 조회, 이벤트 복사, 프록시 또는 PQ가 필요한가?"}
    G -->|예| H["필요한 역할에 맞춰 Logstash 또는 프록시 검토"]
    G -->|아니요| I["선택한 수집기에서 직접 전송 검증"]
```

설계 예시로 한 시간 중단 뒤 20분 동안 밀린 로그를 처리한다고 가정합니다. 중단 직후 만든 파일을 70분 뒤에 지우면 복구 완료까지 10분이 남습니다. 그 파일의 모든 순번이 목적지에 저장됐다면 남은 10분은 다른 파일을 처리하는 시간일 수 있습니다. 반대로 끝까지 읽었어도 일부가 교체할 수집기의 메모리에만 있다면 원본을 남겨 두세요.

[Filebeat의 파일 교체와 삭제 제약](https://www.elastic.co/docs/reference/beats/filebeat/how-filebeat-works)을 참고해 [수집 중단과 복구](../03-no-gap-ingest/)에서 파일과 큐의 보관 조건을 점검하세요. 장비 로그는 [UDP syslog](../04-syslog-udp/)에서 첫 수신 전 유실을 확인하세요.

## 교체 전에 확인할 세 가지

- **수신기 두 대를 둔 뒤 기존 큐를 폐기합니다.** 새 이벤트가 두 번째 노드에 도착해도 첫 노드의 PQ에 미전송 건이 남을 수 있습니다. 교체 전에 큐 잔량과 저장 ID를 확인하세요.
- **API 폴링 정책을 그대로 복사합니다.** 두 Agent가 같은 범위를 독립적으로 읽으면 중복이 생깁니다. 담당 범위를 나누거나 한 대만 활성화하세요.
- **HTTP 응답이나 TCP 연결만으로 저장을 확정합니다.** 수신 확인이 어느 단계에서 나오는지 확인하고 [송신 ID와 저장 ID](../05-count-reconciliation/)를 대조하세요.

## 같은 로그 16,000건을 네 경로로 보냈습니다

2026년 12월 18일 Rancher Desktop(arm64, 2 vCPU, 5.79 GiB)에서 Agent 9.5.5가 512바이트짜리 합성 로그 16,000줄을 읽고 Elasticsearch 9.6.0(trial) 한 노드에 넣었습니다. Logstash 변환 필터는 쓰지 않았습니다. 중간에 Logstash 9.5.5를 두고 큐를 바꿔 봤고, 마지막에는 그 앞에 Kafka 3.9.1을 추가했습니다. 정상과 중단 조건을 경로별로 두 번씩 실행했습니다. 파일마다 줄바꿈을 포함해 8,192,000바이트였습니다. 각 줄은 실행 이름과 순번 외에는 같은 문자가 반복됩니다.

각 경로에서 정상 두 번, 출력 중단 두 번을 실행해 총 16개 기록을 남겼습니다. 매번 `_count`가 16,000을 반환한 뒤 3초 더 기다리고 `_refresh`를 실행해 문서를 대조했습니다. **16회 모두 그 시점의 문서 수와 고유 순번 수가 각각 16,000이었습니다.** 0~15,999에서 빠진 순번과 범위 밖 순번은 없었고, 전체에서 고유 순번을 뺀 초과분도 0건이었습니다. 당시의 조회별 건수와 대조 요약만 남아 있어 개별 문서와 그 뒤의 재시도는 확인할 수 없습니다.

다음은 보관한 조회 기록을 다시 계산한 값입니다. 정상 열은 파일 공개부터 `_count`에서 16,000을 처음 확인할 때까지의 시간입니다. 중단 조건에서는 로컬 Elasticsearch 컨테이너를 멈추고 파일을 공개했습니다. 재개 명령은 파일 공개 후 10.25~10.52초에 끝났습니다. 마지막 열은 전체 경과 시간에서 이 구간을 뺀 값입니다.

| Agent 전송 경로 | 정상 조회 시각(초) 1회 / 2회 | 정상 두 회차 차이(초) | 재개 후 조회 시각(초) 1회 / 2회 |
| --- | --- | --- | --- |
| 직접 전송(balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash 메모리 큐 | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash PQ | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash 메모리 큐 | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

정상 두 회차의 차이는 반올림 전에 계산했습니다. PQ의 두 기록은 4.7758초와 3.7918초로, 차이 0.9840초를 표에 0.98초로 적었습니다. 직접 전송의 중단 조건 첫 회차는 재개 후 1.43초, 파일 공개부터는 11.85초였습니다. 중단 중에도 수집기는 파일을 읽고 버퍼에 쌓을 수 있었습니다.

조회 시각으로 실제 저장 시각을 알 수 있을까요? 정상 2회차의 마지막 두 조회는 Kafka 경로에서 2.8861초와 3.3520초, 메모리 큐 경로에서 3.2600초와 3.7025초였습니다. 두 구간이 겹칩니다. 조회 사이의 상태는 알 수 없습니다. 실행 순서도 고정했고 브로커 한 대·파티션 하나·복제 계수 1인 Kafka를 추가할 때 Logstash 입력 플러그인도 바뀌었습니다. 이 기록으로 경로별 처리량이나 Kafka의 효과를 판단할 수 없습니다.

원본 파일을 남겨 둔 채 출력만 잠시 멈췄습니다. 수집기 강제 종료나 원본 삭제 후 복구는 확인하지 않았습니다. 독립 소비와 재생이 필요한지 판단한 뒤 예상 최장 중단에 맞춰 [보관 용량](../07-collector-sizing/)과 복구 속도를 따로 재세요.

[환경과 재현 절차](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [경로별 설정](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [원본](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## 두 건을 받았는데 하나가 빠졌다면

송신 목록에 `a`와 `b`가 한 번씩 있습니다. 검색 결과가 두 건이면 원본을 지워도 될까요?

[별도 시험의 계획과 원본](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets)에서 대조 기준은 송신 목록입니다. 두 ID가 한 건씩 있어야 합니다. 자체 관리형 Elasticsearch 9.6.0 Basic 단일 노드를 매번 새로 만들고 shard 하나, replica 없는 일반 index로 두 번 확인했습니다. `_id`는 문서 식별자, `event`는 송신 ID입니다. 두 문서를 만든 뒤 [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)로 `_id=2`만 바꿨다가 복원했습니다. data stream의 기존 문서는 이 방식으로 갱신할 수 없습니다. 세 단계에서 누락과 중복을 각각 0 → 1 → 0건으로 예상했습니다.

| 실험자가 한 작업 | 검색한 `event` 값(문서 1 / 2) | 송신 목록과 비교 |
| --- | --- | --- |
| 두 문서 생성 | a / b | 각 ID 한 건씩 일치 |
| 문서 2에 a 저장 | a / a | b 한 건 누락, a 한 건 중복 |
| 문서 2에 보관한 b 저장 | a / b | 각 ID 한 건씩 다시 일치 |

두 회차 모두 조회할 때마다 문서 수는 두 건이었고 송신 ID별 결과는 표와 같았습니다. 한 번이라도 결과가 일부만 오거나 ID별 건수가 예상과 다르면 이 비교로 삭제를 승인할 수 없습니다. 중간 상태는 저장 문서를 직접 바꿔 만들었습니다. 수집기나 큐에서 중복이 발생한 원인은 이 시험으로 알 수 없습니다.

운영 중이라면 먼저 같은 시간대의 송신 목록을 확보하세요. 송신 목록이나 그에 준하는 기록이 없으면 완료 판정과 원본 삭제를 보류합니다. 목록이 있어도 `b`가 큐에서 전송을 기다린다면 재전송을 미루고 큐가 빈 뒤 다시 대조하세요. 이때 이미 도착한 `b`를 다시 보내면 중복될 수 있습니다.

### 일부만 실패하면 무엇을 다시 보낼까?

수집 경로의 마지막 단계에서 [Bulk API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)는 요청 순서대로 항목별 결과를 돌려줍니다. [Elasticsearch 9.6.0 Trial에 직접 보낸 합성 요청](https://github.com/Munsik/engineering-notes/tree/e7320d60df96327346a7ef111ca4080bf46b5932/labs/editorial-103/source-and-retry)에서 업무 키 a와 b의 수량은 각각 1과 2입니다. 문서 ID는 자동으로 만들었습니다. 처음에 b의 수량을 정수로 읽을 수 없는 `bad`로 보내자 HTTP 200이 왔지만 `errors`는 `true`였고 a는 201, b는 400이었습니다. b의 수량을 2로 고친 뒤 두 건을 함께 보내도 될까요?

회차마다 새 단일 노드에서 첫 실패를 두 index에 똑같이 만들고 재전송 범위만 바꿨습니다. 두 회차 모두 예상대로 전체를 다시 보낸 쪽은 a가 두 건, b가 한 건이었고, b만 다시 보낸 쪽은 수량 1인 a와 수량 2인 b가 한 건씩이었습니다. 항목별 응답을 원본과 연결해 두세요. 첫 성공을 확인하지 못하거나 응답 순서가 원장과 맞지 않으면 선별 재전송을 미루고 저장된 업무 키와 값부터 대조하세요. 수집기의 자동 재시도는 시험하지 않았습니다.

문서 ID를 직접 정했다면 충돌한 원본을 지워도 될까요?

[Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/447e1fb856800d1734a1dd6a976f91a98b73efa0/labs/editorial-103/conflicts-and-exclusions) 같은 일반 index에 기본 라우팅으로 ID가 `b`인 문서를 한 건씩 보냈습니다. 수량을 1, 1, 2로 바꿔 가며 Bulk API의 `create`를 요청했습니다. HTTP 응답은 모두 200이었고 항목별 상태는 201, 409, 409였습니다. 매번 GET으로 읽은 수량은 1이었습니다. 두 번의 충돌 중 마지막에만 보낸 수량과 저장된 수량이 달랐습니다. [같은 ID가 이미 있다는 응답](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create)만으로 실제 출고 수량은 알 수 없습니다. 원본을 보관하세요. 송신 기록과 저장된 값을 대조하고, 다르면 어느 값이 맞는지 확인한 뒤 정정하세요.

그렇다면 `errors: false`만 확인하고 원본을 지워도 될까요? [자체 관리형 9.6.0 Basic의 두 회차 기록](https://github.com/Munsik/engineering-notes/tree/2b9ce1a90bc9a3abf7245aca332b30ca12f1b7fa/labs/editorial-103/drop-and-null)에서 보관 대상은 주문 a와 점검 신호 b였습니다. 사용한 pipeline에는 점검 신호를 버리는 [`drop` 프로세서](https://www.elastic.co/docs/reference/ingest-processor/drop-processor)만 있었습니다. 두 회차 모두 a는 201 `created`, b는 200 `noop`이었고 검색에는 a만 나왔습니다. b만 pipeline 없이 다시 보낸 뒤에는 각각 한 건이었습니다. 이 기록으로 수집기가 자동으로 재전송한다고 판단할 수는 없습니다. 운영에서는 폐기 조건부터 확인하세요. 승인된 폐기라면 재전송하지 마세요.

[핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**수집 경로를 정할 때는 장애가 나도 누가 어느 복사본을 다시 보낼 수 있는지 확인하세요.**

원본을 다시 읽을 수 있고 직접 연결과 기본 처리가 가능하면 Agent 직접 전송부터 시험하세요.

UDP 이벤트가 수신기에 도착하기 전에 사라졌다면 뒤쪽 버퍼를 늘려도 복구할 수 없습니다. 장비가 한 번만 보내고 복사본을 남기지 않는다면 재전송할 원본이 없습니다. 유실을 허용할 수 없다면 먼저 장비에서 수신 확인을 받을 때까지 원본을 보관하고 다시 보낼 수 있는지 확인하세요.

파일을 끝까지 읽었어도 미전송 로그가 교체할 수집기의 메모리에만 남았다면 원본을 지우지 마세요. 수집 담당자는 같은 시간대에 보관해야 할 송신 ID와 저장된 ID를 대조하고, ID가 충돌했다면 값도 확인하세요. 폐기가 승인된 이벤트는 재전송에서 제외하세요. `a, b` 대신 `a, a`가 보이면 원본 삭제를 보류하세요. 지연이나 재시도가 끝나도 `b`가 없으면 남은 복사본으로 복구하고 `a` 중복을 처리한 뒤 다시 대조하세요. 복사본이 없다면 누락을 기록하세요. 기대 ID를 확인할 기록이 없으면 수집 완료 여부는 미확인으로 남깁니다.

</aside>

| 질문 | 기준 |
| --- | --- |
| Logstash가 필요한가 | 외부 조회, 이벤트 복사, 프록시, PQ 중 필요한 역할과 중단 허용 시간을 적습니다. |
| Kafka가 필요한가 | 독립적으로 다시 읽을 소비자와 가장 오래 보관할 레코드의 시점을 적습니다. |
| relay를 어디에 둘까 | 장비와 첫 수신기 사이에서 누락을 측정할 수 있는 위치를 고릅니다. |
| 누가 설정을 관리할까 | Fleet에서 정책과 업그레이드를 관리할지 운영팀이 YAML과 실행 파일을 배포할지 정합니다. |

경로마다 원본 만료 시각, 재전송 담당자와 확인할 ID를 인계 기록에 남기세요. 경로를 정했다면 [어디서 파싱할지](../02-where-to-parse/) 결정하세요. 장애 복구 중이라면 [수집 지연](../06-flow-dashboard/)을 보고 다음 대조 시각을 정하세요.

## 참고 문서

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
