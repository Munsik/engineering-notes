---
title: "Planning replicas and snapshots for Elasticsearch node failures"
description: "Set recovery time and data loss targets. Spread replicas across failure domains and test snapshot frequency and restore time against those targets."
translatedFrom: 0fca444182cac8fb78d91452d3b6eb898b4d0f8a
sidebar:
  label: 08. Recoverability
  order: 8
---

Someone deleted order A and the deletion reached the replica. Yesterday’s backup restores to the same number of orders as the live index. If you switch to the restored index, will today’s orders survive? [If no readable copy remains](../02-red-yellow/#when-no-copy-is-left), locate a recovery source first.

:::note[Scope and prerequisites]
Checked on December 20, 2026 for self-managed Elasticsearch 9.x. Shard allocation awareness and snapshot lifecycle management (SLM) are generally available. [Hosted and ECE](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness) handle zone placement for you. Leave the [default Hosted policy](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) `cloud-snapshot-policy` and its `found-snapshots` repository in place.

The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes snapshot and restore APIs and SLM in Basic. It lists cross-cluster replication (CCR) and machine learning (ML) anomaly detection under Platinum and Enterprise. Platinum is closed to new self-managed customers. All clusters participating in CCR need the same subscription tier. [Inspection requests](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/recoverability.console) · [9.6.0 Basic experiment](https://github.com/Munsik/engineering-notes/tree/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap)
:::

[Key takeaway](#key-takeaway)

## Start with recovery goals

Use the order ledger to set a recovery point objective (RPO), the amount of data loss you can tolerate in units of time. With a 15-minute allowance, losing orders older than 15 minutes at the time of the incident breaches the target. Check the last order you can recover and which later records you can replay. A backup schedule alone cannot tell you that.

The recovery time objective (RTO) sets a deadline for restoring service after an interruption. If you must accept orders again within an hour, allow time for the restore, reconciliation, cutover and a test order within that hour. Both targets are examples.

| Failure | Check first | Remaining risk |
| --- | --- | --- |
| Loss of a data node | An [in-sync copy](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents) elsewhere and the ability to elect a master | Retries during promotion and extra load on survivors |
| Loss of a rack or zone | [Copy placement and a voting majority](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters), spare capacity | Some shards may have copies in only one zone |
| Accidental deletion | A [snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) from before the deletion and a ledger of later valid orders | Replacing live data with the restore can lose new orders |
| Loss of a data center | A [CCR follower](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication) on a separate cluster and an independent backup | The follower is read-only. Check lag and plan how to switch writes |

## Minimum setup

A [resilient cluster](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience) has at least three master-eligible nodes and at least two nodes for each required role. Keep at least two copies of each ordinary shard, counting the primary. Searchable snapshot indices are an exception to this copy recommendation.

In a [two-data-node cluster with a tiebreaker](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters), all three nodes are master-eligible. Either data node must be able to become master. The independent third node only votes. Keep client traffic off it. Two nodes alone cannot guarantee an election after the loss of either node.

### The cost and risk of zero replicas

With no replica, losing the only disk holding a shard means you need to reload or restore that shard. Consider this only if you can rebuild it and tolerate the gap in search coverage. One replica adds a shard copy that [receives writes](https://www.elastic.co/docs/deploy-manage/distributed-architecture/reading-and-writing-documents). Copy count alone cannot tell you whether storage or indexing costs will double.

## Spreading across zones and racks

Group nodes that depend on the same power supply or switch into a failure domain. This [forced awareness example](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness) places two copies across two zones. Label each node with its own zone and apply the same allocation rules to all master-eligible nodes.

```yaml
node.attr.zone: zone-a
cluster.routing.allocation.awareness.attributes: zone
cluster.routing.allocation.awareness.force.zone.values: zone-a,zone-b
```

Label nodes in the second zone `zone-b`. If a zone fails, these rules leave the second copy unassigned. Health is [yellow](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-health) when all primaries are active but a replica is missing. Check that the surviving zone can still handle all requests.

[Splitting three master-eligible nodes two to one](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters) leaves you without a majority if you lose the larger side. To survive either loss, put one in each zone and a voting-only tiebreaker in a third independent location. Run separate clusters in distant data centers.

## Snapshots

[Snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) are the supported way to back up a cluster. Copying node data directories cannot guarantee cluster-wide consistency. Even a snapshot can capture different shards at different points between its start and finish. Reconcile orders with payments across that window.

### Setting frequency and retention with SLM

Register a repository that can survive the loss of the cluster. For a [shared file system](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/shared-file-system-repository), mount it at the same path on all master and data nodes and configure `path.repo`. Use this [example policy](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots) only in a test environment where its name is free.

```console
PUT _slm/policy/orders-daily
{
  "schedule": "0 30 1 * * ?",
  "name": "<orders-{now/d}>",
  "repository": "backup-repo",
  "config": { "indices": ["orders-test"], "include_global_state": false },
  "retention": { "expire_after": "30d", "min_count": 5, "max_count": 50 }
}
GET _slm/stats
```

This backs up just the orders index once a day. Under these [retention rules](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-put-lifecycle), snapshots expire after 30 days. Keep at least five even if expired. Above 50, remove the oldest even if still within the retention period. Retention runs on a separate schedule. Synchronize node clocks and check for failures. A daily snapshot alone leaves long gaps beyond a 15-minute loss budget.

### Repositories and restore practice

[Repository verification](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-verify-repository) checks for common configuration errors. Also check [snapshot status](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-get), index membership and version compatibility. [Restoring under a new name](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot) needs room for both indices. In an isolated environment, replace `SNAPSHOT_NAME` with the verified name.

```console
POST _snapshot/backup-repo/_verify
GET _snapshot/backup-repo/_all
POST _snapshot/backup-repo/SNAPSHOT_NAME/_restore?wait_for_completion=true
{
  "indices": "orders-test",
  "include_global_state": false,
  "include_aliases": false,
  "rename_pattern": "(.+)",
  "rename_replacement": "restored-$1"
}
GET _cluster/health/orders-test,restored-orders-test
```

[Waiting for completion](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-restore) waits for primary recovery attempts to finish. Even failed attempts count as finished. Inspect `shards.failed` and run a business query against the restore. The example leaves aliases and global state out, so rehearse cutover separately.

### Two order lists with the same count

On a single 9.6.0 Basic node with one primary and no replicas, we indexed synthetic orders A and B. For this test we skipped the daily schedule. We [ran an SLM policy manually](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-execute-lifecycle), confirmed success, added C and deleted A. We restored under a new name. Both indices were green and the amount-sorted searches had no failed shards. Which order would a cutover lose?

| Same inputs in fresh containers | Before backup | Live after deletion | Restored |
| --- | --- | --- | --- |
| [Trial 1](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run1.jsonl) | A, B | B, C | A, B |
| [Trial 2](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run2.jsonl) | A, B | B, C | A, B |

Both trials returned two orders in each index. Counts differed by zero between runs at every stage. Only B appeared in both lists. Switching to the restore would recover A but lose C. Check the ledger. If the deletion was a mistake, recover just A and verify C and all order amounts. Leave A out if the deletion was intentional. This test did not measure scheduled execution or time to resume service. [Key takeaway](#key-takeaway)

## Rolling restart

Before a [rolling restart](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures), bring disk usage below the effective low watermark. The default is 85%, subject to [headroom limits and overrides](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings). By default, replication to other nodes can begin one minute after a data node leaves. If it will return soon, limit new allocations to primaries to avoid unnecessary copies.

This example assumes no previous allocation override. Under the [settings precedence rules](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-settings), transient settings can override persistent ones. Record the original values and check the outcome of each step before proceeding.

```console
GET _cluster/settings?include_defaults=true&flat_settings=true
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": "primaries" } }
```

1. If possible, pause nonessential indexing and run `POST _flush`. You can leave ML jobs running if other nodes can handle them. To pause them, use `POST _ml/set_upgrade_mode?enabled=true`.
2. Restart just one node. Confirm it rejoined with `GET _cat/nodes?v`, then restore the original allocation setting. Use `null` below only if there was no previous persistent value.

```console
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": null } }
GET _cat/health?v
GET _cat/recovery?v&active_only=true
```

Wait for the original setting, green health and all required copies to be active before moving on. If you enabled ML upgrade mode, run `POST _ml/set_upgrade_mode?enabled=false` after the last restart. Jobs resume from the last automatically saved model state.

### Recovery speed

| Setting | Default | Scope |
| --- | --- | --- |
| [`indices.recovery.max_bytes_per_sec`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings) | 40 MiB/s | Inbound and outbound recovery traffic per node. Dedicated cold and frozen nodes use memory-dependent defaults |
| [`cluster.routing.allocation.node_concurrent_recoveries`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) | 2 | Applies separately to incoming and outgoing recoveries unless a direction has its own setting |
| `cluster.routing.allocation.node_initial_primaries_recoveries` | 4 | Concurrent primary recoveries from local disk on restart |

Elastic recommends keeping the concurrency defaults. Check disk and network headroom before raising the throughput limit. Revert if searches or indexing slow down.

### The node returns with a copy still missing

We rechecked the one-replica `protected` index in the [earlier 9.6.0 records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/local-restart.json). The [script](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/restart.py) restarts one of two data nodes on a machine that also runs a master. It lifts the allocation restriction after the node rejoins. In [both rounds](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96), node counts went 3 → 2 → 3 → 3 and active copies went 2 → 1 → 1 → 2. The count was 800 documents at every stage, a difference of zero between rounds.

Just after rejoining, one of two configured copies was active, or 50%. A lower share leaves fewer copies for the next failure. Even at 100%, check whether the copies share a failure domain. This test did not simulate a zone outage.

## Removing a node permanently

[Decommissioning](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes) requires moving shards off the node. Check available capacity and allocation rules first. This example assumes a data-only node and no existing exclusion.

```console
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": "data-4" } }
GET _cat/allocation/data-4?v
```

Check [the row for that node](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cat-allocation) for zero shards and verify relocation has finished before shutdown. If the row is missing, check the name and connectivity. After shutdown, repeat the request with `null` in place of `"data-4"` to clear the exclusion.

Remove master-eligible nodes one at a time and allow the voting configuration to adjust. If half or more must leave together, first replace the placeholder in `POST _cluster/voting_config_exclusions?node_names=NODE_NAME` with their comma-separated names. Wait for success. Stop on failure. Once all targets have left, check for exclusions from other maintenance work. `DELETE _cluster/voting_config_exclusions` clears the entire list.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a deletion reached the replica, test a restore from a snapshot taken before the deletion.**

Restore into a separate environment and look up the deleted document. Revisit snapshot frequency if the restored point is too old and the recovery procedure if service resumes too late.

</aside>

| Decision | Evidence to keep |
| --- | --- |
| Recover a single order | Deletion intent, original amount and later orders in the ledger |
| Switch to a restored index | Reconciled orders and payments, elapsed time through the first successful transaction |
| Restart another node | Original allocation setting, active copies and placement by zone |
