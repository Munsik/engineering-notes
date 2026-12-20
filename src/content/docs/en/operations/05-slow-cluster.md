---
title: "Troubleshooting slow searches and indexing in Elasticsearch"
description: "Isolate the slowdown to a cluster, node or request. Compare hot threads, thread pool queues and running tasks from the same time window."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 05. Slow cluster
  order: 5
---

A dashboard slows down while average cluster CPU stays low. Is one node queuing requests, or is the slowdown confined to a particular query?

:::note[Scope]
- Elasticsearch 9.x. The official documentation and Elasticsearch source were rechecked in November 2026. Where features went GA in different versions, the text says so.
- The commands are in [`labs/operations/slow-cluster.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/slow-cluster.console).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. Because the lab is shared, requests that change cluster settings were sent with `null` instead of a value, to check only that the setting names are accepted.
:::

[Key takeaway](#key-takeaway)

## Start with the scope

Open **Inspect** on the slow panel and check the Elasticsearch request and timing. If the same request is slow on its own, follow the [Elasticsearch performance guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance) to trace the search and node load. If the search is fast but the page lags, use the [Kibana traffic guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-traffic-scaling-considerations) to check when interactive use overlaps with background work.

This is the order I use. Once an earlier step narrows the scope, go straight to the section for it.

```mermaid
flowchart TD
    A["Slowness reported"] --> B{"Are CPU and queues high on all nodes?"}
    B -- "Yes" --> C["Not enough resources for the throughput<br/>or a heavy job across the whole cluster"]
    B -- "Only some nodes" --> D["Hot spotting<br/>hardware differences, shard placement"]
    B -- "No" --> E{"Are only certain requests slow?"}
    E -- "Yes" --> F["Find the slow requests<br/>tasks, query log, slow log, profile"]
    E -- "No" --> G{"Cluster metrics normal, but<br/>clients slow or disconnected?"}
    G -- "Yes" --> H["Client connections<br/>timeouts, connection reuse, keepalive"]
    G -- "No" --> I["Cluster task backlog<br/>pending tasks"]
```

Commands for the first call:

```console
GET _cat/nodes?v&s=cpu:desc&h=name,node.role,master,cpu,load_1m,load_5m,heap.percent,available_processors
GET _cat/thread_pool/search,write?v&s=n,nn&h=n,nn,a,q,r,c
GET _cat/pending_tasks?v
```

- The `available_processors` column is GA from Stack 9.3 ([High CPU usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage)). If nodes in the same tier show different values, align the hardware first.
- `cpu` in `cat nodes` is a point-in-time value, and thread pool `rejected` and `completed` are cumulative since the node started. Do not look only once. Check at least twice, a few minutes apart ([Task queue backlog](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)).
- The official documentation recommends investigating when CPU stays above 95% for a long time. It also says load average divided by the processor count is not enough on its own and should be read together with response times (the same High CPU usage page).

## When CPU is high: hot threads

`GET _nodes/hot_threads` shows stack traces of the Java threads that used the most CPU over a period (500ms by default). It does not map directly to a task, but it tells you what the node is spending time on.

```console
GET _nodes/hot_threads?threads=5
GET _nodes/<node_name>/hot_threads?threads=10&interval=1s
```

These names in a stack trace hint at what is running ([High CPU usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage)).

| In the stack trace | Meaning |
| --- | --- |
| `org.elasticsearch.action.search`, `org.elasticsearch.search` | Search |
| `org.elasticsearch.xpack.esql` | ES\|QL |
| `org.elasticsearch.index.fielddata.ordinals.GlobalOrdinalsBuilder.build` | Building global ordinals (first keyword aggregation, right after a refresh) |
| `org.elasticsearch.ingest.Pipeline`, `org.elasticsearch.grok` | Ingest pipelines, grok |
| `org.elasticsearch.cluster.metadata.Metadata.findAliases` | Alias resolution (with a very large number of aliases or indices) |
| `org.elasticsearch.common.regex` | Regular expressions |

Thread names are clues too. `[search]` is search, `[write]` is indexing, and `[management]` is management work such as collecting stats. If you take it again a few minutes later and the same stack trace keeps appearing, that work is not making progress (same page).

High CPU is often caused by GC. If hot threads shows a large `other` CPU share or the GC log shows long GCs in a row, go to [heap pressure in 03](../03-node-failure-triage/#narrowing-down-heap-pressure).

## Thread pools and rejections

Requests run in thread pools. When every thread is busy, requests wait in a queue, and when the queue is full they are rejected with 429 `es_rejected_execution_exception` ([Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)).

Default sizes in 9.x. `P` is the number of processors allocated to the node.

| Pool | Size | Queue | Notes |
| --- | --- | --- | --- |
| `search` | `floor(P × 3 / 2) + 1` | size × 1000 | Up to 8.x the queue was fixed at 1000 |
| `write` | `P` | `max(10000, P × 750)` | Fixed at 10000 up to 9.1. Up to 9.0, bulk also ran in this pool |
| `write_coordination` | `P` | 10000 | From 9.1. Coordinates bulk requests |
| `management` | Up to 5 (scaling) | - | Management work such as collecting stats and status queries |

Source: [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings). The same values were also checked in the 9.0 and 9.5 source (`DefaultBuiltInExecutorBuilders.java`).

With two allocated processors on 9.6.0, `search` had four threads and a queue of 4,000. Both write pools had two threads and a queue of 10,000 each. [Both fresh nodes](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts) reported these capacities. Measure throughput separately.

A bigger queue does not make rejections go away. It only means more requests wait, so responses get slower and heap use goes up. The official documentation also says to change thread pool sizes only after load testing ([Task queue backlog](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)).

If `queue` stays high, there is long-running or CPU-heavy work. If it spikes briefly, requests are arriving in bursts. Handle the first with the task checks below, and the second by spreading requests out (same page).

## Finding long-running tasks

```console
GET _tasks?detailed=true&human=true&group_by=none&actions=indices:data/read/search*,indices:data/read/esql*
GET _tasks?detailed=true&human=true&actions=indices:*write*
```

- Look for tasks with a large `running_time_in_nanos`. This is elapsed time, not CPU time.
- `description` contains the target indices and the query body. For ES|QL, the query string appears as is.
- `indices:*search*` only catches Query DSL and async search, not ES|QL, EQL or SQL. Specify the actions separately, as above ([Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)).
- If the caller set an `X-Opaque-Id` header, `headers` shows where the request came from. Kibana puts screen information in this header.

How to cancel them, and the settings that stop running queries, are covered in [06](../06-expensive-queries/).

## When cluster tasks pile up

`GET _cat/pending_tasks` lists cluster state changes the master has not processed yet. They can pile up while the cluster is unstable, but if they keep piling up at normal times, there is a problem with settings or request patterns ([Task queue backlog](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)).

| Task that piles up | Common cause |
| --- | --- |
| `ilm-` | ILM runs every 10 minutes by default (`indices.lifecycle.poll_interval`). If these keep appearing, the interval was lowered, or there are too many indices for the master heap |
| `put-mapping` | Dynamic mapping keeps creating new fields. See [mapping explosion in 07](../07-unstable-cluster/#when-the-cluster-state-is-large) |
| `shard-started` | Recovery in progress. Check whether `cluster.routing.allocation.*` was changed |

## When only some nodes are slow: hot spotting

If only a few nodes in the same tier keep high CPU, heap or disk, that is hot spotting. The official documentation says to treat it as a problem if it lasts more than 30 seconds or keeps coming back ([Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)).

| Cause | How to check |
| --- | --- |
| Different hardware (CPU, disk, network, other processes on the same host) | `GET _cat/nodes?v&s=name&h=name,node.role,disk.total,heap.max,available_processors` |
| Uneven shard count or size | `GET _cat/allocation?v&s=node&h=node,shards,disk.percent,disk.indices,disk.used` |
| Shards of write-heavy indices concentrated on a few nodes | `GET _cat/thread_pool/write,search?v&s=n,nn&h=n,nn,q,a,r,c` |
| A restarted node received many new shards after a rollover | Shard counts in `cat allocation`, `cat recovery` |

For write hot spotting the official documentation recommends two things: match the primary and replica count of write-heavy indices to the number of indexing nodes, and cap the shards per node with `index.routing.allocation.total_shards_per_node` (same page). Measurements and the diagnosis order are in [Data 04](../../data/04-shards-and-bulk/#when-writes-pile-onto-one-shard-or-node).

If `total_shards_per_node` is set too tight, the shards have nowhere to go when a node leaves, and the cluster turns yellow or red. Work out the value from the number of nodes that remain.

## Recording slow requests

If nobody was watching during the incident, you need records to look at later. The tools differ by version.

| Tool | Status | What it records |
| --- | --- | --- |
| Search slow log | GA | Per-shard query and fetch phase time. Set per index. Off by default (`-1`) |
| Indexing slow log | GA | Per-document indexing time. The only option on the indexing side |
| Query logging | Preview from Stack 9.4 | Total time of Query DSL, ES\|QL, EQL and SQL requests. `*_querylog.json` on the coordinating node |
| Search task watchdog | GA from Stack 9.4 | Writes hot threads to the log while a long-running search is in progress. Off by default |
| Query activity (Kibana) | Preview from Stack 9.4 | List of running queries, with cancellation |

Sources: [Slow log settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/slow-log), [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs), [Search task watchdog settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings#search-task-watchdog-settings), [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity). The setting names and defaults for the watchdog and query logging were also checked in the 9.5 source (`SearchTaskWatchdog.java`, `QueryLogging.java`).

The slow log records only time spent on the shard. Time the request waited on the coordinating node and time spent gathering results from several shards are not included. The official documentation also recommends moving search to query logging. Use the slow log on versions before 9.4, or when a preview feature is hard to justify in production.

```console
PUT logs-app-*/_settings
{
  "index.search.slowlog.threshold.query.warn": "5s",
  "index.search.slowlog.threshold.query.info": "2s",
  "index.search.slowlog.threshold.fetch.warn": "1s",
  "index.search.slowlog.include.user": true
}

PUT _cluster/settings
{
  "persistent": {
    "elasticsearch.querylog.enabled": true,
    "elasticsearch.querylog.threshold": "2s"
  }
}

PUT _cluster/settings
{
  "persistent": {
    "search.task_watchdog.enabled": true
  }
}
```

- Slow log settings applied to a data stream with `_settings` reach only the current backing indices. To keep them after rollover, add them to the index template settings too.
- The default query logging `threshold` is 0, which records every query. Always set a value when you turn it on. Records beyond what it can process may be dropped (Query logging page).
- The watchdog threshold is 3 seconds by default on both coordinating and data nodes (`search.task_watchdog.coordinator_threshold`, `data_node_threshold`). Hot threads in the log are gzip-compressed and base64-encoded. Decode them with `base64 --decode | gzip --decompress`.
- To look at one query in detail, run it again with `"profile": true` or use Search Profiler in Kibana. Profiling slows only that request, so during business hours run it on a smaller scope.

## When the cluster is healthy but clients are slow

If cluster metrics look normal but the application gets timeouts or connection errors, look at the client and the network in between.

**A search can outlive the client timeout.** Elasticsearch automatically cancels the search when the HTTP connection closes. The official documentation recommends configuring clients to close the HTTP connection when a request is aborted or times out ([Search cancellation](https://www.elastic.co/docs/solutions/search/the-search-api#global-search-cancellation)). Before retrying, check the task list to see if the first search is still running.

**The search API `timeout` is per shard.** `timeout` in the request body applies to the query phase on each shard. When it is exceeded, you get the partial results gathered so far and `"timed_out": true`. It does not cap the total request time ([Search timeout](https://www.elastic.co/docs/solutions/search/the-search-api#search-timeout)).

**Connection errors only at quiet times.** If things are fine during the day but the first request fails at night or on weekends, suspect the idle timeout of a device in between (firewall, NAT, load balancer). The device has already closed a connection left in the connection pool, the client does not know, sends a request on it and gets an RST or a timeout.

| Check | What to look at |
| --- | --- |
| Idle timeout of devices in between | Ask the team that runs them for the value |
| Linux keepalive delay | Check `sysctl net.ipv4.tcp_keepalive_time`. The [kernel default](https://docs.kernel.org/networking/ip-sysctl.html) is two hours (7,200 seconds). This applies when the socket enables keepalive and inherits the idle time. |
| Elasticsearch HTTP keepalive | On Linux and macOS, `http.tcp.keep_idle` sets the first probe delay and `http.tcp.keep_interval` sets the probe interval. Each inherits its `network.tcp.*` counterpart. Explicit values are capped at 300 seconds. Changes require a restart. |
| Client connection pool | An option to close idle connections before the device timeout, and retrying on another node on failure |

Before changing the [network settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings), check whether probes reset the device’s idle timer. If they do not, test retiring pooled connections before that deadline. Transport connections between nodes cut for the same reason make the cluster unstable. That case is covered in [07](../07-unstable-cluster/#when-connections-are-cut-from-outside).

<span id="which-signals-changed-as-search-load-rose"></span>

## Signals under increasing search load

On December 18, 2026, three Elasticsearch 9.6.0 nodes shared two vCPUs on Rancher Desktop. Each request ran the same scripted aggregation over 30,000 documents on one shard. We disabled the request cache and warmed up five times. We deliberately limited search to one thread and four queue slots, alternating one and ten clients for two six-second runs each. Each client waited 40 ms after a response.

| Concurrent clients | Rejected / total | Successful request p95 | Data node CPU | GC time delta |
| --- | --- | --- | --- | --- |
| 1, run 1 | 0 / 82 | 33.50 ms | 32.37% | 16 ms |
| 10, run 1 | 347 / 661 | 113.04 ms | 102.02% | 0 ms |
| 1, run 2 | 0 / 83 | 32.92 ms | 33.04% | 13 ms |
| 10, run 2 | 360 / 687 | 103.54 ms | 102.82% | 9 ms |

Sort successful round trips and take the one-based rank ceiling(0.95 × count) for p95. Including fast 429s can hide how long it took to get results. CPU is the increase in process CPU time on the shard host divided by elapsed time, with one core at 100%. GC time sums collection time deltas across collectors.

At ten clients the queue reached four in both runs. Increases in [search rejections](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) matched the HTTP 429 counts. Rejection rates were 52.50% and 52.40%. Successful p95 differed by 9.50 ms between those runs, yet GC time fell relative to the lighter load. Limit concurrency and reduce aggregation cost before adding heap, then repeat the load. These deliberately small queues cannot establish capacity under default settings.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [load.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/load.py) · [load.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/load.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Start with the node whose search queue grew during the slowdown.**

A low cluster average can hide one busy node. Compare its hot threads and running tasks from the same interval. If a request recurs, trace it to the caller.

</aside>

| Situation | First step |
| --- | --- |
| High CPU on all nodes | Use hot threads to see what it is. If it is not a heavy job, there are not enough nodes for the throughput |
| High on only a few nodes | Hardware, shard placement, shard count of write indices |
| `search` queue stays high | Find and cancel long-running search tasks, then apply the protection settings in [06](../06-expensive-queries/) |
| `write` rejections | Bulk size and concurrency, hot spotting. Growing the queue comes last |
| Pending tasks keep piling up | `put-mapping` means growing fields, `ilm-` means the poll interval and index count |
| Cluster healthy, only clients see errors | Client timeout handling, connection pools, idle timeouts of devices in between |
| The cause was never found | Turn on query logging or the slow log, and the watchdog, for next time |

## References

- [High CPU usage](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage)
- [Task queue backlog](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog)
- [Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)
- [Thread pool settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings)
- [Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)
- [Hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting)
- [Slow log settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/slow-log)
- [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs)
- [Search task watchdog settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings)
- [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)
- [Search cancellation](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Networking settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings)
