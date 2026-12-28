---
title: "Finding missing and duplicate log events with ES|QL"
description: "Compare source, input, output and stored counts for the same interval. Check sequence numbers as well because duplicates can hide missing events in totals."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Count reconciliation
  order: 5
tags: [ingest, audit]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

The sender logged 10 events yesterday. Elasticsearch returns 10 documents. Would you sign off on 100% coverage in the daily report? Decide which records you would compare before reporting the figure.

:::note[Correction · December 19, 2026]
I removed loss rates and an explanation of where packets went missing because the original send and receive records were unavailable. The revised comparison uses recorded sequence numbers.
:::

:::note[Scope]
- I checked the Elastic Stack 9.x documentation on December 24, 2026. The tests used local self-managed deployments and Elastic Cloud Hosted (ECH). Check the [subscription matrix](https://www.elastic.co/subscriptions) and your contract for available features and notification channels.
- The [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) is GA from Stack 9.1. [Data Set Quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring) is in beta on both Stack and Serverless.
- The [reconciliation lab](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/reconciliation) includes ES|QL examples and fingerprint configurations.

- We checked [reconciliation and recovery by sequence number](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts) twice with the same local inputs. We use the [December 18, 2026 records](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96) and other historical results only to check the arithmetic for those examples.
:::

[Key takeaway](#key-takeaway)

## Stages to compare

```mermaid
flowchart LR
    S["① Source<br/>count sent"] --> I["② Collector input<br/>count received"]
    I --> O["③ Collector output<br/>acked, dropped, filtered"]
    O --> E["④ Elasticsearch<br/>succeeded, failed, failure store"]
    E --> D["⑤ Stored count<br/>searchable documents"]
```

| Stage | Counter | Where to see it |
| --- | --- | --- |
| ① Source | Device send statistics, file line counts, application sequence numbers, messages in a queue | The source system |
| ② Collector input | Agent input metrics, Logstash pipeline events `in` | Agent monitoring data streams, Logstash node stats API |
| ③ Collector output | Agent acknowledgments, failures, duplicates and drops. Logstash `out`, `filtered` and dead letter queue (DLQ) | Agent monitoring, Logstash node stats and DLQ |
| ④ Elasticsearch | Bulk failures, documents redirected to the failure store | Failure store, collector logs |
| ⑤ Stored | Document count per data stream | `_count`, ES\|QL |

For a one-to-one pipeline, start where counts first diverge. Check in-flight events, queue depth, filters and splits. The next hop may have acknowledged receipt, and a redirect to the failure store also returns success. A gap between counters alone cannot locate a loss.

- Between ① and ②: the network, UDP drops ([04](../04-syslog-udp/)), periods when the collector was down ([03](../03-no-gap-ingest/))
- Between ② and ③: drop processors in the collector, conditional discards, `drop` in Logstash filters, memory queue loss
- Between ③ and ⑤, investigate parsing and mapping errors. Check [how Logstash handles per-document 400 and 404 responses](../02-where-to-parse/#where-failed-documents-go).
- If ⑤ exceeds ①, rule out splits and unrelated sources, then look for repeated IDs.

Take the difference between cumulative readings from the same process. Split the interval at restarts. If a boundary reading is missing, mark that interval unknown.

- With [Agent monitoring](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent) enabled, inspect the [Beat fields](https://www.elastic.co/docs/reference/beats/metricbeat/exported-fields-beat) you actually receive. Look for `published` and `filtered` under `beat.stats.libbeat.pipeline.events.*`, and `acked`, `failed`, `dropped`, `duplicates` and `failure_store` under `beat.stats.libbeat.output.events.*`. Missing telemetry does not establish a zero count.
- In Logstash, use [`GET /_node/stats/pipelines`](https://www.elastic.co/docs/api/logstash/operation/operation-nodestatspipelines) to review `events.in`, `events.filtered` and `events.out` per pipeline and the input and output counts per plugin. `filtered` measures events processed by filters. Do not subtract it as a drop count.

## Time fields and comparison windows

| Field | Meaning | Used for |
| --- | --- | --- |
| `@timestamp` | When the event happened (parsing result) | Comparing with counts at the source |
| `event.ingested` | When Elasticsearch received it | Judging ingest delay and late-arriving data |

Check that `@timestamp` reflects source time as defined in [ECS event fields](https://www.elastic.co/docs/reference/ecs/ecs-event). Even with Fleet, inspect a document and the pipelines that processed it to see when `event.ingested` was set. If it is missing, attach an [ingest pipeline that records arrival time](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines) to the ingest path. The request below only creates the definition.

```console
PUT _ingest/pipeline/add-event-ingested
{
  "processors": [
    { "set": { "field": "event.ingested", "value": "{{{_ingest.timestamp}}}" } }
  ]
}
```

Fix the event interval in the source time zone, for example from yesterday at midnight up to but excluding midnight today. Use the 99th percentile (p99) of [ingest delay](../06-flow-dashboard/) to plan the first count. Some events can arrive later. Recount the same interval at the reporting deadline and check for clock skew or timestamps changed by replay.

## Finding loss with sequence numbers

The [test sender](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender) writes `run` and `seq` into the syslog message. Extract them as `labels.run` (keyword) and `labels.seq` (long) at the receiver. Check `sent`, `send_errors`, `first_seq` and `last_seq` in `sent-<run>.json`. The sender advances the sequence even on errors. If a send failed, wait for a list of successful IDs before reporting coverage.

The first query assumes one source, one run, consecutive sequence numbers and one number per document. It counts all missing IDs only if both endpoints arrived and no out-of-range IDs slipped in. Separate runs when a restart reuses IDs.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), duplicated = SUM(CASE(copies > 1, 1, 0)), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)
| EVAL expected = max_seq - min_seq + 1, missing = expected - received
```

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/530cff0decb4badb746a2f68e50df0e0f8773959/labs/editorial-103/missing-keys-and-ratings), we expected IDs 1 through 3 and indexed three documents. Two had IDs 1 and 3. The third had no sequence number. The first `STATS` puts documents without a sequence number in a group of their own. The second [`COUNT(*)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count) counts that group too, so `missing = 0` even though ID 2 is unverified.

First use [`WHERE labels.seq IS NULL`](https://www.elastic.co/docs/reference/query-languages/esql/commands/where) to find documents without a sequence number in the same run. For the count, insert `WHERE labels.seq IS NOT NULL` before the first `STATS`. In both runs on Elasticsearch 9.6.0 Trial, adding the filter changed `missing` from 0 to 1. Check the original message for its sequence number before reporting coverage or resending ID 2.

Check for documents with more than one sequence number, too. Suppose you sent IDs 1 and 2. One stored document has `[1, 2]` and the other has no ID. If you exclude the document without an ID and [group by sequence number](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by), the first document counts once in each group. You have two documents in storage and one match per ID, but you still can’t tell whether the two events were stored separately.

Before filtering by sequence range, use `WHERE labels.seq IS NULL OR MV_COUNT(labels.seq) > 1` within the same run to find both documents. [`MV_COUNT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/mv-functions/mv_count) counts the values in the field for each document. Compare the extracted IDs with the original messages and rerun the count. If your pipeline deliberately batches events into a single document, reconcile the individual events instead.

In [two runs on 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/76bf0651044f1a70f5ec3eb8587923a0d152445c/labs/editorial-103/sequence-and-subfields), we indexed the same numeric arrays under two mappings. For `[7, 7]`, `MV_COUNT` returned 2 for `long` and 1 for `keyword`. For `[7, 8]`, both returned 2. Keyword [doc values](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/doc-values) keep only one copy of each distinct value. After we rewrote the first document with `[7]`, both returned 1. If a keyword count is 1, check the sender’s original record to see how many sequence values it contained.

`duplicated` counts IDs that repeat. Three copies of one ID give one repeated ID and two extra copies. Consider [two archived runs on a single 9.6.0 Trial node](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation). The input omitted 5,001–5,300 from 1–20,000 and included 12,001–12,050 twice. Each run had 19,750 documents, 19,700 distinct IDs and 50 repeated IDs. Subtracting only the document count gives a shortfall of 250 even though 300 IDs are missing.

### Ten sent and ten stored, yet two missing

The sender recorded IDs 1 through 10. Storage shows `2, 3, 4, 4, 4, 5, 6, 7, 8, 9`. IDs 1 and 10 are missing, and ID 4 appears three times. The observed span of 2–9 reports **zero missing**. Filter to the sender’s range, then [group by sequence](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by). Set both bounds and the expected count from the sender log.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| WHERE labels.seq >= 1 AND labels.seq <= 10
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), stored = SUM(copies), duplicated = SUM(CASE(copies > 1, 1, 0))
| EVAL missing = 10 - received, extra = COALESCE(stored, 0::long) - received
| KEEP received, stored, duplicated, missing, extra
```

The [local test plan and records](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts) fix the sender’s success list at 1 through 10 for one source and run. Each run used a fresh Elasticsearch 9.6.0 node, with Trial specified in the runner. We wrote the complete input and the input missing both ends to separate regular indices. After each `_refresh`, we ran `STATS copies = COUNT(*) BY seq`. The test uses `seq` for the field called `labels.seq` above. We calculated the table from the counts returned for each ID.

| Stage | Stored documents | Distinct IDs | Missing IDs | Extra copies |
| --- | ---: | ---: | ---: | ---: |
| Complete control | 10 | 10 | 0 | 0 |
| IDs 1 and 10 missing, ID 4 three times | 10 | 8 | 2 | 2 |
| Add IDs 1 and 10 | 12 | 10 | 0 | 2 |
| Rewrite both additions with the same document IDs | 12 | 10 | 0 | 2 |
| Remove the two known extra copies of ID 4 | 10 | 10 | 0 | 0 |

The counts matched in both runs at all five stages. As predicted, 12 documents represented 10 distinct IDs after both the initial repair and the retry. Withhold sign-off if either run returns partial results or any count by ID differs from the prediction. We built the gaps and duplicates into the input. This test cannot measure or locate transport loss.

`received` counts distinct IDs within the sender’s range. Three copies of ID 4 give one repeated ID (`duplicated`) and two extra copies (`extra`). Missing both ends gives 8/10, or **80%** coverage.

Can those counts tell us which IDs are missing? Take the [archived ECH responses](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-sequence.json) and compare the observed range with a fixed list of successful sends, IDs 1 through 10. The calculations matched in both archived runs.

| Input in the archive | Missing within observed range | Missing from sender’s list | Extra copies |
| --- | ---: | ---: | ---: |
| Complete | 0 | 0 | 0 |
| Both ends missing, 4 three times | 0 | 2 | 2 |
| 5 and 9 missing, 4 three times | 2 | 2 | 2 |
| Both ends missing, 4 three times, plus 11 | 1 | 2 | 2 |

Omitting IDs 1 and 10 or IDs 5 and 9 gives two missing IDs and two extra copies against the sender’s range. Adding 11 to the first case makes the observed range 2 through 11, with only 10 missing inside it. Exclude 11 from the numerator and investigate it separately. We built the omissions and duplicates into the examples. The run notes list 9.6.0, but the original requests and version response are unavailable. These examples cannot establish version-specific behavior or network loss.

Set the filters to match your source, run and sender range. Run the query above through the first `STATS` to see the stored count for each sequence number. A partial response or a truncated list of rows can hide IDs. Compare the complete results with each successful send for the same source and run. At the cutoff, look up any missing IDs again. Check the retry history for IDs with multiple copies. [Key takeaway](#key-takeaway)

### On the ingest path

Recount missing IDs and extra copies in the [archived UDP records](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled). Each run requested a shutdown of one of two Logstash instances. The reference set for each run contains 64,000 IDs from 0 through 63,999.

| Run | Stored documents | Distinct IDs | Missing IDs | Extra copies |
| --- | ---: | ---: | ---: | ---: |
| [1](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-1-stop-256.json) | 63,706 | 63,706 | 294 | 0 |
| [2](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-2-stop-256.json) | 53,306 | 51,706 | 12,294 | 1,600 |

Subtracting the second run’s stored document count suggests a shortfall of 10,694. Subtracting 51,706 distinct IDs from 64,000 gives 12,294 missing IDs. The 1,600 extra copies account for the difference. These archived IDs cannot tell us the effect of the shutdown request, where loss occurred or what loss rate to expect. Compare paths and receiver counters in [04](../04-syslog-udp/#what-the-lab-showed).

The following example assumes sequence numbers and timestamps. Narrow the investigation to individual minutes and then reconcile against the sender’s ID list.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS got = COUNT(*), lo = MIN(labels.seq), hi = MAX(labels.seq) BY m = BUCKET(@timestamp, 1 minute)
| EVAL span = hi - lo + 1, miss = span - got, pct = ROUND(100.0 * miss / span, 1)
| KEEP m, got, miss, pct
| SORT m
```

Use the minute query only for IDs assigned in event-time order without duplicates. `pct` measures the percentage of gaps within the observed span for that minute. Duplicates can drive it below zero. Check the sender for missing endpoints and entire minutes. A whole missing block of 1,000 below also produces no row.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS BY labels.seq
| EVAL block = FLOOR((labels.seq - 1) / 1000)
| STATS present = COUNT(*), first_seq = MIN(labels.seq), last_seq = MAX(labels.seq) BY block
| WHERE present < 1000
| SORT block
```

Subtract one from a sequence starting at 1 to keep 1–1,000 together. Only block 5 appears in the 20,000-ID example. Its 700 distinct IDs span 5,301–6,000, accounting for every ID except the first 300 in that block. Derive the last block’s expected size from the sender.

What if a whole block goes missing? The second input in the same example omitted 2,001–3,000 and 5,001–5,300 from 1–7,000 and repeated 5,301. Subtracting the document count gives a shortfall of 1,299 even though 1,300 IDs are missing. The query shows only block 5 because block 2 has no rows to aggregate.

The [archived example with blocks of three](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting) repeated 2 and omitted 7–9 from 1–12. After deduplication, blocks 0, 1 and 3 each contain three IDs. Applying `present < 3` gives an empty result even though block 2 is missing. Build the expected block IDs and sizes from the sender’s list and fill absent blocks with zero before comparing.

[`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) is approximate. For exact counts, group by ID and count the groups as in the test. Exclude [partial results](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest) (`is_partial: true`) from sign-off. Check the [row limit](https://www.elastic.co/docs/reference/query-languages/esql/limitations) when exporting groups. If you partition the query, keep all copies of an ID in the same partition.

## When one send fails

A sender tries IDs 1 through 5 in order. Its summary shows four successful sends and one error. The stored IDs are `1, 3, 5, 5`. Which ID needs a replay?

This synthetic example pairs the same stored IDs with two possible sender logs. A successful send means the call returned without an error. You still need to verify receipt.

| Failed send | Successful sends | Successful send missing from storage |
| --- | --- | --- |
| 2 | 1, 3, 4, 5 | 4 |
| 4 | 1, 2, 3, 5 | 2 |

Both cases account for three of four successful sends. Check storage again for ID 4 in the first case and ID 2 in the second. The records leave the cause of the extra copy of ID 5 unknown. Keep the failed send on the sender’s recovery list. At the deadline, check storage again for the missing successful send. If it’s still missing, consult the source and replay history before deciding what to replay. Without a list of successful sends, you can’t tell which ID belongs on which list.

What if even the distinct counts match? Keep the successful sends from the first row, `1, 3, 4, 5`, and change only the stored list to `1, 2, 3, 5`. Each list has four distinct IDs, but only three match. Coverage is 3/4 (75%) of successful sends. Look up ID 4 again and investigate where ID 2 came from. If ID 4 arrives late, all four successful sends are accounted for. ID 2 still needs investigation. [Key takeaway](#key-takeaway)

### Receipt and simulated storage

The [IPv4 loopback test](https://github.com/Munsik/engineering-notes/tree/3b2e86b36a6b2c281aa28abbcb77e6cdf39aa63b/labs/editorial-103/ids-and-source) attempted IDs 1 through 5 over one second. We compared a control with two cases where only message 2 or only message 4 was too large to send. In both runs the socket received all five control messages and all four successful sends in each error case. A mismatch between the successful sends and received IDs or an unexpected error would have invalidated the comparison.

We simulated storage and repair with the same list, `1, 3, 5, 5`, for both error cases. As predicted, when send 2 failed, only ID 4 needed to be added. When send 4 failed, only ID 2 needed to be added. Each addition left five entries with four distinct IDs and one extra copy of ID 5. No replay went to a real store.

## Without sequence numbers: comparing counts

Without a sequence number or another unique ID, compare counts in units both sides can produce. Use the difference to narrow the investigation. Even matching totals leave delivery of individual events unverified.

```sql
FROM logs-*
| WHERE @timestamp >= "2026-11-25T00:00:00+09:00" AND @timestamp < "2026-11-26T00:00:00+09:00"
| STATS docs = COUNT(*) BY data_stream.dataset, host.name, hour = BUCKET(@timestamp, 1 hour)
| SORT data_stream.dataset, host.name, hour
```

- This example covers one day in Korea. Restrict the query if the same `data_stream.dataset` and `host.name` occur in several namespaces. For multiline logs, `wc -l` and event counts differ.
- Agree on a tolerance based on source precision and the contract. Mark a missing sender record as unknown. Skip the ratio if the sender recorded zero. If the sender recorded activity but an hour is absent, distinguish zero arrivals from a failed query.
- Looking by hour reveals whether only certain times or only certain hosts come up short. If it is certain times, suspect collector restarts or peaks. If it is certain hosts, suspect that source's configuration.

## Finding and preventing duplicates

At-least-once setups can produce duplicates. Typical cases are events Agent resent because it did not get an ack, batches resent to another node after a Logstash node stopped, and dual sending.

Use a stable `_id` from the first write. For a regular log data stream, this assumes the same write index and routing. A fingerprint introduced at replay time cannot match an earlier auto-generated ID.

- The [Filebeat deduplication guide](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) shows a fingerprint written to `@metadata._id` and used as the document ID. The [Agent fingerprint processor](https://www.elastic.co/docs/reference/fleet/fingerprint-processor) page has no such example, and its default target field is `fingerprint`. Whether Agent uses `@metadata._id` as the document ID when you target it was not checked. [Agent processors](https://www.elastic.co/docs/reference/fleet/agent-processors) run before Logstash and ingest pipelines. Check that all three fields already exist and remain stable on retries.
- If `beat.stats.libbeat.output.events.duplicates` rises, check the source IDs and output destination. Record duplicates reported by the collector separately from extra copies still in storage.
- If Agent creates the fingerprint and sends through Logstash, put `document_id => "%{[@metadata][_id]}"` in the Logstash Elasticsearch output so that value becomes the document ID. The official Logstash output example also passes `document_id` only when `[@metadata][_id]` exists ([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), [03](../03-no-gap-ingest/#pattern-1-agent-to-several-logstash-nodes)). In the [Kafka example in 03](../03-no-gap-ingest/#back-end-consuming-agents), the ingest pipeline [copies](https://www.elastic.co/docs/reference/ingest-processor/set-processor) `@metadata._id` to `_id` only if the message contains that value. Check the actual Kafka message first.
- To generate the ID in Logstash, set `concatenate_sources => true` on the [fingerprint filter](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-fingerprint) to include all three fields. Choose one of the two configurations below. Do not assume they produce identical hashes. If a data stream [create operation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) conflicts, the [Logstash Elasticsearch output](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) logs a warning and drops the item with status 409 without retrying.

In the [two planned local runs on December 25, 2026](https://github.com/Munsik/engineering-notes/tree/f48e1853867dfe8d494be6361a6287fcd8bb970e/labs/editorial-103/ledger-and-migration), we sent five synthetic events through Logstash 9.5.5 (output 12.1.6) to two regular log data streams in Elasticsearch 9.6.0. Each run used an isolated single node with security disabled. Events e2 and e3 matched on `message`, `host.name` and `@timestamp`. Both `seq` and `event_id` differed. One stream used the three matching fields for the ID. The other added `seq`.

| Stage | Stored with three fields | Stored with `seq` added | New 409 warning lines across both destinations |
| --- | ---: | ---: | ---: |
| Send five events | 4 | 5 | 1 |
| Resend e1 | 4 | 5 | 2 |
| Roll over both streams and resend e1 | 5 | 6 | 0 |

Both runs matched the plan. Logstash exited with code 0 in the first stage even though e3 was missing from the three-field stream. At the final stage, each stream held one e1 with the same ID in each of two generations. Revisit the replay decision if you see a retry or an additional document after a 409 against the same write target. If legitimate events can still share every input to the fingerprint, revise the ID scheme first.

```yaml
# processors on an Agent integration (advanced settings). Document ID link not tested here
- fingerprint:
    fields: ["message", "host.name", "@timestamp"]
    target_field: "@metadata._id"
    method: "sha256"
```

```ruby
filter {
  fingerprint {
    source => ["message", "[host][name]", "@timestamp"]
    concatenate_sources => true
    method => "SHA256"
    target => "[@metadata][_id]"
  }
}
output {
  elasticsearch {
    data_stream => "true"
    document_id => "%{[@metadata][_id]}"
  }
}
```

Costs and caveats:

- Setting `_id` yourself slows indexing, because Elasticsearch has to check whether the ID already exists. The official documentation also recommends auto-generated IDs where possible ([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
- Different events with identical fingerprint inputs get the same ID. With the same write index and routing, a second `create` can fail with a conflict. For logs where the same message appears several times in the same second, include a distinguishing value such as the source's sequence number or file offset.
- A [time series data stream (TSDS)](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds) rejects custom `_id` values. Matching dimensions and `@timestamp` produce a 409 conflict ([Data design 07](../../data/07-time-series/#duplicates-and-document-ids)).
- A regular [data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams) sends new documents to the current write index. After rollover, a new backing index can accept the same `_id`. Search both generations if a retry crosses rollover. Writes after rollover were checked only in the local fingerprint test above; the DLQ replay test did not cover rollover. No test measured throughput cost.

If a fingerprint could collapse distinct events, store it in `fp` and count candidate duplicates first. Set aside documents without `fp` before using `STATS copies = COUNT(*) BY fp | WHERE copies > 1`.

## Counting documents that were not stored

Documents with `_ignored` are already stored. Track failures, indexed documents and recovered IDs separately. A single event can leave both a failure record and a restored document.

| Kind | How to count |
| --- | --- |
| Documents sent to the failure store | `FROM <data stream>::failures \| STATS COUNT(*) BY document.index, error.type` |
| Documents with ignored fields | Count documents containing `_ignored`. Check degraded documents in Data Set Quality and [Data quality in Streams](https://www.elastic.co/docs/solutions/observability/streams/manage-data-quality) |
| Logstash DLQ | Use a separate cursor to count retained events. Disk usage measures bytes. Evicted or discarded events are absent |
| Collector drops | Compare Agent `beat.stats.libbeat.pipeline.events.dropped` with filtering rules. Check Logstash plugin counts against [drop conditions](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-drop) |
| Output drops | Match Agent `beat.stats.libbeat.output.events.dropped` to output logs and [failure handling](../02-where-to-parse/#where-failed-documents-go) |

Starting in Stack 9.2, new `logs-*-*` data streams using the built-in `logs` index template have the [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) enabled. Check the actual setting on existing streams and custom templates. For new streams, set `data_stream_options.failure_store.enabled` in the template. Unhandled ingest pipeline exceptions and mapping conflicts qualify. Backpressure, authorization errors and version conflicts do not.

In the [bulk example](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store), both items return status 201, but only the second shows `"failure_store": "used"`. Count that item as a stored failure. Mark it recovered only after verifying the event at the intended destination. If the value is `failed`, even the failure store could not save the document. Secure the sender’s original record first.

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

Here `@timestamp` records the time of failure and `document.index` identifies the intended write target. Do not add failures over the past day to yesterday’s event count. Verify access such as `read_failure_store` and check field availability. If the query fails on an empty target or returns `Unknown column`, report an unknown state.

## Replaying the Logstash DLQ

When building a replay list, distinguish request failures from item failures under the [Elasticsearch output plugin 12.1.6 retry policy](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch).

- **If the entire request returns HTTP 413**, the plugin retries indefinitely by default. Check the output logs and request size even if the DLQ is empty. To route those events to the DLQ, enable it and set `dlq_custom_codes => [413]` on the output.
- **If an item in an HTTP 200 response returns 400 or 404**, the default policy sends that event to the [Logstash DLQ](https://www.elastic.co/docs/reference/logstash/dead-letter-queues) when enabled. Otherwise the plugin logs the error and drops the event. An enabled DLQ can also capture errors evaluating conditionals.

Fix the cause and read the DLQ through a separate pipeline for replay. Check the installed plugin version separately from the Logstash version reported in the test below.

The [Logstash settings](https://www.elastic.co/docs/reference/logstash/logstash-settings-file) and [DLQ input](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-dead_letter_queue) have the following defaults.

| Setting | Default | Meaning |
| --- | --- | --- |
| `dead_letter_queue.enable` | `false` | Must be on for events to be kept |
| `dead_letter_queue.max_bytes` | 1024mb | Maximum size per pipeline |
| `dead_letter_queue.storage_policy` | `drop_newer` | When full, newly rejected events are dropped. `drop_older` drops the oldest first |
| `dead_letter_queue.retain.age` | None | Logstash checks age on writes and pipeline shutdown, so a reader may still see expired events |
| `commit_offsets` on the input | `true` | Saves the read position |
| `clean_consumed` on the input | `false` | `true` deletes fully read segments and requires `commit_offsets => true` |

Check [when the DLQ input can read an event](https://www.elastic.co/docs/reference/logstash/dead-letter-queues). The temporary file must become a segment first. This happens when the file fills up or after `dead_letter_queue.flush_interval` (5,000 ms by default) has elapsed since the last write. Do not finalize the count based on a zero reading immediately after an error.

This example [converts](https://www.elastic.co/docs/reference/logstash/plugins/plugins-filters-mutate) only `qty` values with units and [builds IDs from three fields](#finding-and-preventing-duplicates). First check that those fields distinguish actual events. The cursor advances even for events skipped by `drop`. Preserve the original records for other errors and list the IDs to repair. The lab’s `dlq.py` below logs every item and forwards only selected events. It also uses different paths and authentication.

```ruby
input {
  dead_letter_queue {
    path           => "/var/lib/logstash/dead_letter_queue"
    pipeline_id    => "main"
    commit_offsets => true
    clean_consumed => false
    sincedb_path   => "/var/lib/logstash/dlq-replay-main.sincedb"
  }
}
filter {
  # Replay only the error that was just fixed
  if [@metadata][dead_letter_queue][reason] !~ /failed to parse field .qty./ or [qty] !~ /^[0-9]+ units$/ {
    drop { }
  }
  mutate { gsub => ["qty", " units$", ""] }
  mutate { convert => { "qty" => "integer" } }
  fingerprint {
    source              => ["message", "[host][name]", "@timestamp"]
    concatenate_sources => true
    method              => "SHA256"
    target              => "[@metadata][replay_id]"
  }
}
output {
  elasticsearch {
    hosts       => ["https://es01:9200"]
    api_key     => "${ES_API_KEY}"
    data_stream => true
    document_id => "%{[@metadata][replay_id]}"
  }
}
```

Run these checks before and after replay.

- **Use a separate `sincedb_path`.** That way the read position does not get mixed up with other DLQ-consuming pipelines.
- **Keep `clean_consumed => false` through verification.** A committed offset does not confirm indexing. Events from the DLQ input [cannot reenter the DLQ](https://www.elastic.co/docs/reference/logstash/dead-letter-queues) on failure. Check retention and capacity before reading the same data with a fresh cursor.
- **Keep the document ID stable across retries.** On a 409, compare the existing document to the source to confirm it represents the expected event.
- **Record the write index before and after replay.** If it rolls over, search both backing indices for the same IDs and count duplicates. In the local test above, an event resent after rollover was stored once more in the new backing index without a 409.
- **This method cannot be used for metrics (TSDS) data streams.** A TSDS builds the document ID from dimensions and `@timestamp` itself and rejects user-defined `_id` values. By default, it also rejects documents whose time falls outside the range of a writable backing index ([Data design 07](../../data/07-time-series/)).

How to reprocess documents in the failure store is covered in [02](../02-where-to-parse/#reprocessing-failed-documents).

## Automated reconciliation and alerts

Here is one way to automate the daily comparison.

1. Schedule an external job to count the previous day’s events per data stream and host. Write results to `recon-daily` with separate run times for the initial and closing counts.
2. Put the source-side counts in the same index. If the source has an API, do it in the same job; otherwise the source owner uploads a file.
3. Use ES|QL in an [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) to return only rows outside tolerance or with new failures. Choose one alert for all matches or a separate alert per row. Monitor missed and failed jobs separately. When selecting a [Kibana connector](https://www.elastic.co/docs/reference/kibana/connectors-kibana), check the separate rows for Server Log and Index versus email and webhook in the [self-managed](https://www.elastic.co/subscriptions) or [Hosted](https://www.elastic.co/subscriptions/cloud) subscription matrix.
4. Watch for sources that stop sending in real time. The rule that finds datasets and hosts with no data for longer than a threshold is in [06](../06-flow-dashboard/#alerting-on-gaps).

## An empty DLQ can hide missing fields

If all eight documents are present, can you search every field? We recounted the December 18, 2026 records from local Elasticsearch 9.6.0 and Logstash 9.5.5. Each input contained two valid records, four with units appended to integer `qty` values and two with invalid `code` values. The setup used a custom template for `logs-ops.dlq-default` and the Logstash DLQ. For each [`ignore_malformed`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/ignore-malformed) setting, two runs started with a fresh stream and an empty DLQ. Their counts matched. The table shows counts per run. This did not test the built-in `logs` template’s failure store behavior.

| Observed after sending eight records | Setting read from the lab index (`true`) | `ignore_malformed: false` |
| --- | ---: | ---: |
| Initially indexed | 8 | 2 |
| Documents with a malformed field in `_ignored` | 6 | Not queried separately |
| Read from DLQ | 0 | 6 |
| Total after first replay → second replay | 8 → 8 | 6 → 6 |

Where the index reported `true`, we found 8/8 documents (100%), but 6/8 (75%) lacked a searchable integer field. Compare [ignored fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field) with the original input and mapping. Rereading the DLQ cannot repair a document it never received.

With `false`, all six DLQ `TRACE` entries showed status 400. None matched the old `cannot be changed from type` condition. The stored records after replay included the four `qty` items with their units removed. That covers 4/4 targeted records but only 4/6 failures. Two `code` errors remained unresolved.

After rereading the same DLQ with a new cursor, the four SHA-256 IDs were unchanged and there were zero additional documents. We do not count that second pass over the same failures as an independent run. These counts cannot establish the number of 409 responses or the recovery rate for other errors.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [dlq.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/dlq.py) · [strict.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/strict.py) · [dlq-1/ignored.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/ignored.json) · [dlq-1/dlq-retry1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/dlq-retry1.json) · [dlq-2/dlq-retry2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-2/dlq-retry2.json)

## Decision guide

The [earlier ten-record example](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) and the [recovery test](https://github.com/Munsik/engineering-notes/tree/e1df2540c1b63e2195ee8ce43b4b65078ccdc96b/labs/editorial-103/first-value-and-counts) illustrate two checks. Once you add IDs 1 and 10, every ID on the sender’s list appears. ID 4 still has three copies, so a path that requires one document per ID cannot pass yet. We marked the extra copies in advance for the test. In production, compare the originals and replay history before deleting any copy.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Even when totals match, check each successfully sent sequence number for gaps and duplicates.** In the ten-record example, the ingest team found ten documents. Three carried sequence number 4. Numbers 1 and 10 were missing.

If each event should produce one document, check the original records for a single sequence number per document. For the same source and run, count stored copies of each number on the sender’s success list. Zero means a possible gap. Two or more indicate duplicates. Defer the delivery rate and recovery list if the sender’s list or search results are incomplete or the sequence numbers are ambiguous.

Check again at the cutoff and remove late arrivals from the list. Review the original events and replay history before resending the rest. After recovery, verify every successfully sent number and record how you handled extra copies.

</aside>

| Situation | Recommendation |
| --- | --- |
| You must substantiate coverage | Record successful source IDs, the interval, query time, missing IDs and extra copies. Withhold sign-off if the expected IDs are unknown |
| The source provides sequence numbers | Compare distinct IDs per source and run within the known range. Use the successful ID list for gaps in the sender’s sequence |
| Duplicates are a business problem | Fingerprint `_id`, built from fields that distinguish events |
| You must retain failures | Check coverage and retention for the failure store and DLQ at each stage. Preserve source records |
| Ingest delay is high | Use p99 to schedule the first count. Recount the same interval at the deadline |

## References

- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
