---
title: "Investigating repeated node-left events in Elasticsearch"
description: "Match the node-left reason on the master at the time to the same node’s rejoin and shutdown records. Check master changes and failed reads separately."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 07. Unstable cluster
  order: 7
tags: [incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

A node disappears and comes back. The master logged `disconnected`. Should you start with the firewall? Follow the [node departure guide](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) and find the next join event for the same node first. A process restart also closes the connection.

:::note[Scope]
This guide covers self-managed Linux deployments. We checked the documentation on December 28, 2026. The [two-node experiment](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) on December 20 used Elasticsearch 9.6.0 Basic in Docker with security disabled. The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes clustering and the `flattened` field type in Basic. We did not test managed host settings or permissions for individual roles.
:::

[Key takeaway](#key-takeaway)

## Match logs to the incident

Identify the [current master](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-master) and check [node roles and uptime](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes). Use the [health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) for master stability and [cluster health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) for shard allocation. The four [diagnostic requests](https://github.com/Munsik/engineering-notes/blob/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/unstable-cluster.console) below require the `monitor` cluster privilege.

```console
GET _cat/master?v&h=node
GET _cat/nodes?v&h=name,node.role,master,uptime&s=name
GET _health_report/master_is_stable
GET _cluster/health
```

The master may have changed since the incident. Put [election messages](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting) in time order using `elected-as-master` and each node’s `master node changed` entries. If the master changed between departure and rejoin, use the master log for each event. Match the node ID in [`NodeLeftExecutor` and `NodeJoinExecutor`](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster). If the join says `joining after restart`, start with [the departing node’s shutdown records](../03-node-failure-triage/).

## Three reasons a node leaves

| Master log | What it establishes | What to check next |
| --- | --- | --- |
| `disconnected` | The connection from the master to the node closed. | Restart evidence and transport logs at both ends |
| `lagging` | The node did not apply a cluster state update in time. | State updates, GC pauses and disk latency |
| `followers check retry count exceeded` | Consecutive checks from the master were rejected or timed out. | Failure and timeout counts, process pauses and network delays |

When [fault detection](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-fault-detection) identifies a closed connection, the master attempts removal without waiting for retries. The [defaults](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings) for follower checks are a one-second interval, a ten-second timeout per check and three consecutive failures. These values alone cannot predict when you will observe a departure.

[Cluster state publication](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview) follows a separate sequence. The master steps down if the change fails to commit within `cluster.publish.timeout`, normally 30 seconds from the start of publication. If it commits in time, nodes that have yet to acknowledge applying it by the publication deadline get an additional `cluster.follower_lag.timeout` (90 seconds by default). Adding those two values does not give a general deadline for node removal.

## Telling network problems from node problems

The [departure reason](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) alone cannot distinguish network delays from node overload. Compare evidence from the same time interval.

```mermaid
flowchart TD
    A{"Next join found for this node ID?"}
    A -- No --> H["Leave restart status open<br/>Check times and log coverage"]
    A -- Yes --> B{"Restart recorded?"}
    B -- Yes --> C["Check the exit cause and restart time"]
    B -- No --> D["Compare network and node load records"]
    D --> E{"Does evidence line up with the departure?"}
    E -- Yes --> F["Look for repeats under the same conditions"]
    E -- No --> G["Keep the cause open and collect both logs"]
```

### When connections are cut from outside

If the node did not restart, compare transport logs at both ends with firewall idle limits and session lifetimes that might interrupt [long-lived TCP connections](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings). The [Linux retransmission guide](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries) gives 5 as an example for `net.ipv4.tcp_retries2`. Changing it also affects other applications’ TCP connections. Lossy paths may need a higher value. Record the current value, assess the impact and decide when to restore it before changing the setting. Shortening retries cannot fix packet loss.

### When a slow node gets removed

Compare [node performance records](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) for long garbage collection (GC) pauses, virtual machine stalls and blocked threads with the time of departure. For recurring `lagging` events, consider temporarily setting `org.elasticsearch.cluster.coordination.LagDetector` to DEBUG on the master. Its attempt to retrieve hot threads from the affected node can also fail, so keep the node’s JVM records.

## When the master changes often

[Collect at least five minutes of logs from all nodes](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting). If no master is elected, check whether [a majority of the current voting configuration](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) can communicate. If elections keep succeeding, find out when and why each winner stepped down.

Without a master, [the default `cluster.no_master_block` setting](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings) of `write` blocks writes. Reads may use the last known state and return stale or incomplete data. A successful read cannot confirm election of a new master.

In [small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters), two votes from three eligible nodes can elect a master. Using [dedicated master-eligible nodes](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles) to isolate workloads is a separate decision. Candidates can also serve other roles.

## When the cluster state is large

[Cluster state](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview) includes index mappings and shard placement. Updates usually transmit the differences. If `put-mapping` builds up in [pending tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-pending-tasks), track field counts in [cluster statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats) and check the target index with the [field capabilities API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps). Distinguish defaults from explicit values when [reading cluster settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings).

The `_field_caps` example also requires index privileges. Check the `view_index_metadata` and `read` entries in the API documentation for the target index. The settings example uses `filter_path` to return only selected `defaults`. That response cannot establish the effective settings on every node. Check explicit cluster settings and node-specific settings too.

For a [mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion), look for objects that introduce a new key for each value. The [default limit of 1,000 fields](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) includes object mappings and aliases. For unpredictable keys, [`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened) maps an object as one field. Its values are indexed like keywords, so consider a separate numeric field for numeric ranges.

### When a write succeeds but a field search misses the document

We checked field searches before stopping a node in the [two-node experiment](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) on December 20, 2026. Each run used two indices with one primary shard each on `lead` and no replicas. We mapped `seq` in advance, set the field limit to one and varied only `index.mapping.total_fields.ignore_dynamic_beyond_limit`. We sent the same document `{"seq":1,"extra":42}` to both indices.

For both formal runs we expected `false` to reject the document at the limit and `true` to store it without making the new field searchable. Both runs gave the same results.

| Check | `false` | `true` |
| --- | --- | --- |
| Write | HTTP 400 | HTTP 201 |
| Match all | 0 hits | 1 hit |
| Search for `extra` equal to 42 | 0 hits | 0 hits |

The HTTP 400 error was a `document_parsing_exception` citing the field limit. With HTTP 201, [the source](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field) retained `extra: 42` and [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field) listed `extra`. If a field must be searchable, check a known value as well as write success. This comparison cannot establish whether field growth caused a node to leave.

<span id="reads-timed-out-while-the-cluster-was-green"></span>

## Reads timed out after a green health check

The [three-node 9.6.0 experiment on Rancher Desktop](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) on December 18, 2026 was a separate experiment. We disconnected and reconnected data node `n3` twice on the same cluster. Both master-eligible nodes stayed connected. The archive has no license response to establish the subscription tier. Only `n3` held `single`. Both `n1` and `n3` held `paired`. The [probe](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/partition.py) checked health from `n1`, then read a document from `single` and `paired` in order using `preference=_local` with a 0.8-second client timeout per read.

| Network trial | Run 1 | Run 2 |
| --- | --- | --- |
| First observation of two nodes and red | 32.502 s | 32.856 s |
| Successful `single` reads | 0/28 | 0/28 |
| Successful `paired` reads | 28/28 | 28/28 |
| First observation of three nodes and green after reconnection | 0.422 s | 0.863 s |

In the [archived responses](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/partition.json), each run had 28 read attempts per index during isolation. The count includes timeouts and excludes reads before disconnection and after reconnection. In each run the first 26 `single` reads timed out, followed by one HTTP 502 and one 503. The HTTP 200 rates were 0% for `single` and 100% for `paired` in both runs.

Each of the first 27 failed `single` reads followed a green health check. The two requests were sequential. The status at the instant the read failed is unknown. The archive lacks the master’s departure log and the 502 response body. The departure reason and cause of the 502 remain open.

Each interval starts when the network command finishes and ends at the first matching health response. It includes intervening reads and waits. The runs differed by 0.354 s after disconnection and 0.441 s after reconnection. Check other shards and actual user requests before estimating the impact beyond this document.

## Comparing a pause with a restart

The [two-node experiment](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) on December 20, 2026 kept the network attached. We excluded two pilot runs in which the license lookup returned HTTP 404 at startup. Each of the two formal runs used a fresh cluster. We confirmed the Basic license before proceeding. Only `lead` was eligible to be master.

After the first pilot result we set the checks for the formal runs. We expected a pause of `peer` to produce three follower check timeouts and a rejoin without a restart marker after resumption. Next, we expected a forced exit to produce `disconnected` and a restart to produce `joining after restart`. For each action we checked that one node remained and that the cluster returned to two nodes and green health.

Within each run the same node ID linked both departures of `peer` to its two returns. The ID differed between runs. After each action the node count fell from two to one and returned to two. Both one-node checks showed green health in each run. The test indices had their primaries on `lead` and no replicas.

| Observations | Pause and resume | Forced exit and restart |
| --- | --- | --- |
| Departure reason | `followers check retry count exceeded` with three timeouts | `disconnected` |
| Rejoin | No restart marker | `joining after restart` |
| Time to observe one node, run 1 | 32.268 s | 0.065 s |
| Time to observe one node, run 2 | 32.429 s | 0.059 s |

Each interval ran from the end of the pause or forced exit command to the health response showing one node. The runs differed by 0.161 s for pauses and 0.006 s for forced exits. The health request had a 70-second timeout. The table reports observed intervals within that limit. We did not time log emission or recovery, and the order of the actions was fixed.

Both runs produced the expected departure and rejoin records. A pause alone caused follower checks to time out. Terminating the process produced a disconnect even though the network remained attached. We did not test loss of the elected master. Neither run recorded a `lagging` departure.

Before closing the incident, [check for missing documents](../10-incident-runbook/#why-only-one-document-appeared-after-health-returned-to-green). This check compares failed search shards and missing document IDs. The earlier experiment used single-document reads.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**For each departure, read the `node-left` reason on the node that was master at the time. Match it to the next join for the same node ID.**

A `disconnected` entry alone cannot establish a firewall fault. Both runs produced that entry after a forced exit. If the rejoin says `joining after restart`, check why the node exited and when it restarted.

If you cannot find the join record, leave the restart question open. If the timestamps conflict or records are incomplete, leave the cause open and compare transport logs at both ends with node load. Even if health returns to `green`, wait to declare recovery until you can read the affected documents through the path that failed.

</aside>
