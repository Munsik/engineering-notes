---
title: "Finding missing and duplicate log events with ES|QL"
description: "Compare source, input, output and stored counts for the same interval. Check sequence numbers as well because duplicates can hide missing events in totals."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 05. Count reconciliation
  order: 5
---

The sender recorded 10 events and the destination stored 10 documents. Can you report 100% coverage? Count deliveries and distinct source sequence numbers separately.

:::note[Correction · December 19, 2026]
I removed loss rates and an explanation of where packets went missing because the original send and receive records were unavailable. The revised comparison uses recorded sequence numbers.
:::

:::note[Scope]
- Elastic Agent, Fleet, Logstash and Elasticsearch 9.x. The official documentation was rechecked in November 2026.
- The failure store is GA from Stack 9.1. Data Set Quality is beta.
- ES|QL examples and the reconciliation script are in [`labs/ingest/reconciliation/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/reconciliation).

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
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
| ③ Collector output | Agent output events acked, dropped, failed, duplicates, toomany, failure_store. Logstash events `out`, `filtered`, DLQ | Same as above |
| ④ Elasticsearch | Bulk failures, documents redirected to the failure store | Failure store, collector logs |
| ⑤ Stored | Document count per data stream | `_count`, ES\|QL |

When counts differ between two stages, the cause lies between them.

- Between ① and ②: the network, UDP drops ([04](../04-syslog-udp/)), periods when the collector was down ([03](../03-no-gap-ingest/))
- Between ② and ③: drop processors in the collector, conditional discards, `drop` in Logstash filters, memory queue loss
- Between ③ and ⑤: parsing failures, mapping conflicts, 400/404 sent to the DLQ or dropped ([02](../02-where-to-parse/#where-failed-documents-go))
- ⑤ larger than ①: duplicates

Where to find the collector counters:

- Agent sends its internal metrics to `metrics-elastic_agent.*` data streams. Pipeline events are in `beat.stats.libbeat.pipeline.events.*` (`published`, `filtered`, `dropped`, `failed`, `total`), and output events in `beat.stats.libbeat.output.events.*` (`acked` and others) (per the field definitions of the `elastic_agent` package in elastic/integrations). They are cumulative counters, so calculate the difference over a period.
- For Logstash, `GET _node/stats/pipelines` returns events `in`, `filtered` and `out` per pipeline and plugin ([Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)).

## Time fields and comparison windows

| Field | Meaning | Used for |
| --- | --- | --- |
| `@timestamp` | When the event happened (parsing result) | Comparing with counts at the source |
| `event.ingested` | When Elasticsearch received it | Judging ingest delay and late-arriving data |

On Fleet-managed data streams, the `.fleet_event_ingested_pipeline-1` final pipeline adds `event.ingested`. It drops sub-second precision to save storage (per the Kibana source, `fleet_es_assets.ts`). On paths that do not go through Fleet, add it yourself in an ingest pipeline.

```console
PUT _ingest/pipeline/add-event-ingested
{
  "processors": [
    { "set": { "field": "event.ingested", "value": "{{{_ingest.timestamp}}}" } }
  ]
}
```

Make the comparison window comfortably longer than the ingest delay. For example, if you count "yesterday from 00:00 to 24:00 by `@timestamp`" this morning, late-arriving data is included. If you count the last few minutes, the result always comes up short because some data has not arrived yet. Look at the delay distribution in the panel in [06](../06-flow-dashboard/) to choose the window.

## Finding loss with sequence numbers

If the source adds a sequence number or unique ID, you can count most accurately. The test sender ([`labs/ingest/_sender/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender)) puts a sequence number in `labels.seq` and the test name in `labels.run`.

This first query counts all missing events only when both endpoints arrived.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), duplicated = SUM(CASE(copies > 1, 1, 0)), min_seq = MIN(labels.seq), max_seq = MAX(labels.seq)
| EVAL expected = max_seq - min_seq + 1, missing = expected - received
```

In [two fresh runs on a single 9.6.0 trial node](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation), I omitted 5,001–5,300 from 1–20,000 and sent 12,001–12,050 twice. Both runs stored 19,750 documents with 19,700 distinct IDs, 50 repeated IDs and 300 missing IDs. `duplicated` counts IDs that repeat. Three copies of one ID add one to this count and two to the excess copy count.

### Ten sent and ten stored, yet two missing

Send 1–10 and receive `2, 3, 4, 4, 4, 5, 6, 7, 8, 9`. Both endpoints are missing and 4 arrived twice extra. The observed span of 2–9 reports **zero missing**. Filter to the sender’s range, then [group by sequence](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by). Set both bounds and the expected count from the sender log.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| WHERE labels.seq >= 1 AND labels.seq <= 10
| STATS copies = COUNT(*) BY labels.seq
| STATS received = COUNT(*), stored = SUM(copies), duplicated = SUM(CASE(copies > 1, 1, 0))
| EVAL missing = 10 - received, extra = COALESCE(stored, 0::long) - received
| KEEP received, stored, duplicated, missing, extra
```

