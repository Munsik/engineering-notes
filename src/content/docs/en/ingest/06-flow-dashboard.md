---
title: "A dashboard for ingestion lag from Elastic Agent to Elasticsearch"
description: "Plot throughput, backlog and latency on one timeline. Check the first divergence against the source's send records to tell a drop at the source from a downstream bottleneck."
translatedFrom: 52d4cec901d3336c3c416a20b43922df7520277d
sidebar:
  label: 06. Flow dashboard
  order: 6
---

Collector input and Elasticsearch indexing throughput have both dropped. Should you add collectors? A quieter source can make both numbers fall. First, check the sender’s log for the number of successful sends over the same interval. The first panel doesn’t show that count.

:::note[Correction, December 21, 2026]
We withdrew the UDP loss estimate and the claim about where events went missing in the screenshot. We could not verify the original send and receive records. The trials below used separate data.
:::

:::note[Scope]
- We rechecked the silence filter, built-in Agent alerts and Dashboards API on December 21, 2026.
- The Dashboards API became generally available in Stack 9.5.
- The screenshots and panel definitions cover Stack 9.5.5.
- Follow-up on Elasticsearch 9.6.0 + Filebeat / Logstash 9.5.5 (local) covered delivery by sender ID and ACK coverage at the receiver.

[Collector configuration files](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose)
:::

