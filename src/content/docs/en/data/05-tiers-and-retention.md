---
title: "Elasticsearch cold and frozen tiers for long-term retention"
description: "Choose a tier by access frequency and acceptable latency. Before using frozen storage, test uncached reads and check how far detection rules look back."
translatedFrom: 6a308f7f67c7dd4c18da1da7c317f051a94b12c2
sidebar:
  label: 05. Old data
  order: 5
---

People rarely open last month’s logs, but a detection rule reads them every hour. If you move those logs to a cheaper tier, can the rule finish before its next run?

:::note[Correction · December 19, 2026]
The previous comparison mixed local client round trips with ECH server times. Compare first and repeated requests within each environment. Cache write counts and byte totals are reported separately.
:::

:::note[Scope]
- Elasticsearch 9.5.5. The official documentation was rechecked in November 2026.
- Searchable snapshots require an Enterprise license ([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)). Moving to frozen with data stream lifecycle (`frozen_after`) is GA from Stack 9.5 and not available on Serverless. Serverless has no data tiers.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1 vCPU, 1GB JVM heap, 1GB shared cache) with a trial license. The snapshot repository is an `fs` repository on the same disk. First-query latency on an S3 repository was measured separately on Elastic Cloud Hosted 9.5.5 (see "First query on an S3 repository" below). Experiment code and results are in [`labs/data/tiers-and-retention/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/tiers-and-retention).
:::

[Key takeaway](#key-takeaway)

## What each tier is for

| Tier | Data | Storage | Replicas | Writes |
| --- | --- | --- | --- | --- |
| hot | Recent data, written to and searched often | Regular index on local disk | Usually one or more | Yes |
| warm | Searched occasionally, almost no writes | Regular index | Usually one or more | Yes |
| cold | Searched rarely | Fully mounted searchable snapshot, or a regular index with replicas | Searchable snapshots default to zero; the snapshot is the recovery source | No for searchable snapshots |
| frozen | Searched very rarely | Partially mounted searchable snapshot | Zero by default | No |

Summarized from the [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) and [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) pages.

- A fully mounted index in cold keeps the whole shard locally. Search performance is usually similar to a regular index. It has no replicas. If a node fails, the data is recovered from the snapshot, so it takes about half the nodes and disk of keeping the same data as a regular index with a replica.
- A partially mounted index in frozen keeps only recently searched parts in the node's shared cache. Parts not in the cache are fetched from the repository at search time. The cache is cleared when the node restarts.
- On a dedicated frozen node, the shared cache defaults to the larger of "90% of the disk" and "the disk minus 100GB". A 4,000GB disk gives 3,900GB, a 400GB disk gives 360GB. On nodes that are not dedicated frozen nodes the default is 0, so `xpack.searchable.snapshot.shared_cache.size` must be set explicitly (same page).
- The repository must always hold a complete copy of cold and frozen data. Size object storage to hold the primary data for the entire retention period, frozen phase included. Ways to shrink the data itself are covered in [03. Storage footprint](../03-storage-footprint/).

## Design decisions

### ILM phases and searchable snapshots

An example ILM policy that moves data from hot straight to frozen:

```console
PUT _ilm/policy/logs-1y
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": { "max_primary_shard_size": "50gb", "max_age": "1d" }
        }
      },
      "frozen": {
        "min_age": "14d",
        "actions": {
          "searchable_snapshot": { "snapshot_repository": "my-s3-repo" }
        }
      },
      "delete": {
        "min_age": "365d",
        "actions": { "delete": {} }
      }
    }
  }
}
```

Things to know about the ILM `searchable_snapshot` action ([Searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)):

- It can be used in the hot, cold and frozen phases. In frozen it creates a partially mounted index (`partial-` prefix); elsewhere a fully mounted index (`restored-` prefix).
- Do not put it in both hot and cold. The step that moves to cold can fail.
- It does not run on a data stream's write index. The hot phase needs a rollover.
- `force_merge_index` defaults to `true`. The force merge runs on the tier right before this action (hot or warm), so nodes in that tier need free disk (see [02](../02-merge-and-force-merge/#when-it-is-fine)).
- `force_merge_on_clone` (GA from Stack 9.2, default `true`) runs the force merge on a clone with zero replicas.
- The `delete` action in the delete phase also deletes the snapshot by default. To keep it, set `delete_searchable_snapshot: false`.
- `replicate_for` mounts with one replica for the given period. It can only be used on the first searchable snapshot action.

### Moving to frozen with data stream lifecycle

From 9.5, data stream lifecycle alone can move data to frozen, without ILM ([Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)).

- The cluster needs a default snapshot repository.
- Suppose you set `frozen_after: 30d` and `data_retention: 365d`. For the [move to frozen](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots), count the 30 days from the creation of the backing index. It must be older than 30 days and meet the other transition requirements. If the [effective retention period](https://www.elastic.co/docs/manage-data/lifecycle/data-stream) is 365 days, the index becomes eligible for deletion once `generation_time` exceeds that period. This usually measures time since rollover. Individual events have no guaranteed deletion time on day 365.
- The steps are: write block, a zero-replica clone if there are replicas, force merge to one segment, snapshot, mount as a partially mounted index, and swap it into the data stream. The mounted index is named `dlm-frozen-<original name>`.

## Measured

### Storage by mount type

One million log documents went into a logsdb data stream. After a rollover, the previous backing index was force merged and snapshotted. The same snapshot was then mounted both fully and partially.

| Index | Local `store.size` | `_tier_preference` | Mount time |
| --- | --- | --- | --- |
| Regular (original) | 110MB | `data_hot` | n/a |
| Fully mounted | 110MB | `data_cold,data_warm,data_hot` | 0.5s |
| Partially mounted | 0MB | `data_frozen` | 0.3s |

The [setup record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/setup.jsonl) shows 3.2 seconds to create the snapshot in one run with a local `fs` repository. The mount times exclude the subsequent first search.
The partially mounted index showed a `store.size` of 0. Its data lives in the node's shared cache and is not counted as the index's own storage. On frozen nodes, judge disk usage by the shared cache size, not by index sizes.

### First query and repeated queries

The [local client](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/run.py) timed round trips in milliseconds. Each cell shows run 1 / run 2, rounded to the nearest millisecond. For each query type we recorded the first request and the median of the next ten. We restarted the node before run 2. The queries ran in sequence within a run, so earlier queries could warm the cache for later rows.

| Request | Regular first | Regular repeat | Fully mounted first | Fully mounted repeat | Partially mounted first | Partially mounted repeat |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms aggregation | 157 / 408 | 16 / 30 | 66 / 322 | 18 / 27 | 506 / 595 | 36 / 41 |
| `service.name` term count | 5 / 17 | 4 / 8 | 6 / 11 | 4 / 10 | 103 / 115 | 6 / 9 |
| Fetch 100 ERROR docs sorted by time | 241 / 341 | 102 / 113 | 135 / 156 | 117 / 119 | 1,885 / 1,869 | 104 / 100 |

Raw results are in [`results/latency.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency.jsonl).