| Two fresh ECH 9.6.0 indices | Missing by observed span | Missing by sender range | Extra copies |
| --- | ---: | ---: | ---: |
| Complete | 0 | 0 | 0 |
| Both ends missing, 4 three times | 0 | 2 | 2 |
| 5 and 9 missing, 4 three times | 2 | 2 | 2 |
| Both ends missing, 4 three times, plus 11 | 1 | 2 | 2 |

Counts agreed in both runs. `received` counts distinct in-range IDs. `duplicated` counts IDs repeated at least once (one here). `extra` subtracts distinct IDs from in-range rows. Coverage for the missing endpoints is 8/10, **80%**. For gaps, check counters by stage. For extra copies, check retries and ID generation. Investigate out-of-range values separately. This tests the calculation on indexed fixtures without injecting network loss. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-sequence.json)

### On the ingest path

In the [second run with one of two Logstash nodes stopped](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/path-2-stop-256.json), the sender recorded 64,000 sends and the index held 53,306 rows. Subtraction alone suggests 10,694 missing. Only 51,706 IDs were distinct, so 12,294 were missing. The 1,600 extra copies concealed that many gaps. Compare both runs and the other paths in [04](../04-syslog-udp/#what-the-lab-showed).

The following example assumes sequence numbers and timestamps. Narrow the investigation to individual minutes and then reconcile against the sender’s ID list.

```sql
FROM logs-lab.syslog-*
| WHERE labels.run == "run-01"
| STATS got = COUNT(*), lo = MIN(labels.seq), hi = MAX(labels.seq) BY m = BUCKET(@timestamp, 1 minute)
| EVAL span = hi - lo + 1, miss = span - got, pct = ROUND(100.0 * miss / span, 1)
| KEEP m, got, miss, pct
| SORT m
```

The per-minute formula counts gaps between observed endpoints only when there are no duplicates. Compare with sender records for missing boundaries and entire minutes. A completely absent block of 1,000 below also produces no row.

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

For a second test we omitted 2,001–3,000 and 5,001–5,300 from 1–7,000 and repeated 5,301. Both endpoints arrived, yet subtracting the row count gave 1,299 missing. The query above again returned only block 5. Block 2 had no rows to aggregate. Reconciling against the sender’s list revealed all 1,300 missing IDs.

An empty result can still hide a gap. In [two runs on 9.6.0 with blocks of three](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting), the expected range was 1–12. We repeated 2 and omitted 7–9. After deduplication, blocks 0, 1 and 3 each contained three entries. Filtering for `present < 3` would miss block 2 entirely. Build a list of expected block IDs and counts from the sender and fill absent IDs with zero before comparing.

`COUNT_DISTINCT` is approximate and loses accuracy with many values. That is why the queries above group by sequence number first and then count rows (`COUNT(*)`) and use `SUM(CASE(...))`. Use per-sequence grouping at test scale, and the count comparison below for production data.

## Without sequence numbers: comparing counts

Production data usually has no sequence numbers. In that case, group by a unit the source can also count, and compare.

```sql
FROM logs-*
| WHERE @timestamp >= "2026-11-25T00:00:00+09:00" AND @timestamp < "2026-11-26T00:00:00+09:00"
| STATS docs = COUNT(*) BY data_stream.dataset, host.name, hour = BUCKET(@timestamp, 1 hour)
| SORT data_stream.dataset, host.name, hour
```

- Get the source-side counts in the same units from device statistics, file line counts (`wc -l`), row counts in the source database and so on.
- Agree on a tolerance in advance. Device statistics are usually not exact send counts, so allow something like 0.1%.
- Looking by hour reveals whether only certain times or only certain hosts come up short. If it is certain times, suspect collector restarts or peaks. If it is certain hosts, suspect that source's configuration.

## Finding and preventing duplicates

At-least-once setups can produce duplicates. Typical cases are events Agent resent because it did not get an ack, batches resent to another node after a Logstash node stopped, and dual sending.

The way to prevent them is to give each event a consistent `_id`. When the same `_id` comes in again, it is overwritten or rejected, and only one document remains.

- Beats and Agent use the value as the document ID when the result of the `fingerprint` processor is put in `@metadata._id` ([Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)).
- When the Beats and Agent Elasticsearch output gets a 409 while creating with the same ID, it does not resend and counts the event as `duplicates` (per the beats source, `libbeat/outputs/elasticsearch/client.go`). This value appears as `beat.stats.libbeat.output.events.duplicates` in Agent monitoring, and the default `[Elastic Agent]` dashboard has a panel for it (`elastic_agent` package in elastic/integrations). Use it to count how many duplicates were blocked.
- If Agent creates the fingerprint and sends through Logstash, put `document_id => "%{[@metadata][_id]}"` in the Logstash Elasticsearch output so that value becomes the document ID. The official Logstash output example also passes `document_id` only when `[@metadata][_id]` exists ([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), [03](../03-no-gap-ingest/#pattern-1-agent-to-several-logstash-nodes)). On paths through Kafka, the `_id` is set again in an Elasticsearch ingest pipeline ([03](../03-no-gap-ingest/#back-end-consuming-agents)).
- Logstash passes the value created by the `fingerprint` filter to `document_id` in the Elasticsearch output. Data streams only allow create, so the same ID coming in again returns 409, and the Logstash Elasticsearch output only logs a warning and drops it (Retry policy in the logstash-output-elasticsearch documentation). For deduplication, that is the behavior you want.

```yaml
# processors on an Agent integration (advanced settings)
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
- If the fingerprint fields are identical, legitimately different events are merged into one. For logs where the same message appears several times in the same second, include a distinguishing value such as the source's sequence number or file offset.
- Metrics (TSDS) data streams do not accept user-defined `_id` values. Instead, documents with the same dimensions and `@timestamp` are rejected with 409 ([Data design 07](../../data/07-time-series/#duplicates-and-document-ids)).
- The duplicate check works only within the same backing index, because a data stream writes new documents only to its write index ([Data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams)). In the lab, sending `_create` twice with the same `_id` returned 409 the second time, but with a rollover in between, the second one also succeeded and left one document with the same `_id` in each of two backing indices. If resends overlap with a rollover, duplicates can remain.

If duplicates are costly to prevent, another option is to count them rather than block them. Store the fingerprint in a separate field and count with `STATS COUNT(*) BY fp | WHERE count > 1`, or use the sequence number queries above.

## Counting documents that were not stored

| Kind | How to count |
| --- | --- |
| Documents sent to the failure store | `FROM <data stream>::failures \| STATS COUNT(*) BY document.index, error.type` |
| Documents with partly discarded fields | Count of documents with `_ignored`. Degraded documents on the Data Set Quality (beta) page |
| Logstash DLQ | DLQ directory size and event count. Read it again with the DLQ input to count. Events dropped after it filled up leave no record |
| Dropped in the collector | Agent `beat.stats.libbeat.pipeline.events.dropped`, the difference at the Logstash filter stage (`in` - `out`) |
| Rejected by Elasticsearch and dropped by Agent | Agent `beat.stats.libbeat.output.events.dropped`. Mapping conflicts on data streams without a failure store end up here ([02](../02-where-to-parse/#where-failed-documents-go)) |

From 9.2, the failure store is on by default for newly created `logs-*-*` data streams. For other data streams, turn it on with `data_stream_options` in the index template ([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)).

```sql
FROM logs-*::failures
| WHERE @timestamp >= NOW() - 1 day
| STATS failed = COUNT(*) BY document.index, error.type
| SORT failed DESC
```

Failure store documents have no `data_stream.dataset`, so group failed data streams by `document.index` (checked on lab 9.5.5). In an environment that has never had a failure, the `::failures` target is empty and this query returns an `Unknown column` error. Keep that in mind when using it in an alert rule.

## Replaying the Logstash DLQ

The DLQ only holds failed events so they are not lost. Logstash does not resend them on its own. Once the cause is fixed, you have to read them with the `dead_letter_queue` input and send them again. Two problems come up here: the DLQ may already have filled and dropped some events, and replaying can create duplicates.

DLQ defaults ([Dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)):

| Setting | Default | Meaning |
| --- | --- | --- |
| `dead_letter_queue.enable` | `false` | Must be on for events to be kept |
| `dead_letter_queue.max_bytes` | 1024mb | Maximum size per pipeline |
| `dead_letter_queue.storage_policy` | `drop_newer` | When full, newly rejected events are dropped. `drop_older` drops the oldest first |
| `dead_letter_queue.retain.age` | None | Deletes events older than the given time |
| `clean_consumed` on the input | `false` | With `true`, segments that have been fully read are deleted |

If mapping errors continue for a few days, 1024mb fills quickly. Rejections after that are not kept in the DLQ either. Check the DLQ size every day, and if it is close to the limit, fix the cause first. If you raise the limit, plan the disk to match.

Keep the replay pipeline separate from the original pipeline. The configuration below combines the input options from the official documentation with the method in [finding and preventing duplicates](#finding-and-preventing-duplicates). It repairs only `qty` values with units. See `dlq.py` below for the exact container paths, output target and authentication used.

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

Rules to follow:

- **Use a separate `sincedb_path`.** That way the read position does not get mixed up with other DLQ-consuming pipelines.
- **Keep `clean_consumed => false` until everything is replayed and checked.** If replaying fails, the DLQ must still be there so you can try again. Replayed events that fail again are not put back in the DLQ; they are only logged.
- **Use a fingerprint as the document ID.** If Logstash restarts partway through, it may read from the beginning again. The same ID is blocked with 409.
- **Do not roll over while replaying.** Blocking the same `_id` works only within the same backing index. As shown above, crossing a rollover leaves duplicates.
- **This method cannot be used for metrics (TSDS) data streams.** A TSDS builds the document ID from dimensions and `@timestamp` itself and rejects user-defined `_id` values. It also rejects documents whose time falls outside the range of a writable backing index ([Data design 07](../../data/07-time-series/)).

How to reprocess documents in the failure store is covered in [02](../02-where-to-parse/#reprocessing-failed-documents).

## Automated reconciliation and alerts

This is the setup I use.

1. Every morning, pull the previous day's counts per data stream and host with ES|QL and record them in a separate index (`recon-daily`). Use Workflows or an external scheduler.
2. Put the source-side counts in the same index. If the source has an API, do it in the same job; otherwise the source owner uploads a file.
3. Send an alert when the difference exceeds the tolerance or the failure store count is not 0. Use an ES|QL-based alerting rule.
4. Watch for sources that stop sending in real time. The rule that finds datasets and hosts with no data for longer than a threshold is in [06](../06-flow-dashboard/#alerting-on-gaps).

## An empty DLQ can hide missing fields

On December 18, 2026 we sent eight records through local Logstash 9.5.5 to Elasticsearch 9.6.0. Two were valid, four had units appended to integer `qty` and two had invalid `code` values. We repeated the matrix twice with a fresh stream and DLQ per configuration.

| After sending eight records | Default logsdb | `ignore_malformed: false` |
| --- | ---: | ---: |
| Initially indexed | 8 | 2 |
| Documents with a malformed field in `_ignored` | 6 | 0 |
| Read from DLQ | 0 | 6 |
| Total after first replay → second replay | 8 → 8 | 6 → 6 |

Every count matched across runs. By document count alone the default stream received 100%, yet 6/8 documents (75%) lacked a searchable integer field. When [ignored fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field) rise, compare input formats with mappings. The DLQ cannot repair documents it never received.

With strict parsing, all six failures returned 400. The old `cannot be changed from type` condition matched zero. Checking the actual error and the value format before stripping units restored 4/4 eligible records, or 4/6 of all failures. Two `code` errors still need separate handling. Reading again with a new cursor preserved all four SHA-256 IDs and added zero documents. Both writes targeted the same backing index. This test does not cover rollover.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [dlq.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/dlq.py) · [strict.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/strict.py) · [dlq-1/ignored.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/ignored.json) · [dlq-1/dlq-retry1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-1/dlq-retry1.json) · [dlq-2/dlq-retry2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/dlq-2/dlq-retry2.json)

## Decision guide

We expected IDs 1 through 10 and indexed 10 documents. Grouping by ID with ES|QL returned 8 distinct IDs and three copies of ID 4. The fixture deliberately contained gaps and duplicates. It cannot estimate transport loss. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Reconcile sequence numbers even when sent and stored counts match.**

Three copies of event 4 hid the loss of events 1 and 10 in a batch of 10. Obtain the sender’s range and check for all 10 distinct IDs after replay.

</aside>

| Situation | Recommendation |
| --- | --- |
| You must prove the ingest rate | Compare counters at three points (source, collector, storage) over the same time range every day and keep the records |
| The source can provide sequence numbers | Receive them as a field and count loss and duplicates exactly |
| Duplicates are a business problem | Fingerprint `_id`, built from fields that distinguish events |
| Failed documents must not be lost | Failure store, Logstash DLQ. Check the counts every day |
| Ingest delay is large | Make the comparison window longer than the p99 delay |

## References

- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Data set quality](https://www.elastic.co/docs/solutions/observability/data-set-quality-monitoring)
- [Monitor Elastic Agents](https://www.elastic.co/docs/reference/fleet/monitor-elastic-agent)
- [Logstash node stats API](https://www.elastic.co/docs/api/logstash/operation/operation-nodestats)
- [Logstash dead letter queues](https://www.elastic.co/docs/reference/logstash/dead-letter-queues)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
