---
title: "Diagnosing red or yellow Elasticsearch health and unassigned shards"
description: "Red means at least one primary is unassigned. Yellow means only replicas are unassigned. Use allocation explain to identify the blocking decision."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 02. Red and yellow
  order: 2
---

The cluster is yellow and searches still work. Can the next node go down for maintenance? Identify the affected indices and locate the remaining readable shard copies.

:::note[Scope]
- Elasticsearch 9.x. The official documentation was rechecked in November 2026.
- The commands are in [`labs/operations/red-yellow.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/red-yellow.console) and were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026.
:::

[Key takeaway](#key-takeaway)

## Red and yellow

| Status | Meaning | Impact |
| --- | --- | --- |
| Yellow | All primaries are assigned, and some replicas are not | Search and writes work. Losing one more node can lose data |
| Red | Some primaries are not assigned | That shard's data is not searchable, and writes to that shard fail |

Source: [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status).

### One stopped node, two colors

A local 9.6.0 cluster had one master and data nodes A and B. Both indices had one primary and 800 documents. One had a replica. The other had no replica and was pinned to B. I stopped B cleanly and restarted it twice.

| While B was down | Active primaries / all active copies | Unassigned | Health | `_count` |
| --- | ---: | ---: | --- | --- |
| One replica | 1 / 1 | 1 | yellow | 200, 800 documents |
| No replica, pinned to B | 0 / 0 | 1 | red | 503, unavailable |

Both runs agreed. **Each index had one unassigned shard.** Check active primaries in [per-index health](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status) first. A 503 must never be counted as zero documents. Both returned 800 after recovery. B retained its disk, so permanent loss was outside this test. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

Even a 200 response can contain partial results after a shard failure. For reconciliation, use the [search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) with `allow_partial_search_results=false` and `track_total_hits: true`. Check `timed_out`, `_shards.failed` and `hits.total.relation`. Exclude failed searches from loss calculations and rerun them with the same bounds after recovery.

## Reading order

In [two single-node runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), we left one shard unassigned at a time. A missing replica gave HTTP 200 with no failed shards. With the primary of a new empty index missing, the search gave HTTP 200 with `_shards.failed: 1` when partial results were allowed and 503 when they were disabled. Both 200 responses had one hit. No document was missing in this test, yet one search could not reach every shard.

```mermaid
flowchart TD
    A["health red or yellow"] --> B["1. GET _health_report/shards_availability<br/>which index, and why"]
    B --> C["2. GET _cat/shards?h=index,shard,prirep,state,unassigned.reason<br/>list of unassigned shards"]
    C --> D["3. GET _cluster/allocation/explain<br/>why the shard cannot go anywhere"]
    D --> E{"Cause"}
    E -- "Node left, restarting" --> F["Wait (delayed_timeout, default 1 minute)<br/>confirm the node comes back"]
    E -- "Disk watermark" --> G["04. Disk full"]
    E -- "Allocation rules (tier, attributes, exclude)" --> H["Check rules and node attributes"]
    E -- "Retries exceeded" --> I["Fix the cause, then reroute?retry_failed"]
    E -- "No copy left" --> J["Recover the node or restore a snapshot"]
```

```console
GET _health_report/shards_availability
GET _cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason&s=state
GET _cluster/allocation/explain
{
  "index": "logs-app-default",
  "shard": 0,
  "primary": true
}
```

Read `index`, `shard` and `prirep` from the unassigned row in the [shard listing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards). Set `primary` to `true` for a primary as above or `false` for a replica.

Called without an index, allocation explain picks one unassigned shard and explains it. If there are no unassigned shards, it returns 400 with `There are no unassigned shards in this cluster`. This rules out unassigned shards only. To see why an assigned shard sits where it is, name the shard in the body as above. If the output is long, look only at the per-node decisions ([Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)).

```console
GET _cluster/allocation/explain?filter_path=index,shard,primary,current_state,unassigned_info,can_allocate,allocate_explanation,node_allocation_decisions.node_name,node_allocation_decisions.deciders.*
```

## Fixes by cause

| What allocation explain shows | Cause | Fix |
| --- | --- | --- |
| `NODE_LEFT`, node missing from the list | The node left | Bring the node back. If it is restarting, replica reallocation waits for `index.unassigned.node_left.delayed_timeout` (default 1 minute) |
| `disk_threshold` decider | Nodes above the disk low watermark (85%) get no new shards | [04](../04-disk-full/) |
| `filter` decider, `data_tier` | No node matches the tier preference or node attribute conditions | Compare the index's `_tier_preference` and `index.routing.allocation.*` with the node attributes |
| `same_shard` | A primary and its replica cannot sit on the same node | The replica count is at least the node count. Lower replicas or add nodes |
| `max_retry` | Allocation failed 5 times and retries stopped | Fix the cause, then `POST _cluster/reroute?retry_failed=true` |
| `shards_limit` | The `total_shards_per_node` limit | Adjust the limit or add nodes |
| `cluster.routing.allocation.enable` is `none` or `primaries` | Allocation was turned off for maintenance and never turned back on | Set it back to `null` |
| `throttling` | Waiting in line because of the concurrent recovery limit | Not a problem. Track progress with `GET _cat/recovery?active_only=true` |

The defaults behind `max_retry` (`index.allocation.max_retries` of 5) and `node_left.delayed_timeout` (1 minute) were also checked on 9.5.5 locally. Sources: [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards), [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples), [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures).

A common case is a cluster that stays yellow after a rolling restart because `cluster.routing.allocation.enable` was never set back. After any maintenance, always check with `GET _cluster/settings`.

## When no copy is left

If you lose the node that held a primary and there is no replica, the options are in this order (per the official documentation).

1. **Recover the node.** If the data directory survived, the shard is assigned again as soon as the node is back. Try this first.
2. **Restore that index from a snapshot.** Data that arrived after the last snapshot is lost ([Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)).
3. **Allocate an empty primary (`allocate_empty_primary`).** This throws away all of that shard's data. Use it only for data you can collect again.

`allocate_stale_primary` promotes an older copy to primary and loses every change after it. Both commands are risky enough to require `accept_data_loss: true` ([Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)). Do not use them while there is still a chance of recovering the node.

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
| Yellow while a node restarts | Wait 1 minute. If it stays yellow after the node returns, run allocation explain |
| Yellow does not clear after maintenance | Check `cluster.routing.allocation.enable` |
| An index with 0 replicas is red | Recover the node, then restore a snapshot, then collect again |

## References

- [Red or yellow cluster health status](https://www.elastic.co/docs/troubleshoot/elasticsearch/red-yellow-cluster-status)
- [Diagnose unassigned shards](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnose-unassigned-shards)
- [Cluster allocation API examples](https://www.elastic.co/docs/troubleshoot/elasticsearch/cluster-allocation-api-examples)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Restore from snapshot](https://www.elastic.co/docs/troubleshoot/elasticsearch/restore-from-snapshot)
- [Cluster reroute API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute)
