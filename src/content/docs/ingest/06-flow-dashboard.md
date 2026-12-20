---
title: "Elastic Agent에서 Elasticsearch까지 수집 지연을 보는 dashboard"
description: "수집 단계별 처리량과 적체, 지연을 같은 시간축에 놓습니다. 처음 차이가 생긴 구간을 찾아 소스의 전송 감소와 하위 단계 병목을 구분합니다."
related:
  - ingest/05-count-reconciliation
  - detection/01-trustworthy-alerting
  - operations/05-slow-cluster
sidebar:
  label: 06. 흐름 dashboard
  order: 6
---

저장 건수가 떨어진 시각에도 입력량은 일정합니다. Agent가 파일을 읽지 못했을까요, Logstash가 출력을 기다리고 있을까요? 같은 시간축에 입력과 출력, 큐의 변화를 놓으면 먼저 확인할 지점을 고를 수 있습니다.

:::note[기준]
- Kibana, Fleet, Logstash 9.x 기준입니다. 공식 문서는 2026년 11월에 다시 확인했습니다.
- Streams는 Stack 9.2 GA입니다. Streams Map은 Serverless preview이고 Stack에서는 쓸 수 없습니다. Data Set Quality는 beta, Dashboards API(dashboard를 코드로 관리)는 Stack 9.5 GA입니다. 근거는 본문에 적었습니다.
- 화면과 query 결과는 lab(Stack 9.5.5)에서 확인했습니다.
- 로컬 Elasticsearch 9.6.0 + Filebeat / Logstash 9.5.5 환경에서 송신 ID 대비 도착률과 수신 대비 ACK 비율도 두 차례 확인했습니다.

[수집 환경 구성 파일](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)
:::

