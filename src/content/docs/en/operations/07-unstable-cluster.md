---
title: "Investigating repeated node-left events in Elasticsearch"
description: "Read the node-left reason on the elected master. A disconnection and a node lagging on cluster state updates call for different checks."
translatedFrom: 94ab0affb399667f584ca8e96a12b0236c177530
sidebar:
  label: 07. Unstable cluster
  order: 7
---

A node disappears and comes back. The master logged `disconnected`. Should you start with the firewall? Follow the [node departure guide](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) and find the next join event for the same node first. A process restart also closes the connection.

:::note[Scope]
We checked self-managed Linux deployments on December 20, 2026. The [new trials](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) used Elasticsearch 9.6.0 Basic in Docker with security disabled. The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes clustering and the `flattened` field type in Basic. We did not test managed host settings or permissions for individual roles.
:::

[Key takeaway](#key-takeaway)

## Match logs to the incident

Identify the [current master](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-master) and check [node roles and uptime](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes). Use the [health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) for master stability and [cluster health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) for shard allocation. The following [diagnostic requests](https://github.com/Munsik/engineering-notes/blob/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/unstable-cluster.console) require the `monitor` cluster privilege.

```console
GET _cat/master?v&h=node
GET _cat/nodes?v&h=name,node.role,master,uptime&s=name
GET _health_report/master_is_stable
GET _cluster/health
```

The master may have changed since the incident. Put [election messages](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting) in time order using `elected-as-master` and each node’s `master node changed` entries. In the logs of the master at that time, match the node ID in [`NodeLeftExecutor` and `NodeJoinExecutor`](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster). If the join says `joining after restart`, start with [the departing node’s shutdown records](../03-node-failure-triage/).

## Three reasons a node leaves

| Master log | What it establishes | What to check next |
| --- | --- | --- |
| `disconnected` | The connection from the master to the node closed. | Restart evidence and transport logs at both ends |
| `lagging` | The node did not apply a cluster state update in time. | State updates, GC pauses and disk latency |
| `followers check retry count exceeded` | Consecutive checks from the master were rejected or timed out. | Failure and timeout counts, process pauses and network delays |

When [fault detection](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-fault-detection) identifies a closed connection, the master attempts removal without waiting for retries. The [defaults](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings) for follower checks are a one-second interval, a ten-second timeout per check and three consecutive failures. These values alone cannot predict when you will observe a departure.

[Cluster state publication](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview) follows a separate sequence. The master steps down if a change is not committed within `cluster.publish.timeout` (30 seconds by default). After commitment, nodes that fall behind get an additional `cluster.follower_lag.timeout` (90 seconds by default) to acknowledge application. Adding those two values does not give a general deadline for node removal.

## Telling network problems from node problems

The [departure reason](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) alone cannot distinguish network delays from node overload. Compare evidence from the same time interval.

```mermaid
flowchart TD
    A["Match departure and join by node ID"] --> B{"Restart recorded?"}
    B -- Yes --> C["Check the exit cause and restart time"]
    B -- No or unknown --> D["Compare network and node load records"]
    D --> E{"Does evidence line up with the departure?"}
    E -- Yes --> F["Look for repeats under the same conditions"]
    E -- No --> G["Keep the cause open and collect both logs"]
```

### When connections are cut from outside

If the node did not restart, compare transport logs at both ends with firewall idle limits and session lifetimes that might interrupt [long-lived TCP connections](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings). The [Linux retransmission guide](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries) gives 5 as an example for `net.ipv4.tcp_retries2`. Changing it also affects other applications’ TCP connections. Lossy paths may need a higher value. Check the current setting and impact first. Shortening retries cannot fix packet loss.

### When a slow node gets removed

Compare [node performance records](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) for long garbage collection (GC) pauses, virtual machine stalls and blocked threads with the time of departure. For recurring `lagging` events, consider temporarily setting `org.elasticsearch.cluster.coordination.LagDetector` to DEBUG on the master. Its attempt to retrieve hot threads from the affected node can also fail, so keep the node’s JVM records.

## When the master changes often

[Collect at least five minutes of logs from all nodes](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting). If no master is elected, check whether [a majority of the current voting configuration](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/modules-discovery-quorums) can communicate. If elections keep succeeding, find out when and why each winner stepped down.

Without a master, [the default `cluster.no_master_block` setting](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings) of `write` blocks writes. Reads may use the last known state and return stale or incomplete data. A successful read cannot confirm election of a new master.

In [small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters), two votes from three eligible nodes can elect a master. Using [dedicated master-eligible nodes](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles) to isolate workloads is a separate decision. Candidates can also serve other roles.

## When the cluster state is large

[Cluster state](https://www.elastic.co/docs/deploy-manage/distributed-architecture/discovery-cluster-formation/cluster-state-overview) includes index mappings and shard placement. Updates usually transmit the differences. If `put-mapping` builds up in [pending tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-pending-tasks), track field counts in [cluster statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats) and check the target index with the [field capabilities API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-field-caps). Distinguish defaults from explicit values when [reading cluster settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings).

For a [mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion), look for objects that introduce a new key for each value. The [default limit of 1,000 fields](https://www.elastic.co/docs/reference/elasticsearch/index-settings/mapping-limit) includes object mappings and aliases. For unpredictable keys, [`flattened`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/flattened) maps an object as one field. Its values are indexed like keywords, so consider a separate numeric field for numeric ranges.

### When a write succeeds but a field search misses the document

In [both runs](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) we mapped `seq` on one primary shard per index and set the field limit to one. We sent the same document `{"seq":1,"extra":42}` to two indices, varying only `index.mapping.total_fields.ignore_dynamic_beyond_limit`.

| Setting | Write | Match all | Search for extra equal to 42 |
| --- | --- | --- | --- |
| `false` | HTTP 400 · `document_parsing_exception` | 0 hits | 0 hits |
| `true` | HTTP 201 | 1 hit | 0 hits |

Response codes and counts were identical across both runs. The accepted document retained `extra: 42` in [the source](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-source-field), but [`_ignored`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-ignored-field) listed `extra`. If a field must be searchable, check a known value as well as write success. We did not test whether crossing the field limit causes a node to leave.

## Reads timed out while the cluster was green

On December 18, 2026 we disconnected data node n3 from the Docker network in a [three-node 9.6.0 cluster on Rancher Desktop](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks). Both master-eligible nodes stayed connected. Only n3 held `single`. Both n1 and n3 held `paired`. The [probe](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/partition.py) checked health from n1, then read single and paired in order with `preference=_local` and a 0.8-second client timeout per read.

| Run | First observation of two nodes and red | Successful single reads | Successful paired reads | First observation of three nodes and green after reconnection |
| --- | --- | --- | --- | --- |
| 1 | 32.502 s | 0/28 | 28/28 | 0.422 s |
| 2 | 32.856 s | 0/28 | 28/28 | 0.863 s |

In the [archived responses](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/partition.json), HTTP 200 rates over 28 attempts per index during isolation were 0% and 100% in both runs. Each time, single produced 26 client timeouts, one HTTP 502 and one 503, in that order. The status code alone cannot explain the 502. Health was green just before each of the first 27 attempts. The health checks and reads were sequential.

Times start when the network command finishes and include intervening reads and waits. The two runs differed by 0.354 s after disconnection and 0.441 s after reconnection. A higher rate means more successful reads of this document on this path. Check other shards and actual user requests too.

## Comparing a pause with a restart

On December 20, 2026 we ran a [separate two-node test](https://github.com/Munsik/engineering-notes/tree/c58909bd8c8d9ba64595cd1b365f65033a1a0111/labs/operations/node-left) with lead as the only master-eligible node. In both trials we paused and resumed the peer container, then killed and restarted it after it rejoined. We kept its network attached throughout.

| Action | Master’s departure log | Rejoin log | Time to observe one node, runs 1 / 2 |
| --- | --- | --- | --- |
| Pause | `followers check retry count exceeded` with three timeouts | No restart marker | 32.268 s / 32.429 s |
| Kill | `disconnected` | `joining after restart` | 0.065 s / 0.059 s |

The time from command completion to a health response showing one node differed by 0.161 s between pauses and 0.006 s between kills. These intervals measure neither time to log emission nor recovery time. A pause alone caused missed checks, and terminating the process produced a disconnect. In production, keep the cause open until you can correlate the events with records of a pause or exit.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Read the elected master’s node-left reason for each departure.**

A disconnect and a slow cluster state update call for different checks. Keep the cause open if connection logs or node load at that time do not support the diagnosis.

</aside>
