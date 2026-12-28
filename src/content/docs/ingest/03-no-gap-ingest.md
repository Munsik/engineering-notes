---
title: "Elastic Agent와 Logstash 재시작 중 로그 유실 줄이기"
description: "송신 측 재시도와 버퍼가 어느 구간까지 보호하는지 확인합니다. 수집기를 한 대씩 중단해 다른 경로로 전환되는지, 재시작 뒤 적체가 해소되는지 검증합니다."
related:
  - ingest/04-syslog-udp
  - ingest/05-count-reconciliation
  - ingest/08-fleet-at-scale
sidebar:
  label: 03. 무중단 수집
  order: 3
tags: [ingest, changes]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

수집기 한 대를 멈추자 다른 경로로 새 로그가 들어옵니다. 멈춘 수집기의 큐에 남아 있던 로그도 모두 도착했을까요? 업그레이드 절차에는 전환 시점과 복구 후 대기열을 비운 시점의 대조가 모두 필요합니다.

:::note[기준]
- 2026년 12월 25일에 Elastic Stack 9.x의 출력 전환과 persistent queue, 재시도 관련 문서를 대조했습니다. 아래의 구성 예와 실제로 시험한 경로를 구분했습니다.
- [Fleet 설정 변경 실험](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/no-gap)은 Elastic Cloud Hosted 9.5.5에 등록한 Elastic Agent 9.5.5 한 대로 진행했습니다. 파일을 다시 읽는 조건을 확인했습니다.
- 2026년 12월 20일에는 UDP → Filebeat 9.5.5 → Logstash 9.5.5 두 대 → Elasticsearch 9.6.0 경로에서 정상 종료와 응답 지연을 따로 시험했습니다. 초당 500건(500 EPS)의 합성 메시지를 보냈습니다. 이 시험에서는 persistent queue를 쓰지 않았고 재시작 뒤 복구까지 확인하지 않았습니다.
:::

