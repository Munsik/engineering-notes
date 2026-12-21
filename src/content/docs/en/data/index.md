---
title: Data design
description: Guidelines for how much data to keep, where to keep it and in what structure, in order from shard internals to storage footprint, shards and bulk, data tiers, mappings and field count, and metrics (TSDS).
translatedFrom: b8dd6fe9d40a4f99c9402625802de25cadc0a5f8
sidebar:
  label: Overview
  order: 0
---

When you are sizing a cluster or under pressure to cut costs, the first questions are usually about data design.
How much more disk does a longer retention period need? How many shards? Where should old data go?
Answering them starts with knowing how data builds up inside a shard. Storage measurements, bulk performance and the force merge before a searchable snapshot all depend on that same structure.

So this series starts with shard internals.

:::note[Scope]
- Elasticsearch 9.x. Each article states its own version and test environment at the top.
- Statements taken from the official documentation link to their source. Judgments and recommendations without a source come from my field experience, and anything not yet verified is marked "(unverified)". Statements checked against source code or by running them name that evidence.
- Measurement code and results are in [`labs/data/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data) in the repository.
:::

## Contents

| # | Topic | Covers |
| --- | --- | --- |
| 01 | [Segment lifecycle](01-segments/) | Shards and Lucene indices, segment files, refresh and search idle, the indexing buffer, translog and flush, deletes and updates, soft deletes and retention leases |
| 02 | [Merge and force merge](02-merge-and-force-merge/) | TieredMergePolicy and LogByteSizeMergePolicy, when merges slow down indexing, when force merge is fine and when it is not, effects on disk and snapshots |
| 03 | [Storage footprint](03-storage-footprint/) | What `best_compression`, synthetic `_source`, logsdb and `logsdb_columnar` shrink and give up, the baseline behind savings figures, behavior that depends on license and template |
| 04 | [Shards and bulk](04-shards-and-bulk/) | Shard size guidelines and limits, how bulk is split per shard, bulk size, multi-tenant design, diagnosing hot spots |
| 05 | [Old data](05-tiers-and-retention/) | Data tiers, fully and partially mounted searchable snapshots, frozen query latency, `_tier` and detection rules, repository rules |
| 06 | [Mappings and field count](06-mappings-and-fields/) | Heap cost per field, how standard, logsdb and failure store behave past the field limit, field names that contain values and `flattened`, `subobjects`, template layers and `@custom`, type conflicts from integration upgrades |
| 07 | [Metrics and TSDS](07-time-series/) | Dimensions and metrics, automatic document IDs and 409s, the writable time range and late data, past backing index creation in 9.5, storage size, downsampling |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| Why is an indexed document not searchable right away? | Elastic Stack defaults to one second. With the interval unset, a shard skips background refreshes after 30 seconds without a search or GET. Serverless defaults to five seconds. | [01](01-segments/#refresh-and-search-idle) |
| Why does disk usage grow when I only update documents? | An update marks the old document as deleted and adds a new one. The old document stays until a merge rewrites its segment. | [01](01-segments/#deletes-and-updates) |
| Should refresh be disabled during bulk loads? | Test `-1` when searches can wait. Restore the original setting after loading. Measure visibility lag if reads must follow writes closely. | [01](01-segments/#measured-how-refresh_interval-shapes-segments) |
| Is it OK to run force merge on a schedule? | Consider it only after writes stop. Rewritten segments can add to the next snapshot. Check the actual incremental bytes. | [02](02-merge-and-force-merge/#when-not-to) |
| How much extra disk does force merge need? | For `max_num_segments=1`, the API warns that free space up to three times the shard size may be needed. The observed 2.46× and 2.96× were peak total primary sizes relative to their starting sizes. | [02](02-merge-and-force-merge/#measured-before-and-after-a-force-merge) |
| Do log and catalog indices merge differently? | On 9.5.5, check whether a date mapping for `@timestamp` existed when the shard opened. Adding it dynamically did not immediately switch the policy on an open shard. | [02](02-merge-and-force-merge/#there-are-two-merge-policies) |
| How much disk does logsdb save? | For 50 hosts on 9.6.0, bytes per document fell by about 65% against `default` and 45% against `best_compression`. Match the host count and license when comparing. | [03](03-storage-footprint/#size) |
| What happens if I enable logsdb on a basic license? | The 9.5.5 and 9.6.0 Basic tests retained the original `_source` in logsdb. Inspect the effective source mode as well as the response code. | [03](03-storage-footprint/#without-a-license-synthetic-_source-silently-becomes-stored) |
| How many documents per bulk? | Increase batch size on the same input and track throughput and rejections. The last 1,000-document requests were 758.1 and 756.5 KiB. Check how many reached each shard. | [04](04-shards-and-bulk/#measured-bulk-size-x-primary-shard-count) |
| Can I split data streams per customer? | With 300,000 documents, three shared streams sustained 3.33 and 3.49 times the throughput of 300 separate streams. Share only if access and retention requirements permit. | [04](04-shards-and-bulk/#measured-300-per-tenant-data-streams-versus-shared-data-streams) |
| How slow is frozen data? | On the ECH partial mount, the first 100-document fetch took 1,832 / 1,789 ms of server time. Repeat medians were 64.5 / 53 ms. Test the deadline on cache misses too. | [05](05-tiers-and-retention/#first-query-and-repeated-queries) |
| Should I raise the limit when I hit the field limit error? | The 9.5.5 calculation uses an estimate of 1,024 bytes per mapper. Check for values in field names and consider restructuring or `flattened`. | [06](06-mappings-and-fields/#field-names-that-contain-values) |
| logsdb never shows field limit errors. Is that fine? | With `ignore_dynamic_beyond_limit` enabled, new fields beyond the limit can remain unmapped. Check `_ignored` and query the field itself. | [06](06-mappings-and-fields/#what-happens-when-the-limit-is-exceeded) |
| Do metrics need fingerprint deduplication too? | On 9.6.0, both retries and changed values returned 409 for the same series and time. Check device IDs and stored values. An arbitrary `_id` returned 400. | [07](07-time-series/#duplicates-and-document-ids) |
| What if a collector stops and then sends its backlog of metrics? | Check the writable time range and `failure_store`. A 201 can indicate storage in the failure store. From 9.5, automatic creation of past indices is an option subject to retention and other limits. | [07](07-time-series/#the-time-range-a-tsds-accepts-for-writes) |
| How do I keep detection rules from querying frozen data? | Check the required lookback first. The space setting `securitySolution:excludedDataTiersForRuleExecution` does not apply to machine learning rules. | [05](05-tiers-and-retention/#queries-and-rules-that-touch-frozen-data) |

## Reading order

Read 01 and 02 first. The later articles assume them when they explain how storage is measured and how force merge works.
06 and 07 can be read on their own, but the storage comparison in 07 assumes the synthetic `_source` explanation in 03.
03, 04 and 05 use the same synthetic log generator ([`labs/_datagen/`](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen)) but can be read independently.