- Even the regular index went from 157 to 408 ms for the first range aggregation after the restart. These timings cannot isolate the effect of clearing the cache from other restart effects.
- On the partial mount, fetching 100 documents first took 1,885 / 1,869 ms. Repeat medians were 104 / 100 ms.
- [Local cache counters](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/cache_stats.jsonl) increased by seven writes and 115,769,344 bytes in each run. Regions are 16 MiB. The write count cannot establish the number of distinct regions.
- The S3 table below reports server time. Subtracting one table from the other cannot estimate repository latency.

### First query on an S3 repository

The ECH 9.5.5 run used one frozen node (4 GB RAM), two hot nodes in Seoul and the default S3 repository, `found-snapshots`. The table shows Elasticsearch `took` in milliseconds, run 1 / run 2. The partial index was remounted from the same snapshot before run 2. The records do not establish that the entire node cache was empty.

| Request | Regular first | Regular repeat | Fully mounted first | Fully mounted repeat | Partially mounted first | Partially mounted repeat |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms aggregation | 14 / 9 | 8 / 6 | 37 / 10 | 7 / 7 | 730 / 679 | 16 / 14.5 |
| `service.name` term count | 0 / 2 | 0.5 / 0 | 2 / 0 | 1 / 0 | 183 / 166 | 5 / 4.5 |
| 100 ERROR documents sorted by time, fetched | 30 / 25 | 22 / 23 | 60 / 29 | 31.5 / 30 | 1,832 / 1,789 | 64.5 / 53 |

