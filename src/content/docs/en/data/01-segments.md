---
title: "How Lucene segments change inside an Elasticsearch shard"
description: "A document can become searchable before space from its previous version is reclaimed. Check refresh when GET and search disagree, and check merges and file references when storage stays high."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Segment lifecycle
  order: 1
tags: [modeling, performance, storage]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

You just wrote a document. A lookup by ID finds it, but search returns nothing. Later, search finds the document, yet the old version still takes up space. Will waiting solve both problems?

:::note[Scope]
We checked the documentation against the December 21 test records on December 28, 2026. We compared operation order on [self-managed Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order) with periodic refresh disabled. Bulk loads and repeated overwrites come from a separate [Elastic Cloud Hosted 9.5.5 lab](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge). Each index had one primary and no replicas unless a single replica is explicitly noted.
:::

[Key takeaway](#key-takeaway)

## A shard is a Lucene index

A segment groups documents inside a shard. [Lucene can open new segments for search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) before a full commit. A [GET by ID](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get) is real time by default, so it can find a document that an ordinary search does not see yet.

In the [segments API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments), `search` tells you whether a segment serves searches and `committed` whether it has been committed to disk. [CAT output](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-segments) calls the search column `searchable`. Read both flags on the same shard copy. A segment can count toward both totals or neither.

With security enabled, GET by ID requires `read` on the index. Segment and stats requests require index `monitor`. CAT also requires cluster `monitor`. Security was disabled in the isolated lab below.

## From one document to search

A [refresh](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh) makes recent changes visible to search. A [flush](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-flush) performs a Lucene commit and starts a new transaction log (translog) generation. With the [default durability setting](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog) of `request`, a write succeeds only after the primary and all allocated replicas sync and commit their translogs. That acknowledgment does not imply a Lucene commit.

Explicit refresh and flush requests require the `maintenance` index privilege. The diagram shows the two sequences observed with periodic refresh disabled and the same two documents in each index.

```mermaid
flowchart TD
    A["Write two documents"] --> B["Refresh first"]
    A --> C["Flush first"]
    B --> D["2 hits, 0 committed segments"]
    C --> E["0 hits, 1 committed segment"]
    D -->|Flush| F["2 hits, 1 committed segment"]
    E -->|Refresh| F
```

### What changed after the first operation

We set `refresh_interval: -1` on two indices and wrote the integers 1 and 2 under IDs 1 and 2 in each. We ran refresh first on one index and flush first on the other. At each stage we fetched ID 1, ran a search, then read segments and [primary shard stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats). These readings were sequential. The GET itself could affect internal state.

[Run one](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run2.jsonl) each used a fresh node and recorded 50 request and response pairs, including version and license checks. Two pilot runs returned empty settings responses. We excluded both pilots and removed `flat_settings=true` from the settings requests before the two recorded runs. The values below matched across runs.

The searches used `size=0`. We counted matches using `hits.total.value` with `relation` equal to `eq` in both runs. Pending operations are the primary’s `translog.uncommitted_operations`. Commit in the table means Lucene commit.

| Sample | Hits / pending operations | Segments, searchable / committed |
| --- | ---: | ---: |
| After writing | 0 / 2 | 0 / 0 |
| Refresh only | 2 / 2 | 1 / 0 |
| Flush only | 0 / 0 | 0 / 1 |
| Both operations, either order | 2 / 0 | 1 / 1 |
| Replace ID 1 and refresh | 2 / 1 | 2 / 1 |

Immediately after the writes, the searchable and committed counts were both zero. The listing still contained one segment with two documents. Both `search` and `committed` were false.

ID 1 was readable at every stage. After flush alone, no operations were pending, yet search found nothing. After refresh alone, two operations were pending and search found both documents. Commit status alone would give the wrong answer in both cases. We did not measure time to search visibility under default settings or recovery time after a failure.

### Refresh and search idle

The [Stack default interval](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) is one second. If `index.refresh_interval` is unset, a shard skips background refreshes after 30 seconds by default without a search or GET. If a refresh is pending, the next search waits for it on that shard. Setting `1s` explicitly opts out of this optimization.

- If a write must be searchable on acknowledgment, consider [`refresh=wait_for`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter). It normally waits for the next refresh. With the interval set to `-1`, the wait can continue indefinitely until something else triggers a refresh. If the shard has no listener slots left and a new request forces a refresh, the response reports `forced_refresh: true`.
- For [bulk loads](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) that can defer searches, test `-1` and restore the prior setting afterward. Elastic Cloud Serverless defaults to `5s` and accepts `-1` or at least `5s`.

### Buffers and commits

On self-managed nodes, shards share an [indexing buffer](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings). It defaults to 10% of heap with a default minimum of `48mb` for percentage settings. Under pressure the [9.5.5 memory controller](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/indices/IndexingMemoryController.java) cycles through shards to request buffer writes. The [engine](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/InternalEngine.java) may write a pending segment or reclaim version map memory through an internal refresh or a flush. An internal refresh alone does not establish visibility to ordinary searches.

The [9.6.0 settings requests](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) returned defaults for four indices. The translog flush thresholds were `10gb` and `1m`, with a sync interval of `5s`. The [9.5.5 age threshold](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/IndexSettings.java) was also one minute. These values cannot identify what triggered a particular flush. Default durability in both runs was `request`. With `async`, a failure can lose acknowledged writes since the last sync.

In 9.5.5, the writer [packs new segments by default](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/EngineConfig.java) to reduce file handles. The [merge setting](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java) `index.compound_format` defaults to `1gb`. Check the `compound` flag on each segment.



### Measured: how refresh_interval shapes segments

[Experiment A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/lab.js) ran on November 25, 2026 on two Hosted 9.5.5 hot nodes with 8 GB of memory, 4 GB of heap and two vCPUs each. For each condition we sent one million synthetic logs generated with the same seed in batches of 2,000. Only the unset case waited 40 seconds before loading, so idle state also varied.

The saved summaries for [run one](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json) and [run two](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw_run2.json) show the samples taken 15 seconds after loading, before manual refresh. One MB is one million bytes.

We sent one million documents per condition, but the primary shard’s `docs.count` varied at the time of the sample. Before manual refresh it was 968,000 and 972,000 with the interval unset, and 741,901 and 744,000 at `-1`. Both runs at `1s` and `30s` already showed one million. After manual refresh, all four conditions showed one million in both runs. The earlier counts alone cannot establish data loss or support a comparison of storage cost per document.

| Interval and run | Segments, searchable / committed | Primary store (MB) |
| --- | ---: | ---: |
| Unset, run 1 | 0 / 3 | 159.9 |
| Unset, run 2 | 0 / 3 | 160.1 |
| `1s`, run 1 | 19 / 27 | 218.0 |
| `1s`, run 2 | 21 / 27 | 216.4 |
| `30s`, run 1 | 4 / 2 | 161.6 |
| `30s`, run 2 | 4 / 2 | 161.6 |
| `-1`, run 1 | 0 / 1 | 148.3 |
| `-1`, run 2 | 0 / 1 | 148.3 |

The [comparison](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/A_refresh.csv) reports cumulative external refreshes (`refresh.external_total`). Both runs recorded 2 with the interval unset, 2 at `-1` and 5 at `30s`. At `1s` the counts were 83 and 84. In both runs the cumulative merge count was 2 at `1s` and 0 elsewhere. Without a baseline before loading, we cannot tell whether initialization accounted for both external refreshes.

The primary store at `1s` was larger than at `30s` by 35.0% in the first run and 33.9% in the second. We divided the difference in unrounded bytes by the corresponding `30s` value. These post-load samples cannot predict long-term storage costs.

### Files held by the commit point

In the first run at `1s`, the listing contained 45 segments. The 19 searchable and 27 committed segments add up to 46, so at least one belonged to both sets. A later sample after a flush listed 19 segments and a primary store of 163.2 MB. Run two has no equivalent sample. We cannot establish that the reduction repeated or attribute all of it to the flush.

[Store statistics in 9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/store/Store.java) use a ten-second cache interval by default. Resample the same shard copy at comparable merge and commit stages. An open [point in time (PIT)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time) can keep older segments on disk after a merge.

We did not measure space reclaimed by opening and closing a PIT in this comparison. The presence of an open PIT alone cannot establish the cause of a size difference.



### Measured: where the storage goes

In the [first run of A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json), the index with periodic refresh disabled used 105.3 MiB for stored fields, 32.0 MiB for the inverted index, 8.1 MiB for doc values, 6.7 MiB for points and 1.0 MiB for norms. One MiB is 1,048,576 bytes. Stored fields accounted for 68.8% of the 160,450,378 bytes across these five categories.

The experimental [`_disk_usage` API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) requires `run_expensive_tasks=true` because the analysis is costly. By default, it flushes before analysis. In the 9.6.0 sequencing test, we issued this request last for each index. Sizes of fields compressed together are estimates. To quantify savings, [reindex the same input](../03-storage-footprint/) before treating the estimated size of `_source` as recoverable space.

## Deletes and updates

[Segments](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) are immutable. Even the [Update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update) reindexes a changed document. In the 9.6.0 test we used `PUT` with `refresh=true` to replace the value of ID 1 from 1 to 3. GET returned 3 on both paths in both runs. The primary still held two live documents and now showed one deletion marker. The searchable segment count rose from one to two. We did not measure when files were reclaimed.

Elasticsearch can retain deleted versions for [history replay](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention). The [internal field](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/common/lucene/Lucene.java) in 9.5.5 is `__soft_deletes`. A history retention lease expires after 12 hours by default, but it can be renewed. This is no deadline for reclaiming space.

### Measured: updating the same documents repeatedly

In Hosted 9.5.5 experiment B we indexed 200,000 documents and overwrote the same IDs five times. The [no-replica](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update.csv) and [one-replica](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update_replica1.csv) cases each ran once under different conditions. Both deletion counts and sizes in the table cover only the primary. These two observations cannot isolate the effect of adding a replica.

| Stage | No replicas, deleted / MB | One replica, deleted / MB |
| --- | ---: | ---: |
| Initial load | 0 / 31.6 | 0 / 31.6 |
| First replacement | 200,000 / 62.8 | 0 / 91.6 |
| Fifth replacement | 16,000 / 86.8 | 34,000 / 98.5 |
| `only_expunge_deletes` | 16,000 / 34.1 | 10,000 / 33.1 |
| Repeat with `expunge_deletes_allowed` set to 0 | 0 / 31.5 | 0 / 31.6 |

Without replicas, the first replacement brought storage to about 1.99 times the initial bytes. Later, storage fell from 86.8 MB to 34.1 MB while the deleted count stayed at 16,000. The second cleanup followed the first on the same index. The starting states differed, so the setting alone cannot explain the change. Consider [force merge](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-forcemerge) only after writes stop. The [next article](../02-merge-and-force-merge/) covers that decision.

:::note[Correction · December 21, 2026]
Dividing 16,000 by 200,000 live documents gives 8%. Including deletion markers in the shard total gives 16,000 / 216,000, about 7.41%. Neither is a per-segment deletion fraction. With no per-segment denominators saved at that stage, we cannot tell why a segment was skipped.
:::

In a [separate 9.6.0 trial-license test](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/deletes), we deleted two of ten documents and refreshed. In both runs, `_count` returned 8 and the primary reported 4 in `docs.deleted`. Check request logs to count delete requests. This statistic cannot tell you how many requests ran or when the next merge will occur.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Investigate search visibility and disk space reclamation separately.**

If only GET by ID succeeds, check the refresh interval and search criteria on the same index. If a refresh in an isolated test makes no difference, recheck the query and target index.

An unfinished merge or an open point in time (PIT) can keep old files on disk after a new document becomes searchable. Compare storage and deletion counts on the same shard copy before and after a merge. Check for open PITs and retained history. A deletion count cannot predict when space will return. Avoid force merging an index that still receives writes.

</aside>

| Question | First check and action |
| --- | --- |
| Only GET by ID succeeds | Record the index, ID and search time. Compare match counts before and after refresh under the same conditions. A successful flush cannot establish visibility. |
| Storage grows with a stable live count | On the same copy, record the sampling time, size, merge state and commit state together. The `docs.deleted` count cannot tell you how many delete requests ran or when space will return. |
