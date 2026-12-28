---
title: "Duplicate and late metrics in Elasticsearch time series data streams"
description: "Check dimensions and timestamp together when investigating duplicate points. For late metrics, verify that a backing index accepts the event time."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 07. Metrics and TSDS
  order: 7
tags: [modeling, storage]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

After a collector recovers, it sends two disk usage readings with the same timestamp. A search returns one point. Did the collector resend a reading, or did two disks end up in one series? Before replaying the backlog, match each source record to its write response in the time series data stream (TSDS).

:::note[Scope]
- We used synthetic metrics on self-managed Elasticsearch 9.5.5 and 9.6.0. We rechecked the documentation on series identity, write windows and downsampling on December 27, 2026.
- According to the lab notes, on a local Elasticsearch 9.5.5 node (1 vCPU, 1 GB JVM heap), we tested write windows, duplicates and past index creation on Basic. We measured storage on Basic and Trial and ran downsampling on Trial. The original 9.5.5 result files have no version or node responses, and only the storage results record the license. Experiment code and results are in [`labs/data/time-series/`](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series).
- We repeated the 9.5.5 tests on [four fresh single-node clusters](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146), two on Basic and two on Trial. Each had one CPU and a 1 GiB heap. We saved the version, license, settings and individual write responses separately from the earlier summaries. Use disposable clusters for these tests.
- Local 9.6.0 tests covered storage by index mode and five-minute downsampling. For duplicates, we compared [item responses and stored points](https://github.com/Munsik/engineering-notes/tree/493efcdbad77984b37b2ceab10c8e56382122731/labs/editorial-103/tsds) in two runs on Rancher Desktop, each with a fresh single-node 9.6.0 Basic cluster.
:::

[Key takeaway](#key-takeaway)

## How a TSDS is structured

A TSDS is a data stream created with `index.mode: time_series`. The mapping marks which fields identify a time series (dimensions) and which fields are measurements (metrics) ([Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)).

TSDS is generally available on Elastic Stack and in Elasticsearch, Observability and Security Serverless projects. Vector Database projects don’t support it. The cluster settings and force merges below apply to our self-managed setup.

| Element | Meaning | Example |
| --- | --- | --- |
| dimension | Values that identify a time series. `time_series_dimension: true` | `host.name`, `metric.name` |
| metric | A measurement. In this example, `time_series_metric` is either a `gauge` (current value) or a `counter` (cumulative value that can reset) | `cpu.pct` (gauge), `net.bytes` (counter) |
| `@timestamp` | Measurement time | |

Each distinct combination of dimension values identifies a series. If each host has two disks, check the [mapping](../06-mappings-and-fields/) for a disk identifier marked as a dimension. The host name alone cannot distinguish the two disks.

## Duplicates and document IDs

Elasticsearch generates each TSDS document ID from dimension values and `@timestamp`. The [9.5.5 capture](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_b_duplicates.json) shows the following item outcomes.

| Document | Response |
| --- | --- |
| First document | 201 |
| Same dimensions, same time, **different value** | 409 version conflict |
| Same dimensions, one second later | 201 |
| User-supplied `_id` (`my-fingerprint`) | 400. Error saying `_id` must be empty or match the one Elasticsearch generates |

On both [new 9.5.5 Basic clusters](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146), the same sequence returned 201, 409, 201 and 400. Only two readings were stored. The conflict left the first value, 0.5, unchanged.

**Can a 409 distinguish a retry from a different measurement?** On 9.6.0 we used `host` and `device` as dimensions and `used` as the gauge. Each run sent six `create` actions for one host in a single [Bulk request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk). Times are relative to the first point of each run.

| Device | Time | Value | Change | Item status, runs 1 / 2 |
| --- | ---: | ---: | --- | --- |
| a | 0 s | 10 | First point | 201 / 201 |
| a | 0 s | 10 | Exact retry | 409 / 409 |
| a | 0 s | 25 | Change only the value | 409 / 409 |
| b | 0 s | 25 | Change only the device from item 3 | 201 / 201 |
| a | 1 s | 25 | Change only the time from item 3 | 201 / 201 |
| a | 2 s | 25 | Separate test with `my-fingerprint` as the ID | 400 / 400 |

Both Bulk requests returned HTTP 200 with `errors: true` in the response body. Each run stored three of the six points. The stored reading for device `a` at zero seconds was still 10. Items 2 and 3 conflicted on the same ID. Treating both as retries would discard the only reading of 25 for device `a` at that time.

Match `items[].create.status` to the source records in request order. Even if the device, time and value match, remove an item from the replay queue only after confirming a retry at the source. When values differ, keep both records and check for a missing device dimension or timestamp rounding. These writes bypassed the collector. See [Ingest 05](../../ingest/05-count-reconciliation/#finding-and-preventing-duplicates) to reconcile collector counts.

**Different timestamps can still collide.** In [two runs per mapping](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision) on self-managed 9.6.0 Basic, we sent 10 at 15:29:00.000100Z and 25 at 15:29:00.000200Z for `host=x`, then retried the second point unchanged. With millisecond resolution (`date`) on `@timestamp`, the responses were 201, 409 and 409. Search returned only 10. The producer sent distinct timestamps, but both fell in the same millisecond. That collision rejected 25 on its first attempt.

With [`date_nanos`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/date_nanos) and the same input, we got 201, 201 and 409. Search returned both 10 and 25. Only the retry conflicted. Compare producer records with the actual mapping. In a different setup where the producer truncates timestamps to milliseconds before sending them, changing the mapping can’t recover the missing digits.

## The time range a TSDS accepts for writes

Use `GET _data_stream/<name>` to inspect the time ranges. Each backing index accepts an `@timestamp` **at or after its start and before its end**. After rollover, an older index can still accept late points while it exists and remains writable. The initial range starts `index.look_back_time` before creation and ends `index.look_ahead_time` after creation. In our 9.5.5 test, the default `index.look_ahead_time` was nine minutes. The current [index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series) reference lists a default of nine minutes for 9.6 and four minutes for a planned release, but 30 minutes for 9.0 to 9.5, which differs from our measurement. Don’t assume a default. Check the ranges returned above and the [time ranges](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds) page.

In the [9.5.5 test](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_a_time_range.json), we sent four points to each of two new streams. The table shows the individual Bulk results.

| Document time | Without failure store | With failure store |
| --- | --- | --- |
| Now | 201 | 201 |
| 1 hour ago | 201 | 201 |
| 3 hours ago | 400. Outside the range of any writable index | 201, sent to the failure store |
| 1 hour ahead | 400. Same error | 201, sent to the failure store |

- With the failure store off, the reference time was 03:59:15 UTC on November 27, 2026. The range ran from 01:59:15 up to, but excluding, 04:08:15. The point from one hour earlier fit. The one from three hours earlier fell outside.
- For future timestamps, check the collector clock. The point one hour ahead exceeded the observed end time.
- The [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) has been generally available since Stack 9.1. With it enabled in this test, both out-of-range items returned 201 with `failure_store: used`. Exclude them from the count of indexed points and investigate the failures. Track backpressure, security errors and version conflicts [separately](../../ingest/02-where-to-parse/#where-failed-documents-go).

[Both new Basic runs](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146) reproduced all eight results in the table. The initial window extended two hours back and nine minutes ahead. With the failure store enabled, two points went to the main stream and two to the failure store, even though all four items returned 201. In a separate boundary check with the failure store off, the start timestamp returned 201 and the end timestamp returned 400.

### Late data: automatic past backing index creation (9.5)

[Starting with Stack 9.5](https://www.elastic.co/docs/manage-data/data-store/data-streams/set-up-tsds), you can enable past index creation to fill gaps in an existing TSDS. The setting applies to all TSDSs in the cluster and leaves existing read-only indices closed to writes. Backfills stop at the retention limit or the first lifecycle action that makes an index read-only, whichever comes first. The setting leaves the future boundary unchanged ([time ranges](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)).

We used `data_stream.past_tsdb_index_creation_enabled` in 9.5.5. The current [cluster settings reference](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) marks that name as deprecated and recommends `data_streams.past_tsdb_index_creation_enabled`, but lists the plural name as planned for Stack. Before changing the setting, check which name your version accepts and record the current value.

[We checked the setting names separately on 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision/opt1). Both clusters returned 400 for the plural prefix (`data_streams`), reporting an unknown setting. The singular prefix (`data_stream`) returned 200. We read back `true` and verified that setting it to `null` removed the override. We didn’t backfill data in this test.

These are the results of [one 9.5.5 run](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_c_past_index.json).

| Setting | Document from 5 hours ago | Document from 30 days ago |
| --- | --- | --- |
| Off (default) | 400 | Untested |
| On | 201. A past backing index covering one day is created | 201. Another one-day past backing index is created |

- In the lab, the past backing indices covered one day and had `index.lifecycle.indexing_complete: true`. The stream had no retention period configured and accepted the 30-day-old document.
- Elasticsearch sets `index.lifecycle.origination_date` to `index.time_series.end_time` for past backing indices. Retention and index lifecycle management (ILM) phases use the end of that interval as their reference time ([time ranges](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)).
- With the setting enabled, the next write in the same past interval used a timestamp 1 minute later. Its 201 tells us nothing about a retry at the original timestamp.
- The cluster setting `data_streams.past_tsdb_index_interval` controls the interval for past indices. For long backfills, check how many indices and [shards](../04-shards-and-bulk/) were created.

In the [two new Basic runs](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146), the five-hour-old point was rejected with the setting off. With it on, the identical request, a point one minute later and the 30-day-old point each returned 201. We counted three stored points and two additional backing indices, each covering one day. This test did not set a retention period.

## Storage size

In the original 9.5.5 run, 200 hosts reported every 10 seconds for 100 minutes, producing 120,000 documents. Each document had two dimensions, one gauge and one counter. We indexed the same inputs in three modes and measured storage after a force merge. Here MB means 1,000,000 bytes. For [Basic](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_d_size_basic.json) and [trial](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_d_size_trial.json), divide the recorded bytes by the document count before rounding.

| Index mode | basic: size | basic: per doc | trial: size | trial: per doc |
| --- | --- | --- | --- | --- |
| standard | 7.2MB | 60.2B | 7.2MB | 59.6B |
| logsdb | 4.9MB | 41.2B | 3.1MB | 25.8B |
| time_series | 4.2MB | 35.2B | 2.0MB | 16.7B |

- Relative to standard under the same license, `time_series` used 58% on Basic and 28% on trial. These records show bytes used without isolating how much each feature saved. Check the actual `_source` mode using the [license comparison in 03](../03-storage-footprint/#without-a-license-synthetic-_source-silently-becomes-stored).

Under Elastic Metrics, the [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes the time series database and downsampling in Basic. It lists [synthetic `_source`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) for time series indices as an Enterprise feature starting in 8.17 (footnote 15). The original table shows a single reading per mode immediately after merging. Before estimating capacity, compare it with the repeated measurements below and check your own field distributions.

## Downsampling

In the [9.5.5 Trial test](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/data/time-series/results/exp_e_downsample.json), 200 hosts reported every ten seconds for an hour. The [downsample API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-downsample) has been generally available since Stack 8.7. It requires an index in a TSDS and doesn’t support field- or document-level security on the source. We blocked writes to the source index (`index.blocks.write: true`) before the call. Finish any replays first. We specified only `fixed_interval: 5m`, using the default `aggregate` method.

| Measurement | Source | Five-minute summaries |
| --- | ---: | ---: |
| Documents | 72,000 | 2,600 |
| Primary bytes immediately after merging | 990,344 | 175,144 |

Do not size a deployment from this single post-merge reading.

**You can see how high CPU usage peaked in five minutes, but you lose the exact ten-second interval of the peak.** One sample for `host-0001` covered 20 documents. Its maximum `cpu.pct` was 0.997. Dividing the sum of 9.632 by the value count of 20 gives a mean of 0.4816. Across buckets, divide the combined sums by the combined value counts.

How should you combine windows with different sample counts? In [two runs on a regular 9.6.0 Basic index](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/editorial-103/means-and-scores), we modeled two five-minute windows. One held 10%, 20% and 30%. The other held 100% and one null. [`avg_bucket`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-pipeline-avg-bucket-aggregation) gave equal weight to the two means, 20% and 100%, yielding 60%. To weight each reading equally, divide the sum from [`stats`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-stats-aggregation) by the count of values. In both runs, 160 divided by 4 gave 40%, below the example threshold of 50%. This calculation used synthetic readings.

The [downsampling method](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts) determines what survives. For gauges, `aggregate` keeps the minimum, maximum, sum and value count. The `last_value` method, in technical preview since Stack 9.3, keeps only the final reading of each metric. [Starting in 9.4](https://www.elastic.co/docs/release-notes/elasticsearch), `aggregate` can retain up to two data points for a cumulative counter in an interval if it detects a reset. Don’t infer the number of intervals from the summary document count alone. This single sample cannot establish how resets were handled.

[ILM downsampling](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-downsample) replaces the original index with the summary index and deletes the original. The hot phase also requires a rollover action if you downsample there. [Serverless doesn’t support ILM](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management), so check the data stream lifecycle settings there. Decide how long investigations require ten-second readings before setting your [retention policy](../05-tiers-and-retention/).

Can you downsample a 5-minute summary into 12-minute buckets? The [new interval](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts) must be a multiple of the previous one. A 15-minute interval meets that requirement, but a 12-minute interval doesn’t.

Can a 1-minute histogram of the summary tell you which host spiked first?

[In two runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/c3d8ba51e07101dec75a62efbb0d68c45b135a2c/labs/editorial-103/sample-boundaries), we recorded values at midnight UTC and 1 minute later. Host a had readings of 90 and 10, and host b had 10 and 90. We queried the 5-minute summary in 1-minute buckets. Both hosts showed a maximum of 90 only in the midnight bucket. Running the same query on the raw data showed that b peaked 1 minute after a. The summary timestamp marks the start of the interval. Keep the raw readings if you need to establish the order of the spikes.

## Storage with free disk space

The original 9.5.5 notes mention 96% disk usage and a 99% merge high watermark. The original filesystem statistics and settings response are unavailable. The [four new 9.5.5 clusters](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146) all reported a 95% merge high watermark. We left it unchanged.

After the flush, each primary held 120,000 documents. We waited for three consecutive size readings to match the disk analysis. The table shows bytes per document in runs 1 and 2.

| 9.5.5 | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.372 / 59.325 | 41.061 / 40.979 | 39.488 / 39.489 |
| Trial | 59.422 / 59.964 | 25.700 / 25.749 | 16.703 / 16.703 |

The index settings reported `STORED` for all three modes on Basic and for standard on Trial. They reported `SYNTHETIC` for logsdb and time_series on Trial. These results do not isolate the effect of source storage. Check the actual mode before using the numbers to size a cluster.

Local 9.6.0 started about 78% free with no overrides. We loaded 200 hosts at ten-second intervals for 100 minutes twice per mode. Each value is primary store bytes divided by 120,000 after merging to one segment, flushing and observing three equal sizes.

| B/doc | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.5 / 45.4 | 41.1 / 40.9 | 39.5 / 48.3 |
| Trial | 59.0 / 59.1 | 25.7 / 25.7 | 25.4 / 16.7 |

On Basic, TSDS exceeded standard in run two. In the Trial pilot, standard measured immediately after the merge ranged from 59.4 to 6.9. The cause remains unresolved. Treat these as historical readings. For sizing, use the file-verified measurements below and repeat with your dimension distribution.

In a separate Trial test aligned to five-minute boundaries, 72,000 inputs produced 2,400 documents both times. Storage fell from 1,776,768 / 2,825,290 bytes to 158,376 each time in 0.4 / 0.2 seconds. With 200 hosts and 12 buckets per host, we expected 2,400 documents. The earlier 2,600 documents averaged 13 buckets per host. The first source timestamp was not recorded, so alignment alone cannot explain the difference conclusively.

We shifted the start of the input series in [two new 9.5.5 Trial runs](https://github.com/Munsik/engineering-notes/tree/445ab0604645bb71d89a52e2d7862c1077fa79e7/labs/data/time-series/confirm146). Starting on a five-minute boundary gave 12 buckets per host, or 2,400 documents. Starting 100 seconds later gave 13 buckets per host, or 2,600 documents. Only the 100-second offset produced partial buckets, with 20 samples in the first and 10 in the last per host. Each condition accounted for 72,000 samples in each run. Compare the covered time range and sample counts before treating more summary documents as duplicates.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [storage.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/storage.json) · [dataenv.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/dataenv.json) · [pilot-storage.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/replay/results/pilot-storage.json)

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

Lower values use less space for the same documents. Match timestamps and dimension distributions and cross-check even if successive short polls agree. The [disk usage API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) is experimental on Stack. Its field estimates can add up to less than the index size. We ran this resource-intensive analysis only on an isolated node.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [sizes.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/sizes.json) · [settle.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/settle.json) · [modes.json](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/controlled/results/modes.json)

## Why one disk disappeared

On host `x`, disk `a` reported 10 and disk `b` reported 25 at the same timestamp. Disk `b` sent the same reading again. We expected one reading per disk. On self-managed Elasticsearch 9.6.0 Basic, we wrote these synthetic readings in order to two streams. Both routed by `host`.

With only the host as a dimension, the responses were 201, 409, 409. Only the 10 from `a` was stored. On a fresh stream with `device` as a second dimension, the responses were 201, 201, 409. We found 10 for `a` and 25 for `b`. In the first stream, both the first reading from another disk and the retry caused conflicts.

Each stream produced the same item statuses and stored values in both runs. Writing both readings to the new stream left the original stream with just one reading.

Several attempts on the replay list can refer to a single missing reading. In this example the original stream is missing just the 25 from `b`. If only the 25 from `b` had been stored, the count would be the same but the missing reading would be the 10 from `a`. If the device and timestamp match but the value differs, first check whether the producer issued a correction.

[Inputs and responses](https://github.com/Munsik/engineering-notes/tree/229c76ac9cc0e83ec75ea5fe7003db6050172921/labs/editorial-103/series-and-filters) · [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Decide whether to replay a write that returned 409 only after comparing the source and stored readings.** In a TSDS, a second create request still conflicts if only the measured value changes. The dimensions and timestamp determine the document ID.

With only the host as a dimension, Elasticsearch stored 10 for disk `a`. Disk `b` reported 25 at the same time. Its first write and its retry both returned 409. Those two conflicts represent one missing reading.

If you manage the collector, match the device, timestamp and value in the producer’s records to each item response and stored document. Drop a confirmed retry from the list if its value is already stored. Without the source records, hold the item for review before discarding or resending it. If two disks shared a series, check the write window of a new stream that includes the device as a dimension. After recovery, verify that each disk has exactly one correct reading.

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
