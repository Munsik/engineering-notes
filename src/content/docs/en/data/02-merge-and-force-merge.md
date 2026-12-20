---
title: "When to force merge an Elasticsearch index"
description: "Consider force merge only after writes stop. Merging to one segment can temporarily require up to three times the shard size in free space."
translatedFrom: 65d3e6ba80c3122a24d28c96c57c3ab337f7760d
sidebar:
  label: 02. Merge and force merge
  order: 2
---

A nightly job would force each shard down to one segment. Late logs still arrive in the target index. Can you count on the space savings measured on an index that no longer accepts writes?

What segments are and why they pile up is covered in [01. Segment lifecycle](../01-segments/).

:::note[Correction · December 19, 2026]
The earlier version said experiment F lowered the disk threshold. The [example settings](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console) raise permitted disk usage from 95% to 99% and change the headroom cap. These values are for the experiment only. I also corrected the claims that a single deletion percentage selects a merge and that the next snapshot always adds the entire index.
:::

:::note[Scope]
- Elasticsearch 9.5.5 (Lucene 10.5.1). The original documentation review was in November 2026. On December 20, 2026, I rechecked the force merge and index statistics APIs against the archived samples.
- Merge policy settings and defaults are not documented in detail today, so I checked them against the Elasticsearch 9.5.5 build commit (`48acba6`) and the Lucene 10.5.1 source. The source file is named next to each statement.
- Measurements use the same environment as [01](../01-segments/): Elastic Cloud Hosted 9.5.5, two hot nodes (8GB RAM, 4GB JVM heap, 2 vCPU each), indices with one primary and zero replicas. The per-copy policy test and one force merge sample series used one replica. Experiment code and results are in [`labs/data/segments-and-merge/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/segments-and-merge).
- The per-policy behavior of `only_expunge_deletes` and the merge disk watermark were also checked on a local single-node Elasticsearch 9.5.5.
- Force merge is not available on Elastic Cloud Serverless ([Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)).
:::

[Key takeaway](#key-takeaway)

## What a merge does

A merge reads several segments and writes them out as one new segment, dropping documents marked as deleted. Once the new segment is open, the old segments are deleted after the next commit ([Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)).

A merge gives you two things:

- Fewer segments to search. A query runs separately on each segment. kNN search in particular has a separate HNSW graph per segment, so fewer segments can make it several times faster ([Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)).
- Disk space back from deleted documents. Documents left behind by updates and deletes only disappear when a merge rewrites their segment. Documents held by a retention lease are the exception (see [01](../01-segments/#deletes-and-updates)).

The cost is the disk IO and CPU to read and rewrite the data, plus extra disk space while old and new files sit side by side until the merge finishes.

## There are two merge policies

Elasticsearch picks one of two merge policies based on the index mapping (source `MergePolicyConfig.java`, `IndexShard.java`).

| | TieredMergePolicy | LogByteSizeMergePolicy |
| --- | --- | --- |
| Applies to | Indices that do not match the condition on the right | Indices whose mapping has an `@timestamp` field of type date |
| Typical examples | Product catalogs, document search, update-heavy entity indices | Data streams, logs, metrics, time-based indices |
| What it merges | Segments of similar size, regardless of position | Only adjacent segments |
| Max merged segment | 5GB | 100GB |
| Segments allowed per level | 8 (`segments_per_tier`) | Merges once 32 accumulate (`merge_factor`) |
| Small segment floor | Segments under 16MB count as 16MB (`floor_segment`) | Same |
| Reclaiming deletes | Considers overall and per-segment deletion percentages, sizes and counts. The default `deletes_pct_allowed` is 20% | No deletion percentage threshold. Deletes affect the size calculation. |

- The caps are the node settings `indices.merge.policy.max_merged_segment` (default 5GB) and `indices.merge.policy.max_time_based_merged_segment` (default 100GB). A source comment explains the high time-based cap: time-based data is usually rolled over anyway, and a low cap would split merges and increase how much gets rewritten. The documentation ([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge), [Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)) only mentions 5GB as the automatic merge cap. The 100GB comes from the source.
- Using LogByteSizeMergePolicy for time-based data has been the default since 8.8.0 ([PR #92684](https://github.com/elastic/elasticsearch/pull/92684); merge factor 32 in [PR #94134](https://github.com/elastic/elasticsearch/pull/94134)).
- The source also explains why deletes are handled differently. A comment notes that `deletes_pct_allowed` and `expunge_deletes_allowed` only apply to TieredMergePolicy and that LogByteSizeMergePolicy has no equivalent (`MergePolicyConfig.java`). Lucene has an open issue on the same gap ([lucene#16701](https://github.com/apache/lucene/issues/16701)).
- It also explains why only adjacent segments are merged. Data arriving in time order gives each segment a non-overlapping time range, so an `@timestamp` range filter either covers a whole segment or skips it entirely, which makes search faster. It also fits the usual pattern of mostly querying recent data.
- `segments_per_tier` and `floor_segment` changed in 9.5. Up to 9.4 they were 10 and 2MB (comparing `MergePolicyConfig.java` on the 9.3 and 9.4 branches with 9.5.5).
- The index setting `index.merge.policy.type` (`unset`, `tiered`, `time_based`) selects the policy explicitly (source). It is not documented, so in production I recommend leaving it at the default. It is a dynamic setting and takes effect immediately. Switching a large index with many accumulated deletes to `tiered` can trigger a burst of postponed delete-reclaiming merges.

At the Lucene level, both policies exclude large segments from merging.
For a segment over half the size cap (2.5GB by default), [TieredMergePolicy](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java#L386-L426) excludes it if either the overall or the individual deletion percentage is at or below the threshold. Exceeding both thresholds does not guarantee a merge. LogByteSizeMergePolicy skips segments at or above its cap.

### The policy is decided once, when the shard opens

Whether `@timestamp` exists is only checked when the shard's engine is created (source `IndexShard.java`, `newEngineConfig`). The engine is created when a shard copy opens, and again during some recovery steps (`rollbackEngineToGlobalCheckpoint`).
So if an index is created without a mapping and the first document's `@timestamp` becomes a date through dynamic mapping, that shard runs TieredMergePolicy until it is reopened. The measurement below confirms this.

Data streams require an `@timestamp` mapping at creation, so they do not have this problem. A copy opened later by a restart, relocation or new replica allocation decides based on the mapping at that time, so copies of the same index can end up with different policies.

I checked this on ECH 9.5.5 with two data nodes. I created an index without replicas, let dynamic mapping turn the first document's `@timestamp` into a date, and then raised replicas to 1. The primary opened before the mapping existed and the replica opened after. I then loaded 300,000 documents in batches of 2,000 (`refresh_interval: 1s`). I ran it twice; each cell shows "run 1 / run 2".

| Copy | Opened | Merges | Documents rewritten by merges | Segments after loading |
| --- | --- | --- | --- | --- |
| primary | before the mapping | 5 / 5 | 714,000 / 694,000 | 2 / 3 |
| replica | after the mapping | 1 / 1 | 228,000 / 228,000 | 12 / 12 |

The primary behaved like Tiered and the replica like LogByteSize. Each copy merges on its own, so the same documents can sit in a different number of segments with a different merge load per copy. Response times can then depend on which copy serves the search. The decision is made when a copy opens, so reopening the index (close and open) gives every copy the same decision.

For a regular index, decide whether to include `@timestamp` from its write pattern:

- **Append-only time-based index**: put `@timestamp` as a date in the index template and it runs LogByteSize from the start.
- **Index with many updates or deletes**: with `@timestamp`, it gets LogByteSize, which is poor at reclaiming deletes. Naming the time field something other than `@timestamp` keeps it on Tiered. Elastic is also considering narrowing this rule to data streams ([elasticsearch#159981](https://github.com/elastic/elasticsearch/issues/159981), open as of November 2026).

### Measured: same data, different policy

Same conditions as the [refresh experiment in 01](../01-segments/#measured-how-refresh_interval-shapes-segments) (1 million documents, `refresh_interval: 1s`, bulks of 2,000), with only the time field changed. Run twice; each cell shows "run 1 / run 2".

| Index | Time field | Policy applied | Merges | Documents rewritten by merges | Bytes rewritten by merges | Merge IO throttle | Segments after indexing |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `refresh-1s` | `@timestamp` (mapped at creation) | LogByteSize | 2 / 2 | 796K / 775K | 134MB / 131MB | 22.3s / 21.7s | 19 / 21 |
| `policy-ts-field` | `ts` | Tiered | 12 / 10 | 2.458M / 1.822M | 405MB / 301MB | 67.0s / 49.4s | 5 / 10 |
| `policy-dynamic-ts` | `@timestamp` (dynamic) | Tiered | 12 / 11 | 1.780M / 1.693M | 542MB / 517MB | 68.5s / 67.5s | 5 / 4 |
| `policy-dynamic-ts`, 600K more after close/open | `@timestamp` (dynamic) | LogByteSize | 1 / 1 | 402K / 406K | 124MB / 125MB | 19.5s / 19.8s | 22 / 21 |

On `policy-dynamic-ts`, dynamic mapping also created a `keyword` subfield for `message`, so its size is not directly comparable. Compare only merge counts and segment counts. Raw results are in [`results/D_policy.csv`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/D_policy.csv).

- Compare only `policy-ts-field` with `refresh-1s`. For one million indexed documents, cumulative documents processed by merges were 2,458,193 versus 796,000 in run 1 and 1,822,110 versus 775,188 in run 2. One document can participate in multiple merges. The Tiered counts were 3.09 and 2.35 times the respective LogByteSize counts.
- LogByteSize collects close to 32 small segments and merges them at once. During indexing the segment count climbed to 40 and dropped to 13. More segments to search, but lower write cost.
- The dynamic `@timestamp` index behaved like Tiered. 11 to 12 merges, the same pattern as the `ts` index. After a close/open reopened the shard, indexing 600,000 more documents triggered only one merge and segments built up to 51 to 52. Both runs switched to LogByteSize.

## When merges slow down indexing

Merges run in the background, but when they fall behind they slow down indexing directly. This is how the pieces fit together ([Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge), [Merge resource limits settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)).

```mermaid
flowchart TD
    A["shard<br/>requests a merge"] --> B{"free thread in the<br/>node merge pool?"}
    B -- no --> Q["queue"]
    B -- yes --> D{"disk usage + expected temporary space<br/>below the merge disk watermark?"}
    D -- no --> Q
    D -- yes --> R["run<br/>(smallest first, automatic IO throttle)"]
    Q --> T{"running + queued merges<br/>above max_merge_count,<br/>and IO throttle already lifted?"}
    T -- yes --> X["throttle indexing<br/>on that shard"]
```

| Limit | Scope | Setting and default |
| --- | --- | --- |
| Merges running at once across the node | Node | Merge thread pool. Default maximum is the number of allocated processors |
| Merges one shard runs at once | Shard | `index.merge.scheduler.max_thread_count`. In 9.5.5 and 9.6.0, half the processors visible to the JVM, rounded down with a minimum of 1 |
| Running plus queued merges per shard | Shard | `index.merge.scheduler.max_merge_count`. `max_thread_count + 5` |
| Disk level at which merges are not started | Node | `indices.merge.disk.watermark.high`. Defaults to the flood stage watermark (95%) with a max headroom of 100GB. Checked every 5 seconds |

**Check the patch version before calculating the per-shard default.** [9.4.4](https://github.com/elastic/elasticsearch/blob/v9.4.4/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51) and [9.5.0](https://github.com/elastic/elasticsearch/blob/v9.5.0/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51) use the processor count allocated to Elasticsearch. [9.4.5](https://github.com/elastic/elasticsearch/blob/v9.4.5/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51), [9.5.1](https://github.com/elastic/elasticsearch/blob/v9.5.1/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51), [9.5.5](https://github.com/elastic/elasticsearch/blob/v9.5.5/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51) and [9.6.0](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/MergeSchedulerConfig.java#L46-L51) use the count visible to the JVM. The two counts can differ. For example, with eight processors visible to the JVM and four allocated to Elasticsearch, the two formulas give limits of two and four concurrent merges per shard. The node-wide pool still limits total concurrency.

- All shards on a node share one merge thread pool. Smaller merges run before larger ones.
- A merge that has already started keeps running when the disk crosses the threshold. Only new merges are held back.
- When queued merges exceed the limit and disk IO throttling has already been lifted, indexing on that shard is throttled. Per a source comment, this limits indexing to one thread per shard (`IndexThrottle` in `Engine.java`).
- Automatic disk IO throttling starts at 20MB per second and adjusts between 5MB and 10GB per second with merge load (source `ThreadPoolMergeExecutorService.java`).

The test nodes had 2 vCPU, so the merge thread pool maximum was 2 (checked with `GET _cat/thread_pool/merge,force_merge?v`).

### Where to see merge activity

Open an index in Kibana Index Management and go to the Statistics tab to find the `merges` section. This is the `policy-ts-field` index from above.

![Statistics tab in Index Management. The merges section shows total 12, total_docs 2458193 and total_throttled_time_in_millis 67020, followed by refresh and flush statistics.](../../../../assets/data/index-stats-merges.jpg)

| Field | Meaning | What to look for |
| --- | --- | --- |
| `merges.current` | Merges running now | Staying above 0 means merges are falling behind |
| `merges.total_docs` | Documents rewritten by merges so far | Compare with `indexing.index_total` to estimate write amplification |
| `merges.total_throttled_time_in_millis` | Time merges spent throttled on IO | Whether disk IO keeps up with merges |
| `merges.total_auto_throttle_in_bytes` | Current merge IO limit (bytes per second) | Staying low means merge load is light |
| `indexing.throttle_time_in_millis` | Time indexing was throttled by merges | Non-zero means merges have blocked indexing |

The same values are available from `GET <index>/_stats/merge,indexing`. Per node, use `GET _cat/thread_pool/merge?v&h=node_name,active,queue`.

## Force merge

Force merge bypasses the merge policy and merges down to the requested number of segments. It flushes by default when it finishes (`flush` parameter, default `true`).

```console
POST my-index-000001/_forcemerge?max_num_segments=1
```

### When it is fine

The documentation recommends it for indices that no longer receive writes ([Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)).

- **Data stream backing indices after rollover**: merging into one segment once writes stop can let searches use simpler, more efficient data structures.
- **Before moving to a searchable snapshot**: the ILM `searchable_snapshot` action force merges first by default (`force_merge_index`, default `true`), because searchable snapshot performance depends on it. Since 9.2 it force merges on a clone with zero replicas (`force_merge_on_clone`, default `true`), so the same merge is not repeated on every replica ([Searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)). This force merge runs on the tier before the phase that holds the searchable snapshot action (hot or warm), so the "up to three times" free space discussed below is needed on those nodes ([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).
- **kNN indices after a bulk load**: segment count directly drives kNN search speed. Besides force merge, the documentation suggests building large segments from the start with `refresh_interval: -1` during the load, and raising `index.merge.policy.max_merged_segment` to 10 to 20GB ([Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)). The `vectordb_document` index mode, GA since 9.5, enables settings that run merges with internal parallelism and no IO throttling (same page).

I loaded 30,000 vectors of 384 dimensions and used `index.merge.policy.segments_per_tier: 64` to produce 40 segments. After warming up, I ran the same 200 queries with `k: 10` and `num_candidates: 100`. The [run summaries](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw_run3.json) show mean `took` before and just after merging to one segment of 3.4→3.1 ms and 4.2→3.1 ms. The reported means differ by 0.3 ms and 1.1 ms. An extra pass after each merge averaged 3.1 ms and 3.0 ms.
In the [table](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/E_knn.csv), p99 rose from 7 to 8 ms in the first run and fell from 8 to 6 ms in the second. The index was about 50 MB and the unmerged condition always ran first. We did not measure cache residency, so the results cannot establish a memory effect. Check retrieval quality and tail latency at the same candidate count before adopting the change.

The ILM `forcemerge` action can be used in the hot and warm phases, and in the hot phase it requires a `rollover` action. With `index_codec: best_compression`, ILM closes and reopens the index before the force merge, so neither reads nor writes work in the meantime ([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).

### When not to

Do not force merge an index that is still receiving writes. The documentation gives two reasons (Force merge API):

- Force merge can produce segments larger than 5GB. When regular merges skip them, later updates and deletes can leave old versions behind and increase disk usage and search overhead.
- [Snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) reuse segments already in the repository. Rewriting many files can increase the bytes transferred for the next snapshot.

The default cap is 5GB for TieredMergePolicy and 100GB for the time-based LogByteSizeMergePolicy. After rollover, check for late writes to the old index and inspect its lifecycle policy for a force merge action.

It is also expensive:

- For `max_num_segments=1`, the [force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) warns that the operation can require **free space** up to three times the shard size.
- A force merge task cannot be cancelled. It keeps running in the background even if the connection drops.
- Each shard runs in the node's `force_merge` thread pool. The default size is `max(1, allocated processors / 8)`, which was 1 on the 2-vCPU test nodes. `thread_pool.force_merge.size` can raise it, but the documentation calls it an advanced setting to increase gradually while watching the cluster ([ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)).

### Measured: before and after a force merge

#### Disk usage during the merge

I set `index.store.stats_refresh_interval: 0s`, reopened the index and requested `max_num_segments=1`. The index had one primary, 22 segments and no replicas. The [collector](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/lab.js) waits 150 ms after checking the task before polling again. The [51 samples](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/C_peak_samples.csv) were **278 to 315 ms apart**. Each time below is the elapsed time at the client. Sizes are in decimal MB.

| Point in time | `store.size` | Relative to original |
| --- | --- | --- |
| Before (22 segments) | 478.3MB | 1.00x |
| 13.7s | 948.0MB | 1.98x |
| 14.3s (highest sample) | 1,416.5MB | 2.96x |
| After (1 segment) | 471.5MB | 0.99x |

The [first series](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw.json) reached 1,416.5 MB at 14,298 ms and fell to 506.6 MB by the next sample at 14,588 ms. The final segment was a compound segment. We did not record individual file sizes during the merge, so we cannot attribute the spike to a particular file or infer how long each phase lasted.

A [different index with one replica](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/raw_run3.json) had six segments across both copies. Its 12 samples were 237 to 293 ms apart. At 2,659 ms, the primary occupied 397.9 MB, up from 161.6 MB. The [total for both copies](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats) was 720.9 MB in that sample and 322.9 MB in the last one. The samples do not establish when each copy started merging. Check free space on each node holding a copy.

We sampled each configuration once. The starting size and segment count also differed. These runs cannot isolate the cost of a replica. The archives do not show whether both timers excluded the final wait. I removed the claim about the duration of the merge. The revised collector now records the time to observe completion separately from the five-second wait for the final size.

The [observed peaks of 2.46 and 2.96 times the starting primary size](https://github.com/Munsik/engineering-notes/blob/main/labs/data/segments-and-merge/results/C_forcemerge.csv) include the original data. For example, growth from 478.3 MB to 1,416.5 MB adds 938.2 MB. Sampling can miss higher peaks. Do not use this difference as the minimum free space needed to run the operation.

#### Snapshot increments

An index with 19 segments and 163MB was snapshotted before and after a force merge. The repository was the Elastic Cloud Hosted default, `found-snapshots`.

| Snapshot | New files uploaded | New bytes uploaded | Total size |
| --- | --- | --- | --- |
| 1. Before force merge | 0 | 0MB | 163.2MB |
| 2. Again, no changes | 0 | 0MB | 163.2MB |
| 3. After force merge | 4 | 161.7MB | 161.7MB |

All 161.7MB in the third ECH snapshot consisted of new files. That observation alone cannot predict daily repository growth. In [two local 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/snapshots/) we blocked writes, merged four segments into one and observed new files in the next snapshot. Repeating the request with one segment and no new writes added zero bytes in both runs. Check `stats.incremental.size_in_bytes` in snapshot status and account for retention when estimating storage costs.

#### Space saved

With no deleted documents, `store.size` fell from 163.2MB to 161.7MB (about 0.9%) and from 478.3MB to 471.5MB (about 1.4%). The savings were small in these two cases. We merged before comparing storage to hold the segment count constant.

### Reclaiming deleted documents only: only_expunge_deletes

`only_expunge_deletes=true` rewrites only segments that contain deleted documents. Which segments it picks depends on the merge policy (source `MergePolicyConfig.java`, Lucene `LogMergePolicy.java`).

- **TieredMergePolicy**: skips segments whose delete ratio is at or below `index.merge.policy.expunge_deletes_allowed` (default 10%). It does not merge down to one segment.
- **LogByteSizeMergePolicy** (`@timestamp` indices): no such threshold. Every segment with even one deleted document is rewritten, and adjacent segments like that are combined, up to `merge_factor` (32) at a time. The merge size cap is not checked either.

Checked on a local single-node 9.5.5 with 4 segments, each with 2% of its documents deleted. The `ts` index kept all 4 segments and their deleted documents; the `@timestamp` index merged into one segment and all deleted documents disappeared (measured). The requests to reproduce it are in [`labs/data/segments-and-merge/expunge-by-policy.console`](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console).

In [the update measurement in 01](../01-segments/#measured-updating-the-same-documents-repeatedly), the 8% figure divides 16,000 deletion markers by 200,000 live documents across the shard. We lack the per-segment fractions. The markers disappeared after lowering the threshold to zero, but we cannot separate that change from the preceding merge.
The `only_expunge_deletes` option still triggers a force merge. Following the [disk usage guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/disk-usage), consider it only once writes have ended. While writes continue, check normal merge progress and disk headroom first.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Evaluate a force merge only once writes have stopped.**

In the first kNN trial the mean fell from 3.4 to 3.1 ms, but p99 rose from 7 to 8 ms. Check that writes have ended and that the node has room for the merge. Defer it if writes resume or space runs low. Even on read-only data, verify the latency target you actually care about.

</aside>

```mermaid
flowchart TD
    S["force merge<br/>or not?"] --> W{"still receiving<br/>writes or updates?"}
    W -- yes --> N1["Defer force merge<br/>Check background merges and disk"]
    W -- no --> SS{"moving to a<br/>searchable snapshot?"}
    SS -- yes --> I1["leave it to the default force merge<br/>in ILM searchable_snapshot"]
    SS -- no --> G{"kept long and searched often?<br/>(warm retention, kNN index)"}
    G -- no --> N2["not needed"]
    G -- yes --> D{"free disk on the node ≥<br/>shard size x 3 x<br/>force_merge pool size?"}
    D -- yes --> F["Compare cost and benefit on read-only data<br/>Run only if warranted"]
    D -- no --> N3["free up disk first"]
```

| Situation | Recommendation |
| --- | --- |
| Log and metrics data streams | ILM warm phase `forcemerge` after rollover, or the default force merge of the searchable snapshot action. Do not run it by hand in the hot phase |
| Frequently updated indices | Track background merges and deleted documents. Consider a force merge only after writes end |
| Initial loads followed by reads only, including kNN | Disable refresh only if searches can wait. Temporarily use zero replicas only if the source can be replayed. [Restore settings after loading](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) and check replica allocation before considering a merge |
| Nodes whose disk is already highly used | Calculate free space before a force merge. Merges are not started near flood stage, so once merges fall behind, indexing slows down too |
| Suspecting merges are slowing indexing | Look at `indexing.throttle_time_in_millis`, `merges.current` and `merges.total_throttled_time_in_millis` together. Start by lengthening the refresh interval and adjusting bulk size |

Watch the direction of the disk threshold. On the local 9.5.5 node, insufficient free space held up the `_forcemerge` request and produced warnings every 5 seconds. [Experiment F’s example](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/data/segments-and-merge/expunge-by-policy.console) raises the permitted **used** percentage from 95% to 99% and changes the headroom cap. The two changes prevent attributing the effect to either one alone. Copying these settings into production risks filling the disk. Finish writes and secure free space first.

The `force_merge` thread pool size limits concurrency on a node. A conservative space budget assumes every worker handles a shard as large as the largest one and reserves three times that size per worker. With a pool of 2 and 50GB shards, that gives 300GB. Actual additional usage depends on concurrency and segment layout. Leave room for unrelated writes as well.

## References

- [Merge settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge)
- [Merge resource limits settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/merge-settings)
- [Force merge API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge)
- [ILM force merge action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-forcemerge)
- [ILM searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Tune approximate kNN search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/approximate-knn-search)
- [Tune for indexing speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed)
- Elasticsearch PRs and issues: [PR #92684](https://github.com/elastic/elasticsearch/pull/92684), [PR #94134](https://github.com/elastic/elasticsearch/pull/94134), [elasticsearch#159981](https://github.com/elastic/elasticsearch/issues/159981)
- Lucene issue: [lucene#16701](https://github.com/apache/lucene/issues/16701)
- Elasticsearch 9.5.5 source: [`MergePolicyConfig.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java), [`IndexShard.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/shard/IndexShard.java), [`ThreadPoolMergeScheduler.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/ThreadPoolMergeScheduler.java), [`ThreadPoolMergeExecutorService.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/ThreadPoolMergeExecutorService.java), [`Engine.java`](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/Engine.java)
- Lucene 10.5.1 source: [`TieredMergePolicy.java`](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/TieredMergePolicy.java), [`LogMergePolicy.java`](https://github.com/apache/lucene/blob/releases/lucene/10.5.1/lucene/core/src/java/org/apache/lucene/index/LogMergePolicy.java)
