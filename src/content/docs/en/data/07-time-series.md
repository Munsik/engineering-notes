---
title: "Duplicate and late metrics in Elasticsearch time series data streams"
description: "Check dimensions and timestamp together when investigating duplicate points. For late metrics, verify that a backing index accepts the event time."
translatedFrom: f2bc2f118e6424d46fcb7e84dc95345973c52f3e
sidebar:
  label: 07. Metrics and TSDS
  order: 7
---

After a collector recovers, two measurements arrive with the same timestamp. Are they from different devices or is one a retry? In a time series data stream (TSDS), check the dimensions, timestamp and accepted time range together.

:::note[Scope]
- Elasticsearch 9.5.5. The official documentation was rechecked in November 2026.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1 vCPU, 1GB JVM heap). The time range, duplicate and past index experiments used a basic license, storage size was measured on both basic and trial, and downsampling used trial. Experiment code and results are in [`labs/data/time-series/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/time-series).
- Local 9.6.0 tests covered storage by index mode and five-minute downsampling. For duplicates, we compared [item responses and stored points](https://github.com/Munsik/engineering-notes/tree/493efcdbad77984b37b2ceab10c8e56382122731/labs/editorial-103/tsds) on two successive fresh single-node 9.6.0 Basic clusters in Rancher Desktop.
:::

[Key takeaway](#key-takeaway)

## How a TSDS is structured

A TSDS is a data stream created with `index.mode: time_series`. The mapping marks which fields identify a time series (dimensions) and which fields are measurements (metrics) ([Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)).

| Element | Meaning | Example |
| --- | --- | --- |
| dimension | Values that identify a time series. `time_series_dimension: true` | `host.name`, `metric.name` |
| metric | Measurements. `time_series_metric` is `gauge` (goes up and down) or `counter` (only increases) | `cpu.pct` (gauge), `net.bytes` (counter) |
| `@timestamp` | Measurement time | |

Documents with the same dimension values form one time series. Elasticsearch routes and sorts by dimension values, and that affects both storage size and document IDs.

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

Compare `items[].create.status` with the device identifiers at the source. If two disks share a series by mistake, correct the dimensions. We wrote directly to Elasticsearch. See [Ingest 05](../../ingest/05-count-reconciliation/#finding-and-preventing-duplicates) for separate checks of collector counts and duplicates.

## The time range a TSDS accepts for writes

Each TSDS backing index accepts a specific `@timestamp` range (`index.time_series.start_time`, `end_time`). The end time of the current write index advances periodically. After rollover an older index can still accept late documents if it remains writable and their timestamps fall within its range. By default, the first backing index accepts from 2 hours before creation (`index.look_back_time`) to 30 minutes ahead (`index.look_ahead_time`) ([Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds), [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)).

Documents with different timestamps were sent to a newly created TSDS:

| Document time | Without failure store | With failure store |
| --- | --- | --- |
| Now | 201 | 201 |
| 1 hour ago | 201 | 201 |
| 3 hours ago | 400. Outside the range of any writable index | 201, sent to the failure store |
| 1 hour ahead | 400. Same error | 201, sent to the failure store |

- A long collector outage need not cause data loss. **Compare each timestamp with the start (inclusive) and end (exclusive) of each writable index.** The one-hour-old document was indexed normally. With automatic past index creation off, the three-hour-old one fit no range.
- The document dated one hour ahead exceeded the end time observed in this run. Check the source clock and NTP synchronization. Thirty minutes is the default look-ahead setting. The actual end time determines whether a timestamp fits.
- With the [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) enabled, the two out-of-range items in this test returned 201 and went to a separate index. Check the `failure_store` marker and destination before counting a point in the time series. Backpressure, security errors and version conflicts bypass that store ([Ingest 02](../../ingest/02-where-to-parse/#where-failed-documents-go)). With our built-in templates the store was enabled on the new `logs-*-*` stream and disabled on `metrics-*-*`. Check `failure_store.enabled` in `GET _data_stream/<name>` for each stream.

### Late data: automatic past backing index creation (9.5)

From 9.5, with the cluster setting `data_stream.past_tsdb_index_creation_enabled` turned on, a past document outside the range creates a new backing index that covers its time (same Time-bound TSDS page). How far back is accepted is bounded by whichever comes first: the first lifecycle action that makes backing indices read-only (downsample, searchable snapshot and so on) or the data stream's retention period. The period one past backing index covers is set by `data_streams.past_tsdb_index_interval`.

| Setting | Document from 5 hours ago | Document from 30 days ago |
| --- | --- | --- |
| Off (default) | 400 | 400 |
| On | 201. A past backing index covering one day is created | 201. Another one-day past backing index is created |

- In the lab, the past backing indices covered one day and had `index.lifecycle.indexing_complete: true`. The data stream had no retention set, so it accepted the 30-day-old document too.
- A past backing index is newly created, but `index.lifecycle.origination_date` is set to its `end_time`, so retention and ILM phases are calculated from the data's time (same page).
- Past documents scattered over many days create just as many small backing indices. If the backfill covers a long period, check whether the shard count grows ([04](../04-shards-and-bulk/)).

## Storage size

100 minutes of metrics from 200 hosts reporting every 10 seconds (120,000 documents, each with 2 dimensions, 1 gauge and 1 counter) were stored with three index modes and measured after a force merge. Here MB means 1,000,000 bytes. For [Basic](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_basic.json) and [trial](https://github.com/Munsik/engineering-notes/blob/main/labs/data/time-series/results/exp_d_size_trial.json), divide the recorded bytes by the document count before rounding.

| Index mode | basic: size | basic: per doc | trial: size | trial: per doc |
| --- | --- | --- | --- | --- |
| standard | 7.2MB | 60.2B | 7.2MB | 59.6B |
| logsdb | 4.9MB | 41.2B | 3.1MB | 25.8B |
| time_series | 4.2MB | 35.2B | 2.0MB | 16.7B |

- Relative to standard under the same license, `time_series` used 58% on Basic and 28% on trial. These records show bytes used without isolating how much each feature saved. Check the actual `_source` mode using the [license comparison in 03](../03-storage-footprint/#without-a-license-synthetic-_source-silently-becomes-stored).
- Indexing time was similar for all three, 4 to 7 seconds for 120,000 documents.
- The synthetic data has small, simple documents, so ratios for real integration metrics may differ. Use the ratios only as a reference.

## Downsampling

Downsampling stores older time series at a longer interval ([Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)). One hour of 10-second data (200 hosts, 72,000 documents) was downsampled to 5-minute intervals.

| | Original | 5-minute downsample |
| --- | --- | --- |
| Documents | 72,000 | 2,600 |
| Size (after force merge) | 967KB | 171KB |
| Time taken | | 1.4s |

A downsampled document looks like this:

- A gauge (`cpu.pct`) becomes an `aggregate_metric_double` with four values: `min`, `max`, `sum` and `value_count`. The average is `sum / value_count`.
- A counter (`net.bytes`) keeps only the last value of the interval.
- Dimensions stay as they are, and the number of original documents grouped is kept as `_doc_count` (20).

Things to watch in production:

- Downsampling only works on backing indices that are no longer written to (read-only). Actions such as downsample, force merge and searchable snapshot in ILM or data stream lifecycle start only after the backing index's `end_time` has passed (Time-bound TSDS page).
- After downsampling, values at the original interval are gone. Keep the period you need for detecting short spikes or for capacity analysis in the phase before downsampling.
- The document count dropped to about 1/28, but size only to about 1/6, because each gauge becomes four values.

## Storage with free disk space

The earlier 9.5.5 run used a 99% merge high watermark at 96% disk usage. Local 9.6.0 started about 78% free with no overrides. We loaded 200 hosts at ten-second intervals for 100 minutes twice per mode. Each value is primary store bytes divided by 120,000 after merging to one segment, flushing and observing three equal sizes.

| B/doc | standard | logsdb | time_series |
| --- | ---: | ---: | ---: |
| Basic | 59.5 / 45.4 | 41.1 / 40.9 | 39.5 / 48.3 |
| Trial | 59.0 / 59.1 | 25.7 / 25.7 | 25.4 / 16.7 |

On Basic, TSDS exceeded standard in run two. In the Trial pilot, standard measured immediately after the merge ranged from 59.4 to 6.9. The cause remains unresolved. Treat these as historical readings. For sizing, use the file-verified measurements below and repeat with your dimension distribution.

In a separate Trial test aligned to five-minute boundaries, 72,000 inputs produced 2,400 documents both times. Storage fell from 1,776,768 / 2,825,290 bytes to 158,376 each time in 0.4 / 0.2 seconds. Check boundary alignment when comparing with the earlier 2,600 documents.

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

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Changing only a TSDS measurement can still produce a duplicate at the same timestamp and dimensions.**

Changing the reading from 10 to 25 left the timestamp and dimensions unchanged, so the second create still returned 409. Changing only the device returned 201. On conflict, compare the timestamp, all dimensions and the stored value with the source. Otherwise check the writable time range.

</aside>

| Situation | Recommendation |
| --- | --- |
| Designing metrics yourself | Use a TSDS. Define dimensions completely: if a value differs, is it a different series? |
| Some measurements at the same time go missing | Compare item-level 409s with device IDs and check for missing dimensions |
| Collectors can stop for hours | On 9.5 and later, consider `data_stream.past_tsdb_index_creation_enabled`. On earlier versions, expect to lose part of the backlog |
| Rejected metrics need tracking | Enable failure store on metrics data streams too |
| Deduplicating metrics | Check series and time, then distinguish retries from changes to the value |
| Long-term retention | Downsample. Keep the period that needs short intervals in the phase before downsampling |
| Estimating storage | Check the license first. Size differs by close to a factor of two depending on synthetic `_source` |

## References

- [Time series data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds)
- [Time-bound TSDS](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-bound-tsds)
- [Time series index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/time-series)
- [Downsampling concepts](https://www.elastic.co/docs/manage-data/data-store/data-streams/downsampling-concepts)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
