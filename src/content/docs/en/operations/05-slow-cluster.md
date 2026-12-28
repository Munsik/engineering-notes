---
title: "Troubleshooting slow searches and indexing in Elasticsearch"
description: "Find the node whose queue grew during a search or indexing slowdown. Compare rejection counts and running tasks, then distinguish server time from the user’s wait."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Slow cluster
  order: 5
tags: [performance, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

A dashboard slows down, yet average cluster CPU is low and the search queue is empty when you check. How can you tell whether requests waited or a single node rejected work during the slowdown?

:::note[Scope and prerequisites]
On December 28, 2026, we compared archived results with the documentation for self-managed Elasticsearch 9.x. On December 20 we ran [eight inspection requests](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/slow-cluster.console) in an [isolated 9.6.0 Basic lab](https://github.com/Munsik/engineering-notes/tree/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst) before warm-up and load testing. Security was disabled, so the results do not establish production account privileges. Feature status is listed below.
:::

[Key takeaway](#key-takeaway)

## Start with the scope

Open [Inspect](https://www.elastic.co/docs/explore-analyze/dashboards/using) on the slow panel. Record the target indices, time range and request. If the same search is slow on its own, investigate [search and indexing load](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance). If it runs quickly but the page lags, check [Kibana traffic and response processing](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-traffic-scaling-considerations) too. Search [`took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) measures time from receipt at the coordinating node until the response is ready to send. It includes search pool queue time but excludes response serialization and delivery to the client. Subtracting `took` from the round trip does not isolate network latency.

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

The [node list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) shows logical processors available to the JVM in `available_processors`. The [CPU guide](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage) marks this column for 9.3 and later. Omit it on earlier releases. On 9.0, also remove `write_coordination` from the second request. The `cpu` column reports recent system CPU usage. Elastic recommends investigating sustained CPU above 95%. Investigate below that level too if queuing and user latency rise together.

## When CPU is high

Use [`GET _nodes/hot_threads?threads=5`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads) to sample the stacks of busy threads. The default interval is 500 ms. In the [stack traces](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage), look for `org.elasticsearch.search` for search work, `GlobalOrdinalsBuilder.build` for global ordinals and `org.elasticsearch.ingest.Pipeline` for ingest processing. A recurring stack alone cannot prove that one task has stalled. Record task IDs and elapsed time. Follow up with [heap checks](../01-daily-checks/) if garbage collection (GC) took unusually long.

## Thread pools and rejections

For each [thread pool](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool), `active` and `queue` show running and waiting tasks at collection time. The [counters](https://www.elastic.co/docs/troubleshoot/elasticsearch/task-queue-backlog) `rejected` and `completed` accumulate since node startup. Subtract the starting reading from the ending reading for the same node and pool. Split intervals at restarts. Check the error type for [HTTP 429](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) even when rejections rise. A memory circuit breaker can also return 429.

Calculate [default pool sizes](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings) from the allocated processor count `P` in [node info](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info). Both [earlier 9.6.0 nodes on a trial license](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts) reported `P=2` and the same values in the last column.

| Pool | Default threads and queue capacity | Observed threads / slots |
| --- | --- | --- |
| `search` | ⌊3P/2⌋ + 1 threads. In 9.x the queue has 1,000 slots per thread. | 4 / 4,000 |
| `write` | P threads. 10,000 slots through 9.1, then the larger of 10,000 and 750P. | 2 / 10,000 |
| `write_coordination` | P threads and 10,000 slots for bulk coordination from 9.1. In 9.0, `write` handled it. | 2 / 10,000 |

For sustained queues, look for long-running work. For recurring spikes, stagger submissions and see whether both successful request latency and the rejection rate fall. Test the same workload before increasing queue capacity.

<span id="rejections-with-an-empty-queue"></span>

### Rejections between two empty queue samples

In a separate test on December 20, each run used a fresh 9.6.0 Basic node limited to one search thread and four queue slots. We indexed 30,000 synthetic documents on one primary shard and warmed up five times with the same sum aggregation and the request cache off. We sent ten requests serially, ten in parallel and ten serially again. The queue was empty at every check just before and after a batch.

| Batch | HTTP 429s / attempts | Cumulative search pool rejections (start → end) |
| --- | --- | --- |
| Initial serial | 0/10 | 0 → 0 |
| Parallel | 6/10 | 0 → 6 |
| Final serial | 0/10 | 6 → 6 |

[Run one](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/raw/run2.jsonl) gave the same results. The table shows the counts for a single run. We counted just the 30 searches in the three batches. The other 24 records cover setup, inspection, warm-up, counter samples and profiling.

In each parallel batch five requests were rejected in the `query` phase and one in `fetch`. The search pool rejection counter rose by six in that interval. It stayed at six during the final serial batch, so there were zero new rejections.

The 429 responses preserved the state at rejection. All six failures in each run reported `search_phase_execution_exception` in `error.type` and `es_rejected_execution_exception` in `error.caused_by.type`. The nested reason showed one busy search thread and all four queue slots occupied. In each run, the `fetch` failure had an empty `error.root_cause` array, so checking that array alone would miss the reason.

The `completed` counter also rose from 32 to 41 during each parallel batch. The pool completed nine tasks, yet only four HTTP requests succeeded. One search can involve several tasks. Even after `query` finishes, rejection during `fetch` can fail the request. Count successes from the responses.

Two empty queue samples cannot rule out waiting between them. They cannot tell us how long a particular request waited.

The table covers only searches of synthetic documents. We have no observations of customer traffic, so the number of rejections in production is unknown. Do not use these counts to set a production concurrency limit.

[Key takeaway](#key-takeaway)

## Finding long-running tasks

```console
GET _tasks?detailed=true&group_by=none&actions=indices:data/read/search*,indices:data/read/esql*
GET _tasks?detailed=true&group_by=none&actions=indices:*write*
```

The [list tasks API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) is experimental. [Inspecting running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management) requires the cluster `monitor` privilege. The first request selects ordinary searches and ES|QL. Add separate filters for EQL, SQL and other families. Read `running_time_in_nanos` as elapsed nanoseconds since task start, distinct from CPU time. When available, match the `description` and caller-supplied `X-Opaque-Id` to the target and origin. The list can include child tasks, so its length does not give the number of user requests. Short tasks can finish between polls. Check [the impact of cancellation](../06-expensive-queries/) first.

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

**What does `-1` mean for query logs?** At the time of review, the [documentation](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) gave 0 as the default for `elasticsearch.querylog.threshold`. The [first](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run1.jsonl) and [second](https://github.com/Munsik/engineering-notes/blob/b61a7d50afcbacfea20f8c6bff770f8f6ca28870/labs/operations/search-burst/settings/run2.jsonl) 9.6.0 Basic settings runs both reported `-1`. The [default declaration](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/QueryLogger.java) and [duration check](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/common/logging/activity/ActivityLogger.java) for this version show that once query logging is enabled, neither zero nor a negative threshold filters by duration. Logging itself is off by default.

The settings test used two nodes separate from the load test, with 19 requests on each. In both runs we enabled query logging with a two-second threshold. Clearing the overrides turned logging off again and restored `-1`. For a shard slow log, `-1` disables logging at that level.

These checks established that settings changed. We did not test delivery or measure missing log records. Logs can contain query text and user details. Set access and retention limits first and restore the prior settings after the investigation.

For one search use the [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile) or [Kibana Search Profiler](https://www.elastic.co/docs/explore-analyze/query-filter/tools/search-profiler). The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes Query profiler in Basic. Profiling adds overhead and omits network time, queue time and response merging on the coordinator. Use it to isolate costly operations in a test environment.

## When the cluster is healthy but clients are slow

The [search body timeout](https://www.elastic.co/docs/solutions/search/the-search-api) starts with the query phase on each shard. It cannot guarantee an overall deadline. Check `timed_out` and failed shards on partial responses. Elasticsearch cancels the search when the HTTP connection closes. Before retrying, verify that the client closes the connection when it stops waiting and check whether the original task is still running.

If only reused idle connections fail, compare with fresh connections. Check the idle timeout on intermediate devices and whether probes reset it. The [Linux default](https://docs.kernel.org/networking/ip-sysctl.html) is 7,200 seconds to the first probe when TCP keepalive is enabled without an override. In [Elasticsearch HTTP settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/networking-settings), `http.tcp.keep_idle` controls the initial delay and `http.tcp.keep_interval` the subsequent interval. On Linux and macOS each explicit value is capped at 300 seconds. If the device ignores probes, test retiring idle pooled connections before the deadline.

<span id="which-signals-changed-as-search-load-rose"></span>

## Signals under increasing search load

The [December 18, 2026 test](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) used a different setup from the ten-request batches above. The [original runner](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/load.py) placed one primary on n2 in a [three-node 9.6.0 cluster](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/cluster.py) sharing two vCPUs. We used one search thread, four queue slots and the same 30,000 synthetic documents and scripted aggregation. We disabled the request cache and ran five warm-ups.

On the same cluster we used one, ten, one and ten clients in sequence. Each submission window lasted six seconds. Each client waited 40 ms after a response before sending its next request. The clients sent 1,513 requests across the four windows.

| Clients and round | HTTP 429s / attempts | Successes / round-trip p95 |
| --- | --- | --- |
| 1, round 1 | 0 / 82 | 82 / 33.50 ms |
| 10, round 1 | 347 / 661 | 314 / 113.04 ms |
| 1, round 2 | 0 / 83 | 83 / 32.92 ms |
| 10, round 2 | 360 / 687 | 327 / 103.54 ms |

Dividing 429 responses by all attempts in the [request records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/load.json) gives 52.50% and 52.40% for the ten-client windows. In both windows the increase in search pool rejections matched the number of 429s. These earlier records lack error bodies, so we cannot identify the reason or phase for each rejection.

For p95 we sorted HTTP 200 round trips from shortest to longest and rounded 95% of the success count up to a one-based rank. With ten clients we used rank 299 of 314 and rank 311 of 327. The two p95 values differed by 9.50 ms. With one client the difference was 0.58 ms. With more than half the attempts rejected, successful requests alone cannot describe the user experience.

| Clients and round | n2 process CPU | Increase in cumulative GC time |
| --- | --- | --- |
| 1, round 1 | 32.37% | 16 ms |
| 10, round 1 | 102.02% | 0 ms |
| 1, round 2 | 33.04% | 13 ms |
| 10, round 2 | 102.82% | 9 ms |

CPU is the increase in n2 process CPU time divided by elapsed observation time, including the wait for outstanding requests to finish. One core equals 100%. GC sums the increases in collection time across collectors in the same interval. In each ten-client window we observed a full four-slot queue during the run and less GC time than in the corresponding one-client window.

In this situation, try fewer concurrent requests under a comparable workload. Check for lower rejection rates and faster successful responses while maintaining the throughput you need. Four fixed-order windows on one cluster cannot predict capacity under default settings or the size of any improvement.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If only one node’s queue grew during the slowdown, start with that node.**

An empty queue now cannot rule out a backlog earlier. Compare the increase in rejections on the same node and pool with the nested reason in each 429 response. Split the interval at any restart. If the queue filled, check tasks and hot threads from that time.

If server time was short but the dashboard still lagged, start with Inspect on the slow panel. Compare server time for that request with the client round trip and individual panel timings before deciding whether to change queue capacity.

</aside>

| Observation | Next check |
| --- | --- |
| Rejections rose but the queue is empty | Check error types and submission times |
| Only a few nodes are busy | Compare shard placement and workload by node |
| Server time is short but the user waited | Compare client timings, connection reuse and panel requests |
