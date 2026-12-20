---
title: "How Lucene segments change inside an Elasticsearch shard"
description: "A refresh makes new documents searchable. Reclaiming deleted space takes a merge that rewrites the segment and release of references to the old files."
translatedFrom: 65d3e6ba80c3122a24d28c96c57c3ab337f7760d
sidebar:
  label: 01. Segment lifecycle
  order: 1
---

You just wrote a document. A lookup by ID finds it, but search returns nothing. Later, search finds the document, yet the old version still takes up space. Will waiting solve both problems?

:::note[Scope]
On December 21, 2026 we tested the order of operations on [self-managed Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order). Bulk and replacement figures come from a separate [Elastic Cloud Hosted 9.5.5 lab](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge). Each test index had one primary and no replicas unless a single replica is explicitly noted.
:::

[Key takeaway](#key-takeaway)

## A shard is a Lucene index

A segment groups documents into a searchable unit inside a shard. [Lucene can open new segments for search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search) before a full commit. A [GET by ID](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get) is real time by default, so it can find a document that search does not see yet.

In the [segments API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-segments), `search` tells you whether a segment serves searches and `committed` whether it has been committed to disk. [CAT output](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-segments) calls the search column `searchable`. Read both flags on the same shard copy. One segment can count toward both totals.

## From one document to search

A [refresh](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh) makes recent changes visible to search. A [flush](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-flush) performs a Lucene commit and starts a new transaction log (translog) generation. With the [default durability setting](https://www.elastic.co/docs/reference/elasticsearch/index-settings/translog) of `request`, a write succeeds only after the primary and all allocated replicas sync and commit their translogs. That acknowledgment does not imply a Lucene commit.

```mermaid
flowchart TD
    A[Write] --> B[Refresh first]
    A --> C[Flush first]
    B --> D[2 hits, 0 committed segments]
    C --> E[0 hits, 1 committed segment]
    D -->|Flush| F[2 hits, 1 committed segment]
    E -->|Refresh| F
```

### What changed after the first operation

With periodic refresh disabled (`refresh_interval: -1`), we wrote the same two documents to each of two indices. We ran refresh first on one index and flush first on the other. At every stage we fetched ID 1, ran a search, then read segments and [primary shard stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats) in sequence. All values below matched in [round one](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run1.jsonl) and [round two](https://github.com/Munsik/engineering-notes/blob/4c052db7eb35930106c3eadc37d4f2e334127492/labs/data/segment-order/raw/run2.jsonl).

| Sample | Hits | Searchable segments | Committed segments | Operations pending Lucene commit |
| --- | ---: | ---: | ---: | ---: |
| After writing | 0 | 0 | 0 | 2 |
| Refresh only | 2 | 1 | 0 | 2 |
| Flush only | 0 | 0 | 1 | 0 |
| Both operations, either order | 2 | 1 | 1 | 0 |

ID 1 was readable at every stage. The last column is `translog.uncommitted_operations`. Even at zero, the flush-only search found nothing. With two operations pending, the refresh-only search found both documents. We did not measure recovery time or search latency at default settings.

### Refresh and search idle

The [Stack default interval](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) is one second. If `index.refresh_interval` is unset, a shard skips background refreshes after 30 seconds by default without a search or GET. If a refresh is pending, the next search waits for it on that shard. Setting `1s` explicitly opts out of this optimization.

- If a write must be searchable when the response arrives, consider [`refresh=wait_for`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/refresh-parameter). Waiting for refresh adds latency. With the interval set to `-1`, the wait can continue indefinitely until something else triggers a refresh.
- For [bulk loads](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) that can defer searches, test `-1` and restore the prior setting afterward. Elastic Cloud Serverless defaults to `5s` and accepts `-1` or at least `5s`.

### Buffers and commits

On self-managed nodes, shards share an [indexing buffer](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-buffer-settings). It defaults to 10% of heap with a default minimum of `48mb` for percentage settings. Under pressure the [9.5.5 memory controller](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/indices/IndexingMemoryController.java) cycles through shards to request buffer writes. The [engine](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/InternalEngine.java) may write a pending segment or reclaim version map memory through an internal refresh or a flush. An internal refresh alone does not establish visibility to ordinary searches.

The [settings read](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-settings) on 9.6.0 returned translog thresholds of `10gb` and `1m`, and a sync interval of `5s`. The [9.5.5 age threshold](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/IndexSettings.java) was also one minute. These defaults cannot identify what triggered an individual flush. With `async`, a failure can lose acknowledged writes since the last sync.

In 9.5.5, the writer [packs new segments by default](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/engine/EngineConfig.java) to reduce file handles. The [merge setting](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/MergePolicyConfig.java) `index.compound_format` defaults to `1gb`. Check the `compound` flag on each segment.



### Measured: how refresh_interval shapes segments

[Experiment A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/lab.js) ran on November 25, 2026 on two Hosted 9.5.5 hot nodes with 8 GB of memory, 4 GB of heap and two vCPUs each. We sent one million synthetic logs generated with the same seed in batches of 2,000. Only the unset case waited 40 seconds before loading, so idle state also varied. We sampled 15 seconds after loading, before manual refresh. Cells show [run one](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json) and [run two](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw_run2.json), respectively.

| Interval | External refresh counter | Searchable segments | Committed segments | Merge counter | Primary store (MB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unset | 2 / 2 | 0 / 0 | 3 / 3 | 0 / 0 | 159.9 / 160.1 |
| `1s` | 83 / 84 | 19 / 21 | 27 / 27 | 2 / 2 | 218.0 / 216.4 |
| `30s` | 5 / 5 | 4 / 4 | 2 / 2 | 0 / 0 | 161.6 / 161.6 |
| `-1` | 2 / 2 | 0 / 0 | 1 / 1 | 0 / 0 | 148.3 / 148.3 |

The [comparison](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/A_refresh.csv) reports cumulative `refresh.external_total`. Without a saved baseline we cannot attribute both refreshes to initialization. The `1s` samples were 35.0% and 33.9% larger than `30s` within each run. We divided the difference in unrounded bytes by the corresponding `30s` value. One MB is one million bytes.

### Files held by the commit point

The first `1s` listing contained 45 segments. The 19 searchable and 27 committed segments add up to 46, so at least one counted toward both. A later sample after a flush showed 19 segments and 163.2 MB. Run two has no equivalent sample. We cannot attribute the entire decrease to the flush.

[Store statistics in 9.5.5](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/index/store/Store.java) use a ten-second cache interval by default. Resample the same shard copy at comparable merge and commit stages. An open [point in time (PIT)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-open-point-in-time) can keep older segments on disk after a merge.



### Measured: where the storage goes

In the [first run of A](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/raw.json), the index with periodic refresh disabled used 105.3 MiB for stored fields, 32.0 MiB for the inverted index, 8.1 MiB for doc values, 6.7 MiB for points and 1.0 MiB for norms. One MiB is 1,048,576 bytes. Stored fields accounted for 68.8% of the 160,450,378 bytes across these five categories.

The experimental [`_disk_usage` API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) requires `run_expensive_tasks=true` because the analysis is costly. Sizes of fields compressed together are estimates. To quantify savings, [reindex the same input](../03-storage-footprint/) instead of treating the estimated `_source` size as recoverable space.

## Deletes and updates

[Segments](https://www.elastic.co/docs/reference/elasticsearch/index-settings/merge) are immutable. Even the [Update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update) reindexes a changed document. In the new experiment we replaced the value of ID 1 from 1 to 3 and refreshed. Both indices in both rounds showed two live documents and one deletion marker on the primary. A new version can take up space without increasing the live count.

Elasticsearch can retain deleted versions for [history replay](https://www.elastic.co/docs/reference/elasticsearch/index-settings/history-retention). The [internal field](https://github.com/elastic/elasticsearch/blob/48acba663b09e70b115dd879329141506c377890/server/src/main/java/org/elasticsearch/common/lucene/Lucene.java) in 9.5.5 is `__soft_deletes`. A history retention lease expires after 12 hours by default, but it can be renewed. This is no deadline for reclaiming space.

### Measured: updating the same documents repeatedly

In Hosted experiment B we indexed 200,000 documents and overwrote the same IDs five times. The [no-replica](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update.csv) and [one-replica](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/data/segments-and-merge/results/B_update_replica1.csv) cases were each run once under different conditions. Sizes below cover only the primary.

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

In a [separate 9.6.0 trial-license test](https://github.com/Munsik/engineering-notes/tree/c15166ef9f0bc83664a6a079ad2b47c5bf6ca530/labs/editorial-103/deletes), deleting two of ten documents and refreshing left eight hits and a `docs.deleted` count of four in both runs. Check request logs to count delete requests. This statistic cannot tell you how many requests ran or when the next merge will occur.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Diagnose search visibility and disk reclamation separately.**

A refresh can expose the new document while older segment files remain. If space stays allocated, check merge progress and readers that still hold those files.

</aside>

| Question | First check and action |
| --- | --- |
| Only GET by ID succeeds | Check refresh settings and search criteria on the same index. If a lab refresh makes no difference, recheck the query and target index. |
| Storage grows with a stable live count | Compare deleted counts and storage across a merge on the same shard copy. Check open PITs and retained history. |
