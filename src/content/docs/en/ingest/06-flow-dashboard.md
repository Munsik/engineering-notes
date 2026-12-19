---
title: "A dashboard for ingestion lag from Elastic Agent to Elasticsearch"
description: "Plot throughput, backlog and latency on one timeline. The first divergence helps distinguish a drop at the source from a downstream bottleneck."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 06. Flow dashboard
  order: 6
---

When ingest drops, the first question is always "where is it stuck?"
The fix is completely different depending on whether the source sent less, Agent could not read it, Logstash fell behind or Elasticsearch rejected it. But the metrics for each stage are scattered across different screens, which makes them hard to compare at a glance.
This article first looks at how far the built-in screens go, then builds a flow dashboard that puts every stage's metrics on one screen, plus alerts for gaps.

:::note[Scope]
- Kibana, Fleet and Logstash 9.x. The official documentation was rechecked in November 2026.
- Streams is GA in Stack 9.2. Streams Map is preview on Serverless and not available on Stack. Data Set Quality is beta, and the Dashboards API (managing dashboards as code) is GA in Stack 9.5. The sources are in the text.
- Screens and query results were checked in the lab (Stack 9.5.5).
- Follow-up on Elasticsearch 9.6.0 + Filebeat / Logstash 9.5.5 (local) covered delivery by sender ID and ACK coverage at the receiver.
:::