[Key takeaway](#key-takeaway)

## Metrics for each stage

| Stage | Throughput | Backlog, failures | Source |
| --- | --- | --- | --- |
| Source | Count sent by the source (where available) | | The source system |
| Agent input | Events processed per input (`filebeat_input.events_processed_total`) | UDP `filebeat_input.system_packet_drops`, `filebeat_input.receive_queue_length` | `metrics-elastic_agent.filebeat_input-*` |
| Agent output | `beat.stats.libbeat.output.events.acked` | `pipeline.queue.filled.pct` (a ratio between 0 and 1), `pipeline.events.dropped`, `output.events.failed` | `metrics-elastic_agent.elastic_agent-*` (Agent 9.5.3 in the lab), `metrics-elastic_agent.filebeat-*` (additional pattern to check) |
| Logstash | `logstash.pipeline.total.events.in` (counter), `logstash.pipeline.total.flow.input_throughput` | `total.flow.queue_backpressure`, `total.flow.worker_utilization`, DLQ | Logstash integration (`metrics-logstash.pipeline-*`) |
| Elasticsearch | Document growth per data stream, indexing rate | Failure store count, `_ignored` rate | The data stream itself, Stack Monitoring |
| Delay | `event.ingested` - `@timestamp` | | The data stream itself |

Under `logstash.pipeline.total.flow` in the [Logstash integration’s pipeline fields](https://www.elastic.co/docs/reference/integrations/logstash), look for `input_throughput`, `worker_utilization`, `worker_concurrency` and `queue_backpressure`. Each has a current value (`current`) and a value for the last minute (`last_1_minute`).

## What the built-in screens can do

| Screen | What it shows | Limits |
| --- | --- | --- |
| Agent details in Fleet, `[Elastic Agent]` dashboards | Status, CPU, memory, input and output events per Agent | Per Agent, not the whole ingest path |
| Logstash integration dashboards | Throughput per node and pipeline, time per plugin, flow metrics | The Stack Monitoring UI does not display metrics collected with `Metrics (Elastic Agent)` |
| Logstash pipeline viewer in Stack Monitoring | Pipeline structure and processing time per plugin | Only when collected the Stack Monitoring way |
| Streams (GA in 9.2) | Processing and retention per data stream, failed documents and error types in the Data quality tab | Collector stages are not visible |
| Data Set Quality (beta) | Degraded document ratio per data set | Documents that failed and were not stored are seen on the failure store side |

Before choosing a view, check how you collect metrics and which failures the system records.

- [Logstash integration 2.11.3](https://www.elastic.co/docs/reference/integrations/logstash) is available with Basic. Select `Metrics (Elastic Agent)` for the integration dashboards. If you need the Stack Monitoring UI in Kibana, turn that option off and select `Metrics (Stack Monitoring)`.
- If [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams) shows no failed documents, check the target data stream’s [failure store settings and read permissions](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality). The [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) has been generally available since Stack 9.1. Even when enabled, it excludes rejections caused by backpressure and document version conflicts. Check the sender’s write responses.
- [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring) is in beta on both Stack and Serverless. Only Serverless lets you open failed documents directly in Discover from this page. This example doesn’t use [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map), a preview feature on Serverless.

![Part of Elastic Agent's Agent metrics dashboard, showing memory usage, maximum queue usage, acked events per second (succeeded, failed) and problem events.](../../../../assets/ingest/ingest-agent-dashboard.jpg)

The screen shows the `[Elastic Agent] Agent metrics` dashboard for one lab Agent (9.5.3). It opens from View more agent metrics in the Agent details in Fleet. As the dashboard's own note says, it is only meaningful with a single Agent selected. The same package also includes dashboards per input type, such as `[Elastic Agent] UDP Input Metrics` and `TCP Input Metrics` (checked against the dashboard list in elastic_agent package 2.9.6).
![Logstash Pipelines Overview showing worker utilization and events received per second on the same timeline](../../../../assets/ingest/ingest-logstash-pipeline.jpg)

The `[Metrics Logstash] Pipelines Overview` dashboard shows Worker Utilization starting to rise around 23:11, stepping up again around 23:16 and peaking near 23:25. Both times are read from the chart's time axis; the underlying time series was not kept. To measure how much work shifted [when one Logstash node stopped](../03-no-gap-ingest/#pattern-1-agent-to-several-logstash-nodes), compare input counts per node over the same interval.

## Building your own flow dashboard

Look for the first point where the three lines in P1 diverge. The sample queries combine traffic from multiple sources, so a rise at one source can hide a drop at another. Check whether you can isolate the same source and route at each stage. If several sources share an output counter, its total cannot tell you how many events are missing from any one source.

The ES|QL panels in this example do not depend on data view IDs. [After moving the dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code), check the index names, field types and read permissions in the target environment.

### Panel layout

P1 in the [dashboard JSON](https://github.com/Munsik/engineering-notes/blob/main/labs/ingest/flow-dashboard/dashboard.json) uses two-minute buckets. The examples below use five minutes. Match the intervals before comparing counts. The output warning table is an optional addition.

| Row | Panel | What to check |
| --- | --- | --- |
| 1 | P1 Throughput | Increases in Agent ACKs and Logstash `events.in` alongside document counts by `event.ingested` |
| 2 | P2 Ingest delay | p50 and p95 in seconds, grouped by event time |
| 2 | P3 Agent queue | Up to 20 Agent and component pairs ranked by peak queue usage over the selected period |
| 3 | P4 Logstash | Worker utilization by node. The query also computes backpressure, which the chart omits |
| 3 | P5 UDP | One-minute increase in `system_packet_drops` per Agent |
| 4 | P6 Failed documents | Failure store count by `document.index` and error type |
| 4 | P7 Last arrival | Dataset and host pairs last seen at least 15 minutes ago |

[Logstash input throughput](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats) (`input_throughput`) includes events still waiting to enter the queue. Use the storage line in P1 to check writes. [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) describes `system_packet_drops` as a Linux-only gauge. Before moving P5, verify that the destination data stream maps the field as a counter, as required by [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase).

### ES|QL examples

These examples adapt panels from the [lab setup](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose) with Stack 9.5.5, Agent 9.5.3 and 9.5.4, and two Logstash nodes. Check field names and types in your installed packages.

First, check where the metrics land and which indices the query reads.

- [Starting in Agent 9.2](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector), self-monitoring runs on the embedded OpenTelemetry Collector by default. [The elastic_agent package](https://www.elastic.co/docs/reference/integrations/elastic_agent) 2.9.6 defines the `beat.stats.*` fields in both the `elastic_agent.elastic_agent` and `elastic_agent.filebeat` datasets. In our Agent 9.5.3 lab, these metrics appeared in `metrics-elastic_agent.elastic_agent-*` by `component.id`. The Agent never created `metrics-elastic_agent.filebeat-*`. This observation survives only in a panel definition comment and working notes; the index list from that time was not kept. That is why the sample queries read both patterns. If you run multiple versions, check which metrics each pattern actually matches.
- [`TS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) and [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase) became generally available in Stack 9.4. A wildcard in `TS` silently skips matching indices outside `time_series` mode. Check that all expected indices are covered before estimating the increase in the cumulative `acked` counter. If samples are missing around a restart, check the count against the sender’s ledger.

P2 groups delays by event time (`@timestamp`). A late document contributes to the storage line in P1 at ingest time (`event.ingested`) and to P2 at its original event time. Events that have yet to arrive are absent from the delay calculation. Even with a low p95, check P7 for gaps in arrivals.

```sql
FROM logs-*
| WHERE @timestamp >= NOW() - 6 hours AND event.ingested IS NOT NULL
| EVAL lag_s = DATE_DIFF("seconds", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(lag_s, 50), p95 = PERCENTILE(lag_s, 95) BY t = BUCKET(@timestamp, 5 minutes)
| SORT t
```

This query lists sources last seen between 15 minutes and one day ago, inclusive. [WHERE](https://www.elastic.co/docs/reference/query-languages/esql/commands/where) filters the rows before [STATS](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by) groups them. A source silent for more than a day disappears from the table, as does one with no `event.ingested` values. Even if the table is empty, compare recent arrivals with your inventory of expected sources. Flag missing timestamps separately.

P7 in the dashboard JSON and `panels.esql` sets only a lower bound. In [two runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/baaf0c192708fdf424704bec0463ae8ab88dbf1e/labs/editorial-103/clock-and-arrays), we used two receipts for one host and dataset, one 15 minutes before the check and one 1 second after it. In both runs, `MAX` picked the future timestamp and the source disappeared from the silence table. With the upper bound shown below, the 15-minute row returned. Check the time filter on your panel too. Query future timestamps separately and compare them with the ingest server’s clock.

```sql
FROM logs-*
| WHERE event.ingested >= NOW() - 1 day AND event.ingested <= NOW()
| STATS last_ingested = MAX(event.ingested) BY data_stream.dataset, host.name
| EVAL silent_min = DATE_DIFF("minutes", last_ingested, NOW())
| WHERE silent_min >= 15
| SORT silent_min DESC
```

In this five-minute example, the Agent line in P1 estimates [how many events the output destination acknowledged](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs). If Logstash sent the acknowledgments (ACKs), check Elasticsearch separately to verify storage. For UDP receives, check the increase in `received_events_total` on the [Filebeat input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) over the same interval.

```sql
TS metrics-elastic_agent.elastic_agent-*, metrics-elastic_agent.filebeat-*
| WHERE @timestamp >= NOW() - 6 hours
  AND NOT component.id LIKE "*monitoring*" AND NOT component.id LIKE "elasticsearch-*"
| STATS acked = SUM(INCREASE(beat.stats.libbeat.output.events.acked)) BY t = TBUCKET(5 minutes)
| SORT t
```

The two conditions were added after reconciling the numbers in the lab.

- `*monitoring*` components send Agent's own metrics and logs, so they are excluded.
- An Agent using the Elasticsearch output (9.5.4) reported the same events with the same `acked` value under both the input component (`udp-default`) and the output component (`elasticsearch-default`). Adding both doubles the count. After switching to the Logstash output, the `elasticsearch-*` component no longer appeared. Both observations survive only in lab notes; the responses from that time weren’t kept. Compare `acked` per component once on your version before applying this filter.

`INCREASE` returns a double, so results can include decimals. If you need a per-second value, use `RATE`. Our lab notes record that counting the same periods with `TO_LONG`, as the difference between maximum and minimum, gave smaller values than `INCREASE`. That output wasn’t kept, so this article draws no conclusion about the size or cause of the gap.

Logstash input count. `logstash.pipeline.total.events.in` is a counter, and since `in` is an ES|QL reserved word, wrap the field name in backticks. Flow metrics are under `logstash.pipeline.total.flow` (checked on lab 9.5.5 with `logstash` package 2.11.3).

```sql
TS metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS logstash_in = SUM(INCREASE(`logstash.pipeline.total.events.in`)) BY t = TBUCKET(5 minutes)
| SORT t
```

P4 averages worker utilization and the time inputs spend trying to push events into the queue (`queue_backpressure`) over five minutes per host. The chart shows only worker utilization.

If a host runs several pipelines, the average blends their samples. To break the results down by pipeline, append `, logstash.pipeline.name` to the `BY` clause below. If `queue_backpressure` keeps climbing above [that pipeline’s usual level](https://www.elastic.co/docs/reference/logstash/tuning-logstash), check its filters and outputs first.

```sql
FROM metrics-logstash.pipeline-*
| WHERE @timestamp >= NOW() - 6 hours
| STATS worker_util = AVG(logstash.pipeline.total.flow.worker_utilization.current),
        backpressure = AVG(logstash.pipeline.total.flow.queue_backpressure.current)
    BY t = BUCKET(@timestamp, 5 minutes), logstash.pipeline.host.name
| SORT t
```

![The custom ingest flow dashboard. Three lines, Agent output acks, Logstash input and Elasticsearch storage, move almost on top of each other, with an ingest delay chart and an Agent queue usage table below.](../../../../assets/ingest/ingest-flow-dashboard.jpg)

The lines for Agent acknowledgments, Logstash input and Elasticsearch writes nearly overlap. This view cannot tell you which events went missing before they reached the Agent. Check the [UDP receiver records](../04-syslog-udp/#what-the-lab-showed), then [compare successful sends with stored IDs](../05-count-reconciliation/) for the same interval.

The next query flags increases in duplicates, excessive requests or dropped events at the Agent output. The guidance below applies when the Agent writes directly to Elasticsearch. If you route events through Logstash, check the Logstash output for Elasticsearch write responses.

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

- When `duplicates` rises, trace repeated document IDs. Both retries and source replay can produce them. Compare output latency with retry records and the sender’s ledger for the same window before attributing a cause.
- If `toomany` rises, look for HTTP 429 responses in the same interval. Check the [rejection reason](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests), write queue and indexing pressure before adding capacity.
- `dropped` counts events the Agent gave up sending after a permanent error. One example is a mapping conflict when writing directly to a data stream without a failure store ([02](../02-where-to-parse/#where-failed-documents-go)). Beats also counts documents sent to the failure store as `output.events.failure_store`, but package 2.9.6 has no definition for this field. Count failure store documents with the `::failures` query in the panel definitions.

A single missing timestamp can put a healthy source on P7’s list. In [two runs on self-managed 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/9c86b0f0067b5e6ea42123b8637f2a9cf3454768/labs/editorial-103/objects-and-receipts), we assigned two arrivals to each of hosts A and B in one dataset, at 08:44 and 08:59 UTC. We evaluated the query as of 09:00. Clearing only the timestamp on B’s 08:59 document made B appear silent for 16 minutes. Clearing both timestamps removed B from the table. The table was still empty after we restored both timestamps.

If you can identify documents by sender ID for that interval, compare `COUNT(*)` with `COUNT(event.ingested)` by host before filtering on arrival time. B always had two documents. The count with timestamps went from 2 to 1 to 0 and back to 2. If the counts differ, leave the gap unconfirmed and check where the pipeline assigns timestamps.

## Alerting on gaps

We [ran P7 twice with identical synthetic input](https://github.com/Munsik/engineering-notes/tree/4082cfa8d1cd5db7f245c0f2c23eb53931a65f6e/labs/editorial-103/visibility), a fixed clock and a test index. A one-day window returned two hosts, last seen exactly 15 minutes and 24 hours ago. Widening the window to two days brought back a host last seen one second beyond the original cutoff. A host with no records appeared in neither result. Check the source inventory.

What if one host sends two datasets? In a [separate test](https://github.com/Munsik/engineering-notes/tree/b7b9c79ae4aa55d10c129bb453689c947e81e0a3/labs/editorial-103/window-and-forecast), host h had its last receipt for dataset a 15 minutes ago and b one minute ago. Grouping by host alone returned no rows. Grouping by host and dataset flagged a. Adding a receipt for a one minute before the observation time cleared the table in both runs. You still need the sender’s IDs to check for gaps in between.

The dashboard JSON defaults to six hours. When checking P7’s one-day condition, verify that the [dashboard and panel time ranges](https://www.elastic.co/docs/explore-analyze/dashboards/using) include the relevant documents. Match your inventory by `data_stream.dataset` and `host.name` against last arrivals **before applying the 15-minute filter**. The filtered table also omits sources that just reported.

[Two runs on Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/a2fb0439fd4ca3c4fd619920239e9d62b203016e/labs/editorial-103/basic-and-silence) used branches A and B with the same hostname and dataset. A last reported 15 minutes ago and B just 14 minutes and 59 seconds ago. Grouping them together kept only B’s timestamp, leaving the table empty. I added the branch ID (`site`) shared by the logs and inventory to the `BY` clause. **Only A met the 15-minute threshold in both runs.** B was one second short.

After adding a receipt for A one second before the cutoff, the table was empty again in both runs. Registered branch C had no receipts and never appeared. Even after A resumes reporting, keep C’s status unknown. Without a branch ID, you can’t tell which branch went quiet. The test responses also warned of a default limit of 1,000 rows. With many branches, check for truncated results before comparing them with the inventory.

| Alert | Condition | How to build it |
| --- | --- | --- |
| No recent arrivals | At least 15 minutes since the last arrival in this example | Query the past day and check the source inventory for sources with no rows |
| Agent queue backlog | Peak queue usage over 90% per Agent and component | Agent built-in rule "High pipeline queue" |
| Agent drops | Dropped events divided by acknowledged events reaches 5% or more | Agent built-in rule "Dropped events" |
| Agent output errors | 6 or more errors per minute | Agent built-in rule "Output errors" |
| Failed documents | Failure store count increasing | ES\|QL rule from the `::failures` query |
| Documents dropped by Agent | `output.events.dropped` increasing | Use `WHERE dropped > 0` as the final filter in the warning query |
| UDP drops | `system_packet_drops` increasing | ES\|QL rule |

The Basic subscription label for [Elastic Agent integration 2.9.8](https://www.elastic.co/docs/reference/integrations/elastic_agent) applies to the metrics package. [Built-in Agent alerts](https://www.elastic.co/docs/reference/fleet/alert-templates) have been generally available since Stack 9.2 and have a separate subscription requirement. An eligible subscription or trial license must be in place before you install or upgrade the Agent. The installation or upgrade creates the three rules above and leaves them disabled by default. Find them in Kibana, enable them and check the execution results.

For alerts on missing arrivals, the normal interval differs per source. If a firewall that logs every few seconds and a batch log that arrives a few times a day share the same threshold, you either get too many alerts or miss real gaps. Set a separate threshold per dataset.

For example, if the firewall’s last arrival is unknown at 10:00, hold off on signing off. Record the source, unresolved interval, owner and next check, say 10:15. The owner should recheck IDs for the original send window and separate late arrivals from IDs still missing.

## Managing dashboards as code

The [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards) was experimental in Stack 9.4 and became generally available with breaking changes in 9.5. The API is also generally available on Serverless, where a breaking change shipped on July 13, 2026. Test older JSON against the target version in staging and compare [panels and their references](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code).

The dashboard from this article is in [`labs/ingest/flow-dashboard/dashboard.json`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/flow-dashboard). It was created in the lab (9.5.5) with the request below. A [second `PUT` to the same ID](https://www.elastic.co/docs/api/kibana/operation/operation-upsert-dashboard) deletes panels omitted from the request. For a partial edit, first retrieve the current definition with `GET /api/dashboards/{id}`, edit it and send the complete definition.

```bash
curl -X PUT "$KIBANA_URL/api/dashboards/lab-ingest-flow" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" \
  -H "kbn-xsrf: true" -H "Content-Type: application/json" \
  -d @dashboard.json
```

In this JSON, the ES|QL table uses `type` `data_table` and the line chart uses `xy`. If you don’t collect Logstash metrics, check the fields in P1-b and P4 and remove unused panels from your deployment copy.

<span id="what-appears-when-acked-is-zero"></span>

## Panel output when acked is zero

On December 18, 2026 we ran the [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) query on local Elasticsearch 9.6.0. Each run used two new time series data streams, five series and three samples per series a minute apart. Every cumulative counter started at 10.

| Component | Increases in duplicates / toomany / dropped / acked | dup_pct in runs 1 and 2 |
| --- | --- | --- |
| mixed | 3 / 2 / 1 / 100 | 3.0%, 3.0% |
| retry | 0 / 4 / 0 / 0 | null, null |

Both runs excluded the healthy series and the two filtered components. The duplicate percentage is `100 × Δduplicates ÷ Δacked`. High values warrant checking retransmissions and ID collisions. Keep `null` distinct from 0%. Four rejections with zero acknowledgments justify a separate alert on `toomany`.

An explicit guard, `CASE(acked > 0, ROUND(dup * 100.0 / acked, 1), null)`, returned the same rows. Server `took` for original/guarded was 715/96 ms and 48/49 ms. Fixed execution order leaves first-run costs confounded. This tests aggregation over synthetic counters. We did not induce live Agent loss.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [counters.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/counters.py) · [counter1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter1.json) · [counter2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/counter2.json)

## Full ACK coverage can hide gaps

We started a fresh standalone Filebeat 9.5.5 instance for each trial. We divided the final output acknowledgment count (`acked`) by the [UDP receive count](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) (`received_events_total`). ACK coverage reached 100% in all 12 trials across three routes (direct, two Logstash nodes, one node stopped), two loads and two runs each.

With one Logstash node stopped, we sent 8,000 events per second in each run. Delivery is the share of the 64,000 successfully sent IDs per run found in Elasticsearch 9.6.0, counting each ID once.

| Run | Receives and ACKs, each | Stored documents | Distinct IDs | Delivery |
| --- | --- | --- | --- | --- |
| 1 | 38,520 | 40,120 | 38,520 | 60.19% |
| 2 | 50,063 | 51,663 | 50,063 | 78.22% |

Filebeat’s final `duplicates` count on its output to Logstash was zero in both runs. Yet in each run, 1,600 sender IDs appeared twice in the [stored ID list](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results). In the first run, subtracting stored documents from successful sends gives a gap of 23,880. At that point, 25,480 sent IDs were still missing.

Calculating the delivery gap between runs from distinct counts gives `(50,063 − 38,520) ÷ 64,000 × 100`, or 18.04 percentage points. These totals cannot locate the missing events.

The [Filebeat output](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs) counter `failed` reached 3,200 in both runs. On the same route at 500 events per second, it reached 130 and 260 even though every ID arrived in both runs. Failed sends can be retried, so keep them separate from missing IDs. Zero receives leave ACK coverage undefined. Check the output backlog when coverage is low. When coverage is high but delivery is low, compare sender, receiver and storage records.

In [two synthetic scenarios](https://github.com/Munsik/engineering-notes/tree/6d8116d696bc628930bd8c7a2afa99cd7861e358/labs/editorial-103/keys-and-senders), the collector received four events in one minute and two in the next. Storage counts fell by the same amount. When the sender sent only two events in the second minute, both were accounted for. When it still sent four, IDs 3 and 4 from that minute were missing until the next check. Both runs on Elasticsearch 9.6.0 with a trial license gave the same result when we queried the records with ES|QL and compared IDs by sending interval. We did not measure network delay.

[Key takeaway](#key-takeaway)

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**When collector input and Elasticsearch indexing throughput both fall, hold off on adding collectors and check the source’s successful send count for the same interval first.**

If sends fell too, check the source’s job schedule. If sends held steady but receives fell, inspect the delivery path and collector input. If receives held steady while the queue kept filling, check the output destination first. Reconsider adding collectors if the input repeatedly hits capacity under the same load while the network and output still have headroom.

In two high-load trials with one Logstash node stopped, ACKs covered 100% of received events, yet storage held only 60.19% and 78.22% of the IDs sent successfully. Even if the silence table is empty, the on-call engineer should check the last arrival for each registered source and match IDs from the original send window against stored IDs. Leave completeness unverified if sender records are unavailable or any IDs are still missing from storage. Name an owner and set a time to check again. At that check, separate late arrivals from IDs still missing.

</aside>

| Situation | Recommendation |
| --- | --- |
| The whole ingest path on one screen | Build your own flow dashboard from ES\|QL panels |
| Logstash metrics | The Logstash integration (collected by Agent). Use the Stack Monitoring approach only if you really need the Stack Monitoring UI |
| Checking and fixing failed documents | The Streams Data quality tab (9.2 and later) |
| Investigating gaps | Check arrival rules tuned to each source’s schedule and built-in Agent rules, then compare arrivals with the source inventory |

## References

- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Monitoring Logstash](https://www.elastic.co/docs/reference/logstash/monitoring-logstash)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Streams](https://www.elastic.co/docs/solutions/observability/streams/streams), [Streams Map](https://www.elastic.co/docs/manage-data/ingest/streams/streams-map)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