[핵심 판단](#key-takeaway)

<span id="끊김은-어디서-생기나"></span>

## 수집이 끊기는 지점

수집기가 멈췄을 때 데이터가 어떻게 되는지는 수집기보다 소스가 결정합니다.

| 소스의 성격 | 예 | 수집기가 멈추면 |
| --- | --- | --- |
| 소스가 데이터를 보관함 | 파일, S3와 SQS, API 폴링, Kafka | 마지막 처리 위치가 남아 있고 보관 기간 안에 따라잡을 수 있는지 확인 |
| 송신 측이 응답을 기다림 | Agent → Logstash, Agent → Elasticsearch | 확인 응답을 받지 못한 이벤트를 다시 보낼 수 있음. 송신 측에 재전송할 데이터가 남아 있어야 함 |
| 소스가 전송 후 보관하지 않음 | 버퍼나 재전송이 없는 TCP·UDP syslog | 수신 중단 중에 놓친 이벤트를 복구할 원본이 있는지 확인 |

여기에 수집기 내부에 쌓여 있던 이벤트가 있습니다. memory queue에 있던 이벤트는 프로세스가 죽으면 사라지고, 앞 단계가 다시 보내 주지 않으면 그대로 유실됩니다.

근거는 다음과 같습니다.

- Beats는 ack를 지원하는 출력(Elasticsearch, Logstash, Kafka 등)에 at-least-once로 보냅니다. 출력이 이벤트를 받았지만 ack를 돌려주지 못하면 같은 이벤트를 다시 보내 중복이 생길 수 있습니다([Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)). Agent의 [Logstash 출력](https://www.elastic.co/docs/reference/fleet/logstash-output)은 확인 응답을 받을 때까지 이벤트를 메모리에 두지만, 같은 문서는 `max_retries`(기본 3)만큼 재시도한 뒤 이벤트가 대개 버려진다고 설명합니다. Agent 출력 전체에 같은 보장이 적용되는지는 문서에서 확인하지 못했습니다.
- Logstash의 [TCP·UDP 입력](https://www.elastic.co/docs/reference/logstash/persistent-queues)에는 이벤트별 수신 확인이 없습니다. [HTTP 입력](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-http)은 429를 반환할 수 있습니다. 429에는 대기 시간을 점차 늘리고 무작위 지연을 더해 재시도하세요. 시간 초과 뒤에도 처리가 이어질 수 있으므로 같은 이벤트를 다시 보낼 때는 저장 여부를 대조하세요.
- Agent는 사용자가 disk queue를 설정할 수 없습니다([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). Agent의 memory queue가 차면, 파일 입력은 읽기를 멈추고 기다리지만 UDP 입력은 받은 패킷을 둘 곳이 없습니다. 이 차이가 [04](../04-syslog-udp/)의 출발점입니다.

```mermaid
flowchart LR
    subgraph R["소스"]
        F["파일, 큐, API"]
        P["TCP, UDP, HTTP push"]
    end
    subgraph C["수집 계층"]
        A["Agent<br/>memory queue"]
        L["Logstash<br/>memory queue 또는 PQ"]
    end
    ES["Elasticsearch"]
    F -- "다시 읽기 가능" --> A
    P -- "송신 측 재시도 설정에 따라 다름" --> L
    A -- "ack 기반 재전송" --> L
    L -- "Bulk API" --> ES
```

## 구성 패턴

| 패턴 | 적합한 소스 | 한 대가 멈추면 | 비용 |
| --- | --- | --- | --- |
| 1. 송신 측 부하 분산 | Agent → Logstash | Agent가 다른 Logstash로 다시 보냄. 중복 가능 | Logstash 2대 이상 |
| 2. L4 부하 분산 | TCP, HTTP push | LB가 health check로 빼고 새 연결을 다른 노드로. 끊긴 연결의 미전송분은 소스의 재연결 동작에 달림 | LB 이중화(VIP) |
| 3. Kafka로 분리 | push 소스, 처리 계층을 자주 바꾸는 환경 | 처리 계층은 자유롭게 재시작. 수신 계층은 패턴 2로 이중화 | Kafka 운영 |
| 4. 소스 보존 활용 | 파일, 큐 | 다시 시작하면 이어서 읽음 | 로그 회전, 큐 보존 기간을 수집기 정지 시간보다 길게 |

### 출력을 바꿀 때: 수정과 교체는 다르다

패턴 1과 패턴 3은 Agent의 출력을 Elasticsearch에서 Logstash나 Kafka로 바꾸는 데서 시작합니다. 이때 기존 출력의 설정을 고치는지, 정책에 새로 등록한 출력을 할당하는지에 따라 결과가 크게 다릅니다.

전환 전에 [구독표](https://www.elastic.co/subscriptions)에서 [정책별 출력 지정](https://www.elastic.co/docs/reference/fleet/agent-policy)과 [통합별 출력 지정](https://www.elastic.co/docs/reference/fleet/integration-level-outputs)을 따로 확인하세요. 통합별로 출력을 나눌 때는 데이터를 받는 클러스터도 같은 구독 등급이어야 합니다.

| 작업 | 예 | 결과 |
| --- | --- | --- |
| 정책에 할당된 출력을 그대로 두고 설정만 수정 | 같은 클러스터를 가리키는 host 추가, 고정 IP를 같은 클러스터 앞의 부하 분산기 주소로 변경 | 다시 수집하지 않음 |
| 새 출력을 등록해 정책에 할당 | Fleet Settings에서 Logstash 출력을 새로 만들고 정책의 Output for integrations를 그 출력으로 변경 | 수집 대상 로그를 처음부터 다시 보낼 가능성이 높음 |

공식 문서의 설명은 다음과 같습니다([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)).

- 정책에 새 출력을 할당하면 Agent는 그 출력에 연결된 integration을 모두 지우고 다시 만듭니다. 새 출력에는 새 UUID가 붙습니다.
- UUID가 바뀌면서 수집 위치를 기록하는 registry가 새로 만들어집니다. 그래서 Agent가 수집하도록 설정된 이벤트와 로그를 다시 보냅니다.
- 출력을 바꿔야 한다면 새 출력을 만드는 것보다 기존 출력을 수정하는 편이 낫습니다. 예로, 고정 IP를 같은 클러스터를 가리키는 global load balancer로 바꿀 때 새 출력으로 바꾸면 다시 수집되고, 기존 출력을 수정하면 다시 수집되지 않는다고 설명합니다.

디스크에 30일치 파일이 있어도 실제로 다시 읽는 양은 입력 경로와 파일 수정 시각, 제외 조건에 따라 달라집니다. [정책 변경](../08-fleet-at-scale/#fleet-구조-정책-revision-check-in)이 여러 Agent에 적용되면 재수집이 겹칠 수 있습니다. 같은 이벤트가 두 번 저장됐는지는 송신 순번과 문서 ID를 대조해 확인하세요.

판단은 이렇게 나눕니다.

- 목적지 클러스터가 같다면 새 출력을 만들지 않습니다. host 추가, 주소를 부하 분산기로 바꾸기, TLS나 preset 조정은 기존 출력을 수정합니다.
- **새 출력을 할당해야 한다면** 아래 순서로 재수집 범위를 확인합니다. Elasticsearch 직결에서 Logstash나 Kafka 경유로 바꾸는 경우가 여기에 해당합니다.

1. 같은 integration 구성의 canary 정책에서 먼저 바꾸고, 다시 들어온 건수를 [05](../05-count-reconciliation/)의 방법으로 셉니다.
2. [filestream의 `ignore_older`](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)로 오래된 파일을 제외하려면 해당 파일의 미수집분부터 대조하세요. 마지막 수정 시각으로 건너뛸 파일을 정하므로 아직 읽지 못한 줄도 빠질 수 있습니다. `ignore_older`는 `close.on_state_change.inactive`보다 길게 설정합니다. [Custom Filestream logs](https://www.elastic.co/docs/reference/integrations/filestream)의 이전 절차와 아래 출력 교체 시험은 조건이 다릅니다.
3. 큰 정책은 여러 정책으로 나눠 두고 정책 단위로 순서대로 바꿉니다.
4. 남는 중복은 fingerprint `_id`로 막습니다([05](../05-count-reconciliation/#중복-찾기와-막기)). 다만 이 방법은 바꾸기 전부터 fingerprint가 켜져 있어야 효과가 있습니다. 이전 문서가 자동 생성 ID로 저장돼 있으면 같은 이벤트가 다른 `_id`로 다시 들어옵니다. 같은 `_id`도 다른 backing index에 있으면 막지 못합니다.

[기존 Fleet 시험](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/results/fleet-output-change.csv)은 Agent 한 대와 1,000줄짜리 파일 하나로 진행했습니다. 각 단계에서 같은 data stream의 누적 문서 수를 셌습니다. [실험 코드](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/fleet-output-change.js)의 [`COUNT_DISTINCT(message, 40000)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct)는 매번 1,000을 반환했습니다. 이 값은 추정치이므로 모든 줄의 일치 여부는 알 수 없습니다. 한 번의 순차 시험이라 다른 조건에서 같은 결과가 나올지는 미확인입니다.

| 순서 | 바꾼 것 | 문서 수 | 다시 읽음 |
| --- | --- | --- | --- |
| 1 | 처음 수집(출력 `default`) | 1,000 | |
| 2 | 정책 출력을 이미 등록된 다른 Elasticsearch 출력(같은 클러스터)으로 | 2,000 | 예 |
| 3 | 그 출력의 preset을 `balanced`에서 `throughput`으로 수정 | 2,000 | 아니요 |
| 4 | 정책 출력을 처음 쓰던 `default`로 되돌림 | 3,000 | 예 |
| 5 | integration에 tag만 추가 | 3,000 | 아니요 |
| 6 | integration을 지우고 같은 설정으로 다시 추가 | 4,000 | 예 |
| 7 | `ignore_older: 5m`을 넣은 뒤 정책 출력을 다시 바꿈(파일은 5분 넘게 바뀌지 않음) | 4,000 | 아니요 |

- 같은 클러스터를 가리키는 출력이라도, 정책에 할당된 출력이 바뀌면 처음부터 다시 읽었습니다. 예전에 쓰던 출력으로 되돌려도 그때의 위치를 이어 쓰지 않았습니다.
- 출력 자체를 고치는 것은 다시 읽지 않았습니다. 공식 문서의 권고대로, 목적지가 같으면 기존 출력을 수정합니다.
- 마지막 단계에서는 5분 넘게 바뀌지 않은 파일이 다시 들어오지 않았습니다. 쓰기가 계속되는 파일을 같은 설정으로 제외할 수 있을지는 이 시험에서 확인하지 않았습니다.

### 패턴 1: Agent에서 Logstash 여러 대로

Agent의 Logstash output에 host를 여러 개 넣습니다. `loadbalance`를 끄면 그중 하나를 무작위로 골라 보내고, 그 host에 닿지 못하면 다른 host를 무작위로 고릅니다([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)). `loadbalance`를 켜면 여러 host에 나눠 보냅니다.

[Logstash 출력](https://www.elastic.co/docs/reference/fleet/ls-output-settings)을 쓰기 전에 대상 클러스터에 정책의 모든 통합 자산을 설치하세요. Fleet Server나 APM이 사용하는 정책에서는 통합 데이터와 Agent 모니터링 데이터 모두 Logstash로 보낼 수 없습니다.

Fleet의 Logstash output 설정 화면에서 host를 여러 개 넣고, 고급 YAML에 아래를 추가합니다.

```yaml
loadbalance: true
```

- 확인 응답을 받지 못한 전송을 다른 Logstash가 다시 처리할 수 있습니다. 두 시도가 모두 색인되고 Elasticsearch가 각각 새 `_id`를 부여하면 같은 이벤트가 두 문서로 남습니다. [05](../05-count-reconciliation/#중복-찾기와-막기)에서는 재전송 때 유지할 키를 정합니다.
- 공식 문서는 Beats가 Logstash 그룹으로 부하를 분산하고, 고가용성을 위해 Logstash를 최소 2대 두라고 권합니다([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).

![Fleet의 Logstash 출력 설정. Logstash hosts에 두 대가 있고, Advanced YAML configuration에 loadbalance가 켜져 있습니다.](../../../assets/ingest/ingest-fleet-logstash-output.jpg)

이 출력을 정책에 지정하지 않으면 Agent는 계속 기존 출력으로 보냅니다. 출력은 Agent 정책의 Output for integrations에서 고릅니다. 기존 Elasticsearch 출력에서 이 출력으로 바꾸면 파일 로그를 다시 수집할 수 있으니, 바꾸기 전에 [위의 절](#출력을-바꿀-때-수정과-교체는-다르다)을 봅니다.

Logstash 쪽 pipeline은 공식 문서의 예시를 기준으로 둡니다([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)).

```ruby
input {
  elastic_agent {
    port => 5044
    enrich => none
    ssl_enabled => true
    ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    ssl_certificate => "/etc/logstash/certs/logstash.crt"
    ssl_key => "/etc/logstash/certs/logstash.pkcs8.key"
    ssl_client_authentication => "required"
  }
}
output {
  if [@metadata][_id] {
    elasticsearch {
      hosts => ["https://es01:9200", "https://es02:9200"]
      api_key => "${ES_API_KEY}"
      data_stream => true
      document_id => "%{[@metadata][_id]}"
      manage_template => false
      ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    }
  } else {
    elasticsearch {
      hosts => ["https://es01:9200", "https://es02:9200"]
      api_key => "${ES_API_KEY}"
      data_stream => true
      manage_template => false
      ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    }
  }
}
```

위 예의 `9200`은 자체 관리형 Elasticsearch 포트입니다. [Elasticsearch Serverless](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)로 보낼 때는 두 분기 모두 `hosts`에 프로젝트 엔드포인트와 포트 `443`을 명시하고 API 키로 인증하세요.

- `enrich => none`은 input이 이벤트에 필드를 덧붙이지 않게 합니다. 같은 문서는 Agent가 보낸 문서 구조를 pipeline에서 바꾸지 말라고 권합니다. 구조가 바뀌면 integration의 ingest pipeline이 기대한 대로 동작하지 않을 수 있습니다.
- 위 예는 [클라이언트 인증](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-elastic_agent)을 `required`로 두고 지정한 인증 기관이 서명한 인증서를 요구합니다. 인증서를 가진 상대가 허용된 송신 장비인지도 별도로 확인하세요.
- `[@metadata][_id]` 분기는 Agent에서 fingerprint로 정한 문서 ID를 Elasticsearch까지 넘깁니다. 이 분기가 없으면 Agent 쪽 중복 제거가 Logstash를 거치면서 사라집니다([05](../05-count-reconciliation/#중복-찾기와-막기)).

한 대를 정지한 뒤에도 분당 저장량이 비슷하다면 전환에 성공한 걸까요? [기존 실습](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)에는 정지 순서가 남아 있지만 구간별 원본 카운터와 송신 ID 목록은 없습니다. 당시의 대략적인 처리량으로는 유실 지점이나 중복 여부를 확인할 수 없습니다.

Filebeat의 출력 `total`이 4,130일 때 Elasticsearch에는 몇 건이 있었을까요? [UDP 수신](../04-syslog-udp/#lab에서-본-것)에서 빠진 메시지가 있는지 먼저 확인하고, 아래에서 같은 출력 건수가 서로 다른 저장 결과로 이어진 두 조건을 비교합니다.

### 패턴 2: TCP, HTTP 소스 앞에 L4 부하 분산

소스가 밀어 넣는 경우, 소스에 수신기 주소를 여러 개 줄 수 없으면 앞에 부하 분산기를 둡니다. 공식 문서도 HAProxy 같은 부하 분산기로 Logstash 그룹에 나눠 보내라고 권합니다(같은 문서).

```text
frontend syslog_tcp
    mode tcp
    bind *:6514
    default_backend logstash_syslog

backend logstash_syslog
    mode tcp
    balance leastconn
    option tcp-check
    server ls1 10.0.0.11:6514 check inter 2s fall 2 rise 3
    server ls2 10.0.0.12:6514 check inter 2s fall 2 rise 3
```

부하 분산기를 넣을 때 주의할 점입니다.

- 연결 단위로 나뉩니다. 방화벽처럼 TCP 연결 하나를 오래 유지하는 소스는 처음 붙은 노드에 계속 머뭅니다. 소스 수가 적으면 부하가 고르게 나뉘지 않습니다.
- 노드를 뺄 때는 연결을 먼저 비웁니다. 부하 분산기에서 해당 노드를 drain 상태로 바꾸고, 소스가 다른 노드로 다시 붙은 것을 확인한 뒤 멈춥니다. 바로 멈추면 그 노드에 붙어 있던 연결의 송신 버퍼에 있던 데이터를 잃을 수 있습니다.
- 부하 분산기도 이중화합니다. keepalived 같은 VIP 구성이 없으면 장애점이 Logstash에서 부하 분산기로 옮겨 갈 뿐입니다.

### 패턴 3: Kafka로 수신과 처리를 나누기

수신 계층과 Elasticsearch 사이에 Kafka를 두면, 뒤쪽 계층을 멈추거나 바꾸는 동안 Kafka가 데이터를 보관합니다. 수신 계층은 Kafka에 넣기만 하고, 소비 계층이 Kafka에서 읽어 Elasticsearch로 보냅니다.

앞단과 뒷단은 모두 Fleet이 관리하는 Elastic Agent로 구성합니다. 앞단 Agent는 Kafka output으로 쓰고([Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)), 뒷단 Agent는 Kafka Log Consumer integration으로 읽습니다([Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)). 두 계층의 설정 배포, 업그레이드, 상태 확인을 Fleet 정책 하나의 흐름으로 처리할 수 있습니다. Logstash로 구성하면 pipeline 파일과 배포 방법을 계층마다 따로 관리해야 합니다.

[Elastic의 Kafka 참조 아키텍처](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)는 Kafka 앞에 Logstash를 두고, 뒤에서는 Logstash 또는 Kafka ES Sink로 전달합니다. 아래는 양쪽에 Agent를 두는 별도 설계 예시입니다.

```mermaid
flowchart LR
    S["장비, 애플리케이션"] --> LB["L4 LB (VIP)"]
    LB --> R1["수신 Agent 1<br/>(Kafka output)"]
    LB --> R2["수신 Agent 2<br/>(Kafka output)"]
    R1 --> K["Kafka"]
    R2 --> K
    K --> C1["소비 Agent 1<br/>(Kafka Log Consumer)"]
    K --> C2["소비 Agent 2<br/>(같은 group_id)"]
    C1 --> ES["Elasticsearch"]
    C2 --> ES
```

#### 앞단: 수신 Agent

수신 integration(syslog, TCP, 장비별 integration)은 그대로 두고 출력만 Kafka로 바꿉니다. 파일 입력이 같은 정책에 있다면 출력 교체로 다시 수집될 수 있습니다([위의 절](#출력을-바꿀-때-수정과-교체는-다르다)). 출력은 Agent 정책에서 고르고, 구독 등급이 지원하면 integration마다 다른 출력을 지정할 수 있습니다([Fleet settings](https://www.elastic.co/docs/reference/fleet/fleet-settings)). 이벤트는 Agent가 Elasticsearch로 바로 보낼 때와 같은 구조의 JSON으로 Kafka에 들어가고, `data_stream.*` 필드도 함께 갑니다. 뒷단은 이 필드로 원래 data stream을 찾습니다.

Kafka output에서 유실과 관련된 설정은 세 가지입니다.

- ACK reliability는 기본값 Wait for local commit 대신 Wait for all replicas to commit으로 둡니다. 기본값은 [Agent Kafka 출력](https://www.elastic.co/docs/reference/fleet/kafka-output)의 `required_acks: 1`입니다. [Kafka 문서](https://kafka.apache.org/41/configuration/producer-configs/)는 `acks=1`이면 follower가 복제하기 전에 leader가 실패할 때 레코드를 잃는다고 설명합니다. Do not wait는 오류가 나면 조용히 잃을 수 있습니다.
- Default topic은 처음에는 하나로 둡니다. 소스별로 보존 기간이나 처리량이 크게 다르면 `data_stream.dataset` 기준으로 나눕니다. 토픽을 나누면 뒷단 integration의 Topics 목록도 같이 늘려야 합니다.
- Kafka의 `log.message.timestamp.type`은 기본값 CreateTime 대신 LogAppendTime으로 둡니다. Agent는 Kafka 메시지 시각에 이벤트의 원래 시각을 넣습니다. 그래서 보존 기간보다 오래된 이벤트(예: 밀려 있던 파일 로그)는 Kafka에 들어오자마자 지워집니다. Kafka 3.6부터는 broker나 topic에 `log.message.timestamp.before.max.ms`, `after.max.ms`를 정해 두면 시각 차이가 큰 메시지가 거부될 수도 있습니다. 이 검사는 CreateTime일 때만 하고, LogAppendTime이면 하지 않습니다.

ACK reliability와 timestamp 동작은 [Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings) 기준입니다. timestamp는 Agent 설정이 아니라 Kafka broker나 topic 설정이라 Kafka 운영 쪽과 같이 정합니다.

#### 뒷단: 소비 Agent

소비 Agent 여러 대에 Kafka Log Consumer integration을 같은 Group ID로 넣습니다. 같은 group 안에서는 partition 하나를 한 Agent만 읽으므로, Agent 한 대를 멈추면 남은 Agent가 그 partition을 이어받습니다. Agent끼리 clustering을 하는 것이 아니라 Kafka consumer group이 나눠 줍니다. partition 수가 소비 Agent 수보다 적으면 남는 Agent는 읽을 partition이 없습니다([Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)).

이 integration은 Kafka 메시지를 `message` 필드에 담아 `logs-kafka_log.generic` data stream에 씁니다. 그대로 두면 앞단 integration의 mapping과 ingest pipeline을 거치지 않습니다. 그래서 integration 설정의 Ingest Pipeline 항목에 아래 pipeline을 지정합니다. JSON을 풀어 원래 필드로 되돌리고, `reroute`로 원래 data stream에 보냅니다.

```json
PUT _ingest/pipeline/kafka-agent-unwrap
{
  "description": "Kafka로 받은 Elastic Agent 이벤트를 풀어 원래 data stream으로 보냅니다",
  "processors": [
    {
      "json": {
        "field": "message",
        "add_to_root": true
      }
    },
    {
      "set": {
        "if": "ctx['@metadata']?._id != null",
        "field": "_id",
        "copy_from": "@metadata._id"
      }
    },
    {
      "remove": {
        "field": "@metadata",
        "ignore_missing": true
      }
    },
    {
      "reroute": {
        "if": "ctx.data_stream?.type == 'logs' && ctx.data_stream?.dataset != null && ctx.data_stream.dataset != 'kafka_log.generic'"
      }
    }
  ],
  "on_failure": [
    {
      "set": {
        "field": "error.message",
        "value": "kafka-agent-unwrap: {{{_ingest.on_failure_message}}}"
      }
    }
  ]
}
```

- `json`의 `add_to_root`는 겹치는 최상위 필드를 원래 이벤트 값으로 덮어씁니다(기본 `replace`). `message`, `@timestamp`, `agent`, `host`도 앞단 Agent의 값으로 돌아갑니다. Kafka Log Consumer가 붙인 `kafka.topic`, `kafka.partition`, `kafka.offset`은 원래 이벤트에 없는 필드라 그대로 남아, 나중에 어느 offset에서 왔는지 추적할 때 씁니다([JSON processor](https://www.elastic.co/docs/reference/ingest-processor/json-processor)).
- 이 예는 Kafka 메시지에 `@metadata._id`가 있으면 그 값을 문서 ID로 옮긴 뒤 `@metadata`를 지웁니다. [9.5.5 실습 기록](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/kafka-agent-unwrap.console)에는 같은 키로 두 번 `create`했을 때 두 번째 항목의 상태가 409였다고 적혀 있습니다. 당시 응답 원본이 없어 재확인하지 못했습니다. 실제 송신 메시지에 키가 들어 있는지 먼저 확인하세요.
- `@metadata.pipeline`은 실행되지 않고 지워집니다. integration 입력 설정에서 ingest pipeline을 직접 지정해 쓰고 있었다면 Kafka 경로에서는 적용되지 않으므로, 그 처리는 `@custom` pipeline으로 옮깁니다([02](../02-where-to-parse/#custom-pipeline으로-보완하기)).
- `reroute`는 `dataset`, `namespace`를 지정하지 않으면 문서의 `data_stream.dataset`, `data_stream.namespace`를 씁니다. 옮겨 간 뒤에는 그 data stream의 ingest pipeline이 실행되므로, integration의 파싱과 `@custom` pipeline이 Elasticsearch로 바로 보낼 때와 같이 동작합니다([Reroute processor](https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)).
- `reroute`는 data stream의 type을 바꾸지 못합니다. 이 경로에는 logs 계열만 태우고, metrics는 Elasticsearch output으로 바로 보내는 편이 단순합니다.
- 옮겨 갈 data stream에 쓸 권한이 있어야 합니다. Kafka Log Consumer는 1.3.0부터 `logs-*-*`로 reroute하는 권한을 갖도록 바뀌었습니다(integration changelog).
- JSON 파싱이 실패하면 [`on_failure`](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines)가 `error.message`를 설정합니다. 반면 유효한 JSON에 대상 dataset이 없으면 `reroute` 조건만 거짓이 되고 오류가 기록되지 않을 수 있습니다. `logs-kafka_log.generic`에 남은 문서를 오류 필드 유무와 함께 확인하세요.

이 예시는 [공식 참조 아키텍처](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)와 다른 구성입니다. 적용 전에 정상 메시지, 대상 dataset이 없는 메시지, 깨진 JSON을 합성해 `POST _ingest/pipeline/kafka-agent-unwrap/_simulate`로 비교하세요. 별도 시험 환경에서 실제 저장 대상과 색인 오류도 대조해야 합니다.

#### Logstash가 필요한 경우

아래 중 하나가 필요할 때만 소비 계층을 Logstash로 둡니다. 역할 구분은 [02](../02-where-to-parse/)에서 다룹니다.

- 외부 시스템을 조회해 enrich하는 것처럼 ingest pipeline으로 할 수 없는 변환
- Elasticsearch 말고 다른 곳에도 같은 데이터를 보내야 할 때

이때는 Logstash Kafka input과 `json` codec 양쪽에서 `ecs_compatibility`를 끕니다. Agent가 만든 문서 구조를 Logstash가 바꾸면 integration data stream이 기대하는 필드와 어긋납니다([Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)).

```ruby
input {
  kafka {
    bootstrap_servers => "kafka1:9092,kafka2:9092"
    topics => ["logs-ingest"]
    group_id => "logstash-consumer"
    ecs_compatibility => "disabled"
    codec => json { ecs_compatibility => "disabled" }
  }
}
```

공식 문서는 Kafka에서 읽는 Logstash에도 PQ를 켜라고 권합니다([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).

어느 구성이든 Kafka 보존 기간은 소비 계층이 멈출 수 있는 최대 시간보다 길게 잡습니다.

### 패턴 4: 소스의 보존을 버퍼로 쓰기

파일 로그는 수집기가 멈춰도 디스크에 남아 있고, Agent는 다시 시작하면 기록해 둔 위치부터 읽습니다. 이 경우 "무중단"의 조건은 수집기가 아니라 로그 회전 정책입니다. 수집기가 멈춰 있는 동안 회전으로 파일이 지워지면 그 부분은 잃습니다. 업그레이드나 장애로 수집기가 멈출 수 있는 최대 시간보다 로그 보존을 길게 둡니다.

"기록해 둔 위치"는 파일을 무엇으로 식별하느냐(file identity)에 달려 있습니다. 9.x의 filestream은 기본으로 파일 앞부분 1024 byte의 hash(fingerprint)로 파일을 알아봅니다. inode를 다시 쓰는 경우에도 같은 파일로 착각하지 않게 하려는 것입니다([filestream input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)). 이 방식 때문에 생기는 동작을 알아 둡니다.

| 상황 | 동작 | 근거와 대응 |
| --- | --- | --- |
| 1024 byte보다 작은 파일 | 9.5 이전에는 파일이 그 크기가 될 때까지 읽지 않음. 9.5부터는 기본 설정에서 growing fingerprint로 작은 파일도 추적 | [Filebeat 9.5 이상에서 9.5 미만으로 되돌리면](https://www.elastic.co/docs/reference/beats/filebeat/file-identity) 이미 읽은 작은 파일이 나중에 기준 크기에 도달할 때 처음부터 다시 읽힐 수 있음 |
| copytruncate 회전 | 9.5부터 fingerprint 기본 설정이면 따로 설정하지 않아도 감지 | 별도 옵션 `rotation.external.strategy.copytruncate`는 기술 미리 보기이며 현재 기본 `fingerprint`에서는 무시됨 |
| fingerprint 설정(offset, length) 변경 | 경로에 맞는 모든 파일을 처음부터 다시 읽음 | 운영 중에 바꾸지 않음 |
| filestream input의 `id` 변경 | 파일 상태를 추적하지 못해 [중복이 생길 수 있음](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream) | 위 Fleet 시험 1회에서 integration을 지우고 다시 추가하자 처음부터 다시 읽었음(6단계). 기록에는 stream `id`가 바뀌었다는 메모만 있고 바뀌기 전후의 값은 없음. integration 설정만 고친 5단계는 다시 읽지 않았음 |
| `file_identity`를 다른 방식으로 변경 | `native`나 `path`에서 `fingerprint`로 바꾸는 것만 상태를 옮겨 줌. 그 밖의 변경은 중복을 만들 수 있음 | 같은 문서 |
| Custom Logs(`log` input)에서 filestream으로 이전 | [Fleet의 Custom Logs 패키지 전환](https://www.elastic.co/docs/reference/integrations/filestream)은 읽기 위치를 넘기지 않음. 미수집분을 대조한 뒤 `Ignore Older`나 `Exclude Files`로 재수집 범위를 제한 | [Filebeat 입력을 직접 이전](https://www.elastic.co/docs/reference/beats/filebeat/migrate-to-filestream)할 때는 기존 입력을 멈추고 경로가 일치하는 파일에 `take_over`를 적용. [filestream 입력 참조](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)는 `take_over`를 베타로, 이전 안내의 구문 예시는 GA로 표시해 두 문서의 출시 단계가 다름. `log` 입력은 9.0부터 기본 비활성 |

다시 읽힌 RFC 3164 syslog 파일은 연도가 없어서 현재 연도가 다시 붙습니다([02](../02-where-to-parse/#자주-깨지는-지점)). 과거 이벤트가 최근 이벤트처럼 저장되고, 탐지 rule이 다시 알림을 낼 수 있습니다.

## Logstash persistent queue

[persistent queue(PQ)](https://www.elastic.co/docs/reference/logstash/persistent-queues)는 Logstash 입력과 필터 사이에서 이벤트를 디스크에 기록합니다. 입력은 큐 쓰기에 성공하면 송신자에게 확인 응답(ACK)을 보낼 수 있습니다. 큐 안에서는 필터와 출력 처리가 끝나야 해당 이벤트를 처리 완료로 표시합니다. 송신자가 받은 ACK만으로 Elasticsearch 저장을 확인할 수는 없습니다.

| 설정 | 기본값 | 의미 |
| --- | --- | --- |
| `queue.type` | `memory` | `persisted`로 바꿔야 PQ가 켜짐 |
| `queue.max_bytes` | 1024mb | pipeline마다 queue 크기. 모든 pipeline의 합이 디스크보다 작아야 함 |
| `queue.checkpoint.writes` | 1024 | 이 수만큼 쓴 뒤 checkpoint. 1이면 이벤트마다 checkpoint(최대 내구성, 디스크 쓰기 증가) |
| `queue.drain` | `false` | `true`면 queue를 다 비운 뒤 종료 |

```yaml
# logstash.yml
queue.type: persisted
queue.max_bytes: 50gb
queue.checkpoint.writes: 1
```

PQ를 쓸 때 주의할 점입니다.

- 재시작하면 해당 노드가 큐에 남은 이벤트의 처리를 재개합니다. 체크포인트 기록 전에 비정상 종료하면 일부 이벤트를 잃을 수 있고, 처리 도중 멈췄다면 같은 이벤트를 다시 처리할 수 있습니다. 다른 노드에 PQ가 복제되지는 않습니다.
- at-least-once를 원하면 `queue.checkpoint.writes: 1`을 씁니다. 공식 문서가 권하는 값이고, 디스크 쓰기가 늘어납니다([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- 디스크를 이중화합니다. 온프레미스는 RAID, 클라우드는 복제되는 볼륨을 권합니다(같은 문서).
- 변경 전후에 같은 부하로 처리량, CPU 사용률, 디스크 쓰기 지연을 비교하세요. 위 설정의 비용은 이 실험에서 측정하지 않았습니다.
- 출력별로 pipeline과 PQ를 분리하면 지연된 출력의 큐에 여유가 있는 동안 다른 출력이 계속 처리합니다. [출력 격리 구성](https://www.elastic.co/docs/reference/logstash/pipeline-to-pipeline)에서도 한쪽 큐가 가득 차면 두 출력이 모두 멈춥니다.

PQ 크기 산정은 [07](../07-collector-sizing/#persistent-queue-디스크)에서 다룹니다.

<span id="순차-업그레이드-절차"></span>

## rolling upgrade 절차

정지할 노드의 입력을 다른 경로로 넘길 수 있고 남은 노드에 처리 여력이 있는지 먼저 확인하세요.

### Logstash N대

1. 업그레이드할 노드를 정하고, 앞단이 부하 분산기면 그 노드를 drain 상태로 바꿉니다. Agent에서만 부하를 나누는 구성이라면 점검 대상에 새 요청이 가지 않도록 송신 경로를 조정하세요.
2. 해당 노드에서 `GET _node/stats/pipelines`를 두 시점에 실행하세요. 같은 pipeline의 `events.in` 증가가 멎고 다른 경로에서 수신이 이어지는지 확인하세요.
3. [PQ 압축](https://www.elastic.co/docs/reference/logstash/persistent-queues)을 지원하지 않는 버전으로 되돌릴 가능성이 있고 압축된 이벤트가 남아 있다면, 현재 버전에서 `queue.drain: true`로 큐를 비운 뒤 종료하세요. 출력 장애 때문에 큐가 줄지 않으면 전환을 보류합니다.
4. 업그레이드 후 노드를 시작하고 pipeline이 준비되면 입력 경로에 다시 넣으세요.
5. 입출력 건수가 다시 늘고 적체가 해소되면 대조할 송신 구간을 고정하세요. 마지막 쓰기가 [새로 고침(refresh)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh)으로 검색에 반영된 뒤 같은 구간의 송신 순번과 저장 기록을 대조하세요. 누락이나 설명되지 않은 중복이 남으면 다음 노드에서 작업을 시작하지 않습니다.

빠진 순번이 있다면 Logstash의 Elasticsearch 출력 로그를 확인하세요. [Bulk 요청이 HTTP 200으로 끝나도](https://www.elastic.co/docs/reference/logstash/dead-letter-queues) 개별 문서의 색인은 실패할 수 있습니다. [출력 플러그인](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch)은 문서별 400·404 오류가 나면 실패한 이벤트를 데드 레터 큐(DLQ)에 보냅니다. DLQ가 꺼져 있으면 로그를 남기고 이벤트를 버립니다. 재전송 전에 해당 순번의 원본이 어디에 남아 있는지 확인하세요.

### Agent

- Stack 9.1 이상에서 구독이 자동 업그레이드를 지원하고 Fleet 정책으로 마이너 또는 패치 버전을 자동으로 올릴 때 대상이 10대 이상이면 rollout 기간이 자동으로 붙어 나눠서 진행됩니다. 기간은 10분과 `대수 x 0.03`초 중 큰 값입니다. 수동으로 여러 대를 업그레이드할 때도 작업 기간을 정할 수 있습니다. 시작 일시 예약은 별도 구독 조건을 확인하세요([Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)).
- 업그레이드하는 동안 Agent는 다시 시작합니다. 파일 입력은 이어서 읽지만, 그 Agent가 받던 TCP, UDP 수신은 그동안 멈춥니다. 수신 전용 Agent는 두 대 이상을 두고 한 대씩 업그레이드합니다.
- [Fleet에서 수동으로 되돌리려면](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) 직전 버전과 현재 버전이 모두 9.3.0 이상이어야 합니다. 지원 구독과 직전 설치 파일이 필요하며 업그레이드 후 7일 이내에만 가능합니다. DEB·RPM 설치는 제외됩니다. 복귀 후 재수집 여부도 대조하세요.

### Fleet Server

[Elastic Cloud Serverless](https://www.elastic.co/docs/reference/fleet/fleet-server)의 Observability와 Security 프로젝트에는 호스팅형 Fleet Server가 자동 구성되며 온프레미스 Fleet Server를 연결할 수 없습니다. Fleet Server를 직접 운영한다면 여러 대를 부하 분산기 뒤에 두세요. 부하 분산기 timeout은 Agent의 long-polling 연결에 맞춰 늘리고, health check에는 `GET /api/status`를 씁니다([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
[Fleet Server](https://www.elastic.co/docs/reference/fleet/fleet-server)는 정책 갱신, 상태 수집, Agent 작업 조정을 맡는 제어 계층이므로, 멈추면 정책 변경과 업그레이드 같은 관리 작업이 멈춥니다. 그동안 Agent가 데이터를 계속 보내는지는 이 글에서 시험하지 않았습니다.

## 운영

- 수집 계층의 끊김은 대개 건수가 줄어드는 것으로 먼저 보입니다. 소스별 마지막 수신 시각과 단계별 처리량을 [06](../06-flow-dashboard/)의 dashboard로 봅니다.
- [Elastic Agent 내장 알림](https://www.elastic.co/docs/reference/fleet/alert-templates)(Stack 9.2 이상)을 쓰려면 설치 또는 업그레이드 전에 지원 구독이나 평가판이 필요합니다. 기본적으로 꺼져 있으므로 활성화한 뒤 Agent ID와 component ID별로 확인하세요. High pipeline queue는 큐 사용률 최댓값이 90%를 초과할 때, Dropped events는 확인 응답을 받은 건수 대비 폐기 건수의 비율이 5% 이상일 때 경보를 냅니다. 분모가 0이면 비율로 정상 여부를 판단하지 마세요.
- [`queue_backpressure`](https://www.elastic.co/docs/reference/logstash/tuning-logstash)는 입력이 큐에 이벤트를 넣으려는 동안 걸린 시간을 반영합니다. 같은 pipeline의 이전 구간과 비교하세요. 값이 커지면 필터와 출력의 처리 지연을 각각 살펴보세요.

## 한 대를 멈췄을 때 누락과 중복

정상 종료만으로 같은 로그가 두 번 저장될까요? 이를 확인하려고 순번 0~3,999를 붙인 메시지를 각각 한 번씩 보냈습니다. 목표는 8초간 초당 500건입니다. 매번 새 index에 저장했습니다. 메시지에 넣은 **송신 순번**과 Elasticsearch가 문서를 구별하는 **`_id`**는 다릅니다. 이전 두 회차에는 저장된 순번 목록이 남아 있어 순번별 횟수를 다시 셌습니다.

[과거 시험](https://github.com/Munsik/engineering-notes/tree/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results)에서 한 대를 멈춘 두 회차 모두 Filebeat가 기록한 확인 응답은 4,000건이었습니다. [Filebeat 출력 지표](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs)와 실제 저장 결과는 달랐습니다.

| 500 EPS 중지 시험 | 출력 `total` / `failed` | 저장 문서 / 고유 순번 | 두 번 저장된 순번 |
| --- | ---: | ---: | ---: |
| [1회차](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-1-stop-500.json) | 4,130 / 130 | 4,000 / 4,000 | 0 |
| [2회차](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-2-stop-500.json) | 4,260 / 260 | 4,130 / 4,000 | 130 |

2회차에서는 1,950~2,079번이 두 번씩 저장됐습니다. 당시 기록에는 원래 문서 ID와 경로별 ACK 시각이 없습니다. 재전송이 중복의 원인이었는지, 언제 시작됐는지는 알 수 없습니다. `failed` 260을 누락이나 중복 건수로 쓰면 둘 다 틀립니다.

별도 후속 시험은 두 대가 모두 동작한 4회와 한 대를 정상 종료한 10회 모두 4,000건을 보내 4,000건을 저장했습니다. 종료 요청은 시작 신호 뒤 2.00~2.16초에 보내도록 설정했습니다. 정상 종료 10회 모두 출력 `total`은 4,130, `failed`는 130이었고 같은 순번이 두 번 저장된 사례는 없었습니다. 8회는 송신·저장 원장으로 대조했고 2회는 실행 당시 요약만 남았습니다.

**ACK가 4,000건인데 검색 결과가 3,900건이면 100건을 다시 보내야 할까요?** [후속 정상 종료 1회차](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/stop-1.json)에서 9.069초 표본은 Filebeat 출력의 `acked`가 4,000, `active`가 0이었고 Elasticsearch의 `_count`는 3,900이었습니다. 다음 표본(10.086초)에서는 4,000건이 조회됐습니다. [두 대를 모두 가동한 대조군](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/pair-1.json)에서도 같은 출력 조건에서 3,510건이던 조회 결과가 다음 표본에서 4,000건으로 늘었습니다.

[측정 코드](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/capture.py#L48-L52)는 Filebeat와 Elasticsearch를 차례로 조회합니다. 이 표본만으로는 당시 색인이 진행 중이었는지, 이미 쓴 문서가 검색에 보이기까지 시간이 걸렸는지 구분할 수 없습니다. [실험의 최종 대조](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/capture.py#L97-L123)에서는 수치가 안정된 뒤 새로 고침을 요청했습니다. 운영에서는 주기적인 새로 고침을 기다릴 수 있으면 그 뒤에 다시 조회하세요. 첫 조회의 차이만큼 바로 재전송하면 이미 저장된 문서를 중복으로 쓸 수 있습니다.

그렇다면 언제 같은 순번이 두 문서로 남을까요? 별도 실험에서는 Logstash를 멈추지 않고 첫 130건의 확인 응답만 5초간 지연시켰습니다. 이 시험에서는 Filebeat의 응답 대기 시간을 3초로 설정했습니다. 첫 연결은 A로 보내고 재연결은 B로 보냈습니다. 매 조건을 두 번씩, 두 번째에는 반대 순서로 실행했습니다.

| 조건 | A / B가 처리한 건수 | 저장 문서 / 고유 순번 | 두 번 저장된 순번 |
| --- | ---: | ---: | ---: |
| 정상 응답, 자동 ID | 4,000 / 0 | 4,000 / 4,000 | 0 |
| 응답 지연, 자동 ID | 130 / 4,000 | 4,130 / 4,000 | 130 |
| 응답 지연, 고정 ID | 130 / 4,000 | 4,000 / 4,000 | 0 |

응답을 늦추고 자동 ID를 쓴 두 회차에서 0~129번은 A와 B에 한 번씩 기록됐습니다. 순번별로 두 문서의 Filebeat 시각과 본문은 같았고 수신 경로와 문서 ID는 달랐습니다. 같은 지연 조건에서 고정 ID로 바꾸자 A와 B가 처리한 합계는 여전히 4,130건이었지만 같은 일반 index에 `index`로 다시 쓴 결과는 4,000건이었습니다. 이 대조로 설명할 수 있는 범위는 응답을 의도적으로 늦춘 시험까지입니다.

누락과 반복은 동시에 일어날 수 있습니다. 가령 1, 2, 3번을 한 번씩 보냈는데 저장소에 1, 1, 1번이 있다면 총량은 같습니다. 빠진 순번은 2개(2번과 3번), 반복된 순번은 1개(1번), 그 순번의 초과 문서는 2건입니다. 송신 목록에 없는 순번이 섞였다면 해당 실행의 결과와 분리하세요.

여기서는 순번이 들어 있는 256바이트 합성 메시지 전체를 고정 키로 썼습니다. 실무에서는 정상적으로 반복되는 로그가 합쳐지지 않도록 소스와 실행 구간을 포함한 이벤트 키를 정하세요. data stream의 `create`는 같은 대상에 같은 ID가 있으면 충돌할 수 있고, rollover로 대상이 바뀌면 같은 ID가 다른 index에 남을 수 있습니다. [전송·저장 대조와 실행 기록](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/delivery) · [Filebeat 중복 처리](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) · [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)

기존 8,000 EPS 시험은 별도입니다. 64,000건 중 두 대 가동 시 48,298 / 53,475개, 중지 시 38,520 / 50,063개의 순번이 남았습니다. 중지 때 저장된 40,120 / 51,663건에서 회차마다 1,600개 순번이 두 번 나왔습니다. 이 결과로 강제 종료나 persistent queue(PQ)의 내구성을 판단할 수 없습니다.

[같은 순번을 두 번 쓰는 실험](https://github.com/Munsik/engineering-notes/tree/a0e8a8ed20427cb310ad9aeb232ea1996137bbb5/labs/editorial-103/receipt-and-analysis)도 따로 했습니다. 격리한 Elasticsearch 9.6.0에서 순번 42를 같은 일반 index에 두 번 보냈습니다. 자동 ID를 쓰면 문서 두 건이 남았고 ID를 고정하면 두 번째 쓰기가 첫 문서를 갱신했습니다. 새 노드에서 반복해도 같았습니다. 수집기를 거치지 않았으므로 과거의 중복 원인은 이 결과로 알 수 없습니다.

### 순번이 다시 시작될 때

[자체 관리형 Elasticsearch 9.6.0 Trial에서](https://github.com/Munsik/engineering-notes/tree/5c5ffec1949a5d381d1f446d4ae4f1127a0808ad/labs/editorial-103/retries-and-revisions) 한 소스가 실행 a와 b에서 각각 42번을 보냈다고 가정했습니다. 두 로그는 서로 다른 사건입니다. 같은 일반 index에 a, b 순으로 쓴 뒤 b만 다시 썼습니다. 문서 ID가 `42`이면 b만 남았습니다. `a-42`와 `b-42`로 구분하면 두 로그가 한 건씩 남았습니다. 새 노드에서 같은 합성 입력으로 반복해도 결과는 같았습니다.

송신자가 순번을 다시 쓸 수 있다면 실행 구분값도 ID에 넣으세요. 재시도할 때는 원래 실행 구분값을 유지해야 합니다. 이 비교는 수집기를 거치지 않아 앞선 중지 시험의 중복 원인은 알 수 없습니다.

[data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams)에서는 쓰기 index도 확인하세요. [자체 관리형 Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/07f4f57c2e2744aea50cc2f1294e35722654b701/labs/editorial-103/visibility-and-rollover) 한 사건을 `a-42`로 저장하고 같은 내용을 다시 보냈습니다. [Bulk의 `create` 항목](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk)은 처음에 201, 재시도에서 409였습니다. rollover로 쓰기 index를 바꾼 뒤 다시 보내자 201이었고, 서로 다른 index에 한 건씩 남았습니다. 항목의 상태 코드가 409여도 기존 문서와 내용이 같은지는 알 수 없습니다. 수집 담당자는 응답의 index 이름과 ID를 남기고, 스트림 전체에서 찾은 각 복사본을 송신 원본과 대조하세요.

저장 건수가 송신 건수와 같을 때도 같은 대조가 필요합니다. [자체 관리형 9.6.0 Basic에서 두 번](https://github.com/Munsik/engineering-notes/tree/e67fbe457b3685ec73444ee441538ada60b309d6/labs/editorial-103/identity-and-receipts) 한 소스의 실행 a와 b가 42번을 한 번씩 보냈다고 가정했습니다. 정상 복사본에는 a와 b를, 비교 복사본에는 a만 두 번 넣었습니다. 두 복사본 모두 42번이 두 건이었습니다. 실행별로 나눠 보니 비교 복사본에서는 b가 한 건 빠지고 a가 한 건 더 있었습니다. 이때는 b의 42번만 복구 대상으로 남기고 a의 중복 원인을 따로 조사하세요. 이 비교는 합성 기록을 검색한 결과입니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results) · [핵심 판단](#key-takeaway)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**다음 수집기를 멈추기 전에 수집 담당자는 송신 목록과 저장 기록에서 빠진 순번을 다시 대조하세요.**

이 시험으로 평상시 중복률을 추정할 수 없습니다. 초당 500건을 보내며 수집기를 멈춘 두 번째 시험에서는 송신 순번 4,000개가 모두 저장됐고 그중 130개는 두 번씩 저장됐습니다. 후속 정상 종료 시험 10회에서는 중복이 한 건도 없었습니다.

적체가 해소되고 마지막 쓰기가 검색에 반영되면 같은 구간에서 빠진 순번과 중복 문서를 따로 세세요. 여러 소스나 실행에서 순번을 다시 쓴다면 소스와 실행별로 대조하세요. 누락분은 원본에서 복구한 뒤 다시 확인하고, 중복은 경로별 ACK 시각과 문서 ID로 원인을 조사하세요.

송신 목록이 없거나 누락이 남았거나 차이를 설명할 수 없으면 다음 수집기를 멈추지 마세요.

</aside>

| 상황 | 권장 구성 |
| --- | --- |
| 파일 로그, Agent → Elasticsearch | 재시작 후 밀린 로그를 다 읽을 때까지 원본과 읽기 위치가 남는지 확인 |
| Agent → Logstash | Logstash 2대 이상 + Agent output에 여러 host. [05](../05-count-reconciliation/)에서 중복을 확인한 뒤 처리 방법을 결정 |
| Agent 출력을 바꿔야 함 | 같은 클러스터면 기존 출력을 수정. 목적지가 바뀌어 새 출력을 할당하면 재수집을 전제로 canary, `ignore_older`, 정책 단위 순서 |
| TCP syslog, HTTP push | L4 부하 분산(VIP) + 수신기 2대 이상. 노드는 drain 후 정지 |
| 처리 계층을 자유롭게 멈추고 바꿔야 하는 환경 | 수신 Agent → Kafka → 소비 Agent. 모두 Fleet으로 관리. Logstash는 ingest pipeline으로 안 되는 변환이 필요할 때만 |
| Elasticsearch 장애를 수집 계층에서 버텨야 함 | Logstash PQ. 크기는 버틸 시간 기준으로 |
| UDP만 되는 소스 | [04](../04-syslog-udp/)의 구성 |

## 참고 문서

- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Logstash output for Elastic Agent](https://www.elastic.co/docs/reference/fleet/logstash-output)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)
- [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)
- [Elastic Agent to Elasticsearch with Kafka as middleware message queue](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)
- [Reroute processor](https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)
- [JSON processor](https://www.elastic.co/docs/reference/ingest-processor/json-processor)
- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Reference architecture: Agent to Logstash PQ](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/lspq)
