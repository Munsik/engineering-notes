---
title: "Duplicate and late metrics in Elasticsearch time series data streams"
description: "Check dimensions and timestamp together when investigating duplicate points. For late metrics, verify that a backing index accepts the event time."
translatedFrom: c25ffb4e460b351dd6ab399830ce7bf90ac1f9d5
sidebar:
  label: 07. Metrics and TSDS
  order: 7
---

After a collector recovers, it sends two disk usage readings with the same timestamp. A search returns one point. Did the collector resend a reading, or did two disks end up in one series? Before replaying the backlog, match each source record to its write response in the time series data stream (TSDS).

:::note[Scope]
- We used synthetic metrics on self-managed Elasticsearch 9.5.5 and 9.6.0. We checked the documentation on December 21, 2026.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1 vCPU, 1GB JVM heap). The time range, duplicate and past index experiments used a basic license, storage size was measured on both basic and trial, and downsampling used trial. Experiment code and results are in [`labs/data/time-series/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/time-series).
- Local 9.6.0 tests covered storage by index mode and five-minute downsampling. For duplicates, we compared [item responses and stored points](https://github.com/Munsik/engineering-notes/tree/493efcdbad77984b37b2ceab10c8e56382122731/labs/editorial-103/tsds) on two successive fresh single-node 9.6.0 Basic clusters in Rancher Desktop.
:::

[Key takeaway](#key-takeaway)

## How a TSDS is structured

A TSDS is a data stream created with `index.mode: time_series`. The mapping marks which fields identify a time series (dimensions) and which fields are measurements (metrics) ([Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)).

| Element | Meaning | Example |
| --- | --- | --- |
| dimension | Values that identify a time series. `time_series_dimension: true` | `host.name`, `metric.name` |
| metric | A measurement. In this example, `time_series_metric` is either a `gauge` (current value) or a `counter` (cumulative value that can reset) | `cpu.pct` (gauge), `net.bytes` (counter) |
| `@timestamp` | Measurement time | |

Each distinct combination of dimension values identifies a series. If each host has two disks, check the [mapping](../06-mappings-and-fields/) for a disk identifier marked as a dimension. The host name alone cannot distinguish the two disks.

## Duplicates and document IDs

A TSDS builds the document ID itself from dimension values and `@timestamp`. The [9.5.5 capture](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_b_duplicates.json) shows the following item outcomes.

| Document | Response |
| --- | --- |
| First document | 201 |
| Same dimensions, same time, **different value** | 409 version conflict |
| Same dimensions, one second later | 201 |
| User-supplied `_id` (`my-fingerprint`) | 400. Error saying `_id` must be empty or match the one Elasticsearch generates |

**Can a 409 distinguish a retry from a different measurement?** On 9.6.0 we used `host` and `device` as dimensions and `used` as the gauge. Each run sent six `create` actions for one host in a single [Bulk request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk). Times are relative to the first point of each run.

| Device | Time | Value | Change | Item status, runs 1 / 2 |
| --- | ---: | ---: | --- | --- |
| a | 0 s | 10 | First point | 201 / 201 |
| a | 0 s | 10 | Exact retry | 409 / 409 |
| a | 0 s | 25 | Change only the value | 409 / 409 |
| b | 0 s | 25 | Change only the device from item 3 | 201 / 201 |
| a | 1 s | 25 | Change only the time from item 3 | 201 / 201 |
| a | 2 s | 25 | Separate test with `my-fingerprint` as the ID | 400 / 400 |

Both batches returned HTTP 200 with `errors: true`. Three of six points were stored in each run. Device a still held 10 at zero seconds. Items 2 and 3 conflicted on the same ID, but discarding item 3 loses a distinct source value of 25.

Match `items[].create.status` to the source records in request order. Even if the device, time and value match, remove an item from the replay queue only after confirming a retry at the source. When values differ, keep both records and check for a missing device dimension or timestamp rounding. These writes bypassed the collector. See [Ingest 05](../../ingest/05-count-reconciliation/#finding-and-preventing-duplicates) to reconcile collector counts.

## The time range a TSDS accepts for writes

Use `GET _data_stream/<name>` to inspect the time ranges. Each backing index accepts an `@timestamp` **at or after its start and before its end**. After rollover, an older index can still accept late points while it exists and remains writable. The initial range starts `index.look_back_time` before creation and ends `index.look_ahead_time` after creation. Defaults vary by version. Check the [time ranges](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds) and [index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series).

In the [9.5.5 test](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_a_time_range.json), we sent four points to each of two new streams. The table shows the individual Bulk results.

| Document time | Without failure store | With failure store |
| --- | --- | --- |
| Now | 201 | 201 |
| 1 hour ago | 201 | 201 |
| 3 hours ago | 400. Outside the range of any writable index | 201, sent to the failure store |
| 1 hour ahead | 400. Same error | 201, sent to the failure store |

- With the failure store off, the reference time was 03:59:15 UTC on November 27, 2026. The range ran from 01:59:15 up to, but excluding, 04:08:15. The point from one hour earlier fit. The one from three hours earlier fell outside.
- For future timestamps, check the collector clock. The point one hour ahead exceeded the observed end time.
- With the [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) enabled, both out-of-range items returned 201 with `failure_store: used`. Exclude them from the count of indexed points and investigate the failures. Track backpressure, security errors and version conflicts [separately](../../ingest/02-where-to-parse/#where-failed-documents-go).

### Late data: automatic past backing index creation (9.5)

[Starting with Stack 9.5](https://www.elastic.co/docs/manage-data/data-store/data-streams/set-up-tsds), enabling the cluster setting `data_stream.past_tsdb_index_creation_enabled` allows Elasticsearch to create missing past indices for an existing TSDS. Backfills stop at the retention limit or the first lifecycle action that makes an index read-only, whichever comes first. The setting leaves the future boundary unchanged. These are the results of [one 9.5.5 run](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_c_past_index.json).

| Setting | Document from 5 hours ago | Document from 30 days ago |
| --- | --- | --- |
| Off (default) | 400 | Untested |
| On | 201. A past backing index covering one day is created | 201. Another one-day past backing index is created |

- In the lab, the past backing indices covered one day and had `index.lifecycle.indexing_complete: true`. The data stream had no retention set, so it accepted the 30-day-old document too.
- A past backing index is newly created, but `index.lifecycle.origination_date` is set to its `end_time`, so retention and ILM phases are calculated from the data's time (same page).
- With the setting enabled, the next write in the same past interval used a timestamp 1 minute later. Its 201 tells us nothing about a retry at the original timestamp.
- The cluster setting `data_streams.past_tsdb_index_interval` controls the interval for past indices. For long backfills, check how many indices and [shards](../04-shards-and-bulk/) were created.

## Storage size

100 minutes of metrics from 200 hosts reporting every 10 seconds (120,000 documents, each with 2 dimensions, 1 gauge and 1 counter) were stored with three index modes and measured after a force merge. Here MB means 1,000,000 bytes. For [Basic](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_basic.json) and [trial](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_trial.json), divide the recorded bytes by the document count before rounding.

| Index mode | basic: size | basic: per doc | trial: size | trial: per doc |
| --- | --- | --- | --- | --- |
| standard | 7.2MB | 60.2B | 7.2MB | 59.6B |
| logsdb | 4.9MB | 41.2B | 3.1MB | 25.8B |
| time_series | 4.2MB | 35.2B | 2.0MB | 16.7B |

- Relative to standard under the same license, `time_series` used 58% on Basic and 28% on trial. These records show bytes used without isolating how much each feature saved. Check the actual `_source` mode using the [license comparison in 03](../03-storage-footprint/#without-a-license-synthetic-_source-silently-becomes-stored).
The [Elastic Metrics subscription table and footnote 15](https://www.elastic.co/subscriptions) list [synthetic `_source`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) as an Enterprise feature from 8.17 onward. We took one reading per mode immediately after merging. For sizing, start with the 9.6.0 results checked against file sizes below.

## Downsampling

In the [9.5.5 Trial test](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_e_downsample.json), 200 hosts reported every ten seconds for an hour. We blocked writes to the source index before calling the [downsample API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-downsample). We specified only `fixed_interval: 5m`, using the default `aggregate` method.

| Measurement | Source | Five-minute summaries |
| --- | ---: | ---: |
| Documents | 72,000 | 2,600 |
| Primary bytes immediately after merging | 990,344 | 175,144 |

**You can see how high CPU usage peaked in five minutes, but you lose the exact ten-second interval of the peak.** One sample for `host-0001` covered 20 documents. Its maximum `cpu.pct` was 0.997. Dividing the sum of 9.632 by the value count of 20 gives a mean of 0.4816. Across buckets, divide the combined sums by the combined value counts.

The [downsampling method](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts) determines what survives. For gauges, `aggregate` keeps the minimum, maximum, sum and value count. With `last_value`, each metric retains only its final reading. For counter aggregation, check the version and whether the readings are cumulative or deltas. This single sample cannot establish how resets were handled.

[ILM downsampling](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-downsample) replaces the original index with the summary index and deletes the original. Decide how long investigations require ten-second readings before setting your [retention policy](../05-tiers-and-retention/).

## Storage with free disk space

The earlier 9.5.5 run used a 99% merge high watermark at 96% disk usage. Local 9.6.0 started about 78% free with no overrides. We loaded 200 hosts at ten-second intervals for 100 minutes twice per mode. Each value is primary store bytes divided by 120,000 after merging to one segment, flushing and observing three equal sizes.

| B/doc | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.5 / 45.4 | 41.1 / 40.9 | 39.5 / 48.3 |
| Trial | 59.0 / 59.1 | 25.7 / 25.7 | 25.4 / 16.7 |

On Basic, TSDS exceeded standard in run two. In the Trial pilot, standard measured immediately after the merge ranged from 59.4 to 6.9. The cause remains unresolved. Treat these as historical readings. For sizing, use the file-verified measurements below and repeat with your dimension distribution.

In a separate Trial test aligned to five-minute boundaries, 72,000 inputs produced 2,400 documents both times. Storage fell from 1,776,768 / 2,825,290 bytes to 158,376 each time in 0.4 / 0.2 seconds. With 200 hosts and 12 buckets per host, we expected 2,400 documents. The earlier 2,600 documents averaged 13 buckets per host. The first source timestamp was not recorded, so alignment alone cannot explain the difference conclusively.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [storage.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/storage.json) · [dataenv.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/dataenv.json) · [pilot-storage.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/pilot-storage.json)

## Document counts changed before stored bytes did

Avoid sizing from the earlier table alone. On 9.6.0 we compared identical loads **with and without a store read after 5,000 documents**. In both early-read TSDS runs, `_stats` still showed 208,549 bytes after loading 120,000 documents, merging and flushing. At that point the Lucene file sum for the single primary and `_disk_usage` both reported 3,053,053 bytes in each run. Without the early read, all three measures agreed on 3,052,989 bytes immediately in both TSDS runs. The early-read results also converged later.

Skipping the early read did not guarantee agreement. In standard run two the initial statistic was 6,558,133 bytes against a file sum of 7,116,209. The earlier pilot’s 6.9 B/doc is consistent with a stale reading, but there was no file snapshot then to establish its cause.

We loaded fresh streams again, reversing mode order on the second run. Prefer the table below for this fixture. It divides the file sum by document count after the last three polls agreed with the disk analysis.

| Mode | Run 1 B/doc | Run 2 B/doc |
| --- | ---: | ---: |
| basic standard | 58.73 | 59.29 |
| basic logsdb | 40.98 | 40.89 |
| basic time_series | 48.28 | 48.29 |
| trial standard | 59.17 | 58.91 |
| trial logsdb | 25.66 | 25.70 |
| trial time_series | 25.44 | 25.44 |

Lower values use less space for the same documents. Match timestamps and dimension distributions and cross-check even if successive short polls agree. We ran the potentially expensive [disk analysis](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-disk-usage) only on an isolated single node.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [sizes.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/sizes.json) · [settle.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/settle.json) · [modes.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/modes.json)

## Why one disk disappeared

On host `x`, disk `a` reported 10 and disk `b` reported 25 at the same timestamp. Disk `b` sent the same reading again. We expected one reading per disk. On self-managed Elasticsearch 9.6.0 Basic, we wrote these synthetic readings in order to two streams. Both routed by `host`.

With only the host as a dimension, the responses were 201, 409, 409. Only the 10 from `a` was stored. On a fresh stream with `device` as a second dimension, the responses were 201, 201, 409. We found 10 for `a` and 25 for `b`. In the first stream, both the first reading from another disk and the retry caused conflicts.

Both environments returned the same item statuses and stored values. Missing readings in the original stream still need recovery.

[Inputs and responses](https://github.com/Munsik/engineering-notes/tree/229c76ac9cc0e83ec75ea5fe7003db6050172921/labs/editorial-103/series-and-filters) · [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Changing the measured value can still give you a 409 if the timestamp and dimensions stay the same. Keep the source record.**

A TSDS leaves the measured value out of the document ID. With only the host as a dimension, the 10 from disk `a` was stored and the 25 from disk `b` at the same time returned 409. If you run the collector, compare the device, timestamp and reading with the write response and stored document. For distinct devices, verify both readings in a new stream with a device dimension. Skip replay only after confirming a retry of the same event and checking the stored value.

</aside>

| Situation | Recommendation |
| --- | --- |
| Collecting per-disk metrics | Verify that a dimension distinguishes disks on each host |
| Replaying a backlog | Keep the source records and compare writable ranges with the lifecycle policy |
| Missing readings after a 201 | Check for `failure_store: used` and verify the destination |
| Shortening retention | Keep raw points as long as investigations need the exact time of a peak |
| Estimating storage | Match the subscription and effective `_source` mode, then retest with representative dimensions |

## References

- [Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)
- [Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)
- [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)
- [Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
