---
title: "Planning replicas and snapshots for Elasticsearch node failures"
description: "Set recovery time and data loss targets. Spread replicas across failure domains and test snapshot frequency and restore time against those targets."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 08. Recoverability
  order: 8
---

The hardest moment in an incident is finding out there is no copy. If the disk fails on a node holding an index whose replicas were set to 0 to save cost, the only options left are restoring a snapshot or giving up the data ([when no copy is left in 02](../02-red-yellow/#when-no-copy-is-left)).
Recoverability cannot be built after the failure. It is decided by everyday design and maintenance procedures.

:::note[Scope]
- Elasticsearch 9.x, self-managed. The official documentation was rechecked in November 2026.
- On Elastic Cloud Hosted and ECE, the platform handles zone placement and you cannot set node attributes yourself, so the shard allocation awareness settings are not used. Elastic Cloud Hosted comes with a `cloud-snapshot-policy` SLM policy by default.
- The commands are in [`labs/operations/recoverability.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/recoverability.console).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. The repository name was changed to the lab's (`found-snapshots`), and the allocation setting was sent with `null` instead of a value to check only the setting name. The node exclusion was set with a node name that does not exist and removed right away.
:::

[Key takeaway](#key-takeaway)

## Start with recovery goals

The design starts from two questions.

- How much can you lose: after a failure, how many minutes or hours of the most recent data you can afford to lose
- How fast do you need to be back: within how many minutes or hours search and indexing must work again

| Failure | What protects you | What you lose |
| --- | --- | --- |
| One node | 1 or more replicas | Nothing. The remaining copy becomes primary |
| One rack or zone | A copy in each zone (allocation awareness), master-eligible nodes spread across zones | Nothing. Things slow down to the capacity of the remaining zones |
| The whole cluster, human error (deletion) | Snapshots | Data since the last snapshot |
| One data center | A cluster in another data center (cross-cluster replication) and snapshots | Replication lag, or data since the last snapshot |

Replicas protect against node failure but not against deletes or bad updates, because those apply to every copy as well. Snapshots are the only protection against human error.

## Minimum setup

These are the conditions the official documentation gives for a cluster that tolerates failures ([Design for resilience](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience)).

- At least 3 master-eligible nodes. If one dies, the remaining two are a majority and can elect a master.
- At least 2 nodes for each role
- At least 2 copies of each shard (a primary and at least one replica). Searchable snapshot indices are the exception.

A two-node cluster is not recommended for production. Elections need a majority, so you cannot make it survive the loss of either node. The smallest setup usable in production is 2 data nodes plus 1 master-eligible node acting as a tiebreaker. Make the tiebreaker a dedicated `voting_only` master-eligible node and do not send client requests to it ([Resilience in small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)).

### The cost and risk of 0 replicas

| | 0 replicas | 1 replica |
| --- | --- | --- |
| Disk | 1x | 2x |
| Indexing cost | 1x | Roughly 2x. The primary and replica do the same work |
| One node fails | That node's shards go red. No search or indexing until the node returns or a snapshot is restored | No impact |
| A disk fails | That shard's data is lost | No impact |

0 replicas fits only data you can load again from the source and that can be unsearchable in the meantime. If you set replicas to 0 for indexing speed, keep it at 0 only during the bulk load and set it back to 1 afterward. If the problem is the storage cost of old logs, the frozen tier is better than 0 replicas. For frozen searchable snapshots, the snapshot repository acts as the copy ([Data 05](../../data/05-tiers-and-retention/)).

## Spreading across zones and racks

Nodes that share power, switches or racks fail together. Group the nodes that would fail together into a zone, and configure shard copies to go one per zone ([Shard allocation awareness](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness)).

```yaml
# elasticsearch.yml (each node sets its own zone)
node.attr.zone: zone-a
cluster.routing.allocation.awareness.attributes: zone
# To avoid piling copies onto the remaining zone when one zone fails
cluster.routing.allocation.awareness.force.zone.values: zone-a,zone-b
```

- With forced awareness, when one zone fails its share of replicas is left unassigned. This keeps disk and load on the remaining zone from suddenly doubling, at the cost of being yellow in the meantime.
- Put one master-eligible node in each of three zones. With only two zones, put more master-eligible nodes in one of them or place a tiebreaker in a third location. With the same number in both zones, losing either one leaves no majority to elect a master ([Resilience in larger clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters)).
- Do not stretch one cluster across distant data centers. The official documentation recommends a separate cluster per data center, connected with cross-cluster search or cross-cluster replication (same page).
- The remaining zones must be able to take the full load when one zone is lost. Normal usage has to stay low enough for that.

## Snapshots

### Snapshots, not file copies

The official documentation says snapshots are the only reliable and supported backup method. You cannot restore from a copy of a node's data directory. It is not a consistent point-in-time state, and even a copy taken with the node stopped does not meet the consistency conditions across the whole cluster ([Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)).

### Setting frequency and retention with SLM

```console
PUT _slm/policy/nightly
{
  "schedule": "0 30 1 * * ?",
  "name": "<nightly-snap-{now/d}>",
  "repository": "backup-repo",
  "config": {
    "indices": "*",
    "include_global_state": true
  },
  "retention": {
    "expire_after": "30d",
    "min_count": 5,
    "max_count": 50
  }
}
```

- Snapshots are incremental. Segments already in a previous snapshot are not uploaded again, so a shorter interval costs less than you might expect.
- If you can only afford to lose a short window, take snapshots every few hours instead of once a day. The official documentation also describes using several policies with different intervals (for example, every 30 minutes with short retention, and once a day with long retention) ([Create snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots)).
- SLM uses the system clock to compute schedules and retention. Keep node clocks in sync (same page).
- Check failures with `GET _slm/stats` and the health report's `slm` indicator. Add them to the [weekly checks in 01](../01-daily-checks/#weekly).

### Repositories and restore practice

```console
POST _snapshot/backup-repo/_verify
GET _snapshot/backup-repo/_all?verbose=false
POST _snapshot/backup-repo/<snapshot>/_restore
{
  "indices": "logs-app-2026.11.01",
  "rename_pattern": "(.+)",
  "rename_replacement": "restored-$1"
}
```

- Put the snapshot repository in a different failure domain from the cluster. If it sits on the same storage system, you lose both together.
- `_verify` only checks that every node can write to the repository. Whether a restore actually works, you only know by restoring.
- Every quarter, restore one index under a different name and time it. That time is the real answer to "how fast do you need to be back."

## Rolling restart

This is the official procedure for restarting nodes one at a time for a configuration change or upgrade ([Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)).

```console
# 1. Stop replica allocation
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": "primaries" } }

# 2. If possible, stop non-essential indexing and flush
POST _flush

# 3. (Optional) Pause ML jobs
POST _ml/set_upgrade_mode?enabled=true

# 4. Stop one node, do the work, start it again and confirm it joined
GET _cat/nodes?v

# 5. Re-enable allocation
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": null } }

# 6. Move to the next node once health is green
GET _cat/health?v
GET _cat/recovery?v&active_only=true

# 7. When every node is done, turn off ML upgrade mode
POST _ml/set_upgrade_mode?enabled=false
```

Step 1 is needed because of `index.unassigned.node_left.delayed_timeout` (default 1 minute). With normal allocation, replicas can be rebuilt on eligible nodes after the delay. Rebalancing on return can add more work and extend recovery.

Common reasons a rolling restart takes a long time:

| Cause | How to check |
| --- | --- |
| Disk above the low watermark (85%) | The official documentation warns to get below 85% before restarting. [04](../04-disk-full/) |
| Allocation was not stopped, or was never re-enabled | `GET _cluster/settings`. If it was not re-enabled, yellow does not clear ([02](../02-red-yellow/#fixes-by-cause)) |
| Indexing continued, so many changes piled up during the restart | Reduce indexing and flush |
| Recovery speed limits | The settings below |
| Moving to the next node without waiting for green | Stopping the next node before all copies are back can turn the cluster red |

### Recovery speed

| Setting | Default | Notes |
| --- | --- | --- |
| `indices.recovery.max_bytes_per_sec` | 40MB/s (per node). Higher on dedicated cold and frozen nodes, depending on memory | Dynamic. Applies to each node separately, so the cluster-wide total is higher |
| `cluster.routing.allocation.node_concurrent_recoveries` | 2 | The official documentation recommends leaving it at the default |
| `cluster.routing.allocation.node_initial_primaries_recoveries` | 4 | How many primaries are opened from local disk after a restart. Also recommended to leave as is |

Sources: [Index recovery settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings), [Cluster-level shard allocation settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings). When disk and network have headroom, raise `max_bytes_per_sec` only for the duration of the work and set it back afterward. The official documentation says setting it too high lets recovery take resources from search and indexing and, in bad cases, makes the cluster unstable.

**Three nodes back does not mean the next restart is safe.** I restarted one of two data nodes with a separate master on local 9.6.0. With [allocation limited to primaries](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings), membership went 3 → 2 → 3. Active copies of the replicated shard went 2 → 1 → 1. Restoring allocation brought the count back to two. Both runs returned 800/800 documents just after rejoin.

Full document coverage coexisted with 50% copy coverage, defined here as active copies divided by configured copies. Before stopping another node, verify the prior setting, green health and active copies. The processes shared a machine, so this does not establish zone resilience or recovery time. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

## Removing a node permanently

```console
# 1. Move shards to other nodes
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": "data-4" } }

# 2. Wait until the node has 0 shards
GET _cat/allocation/data-4?v

# 3. Stop the node, then clear the exclude
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": null } }
```

- Voting configuration exclusions are needed only when you remove half or more of the master-eligible nodes in a short time, for example removing one when only two master-eligible nodes remain. In that case call `POST _cluster/voting_config_exclusions?node_names=<name>` first, and clear it with `DELETE _cluster/voting_config_exclusions` after the node is gone ([Add and remove nodes](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes)).
- Before stopping the node, work out whether the remaining nodes' disks can take the shards moving to them. If they cannot, the move stops at step 2.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Judge recovery by the restored data point and elapsed time.**

Replicas still leave cases that require older data. Revisit snapshot frequency if the restored point is too old and the recovery procedure if service resumes too late.

</aside>

| Situation | Recommendation |
| --- | --- |
| Production data | 1 replica, 3 master-eligible nodes, snapshots at least daily |
| A bulk load you can repeat | 0 replicas only during the load, 1 afterward |
| Storage cost of old logs | The frozen tier rather than 0 replicas |
| Preparing for rack or zone failure | Allocation awareness, master-eligible nodes in three locations |
| Preparing for data center failure | Do not stretch a cluster. One cluster per data center plus cross-cluster replication |
| Preparing for human error | Match the snapshot interval to how much you can lose, and practice restores |
| Rolling restarts take too long | Stop allocation, get disks below 85%, move on only after green |

## References

- [Design for resilience](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience)
- [Resilience in small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)
- [Shard allocation awareness](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/shard-allocation-awareness)
- [Resilience in larger clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-larger-clusters)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Create snapshots](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots)
- [Full cluster restart and rolling restart procedures](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Index recovery settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-recovery-settings)
- [Cluster-level shard allocation settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings)
- [Add and remove nodes](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes)