Raw results are in [`results/latency_ech_s3.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl).

- The first 100-document fetch on the partial mount took 1,832 / 1,789 ms on the server. The same requests took 1,886 / 1,854 ms through Kibana Console. The client path differs from the local test, so we cannot isolate the storage backend.
- Cumulative ECH writes ended at 7 and 14, with 116,895,744 and 233,791,488 bytes written. Subtracting gives seven additional writes and 116,895,744 bytes in run 2. The record lacks a pre-run 1 counter.
- The snapshot took 3.5 seconds, and both mount types finished within 1.3 seconds.
- This test covered a single index. If a rule spans several indices, time the first and repeated executions over both the usual and longest lookback periods.

### How ILM moves an index to frozen

With the ILM poll interval set to 5 seconds and the policy shortened to "roll over at 100,000 documents, frozen after 20 seconds", 120,000 documents were indexed. `_ilm/explain` was read every 2 seconds to record when each step changed.

| Elapsed (s) | Index | phase / action / step |
| --- | --- | --- |
| 21 | `.ds-ilm-lab-...-000001` | hot / rollover / check-rollover-ready |
| 25 | `.ds-ilm-lab-...-000001` | hot / complete. New write index `000002` created |
| 51 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / wait-for-shard-history-leases |
| 55 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / check-ts-end-time-passed |
| 61 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / forcemerge |
| 66 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / segment-count |
| 72 | `.ds-ilm-lab-...-000001` | frozen / searchable_snapshot / wait-for-index-color |
| 74 | `partial-.ds-ilm-lab-...-000001` | frozen / complete |

Steps shorter than the 2-second polling interval do not appear in the table. This index had zero replicas, so no clone step showed up.
In the data stream's backing index list, the original was replaced by the `partial-` index, and the snapshot name had the form `<date>-<index name>-<policy name>-<random string>`. Raw results are in [`results/ilm.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/ilm.jsonl).

### Turning it back into a regular index

When frozen data has to be modified, or the frozen tier removed, restore from the original snapshot into a new regular index. A mounted index cannot be converted in place ([Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)).

```console
GET partial-lab/_settings?filter_path=**.index.store.snapshot

POST _snapshot/lab-repo/snap-1/_restore?wait_for_completion=true
{
  "indices": ".ds-tier-lab-2026.11.26-000001",
  "rename_pattern": "(.+)",
  "rename_replacement": "rehydrated-lab",
  "include_aliases": false,
  "index_settings": {
    "index.number_of_replicas": 0,
    "index.routing.allocation.include._tier_preference": "data_hot"
  },
  "ignore_index_settings": ["index.lifecycle.name"]
}
```

For `indices`, use the value of `index.store.snapshot.index_name`, not the mounted index name. If ILM force merged on a clone, it holds an intermediate name such as `fm-clone-*`.
The separate [restore record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/restore.jsonl) also shows 3.2 seconds for one million documents (110 MB) restored to a regular index. One matching pair does not establish equal creation and recovery times. Allow space on the target tier for the full regular index while both copies exist. Verify counts and searches, remove the mounted index, then check other users of the snapshot and its retention policy before considering deletion.

## Queries and rules that touch frozen data

### Excluding frozen with `_tier`

A search over a wide index pattern also hits frozen indices. The `_tier` metadata field can exclude frozen ([_tier field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)).

```console
GET .ds-tier-lab-*,full-lab,partial-lab/_search
{
  "size": 0,
  "query": {
    "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } }
  },
  "aggs": { "by_index": { "terms": { "field": "_index" } } }
}
```

