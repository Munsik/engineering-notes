---
title: "The first 30 minutes of an Elasticsearch incident"
description: "Assess service impact and split recovery and evidence collection. If mitigation cannot wait, act first. Then check the same search for failed shards and reconcile IDs with the source."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 10. First 30 minutes
  order: 10
tags: [incidents, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

Search requests are backing up and someone proposes a restart. Which evidence would disappear? If the impact leaves no time to wait, assign one responder to recovery and another to capture what is still available.

:::note[Scope and assumptions]
- This guide covers self-managed Elasticsearch 9.x on Linux. The documentation review was on December 28, 2026. The [12 console requests](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-first-30min.console) and search results come from the [December 20 tests on 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence). Each run used a fresh isolated node with security disabled. We did not test account recovery or Hosted permissions.
- The times illustrate an order of work. Start urgent mitigation immediately. The [task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) is experimental. The response format may change.
:::

[Key takeaway](#key-takeaway)

## Timeline

```mermaid
flowchart TD
    A["Confirm impact and start time"] --> B{"Is mitigation urgent?"}
    B -->|Yes| C["Mitigate now and note gaps in evidence"]
    B -->|No| D["Save request and node state before acting"]
    C --> E["Check a safe or equivalent search and compare IDs"]
    D --> E
```

## Confirm impact in minutes 0 to 5

The incident lead assigns recovery and evidence collection to separate responders. Tell the service owner what is affected and when to expect the next update. If you are on your own, save the time and response of a failed request when possible. If waiting would worsen the impact, mitigate first and record which evidence and time intervals you missed.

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

Once a node restarts, a fresh sample cannot reconstruct the tasks and threads that were running before it stopped. Save the target indices, request parameters, time, HTTP status, `timed_out`, `_shards` and response body in a restricted location. Use the original response if replay would add load. As time permits, select the requests you need below.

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

- [Running tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) and [pending cluster state updates](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) answer different questions. A task can appear in both, so avoid adding the counts together. [Hot threads](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads) sample a short interval. [A thread alone cannot identify the responsible request](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-cpu-usage).
- The [collection test](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) used the same 12 GET requests in each state, counting the initial and repeat settings checks separately. With green health, 11 returned 200 in each run. Only the [allocation explanation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) without a target returned 400 because there was no unassigned shard. With one replica unassigned, all 12 returned 200 in both runs. Follow the [reading order](../09-offline-diagnostics/#reading-order) to interpret the responses.
- If a node is unresponsive, save its service logs, GC logs and OS records. Note any gaps in the period before the restart.

### Why only one document appeared after health returned to green

The [two earlier runs](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) used `size: 0` to count matches. In the [two separate search runs on December 20](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence/hits), we kept `auditread-*`, `match_all` and `track_total_hits: true` and changed `size` to 2 to inspect the returned IDs. Each run recorded 43 request and response pairs. Ten were searches across these indices. Each of five states was checked with partial results both allowed and disabled. We wrote ID 1 to the first index and prevented primary allocation on a second, empty index.

| Stage | Partial results allowed | Search response and document IDs |
| --- | --- | --- |
| Second primary unassigned | Yes | 200, one failed shard, ID 1 |
| Same state | No | 503, search failed |
| Allocation constraint removed, health green | No | 200, zero failed shards, ID 1 |
| After the first write of ID 2 to the second index | No | 200, zero failed shards, IDs 1 and 2 |

Both runs agreed on search statuses, returned IDs and failed shard counts in the 200 responses. Both primaries were active when health returned to green, but ID 2 had yet to be written. Its first write returned 201. The final 200 in the table came from the subsequent search. This test measured neither document loss nor recovery time.

In an incident, check the [partial results setting](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) and reconcile returned IDs with the source records for the same interval. Index selection and page size can also leave an ID off the page. Establish why it is absent before replaying any write.

[Key takeaway](#key-takeaway)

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

If nodes keep leaving, match departures and returns in the [elected master’s logs](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster). Revisit other symptoms once the master and cluster membership are stable. Check the type and reason on a 429. Both [circuit breakers](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors) and [rejected executions](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) can produce it.

## Reduce the impact in minutes 20 to 30

Choose an action that matches the symptom. Record the owner, prior setting, next impact check and conditions for reversing the change. If the impact persists or errors rise elsewhere, revisit the cause and scope before repeating the action.

| Situation | First action | Follow-up |
| --- | --- | --- |
| A specific search uses substantial resources | Check the owner and impact of interruption. Confirm the target task ID and `cancellable: true` before requesting [cancellation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel). | `cancelled: true` means the request was received. Verify that the task ended and check whether requests are piling up again. |
| Indexing is falling behind | Check how long the [collector](../../ingest/03-no-gap-ingest/) can retain queued data before throttling input. | Check the oldest queued event and replay count before restoring the rate. |
| Disk pressure blocks writes | [Free up capacity](https://www.elastic.co/docs/troubleshoot/elasticsearch/fix-watermark-errors) and check the write block. | Restoring the replica count cannot recover a [deleted index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete). Review retention and recovery requirements separately before deletion. |
| A node needs a restart | Check which shard copies will remain available and whether the cluster can elect a master. Follow the [restart procedure](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures). | Check that the node rejoined, allocation recovered and the service responds before proceeding to another node. |

Before canceling a search, verify the dedicated role on your version. The [query task guide](https://www.elastic.co/docs/reference/query-languages/query-task-management) and [cluster privilege list](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) describe `cancel_task`, while the cancellation API reference lists `manage`. Avoid expanding production privileges solely on the basis of that discrepancy.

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

**If recovery cannot wait, limit the damage first and record what you missed.** Decide separately whether a restart is necessary. If you can collect evidence without delaying recovery, save the failed request’s timestamp and response first, then capture running tasks and hot threads.

After mitigation, repeat the same search only if it is safe. If repeating it could cause harm, check the response to a new request with the same conditions.

Even after health turns green, check the number of failed shards. Compare the returned IDs with records in the source system for the same interval. If they differ, hold off on writing the records again until you understand why.

</aside>

Repeat the original [cluster settings request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) to check for temporary changes left in place. Record when normal responses resumed and when you confirmed the expected business data separately.

```console
GET _cluster/settings?flat_settings=true
```
