---
title: "When to force merge an Elasticsearch index"
description: "Consider force merge only after writes stop. Merging to one segment can temporarily require up to three times the shard size in free space."
translatedFrom: aa01c4eacbf84c97fff88dbad794c34513188a03
sidebar:
  label: 02. Merge and force merge
  order: 2
---

The team wants a nightly job to merge each shard of yesterday’s log index down to one segment. New logs go to the next index, but backfills still write to yesterday’s. Should you schedule the job?

:::note[Scope and prerequisites]
Checked on December 21, 2026. The [earlier experiments](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge) used Elastic Cloud Hosted 9.5.5. The [new trials](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets) used self-managed Elasticsearch 9.6.0 Basic. The [force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) is generally available on Elastic Stack and [unavailable on Elastic Cloud Serverless](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed). With security enabled, you need the `maintenance` index privilege. The separate [write block API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-add-block) used in the lab requires `manage`.
:::

[Key takeaway](#key-takeaway)

## What a merge does

A merge rewrites [segments within a shard](../01-segments/) into larger ones. [Automatic merges](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) reduce the number of segments to search and can reclaim space from deleted documents. Some [change history](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention) may still need to be retained, so a deletion count alone cannot tell you how many bytes you will get back.

## There are two merge policies

The merge policy selects segments to rewrite together. For **Stack 9.0 through 9.6**, the [policy reference](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) uses `@timestamp` when `index.merge.policy.type` has its default value, `unset`. The separate rule for data streams and index modes on that page does not describe these trials. A policy change takes effect the next time the shard starts.

The [9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java) and [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java) sources consult the mapping when configuring the engine. The lookup in [9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java) and [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/mapper/MappingLookup.java) requires a date field named `@timestamp` with either `hasPoints()` or `hasDocValuesSkipper()`, two ways to support range lookups. If the first write created the mapping, today’s mapping alone cannot establish the original choice.

| Automatic merge policy | Selection | Default size setting |
| --- | --- | --- |
| `tiered` (TieredMergePolicy) | Can combine nonadjacent segments. Consider for frequent updates and deletions. | 5 GB |
| `time_based` (LogByteSizeMergePolicy) | Combines adjacent segments only. Consider for mostly chronological appends. | 100 GB |

These are automatic merge defaults from `MergePolicyConfig` in [9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java) and [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java). They neither cap a forced merge’s output nor predict when a particular segment will merge.

### How much work did the merges do?

The [original loader](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js) indexed one million synthetic log entries in batches of 2,000 with a one-second refresh interval, one primary and no replicas. In [run one](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json) and [run two](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run2.json), `merges.total_docs` counted documents across merges. A document contributes again each time it participates.

| Mapping at creation | Documents in merges, run 1 | Run 2 | Searchable segments, runs 1 / 2 |
| --- | ---: | ---: | ---: |
| `@timestamp` | 796,000 | 775,188 | 19 / 21 |
| `ts` | 2,458,193 | 1,822,110 | 5 / 10 |

In [both runs](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/D_policy.csv), `ts` left fewer segments to search but involved 3.09 and 2.35 times as many documents in merges as `@timestamp`, a difference of about 0.74 between ratios. These ratios do not measure elapsed time or physical writes. The policy names are inferred from configuration and code. The dynamic mapping case also changed the structure of another field, so it cannot isolate this comparison.

## When merges slow down indexing

The [merge scheduler](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) prioritizes smaller jobs and regulates disk I/O. If merges fall too far behind, Elasticsearch throttles indexing on the affected shard. The [node’s disk check](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings) accounts for estimated temporary space. New merges wait if they would cross the threshold. Merges already running continue.

Read [statistics for the same shard copy](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats) twice with `GET my-index-000001/_stats/merge,indexing?level=shards`. A positive `merges.current` shows activity, which alone does not establish a backlog. Compare the increases in cumulative milliseconds of merge throttling (`merges.total_throttled_time_in_millis`) and indexing throttling (`indexing.throttle_time_in_millis`). If indexing throttle time also rises while throughput falls, check free space and waiting merges. Start a new baseline if relocation resets the counters.

[The earlier configuration example](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/expunge-by-policy.console) **raised** the allowed disk use to 99% and changed the headroom cap as well. The effects cannot be separated. In production, [make room](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage) before considering any relaxation of the threshold.

## Force merge

### When not to

Defer the nightly job while yesterday’s index still receives backfills. [Force merging](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) can create very large segments. Old versions left by subsequent updates and deletions may then persist through regular merges. Targeting a data stream includes its backing indices, including the write index. Name the specific index that no longer receives writes.

With `max_num_segments=1`, you may need **free space up to three times the shard size**. For example, budget 150 GB for one 50 GB shard. Allow separately for other shards merging concurrently and writes on the same node. If the client disconnects, the [operation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) continues. Even an asynchronous task cannot be canceled.

### When it is fine

Once writes have stopped and there is enough space, compare results on a copy of an index you expect to query for a long time. For example, [approximate k-nearest neighbor search (kNN)](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search) can traverse separate vector graphs per segment. Decide whether a lower average is enough or whether slow requests also need to improve.

If you use index lifecycle management (ILM), read the policy first. The [`forcemerge` action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge) runs in the hot or warm phase and requires `rollover` in hot. Relocating shards may be skipped. Verify the outcome with the [segments API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments).

The [self-managed subscription matrix](https://www.elastic.co/subscriptions) distinguishes regular snapshots from [searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots), which require an Enterprise license. By default, [`searchable_snapshot`](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot) requests a merge to one segment in the preceding phase. From 9.2, it defaults to merging a clone with zero replicas. An earlier ILM force merge makes this step a no-op. Avoid scheduling a duplicate manual job.

### Measured: before and after a force merge

#### Disk usage during the merge

The [earlier Hosted measurements](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json) used two nodes, each with 8 GB of RAM, a 4 GB heap and two virtual CPUs. Divide the largest [sampled](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_peak_samples.csv) primary `store` value by the starting size. One MB is one million bytes.

| Index | Start → observed peak | Peak / start | Samples and spacing |
| --- | --- | ---: | --- |
| [No replica](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json) | 478.3 → 1,416.5 MB | 2.96 | 51 · 278–315 ms |
| [Different index, one replica](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) | 161.6 → 397.9 MB | 2.46 | 12 · 237–293 ms |

Each index was measured once. Both ratios describe total primary size. In the first case the displayed values differ by 938.2 MB. Sampling can miss a higher peak, and primary size differs from node free space. These cases establish neither the effect of a replica nor a minimum free-space requirement.

#### Snapshot increments

[Snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) reuse segments already in the repository. In the [earlier sequence](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/C_snapshot.csv), the first snapshot and the unchanged repeat copied no new files. After the merge all four files, totaling 161.7 MB, were new. In [two separate local trials](https://github.com/Munsik/engineering-notes/tree/648301388b667c32634a42131808388fb4e445da/labs/editorial-103/snapshots), repeating the request on an already merged single segment left the next snapshot with zero incremental bytes both times. Check `stats.incremental.size_in_bytes` in the [completed snapshot status](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-status) for the bytes copied. Estimating a bill also requires retention and pricing.

#### Space saved

In the [earlier records](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw.json), two indices with zero reported deletions shrank from 163.2 to 161.7 MB and from 478.3 to 471.5 MB. Relative to their starting sizes, the reductions were about 0.9% and 1.4%. In contrast, the first [vector trial](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json) grew from 49.2 to 50.9 MB. Segment counts alone cannot predict savings.

### When the size reading stays flat

In the [new experiment](https://github.com/Munsik/engineering-notes/tree/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets) each run used a fresh node. We wrote the same six integers one at a time, refreshing after each write, with one primary and no replicas. We blocked writes and flushed both indices, then set targets of two and one respectively. Here is the first request and the follow-up checks.

```console
POST target-2/_forcemerge?max_num_segments=2
GET target-2/_segments
GET target-2/_stats/docs,store,merge
```

[Run one](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/f3d493ffbde5358d9c443a9f93c416701268f93c/labs/data/merge-targets/raw/run2.jsonl) agreed. **With a target of two, both runs ended with two searchable segments, down from six.** The separate index with a target of one went from six segments to one in both runs. The `.si` filenames matched the [segment list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments). Both targets returned all six original integers. The counts varied by zero across runs.

Yet primary `store.size_in_bytes` read 24,964 bytes both before and immediately after every merge. Do not retry on that reading alone. Check the segments on each shard and the search results first, then read size statistics again later to assess savings. This trial measured neither the later size nor search performance.

### A lower mean can hide a slower tail

The [earlier kNN code](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/lab.js) loaded 30,000 synthetic vectors of 384 dimensions. It set `segments_per_tier` to 64 and refreshed every 750 documents to produce 40 segments. After warm-up it ran the same 200 queries with `k=10` and `num_candidates=100`. In the [run summaries](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/raw_run3.json), the mean is the sum of server-reported `took` values divided by 200 and rounded to one decimal place. This code takes the 199th smallest value as p99. Lower is faster for both.

| Run | Mean, 40 → 1 | p99, 40 → 1 | Repeat after merge, mean / p99 |
| --- | --- | --- | --- |
| 1 | 3.4 → 3.1 ms | 7 → 8 ms | 3.1 / 6 ms |
| 2 | 4.2 → 3.1 ms | 8 → 6 ms | 3.0 / 7 ms |

The [reported means](https://github.com/Munsik/engineering-notes/blob/648301388b667c32634a42131808388fb4e445da/labs/data/segments-and-merge/results/E_knn.csv) fell by 0.3 and 1.1 ms, but p99 rose by 1 ms in the first run. The unmerged case always ran first. Individual timings were not retained, so the percentiles cannot be recomputed. Performance at larger scale and retrieval quality remain untested. Before rollout, use the same queries and candidate count to compare your target percentile and the fraction of relevant documents retrieved.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Evaluate a force merge only once writes have stopped.**

In the first kNN trial the mean fell from 3.4 to 3.1 ms, but p99 rose from 7 to 8 ms. Check that writes have ended and that the node has room for the merge. Defer it if writes resume or space runs low. Even on read-only data, verify the latency target you actually care about.

</aside>

```mermaid
flowchart TD
    A{"Have backfills stopped too?"} -- No --> B["Defer and check write paths"]
    A -- Yes --> C{"Enough space on the node?"}
    C -- No --> D["Make room first"]
    C -- Yes --> E{"Does ILM already handle it?"}
    E -- Yes --> F["Verify each shard and avoid a duplicate job"]
    E -- No --> G["Compare target latency and snapshot bytes on a copy"]
```
