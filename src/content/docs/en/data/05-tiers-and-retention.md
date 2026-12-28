---
title: "Elasticsearch cold and frozen tiers for long-term retention"
description: "Choose a tier by access frequency and acceptable latency. Before using frozen storage, test uncached reads and check how far detection rules look back."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Old data
  order: 5
tags: [storage, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

People rarely open last month’s logs, but a detection rule reads them every hour. If you move the logs to a cheaper tier, can the rule still cover the full interval and finish before its next run?

:::note[Correction · December 19, 2026]
The previous comparison mixed local client round trips with ECH server times. Compare first and repeated requests within each environment. Cache write counts and byte totals are reported separately.
:::

:::note[Scope]
- We checked retention on December 22, 2026, and transition requirements and subscription tiers on December 25. On December 27, we checked search coverage and writes after restore on Elasticsearch 9.5.5 and 9.6.0. We tested closed ledgers only on 9.6.0.
- [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) require Enterprise on both [self-managed clusters](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted (ECH)](https://www.elastic.co/subscriptions/cloud). Check your deployment’s subscription before moving data. These tier transitions do not apply to Serverless.
- The [earlier lab](https://github.com/Munsik/engineering-notes/tree/main/labs/data/tiers-and-retention) README describes a single local Elasticsearch 9.5.5 Trial node with a 1 GB heap, a 1 GB shared cache and an `fs` repository on the same disk. No version response survives. We measured first access to S3 separately on ECH 9.5.5.
- The [follow-up plan and responses](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/data/tiers-and-retention/confirm151) cover two runs per version. Each used a fresh local Trial node with one CPU, 3 GiB of memory, a 1 GiB heap, a 1 GiB shared cache and an `fs` repository. One node served all tiers. These runs measured neither a detection rule nor S3 latency.
:::

[Key takeaway](#key-takeaway)

## What each tier is for

| Tier | Data | Storage | Replicas | Writes |
| --- | --- | --- | --- | --- |
| hot | Frequent writes and searches on recent data | Regular index or full mount created by ILM | Usually one or more for a regular index | Only on a regular index |
| warm | Searched occasionally, almost no writes | Regular index | Usually one or more | Yes |
| cold | Searched rarely | Fully mounted snapshot or a regular index | Full mounts default to zero | Mounted indices are read-only |
| frozen | Searched very rarely | Partially mounted searchable snapshot | Zero by default | No |

Summarized from the [Data tiers](https://www.elastic.co/docs/manage-data/lifecycle/data-tiers) and [Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) pages. Even in hot, an index that ILM fully mounts from a snapshot is read-only.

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

The [earlier setup record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/setup.jsonl) shows 3.2 seconds to create the snapshot. We timed creation and each mount once on a local `fs` repository. Mount times include the wait for green. The first search came later.
A partial mount can show 0 MB for `store.size`. Check the shared cache and total disk use on the node separately.

In the follow-up, we compared primary shards before the first comparison search. The source, full mount and partial mount each held f1 and f2. In that order, the sizes were 5,641, 5,641 and 0 bytes on 9.5.5 and 5,894, 5,894 and 0 bytes on 9.6.0. Each size differed by 0 bytes between runs on the same version. Each node also reserved 1 GiB for the shared cache. Two documents cannot establish production capacity.

### First query and repeated queries

The [local client](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/run.py) timed round trips in milliseconds. Each cell shows run 1 / run 2, rounded to the nearest millisecond. For each query type we recorded the first request and the median of the next ten. We restarted the node before run 2. The queries ran in sequence within a run, so earlier queries could warm the cache for later rows.

| Request | Regular first | Regular repeat | Fully mounted first | Fully mounted repeat | Partially mounted first | Partially mounted repeat |
| --- | --- | --- | --- | --- | --- | --- |
| `@timestamp` range + terms aggregation | 157 / 408 | 16 / 30 | 66 / 322 | 18 / 27 | 506 / 595 | 36 / 41 |
| `service.name` term count | 5 / 17 | 4 / 8 | 6 / 11 | 4 / 10 | 103 / 115 | 6 / 9 |
| Fetch 100 ERROR docs sorted by time | 241 / 341 | 102 / 113 | 135 / 156 | 117 / 119 | 1,885 / 1,869 | 104 / 100 |

The earlier [local query summaries](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency.jsonl) omit the individual times for the ten repeats.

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
In the [earlier record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/ilm.jsonl), an index with the `partial-` prefix replaced the original backing index in the data stream. The snapshot name followed the pattern `<date>-<index name>-<policy name>-<random string>`.

The follow-up triggered rollover at two documents. The ILM poll interval stayed at 5 seconds and the minimum age at 20 seconds after rollover. Each run produced a new write index. We read both i1 and i2 from the partial mount that replaced the first backing index. From the first create request to observing both the replacement and completion of the frozen phase, the times were 40.454 and 46.591 seconds on 9.5.5 and 46.549 and 46.512 seconds on 9.6.0. We checked roughly every 2 seconds. The different input sizes also rule out a speed comparison with the earlier 74 seconds.

### Turning it back into a regular index

When frozen data has to be modified, or the frozen tier removed, restore from the original snapshot into a new regular index. A mounted index cannot be converted in place ([Restore searchable snapshot data to a regular index](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-searchable-snapshot-to-regular-index)). This request is for a single-node lab with no replicas.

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

Read the repository and snapshot names from the mounted index settings. For `indices`, use the exact value of `index.store.snapshot.index_name`. If ILM ran the force merge on a clone, this can be an intermediate name such as `fm-clone-*`.

The [earlier restore](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/restore.jsonl) also took 3.2 seconds for one million documents (110 MB). We measured creation and restore once each. The matching times could be a coincidence. The record contains no write attempt after restore.

**Can you edit the restored regular index?** The example lists only `index.lifecycle.name` among the [settings to ignore on restore](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore). In the follow-up, we [blocked writes](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-block) on the source with `index.blocks.write=true` before taking the snapshot. The new regular index inherited the block in both runs on each version. The index was green and we could read f1 and f2, but creating r1 returned HTTP 403 (`cluster_block_exception`). We cleared the block only on the restored lab index. The same request then returned HTTP 201 and r1 appeared only there.

Use this sequence for a production restore.

1. Keep the existing mount available. Reserve space outside frozen for the full regular index and its replicas. For an ILM-managed index, set both `index.lifecycle.name` and `index.lifecycle.rollover_alias` to `null` in the restore request’s `index_settings`.
2. Shard recovery can fail even with `wait_for_completion=true`. Check that the new index has no `index.store.snapshot` settings, its shards are healthy and its documents and query results match expectations. After verifying the restore, use `_ilm/remove` on the new index to clear any inherited ILM execution state.
3. If you need writes, check why they were blocked and who can authorize changes, then test a write. Update the alias target or replace the backing index in the data stream as applicable. Confirm that consumers read the new index before removing the old mount. Keep the source snapshot until you have checked all mounts, other dependencies and retention requirements.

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

The earlier ECH 9.5.5 lab had one frozen node. We excluded it from allocation for the partial mount, then closed and reopened that index to leave its shard unassigned. The node stayed online. We compared requests once across the regular index and both mounts from the S3 experiment. The loader defaults to one million documents. The record does not establish each index’s actual count.

| Request | Result |
| --- | --- |
| Query DSL, no condition | 1 of 3 shards failed (`no_shard_available_action_exception`) |
| Same request with `allow_partial_search_results=false` | `search_phase_execution_exception` error |
| Query DSL excluding `data_frozen` | No failures. Total 3, skipped 1 |
| ES\|QL, no `filter` | `is_partial: true` |
| ES\|QL, `filter` excluding `data_frozen` | `is_partial: false` |

The last row of the [ECH record](https://github.com/Munsik/engineering-notes/blob/main/labs/data/tiers-and-retention/results/latency_ech_s3.jsonl) omits the HTTP status, the missing document count and the shard state. Only the Query DSL test disallowed partial results. There is no record of a search after recovery.

**An audit requires four entries across three ledgers. Which entries would you get back if you retried or excluded frozen?**

The [local follow-up](https://github.com/Munsik/engineering-notes/tree/ed10811f664e73fa8008bfc004dc72a549298267/labs/data/tiers-and-retention/confirm151) used only synthetic entries from November 2026 UTC. The regular index `tier151-hot` held h1, the full mount `tier151-full` held c1 and the partial mount `tier151-part` held f1 and f2. We left the storage comparison’s full mount, `tier151-control`, out of these searches. We named the three ledgers explicitly, used no date filter and requested up to 20 results.

Each ledger had one primary shard and no replicas. We excluded the only node from allocation for the partial mount, then closed and reopened that index. We repeated the requests while only that primary shard was unassigned. Then we cleared the allocation exclusion, waited for green and searched again. We checked shard states before and after each set of requests.

We used `allow_partial_search_results` for the [search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) and `allow_partial_results` for the [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query). We started with all ledgers and partial results allowed. Then we either set the option to `false` or kept it enabled and excluded `data_frozen`. Both APIs returned the following results.

| Request | Healthy | Unassigned | Retry before recovery | Recovered |
| --- | --- | --- | --- | --- |
| All ledgers, partial allowed | 4 | 2, partial | 2, partial | 4 |
| All ledgers, partial disabled | 4 | HTTP 503 | HTTP 503 | 4 |
| Exclude frozen, partial allowed | 2 | 2 | 2 | 2 |

Each entry count came with HTTP 200. Every two-entry result contained only h1 and c1. For partial responses, the search API reported `_shards.failed: 1` and ES|QL reported `is_partial: true`. With frozen excluded, the search API reported zero failed shards and one skipped shard. ES|QL reported `is_partial: false`. Neither API returned results with HTTP 503.

We made 48 requests on each version, 9.5.5 and 9.6.0 (4 states × 3 conditions × 2 APIs × 2 runs). All 16 requests excluding frozen on each version missed f1 and f2. The retry observed the same unassigned shard. After recovery, each unfiltered response matched all four expected combinations of `_index`, `_id` and `entry` exactly once. That establishes coverage. Check the rule execution history separately for completion time.

### Detection rules

Elastic Security documents two ways to keep cold and frozen data out of rule execution ([Set rule data sources](https://www.elastic.co/docs/solutions/security/detect-and-alert/set-rule-data-sources)).

- Per space on Elastic Stack, set `securitySolution:excludedDataTiersForRuleExecution` to exclude `data_frozen`. This setting does not affect machine learning rules. `data_views:fields_excluded_data_tiers` controls field lists.
- Per rule: add the `_tier` `must_not` condition above to the rule's Query DSL filter. It cannot be used with ES|QL rules or ML rules.

Recommendations from the same page:

- Elastic recommends keeping the source events in hot for at least 24 hours. Before moving them to cold or frozen, allow at least 24 hours across hot and warm and account for rule lookback and ingestion delay. Leave the ILM policies of alert and list indices managed by Elastic Security unchanged.
- [Searchable snapshot indices](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots) have no replicas by default. A missing shard can cause a partial rule run failure, and the same can happen during or after an upgrade. When the shards are healthy again, manually rerun the rules for the affected time window. Before that, use the rule execution history and failed shards to identify the gap.
- Indicator match and event correlation rules can still fail when a targeted shard is unavailable despite the filter. Before narrowing the index pattern to hot data, check that it covers all required events.

The [unassigned shard test](#when-frozen-shards-are-unavailable) shows how disallowing partial results and narrowing the search scope differ.

## Rules for running a snapshot repository

The only complete copy of a searchable snapshot index is the snapshot in the repository. The local cache is incomplete and cannot be used for recovery ([Searchable snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/searchable-snapshots)).

| Rule | Source |
| --- | --- |
| Do not unregister a repository while indices are mounted from it | Searchable snapshots |
| Deleting a mounted snapshot destroys the recovery copy. The problem may go unnoticed until a cache miss, shard relocation or node restart | Same page |
| When several clusters share a repository, only one writes; register it as `readonly: true` on the rest | [Self-managed snapshot repositories](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) |
| If you mounted from a repository another cluster writes to, make sure that cluster does not delete the snapshot | Searchable snapshots |
| Keep every cluster that uses a repository on the same version | Self-managed snapshot repositories |
| Block writes when copying repository files for backup. Keep repositories with active mounts registered and readable | Same document, Searchable snapshots |
| Keep the snapshot repository and the cluster in the same region | Searchable snapshots |
| Verify S3-compatible storage (MinIO and others) with the repository analysis API | Searchable snapshots |

Before repository maintenance, check the following.

1. Identify the default repository and every writer, including data stream lifecycle (DLM), SLM, ILM, manual jobs and other clusters. The default repository cannot be read-only. If you need to make it read-only, first designate another writable repository as the default.
2. Block writes and check that outstanding operations have finished. Preserve read access for mounted indices.
3. After maintenance, check connectivity with `POST _snapshot/<repo>/_verify`. Test recovery separately by restoring a snapshot.

If reads also stop, searches that miss the cache and shard recoveries can fail.

## Keeping data for less than the cost of frozen

Some data is almost never searched but has to be kept for years. With built-in features alone, there are two options.

- Set `delete_searchable_snapshot: false` in the ILM delete phase. The index is deleted and the snapshot stays in the repository, to be mounted again when needed. From then on, you manage the snapshot yourself instead of ILM.
- Keep only regular snapshots (SLM) and restore when needed. Searching means waiting for the restore.

An Elastic Search Labs article on Deepfreeze goes one step further: create a new repository periodically, unregister old repositories, and move their S3 paths to Glacier ([Reducing Elasticsearch frozen tier costs with Deepfreeze](https://www.elastic.co/search-labs/blog/s3-glacier-archiving-elasticsearch-deepfreeze)). Do not unregister a repository while any index is still mounted from it.
The README for [elastic/deepfreeze](https://github.com/elastic/deepfreeze), a separate Python tool, lists AWS, Azure and GCP. It supports self-managed and Elastic Cloud Hosted deployments of Elasticsearch 8.x and 9.x and excludes Serverless. Before remounting, complete any restore steps the provider requires and verify that Elasticsearch can read the files. The tool uses Elastic License 2.0. Confirm support coverage with Elastic before using it in production.

## A successful search missed a ledger

An audit needs document a from `ledger-old` and b from `ledger-new`. Before closing the old ledger, predict whether the search will fail and which documents it will return.

In the [isolated test](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope), we created two regular indices on self-managed Elasticsearch 9.6.0 Basic. We searched `ledger-*` with the [Search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), setting both `allow_no_indices=false` and `allow_partial_search_results=false`. By default, the wildcard expands to open indices. The new ledger alone still gives the search a target.

Both environments returned a and b at first. Closing the old ledger left only b, with zero failed shards. Reopening it brought both IDs back. The [resolve index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-resolve-index) lists the closed ledger with `expand_wildcards=all`. Check that list against the audit inventory, then rerun the search for any gap. This test checked coverage only. It did not measure frozen tier latency.

An open index can also be missing. In a [separate test](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck), we kept both ledgers open and hid only the older one. In both runs, searching `ledger-*` with `expand_wildcards=open` returned only b. Using `open,hidden` returned a and b. Once we cleared the hidden setting, `open` returned both again. Identify the indices covered by the audit before choosing the search scope.

What if the count and every [document ID](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-id-field) match? In a [separate test](https://github.com/Munsik/engineering-notes/tree/14c5a442af25f8572ab140f865be5282ad7e9b09/labs/editorial-103/scope-and-clauses), we put a in both the old ledger (`old`) and a spare copy (`spare`), and b in the current ledger (`new`). Try switching the target from `old,new` to `spare,new` and back. In two runs on self-managed 9.6.0 Basic, every search returned a and b. Only the middle search returned a from the wrong ledger. Record both `_index` and `_id` for each hit when checking it against the audit list.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold off on moving to frozen if the first rule run misses its deadline or skips any required ledger.** Fast repeat searches do not change that decision.

In the local tests on 9.5.5 and 9.6.0, every ES|QL search that excluded frozen reported `is_partial: false` but found only two of four required entries. This happened even with healthy shards.

First, compare the actual `_index` and `_id` pairs with the audit inventory. If entries are missing, correct the search scope or shard issue and rerun the rule for the affected interval. Check search records and rule execution history for a first run with the required data absent from cache. Reconsider the move only when those records show full coverage and an on-time finish.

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
    E -- No --> G{"With a cold cache, did the first run<br/>cover all required entries and finish on time?"}
    G -- Yes --> FROZEN["Consider frozen<br/>(partial mount)"]
    G -- No or unknown --> HOLD["Keep the current tier"]
    E -- Yes --> ARC["Keep only the snapshot<br/>(delete_searchable_snapshot: false)"]
```

| Situation | Recommendation |
| --- | --- |
| General logs retained for a year | Choose when to move to frozen after checking that the first run covers every required entry and finishes on time |
| Security logs | Allow at least 24 hours across hot and warm and account for rule lookback and ingestion delay |
| Frozen node sizing | Check whether frequently read data fits in the shared cache and whether searches meet the deadline on a cache miss |
| Moving from hot to frozen | Check disk headroom and concurrent work on the nodes running the force merge before the move |
| Frozen data needs changes | Reserve space for the new regular index and its replicas, then restore from the source snapshot. Check write blocks and verify the write result |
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
