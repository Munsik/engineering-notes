---
title: "Planning replicas and snapshots for Elasticsearch node failures"
description: "Spread shard copies across failure domains and test a snapshot restore for accidental deletion. Compare order IDs and amounts with the ledger before switching over."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 08. Recoverability
  order: 8
tags: [incidents, storage]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

Order A was deleted, and the deletion reached the replica. Restoring yesterday’s backup gives you the same order count as the live index. If you switch to the restored index, will today’s orders survive? [If no readable copy remains](../02-red-yellow/#when-no-copy-is-left), locate a recovery source first.

:::note[Scope and prerequisites]
We checked the documentation on December 28, 2026. This guide covers shard allocation awareness and snapshot lifecycle management (SLM) on self-managed Elasticsearch 9.x. [Hosted and ECE](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness) handle zone placement for you. Leave the [default Hosted policy](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) `cloud-snapshot-policy` and its `found-snapshots` repository in place.

The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes snapshot and restore APIs and SLM in Basic. It lists cross-cluster replication (CCR) and machine learning (ML) anomaly detection under Platinum and Enterprise. Platinum is closed to new self-managed customers. All participating clusters need the same license type with CCR support. Check the privileges for each operation separately. [Inspection requests](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/recoverability.console) · [9.6.0 Basic experiment](https://github.com/Munsik/engineering-notes/tree/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap)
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

In a [two-data-node cluster with a tiebreaker](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters), all three nodes vote. Both data nodes must be eligible to serve as master. The independent voting-only node cannot become master. Keep client traffic off it. Two nodes alone cannot guarantee an election after the loss of either node.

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

This policy schedules a snapshot of `orders-test` every day at 01:30 UTC. Under these [retention rules](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-put-lifecycle), snapshots created by this policy expire after 30 days. Keep at least five even if expired. Above 50, remove the oldest even if still within the retention period. Retention runs on a separate schedule. Synchronize node clocks and check for failures. A daily snapshot alone leaves long gaps beyond a 15-minute loss budget.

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

[Waiting for completion](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-snapshot-restore) lets primary shard recovery attempts finish, including attempts that fail. Check that `snapshot.shards.total` matches the expected shard count and `snapshot.shards.failed` is zero in the restore response. Run a representative business query against the restored index and check `_shards.failed` and `timed_out` in the search response. The example excludes aliases and global state, so rehearse cutover separately.

### Two order lists with the same count

On December 20, 2026 we ran this comparison twice, each time on a fresh Elasticsearch 9.6.0 Basic node with one primary shard and no replicas. We compared live and restored orders. The experiment did not test the propagation of the deletion to a replica in the opening scenario.

We wrote synthetic orders A and B and [ran an SLM policy manually](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-slm-execute-lifecycle). This was a separate policy from the daily example. We allowed up to 60 status checks and waited for `SUCCESS` before adding C and deleting A. We restored the snapshot under a new index name. Which order would a cutover lose?

| Order IDs and amounts | [Run 1](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run1.jsonl) | [Run 2](https://github.com/Munsik/engineering-notes/blob/7debc6e7c662795ccb481e39fb4da55acdb81d9f/labs/operations/restore-gap/raw/run2.jsonl) |
| --- | --- | --- |
| Before backup | A 10, B 20 | A 10, B 20 |
| Live after adding C and deleting A | B 20, C 30 | B 20, C 30 |
| Restored | A 10, B 20 | A 10, B 20 |

Switching to the restore would bring A back but leave out C, which arrived after the backup. The live and restored indices each contained two orders. Only B appeared in both. The counts at each stage differed by zero between runs.

The write order tells us to expect only A and B in the restore. Each run recorded 18 request and response pairs. After the runs, we compared the IDs and amounts in the searches sorted by amount with the original writes. Health for the two indices was green. No shards failed during restore or search. The saved search responses omitted `timed_out`, so they cannot establish whether the searches timed out.

Keep this temporary repository out of production. It disappears with the test container. The test index had no aliases. We did not test the example’s alias exclusion option, scheduled execution or retention. We did not reinsert A separately or switch the service over, so we cannot report time to resume service.

[Key takeaway](#key-takeaway)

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

Separately from the snapshot test, we reviewed the one-replica `protected` index in the [earlier 9.6.0 records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/local-restart.json). The [script](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/restart.py) runs a master and two data nodes on the same host. We restarted one data node twice on the same cluster. In each run, we checked `protected` after all three nodes were back and the separate `single` index was green, before lifting the allocation restriction.

In [both runs](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96), the node counts before the stop, during the outage, after rejoining with allocation still restricted and after allocation recovered were 3 → 2 → 3 → 3. Active copies went 2 → 1 → 1 → 2 and unassigned shards went 0 → 1 → 1 → 0. Every stage had 800 documents, a difference of zero between runs.

With the node back and allocation still restricted, only one of the two configured copies of `protected` was active. The 50% figure describes the share of active copies. It says nothing about the proportion of documents lost. Before restarting the next node, check that all required copies are active and in separate failure domains. This experiment did not simulate a zone outage.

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

**A replica that received the deletion cannot recover the deleted order.** A running replica alone tells you nothing about whether the order still exists. Check the order ID on a readable copy. Use the deletion log and approval record to establish why it was deleted.

Leave an approved deletion in place. If the reason is unclear, put recovery on hold. For an accidental deletion, restore a pre-deletion snapshot under a separate name and compare order IDs and amounts with the ledger.

In both runs the live index held B and C, and the restored index held A and B. Replacing the live index with the restored one would omit the new order C. Recover only the mistakenly deleted A. Verify its amount and confirm that B and C are unchanged.

Review backup frequency if the recovery point is too old and the recovery procedure if service resumes too late. During a rolling restart, keep the next node online until the original allocation settings are back and all required copies are active in their intended failure domains.

</aside>

| Decision | Evidence to keep |
| --- | --- |
| Recover a single order | Deletion intent, original amount and later orders in the ledger |
| Switch to a restored index | Reconciled orders and payments, elapsed time through the first successful transaction |
| Restart another node | Original allocation setting, active copies and placement by zone |