[핵심 판단](#key-takeaway)

## 단계별 측정 지표

| 단계 | 처리량 | 적체, 실패 | 소스 |
| --- | --- | --- | --- |
| 소스 | 소스가 보낸 건수(가능한 경우) | | 소스 시스템 |
| Agent 입력 | 입력별 받은 이벤트(`filebeat_input.events_processed_total`) | UDP `filebeat_input.system_packet_drops`, `filebeat_input.receive_queue_length` | `metrics-elastic_agent.filebeat_input-*` |
| Agent 출력 | `beat.stats.libbeat.output.events.acked` | `pipeline.queue.filled.pct`(0에서 1 사이 비율), `pipeline.events.dropped`, `output.events.failed` | `metrics-elastic_agent.elastic_agent-*`(9.2 이후 Agent), `metrics-elastic_agent.filebeat-*`(이전 Agent) |
| Logstash | `logstash.pipeline.total.events.in`(counter), `logstash.pipeline.total.flow.input_throughput` | `total.flow.queue_backpressure`, `total.flow.worker_utilization`, DLQ | Logstash integration(`metrics-logstash.pipeline-*`) |
| Elasticsearch | data stream별 문서 증가, indexing rate | failure store 건수, `_ignored` 비율 | data stream 자체, Stack Monitoring |
| 지연 | `event.ingested` - `@timestamp` | | data stream 자체 |

Logstash integration의 pipeline data stream은 `logstash.pipeline.total.flow` 아래에 flow metrics(`input_throughput`, `worker_utilization`, `worker_concurrency`, `queue_backpressure`의 `current`, `last_1_minute`)를 수집합니다(elastic/integrations `logstash` 패키지 필드 정의 기준). flow metrics 자체는 Logstash node stats API가 제공합니다([Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)).

## 기본 제공 화면으로 되는 것

| 화면 | 보이는 것 | 한계 |
| --- | --- | --- |
| Fleet의 Agent 상세, `[Elastic Agent]` dashboard | Agent별 상태, CPU, 메모리, 입력과 출력 이벤트 | 수집 경로 전체가 아니라 Agent 단위 |
| Logstash integration dashboard | 노드, pipeline별 처리량, plugin별 시간, flow metrics | Agent로 수집한 지표는 Stack Monitoring UI와 같이 쓸 수 없음 |
| Stack Monitoring의 Logstash pipeline viewer | pipeline 구조와 plugin별 처리 시간 | Stack Monitoring 방식으로 수집할 때만 |
| Streams(9.2 GA) | data stream별 처리, 보존, Data quality 탭의 실패 문서와 오류 종류 | 수집기 단계는 보이지 않음 |
| Data Set Quality(beta) | data set별 degraded document 비율 | 실패해 저장되지 않은 문서는 failure store 쪽에서 봄 |

근거는 다음과 같습니다.

- Logstash integration 문서는 Agent로 수집하는 방식을 권하면서, 이 방식은 Kibana Stack Monitoring UI와 호환되지 않는다고 설명합니다(elastic/integrations `logstash` 패키지 README).
- Streams는 Stack 9.1 preview, 9.2 GA입니다([Streams](https://www.elastic.co/docs/solutions/observability/streams/streams)). Streams Map과 수집 전 처리, 라우팅 기능(sources, destinations)은 Serverless preview이고 Stack에서는 쓸 수 없습니다. 수집 전 처리는 private preview라 기본으로 켜져 있지 않습니다([Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)).
- Data Set Quality는 Stack, Serverless 모두 beta입니다([Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)).

![Elastic Agent의 Agent metrics dashboard 일부. 메모리 사용량, 최대 queue 사용률, 초당 ack 이벤트(성공, 실패), 문제 이벤트 패널이 보입니다.](../../../assets/ingest/ingest-agent-dashboard.jpg)

위 화면은 lab의 Agent 한 대(9.5.3)로 본 `[Elastic Agent] Agent metrics` dashboard입니다. Fleet의 Agent 상세에서 View more agent metrics로 열립니다. dashboard 안내 문구대로 Agent 한 대를 골라서 봐야 의미가 있습니다. 같은 패키지에는 `[Elastic Agent] UDP Input Metrics`, `TCP Input Metrics`처럼 입력 종류별 dashboard도 들어 있습니다(lab의 설치된 dashboard 목록으로 확인).
![Logstash integration의 Pipelines Overview dashboard. 고속 송신 구간에 Worker Utilization이 100% 가까이 오르고, Events received per second가 초당 4,500건 안팎까지 올라갑니다.](../../../assets/ingest/ingest-logstash-pipeline.jpg)

위 화면은 `[Metrics Logstash] Pipelines Overview` dashboard입니다. 23:16 무렵 Worker Utilization이 한 단계 오른 구간은 Logstash 한 대를 멈춰 남은 한 대가 두 배를 받은 때이고, 23:25 무렵의 봉우리는 고속 송신 구간입니다([03](../03-no-gap-ingest/#패턴-1-agent에서-logstash-여러-대로)). `worker_utilization`은 0에서 100 사이 백분율로 기록됩니다(lab 확인).

## 직접 만드는 흐름 dashboard

기본 화면으로는 "소스 → Agent → Logstash → Elasticsearch" 단계를 한 줄로 비교하기 어렵습니다. 그래서 단계별 지표를 같은 시간 축에 놓는 dashboard를 따로 만듭니다.

Lens의 차트 종류에는 흐름(sankey) 차트가 없습니다(Kibana 문서의 chart 목록 기준). 단계 비교는 같은 시간 축의 선 차트와 표로 구성합니다. 꼭 흐름 그림이 필요하면 Vega로 그릴 수 있지만, 유지 보수 비용이 커서 권하지 않습니다.

패널은 모두 ES|QL로 정의합니다. ES|QL 패널은 data view를 참조하지 않아서, dashboard를 환경 사이로 옮길 때 깨지지 않습니다([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code), Stack 9.5 GA).

### 패널 구성

| 위치 | 패널 | 종류 | 무엇을 보나 |
| --- | --- | --- | --- |
| 1행 | 단계별 처리량 | 선 차트(같은 축) | Agent acked, Logstash input throughput, Elasticsearch 문서 증가. 선 사이 간격이 벌어지는 구간 |
| 1행 | 수집 지연 p50, p95 | 선 차트 | 지연이 늘기 시작한 시점 |
| 2행 | Agent queue 사용률 상위 | 표 | queue가 차 있는 Agent와 component |
| 2행 | Logstash backpressure | 선 차트 | 출력 쪽이 받는 속도가 모자란 시점 |
| 3행 | UDP drop | 선 차트 | UDP 수신기별 `system_packet_drops` 증가분 |
| 3행 | 실패 문서 | 표 | data stream, 오류 종류별 failure store 건수 |
| 3행 | 출력 이상 징후 | 표 | Agent별 `duplicates`, `toomany`, `dropped` 증가분 |
| 4행 | 소스별 마지막 수신 | 표 | 기준 시간 이상 들어오지 않은 dataset, 호스트 |

### ES|QL 예시

아래 query는 패널 정의의 출발점입니다. 필드 이름은 integrations 패키지 정의로 확인했고, 모든 query를 lab(Stack 9.5.5, Agent 9.5.3과 9.5.4, Logstash 두 대의 compose 구성)에서 실행해 결과를 확인했습니다([`labs/ingest/compose/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)).

query를 쓰기 전에 알아 둘 점이 두 가지 있습니다(lab 확인).

- Agent 9.5.3의 self-monitoring 지표(`beat.stats.*`)는 `metrics-elastic_agent.elastic_agent-*`에 `component.id`별로 들어왔고, `metrics-elastic_agent.filebeat-*`는 만들어지지 않았습니다. 9.2부터 self-monitoring이 Agent 내장 OpenTelemetry Collector의 Beat receiver로 돌기 때문으로 봅니다([Elastic Agent as an OpenTelemetry Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)). 9.2 이전 Agent가 섞여 있으면 두 data stream을 같이 지정합니다.
- 이 data stream들은 time series(TSDS)이고 `acked` 같은 누적값은 `counter` 타입입니다. ES|QL은 counter 필드에 `MAX`, `MIN`을 허용하지 않습니다. 증가분은 `TS` 명령과 `INCREASE`로 셉니다(Stack 9.4부터 GA, [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)). `INCREASE`는 시계열마다 계산하므로 Agent 재시작으로 카운터가 0부터 다시 시작해도 증가분이 틀어지지 않습니다.

수집 지연 분포입니다.

```sql
FROM logs-*
| WHERE @timestamp >= NOW() - 6 hours AND event.ingested IS NOT NULL
| EVAL lag_s = DATE_DIFF("seconds", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(lag_s, 50), p95 = PERCENTILE(lag_s, 95) BY t = BUCKET(@timestamp, 5 minutes)
| SORT t
```

소스별 마지막 수신입니다.

```sql
FROM logs-*
| WHERE event.ingested >= NOW() - 1 day
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC
```

Agent 출력 처리량입니다. 5분마다 출력이 ack를 받은 이벤트 수를 셉니다.

```sql
TS metrics-elastic_agent.elastic_agent-*, metrics-elastic_agent.filebeat-*
| WHERE @timestamp >= NOW() - 6 hours
  AND NOT component.id LIKE "*monitoring*" AND NOT component.id LIKE "elasticsearch-*"
| STATS acked = SUM(INCREASE(beat.stats.libbeat.output.events.acked)) BY t = TBUCKET(5 minutes)
| SORT t
```

조건 두 개는 lab에서 숫자를 맞춰 보고 넣었습니다.

- `*monitoring*` component는 Agent 자체 지표와 로그를 보내는 몫이라 뺍니다.
- Elasticsearch 출력을 쓰는 Agent(9.5.4)는 같은 이벤트를 입력 component(`udp-default`)와 출력 component(`elasticsearch-default`) 양쪽에 같은 `acked` 값으로 보고했습니다. 둘 다 더하면 두 배가 됩니다. Logstash 출력으로 바꾸자 `elasticsearch-*` component는 나오지 않았습니다(lab 확인).

`INCREASE`는 구간 경계에 맞춰 값을 보정하므로 결과가 소수로 나옵니다. 초당 값이 필요하면 `RATE`를 씁니다. lab에서 같은 구간을 `TO_LONG`으로 바꿔 최댓값과 최솟값의 차이로 세 보면, 구간 사이에 걸친 증가분이 빠져 `INCREASE`보다 작게 나왔습니다.

Logstash 입력 건수입니다. `logstash.pipeline.total.events.in`은 counter이고, `in`이 ES|QL 예약어라 필드 이름을 backtick으로 감쌉니다. flow metrics는 `logstash.pipeline.total.flow` 아래에 있습니다(lab 9.5.5, `logstash` 패키지 2.11.3 확인).

```sql
TS metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS logstash_in = SUM(INCREASE(`logstash.pipeline.total.events.in`)) BY t = TBUCKET(5 minutes)
| SORT t
```

Logstash 노드별 worker 사용률과 backpressure입니다. 두 값은 gauge라 `FROM`과 `AVG`로 봅니다.

```sql
FROM metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS worker_util = AVG(logstash.pipeline.total.flow.worker_utilization.current),
        backpressure = AVG(logstash.pipeline.total.flow.queue_backpressure.current)
    BY t = BUCKET(@timestamp, 5 minutes), logstash.pipeline.host.name
| SORT t
```

![직접 만든 수집 흐름 dashboard. Agent 출력 ack, Logstash 입력, Elasticsearch 저장 세 선이 거의 겹쳐 움직이고, 아래에 수집 지연과 Agent queue 사용률 표가 있습니다.](../../../assets/ingest/ingest-flow-dashboard.jpg)

위 화면은 lab의 30분입니다. 세 선이 거의 겹칩니다. Logstash 한 대를 멈춘 5분에도 남은 한 대가 받아 선이 벌어지지 않았습니다. 그런데 같은 시간 순번으로 세어 보면 송신량의 13%가 UDP 구간에서 사라졌습니다([04](../04-syslog-udp/#lab에서-본-것)). 이 dashboard는 Agent가 받은 뒤의 구간만 보여 줍니다. 소스에서 Agent까지의 유실은 소스 쪽 건수와 대조해야 보입니다([05](../05-count-reconciliation/)).

Agent 출력의 이상 징후입니다. 정상이면 세 값 모두 0에 가깝습니다.

```sql
TS metrics-elastic_agent.elastic_agent-*, metrics-elastic_agent.filebeat-*
| WHERE @timestamp >= NOW() - 6 hours
  AND NOT component.id LIKE "*monitoring*" AND NOT component.id LIKE "elasticsearch-*"
| STATS dup = SUM(INCREASE(beat.stats.libbeat.output.events.duplicates)),
        too_many = SUM(INCREASE(beat.stats.libbeat.output.events.toomany)),
        dropped = SUM(INCREASE(beat.stats.libbeat.output.events.dropped)),
        acked = SUM(INCREASE(beat.stats.libbeat.output.events.acked))
  BY agent.name, component.id
| EVAL dup_pct = ROUND(dup * 100.0 / acked, 1)
| WHERE dup > 0 OR too_many > 0 OR dropped > 0
| SORT dropped DESC, dup_pct DESC
```

이 query는 아래 9.6.0 합성 데이터로 검증했습니다. 필드는 elastic_agent 패키지 2.9.6의 필드 정의에서 확인했습니다.

- `duplicates`가 늘면 같은 문서 ID를 다시 보낸 경로를 확인하세요. 재시도와 원본 재생 모두 같은 ID를 다시 만들 수 있습니다. 같은 시간의 출력 응답 지연과 재시도 기록, 송신 원장을 맞춰 보기 전에는 원인을 확정하지 마세요.
- `toomany`는 Elasticsearch가 429로 거절한 수입니다. 버리지 않고 다시 보내지만, 계속 생기면 클러스터 쓰기 용량이 모자란 것입니다.
- `dropped`는 Elasticsearch가 거부해 Agent가 버린 수입니다. failure store가 없는 data stream의 mapping 충돌이 여기로 옵니다([02](../02-where-to-parse/#처리-실패-후-문서의-경로)). beats는 failure store로 간 수를 `output.events.failure_store`로도 세지만, 패키지 2.9.6에는 이 필드 정의가 없습니다. failure store 건수는 위의 `::failures` query로 셉니다.

## 끊김 알림

| 알림 | 조건 | 만드는 방법 |
| --- | --- | --- |
| 소스 무수신 | dataset, 호스트별로 기준 시간 이상 새 문서 없음 | 위의 "소스별 마지막 수신" query로 ES\|QL rule |
| Agent queue 적체 | queue 사용률 90% 초과 | Agent 내장 규칙 "High pipeline queue" |
| Agent drop | drop 비율 5% 이상 | Agent 내장 규칙 "Dropped events" |
| Agent 출력 오류 | 분당 오류 6건 이상 | Agent 내장 규칙 "Output errors" |
| 실패 문서 | failure store 건수 증가 | `::failures` query로 ES\|QL rule |
| Agent가 버린 문서 | `output.events.dropped` 증가 | 위의 출력 이상 징후 query로 ES\|QL rule |
| UDP drop | `system_packet_drops` 증가 | ES\|QL rule |

Agent 내장 규칙은 9.2부터 GA이고, Agent를 설치하거나 업그레이드할 때 자동으로 만들어집니다. 기본은 꺼져 있고, 구독 등급에 따라 제공됩니다. 라이선스가 먼저 있어야 규칙이 만들어집니다([Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)).

소스 무수신 알림은 소스마다 정상 간격이 다릅니다. 몇 초마다 로그가 들어오는 방화벽과 하루에 몇 건 오는 배치 로그를 같은 기준으로 보면 알림이 너무 많아지거나 끊김을 놓칩니다. dataset별로 기준 시간을 따로 둡니다.

## dashboard를 코드로 관리하기

[Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)는 9.4에서 실험 단계였고 9.5에서 정식 출시되면서 호환성이 깨지는 변경이 있었습니다. 9.4에서 저장한 JSON은 대상 버전의 검증 환경에 먼저 적용하고 패널이 같은지 비교하세요. Terraform provider의 `elasticstack_kibana_dashboard` resource도 같은 API를 쓰지만 아직 technical preview입니다. ES|QL로 정의한 패널은 data view나 라이브러리 시각화를 참조하지 않아 환경 사이로 옮기기 쉽습니다([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)).

이 글의 dashboard는 [`labs/ingest/flow-dashboard/dashboard.json`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/flow-dashboard)에 있습니다. lab(9.5.5)에서 아래 요청으로 만들었습니다. `PUT`에 ID를 정해 주면 다시 보내도 같은 dashboard를 덮어씁니다.

```bash
curl -X PUT "$KIBANA_URL/api/dashboards/lab-ingest-flow" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d @dashboard.json
```

API로 만들 때 ES|QL 표 패널의 `type`은 `data_table`, 선 차트는 `xy`입니다. Logstash가 없는 환경에서는 P1-b, P4 패널이 `Unknown column` 오류를 표시합니다. 해당 data stream이 없으면 ES|QL이 필드를 찾지 못하기 때문입니다.

<span id="acked가-0이면-패널에-무엇이-보일까"></span>

## acked가 0일 때의 패널 표시

2026년 12월 18일 로컬 Elasticsearch 9.6.0에서 [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) query를 실행했습니다. 매회 새 시계열 데이터 스트림 두 개에 5개 시계열을 1분 간격으로 3점씩 넣었습니다. 누적 카운터의 시작값은 모두 10입니다.

| component | duplicates / toomany / dropped / acked 증가량 | 1차와 2차 dup_pct |
| --- | --- | --- |
| mixed | 3 / 2 / 1 / 100 | 3.0%, 3.0% |
| retry | 0 / 4 / 0 / 0 | null, null |

두 번 모두 정상 계열과 제외 조건에 걸린 두 계열은 나오지 않았습니다. 중복 비율은 `100 × Δduplicates ÷ Δacked`입니다. 값이 높으면 재전송과 ID 충돌을 확인하세요. `null`은 정상 0%로 표시하면 안 됩니다. 여기서는 성공이 없는데 거부가 4건이므로 `toomany`도 따로 경보에 넣어야 합니다.

`CASE(acked > 0, ROUND(dup * 100.0 / acked, 1), null)`로 분모를 검사해도 결과는 같았습니다. 원문과 CASE 순서로 실행한 서버 `took`은 715/96 ms, 48/49 ms였습니다. 실행 순서를 고정해 첫 실행 비용을 분리할 수 없습니다. 합성 카운터로 집계식을 검증했으며 Agent에서 실제 유실을 유발하지 않았습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [counters.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/counters.py) · [counter1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter1.json) · [counter2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter2.json)

## ACK가 전부 돌아와도 생기는 빈틈

독립형 Filebeat 9.5.5를 매번 새로 띄워 마지막 output `acked`를 UDP `received_events_total`로 나눴습니다. 직접 전송, Logstash 두 대, 한 대 중지 × 두 부하 × 두 회차 모두 100%였습니다. 반면 한 대 중지 시 8,000 EPS에서 송신 64,000건 대비 Elasticsearch 9.6.0 고유 ID 비율은 60.19% / 78.22%였습니다.

같은 조건에서 output `failed`는 각각 3,200이었고 500 EPS에서는 130 / 260이었지만 저부하에서 누락된 ID는 없었습니다. 재시도도 카운터에 남으므로 누적 실패 수를 영구 손실로 더하지 마세요. ACK 비율이 낮으면 출력 대기를, 높지만 도착률이 낮으면 수신 전후의 누락과 중복을 따로 표시하세요. 수신이 0이면 비율은 미정입니다.

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**입력과 처리량이 함께 떨어지면 증설 전에 송신량부터 확인하세요.**

송신량은 그대로인데 수신량만 줄었다면 전송 경로를, 수신량은 그대로인데 대기열이 늘었다면 출력 경로를 점검하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 수집 경로 전체를 한 화면에서 | ES\|QL 패널로 흐름 dashboard를 직접 만든다 |
| Logstash 지표 | Logstash integration(Agent 수집). Stack Monitoring UI가 꼭 필요하면 Stack Monitoring 방식 |
| 실패 문서 확인과 수정 | Streams Data quality 탭(9.2 이후) |
| 끊김을 바로 알기 | 소스 무수신 rule + Agent 내장 규칙 |

## 참고 문서

- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Monitoring Logstash](https://www.elastic.co/docs/reference/logstash/monitoring-logstash)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams), [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
