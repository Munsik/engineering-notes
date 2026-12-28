---
title: "Elasticsearch node changes and rolling restart checks"
description: "Before removing a node, check that the remaining nodes can elect a master and take the shards. Verify cluster health between steps."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 07. Cluster configuration
  order: 7
tags: [changes, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-21'
---

The node with the new certificate is back and order searches work. Can you take down the next node? Check which of the available nodes have a vote and where the copies of the order shard are running.

:::note[Scope]
- On 2026-12-21 we tested [node restart and allocation settings](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/README.md) twice on self-managed Elasticsearch 9.6.0 Basic. Managed service replacement procedures and version upgrades are outside this test.
- The [checklist of requests](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/cluster-config.console) starts with inspection. The lab had no external connectivity and authentication was disabled. We checked certificate and API key changes against the documentation without performing them in this setup.
:::

[Key takeaway](#key-takeaway)

## Rolling restart

Even when restarting one node at a time, consider two responsibilities. The master coordinates cluster state changes. Data nodes hold the shards. Taking down a node that [serves both roles](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles) affects voting and data availability at the same time.

| Before stopping a node | When to pause |
| --- | --- |
| [Can the remaining nodes elect a master?](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) | A majority of the current voting configuration cannot communicate, or no node able to become master would remain. |
| [Will a usable copy remain?](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) | The node you plan to stop holds the only active copy of a required shard. |
| [Is there a recovery target?](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) | Allocation filters, free space or copy placement rules leave no eligible destination. |

An index with no requested replicas can be [green](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) with just its primaries. For example, if an index has one primary and zero replicas, decide how to handle requests for that data while its only node is offline.

```console
GET _cluster/health
GET _cat/shards/orders?v&h=index,shard,prirep,state,node
GET _cluster/settings?flat_settings=true
GET _nodes/settings?filter_path=nodes.*.name,nodes.*.settings.cluster.routing.allocation.enable
```

1. Save the [cluster settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) and [settings for each node](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info). With `include_defaults=true` the cluster response uses settings and defaults from one node. It cannot establish that every node has the same configuration.
2. Following the [restart procedure](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures), use `primaries` for `cluster.routing.allocation.enable` to limit unnecessary replica allocation during a brief data node outage. It affects [future allocations](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) and leaves existing replicas in place. Consider pausing nonessential writes and flushing.
3. Restart one node, confirm it has joined and restore the previous setting. Check [cluster health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) for timeouts and unassigned, initializing or relocating shards. After recovery, repeat the application query and reassess votes and shard copies for the next node.

## Clearing a setting and restoring the previous value

[Dynamic settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings) take precedence in this order, from highest to lowest. Transient settings override persistent settings, which override `elasticsearch.yml`, which overrides the product default. Prefer persistent settings for new changes. Sending `null` clears the entry at that level. It does not recover its previous value.

The [earlier 9.6.0 lab](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96) used one dedicated master and two data nodes. In [both rounds](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json), all 800 documents in `protected` were countable after the data node rejoined, with 1 replica still unassigned. No explicit allocation setting preceded the test. Clearing it with `null` brought the unassigned count to 0 both times. A single master cannot demonstrate election failover.

### A rejoined node and an unassigned replica

We started [two fresh clusters](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/run.py), each with 3 voting nodes, of which 2 held data. The `orders` index contained 1 synthetic order with 1 primary shard and 1 replica. All nodes started with `primaries` and the initial `persistent` setting was explicitly `all`. To isolate the cause, we set the [allocation delay after node departure](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-allocation-relocation-recovery/delaying-allocation-when-node-leaves) to zero on the test index only.

The table counts unassigned shards in `orders`. The primary remained active in both runs, so 1 means the replica was missing. The [document count](https://www.elastic.co/docs/api/elasticsearch/operation/operation-count) was 1 at every step.

| Step | [Run 1](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/raw/run1.jsonl) unassigned | [Run 2](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/raw/run2.jsonl) unassigned | Index health |
| --- | --- | --- | --- |
| Before maintenance | 0 | 0 | green |
| Set `primaries` and stop one node | 1 | 1 | yellow |
| Node rejoins | 1 | 1 | yellow |
| Send `null` for the `persistent` entry | 1 | 1 | yellow |
| Restore the original value `all` | 0 | 0 | green |

Both `null` requests succeeded, but the node setting `primaries` took effect again. [Allocation explain](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) showed `NO` from the `enable` decider on both data nodes. **Keep the next node running at this point.** Only after restoring the original `all` setting did we have two active copies again. [At each step](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/allocation-reset/check.py) the absolute differences between runs were zero for both unassigned shards and document counts. Recovery times were not measured, so we cannot tell which run was faster. We did not test stopping two nodes at once.

[Go to the key takeaway](#key-takeaway)

## Adding and removing nodes

A brief restart and a permanent removal require different plans. To [retire a data node](https://www.elastic.co/docs/deploy-manage/maintenance/add-and-remove-elasticsearch-nodes), record the existing exclusions and add the target to `cluster.routing.allocation.exclude._name`. Preserve exclusions from other work. Verify that the shards have moved before stopping the node, then remove only your own exclusion.

The default [disk watermarks](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) are 85% used for low and 90% for high. Above low, a node generally cannot receive another copy. Primaries of newly created indices are exempt from that threshold, but their replicas are subject to it. Above high, Elasticsearch attempts to relocate shards. Check the actual headroom caps on percentage thresholds. Spare space elsewhere cannot help if every destination allowed by tier and zone constraints is blocked.

Drain shards before [removing the data role](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles) too. A node without a data role refuses to start with shard data on disk. When dropping both data and master roles, consider starting a new node with an empty data path.

## Replacing master-eligible nodes

The [current voting configuration](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-voting) can differ from the list of master-eligible nodes. Match the IDs in `last_committed_config` to the names under `nodes`. The [cluster state API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-state) exposes internal structures and repeated requests can be costly. Inspect only what you need at the change point.

```console
GET _cluster/state?filter_path=metadata.cluster_coordination.last_committed_config,nodes.*.name
```

With 3 voters the majority is 2. If only 2 are available and you stop another, the current configuration cannot elect a master. Even if a replacement appears in the node list, check that the voting configuration has caught up. A [voting-only node](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles) can vote but cannot become master.

For a permanent reduction to fewer than 3 voters or removal of at least half the master-eligible nodes at once, follow the [voting exclusion procedure](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-post-voting-config-exclusions) first. Wait for success, stop the departing nodes and [clear the exclusions](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-delete-voting-config-exclusions). Leave voting exclusions out of a routine restart.

## Replacing TLS certificates

Check `expiry` and the file path in the [certificate inventory](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates). It includes trust certificates and can omit certificates supplied by the Java runtime’s default SSL context. Existing connections can survive a bad replacement. Establish fresh connections for both node transport and application HTTPS requests.

![Certificate paths, subjects and expiry timestamps in a certificate inventory.](../../../../assets/change/ssl-certificates-expiry.jpg)

- For renewal with the [same certificate authority (CA)](https://www.elastic.co/docs/deploy-manage/security/same-ca), unchanged settings and unchanged passwords, replacing files under the same names allows [automatic reload](https://www.elastic.co/docs/deploy-manage/security/updating-certificates). Replace separate PEM certificate and private key files together. Elastic recommends a rolling restart.
- When the keystore password changes, use a [new filename](https://www.elastic.co/docs/deploy-manage/security/same-ca) to avoid premature reload. Update the settings and password, then perform a rolling restart.
- For a [CA change](https://www.elastic.co/docs/deploy-manage/security/different-ca), establish trust in the new CA first. Verify the new chain on nodes and affected clients. Remove the old trust entry only after no connections depend on it.

## Plugins

Most [plugins](https://www.elastic.co/docs/reference/elasticsearch/plugins/listing-removing-updating) require an exact match with the running Elasticsearch version, even for patch updates. Text analysis plugins built with the stable plugin API can run across the same major version, provided the node runs at least the version the plugin was built against.

Start with the [bundled JVM](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch). If `ES_JAVA_HOME` points to a separate JDK, check compatibility with the target version. After an operating system change, investigate any failed [bootstrap checks](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) if the node refuses to start.

## Changes to verify separately from the restart

| Change | Evidence and next action |
| --- | --- |
| [License](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get) | The default self-managed Basic license [does not expire](https://www.elastic.co/docs/deploy-manage/license/manage-your-license-in-self-managed-cluster). Paid license changes take effect without a restart. If the [update response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-post) lists features you would lose, compare the [subscription matrix](https://www.elastic.co/subscriptions) with actual usage before proceeding. |
| [REST API keys](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | Creation captures privileges at that time. Reducing a user’s roles alone does not establish that an existing key changed. Use owner credentials to [update](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key) an eligible [active key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key). Each update refreshes the owner’s privilege snapshot, so review the key’s role descriptors too. |
| [Snapshot repository](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/self-managed) | Grant write access to only one cluster and register the repository as read-only elsewhere. [Repository analysis](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-repository-analyze) performs real reads and writes. Success cannot rule out every failure, so test a restore separately before switching. |

Only a summary survives from the [Hosted 9.5.5 checks](https://github.com/Munsik/engineering-notes/blob/f917294a2260b665ca21bc7ca0129013ee0f20cf/labs/change/README.md). Voting exclusions were skipped and the settings requests sent `null`. That can clear existing settings. Avoid using it to check setting names in production.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Recheck election capacity and shard placement before taking the next node out of service.**

Shards may still be moving after a replacement. Pause if the remaining voters or disk capacity are insufficient and confirm recovery before resuming.

</aside>