In the measurement, the response `_shards` showed total 3, skipped 1. The partially mounted index's shard was skipped before the search phase and did not read the cache.
ES|QL also left frozen indices out of the results when the same Query DSL was put in the `filter` of the request body (measured on local 9.5.5).

```console
POST _query
{
  "query": "FROM .ds-tier-lab-*,full-lab,partial-lab METADATA _index | STATS c = COUNT(*) BY _index",
  "filter": { "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } } }
}
```

`_tier` is determined by the first value of the index's `_tier_preference`. A fully mounted index counts as `data_cold`.

#### When frozen shards are unavailable

When a frozen node restarts or drops out, the partially mounted shards on it cannot be used. I reproduced this state in the ECH 9.5.5 lab (one frozen node) and compared requests. Instead of actually restarting the node, I added an allocation setting that excludes the frozen node to the partially mounted index, then closed and opened it so its shard stayed unassigned. The targets were the regular, fully mounted and partially mounted indices from the S3 experiment above (1 million documents each).

| Request | Result |
| --- | --- |
| Query DSL, no condition | HTTP 200. `_shards` total 3, failed 1 (`no_shard_available_action_exception`). The aggregation is missing the 1 million frozen documents |
| Same request with `allow_partial_search_results=false` | `search_phase_execution_exception` error |
| Query DSL, `_tier` excluded | No failures. Total 3, skipped 1 |
| ES\|QL, no `filter` | `is_partial: true`. Result without the frozen index |
| ES\|QL, `filter` excluding `_tier` | `is_partial: false` |

A wide-pattern search returns partial results without an error. Unless you check `_shards.failed` or `is_partial`, you cannot tell that data is missing. Putting the `_tier` exclusion on dashboards and rules that do not need frozen data gives the same result whatever state the frozen node is in. For audit queries that must read frozen data, send them with `allow_partial_search_results=false` so missing results come back as an error.

### Detection rules

Elastic Security documents two ways to keep cold and frozen data out of rule execution ([Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)).

- Per space: add `data_frozen` (and `data_cold` if needed) to the Kibana advanced setting `securitySolution:excludedDataTiersForRuleExecution`. There is a separate `data_views:fields_excluded_data_tiers` for data view field lists. It does not apply to machine learning rules.
- Per rule: add the `_tier` `must_not` condition above to the rule's Query DSL filter. It cannot be used with ES|QL rules or ML rules.

Recommendations from the same page:

- Keep source data in hot or warm for at least 24 hours before moving it to cold or frozen. Moving it sooner can cause rule execution errors.
- [Searchable snapshot indices](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) have no replicas by default. Searches can fail or return partial results during shard reassignment, including during upgrades. Check the rule execution history and failed shards. After recovery, identify the gap and check for duplicate alerts before replaying that interval.
- Indicator match and event correlation rules can fail if cold or frozen shards matched by the index pattern are unavailable, even with the filter. In that case, point the index pattern at hot data only.

