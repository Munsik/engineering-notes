---
title: "Elastic Agent에서 Elasticsearch까지 수집 지연을 보는 dashboard"
description: "수집 단계별 처리량과 적체, 지연을 같은 시간축에 놓습니다. 처음 차이가 생긴 구간을 소스 송신 기록과 대조해 소스의 전송 감소와 하위 단계 병목을 가려냅니다."
related:
  - ingest/05-count-reconciliation
  - detection/01-trustworthy-alerting
  - operations/05-slow-cluster
sidebar:
  label: 06. 흐름 dashboard
  order: 6
tags: [ingest, incidents]
measuredVersions: ["9.5.3", "9.5.4", "9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

수집기 입력량과 Elasticsearch 색인 처리량이 함께 줄었습니다. 수집기를 늘려야 할까요? 소스가 평소보다 적게 보내도 두 지표는 함께 내려갑니다. 먼저 같은 시간대에 소스가 몇 건을 성공적으로 보냈는지 송신 기록에서 확인하세요. 이 건수는 첫 번째 패널에 나오지 않습니다.

:::note[정정 · 2026년 12월 21일]
이전 화면 설명의 UDP 손실률과 손실 지점 추정은 당시 송수신 원본이 없어 철회했습니다. 아래의 UDP 수치는 별도로 남긴 송신 결과와 저장 ID에서 계산했습니다.
:::

:::note[기준]
- 2026년 12월 21일 무수신 조건, Agent 내장 알림과 Dashboards API를 다시 확인했습니다.
- Dashboards API는 Stack 9.5에서 정식 출시됐습니다.
- 패널 정의는 Stack 9.5.5 실습 자료입니다. 아래에서 설명하는 집계 간격과 필터는 저장한 JSON과 query 파일을 기준으로 합니다.
- Elasticsearch 9.6.0에서 합성한 송신·수신·저장 기록을 대조했습니다. Filebeat와 Logstash 9.5.5를 쓴 과거 UDP 시험의 ACK와 도착률은 별도 자료입니다.

[수집 환경 구성 파일](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)
:::

[핵심 판단](#key-takeaway)

## 단계별 측정 지표

| 단계 | 처리량 | 적체, 실패 | 소스 |
| --- | --- | --- | --- |
| 소스 | 소스가 보낸 건수(가능한 경우) | | 소스 시스템 |
| Agent 입력 | 입력별 처리 건수(`filebeat_input.events_processed_total`) | UDP `filebeat_input.system_packet_drops`, `filebeat_input.receive_queue_length` | `metrics-elastic_agent.filebeat_input-*` |
| Agent 출력 | `beat.stats.libbeat.output.events.acked` | `pipeline.queue.filled.pct`(0에서 1 사이 비율), `pipeline.events.dropped`, `output.events.failed` | `metrics-elastic_agent.elastic_agent-*`, `metrics-elastic_agent.filebeat-*` |
| Logstash | `logstash.pipeline.total.events.in`(counter), `logstash.pipeline.total.flow.input_throughput` | `total.flow.queue_backpressure`, `total.flow.worker_utilization`, DLQ | Logstash integration(`metrics-logstash.pipeline-*`) |
| Elasticsearch | data stream별 문서 증가, indexing rate | failure store 건수, `_ignored` 비율 | data stream 자체, Stack Monitoring |
| 지연 | `event.ingested` - `@timestamp` | | data stream 자체 |

[Logstash integration의 pipeline 필드](https://www.elastic.co/docs/reference/integrations/logstash)에서 `logstash.pipeline.total.flow` 아래의 `input_throughput`, `worker_utilization`, `worker_concurrency`, `queue_backpressure`를 찾으세요. 각각 현재 값(`current`)과 최근 1분 값(`last_1_minute`)이 있습니다.

## 기본 제공 화면으로 되는 것

| 화면 | 보이는 것 | 한계 |
| --- | --- | --- |
| Fleet의 Agent 상세, `[Elastic Agent]` dashboard | Agent별 상태, CPU, 메모리, 입력과 출력 이벤트 | 수집 경로 전체가 아니라 Agent 단위 |
| Logstash integration dashboard | 노드, pipeline별 처리량, plugin별 시간, flow metrics | `Metrics (Elastic Agent)`로 모은 지표는 Stack Monitoring UI에 표시되지 않음 |
| Stack Monitoring의 Logstash pipeline viewer | pipeline 구조와 plugin별 처리 시간 | Stack Monitoring 방식으로 수집할 때만 |
| Streams(9.2 GA) | data stream별 처리, 보존, Data quality 탭의 실패 문서와 오류 종류 | 수집기 단계는 보이지 않음 |
| Data Set Quality(beta) | data set별 degraded document 비율 | 실패해 저장되지 않은 문서는 failure store 쪽에서 봄 |

화면을 고를 때는 수집 방식과 실패 기록이 남는 조건을 확인하세요.

- [Logstash integration 2.11.3](https://www.elastic.co/docs/reference/integrations/logstash)은 Basic에서 사용할 수 있습니다. 위 표의 integration dashboard에는 `Metrics (Elastic Agent)`를 선택하세요. Kibana의 Stack Monitoring UI가 필요하면 이 옵션을 끄고 `Metrics (Stack Monitoring)`을 선택하세요.
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams)에서 실패 문서가 보이지 않으면 해당 data stream의 [failure store 설정과 조회 권한](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality)을 확인하세요. [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)는 Stack 9.1부터 정식 지원합니다. 켜 두어도 과부하로 거절된 요청이나 문서 버전 충돌은 여기에 남지 않습니다. 전송 측의 쓰기 응답을 확인하세요.
- [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)는 Stack과 Serverless 모두 베타입니다. 이 화면에서 실패 문서를 Discover로 바로 여는 기능은 Serverless에서만 지원합니다. [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)은 Serverless 미리보기 기능으로 이 예제에서는 쓰지 않습니다.

Fleet의 Agent 상세에서 `View more agent metrics`를 열고 `[Elastic Agent] Agent metrics`에서 한 대를 선택하세요. elastic_agent 2.9.6에는 UDP·TCP 입력별 dashboard도 있습니다. 송신과 저장 사이에서 처음 수치가 달라진 지점을 찾을 때는 다음 순서로 좁혀 보세요.

| 확인 위치 | 같은 구간에서 비교할 값 | 추가로 필요한 기록 |
| --- | --- | --- |
| Agent 한 대 | 입력 건수와 출력 ACK, 큐 사용률 | 해당 소스의 송신 성공 목록 |
| `[Metrics Logstash] Pipelines Overview` | 노드별 입력량과 worker 사용률 | 같은 노드와 pipeline의 평소 값 |
| Elasticsearch | 저장 문서 수와 수집 지연 | 같은 송신 구간의 고유 ID |

[Logstash 한 대가 멈췄을 때](../03-no-gap-ingest/#패턴-1-agent에서-logstash-여러-대로) 다른 노드가 처리한 입력이 늘었는지 같은 구간에서 비교하세요. worker 사용률만으로는 어느 노드에 몇 건이 더 들어왔는지 알 수 없습니다.

## 직접 만드는 흐름 dashboard

첫 번째 패널(P1)에서 세 선이 처음 벌어진 시각을 찾으세요. 예제 query는 여러 소스의 건수를 합칩니다. 한 소스의 감소가 다른 소스의 증가에 가려지지 않도록 각 단계에서 같은 소스와 경로를 구분할 수 있는지 먼저 확인하세요. 여러 소스가 하나의 출력 카운터를 공유한다면 그 합계로 개별 소스의 누락 건수를 계산할 수 없습니다.

이 예제의 ES|QL 패널은 data view ID에 의존하지 않습니다. [다른 환경으로 옮긴 뒤](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)에는 대상 index 이름과 필드 타입, 읽기 권한이 query와 맞는지 확인하세요.

### 패널 구성

아래 표는 [배포용 JSON](https://github.com/Munsik/engineering-notes/blob/main/labs/ingest/flow-dashboard/dashboard.json)의 정의입니다. `panels.esql`을 따로 실행할 때는 세 곳을 맞추세요. 출력 이상 징후 표는 별도로 추가하는 예시입니다.

| 패널 | 배포용 JSON | `panels.esql` |
| --- | --- | --- |
| P1 단계별 처리량 | 2분 단위 | 5분 단위 |
| P3 Agent 큐 | `*monitoring*` component 제외, query에 15분 제한 없음 | 최근 15분, 해당 component 제외 조건 없음 |
| P5 UDP | 1분 단위 | 5분 단위 |

먼저 같은 조회 구간과 component를 선택하세요. 같은 양이 들어와도 5분 합계와 1분 합계를 그대로 비교하면 차이가 생깁니다.

| 위치 | 패널 | 확인할 내용 |
| --- | --- | --- |
| 1행 | P1 단계별 처리량 | Agent ACK와 Logstash `events.in`의 증가량, `event.ingested` 기준 저장 문서 수 |
| 2행 | P2 수집 지연 | 이벤트 발생 시각별 지연의 p50과 p95(초) |
| 2행 | P3 Agent 큐 | 조회 기간 중 최대 사용률이 높은 Agent와 component 조합 20개까지 |
| 3행 | P4 Logstash | 노드별 worker 사용률. query가 계산한 backpressure는 차트에 표시되지 않음 |
| 3행 | P5 UDP | Agent별 `system_packet_drops`의 1분 증가량 |
| 4행 | P6 실패 문서 | `document.index`와 오류 유형별 failure store 건수 |
| 4행 | P7 마지막 수신 | 마지막 수신 후 15분 이상 지난 dataset과 호스트 조합 |

[Logstash의 초당 입력량](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)(`input_throughput`)에는 큐에 들어가기를 기다리는 이벤트도 포함됩니다. P1에서 저장 완료 건수로 읽지 마세요. [Filebeat UDP 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)은 `system_packet_drops`를 Linux 전용 gauge로 설명합니다. P5를 옮길 때는 대상 data stream에서 이 필드가 [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)에 필요한 counter로 설정됐는지 확인하세요.

### ES|QL 예시

아래 query는 [실습 환경](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)의 패널을 응용한 예입니다. Stack 9.5.5에서 Agent 9.5.3과 9.5.4, Logstash 두 대를 사용했습니다. 설치한 패키지에서 필드 이름과 타입을 확인하세요.

먼저 지표가 들어오는 위치와 query가 읽는 범위를 확인하세요.

- [Agent 9.2](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)에서 Elasticsearch 출력으로 자체 모니터링 데이터를 보낼 때는 기본으로 내장 OpenTelemetry Collector를 사용합니다. [elastic_agent 패키지](https://www.elastic.co/docs/reference/integrations/elastic_agent) 2.9.6은 `beat.stats.*` 필드를 `elastic_agent.elastic_agent`와 `elastic_agent.filebeat` 두 데이터셋에 정의합니다. 아래 예제도 두 패턴을 함께 조회합니다. 사용 중인 버전과 출력별로 어느 데이터셋과 `component.id`에 지표가 기록되는지 확인하세요.
- [`TS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts)와 [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)는 Stack 9.4에서 정식 출시됐습니다. `TS`에서 와일드카드를 쓰면 이름이 맞아도 `time_series` 모드가 아닌 index는 결과에서 빠집니다. 대상 index가 모두 포함됐는지 확인한 뒤 누적 카운터 `acked`의 구간별 증가량을 추정하세요. 재시작 전후에 표본이 빠졌다면 송신 원장과 대조하세요.

P2는 이벤트 발생 시각(`@timestamp`)으로 묶어 지연 분포를 구합니다. 뒤늦게 저장된 문서는 P1의 저장 선에는 수집 시각(`event.ingested`)에, P2에는 원래 발생 시각에 반영됩니다. 아직 도착하지 않은 이벤트는 지연 계산에서 빠지므로 p95가 낮아도 무수신 여부는 P7에서 따로 확인하세요.

```sql
FROM logs-*
| WHERE @timestamp >= NOW() - 6 hours AND event.ingested IS NOT NULL
| EVAL lag_s = DATE_DIFF("seconds", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(lag_s, 50), p95 = PERCENTILE(lag_s, 95) BY t = BUCKET(@timestamp, 5 minutes)
| SORT t
```

아래 표에는 최근 하루 안에 수신 기록이 있고 마지막 수신 뒤 15분 이상 지난 소스가 나옵니다. [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where)가 먼저 행을 거르고 [STATS](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by)가 남은 행을 묶습니다. 하루 넘게 조용하거나 `event.ingested`가 모두 빠진 소스는 표에 나타나지 않습니다. 빈 표로 정상 여부를 판단하지 마세요. 등록된 소스 목록과 별도로 대조하고, 수신 시각을 알 수 없는 경우는 따로 표시하세요.

배포용 JSON과 `panels.esql`의 P7에는 조회 시작 시각만 있습니다. [Elasticsearch 9.6.0 Trial에서 두 번](https://github.com/Munsik/engineering-notes/tree/baaf0c192708fdf424704bec0463ae8ab88dbf1e/labs/editorial-103/clock-and-arrays) 같은 호스트와 dataset에 관측 시각보다 15분 이른 기록과 1초 늦은 기록을 넣었습니다. 두 번 모두 `MAX`가 미래 시각을 골라 무수신 표에서 이 소스가 빠졌습니다. 아래처럼 관측 시각까지로 제한하자 15분 행이 다시 나타났습니다. 실제 패널의 시간 필터도 확인하세요. 미래 시각은 따로 조회해 수집 서버의 시계와 대조하세요.

```sql
FROM logs-*
| WHERE event.ingested >= NOW() - 1 day AND event.ingested <= NOW()
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC
```

아래 query는 P1의 Agent 선에 쓸 [출력 대상이 확인 응답(ACK)을 보낸 이벤트 수](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs)를 5분 단위로 추정합니다. Logstash가 응답했다면 Elasticsearch 저장 여부는 따로 확인하세요. UDP 수신량은 [Filebeat 입력](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)의 `received_events_total`에서 같은 구간의 증가량을 확인하세요.

```sql
TS metrics-elastic_agent.elastic_agent-*, metrics-elastic_agent.filebeat-*
| WHERE @timestamp >= NOW() - 6 hours
  AND NOT component.id LIKE "*monitoring*" AND NOT component.id LIKE "elasticsearch-*"
| STATS acked = SUM(INCREASE(beat.stats.libbeat.output.events.acked)) BY t = TBUCKET(5 minutes)
| SORT t
```

두 제외 조건은 대상 환경에 맞춰 확인하세요.

- `*monitoring*`은 Agent 자체 지표와 로그를 내보내는 component를 빼기 위한 조건입니다.
- 예제는 `elasticsearch-*`도 제외합니다. `udp-default`와 `elasticsearch-default`가 같은 이벤트의 ACK를 각각 센다면 두 값을 더할 때 중복됩니다. 한쪽에만 값이 있으면 이 조건이 필요한 기록을 숨길 수 있습니다. 먼저 component별로 출력 대상과 집계하는 이벤트가 같은지 확인하세요. 건수가 같다는 사실만으로 중복 여부를 판단할 수는 없습니다.

`INCREASE`는 double을 반환해 소수가 나올 수 있습니다. 초당 값이 필요하면 `RATE`를 씁니다. 실습 메모에 적힌 component별 중복과 `TO_LONG`을 사용한 계산의 차이는 원응답이 없어 이 필터의 적용 근거로 삼지 않습니다.

Logstash 입력 건수입니다. `logstash.pipeline.total.events.in`은 counter이고, `in`이 ES|QL 예약어라 필드 이름을 backtick으로 감쌉니다. flow metrics는 `logstash.pipeline.total.flow` 아래에 있습니다(lab 9.5.5, `logstash` 패키지 2.11.3 확인).

```sql
TS metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS logstash_in = SUM(INCREASE(`logstash.pipeline.total.events.in`)) BY t = TBUCKET(5 minutes)
| SORT t
```

P4는 호스트별로 5분 동안의 worker 사용률과 입력이 큐에 이벤트를 넣으려 시도한 시간(`queue_backpressure`)을 평균냅니다. 차트에는 사용률만 표시됩니다.

한 호스트에서 여러 pipeline이 실행되면 이 평균에 다른 pipeline의 표본도 섞입니다. pipeline별로 나눠 보려면 아래 query의 `BY` 끝에 `, logstash.pipeline.name`을 추가하세요. [같은 pipeline의 평소 값](https://www.elastic.co/docs/reference/logstash/tuning-logstash)보다 `queue_backpressure`가 계속 오르면 해당 pipeline의 필터와 출력부터 점검하세요.

```sql
FROM metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS worker_util = AVG(logstash.pipeline.total.flow.worker_utilization.current),
        backpressure = AVG(logstash.pipeline.total.flow.queue_backpressure.current)
    BY t = BUCKET(@timestamp, 5 minutes), logstash.pipeline.host.name
| SORT t
```

P1에서 세 선이 겹쳐도 Agent에 오기 전의 누락은 드러나지 않을 수 있습니다. [UDP 수신 기록](../04-syslog-udp/#lab에서-본-것)을 확인하고 [송신 성공 ID와 저장 ID](../05-count-reconciliation/)를 같은 구간에서 대조하세요.

[합성 기록의 비교 계획과 두 회차 원본](https://github.com/Munsik/engineering-notes/tree/6d8116d696bc628930bd8c7a2afa99cd7861e358/labs/editorial-103/keys-and-senders)에서 첫 1분은 송신·수신·저장 모두 4건입니다. 다음 1분은 수신과 저장이 각각 2건으로 줄었습니다. 두 경우를 구분하는 값은 송신 성공 건수입니다.

| 두 번째 분의 송신 성공 ID | 처음 확인한 수신 ID와 저장 ID | 저장소에서 찾지 못한 송신 ID | 다음 확인 때 남은 미확인 ID |
| --- | --- | --- | --- |
| 1, 2 | 1, 2 | 없음 | 없음 |
| 1, 2, 3, 4 | 1, 2 | 3, 4 | 없음 |

두 번 모두 새 Elasticsearch 9.6.0 Trial 단일 노드에서 ES|QL로 각 시점까지의 기록을 읽었습니다. 매 분 순번을 새로 매겼으므로 송신 구간과 순번을 함께 비교했습니다. 두 번째 경우에는 3번과 4번의 수신·저장 기록이 다음 조회에 보이도록 입력했습니다. 두 회차 모두 예상과 같았습니다. 응답이 일부만 오거나 송신 구간을 구분하지 못하면 대조를 중단하세요. 이 사례는 실제 전송 지연이나 증설 효과를 측정하지 않습니다.

다음 query는 Agent 출력에서 중복, 과다 요청, 폐기 중 하나라도 증가한 경우를 보여 줍니다. Elasticsearch로 직접 보낼 때는 아래 해석을 적용하세요. Logstash를 거친다면 Elasticsearch의 쓰기 응답은 Logstash 출력에서 확인하세요.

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
- `toomany`가 늘면 같은 시간대에 HTTP 429 응답이 있었는지 확인하세요. [거절 사유](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)와 쓰기 대기열, 색인 부하를 대조한 뒤 처리 용량을 늘릴지 결정하세요.
- `dropped`는 재시도할 수 없는 오류로 Agent가 전송을 포기한 이벤트 수입니다. failure store가 없는 data stream에 직접 쓸 때 생긴 mapping 충돌이 한 예입니다([02](../02-where-to-parse/#처리-실패-후-문서의-경로)). beats는 failure store로 간 수를 `output.events.failure_store`로도 세지만, 패키지 2.9.6에는 이 필드 정의가 없습니다. failure store 건수는 패널 정의 파일의 `::failures` query로 셉니다.

수신 시각이 빠지면 어떤 일이 생길까요? [별도 합성 시험](https://github.com/Munsik/engineering-notes/tree/9c86b0f0067b5e6ea42123b8637f2a9cf3454768/labs/editorial-103/objects-and-receipts)에서 같은 dataset의 호스트 A와 B에 각각 08:44와 08:59 UTC에 도착한 문서 두 건을 배정했습니다. 관측 시각은 09:00 UTC입니다. 위 예제처럼 하루 전부터 관측 시각까지로 제한하고 15분 이상 조용한 호스트를 찾았습니다. 실제 dashboard 필터와 알림 실행은 시험하지 않았습니다.

| B 문서에서 바꾼 값 | B 전체 / 유효한 수신 시각 | 표에 나온 호스트 | B의 무수신 판단 |
| --- | --- | --- | --- |
| 두 시각 유지 | 2 / 2 | 없음 | 기준 미만 |
| 08:59만 비움 | 2 / 1 | B, 16분 | 미확인 |
| 둘 다 비움 | 2 / 0 | 없음 | 미확인 |
| 두 시각 복원 | 2 / 2 | 없음 | 기준 미만 |

자체 관리형 Elasticsearch 9.6.0 Trial의 두 회차 모두 예상대로 두 번째 단계에서만 B가 나왔습니다. 송신 구간의 문서를 ID로 모을 수 있다면 수신 시각으로 거르기 전에 호스트별 `COUNT(*)`와 `COUNT(event.ingested)`를 비교하세요. 문서마다 수신 시각이 하나여야 하는데 두 수가 다르면 시각을 기록하는 단계부터 점검하세요. 문서 자체가 없는 소스는 별도 등록 목록이 필요합니다.

## 끊김 알림

[같은 합성 입력으로 P7을 두 번 실행했습니다](https://github.com/Munsik/engineering-notes/tree/4082cfa8d1cd5db7f245c0f2c23eb53931a65f6e/labs/editorial-103/visibility). 관측 시각을 고정하고 index를 시험용으로 바꿨습니다. 최근 하루를 조회하면 마지막 수신이 15분 전이거나 정확히 하루 전인 두 대상이 표시됩니다. 하루보다 1초 더 오래된 대상은 이틀로 넓혀야 나타납니다. 한 번도 수신하지 않은 대상은 두 조회에서 모두 빠졌습니다. 등록 목록과 대조하세요.

한 호스트가 두 데이터셋을 보낸다면 어떻게 될까요? [별도 시험](https://github.com/Munsik/engineering-notes/tree/b7b9c79ae4aa55d10c129bb453689c947e81e0a3/labs/editorial-103/window-and-forecast)에서 호스트 h의 a는 15분 전, b는 1분 전에 마지막으로 들어왔습니다. 호스트로만 묶으면 표가 비었고 데이터셋까지 나누면 a가 보였습니다. a의 수신 기록을 1분 전으로 추가하자 표가 다시 비었습니다. 두 번 모두 같았습니다. 이때도 그 사이에 빠진 이벤트가 있는지는 송신 ID로 확인해야 합니다.

배포용 JSON의 기본 조회 기간은 6시간입니다. P7의 하루 조건을 확인할 때 [전체 화면과 패널의 시간 범위](https://www.elastic.co/docs/explore-analyze/dashboards/using)가 대상 문서를 먼저 걸러내는지도 확인하세요. 등록 목록을 `data_stream.dataset`과 `host.name`으로 대조할 때는 **15분 필터를 적용하기 전**의 마지막 수신 목록을 쓰세요. 필터를 적용한 표에서는 방금 들어온 소스도 빠집니다.

[Elasticsearch 9.6.0 Basic에서 지점별로 나눠 확인했습니다](https://github.com/Munsik/engineering-notes/tree/a2fb0439fd4ca3c4fd619920239e9d62b203016e/labs/editorial-103/basic-and-silence). 같은 호스트 이름과 데이터셋을 쓰는 지점 A와 B의 마지막 수신은 각각 15분 전과 14분 59초 전입니다. 두 지점을 묶으면 B의 시각만 남아 표가 비었습니다. 로그와 등록 목록에 공통으로 있는 지점 ID(`site`)를 `BY`에 추가했습니다. **15분 이상 무수신인 지점은 두 번 모두 A 한 곳이었습니다.** B는 기준에 1초 모자랐습니다.

A에 관측 시각 1초 전의 기록을 추가하자 두 번 모두 표가 다시 비었습니다. 수신 기록이 전혀 없는 등록 지점 C는 처음부터 끝까지 보이지 않았습니다. A의 수신이 재개돼도 C는 미확인으로 남기세요. 지점 ID가 없다면 어느 지점이 조용한지도 확정할 수 없습니다. 시험 응답에는 기본 1,000행 제한 경고도 있었습니다. 지점이 많다면 결과가 잘리지 않았는지 확인한 뒤 등록 목록과 대조하세요.

| 알림 | 조건 | 만드는 방법 |
| --- | --- | --- |
| 소스 무수신 | 예시에서는 마지막 수신 후 15분 이상 | 최근 하루의 수신 기록을 조회하고, 기록이 전혀 없는 대상은 등록 목록과 대조 |
| Agent queue 적체 | Agent와 component별 최대 큐 사용률 90% 초과 | Agent 내장 규칙 "High pipeline queue" |
| Agent drop | 확인 응답 건수 대비 폐기 건수 5% 이상 | Agent 내장 규칙 "Dropped events" |
| Agent 출력 오류 | 분당 오류 6건 이상 | Agent 내장 규칙 "Output errors" |
| 실패 문서 | failure store 건수 증가 | `::failures` query로 ES\|QL rule |
| Agent가 버린 문서 | `output.events.dropped` 증가 | 출력 이상 징후 query의 마지막 필터를 `WHERE dropped > 0`으로 변경 |
| UDP drop | `system_packet_drops` 증가 | ES\|QL rule |

[Elastic Agent integration 2.9.8](https://www.elastic.co/docs/reference/integrations/elastic_agent)의 Basic 표시는 지표 패키지에 적용됩니다. [Agent 내장 알림](https://www.elastic.co/docs/reference/fleet/alert-templates)은 Stack 9.2부터 정식 지원하며 별도 구독 조건이 있습니다. Agent를 설치하거나 업그레이드하기 전에 해당 기능이 포함된 구독 또는 평가판이 있어야 합니다. 위 세 규칙은 이때 자동으로 생성되며 기본값은 꺼짐입니다. Kibana에서 규칙을 찾아 활성화하고 실행 결과까지 확인하세요.

소스 무수신 알림은 소스마다 정상 간격이 다릅니다. 몇 초마다 로그가 들어오는 방화벽과 하루에 몇 건 오는 배치 로그를 같은 기준으로 보면 알림이 너무 많아지거나 끊김을 놓칩니다. dataset별로 기준 시간을 따로 둡니다.

예를 들어 10시에 방화벽의 마지막 수신 시각을 확인할 수 없다면 수집 완료 판정을 보류합니다. 인계 기록에 해당 소스와 미확인 구간, 담당자, 다음 점검 시각(예시로 10시 15분)을 남기세요. 담당자는 같은 송신 구간의 ID를 다시 대조하고 늦게 도착한 건과 여전히 빠진 건을 구분합니다.

## dashboard를 코드로 관리하기

[Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards)는 Stack 9.4에서 실험 단계였고 9.5에서 정식 출시되면서 breaking change가 있었습니다. Serverless에서도 정식 출시됐고, 2026년 7월 13일에 breaking change가 적용됐습니다. 이전 JSON은 검증 환경에서 대상 버전에 먼저 적용한 뒤 [패널과 참조 대상](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)을 비교하세요.

이 글의 dashboard는 [`labs/ingest/flow-dashboard/dashboard.json`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/flow-dashboard)에 있습니다. lab(9.5.5)에서 아래 요청으로 만들었습니다. [같은 ID에 다시 `PUT`](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard)하면 요청에 빠진 패널은 삭제됩니다. 일부만 고칠 때는 먼저 `GET /api/dashboards/{id}`로 현재 정의를 받아 수정한 뒤 전체를 보내세요.

```bash
curl -X PUT "$KIBANA_URL/api/dashboards/lab-ingest-flow" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d @dashboard.json
```

예제 JSON에서 ES|QL 표의 `type`은 `data_table`, 선 차트는 `xy`입니다. Logstash 지표를 수집하지 않는다면 P1-b와 P4에서 참조하는 필드를 확인하고 쓰지 않는 패널은 배포용 복사본에서 빼세요.

<span id="acked가-0이면-패널에-무엇이-보일까"></span>

## acked가 0일 때의 패널 표시

2026년 12월 18일 로컬 Elasticsearch 9.6.0에서 [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) query를 실행했습니다. 매회 새 시계열 data stream 두 개에 5개 시계열을 1분 간격으로 3점씩 넣었습니다. 누적 카운터의 시작값은 모두 10입니다.

| component | duplicates / toomany / dropped / acked 증가량 | 1차와 2차 dup_pct |
| --- | --- | --- |
| mixed | 3 / 2 / 1 / 100 | 3.0%, 3.0% |
| retry | 0 / 4 / 0 / 0 | null, null |

두 번 모두 정상 계열과 제외 조건에 걸린 두 계열은 나오지 않았습니다. 중복 비율은 `100 × Δduplicates ÷ Δacked`입니다. 값이 높으면 재전송과 ID 충돌을 확인하세요. `null`은 정상 0%로 표시하면 안 됩니다. 여기서는 성공이 없는데 거부가 4건이므로 `toomany`도 따로 경보에 넣어야 합니다.

분모가 양수일 때만 나누는 `CASE(acked > 0, ROUND(dup * 100.0 / acked, 1), null)`도 두 번 모두 같은 행을 반환했습니다. 합성 카운터로 계산한 값이라 실제 Agent 유실이나 패널 렌더링, query 속도에 대한 근거로 쓰지 않습니다.

[환경·재현 절차·계산식](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [counters.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/counters.py) · [counter1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter1.json) · [counter2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter2.json)

## ACK가 전부 돌아와도 생기는 빈틈

과거 UDP 시험의 마지막 표본에서 두 비율의 분모를 따로 확인해 보겠습니다. 독립형 Filebeat 9.5.5를 매번 새로 띄워 마지막 출력 확인 건수(`acked`)를 UDP [수신 건수](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)(`received_events_total`)로 나눴습니다. 직접 전송, Logstash 두 대 경유, 그중 한 대 중지의 세 경로를 두 부하에서 각각 두 번 시험했습니다. 총 12회 모두 ACK 비율이 100%였습니다.

목표 전송률이 초당 8,000건인 두 회차에서는 송신 프로세스를 시작하고 세 번째 표본을 읽기 직전에 Logstash 한 대에 종료를 요청했습니다. 종료 완료 시각은 기록에 없습니다. 마지막 표본은 시험 시작 약 13.36초와 12.29초 뒤였습니다. 회차별 도착률은 이후 Elasticsearch 9.6.0에서 찾은 고유 송신 ID 수를 송신에 성공한 64,000개로 나눈 값입니다.

| 회차 | 수신과 ACK 각각 | 저장 문서 | 고유 ID | 도착률 |
| --- | --- | --- | --- | --- |
| 1 | 38,520 | 40,120 | 38,520 | 60.19% |
| 2 | 50,063 | 51,663 | 50,063 | 78.22% |

두 번 모두 Filebeat가 Logstash로 보낸 출력의 마지막 `duplicates` 값은 0이었습니다. 그런데 [저장된 송신 ID 목록](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)을 세어 보니 매회 1,600개 ID가 각각 두 번씩 나왔습니다. 1차 송신 건수에서 저장 문서 수를 빼면 23,880건 차이지만 실제로 그때까지 찾지 못한 ID는 25,480개였습니다.

두 회차의 도착률 차이는 고유 ID 수로 계산하면 `(50,063 − 38,520) ÷ 64,000 × 100`으로 18.04%p입니다. 이 수치만으로 누락 지점을 특정할 수 없습니다.

[Filebeat 출력](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs)의 `failed`는 두 번 모두 3,200이었습니다. 같은 경로에서 초당 500건을 보냈을 때도 각각 130과 260이었지만 두 번 모두 모든 ID를 찾았습니다. 실패한 전송은 재시도될 수 있으므로 누락 건수에 더하지 마세요. 수신이 0이면 ACK 비율은 미정입니다. 수신 대비 ACK가 낮으면 출력 대기를 확인하고, ACK 비율이 높아도 도착률이 낮으면 송신·수신·저장 기록을 대조하세요.

이 기록에서 얻을 수 있는 판단은 두 비율이 서로 다른 질문에 답한다는 것입니다. 마지막 표본의 ACK는 수신한 건수와 비교하고, 누락을 조사할 때는 소스가 보낸 원래 구간의 ID를 다시 찾으세요. 두 번의 관측으로 일반적인 손실률이나 증설 기준을 정할 수 없습니다.

[핵심 판단](#key-takeaway)

[환경과 재현 방법](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## 판단 기준

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">핵심 판단</p>

**수집기 입력량과 Elasticsearch 색인 처리량이 함께 줄면 수집기 증설을 보류하고 같은 구간의 소스 송신 성공 건수부터 확인하세요.**

송신량도 줄었다면 소스의 작업 일정을 확인하세요. 송신량은 그대로인데 수신량이 줄었다면 전송 경로와 수집기 입력을 점검하세요. 수신량이 유지되는데 큐가 계속 차오르면 출력 대상을 먼저 확인하세요. 같은 부하에서 전송 경로와 출력에 여유가 있는데도 수집기 입력이 반복해서 포화될 때 증설을 다시 검토하세요.

합성 예제에서 수신과 저장이 4건에서 2건으로 줄었습니다. 송신도 2건으로 줄었다면 두 건 모두 저장됐습니다. 송신이 4건이었다면 3번과 4번은 다음 확인 때에야 보였습니다. 무수신 표가 비어도 당직자는 등록 소스별 마지막 수신 시각을 확인하고 원래 송신 구간의 ID를 저장된 ID와 대조하세요. 송신 기록이 없거나 저장소에서 찾지 못한 ID가 남으면 완료 판단을 보류하세요. 담당자와 다음 확인 시각을 남기고, 재점검 때 늦게 도착한 ID와 여전히 빠진 ID를 구분하세요.

</aside>

| 상황 | 권장 |
| --- | --- |
| 수집 경로 전체를 한 화면에서 | ES\|QL 패널로 흐름 dashboard를 직접 만든다 |
| Logstash 지표 | Logstash integration(Agent 수집). Stack Monitoring UI가 꼭 필요하면 Stack Monitoring 방식 |
| 실패 문서 확인과 수정 | Streams Data quality 탭(9.2 이후) |
| 무수신 조사 | 소스별 수신 주기에 맞춘 규칙과 Agent 내장 규칙을 확인하고 등록 목록과 대조한다 |

## 참고 문서

- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Monitoring Logstash](https://www.elastic.co/docs/reference/logstash/monitoring-logstash)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams), [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
