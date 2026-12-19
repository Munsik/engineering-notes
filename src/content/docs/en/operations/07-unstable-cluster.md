---
title: "Investigating repeated node-left events in Elasticsearch"
description: "Read the node-left reason on the elected master. A disconnection and a node lagging on cluster state updates call for different checks."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 07. Unstable cluster
  order: 7
---

While nodes keep leaving and rejoining, no other problem can be solved. Every time a node leaves, replicas are rebuilt, shards move again when it returns, and search and indexing fail in between. Health swings between yellow and red, so the metrics you would use to find the cause keep moving too.
The official documentation also says no other problem can be solved until the master is stable and node membership is fixed ([Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)). This article follows that order.

:::note[Scope]
- Elasticsearch 9.x on Linux, self-managed. The official documentation was rechecked in November 2026.
- Discovery and master election work the same way on Elastic Cloud Hosted, ECE and ECK. You just cannot change the settings yourself.
- The commands are in [`labs/operations/unstable-cluster.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/unstable-cluster.console).
- All commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 and returned 200. The OS commands and log searches could not be run on the lab and were not checked.
:::

[Key takeaway](#key-takeaway)

## Read the logs, not the stats

Stats APIs help very little on an unstable cluster. They show one moment, and the problem is a pattern that repeats over time. The official documentation recommends reading the elected master's log (same page).

When a node leaves, the elected master logs a line like this:

```text
[INFO ][o.e.c.c.NodeLeftExecutor] [master-1]
    node-left: [{data-4}{...}{10.0.0.14}{10.0.0.14:9300}{hds}]
    with reason [disconnected]
```

When it rejoins:

```text
[INFO ][o.e.c.c.NodeJoinExecutor] [master-1]
    node-join: [{data-4}{...}{10.0.0.14}{10.0.0.14:9300}{hds}]
    with reason [joining after restart, removed [24s] ago with reason [disconnected]]
```

- `NodeLeftExecutor` and `NodeJoinExecutor` lines appear only on the elected master. The `removed {...}` lines on other nodes do not include a reason.
- `joining after restart` in the join line means the node restarted. Find out why it went down from that node's log and [03](../03-node-failure-triage/).
- If it rejoined without a restart, follow the reason it left.

```console
GET _cat/master?v
GET _cat/nodes?v&h=name,node.role,master,uptime,heap.percent,cpu,load_1m&s=name
GET _health_report/master_is_stable
```

The `master_is_stable` indicator tells you whether the master has changed often recently or whether there is no master. Called on the node that left, it reports what that node saw.

## Three reasons a node leaves

| reason | Meaning | Default threshold |
| --- | --- | --- |
| `disconnected` | The connection from the master to that node closed | Immediate |
| `lagging` | The node did not apply the cluster state the master sent within the allowed time | `cluster.publish.timeout` 30 seconds + `cluster.follower_lag.timeout` 90 seconds |
| `followers check retry count exceeded` | The health checks the master sends every second failed or timed out several times in a row | 10 seconds per check, 3 in a row |

Sources: [Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster), [Discovery and cluster formation settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings). The official documentation warns against changing these values. Longer timeouts make it look as if nodes leave less often, but the cluster holds on to unresponsive nodes for longer.

`lagging` and `followers check retry count exceeded` can come from network delays or from an overloaded node. The reason alone cannot tell you which.

## Telling network problems from node problems

```mermaid
flowchart TD
    A["node-left keeps happening, no restart"] --> B{"reason"}
    B -- "disconnected" --> C["Connection cut from outside<br/>firewall, NAT, load balancer, device failure"]
    B -- "lagging<br/>followers check" --> D["Lower tcp_retries2<br/>so network problems surface sooner"]
    D --> E{"Does it turn into disconnected<br/>or Connection timed out?"}
    E -- "Yes" --> C
    E -- "No" --> F["Node overload<br/>GC, VM pauses, threads waiting"]
```

Many Linux distributions default `net.ipv4.tcp_retries2` to 15. With that value, the OS keeps retransmitting lost packets for several minutes, and all Elasticsearch sees in the meantime is `lagging` or failed checks. The official documentation recommends lowering it to 5. A broken path then shows up as a connection timeout or `disconnected` within tens of seconds ([Decrease the TCP retransmission timeout](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries)).

```bash
sysctl -w net.ipv4.tcp_retries2=5
# To make it permanent, use a file under /etc/sysctl.d/. See the OS setting checks in 03 for the order files are applied in
```

If, after lowering it, the symptom changes to `disconnected` or `Connection timed out`, keep looking at the network. If you still see `lagging` or failed checks, the network is unlikely and you should look at node performance. The official documentation also says this value does not fix a broken network or an overload. It only changes how soon the problem shows. Apply it as described in [checking OS settings in 03](../03-node-failure-triage/#checking-os-settings).

## When connections are cut from outside

Elasticsearch opens several TCP connections between nodes and assumes they stay open forever. The elected master does not close its connection to a node on its own unless that node leaves the cluster. So if you get `disconnected` without a restart, something outside Elasticsearch cut the connection ([Networking settings: long-lived connections](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings#long-lived-connections)).

The node on the other end logs a line like this:

```text
[WARN ][o.e.c.NodeConnectionsService] [data-1] reopened transport connection to node [{data-4}...]
    which disconnected exceptionally [500ms] ago but did not restart, so the disconnection is unexpected
```

| Common cause | How to check |
| --- | --- |
| Idle timeouts or session lifetime limits on firewalls and NAT | Device policies on the path between nodes. The official documentation says devices that cut old connections should not be used |
| TCP keepalive slower than the device timeout | `sysctl net.ipv4.tcp_keepalive_time`, `transport.tcp.keep_idle` |
| Devices that do not tolerate a long zero window | A busy node advertises a TCP window of 0 to pause receiving for a while. Check for a policy that cuts connections in this state |
| Packet loss, device failure, congestion | Packet captures on both nodes at the same time |

- Do not turn off `*.tcp.keep_alive`. Transport `keep_idle` and `keep_interval` cannot exceed 300 seconds, and if the OS value is above 300 it is lowered to 300 automatically (same page). So where a device's idle timeout is shorter than 300 seconds, set `transport.tcp.keep_idle` below it yourself.
- `Connection timed out` in the log means data or keepalives were retransmitted several times without a response. That is the OS's verdict, so it is an environment problem, not an Elasticsearch one (official documentation).
- For more detailed logs, turn on `logger.org.elasticsearch.transport.TcpTransport: DEBUG`.

## When a slow node gets removed

If it is not the network, the node that left did not respond in time. These are the causes the official documentation lists, and how to check them ([Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)).

| Cause | How to check |
| --- | --- |
| Long GC | GC log, `JvmMonitorService` warnings in the node log. [Heap pressure in 03](../03-node-failure-triage/#narrowing-down-heap-pressure) |
| VM pauses (hypervisor, snapshots, live migration) | Whether other processes on the same host also stalled, clock discontinuity warnings in the log |
| Waiting a long time on a particular thread | `jstack` from the few seconds before the node left, `InboundHandler` warnings in the log |
| Slow disk | Applying the cluster state also writes to disk. `iostat` |

Lines containing `warn threshold` in the log often point to the cause. If `lagging` keeps happening, turn on the logger below on the elected master. When a node is removed, it writes that node's hot threads to the master log.

```yaml
logger.org.elasticsearch.cluster.coordination.LagDetector: DEBUG
```

The output is gzip-compressed, base64-encoded and split over several lines. Decode it with `sed -e 's/.*://' | base64 --decode | gzip --decompress`. If you cannot predict when a node will leave, take a `jstack` every 15 seconds. The hot threads API needs the very threads that are causing the problem and can get stuck with them, but `jstack` does not use JVM threads (same page).

## When the master changes often

When a master is elected, that node logs `elected-as-master` and every node logs `master node changed`. Repeated `elected-as-master` lines mean the master is unstable ([Troubleshoot discovery](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)).

- While there is no master, requests get 503 `master_not_discovered_exception`. Master-eligible nodes log the reason every 10 seconds through the `ClusterFormationFailureHelper` logger.
- The official documentation recommends collecting at least 5 minutes of logs from every node.
- The causes are usually the same as above: the network, GC and VM pauses. If master-eligible nodes have other roles, data or ML load lands directly on the master.

The official recommendations for master nodes ([Node roles](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles#dedicated-master-node), [Resilience in small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)):

- Beyond a small number of nodes, make the master-eligible nodes dedicated nodes with only the `master` role.
- Use 3 master-eligible nodes. Only one master is elected, so adding more does not increase throughput, and with many of them elections take longer.
- Do not send client requests to dedicated master nodes.

## When the cluster state is large

The cluster state is metadata every node has to hold in the same form. It grows with the number of indices, shards and mappings, and every change has to be sent to and applied on every node. The larger it gets, the more easily `lagging` happens.

| Cause | Signal | Fix |
| --- | --- | --- |
| Mapping explosion | `put-mapping` piling up in pending tasks, repeated `update_mapping` in the master log, `Limit of total fields [1000]` errors | See below |
| Too many indices and shards | High master heap | Fewer than 3,000 indices per 1GB of master heap ([Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)), [Data 04](../../data/04-shards-and-bulk/) |
| ILM running too often | `ilm-` keeps appearing in pending tasks | Set `indices.lifecycle.poll_interval` back to the default 10 minutes |

Mapping explosion is when the number of fields keeps growing without end. It happens when JSON whose keys change every time (request parameters, objects keyed by user ID) goes into an index with dynamic mapping turned on ([Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)).

```console
GET _cluster/stats?filter_path=indices.mappings.total_field_count,indices.mappings.total_deduplicated_field_count
GET _cat/pending_tasks?v
GET logs-app-*/_field_caps?fields=*&filter_path=fields.*.*.type
```

- The default field limit is `index.mapping.total_fields.limit: 1000` per index. Beyond it, documents with new fields are rejected with 400 `mapper_parsing_exception`.
- With `index.mapping.total_fields.ignore_dynamic_beyond_limit: true`, documents are accepted and only the dynamic fields beyond the limit are ignored.
- Take objects with unpredictable keys as the `flattened` type, or turn off dynamic mapping for that part. Fields that already exist cannot be removed, so put the change in a new index template and move over with rollover or reindex.
- Raising the limit by a lot does not solve it. The official documentation says fixing the data structure at the source comes first.

## Reads timed out while the cluster was green

On December 18, 2026, we ran three Elasticsearch 9.6.0 nodes on Rancher Desktop. We left both master-eligible nodes connected and disconnected only data node n3 from the Docker network. The only copy of `single` was on n3. `paired` had copies on n1 and n3. We read the same document from n1 using `preference=_local` with a 0.8-second client timeout.

| Run | Disconnect to two nodes and red | At red, single / paired | Reconnect to three nodes and green |
| --- | --- | --- | --- |
| 1 | 32.50 s | 503 / 200 | 0.42 s |
| 2 | 32.86 s | 503 / 200 | 0.86 s |

In both runs the first health response was green, yet the next `single` read timed out. Once the node left, reads returned 503. All 28 `paired` probes per run returned 200. The container stayed running.

Times start when the network command returns and end at the first matching health observation. They include polling and intervening reads. An initial probe stalled for ten seconds, so the timed runs capture timeouts explicitly. When detection lags, compare read success with health. When recovery lags, inspect unassigned reasons and recovering shards. This covers one [node departure](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) with a surviving master quorum.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [partition.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/partition.py) · [partition.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/partition.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Read the elected master’s node-left reason for each departure.**

A disconnect and a slow cluster state update call for different checks. Keep the cause open if connection logs or node load at that time do not support the diagnosis.

</aside>

| Situation | First step |
| --- | --- |
| node-left keeps happening | In the elected master log, the reason and whether `joining after restart` appears |
| `disconnected`, no restart | Idle timeouts, keepalive and session lifetimes on devices between nodes |
| `lagging`, failed checks | Lower `tcp_retries2` to 5 and watch how the symptom changes |
| Not the network | GC, VM pauses, disk. `LagDetector` DEBUG and periodic `jstack` |
| The master changes often | Whether master-eligible nodes have other roles. Split out 3 dedicated nodes |
| `put-mapping` piling up | Find the growing fields and fix the source. Put limits and `flattened` in a new template |
| Someone suggests longer timeouts | Do not. It hides the cause and holds on to unresponsive nodes for longer |

## References

- [Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)
- [Discovery and cluster formation settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/discovery-cluster-formation-settings)
- [Decrease the TCP retransmission timeout](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries)
- [Networking settings: long-lived connections](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)
- [Troubleshoot discovery](https://www.elastic.co/docs/troubleshoot/elasticsearch/discovery-troubleshooting)
- [Node roles](https://www.elastic.co/docs/deploy-manage/distributed-architecture/clusters-nodes-shards/node-roles)
- [Resilience in small clusters](https://www.elastic.co/docs/deploy-manage/production-guidance/availability-and-resilience/resilience-in-small-clusters)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Mapping explosion](https://www.elastic.co/docs/troubleshoot/elasticsearch/mapping-explosion)
