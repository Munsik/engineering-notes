---
title: "Troubleshooting slow searches and indexing in Elasticsearch"
description: "Isolate the slowdown to a cluster, node or request. Compare hot threads, thread pool queues and running tasks from the same time window."
translatedFrom: c6f6e02dac0ace9e0a31454c4f93c9346f1e7dc9
sidebar:
  label: 05. Slow cluster
  order: 5
---

A dashboard slows down, yet average cluster CPU is low and the search queue is empty when you check. How can you tell whether requests waited or a single node rejected work during the slowdown?

:::note[Scope and prerequisites]
Checked on December 20, 2026 for self-managed Elasticsearch 9.x. We ran [eight inspection requests](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/slow-cluster.console) in an [isolated 9.6.0 Basic lab](https://github.com/Munsik/engineering-notes/tree/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst). Security was disabled, so the results do not establish production account privileges. Feature status is listed below.
:::

[Key takeaway](#key-takeaway)

## Start with the scope

Open [Inspect](https://www.elastic.co/docs/explore-analyze/dashboards/using) on the slow panel. Record the target indices, time range and request. If the same search is slow on its own, investigate [search and indexing load](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance). If it runs quickly but the page lags, check [Kibana traffic and response processing](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-traffic-scaling-considerations) too. Search [`took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) measures time from receipt at the coordinating node until the response is ready to send. It includes search pool queue time but excludes response serialization and delivery to the client.

```mermaid
flowchart TD
    A["CPU and queues by node in the same interval"] --> B{"Where was the load?"}
    B -->|All nodes| C["Check common requests and changes in throughput"]
    B -->|Some nodes| D["Compare shard placement and work per node"]
    B -->|No visible spike| E["Compare rejection deltas with request logs"]
    E --> F["Compare client and server timings"]
```

```console
GET _cat/nodes?format=json&s=cpu:desc&h=name,node.role,cpu,heap.percent,available_processors
GET _cat/thread_pool/search,write,write_coordination?format=json&h=node_name,name,active,queue,rejected,completed
GET _cluster/pending_tasks
```

The [node list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) shows logical processors available to the JVM in `available_processors`. The [CPU guide](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage) marks this column for 9.3 and later. Omit it on earlier releases. Elastic recommends investigating sustained CPU above 95%. Investigate below that level too if queuing and user latency rise together.

## When CPU is high

Use [`GET _nodes/hot_threads?threads=5`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads) to sample the stacks of busy threads. The default interval is 500 ms. In the [stack traces](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage), look for `org.elasticsearch.search` for search work, `GlobalOrdinalsBuilder.build` for global ordinals and `org.elasticsearch.ingest.Pipeline` for ingest processing. A recurring stack alone cannot prove that one task has stalled. Record task IDs and elapsed time. Follow up with [heap checks](../01-daily-checks/) if garbage collection (GC) took unusually long.

## Thread pools and rejections

For each [thread pool](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool), `active` and `queue` show running and waiting tasks at collection time. The [counters](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog) `rejected` and `completed` accumulate since node startup. Subtract the starting reading from the ending reading for the same node and pool. Split intervals at restarts. Check the error type for [HTTP 429](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) even when rejections rise. A memory circuit breaker can also return 429.

Calculate [default sizes](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) from the allocated processor count `P` in [node info](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info). Both [earlier 9.6.0 trial-license nodes](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts) reported `P=2`.

| Pool | Default threads | Default queue and exceptions | Observed on each node |
| --- | --- | --- | --- |
| `search` | ⌊3P/2⌋ + 1 | 1,000 times the thread count in 9.x | 4 threads, 4,000 slots |
| `write` | P | 10,000 through 9.1, then the larger of 10,000 and 750P | 2 threads, 10,000 slots |
| `write_coordination` | P | 10,000 slots for bulk coordination from 9.1. In 9.0 write handled it | 2 threads, 10,000 slots |

For sustained queues, look for long-running work. For recurring spikes, stagger submissions and see whether both successful request latency and the rejection rate fall. Test the same workload before increasing queue capacity.

### Rejections with an empty queue

We limited a fresh 9.6.0 Basic node to one search thread and four queue slots. We indexed 30,000 synthetic documents on one primary shard and warmed up five times with the same sum aggregation and the request cache off. Each trial started on a new node. We sent ten requests serially, ten in parallel, then ten serially again. The queue was empty immediately before and after every batch.

| New trial | Initial serial 429s | Parallel 429s | Final serial 429s | Cumulative search pool rejections |
| --- | --- | --- | --- | --- |
| [Trial 1](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run1.jsonl) | 0/10 | 6/10 | 0/10 | 0 → 0 → 6 → 6 |
| [Trial 2](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run2.jsonl) | 0/10 | 6/10 | 0/10 | 0 → 0 → 6 → 6 |

In each parallel batch five requests were rejected in the query phase and one in fetch. Rejection counts differed by zero between trials. The cumulative count stayed at six during the final serial batch, with no new rejections. Empty queues at both boundaries cannot rule out waiting during the batch. This test cannot establish safe production concurrency. [Key takeaway](#key-takeaway)

## Finding long-running tasks

```console
GET _tasks?detailed=true&group_by=none&actions=indices:data/read/search*,indices:data/read/esql*
GET _tasks?detailed=true&group_by=none&actions=indices:*write*
```

The [list tasks API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) is experimental. [Inspecting running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management) requires the cluster `monitor` privilege. The first request selects ordinary searches and ES|QL. Add separate filters for EQL, SQL and other families. Read `running_time_in_nanos` as elapsed nanoseconds since task start, distinct from CPU time. When available, match the `description` and caller-supplied `X-Opaque-Id` to the target and origin. Short tasks can finish between polls. Check [the impact of cancellation](../06-expensive-queries/) first.

## When cluster tasks pile up

[`GET _cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) shows cluster state updates. Inspect these separately from queued searches. For [backlogged tasks](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog), compare repeated `put-mapping` entries with new fields and `shard-started` entries with recovery progress. For index lifecycle management (ILM), compare the actual poll interval with the [ten-minute default](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/index-lifecycle-management-settings). Task names alone cannot establish cause.

## When only some nodes are slow: hot spotting

To investigate [hot spotting](https://www.elastic.co/docs/troubleshoot/elasticsearch/hotspotting), look for recurring spikes or sustained high CPU, heap or disk use within a tier. The guide gives 30 seconds as an example. Compare [allocation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation) with write queues and check for [concentrated writes](../../data/04-shards-and-bulk/). Before setting a [per-index shard cap per node](https://www.elastic.co/docs/reference/elasticsearch/index-settings/total-shards-per-node), calculate whether all copies would fit on the remaining nodes after a failure.

## Recording slow requests

| Question | Tool and scope |
| --- | --- |
| How long did each shard spend on query and fetch, or each document on indexing? | [Slow logs](https://www.elastic.co/docs/reference/elasticsearch/index-settings/slow-log) are generally available. Per-index thresholds default to `-1`, disabling logging. |
| How long did a query take inside Elasticsearch? | [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) entered preview in Stack 9.4 and is generally available from 9.6. It is unavailable on Serverless and requires version 4.2 or later on ECE. Records may be dropped under load. |
| Which threads were busy during a search? | The [search task watchdog](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) is generally available from 9.4 and off by default. Both data and coordinating node thresholds default to three seconds. The coordinator logs only when no shard child requests remain outstanding. |
| Which queries are still running? | [Kibana Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) is in preview from Stack 9.4. Viewing requires cluster monitor and read access to that feature. |

**What does `-1` mean for query logs?** The [documentation](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) gives 0 as the default for `elasticsearch.querylog.threshold`. The [first](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run1.jsonl) and [second](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run2.jsonl) 9.6.0 Basic nodes both reported `-1`. The [default declaration](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/QueryLogger.java) and [duration check](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/ActivityLogger.java) for this version show that once logging is enabled, neither zero nor a negative threshold filters by duration. Logging itself is off by default.

In a separate experiment we enabled query logging with a two-second threshold. Clearing the override restored `-1` in both runs. We checked settings only. Log delivery remains untested. Logs can contain query text and user details. Set access and retention limits first and restore the prior settings after the investigation.

For one search use the [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile) or [Kibana Search Profiler](https://www.elastic.co/docs/explore-analyze/query-filter/tools/search-profiler). The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes Query profiler in Basic. Profiling adds overhead and omits network time, queue time and response merging on the coordinator. Use it to isolate costly operations in a test environment.

## When the cluster is healthy but clients are slow

The [search body timeout](https://www.elastic.co/docs/solutions/search/the-search-api) starts with the query phase on each shard. It cannot guarantee an overall deadline. Check `timed_out` and failed shards on partial responses. Elasticsearch cancels the search when the HTTP connection closes. Before retrying, verify that the client closes the connection when it stops waiting and check whether the original task is still running.

If only reused idle connections fail, compare with fresh connections. Check the idle timeout on intermediate devices and whether probes reset it. The [Linux default](https://docs.kernel.org/networking/ip-sysctl.html) is 7,200 seconds to the first probe when TCP keepalive is enabled without an override. In [Elasticsearch HTTP settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings), `http.tcp.keep_idle` controls the initial delay and `http.tcp.keep_interval` the subsequent interval. On Linux and macOS each explicit value is capped at 300 seconds. If the device ignores probes, test retiring idle pooled connections before the deadline.

<span id="which-signals-changed-as-search-load-rose"></span>

## Signals under increasing search load

The [December 18, 2026 experiment](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) used a different setup from the ten-request batches above. The [original runner](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/load.py) placed one primary on n2 in a [three-node 9.6.0 cluster](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/cluster.py) sharing two vCPUs. It used one search thread and four queue slots, the same 30,000 synthetic documents and scripted aggregation, five warm-ups and no request cache. One and ten clients alternated for two six-second submission windows each. Each client waited 40 ms after a response before submitting again.

| Concurrent clients | Rejected / total | Successful request p95 | Data node CPU | GC time delta |
| --- | --- | --- | --- | --- |
| 1, run 1 | 0 / 82 | 33.50 ms | 32.37% | 16 ms |
| 10, run 1 | 347 / 661 | 113.04 ms | 102.02% | 0 ms |
| 1, run 2 | 0 / 83 | 32.92 ms | 33.04% | 13 ms |
| 10, run 2 | 360 / 687 | 103.54 ms | 102.82% | 9 ms |

From the [request records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/load.json), divide HTTP 429s by all attempts for the rejection rate. For successful p95, sort HTTP 200 round trips and take the one-based rank obtained by rounding 95% of the success count up. With ten clients the denominators were 314 and 327. Higher p95 means slower tail responses. With frequent rejections the successful requests alone cannot describe user experience.

CPU is the increase in n2 process CPU time divided by elapsed observation time, including the drain period. One core equals 100%. GC sums collection time deltas across collectors in the same window. At ten clients the queue reached four in both rounds and rejection rates were 52.50% and 52.40%. Successful p95 differed by 9.50 ms. Both runs recorded less GC time than their lighter counterparts. Try reducing concurrency and compare again. These results cannot establish capacity under default settings. [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Start with the node whose search queue grew during the slowdown.**

A low cluster average can hide one busy node. Compare its hot threads and running tasks from the same interval. If a request recurs, trace it to the caller.

</aside>

| Observation | Next check |
| --- | --- |
| Rejections rose but the queue is empty | Check error types and submission times |
| Only a few nodes are busy | Compare shard placement and workload by node |
| Server time is short but the user waited | Compare client timings, connection reuse and panel requests |