[Key takeaway](#key-takeaway)

## Metrics for each stage

| Stage | Throughput | Backlog, failures | Source |
| --- | --- | --- | --- |
| Source | Count sent by the source (where available) | | The source system |
| Agent input | Events received per input (`filebeat_input.events_processed_total`) | UDP `filebeat_input.system_packet_drops`, `filebeat_input.receive_queue_length` | `metrics-elastic_agent.filebeat_input-*` |
| Agent output | `beat.stats.libbeat.output.events.acked` | `pipeline.queue.filled.pct` (a ratio between 0 and 1), `pipeline.events.dropped`, `output.events.failed` | `metrics-elastic_agent.elastic_agent-*` (Agent 9.2 and later), `metrics-elastic_agent.filebeat-*` (earlier Agents) |
| Logstash | `logstash.pipeline.total.events.in` (counter), `logstash.pipeline.total.flow.input_throughput` | `total.flow.queue_backpressure`, `total.flow.worker_utilization`, DLQ | Logstash integration (`metrics-logstash.pipeline-*`) |
| Elasticsearch | Document growth per data stream, indexing rate | Failure store count, `_ignored` rate | The data stream itself, Stack Monitoring |
| Delay | `event.ingested` - `@timestamp` | | The data stream itself |

The pipeline data stream of the Logstash integration collects flow metrics under `logstash.pipeline.total.flow` (`current` and `last_1_minute` of `input_throughput`, `worker_utilization`, `worker_concurrency` and `queue_backpressure`) (per the field definitions of the `logstash` package in elastic/integrations). The flow metrics themselves come from the Logstash node stats API ([Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)).

## What the built-in screens can do

| Screen | What it shows | Limits |
| --- | --- | --- |
| Agent details in Fleet, `[Elastic Agent]` dashboards | Status, CPU, memory, input and output events per Agent | Per Agent, not the whole ingest path |
| Logstash integration dashboards | Throughput per node and pipeline, time per plugin, flow metrics | Metrics collected by Agent cannot be used with the Stack Monitoring UI |
| Logstash pipeline viewer in Stack Monitoring | Pipeline structure and processing time per plugin | Only when collected the Stack Monitoring way |
| Streams (GA in 9.2) | Processing and retention per data stream, failed documents and error types in the Data quality tab | Collector stages are not visible |
| Data Set Quality (beta) | Degraded document ratio per data set | Documents that failed and were not stored are seen on the failure store side |

The basis:

- The Logstash integration documentation recommends collecting with Agent, and notes that this approach is not compatible with the Kibana Stack Monitoring UI (README of the `logstash` package in elastic/integrations).
- Streams is preview in Stack 9.1 and GA in 9.2 ([Streams](https://www.elastic.co/docs/solutions/observability/streams/streams)). Streams Map and the pre-ingest processing and routing features (sources, destinations) are preview on Serverless and not available on Stack. Pre-ingest processing is a private preview and is not on by default ([Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)).
- Data Set Quality is beta on both Stack and Serverless ([Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)).

![Part of Elastic Agent's Agent metrics dashboard, showing memory usage, maximum queue usage, acked events per second (succeeded, failed) and problem events.](../../../../assets/ingest/ingest-agent-dashboard.jpg)

The screen shows the `[Elastic Agent] Agent metrics` dashboard for one lab Agent (9.5.3). It opens from View more agent metrics in the Agent details in Fleet. As the dashboard's own note says, it is only meaningful with a single Agent selected. The same package also includes dashboards per input type, such as `[Elastic Agent] UDP Input Metrics` and `TCP Input Metrics` (checked against the list of installed dashboards in the lab).
![The Pipelines Overview dashboard of the Logstash integration. During the high-rate period, Worker Utilization rises close to 100%, and Events received per second climbs to around 4,500.](../../../../assets/ingest/ingest-logstash-pipeline.jpg)

The screen shows the `[Metrics Logstash] Pipelines Overview` dashboard. The step up in Worker Utilization around 23:16 is when one Logstash node was stopped and the remaining one took twice the load, and the peak around 23:25 is the high-rate period ([03](../03-no-gap-ingest/#pattern-1-agent-to-several-logstash-nodes)). `worker_utilization` is recorded as a percentage between 0 and 100 (checked in the lab).

## Building your own flow dashboard

The built-in screens make it hard to compare the "source → Agent → Logstash → Elasticsearch" stages in one line. So build a separate dashboard that puts each stage's metrics on the same time axis.

Lens has no flow (sankey) chart type (per the chart list in the Kibana documentation). Compare stages with line charts and tables on the same time axis. If you really need a flow diagram, you can draw one with Vega, but the maintenance cost is high and I do not recommend it.

Define every panel in ES|QL. ES|QL panels do not reference data views, so they do not break when the dashboard moves between environments ([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code), GA in Stack 9.5).

### Panel layout

| Position | Panel | Type | What it shows |
| --- | --- | --- | --- |
| Row 1 | Throughput per stage | Line chart (same axis) | Agent acked, Logstash input throughput, Elasticsearch document growth. Periods where the lines move apart |
| Row 1 | Ingest delay p50, p95 | Line chart | When delay started to grow |
| Row 2 | Top Agent queue usage | Table | Agents and components with full queues |
| Row 2 | Logstash backpressure | Line chart | When the output side could not keep up |
| Row 3 | UDP drops | Line chart | Increase in `system_packet_drops` per UDP receiver |
| Row 3 | Failed documents | Table | Failure store count per data stream and error type |
| Row 3 | Output warning signs | Table | Increase in `duplicates`, `toomany` and `dropped` per Agent |
| Row 4 | Last received per source | Table | Datasets and hosts with no data for longer than a threshold |

### ES|QL examples

The queries below are starting points for the panel definitions. Field names were checked against the integrations package definitions, and every query was run and checked in the lab (Stack 9.5.5, Agent 9.5.3 and 9.5.4, two Logstash nodes in a compose setup) ([`labs/ingest/compose/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)).

Two things to know before writing these queries (checked in the lab):

- On Agent 9.5.3, self-monitoring metrics (`beat.stats.*`) went to `metrics-elastic_agent.elastic_agent-*` per `component.id`, and `metrics-elastic_agent.filebeat-*` was never created. I take this to be because from 9.2, self-monitoring runs as a Beat receiver in the OpenTelemetry Collector built into Agent ([Elastic Agent as an OpenTelemetry Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)). If Agents older than 9.2 are mixed in, specify both data streams.
- These data streams are time series data streams (TSDS), and cumulative values such as `acked` are of type `counter`. ES|QL does not allow `MAX` or `MIN` on counter fields. Count increases with the `TS` command and `INCREASE` (GA from Stack 9.4, [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)). `INCREASE` is calculated per time series, so the increase stays correct even when an Agent restart resets the counter to 0.

Ingest delay distribution:

```sql
FROM logs-*
| WHERE @timestamp >= NOW() - 6 hours AND event.ingested IS NOT NULL
| EVAL lag_s = DATE_DIFF("seconds", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(lag_s, 50), p95 = PERCENTILE(lag_s, 95) BY t = BUCKET(@timestamp, 5 minutes)
| SORT t
```

Last received per source:

```sql
FROM logs-*
| WHERE event.ingested >= NOW() - 1 day
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC
```

Agent output throughput. Counts the events acknowledged by the output every 5 minutes.

```sql
TS metrics-elastic_agent.elastic_agent-*, metrics-elastic_agent.filebeat-*
| WHERE @timestamp >= NOW() - 6 hours
  AND NOT component.id LIKE "*monitoring*" AND NOT component.id LIKE "elasticsearch-*"
| STATS acked = SUM(INCREASE(beat.stats.libbeat.output.events.acked)) BY t = TBUCKET(5 minutes)
| SORT t
```

The two conditions were added after reconciling the numbers in the lab.

- `*monitoring*` components send Agent's own metrics and logs, so they are excluded.
- An Agent using the Elasticsearch output (9.5.4) reported the same events with the same `acked` value under both the input component (`udp-default`) and the output component (`elasticsearch-default`). Adding both doubles the count. After switching to the Logstash output, the `elasticsearch-*` component no longer appeared (checked in the lab).

`INCREASE` adjusts values to the bucket boundaries, so results come out as decimals. If you need a per-second value, use `RATE`. When I counted the same periods in the lab by converting to `TO_LONG` and taking the difference between maximum and minimum, the result was smaller than `INCREASE` because increases spanning bucket boundaries were left out.

Logstash input count. `logstash.pipeline.total.events.in` is a counter, and since `in` is an ES|QL reserved word, wrap the field name in backticks. Flow metrics are under `logstash.pipeline.total.flow` (checked on lab 9.5.5 with `logstash` package 2.11.3).

```sql
TS metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS logstash_in = SUM(INCREASE(`logstash.pipeline.total.events.in`)) BY t = TBUCKET(5 minutes)
| SORT t
```

Worker utilization and backpressure per Logstash node. Both are gauges, so use `FROM` and `AVG`.

```sql
FROM metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS worker_util = AVG(logstash.pipeline.total.flow.worker_utilization.current),
        backpressure = AVG(logstash.pipeline.total.flow.queue_backpressure.current)
    BY t = BUCKET(@timestamp, 5 minutes), logstash.pipeline.host.name
| SORT t
```

![The custom ingest flow dashboard. Three lines, Agent output acks, Logstash input and Elasticsearch storage, move almost on top of each other, with tables for ingest delay and Agent queue usage below.](../../../../assets/ingest/ingest-flow-dashboard.jpg)

The screen shows 30 minutes in the lab. The three lines almost overlap. Even during the 5 minutes when one Logstash node was stopped, the remaining node took the load and the lines did not move apart. Yet counting by sequence number over the same period, 13% of the sent volume disappeared on the UDP segment ([04](../04-syslog-udp/#what-the-lab-showed)). This dashboard only shows the stages after Agent receives the data. Loss between the source and Agent is visible only when compared with source-side counts ([05](../05-count-reconciliation/)).

Agent output warning signs. When things are normal, all three values are close to 0.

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

We ran this query on the synthetic 9.6.0 data below. The fields were checked against the field definitions in elastic_agent package 2.9.6.

- `duplicates` is the number of resent documents blocked with 409. It appears when you use fingerprint `_id` values. A persistently high ratio is a sign that the output receives responses late and is resending. In the field, I have seen cases with persistently high ratios such as 15% and 38%.
- `toomany` is the number of documents Elasticsearch rejected with 429. They are resent, not dropped, but if this keeps happening, the cluster lacks write capacity.
- `dropped` is the number of documents Elasticsearch rejected and Agent dropped. Mapping conflicts on data streams without a failure store end up here ([02](../02-where-to-parse/#where-failed-documents-go)). Beats also counts documents sent to the failure store as `output.events.failure_store`, but package 2.9.6 has no definition for this field. Count failure store documents with the `::failures` query above.

## Alerting on gaps

| Alert | Condition | How to build it |
| --- | --- | --- |
| Source stopped sending | No new documents per dataset and host for longer than a threshold | ES\|QL rule from the "last received per source" query above |
| Agent queue backlog | Queue usage over 90% | Agent built-in rule "High pipeline queue" |
| Agent drops | Drop rate of 5% or more | Agent built-in rule "Dropped events" |
| Agent output errors | 6 or more errors per minute | Agent built-in rule "Output errors" |
| Failed documents | Failure store count increasing | ES\|QL rule from the `::failures` query |
| Documents dropped by Agent | `output.events.dropped` increasing | ES\|QL rule from the output warning signs query above |
| UDP drops | `system_packet_drops` increasing | ES\|QL rule |

The Agent built-in rules are GA from 9.2 and are created automatically when Agent is installed or upgraded. They are off by default and available depending on subscription level. The license must be in place before the rules are created ([Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)).

For "source stopped sending" alerts, the normal interval differs per source. If a firewall that logs every few seconds and a batch log that arrives a few times a day share the same threshold, you either get too many alerts or miss real gaps. Set a separate threshold per dataset.

## Managing dashboards as code

The Dashboards API is GA from Stack 9.5 (preview in 9.4). Store the definition as JSON and send the same request to each environment. The `elasticstack_kibana_dashboard` resource of the Terraform provider uses the same API but is still in technical preview. Panels defined in ES|QL do not reference data views or library visualizations, which makes them easy to move between environments ([Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)).

The dashboard from this article is in [`labs/ingest/flow-dashboard/dashboard.json`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/flow-dashboard). It was created in the lab (9.5.5) with the request below. With an ID in the `PUT`, sending it again overwrites the same dashboard.

```bash
curl -X PUT "$KIBANA_URL/api/dashboards/lab-ingest-flow" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d @dashboard.json
```

When creating through the API, the `type` of an ES|QL table panel is `data_table`, and a line chart is `xy`. In environments without Logstash, panels P1-b and P4 show an `Unknown column` error, because ES|QL cannot find the fields when the data stream does not exist.

## What appears when acked is zero?

On December 18, 2026 we ran the [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) query on local Elasticsearch 9.6.0. Each run used two new time series data streams, five series and three samples per series a minute apart. Every cumulative counter started at 10.

| Component | Increases in duplicates / toomany / dropped / acked | dup_pct in runs 1 and 2 |
| --- | --- | --- |
| mixed | 3 / 2 / 1 / 100 | 3.0%, 3.0% |
| retry | 0 / 4 / 0 / 0 | null, null |

Both runs excluded the healthy series and the two filtered components. The duplicate percentage is `100 × Δduplicates ÷ Δacked`. High values warrant checking retransmissions and ID collisions. Keep `null` distinct from 0%. Four rejections with zero acknowledgments justify a separate alert on `toomany`.

An explicit guard, `CASE(acked > 0, ROUND(dup * 100.0 / acked, 1), null)`, returned the same rows. Server `took` for original/guarded was 715/96 ms and 48/49 ms. Fixed execution order leaves first-run costs confounded. This tests aggregation over synthetic counters. We did not induce live Agent loss.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [counters.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/counters.py) · [counter1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter1.json) · [counter2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter2.json)

## Full ACK coverage can hide gaps

We restarted standalone Filebeat 9.5.5 for each case and divided final output `acked` by UDP `received_events_total`. All combinations of three paths, two loads and two runs returned 100%. Yet when one Logstash target stopped at 8,000 EPS, distinct IDs in Elasticsearch 9.6.0 divided by 64,000 sends reached only 60.19% / 78.22%.

Output `failed` reached 3,200 each time and 130 / 260 at 500 EPS, where no IDs were missing. Retries contribute to the counter. Avoid adding it to permanent losses. For low ACK coverage inspect output backlog. For high coverage with low delivery, chart gaps and duplicates across the receiver boundary. Zero receives leave the ratio undefined.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Find the first point where rates diverge.**

A growing queue with steady input suggests a downstream slowdown. If input fell too, check sender volume before adding collectors.

</aside>

| Situation | Recommendation |
| --- | --- |
| The whole ingest path on one screen | Build your own flow dashboard from ES\|QL panels |
| Logstash metrics | The Logstash integration (collected by Agent). Use the Stack Monitoring approach only if you really need the Stack Monitoring UI |
| Checking and fixing failed documents | The Streams Data quality tab (9.2 and later) |
| Knowing about gaps right away | A "source stopped sending" rule + the Agent built-in rules |

## References

- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Monitoring Logstash](https://www.elastic.co/docs/reference/logstash/monitoring-logstash)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams), [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
