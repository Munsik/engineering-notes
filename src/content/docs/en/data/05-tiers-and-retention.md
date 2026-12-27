---
title: "Elasticsearch cold and frozen tiers for long-term retention"
description: "Choose a tier by access frequency and acceptable latency. Before using frozen storage, test uncached reads and check how far detection rules look back."
translatedFrom: c01996f039aa62e98fa78968e8c41d95feabd9fc
sidebar:
  label: 05. Old data
  order: 5
---

People rarely open last month’s logs, but a detection rule reads them every hour. If you move the logs to a cheaper tier, can the rule still cover the full interval and finish before its next run?

:::note[Correction · December 19, 2026]
The previous comparison mixed local client round trips with ECH server times. Compare first and repeated requests within each environment. Cache write counts and byte totals are reported separately.
:::

:::note[Scope]
- We compared tiers on Elasticsearch 9.5.5 and tested closed indices on 9.6.0. We rechecked retention on December 22, 2026, and transition requirements and subscription tiers on December 25.
- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) require Enterprise on both [self-managed clusters](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted (ECH)](https://www.elastic.co/subscriptions/cloud). Check your deployment’s subscription before moving data. These tier transitions do not apply to Serverless.
- Measurements ran on a local single-node Elasticsearch 9.5.5 (1GB JVM heap, 1GB shared cache) with a trial license. The environment comes from the README, and the results do not include a version response. The snapshot repository is an `fs` repository on the same disk. First-query latency on an S3 repository was measured separately on Elastic Cloud Hosted 9.5.5 (see "First query on an S3 repository" below). Experiment code and results are in [`labs/data/tiers-and-retention/`](https://github.com/Munsik/engineering-notes/tree/main/labs/data/tiers-and-retention).
:::

[Key takeaway](#key-takeaway)

## What each tier is for

| Tier | Data | Storage | Replicas | Writes |
| --- | --- | --- | --- | --- |
| hot | Recent data, written to and searched often | Regular index on local disk | Usually one or more | Yes |
| warm | Searched occasionally, almost no writes | Regular index | Usually one or more | Yes |
| cold | Searched rarely | Fully mounted snapshot or a regular index | Full mounts default to zero | Mounted indices are read-only |
| frozen | Searched very rarely | Partially mounted searchable snapshot | Zero by default | No |

Summarized from the [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) and [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) pages.

- A full mount in cold stores the entire shard locally. With no replica, it stores one local copy instead of the two needed by a regular index with one replica of the same size. Size the node pool for the search load and the recovery deadline after a failure.
- A partially mounted index in frozen keeps only recently searched parts in the node's shared cache. Parts not in the cache are fetched from the repository at search time. The cache is cleared when the node restarts.
- On a dedicated frozen node, the shared cache defaults to the larger of "90% of the disk" and "the disk minus 100GB". A 4,000GB disk gives 3,900GB, a 400GB disk gives 360GB. On nodes that are not dedicated frozen nodes the default is 0, so `xpack.searchable.snapshot.shared_cache.size` must be set explicitly (same page).
- Mounted indices depend on their source snapshots. [Snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) can share segments in the repository. Check how much segment data changes over the retention period. See [03. Storage footprint](../03-storage-footprint/) for index sizing.

## Design decisions

### ILM phases and searchable snapshots

This ILM policy moves data straight from hot to frozen. ILM measures both minimum ages [from rollover](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle), 14 days for frozen and 365 days for delete. Moving to frozen does not restart the 365-day clock. Each phase can begin once its `min_age` has passed and the previous phase has finished.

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
- Using it in both hot and cold can prevent migration to cold. If you use it in hot, later phases cannot include `shrink` or `forcemerge`.
- This action cannot run on the write index of a data stream. The example uses rollover to switch writes to a new index.
- `force_merge_index` defaults to `true`. The merge runs on the tier that holds the index just before the transition. In this policy, the hot nodes need free disk space (see [02](../02-merge-and-force-merge/#when-it-is-fine)).
- With `force_merge_index` enabled, `force_merge_on_clone` (default `true`) lets Elasticsearch merge on a clone with zero replicas.
- By default the [delete action](https://www.elastic.co/docs/reference/elasticsearch/index-lifecycle-actions/ilm-delete) also deletes the snapshot created by the same policy. Set `delete_searchable_snapshot: false` to keep it.
- `replicate_for` mounts with one replica for the given period. Only the first searchable snapshot action in a policy accepts this option. If the next phase has a `min_age`, set a shorter replica period.

### Moving to frozen with data stream lifecycle

Automatic transitions to frozen with data stream lifecycle are generally available as of Elastic Stack 9.5. They do not require ILM ([Searchable snapshots for data streams](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots)).

- Check the default snapshot repository and Enterprise license. Only the main data stream lifecycle accepts `frozen_after`. You cannot set it on the failure store lifecycle.
- With `frozen_after: 30d`, a backing index must be more than 30 days old, measured from creation, to qualify for the [move to frozen](https://www.elastic.co/docs/manage-data/lifecycle/data-stream/dlm-searchable-snapshots). To stop future conversions, omit `frozen_after` or set it to `null` when updating the lifecycle. Conversions continue for indices already marked as eligible.
- Suppose you set `data_retention: 365d` and the [effective retention period](https://www.elastic.co/docs/manage-data/lifecycle/data-stream) is also 365 days. Even a frozen index becomes eligible for deletion when its `generation_time` exceeds 365 days. This usually measures time since rollover. Individual events have no guaranteed deletion time exactly 365 days after they occurred.
- Elasticsearch blocks writes. If the index has replicas, it creates a clone with no replicas. It then force merges to one segment per shard, takes a snapshot, mounts it partially and swaps the mounted index into the data stream. The mounted index is named `dlm-frozen-<original name>`.

## Measured

### Storage by mount type

One million log documents went into a logsdb data stream. After a rollover, the previous backing index was force merged and snapshotted. The same snapshot was then mounted both fully and partially.

| Index | Local `store.size` | `_tier_preference` | Mount time |
| --- | --- | --- | --- |
| Regular (original) | 110MB | `data_hot` | n/a |
| Fully mounted | 110MB | `data_cold,data_warm,data_hot` | 0.5s |
| Partially mounted | 0MB | `data_frozen` | 0.3s |

The [setup record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/setup.jsonl) shows 3.2 seconds to create the snapshot. The snapshot time and the mount times in the table each come from one run with a local `fs` repository. The mount times exclude the subsequent first search.
The partial mount reported 0 for `store.size` in MB. That column omits the shared cache on the node. Check the actual disk usage and the cache allocation separately.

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

The ECH 9.5.5 run used one frozen node (4 GB RAM), two hot nodes in Seoul and the default S3 repository, `found-snapshots`. The table shows Elasticsearch `took` in milliseconds, run 1 / run 2. According to the run code, the partial index was remounted from the same snapshot and the other two indices’ caches were cleared before run 2. No execution log was kept. The records do not establish that the entire node cache was empty.

| Request | Regular first | Regular repeat | Fully mounted first | Fully mounted repeat | Partially mounted first | Partially mounted repeat |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms aggregation | 14 / 9 | 8 / 6 | 37 / 10 | 7 / 7 | 730 / 679 | 16 / 14.5 |
| `service.name` term count | 0 / 2 | 0.5 / 0 | 2 / 0 | 1 / 0 | 183 / 166 | 5 / 4.5 |
| 100 ERROR documents sorted by time, fetched | 30 / 25 | 22 / 23 | 60 / 29 | 31.5 / 30 | 1,832 / 1,789 | 64.5 / 53 |

A summary transcribed from the Kibana console output is in [`results/latency_ech_s3.jsonl`](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl). The full responses were not kept.

- The first 100-document fetch on the partial mount took 1,832 / 1,789 ms on the server. The same requests took 1,886 / 1,854 ms through Kibana Console. The client path differs from the local test, so we cannot isolate the storage backend.
- Cumulative ECH writes ended at 7 and 14, with 116,895,744 and 233,791,488 bytes written. Subtracting gives seven additional writes and 116,895,744 bytes in run 2. The record lacks a pre-run 1 counter.
- Creating the snapshot took 3.5 seconds. The full mount took 1.3 seconds and the partial mount took 1.2 seconds.
- We disabled the request cache and recorded the first request and the median of the next 10 for each query on each index. Neither environment retained individual repeat times. For a rule spanning multiple indices, test first and repeat runs over the usual and longest lookback periods.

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

The clock started just before ingestion of the 120,000 documents began. The table rounds each step’s first observation to the nearest second. A step may finish between polls 2 seconds apart. This is a single run, so it shows no variation in step timing. The record shows no clone step.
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

If last month’s logs are available only in frozen, keep this filter off any rule that needs them. The [`_tier` field](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-tier-field) checks only the first entry in each index’s `_tier_preference`. This search excludes documents from indices that list `data_frozen` first.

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

In the single-run [local response](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/tier.jsonl), the filter left `_shards.total` at 3 with 1 skipped. The index aggregation no longer included `partial-lab`. Each remaining index contained the same million source documents. Adding the counts would double-count the events. This record does not establish whether the search read the cache.

In the same local 9.5.5 run, we passed the same condition directly to the ES|QL API in the `filter` field of the request body. The response showed `is_partial: false` even though the results omitted `partial-lab`. Elastic Security does not support per-rule Query DSL filters for ES|QL detection rules.

```console
POST _query
{
  "query": "FROM .ds-tier-lab-*,full-lab,partial-lab METADATA _index | STATS c = COUNT(*) BY _index",
  "filter": { "bool": { "must_not": { "terms": { "_tier": ["data_frozen"] } } } }
}
```

The full mount, `full-lab`, listed `data_cold,data_warm,data_hot`. If there were no cold nodes and Elasticsearch allocated the shard to a warm node, `_tier` would still match `data_cold`, the first entry. We did not test this placement. To verify placement, check which node hosts the shard.

[In two Elasticsearch 9.6.0 Trial runs](https://github.com/Munsik/engineering-notes/tree/bffb67a8d01fb3ef9878284f891d0e7e215d41bf/labs/editorial-103/tier-and-synonym), we indexed ledger entry `a` in a regular index. The shard stayed on the same node as we changed `_tier_preference` from `data_hot,data_cold` to `data_cold,data_hot` and back. An unfiltered search always found `a`. Filtering on `_tier` for `data_hot` returned no hits while cold came first. We did not mount a snapshot or run a detection rule in this test.

#### When frozen shards are unavailable

When a frozen node restarts or drops out, the partially mounted shards on it cannot be used. I reproduced this state once in the ECH 9.5.5 lab (one frozen node) and compared requests. Instead of actually restarting the node, I added an allocation setting that excludes the frozen node to the partially mounted index, then closed and opened it so its shard stayed unassigned. The targets were the regular, fully mounted and partially mounted indices from the S3 experiment. The loader defaults to one million documents. The saved results do not establish the full count for each index.

| Request | Result |
| --- | --- |
| Query DSL, no condition | 1 of 3 shards failed (`no_shard_available_action_exception`) |
| Same request with `allow_partial_search_results=false` | `search_phase_execution_exception` error |
| Query DSL excluding `data_frozen` | No failures. Total 3, skipped 1 |
| ES\|QL, no `filter` | `is_partial: true` |
| ES\|QL, `filter` excluding `data_frozen` | `is_partial: false` |

The last row of the [ECH record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl) omits the HTTP status, the missing document count and the shard state the code queried. A response can omit required shards when partial results are allowed. If an audit needs frozen data, keep it in scope. Use `allow_partial_search_results=false` for the [search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) and `allow_partial_results=false` for the [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query). Only the Query DSL test explicitly disallowed partial results. After recovery, rerun the same interval and compare the results with the list of required indices.

### Detection rules

Elastic Security documents two ways to keep cold and frozen data out of rule execution ([Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)).

- Per space on Elastic Stack, set `securitySolution:excludedDataTiersForRuleExecution` to exclude `data_frozen`. This setting does not affect machine learning rules. `data_views:fields_excluded_data_tiers` controls field lists.
- Per rule: add the `_tier` `must_not` condition above to the rule's Query DSL filter. It cannot be used with ES|QL rules or ML rules.

Recommendations from the same page:

- Elastic recommends keeping data in hot for at least 24 hours. Allow at least 24 hours across hot and warm before moving to cold or frozen. Check the actual lookback and ingestion delay too.
- [Searchable snapshot indices](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) have no replicas by default. A missing shard can cause a partial rule run failure, and the same can happen during or after an upgrade. When the shards are healthy again, manually rerun the rules for the affected time window. Before that, use the rule execution history and failed shards to identify the gap.
- Indicator match and event correlation rules can still fail when a targeted shard is unavailable despite the filter. Before narrowing the index pattern to hot data, check that it covers all required events.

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
| Block writes for a storage-level backup. Keep repositories with active mounts registered and set them to read-only | Same document, Searchable snapshots |
| Keep the snapshot repository and the cluster in the same region | Searchable snapshots |
| Verify S3-compatible storage (MinIO and others) with the repository analysis API | Searchable snapshots |

Before repository maintenance, check the following.

1. Identify every writer, including SLM, ILM, manual jobs and other clusters.
2. Block writes and check that outstanding operations have finished. Preserve read access for mounted indices.
3. After maintenance, check connectivity with `POST _snapshot/<repo>/_verify`. Test recovery separately by restoring a snapshot.

If reads also stop, searches that miss the cache and shard recoveries can fail.

## Keeping data for less than the cost of frozen

Some data is almost never searched but has to be kept for years. With built-in features alone, there are two options.

- Set `delete_searchable_snapshot: false` in the ILM delete phase. The index is deleted and the snapshot stays in the repository, to be mounted again when needed. From then on, you manage the snapshot yourself instead of ILM.
- Keep only regular snapshots (SLM) and restore when needed. Searching means waiting for the restore.

An Elastic Search Labs article on Deepfreeze goes one step further: create a new repository periodically, unregister old repositories, and move their S3 paths to Glacier ([Reducing Elasticsearch frozen tier costs with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)).
It is not built into Elasticsearch. It is a separate Python tool ([elastic/deepfreeze](https://github.com/elastic/deepfreeze), Elastic License 2.0). The blog post says it supports AWS only, but the README in December 2026 lists AWS (Glacier, Glacier Deep Archive), Azure (Archive tier) and GCP (Archive storage class). It works with self-managed and Elastic Cloud Hosted clusters on Elasticsearch 8.x and 9.x, and not with Serverless. To use data moved to archive storage, wait for the cloud provider's restore and then mount it. The README does not say the tool is covered by Elastic support, so confirm support with Elastic before using it in production.

## A successful search missed a ledger

An audit needs document a from `ledger-old` and b from `ledger-new`. Before approving a move, predict whether the search would report a failure if one ledger were closed.

In the [isolated test](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope), we created two regular indices on self-managed Elasticsearch 9.6.0 Basic. We searched `ledger-*` with the [Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), setting both `allow_no_indices=false` and `allow_partial_search_results=false`. By default, the wildcard expands to open indices. The new ledger alone still gives the search a target.

Both environments returned a and b at first. Closing the old ledger left only b, with zero failed shards. Reopening it brought both IDs back. The [resolve index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-resolve-index) lists the closed ledger with `expand_wildcards=all`. Check that list against the audit inventory, then rerun the search for any gap. This test checked coverage only. It did not measure frozen tier latency.

An open index can also be missing. In a [separate test](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck), we kept both ledgers open and hid only the older one. In both runs, searching `ledger-*` with `expand_wildcards=open` returned only b. Using `open,hidden` returned a and b. Once we cleared the hidden setting, `open` returned both again. Identify the indices covered by the audit before choosing the search scope.

What if the count and every [document ID](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-id-field) match? In a [separate test](https://github.com/Munsik/engineering-notes/tree/14c5a442af25f8572ab140f865be5282ad7e9b09/labs/editorial-103/scope-and-clauses), we put a in both the old ledger (`old`) and a spare copy (`spare`), and b in the current ledger (`new`). Try switching the target from `old,new` to `spare,new` and back. In two runs on self-managed 9.6.0 Basic, every search returned a and b. Only the middle search returned a from the wrong ledger. Record both `_index` and `_id` for each hit when checking it against the audit list.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold off on moving to frozen if the first rule run misses its deadline or skips any required ledger. Fast repeat searches do not change that decision.**

On Hosted 9.5.5, the server took 1,832 ms and 1,789 ms to fetch 100 hits on first access to a partially mounted index. The respective medians for repeats were 64.5 ms and 53 ms. These timings cannot tell you when the rule finished. As the operator, check the completion time in the rule execution history for a run that started with an empty cache. Compare the ledgers searched with the audit inventory. If a ledger is missing, recover the affected interval. If the first run finishes late, keep the data on its current tier. Reconsider the move only when the records show that the first run searched every required ledger and finished on time.

</aside>

```mermaid
flowchart TD
    A["How often is this<br/>data looked at?"] --> B{"Still receiving<br/>writes or updates?"}
    B -- Yes --> HOT["hot (regular index)"]
    B -- No --> C{"Do dashboards or detection<br/>rules read it daily?"}
    C -- Yes --> W["Keep longer in hot, or warm"]
    C -- No --> D{"Is a query taking seconds OK?<br/>(investigation, audit, hunting)"}
    D -- No --> COLD["cold (fully mounted)"]
    D -- Yes --> E{"Rare searches that<br/>can wait for a restore?"}
    E -- No --> FROZEN["frozen (partially mounted)"]
    E -- Yes --> ARC["Keep only the snapshot<br/>(delete_searchable_snapshot: false)"]
```

| Situation | Recommendation |
| --- | --- |
| General logs retained for a year | Choose when to move from hot to frozen after testing query deadlines |
| Security logs | Allow at least 24 hours across hot and warm and account for rule lookback and ingestion delay |
| Frozen node sizing | Check whether frequently read data fits in the shared cache and whether searches meet the deadline on a cache miss |
| Moving from hot to frozen | Check disk headroom and concurrent work on the nodes running the force merge before the move |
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
