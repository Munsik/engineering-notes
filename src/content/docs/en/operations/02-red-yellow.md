---
title: "Diagnosing red or yellow Elasticsearch health and unassigned shards"
description: "Identify the missing shard copy, check whether reads and writes can complete, and decide whether maintenance can proceed."
translatedFrom: 836bbc5591b0e2d9f217e8658408207b10d1a819
sidebar:
  label: 02. Red and yellow
  order: 2
---

The cluster is yellow and searches still work. Can the next node go down for maintenance? Identify the affected indices and locate the remaining readable shard copies.

:::note[Scope]
We checked the documentation for self-managed Elasticsearch 9.x and tested locally on 9.6.0 Basic on December 20, 2026. Use these [read-only requests](https://github.com/Munsik/engineering-notes/blob/789e830295f922699e0b88c979d1d49175657193/labs/operations/red-yellow.console) in Kibana Dev Tools. [Elastic Cloud Hosted](https://www.elastic.co/docs/deploy-manage/stack-settings) restricts some settings. The node restart below took place locally.
:::

[Key takeaway](#key-takeaway)

## Red and yellow

| Status | Meaning | Impact |
| --- | --- | --- |
| Yellow | All primaries are assigned, but at least one replica is unassigned | A read can succeed while a write fails. Stopping the node holding the last active copy can interrupt reads too. |
| Red | At least one primary is unassigned | Writes to the affected shard can fail. Searches may fail or return partial results. |

Check [cluster health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) and then [the affected index and its shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status).

### Why one write failed and the next succeeded on a yellow index

We requested one primary and one replica on a single node. We tried to write the same document with the same ID and a two-second timeout. Only the [index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) parameter `wait_for_active_shards` changed.

| Required active copies | HTTP status in runs 1 and 2 | Document count after each attempt |
| --- | --- | --- |
| All (`all`) | 503 / 503 | 0 / 0 |
| One (`1`, the default on this index) | 201 / 201 | 1 / 1 |

In both runs the successful response reported two total copies, one successful and zero failed in `_shards`. **Zero failures did not mean the replica stored the document.** The setting controls how many copies must be active before a write starts. Check both the application request and the index setting `index.write.wait_for_active_shards`.

In each run, immediately after we observed yellow index health, the [health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) showed a green `shards_availability` indicator and mentioned a replica being created. These were sequential observations. They tell us nothing about the duration of that difference. Check the number and location of active copies before maintenance. [Requests and responses from two isolated runs](https://github.com/Munsik/engineering-notes/tree/789e830295f922699e0b88c979d1d49175657193/labs/operations/yellow-write)

### One stopped node, two colors

A local 9.6.0 cluster had one master and data nodes A and B. Both indices had one primary and 800 documents. One had a replica. The other had no replica and was pinned to B. In each of two rounds on the same cluster, we restricted allocation to `primaries`, shut B down cleanly, restarted it and removed the restriction after it rejoined. Both the replica count and node placement constraints differed between indices.

| While B was down | Active primaries / all active copies | Unassigned | Health | `_count` |
| --- | ---: | ---: | --- | --- |
| One replica | 1 / 1 | 1 | yellow | 200, 800 documents |
| No replica, pinned to B | 0 / 0 | 1 | red | 503, unavailable |

Both runs agreed. **Each index had one unassigned shard.** Check active primaries in [per-index health](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status) first. A 503 must never be counted as zero documents. Both returned 800 after recovery. B retained its disk, so permanent loss was outside this test. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

Even a 200 response can contain partial results after a shard failure. For reconciliation, use the [search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) with `allow_partial_search_results=false` and `track_total_hits: true`. Check `timed_out`, `_shards.failed` and `hits.total.relation`. Exclude failed searches from loss calculations and rerun them with the same bounds after recovery.

## Reading order

In [two single-node runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), we left one shard unassigned at a time. A missing replica gave HTTP 200 with no failed shards. With the primary of a new empty index missing, the search gave HTTP 200 with `_shards.failed: 1` when partial results were allowed and 503 when they were disabled. We requested `size: 0`, so the document lists were empty. Both 200 responses reported `hits.total.value: 1` and `relation: eq`, but the failed shard counts were zero and one respectively. No document was missing in this test, yet one search could not reach every shard.

```mermaid
flowchart TD
    A["health red or yellow"] --> B["1. GET _health_report/shards_availability<br/>availability indicator and symptoms"]
    B --> C["2. GET _cat/shards?h=index,shard,prirep,state,unassigned.reason<br/>list of unassigned shards"]
    C --> D["3. GET _cluster/allocation/explain<br/>why the shard cannot go anywhere"]
    D --> E{"Cause"}
    E -- "Node left, restarting" --> F["Check node return and replica allocation delay"]
    E -- "Disk watermark" --> G["04. Disk full"]
    E -- "Allocation rules (tier, attributes, exclude)" --> H["Check rules and node attributes"]
    E -- "Retries exceeded" --> I["Fix the cause, then reroute?retry_failed"]
    E -- "No valid copy" --> J["Recover the node or restore a snapshot"]
```

```console
GET _cluster/health?level=indices&filter_path=status,indices.*.status,indices.*.unassigned_shards
GET _health_report/shards_availability
GET _cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason&s=state
GET _cluster/allocation/explain
{
  "index": "logs-app-default",
  "shard": 0,
  "primary": false
}
```

Copy the index and shard number from the unassigned row in the [shard listing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards). Use `primary: false` for `prirep: r` as above and `true` for `p`. Replace the example index `logs-app-default` and shard number 0 with the values from that row.

The field `unassigned.reason` describes **how the shard became unassigned**. Read the per-node decisions in the [allocation explanation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) to see **what prevents placement now**. In both trials `REPLICA_ADDED` recorded the new replica. The only node already held the primary, so `same_shard` returned `NO`.

Without a target the API selects an unassigned shard. With none available, both trials returned HTTP 400 with `There are no unassigned shards in this cluster`. Other 400 responses can have different causes. [Specify the shard](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards) to avoid investigating the wrong one.

## Fixes by cause

Read the [decision and explanation for each node](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples). Nodes can reject the same copy for different reasons.

| Observation | First check |
| --- | --- |
| `NODE_LEFT` | Check whether the node has returned and review the [replica allocation delay](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch). The one-minute default for `index.unassigned.node_left.delayed_timeout` sets no deadline for completing recovery. |
| `disk_threshold` | The [low disk watermark](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) defaults to 85% used. Check the effective threshold and maximum headroom. The low watermark exempts primaries of newly created indices but applies to their replicas. See [disk pressure](../04-disk-full/). |
| `filter`, `data_tier` | Compare index allocation filters with node attributes and [tier preferences](https://www.elastic.co/docs/reference/elasticsearch/index-settings/data-tier-allocation) with node roles. |
| `same_shard` | This node already has a copy. Check which other nodes meet all the allocation requirements. |
| `max_retry` | The default for `index.allocation.max_retries` is five consecutive failures. Correct the cause first. If needed, `POST _cluster/reroute?retry_failed=true` requests [one retry round](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute) for failed shards. |
| `shards_limit` | Inspect both index and cluster [shard limits per node](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node). |
| `throttling` | If concurrent recoveries are limited, sample [active recoveries](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-recovery) repeatedly to check for progress. |

If replicas stay unassigned after a [rolling restart](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures), check `cluster.routing.allocation.enable` in the [current settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings). The value `primaries` restricts new allocations to primaries and `none` prevents new allocations. Local primary recovery on a restarting node is an exception. Restore the pre-maintenance value. [Setting it to `null`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings) clears the override at that level. If an explicit value existed before maintenance, restore that value.

<span id="when-no-copy-is-left"></span>

## When no valid copy is available

If you see `no_valid_shard_copy`, first find out whether a node with a good copy can return. Even if the data directory survived, verify allocation and read the documents after the node rejoins.

If the node cannot return, determine which indices you can [restore from a snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot) and what you can replay from the source. A [snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) can capture different shards at different points between its start and end. Reconcile document IDs against the source before deciding what to replay.

[Forced allocation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute) is a last resort that requires accepting data loss. With `allocate_stale_primary`, changes missing from the older copy can be lost. With `allocate_empty_primary`, all previous data in that shard is lost. Both require `accept_data_loss: true`. A good copy that returns later can be deleted or overwritten.

## Decision guide

A single node served the document while health was yellow with one replica requested. Setting replicas to zero turned health green without adding a copy. Color alone cannot establish availability during maintenance. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**One unassigned shard is not enough information to predict read failures.**

Check the unassigned row’s `prirep` in `_cat/shards`. A missing primary (`p`) puts reads at risk. If only a replica (`r`) is missing, the primary can still serve reads but another failure could interrupt service. Defer further maintenance until the constraint in allocation explain is resolved and the shard is assigned.

</aside>

| Situation | Recommendation |
| --- | --- |
| Red, cause unknown | Save the health report and allocation explain output before restarting anything |
| Yellow while a node restarts | Check node return and active copies. Request an explanation for any remaining unassigned shard |
| Yellow does not clear after maintenance | Check `cluster.routing.allocation.enable` |
| An index with 0 replicas is red | Check whether the node can return, which snapshot is usable and what needs replaying |

## References

- [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)
- [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)
- [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)
- [Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)
