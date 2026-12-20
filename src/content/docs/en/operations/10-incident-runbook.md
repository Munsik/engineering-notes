---
title: "The first 30 minutes of an Elasticsearch incident"
description: "Establish service impact and capture transient evidence such as hot threads and running tasks before restarting. Choose mitigation based on the symptoms."
translatedFrom: 66a3f654ff3fd984d37697a1f905481420c44561
sidebar:
  label: 10. First 30 minutes
  order: 10
---

Search requests are backing up and someone proposes a restart. Which evidence would disappear? If the impact leaves no time to wait, assign one responder to recovery and another to capture what is still available.

:::note[Scope and assumptions]
- This guide covers self-managed Elasticsearch 9.x on Linux. On December 20, 2026, I checked the official documentation and the [12 console requests](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-first-30min.console). The [two isolated 9.6.0 Basic trials](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) each started a fresh node. Security was off, so these trials did not test account recovery or Hosted privileges.
- The times illustrate an order of work. Start urgent mitigation immediately. Elastic describes the [task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) as beta.
:::

[Key takeaway](#key-takeaway)

## Timeline

```mermaid
flowchart TD
    A["Confirm impact and start time"] --> B{"Is mitigation urgent?"}
    B -->|Yes| C["Split recovery and evidence collection"]
    B -->|No| D["Save request and node state before acting"]
    C --> E["Repeat the search and check for missing records"]
    D --> E
```

## Confirm impact in minutes 0 to 5

The incident lead assigns recovery and logging duties. Tell the service owner what is affected and when to expect the next update. If you are on your own, record the time and response of a failed request. Start mitigation first if waiting would make the impact worse.

| Question | Evidence to record |
| --- | --- |
| Is search or ingestion affected? | An actual search response, [last arrival by source](../../ingest/06-flow-dashboard/) and collector backlog |
| Are only some users affected? | Errors by user, target indices and differences between Kibana and the application |
| When did it start? | First failure, first alert, most recent deployment and configuration change |

Check [health indicators](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) and [node uptime](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes). The `verbose=false` option skips the more expensive root cause analysis. Use one time zone and record observations separately from actions.

```console
GET _health_report?verbose=false
GET _cat/health?v
GET _cat/nodes?v&h=name,node.role,master,heap.percent,cpu,disk.used_percent,uptime&s=name
```

## Capture state before restarting in minutes 5 to 10

Save the target indices, request parameters, time, HTTP status, `timed_out`, `_shards` and response body in a restricted location. Use the original response if replay would add load. As time permits, select the requests you need below.

```console
GET _health_report
GET _nodes/hot_threads?threads=10
GET _tasks?detailed=true&human=true&group_by=parents
GET _cat/thread_pool?v&h=node_name,name,active,queue,rejected
GET _cluster/pending_tasks
GET _cluster/allocation/explain
GET _nodes/stats/jvm,breaker,indexing_pressure?human
GET _cluster/settings?flat_settings=true
```

- Distinguish [running tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) from [pending cluster state updates](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks). [Hot threads](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads) sample a short interval. [A thread alone cannot identify the responsible request](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage).
- Each [collection trial](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) ran the same 12 GETs, including a second settings check. With green health, 11 returned 200 in each run. Only the [allocation explanation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) without a target returned 400 because there were no unassigned shards. Once a replica was unassigned, all 12 returned 200 in both runs. See [how to read the results](../09-offline-diagnostics/#reading-order).
- If a node is unresponsive, save its service logs, GC logs and OS records. Note any gaps in the period before the restart.

### Why only one document appeared after health returned to green

The [earlier two runs](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) used `size: 0` to count matches. In [two new runs](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence/hits), I kept `auditread-*`, `match_all` and `track_total_hits: true` and changed `size` to 2 to see the actual IDs. I wrote ID 1 to the first index and prevented allocation of the primary of a second, empty index.

| Stage | Partial results allowed | HTTP response and document IDs |
| --- | --- | --- |
| Second primary unassigned | Yes | 200, one failed shard, ID 1 |
| Same state | No | 503, search failed |
| Allocation constraint removed, health green | No | 200, zero failed shards, ID 1 |
| ID 2 written to the second index for the first time | No | 200, zero failed shards, IDs 1 and 2 |

Both runs agreed on HTTP status, reported shard failures and IDs. ID 2 had never been written when health returned to green. No document was lost in this test. Check the [partial results setting](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) and compare returned IDs with the business records at the source. In production, search scope and page size can also leave an ID off the page. Confirm the gap before replaying writes.

[Return to the key takeaway](#key-takeaway)

## Narrow down the cause in minutes 10 to 20

| Symptom | Article to read first |
| --- | --- |
| Health red or yellow | [02. Red and yellow](../02-red-yellow/) |
| A node restarted or returned 429 `circuit_breaking_exception` | [03. Node failures](../03-node-failure-triage/) |
| Writes fail with `index.blocks.read_only_allow_delete` | [04. Disk full](../04-disk-full/#clearing-read-only) |
| Slow search or indexing, 429 `es_rejected_execution_exception` | [05. Slow cluster](../05-slow-cluster/) |
| Slow for specific users or dashboards | [06. Heavy queries](../06-expensive-queries/) |
| Repeated node departures, master changes, `master_not_discovered_exception` | [07. Unstable cluster](../07-unstable-cluster/) |
| The cluster is fine but ingest has stopped | The [Ingest series](../../ingest/), especially [03 Gap-free ingest](../../ingest/03-no-gap-ingest/) and [05 Count reconciliation](../../ingest/05-count-reconciliation/) |

If nodes keep leaving, match departures and returns in the [elected master’s logs](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster). Revisit other symptoms once the master and cluster membership are stable. Check the error type on a 429. Both [circuit breakers](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors) and [rejected executions](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) can produce it.

## Reduce the impact in minutes 20 to 30

Choose an action that matches the symptom. Record the prior setting, the owner and the conditions for restoring it.

| Situation | First action | Follow-up |
| --- | --- | --- |
| A specific search is using substantial resources | Check the owner, task ID and `cancellable` flag. [Cancellation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel) requires the cluster `manage` privilege. | `cancelled: true` means Elasticsearch processed the request. Check whether the task finished and whether requests are piling up again. |
| Indexing is falling behind | Check how long the [collector](../../ingest/03-no-gap-ingest/) can retain queued data before throttling input. | Check the oldest queued event and replay count before restoring the rate. |
| Disk pressure blocks writes | [Free up capacity](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) and check the write block. | Restoring the replica count cannot recover a [deleted index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete). Review retention and recovery requirements separately before deletion. |
| A node needs a restart | Check which shard copies will remain available and whether the cluster can elect a master. Follow the [restart procedure](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures). | Check that the node rejoined, allocation recovered and the service responds before proceeding to another node. |

Avoid raising circuit breaker limits as a first response. Leave files in the [data directory](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) alone. [Promoting a stale primary or allocating an empty primary](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-reroute) can cause data loss even if a good copy returns later. Review [other recovery options](../02-red-yellow/#when-no-copy-is-left) first.

## When nobody can log in

A 401 from the [authentication API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-authenticate) means authentication failed. The status alone cannot establish a `.security` outage. Check the endpoint, credentials, node logs and access through other accounts.

On self-managed deployments, [Basic](https://www.elastic.co/subscriptions) includes file-based authentication. If administrators have lost access and need recovery, have the authorized operator follow the approved [file realm recovery procedure](https://www.elastic.co/docs/troubleshoot/elasticsearch/file-based-recovery). Compare the actual realm configuration with the [defaults](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/file-based) first. If the account exists on just one node, connect directly to that node with certificate verification enabled. Remove temporary privileges and accounts after recovery.

## What to attach to a support request

Summarize impact, start time, version, node layout, recent changes, actions and results in one time zone. Attach only those [diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) and logs [approved for export](../09-offline-diagnostics/). Identify any gaps in coverage.

## Post-incident review template

| Item | What to record |
| --- | --- |
| Impact and recovery criteria | Affected requests and duration, when normal responses and expected business records were confirmed |
| Timeline | First sign, detection, action, service recovery and restoration of temporary settings |
| Cause and open questions | Evidence for the cause, alternative explanations and missing records |
| Prevention | Changes to [daily checks](../01-daily-checks/) or alerts, owner and deadline |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before restarting, save the failed request’s time and response, running tasks and hot threads.**

If recovery cannot wait, mitigate first and note any missing evidence. Repeat the same search afterward when safe. In the test, only ID 1 appeared even after health turned green. Check failed shards and reconcile IDs with the source before declaring recovery.

</aside>

Repeat the original [cluster settings request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) and compare the responses for temporary changes left in place. If replay is risky, verify the result of a new, equivalent request arriving at the service.

```console
GET _cluster/settings?flat_settings=true
```
