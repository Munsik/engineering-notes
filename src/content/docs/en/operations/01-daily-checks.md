---
title: "Daily Elasticsearch cluster health checks and alert thresholds"
description: "Start with impacts in the health report. Compare current heap, GC, disk usage and shard count with their recent trends to spot changes early."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 01. Daily checks
  order: 1
---

Heap usage is high during the morning check. Does the baseline rise after garbage collection, and do client requests queue at the same time? The answers determine what to investigate.

:::note[Scope]
- Elasticsearch 9.x. The official documentation was rechecked in November 2026.
- The commands are in [`labs/operations/daily-checks.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/daily-checks.console).
- All commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 and returned 200.
:::

[Key takeaway](#key-takeaway)

## One view: the health report

What if health returns to green but the hit count stays flat? In [both runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), we held back the primary of an empty index and then lifted the constraint. A search across two indices with partial results allowed returned one hit both times. The failed shard count changed. Only a new write brought the count to two. Check `_shards.failed` for search coverage and look up the business key from the source to confirm delivery.

`GET _health_report` splits cluster state by indicator and returns green, yellow or red together with the cause, the impact and how to fix it. `_cluster/health` only tells you about shard allocation. The health report also covers disk, shard capacity, master stability, ILM, SLM and repositories ([Health report API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)).

```console
GET _health_report?verbose=false
GET _health_report/disk
GET _health_report/shards_capacity
```

Put one indicator name in the path at a time. Joining several with commas, as in `disk,shards_capacity`, returns 404 (checked on 9.5.5 locally).

- `verbose=false` returns only the status, quickly, without root cause analysis. Use it in monitoring scripts that call it often.
- Query only the indicators that are not green in detail, and read the fix in `diagnosis`.

## Metrics and thresholds

This table includes only metrics with a number in the official documentation.

| Metric | Threshold | Source |
| --- | --- | --- |
| JVM heap usage | If it stays above 85%, act to reduce memory pressure | [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) |
| Parent circuit breaker | With real memory accounting, requests are rejected (429) at 95% of heap | [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) |
| Young GC | Completes in under 50ms, about once every 10 seconds | High JVM memory pressure |
| Old GC | Completes in under 1 second, no more than once every 10 minutes | Same page |
| Disk | 85% low, 90% high, 95% flood-stage. On large disks, the free-space caps (200GB, 150GB, 100GB) apply first ([04](../04-disk-full/#on-large-disks-free-space-is-the-threshold)) | [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) |
| Shard size | 10GB to 50GB, under 200 million documents | [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards) |
| Shards per node | `cluster.max_shards_per_node` defaults to 1,000 (3,000 for frozen) | [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings) |
| Master heap | Fewer than 3,000 indices per 1GB of heap | Size your shards |

For metrics without an official number, these are my thresholds.

| Metric | Threshold |
| --- | --- |
| Thread pool rejections (`write`, `search`) | Find the cause if not 0. Alert if the trend is rising |
| Pending cluster tasks | If they keep piling up, suspect an overloaded master |
| Node count | Alert immediately if it differs from the expected count |
| Node uptime | Alert on unintended restarts (uptime suddenly drops to 0) |
| Snapshots | The last successful snapshot is older than twice the policy interval |

## Checklists

### Daily

```console
GET _health_report?verbose=false
GET _cat/nodes?v&h=name,node.role,heap.percent,ram.percent,cpu,load_1m,disk.used_percent,uptime&s=name
GET _cat/thread_pool/write,search?v&h=node_name,name,active,queue,rejected&s=node_name
GET _cat/allocation?v&s=disk.percent:desc
```

- Check the node count, heap, disk and rejections.
- If a node has a short `uptime`, find out why it restarted ([03](../03-node-failure-triage/)).

### Weekly

```console
GET _cluster/stats?filter_path=indices.count,indices.shards.total,indices.mappings.total_field_count,nodes.count
GET _cat/shards?v&h=index,shard,prirep,store,docs&s=store:desc&bytes=gb
GET _slm/stats
GET */_ilm/explain?only_errors=true
```

- Check how close the total shard count is to the per-node limit, and whether any shard is larger than 50GB.
- Find indices with ILM errors. When ILM stops, rollover stops, shards grow and disks fill.
- Check the number of snapshot failures.

### Monthly

- Use the disk growth trend to work out when you will reach 85%.
- Check known issues and security announcements for the version you run ([Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)). For example, 9.5.0 to 9.5.2 have a known issue that affects disk and recovery, and the recommendation is to move to 9.5.3 or later ([04](../04-disk-full/#when-disk-grows-for-no-clear-reason)).
- Check certificate and license expiry dates. When a TLS certificate expires, connections between nodes and from clients drop all at once. `GET _ssl/certificates` returns the expiry time (`expiry`) of every certificate a node has loaded ([SSL certificate API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)), and `GET _license` returns the license expiry time. Schedule the replacement one or two months ahead.
- Practice a restore. Having snapshots does not help much during an outage if you have never restored one.

## Monitoring tools

| Tool | What it does |
| --- | --- |
| AutoOps | Analyzes cluster metrics and shows problems and recommended actions. On ECH and Serverless it is turned on automatically in supported regions. ECH supports the Seoul regions too (AWS ap-northeast-2, GCP asia-northeast3) ([AutoOps regions](https://www.elastic.co/docs/deploy-manage/monitor/autoops/ec-autoops-regions)). Self-managed, ECE and ECK connect through Cloud Connect, free on every self-managed license ([AutoOps for self-managed clusters](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected)). The metrics storage regions for that setup do not include Seoul; the nearest are Tokyo and Singapore ([metrics storage locations](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-metrics-storage-locations)). Metrics are stored outside Korea, so check first whether that needs a data export review |
| Stack Monitoring | Collects metrics in a separate monitoring cluster and shows them in Kibana. Comes with built-in alert rules |
| Health report plus your own scripts | Minimum health checks in environments with no outside connection |

Collect a production cluster's metrics somewhere other than that cluster. If the production cluster goes down, you cannot see the monitoring data stored in it either. The official Stack Monitoring documentation also presents separate production and monitoring clusters as the typical setup ([Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring)).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before paging on a heap spike, check recovery after GC and the effect on users.**

Compare heap after several recent GC cycles with the impact listed in the health report. Prioritize nodes where heap stays high and service latency rises.

</aside>

| Situation | Recommendation |
| --- | --- |
| Outside connection available | Turn on AutoOps and route its alerts to the operations channel |
| Air-gapped | A separate monitoring cluster plus health report scripts, and the manual checks in 09 |
| Too many alerts | Start with node count, health red, disk 90%, heap above 85% for a sustained period, and rising rejections |

## References

- [Health report API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report)
- [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)
- [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)
- [Watermark errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors)
- [Size your shards](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/size-shards)
- [Miscellaneous cluster settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/miscellaneous-cluster-settings)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
- [SSL certificate API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)
- [AutoOps for self-managed clusters](https://www.elastic.co/docs/deploy-manage/monitor/autoops/cc-autoops-as-cloud-connected)
- [Stack Monitoring](https://www.elastic.co/docs/deploy-manage/monitor/stack-monitoring)
