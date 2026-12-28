---
title: "Daily Elasticsearch cluster health checks and alert thresholds"
description: "For a 429, compare the error with breaker trips and rejections on the same node. Track heap after GC, check user impact and review disk and shard capacity."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Daily checks
  order: 1
tags: [incidents, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

Suppose a search returns HTTP 429 during your morning checks. JVM heap usage is high, yet the search thread pool reports zero rejections. Are users seeing failures too? If so, start incident response immediately. Which records will help you identify the cause?

:::note[Scope and prerequisites]
We checked the archived results against the self-managed Elasticsearch 9.x documentation on December 28, 2026. The [health report API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) is generally available and requires the cluster `monitor` privilege. All [12 requests in the checklist file](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/daily-checks.console) returned 200 in both runs of the [9.6.0 Basic lab](https://github.com/Munsik/engineering-notes/tree/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check). Security was disabled on the isolated nodes. Verify your account’s permissions for each request. The cluster `monitor` privilege alone does not cover the entire checklist.
:::

[Key takeaway](#key-takeaway)

## Reading the health report

The [cluster health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) color reflects shard allocation. The [health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) breaks down status and symptoms by indicator, including disk space and capacity for new shards. Use `verbose=false` for polling to skip expensive root cause analysis. Request details for affected indicators and read `impacts` and `diagnosis` when present. Neither a missing diagnosis nor an `unknown` status proves the system is healthy.

```console
GET _health_report?verbose=false
GET _health_report/disk
GET _health_report/shards_capacity
```

In both runs the first request returned a disk symptom alongside its status. Each individual lookup above returned 200. A separate request with `disk,shards_capacity` in the path returned 404 both times on the tested 9.6.0 nodes.

When health returns to green, repeat the search. In [two earlier 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), we prevented primary allocation on an empty index and searched it alongside another index. With [partial results](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) allowed, the count stayed at one as `_shards.failed` fell from one to zero after allocation. Only a second write brought the count to two. A search can reach more shards without finding more documents. Reconcile document IDs with the source to check for missing records.

## Heap usage and memory pressure

In [node stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats), distinguish the instantaneous percentage of total heap in use from occupancy of the old pool, where longer-lived objects accumulate. To investigate [JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure), calculate `old.used_in_bytes ÷ old.max_in_bytes × 100` per node. Skip the calculation if the maximum is missing or nonpositive. Use garbage collection (GC) logs to see whether the baseline immediately after collection rises over successive cycles.

```console
GET _nodes/stats/jvm?filter_path=nodes.*.name,nodes.*.jvm.mem.heap_used_percent,nodes.*.jvm.mem.pools.old,nodes.*.jvm.gc.collectors
```

The [node stats from both runs](https://github.com/Munsik/engineering-notes/tree/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check) came from a broader request than the example above. It included JVM, breaker and thread pool statistics. One sample per fresh node showed total heap usage of 54% and 50% respectively. The old pool used 45,339,544 and 65,219,392 bytes out of 805,306,368 bytes, or 5.63% and 8.10%.

The second node used 4 percentage points less of its total heap but 2.47 points more of its old pool. We took both samples before the aggregations below. Neither node had recorded an old GC at that point. They show neither a trend after GC on a single node nor memory use at the instant of the 429.

| Metric | Official guidance and scope |
| --- | --- |
| [JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) | Act to reduce pressure if it consistently exceeds 85%. Compare a spike with readings after GC. |
| [GC duration and frequency](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) | Aim for young GC under 50 ms roughly once per 10 seconds and old GC under one second at most once per 10 minutes. Check individual durations in the logs. |
| [Parent breaker](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) | The limit defaults to 95% of heap with real memory accounting on (the default) and 70% with it off. Current usage alone cannot identify a rejected request. |

### A 429 with zero search pool rejections

The [request breaker](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) limits estimated memory for work such as aggregations. The [search pool’s `rejected` counter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) counts tasks refused by that executor. For a 429, start with the type and reason in the [error body](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors). For a breaker error, identify the breaker and compare its estimate with its limit.

Each run started with a fresh node, one primary shard, no replicas and four synthetic documents, two each for A and B. We ran the same aggregation by team three times with the request cache and partial results disabled. We set the request breaker limit to 60%, matching the default, then to one byte, then cleared the override. The one-byte limit was strictly for this isolated test.

| Request breaker limit | Aggregation response | Cumulative trips / search pool rejections |
| --- | --- | --- |
| 60% | 200, two each for A and B | 0 / 0 |
| One byte | 429, aggregation failed | 1 / 0 |
| Override cleared | 200, two each for A and B | 1 / 0 |

[Run one](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/a2da21094b0cb4f5aaeb6ee903213b47c854cd11/labs/operations/breaker-check/raw/run2.jsonl) each recorded 31 request and response pairs. The numbers for A and B are bucket counts. We requested no document hits (`size: 0`). Both counters started at zero. The table shows the readings after each aggregation, identical in both runs.

In both runs the 429 response listed `circuit_breaking_exception` in `root_cause`. The reason began with `[request]`. The request breaker estimated 6,144 bytes against a one-byte limit. After we cleared the override, the trip count stayed at one, so there were zero new trips. Search pool rejections stayed at zero throughout.

These results give no reason to enlarge the search queue. If the error points to a search pool rejection and that counter rose in the same interval, investigate queue depth and throughput as well. This test cannot establish heap exhaustion or user latency in production.

[Key takeaway](#key-takeaway)

## Checklists

The intervals below are examples. If users are seeing failed requests, start the [incident procedure](../10-incident-runbook/) immediately.

### Daily

```console
GET _cat/nodes?format=json&h=name,node.role,heap.percent,cpu,uptime&s=name
GET _cat/thread_pool/search,write?v&format=json&h=node_name,name,active,queue,rejected,completed&s=node_name
GET _cat/allocation?format=json&h=node,shards,disk.percent,disk.avail&bytes=b
GET _nodes/stats/jvm,breaker,thread_pool?filter_path=nodes.*.name,nodes.*.jvm.uptime_in_millis,nodes.*.jvm.mem.heap_used_percent,nodes.*.jvm.mem.pools.old,nodes.*.jvm.gc.collectors,nodes.*.breakers.*.tripped,nodes.*.thread_pool.*.rejected
```

- Compare the [node list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) with planned membership. Check whether queues and latency rose alongside CPU. If uptime fell, investigate [restarts](../03-node-failure-triage/) first.
- To investigate [rejections](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests), compare counter increases for rejected and completed tasks on the same node and pool. Split intervals at restarts. The CAT example above covers only `search` and `write`. For bulk coordination, check [`write` through 9.0 and `write_coordination` from 9.1 onward](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/thread-pool-settings). Use [node stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats) for automation. Include `completed` in the filter if you also need completion counts.
- Check both usage and free bytes [per node](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-allocation). The [default watermarks](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) restrict allocation at 85% (low), trigger attempts to move shards away at 90% (high) and block writes to indices with shards on the affected node at 95% (flood stage). A new index’s primary is exempt from the low watermark.
- On ordinary nodes the [caps on required free space](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) default to 200GB, 150GB and 100GB respectively. They apply only to percentages or ratios. Setting a watermark explicitly removes the corresponding default cap. Dedicated frozen nodes default to a 20GB flood-stage cap. Verify the effective settings before [responding to disk pressure](../04-disk-full/).

### Weekly

```console
GET _cluster/stats?filter_path=indices.count,indices.shards.total,nodes.count
GET _cat/shards?format=json&h=index,shard,prirep,store,docs&s=store:desc&bytes=b
GET _slm/stats
GET */_ilm/explain?only_errors=true
```

The filter above hides failures to collect statistics from individual nodes. Check which nodes responded. One node can have several roles, so adding the role counts can double-count it. Count unassigned shard copies separately when assessing capacity.

| Check | Decision |
| --- | --- |
| [Cluster stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-stats) and [individual shards](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards) | [Sizing guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) suggests 10–50GB and fewer than 200 million documents per shard. Fewer than 3,000 indices per GB of heap on each master-eligible node is also a planning guideline. Test search and recovery times on representative data. |
| [Shard creation limits](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) | The default limit is 1,000 times the number of non-frozen data nodes for ordinary shards and 3,000 times the number of frozen data nodes for frozen shards. Without data nodes the ordinary limit does not apply. Without frozen data nodes the frozen limit does not apply. Count unassigned copies of open indices too. These limits do not cap placement on an individual node. |
| [Index lifecycle management (ILM)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ilm-explain-lifecycle) | This request lists only managed indices in error. If the result is empty, check that the intended indices have policies. |
| [Snapshot lifecycle management (SLM)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-slm-get-stats) | Separate snapshot failures by policy from retention failures. Check whether the last recoverable data meets your [loss budget](../08-recoverability/). |

### Monthly

- Estimate when disk growth will reach the next watermark. Review [known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues) for the installed version. Compare restored documents with the source during a restore drill.
- The [certificate inventory](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates) can include unused entries from a store. Compare expiry dates with the certificates in use. Open fresh connections between nodes and from clients [after rotation](https://www.elastic.co/docs/deploy-manage/security/updating-certificates). Established connections can mask errors.
- Check [license status](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get) and the expiry date if present. Retry an unexpected 404 shortly after startup. The master may still be generating a new cluster state.

## Monitoring tools

AutoOps is enabled automatically in [supported Hosted and Serverless regions](https://www.elastic.co/docs/deploy-manage/monitor/autoops/ec-autoops-regions). Hosted availability in Seoul on AWS and GCP is separate from [Cloud Connect metrics storage](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-metrics-storage-locations). On the review date, both providers supported Seoul for Hosted. The AWS storage list for Cloud Connect included Tokyo and Singapore but omitted Seoul.

[AutoOps for self-managed clusters, ECE and ECK](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected) is free across self-managed license types. Before enabling [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect), review which metrics leave your network, where they go and any infrastructure or transfer costs. If outbound transfers are restricted, consider collecting metrics in a separate cluster using [Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring). The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes single-stack monitoring in Basic and lists multi-stack monitoring under Platinum and Enterprise.

The [production monitoring guide](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring/es-self-monitoring-prod) also refers to Gold or higher. Self-managed Gold and Platinum are closed to new customers. For an existing contract, check the term and coverage.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A single high heap reading isn’t enough to page the on-call engineer.**

Check first whether user requests are failing. If they are, start incident response immediately without waiting for the next GC. If users are unaffected, compare heap usage just after several recent GC cycles with the health report. Prioritize nodes where heap stays high and service latency increases.

For an HTTP 429, read the error type and reason. Check the increases in breaker trips and thread pool rejections on that node over the same interval.

</aside>

| Observation | What to do next |
| --- | --- |
| A brief peak followed by recovery | Save the baseline and compare the next cycle |
| More 429s with no search pool rejections | If the error names a breaker, check its limit and the increase in trips over the same interval |
| Users still see missing records after health turns green | Repeat the query and reconcile IDs with the source |