How a wide-pattern search and a tier-excluding search differ when frozen shards are unavailable is covered above in ["When frozen shards are unavailable"](#when-frozen-shards-are-unavailable).

## Rules for running a snapshot repository

The only complete copy of a searchable snapshot index is the snapshot in the repository. The local cache is incomplete and cannot be used for recovery ([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)).

| Rule | Source |
| --- | --- |
| Do not unregister a repository while indices are mounted from it | Searchable snapshots |
| Do not delete snapshots of mounted indices. Everything looks fine until the first cache miss, then data disappears when a shard moves or a node restarts | Same page |
| When several clusters share a repository, only one writes; register it as `readonly: true` on the rest | [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) |
| If you mounted from a repository another cluster writes to, make sure that cluster does not delete the snapshot | Searchable snapshots |
| Keep every cluster that uses a repository on the same version | Self-managed snapshot repositories |
| When backing up repository contents at the storage level, block writes first: unregister it or re-register it as `readonly: true` | Same page |
| Keep the snapshot repository and the cluster in the same region | Searchable snapshots |
| Verify S3-compatible storage (MinIO and others) with the repository analysis API | Searchable snapshots |

When writes to the repository have to stop, for example during storage maintenance, this is the order I use:

1. Stop SLM with `POST _slm/stop`, and check with `GET _snapshot/_current` that running snapshots have finished.
2. Check with `GET */_ilm/explain` whether any index will reach a searchable snapshot action or the delete phase during the maintenance window. If so, also stop ILM with `POST _ilm/stop`. Data stream lifecycle `frozen_after` transitions use the same repository.
3. After maintenance, check the repository connection with `POST _snapshot/<repo>/_verify` and restart ILM and SLM.

During maintenance, mounted indices can still serve searches from data already in the cache. Searches that need anything else fail, and so do shard recoveries.

## Keeping data for less than the cost of frozen

Some data is almost never searched but has to be kept for years. With built-in features alone, there are two options.

- Set `delete_searchable_snapshot: false` in the ILM delete phase. The index is deleted and the snapshot stays in the repository, to be mounted again when needed. From then on, you manage the snapshot yourself instead of ILM.
- Keep only regular snapshots (SLM) and restore when needed. Searching means waiting for the restore.

An Elastic Search Labs article on Deepfreeze goes one step further: create a new repository periodically, unregister old repositories, and move their S3 paths to Glacier ([Reducing Elasticsearch frozen tier costs with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)).
It is not built into Elasticsearch. It is a separate Python tool ([elastic/deepfreeze](https://github.com/elastic/deepfreeze), Elastic License 2.0). The blog post says it supports AWS only, but the README in December 2026 lists AWS (Glacier, Glacier Deep Archive), Azure (Archive tier) and GCP (Archive storage class). It works with self-managed and Elastic Cloud Hosted clusters on Elasticsearch 8.x and 9.x, and not with Serverless. To use data moved to archive storage, wait for the cloud provider's restore and then mount it. The README does not say the tool is covered by Elastic support, so confirm support with Elastic before using it in production.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Check whether the first run of the detection rule meets its deadline before moving older data.**

On the ECH partial mount, the first 100-document fetch took 1,832 / 1,789 ms of server time. Repeat medians were 64.5 / 53 ms. Have the operator record first and repeat completion times with the rule’s actual lookback. If even the first run alone misses its deadline, postpone the move and retest the cache and tier layout.

</aside>

```mermaid
flowchart TD
    A["How often is this<br/>data looked at?"] --> B{"Still receiving<br/>writes or updates?"}
    B -- Yes --> HOT["hot (regular index)"]
    B -- No --> C{"Do dashboards or detection<br/>rules read it daily?"}
    C -- Yes --> W["Keep longer in hot, or warm"]
    C -- No --> D{"Is a query taking seconds OK?<br/>(investigation, audit, hunting)"}
    D -- No --> COLD["cold (fully mounted)"]
    D -- Yes --> E{"Only a few times<br/>a year?"}
    E -- No --> FROZEN["frozen (partially mounted)"]
    E -- Yes --> ARC["Keep only the snapshot<br/>(delete_searchable_snapshot: false)"]
```

| Situation | Recommendation |
| --- | --- |
| General logs, one-year retention | 7 to 14 days in hot, the rest in frozen. A hot-frozen layout is simple and enough if the cache is sized well |
| Security logs | At least 24 hours in hot, and longer than the detection rules' lookback. Also configure rules to exclude frozen |
| Frozen node sizing | Read disk as shared cache size. Check whether the frequently queried period fits in the cache |
| Moving from hot to frozen | The force merge runs on hot nodes. Leave three times the largest shard free |
| Frozen data needs changes | Restore from the original snapshot into a new regular index. Make sure the target tier has disk for the full size |
| Running the repository | One writing cluster per repository, read-only everywhere else. Never delete mounted snapshots |

## References

- [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers)
- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)
- [ILM searchable snapshot action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-searchable-snapshot)
- [Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)
- [Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)
- [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed)
- [_tier field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field)
- [Security: Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)
- Search Labs: [Reducing Elasticsearch frozen tier costs with Deepfreeze S3 Glacier archival](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)
