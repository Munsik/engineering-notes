---
title: "The first 30 minutes of an Elasticsearch incident"
description: "Establish service impact and capture transient evidence such as hot threads and running tasks before restarting. Choose mitigation based on the symptoms."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 10. First 30 minutes
  order: 10
---

Search requests are backing up and someone proposes a restart. Which evidence would disappear? If the impact leaves no time to wait, assign one responder to recovery and another to capture what is still available.

:::note[Scope]
- Elasticsearch 9.x, self-managed. The official documentation was rechecked in November 2026.
- The commands for preserving information are in [`labs/operations/incident-first-30min.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/incident-first-30min.console) and [`offline-collect.sh`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/offline-collect.sh).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. `_cluster/allocation/explain` returns 400 when there are no unassigned shards.
:::

[Key takeaway](#key-takeaway)

## Timeline

```mermaid
flowchart LR
    A["Minutes 0 to 5<br/>confirm impact<br/>start the log"] --> B["Minutes 5 to 10<br/>preserve information<br/>before restarting"]
    B --> C["Minutes 10 to 20<br/>branch by symptom<br/>scope of the cause"]
    C --> D["Minutes 20 to 30<br/>mitigate<br/>reduce the impact"]
    D --> E["After that<br/>confirm recovery<br/>support request, review"]
```

## Minutes 0 to 5: confirm impact

First check what is not working. Impact comes before cause, because the impact decides whom to tell and what to bring back first.

| Question | How to check |
| --- | --- |
| Does search work? | Main dashboards, the application's search requests |
| Does indexing work? | Last received time per source ([Ingest 06](../../ingest/06-flow-dashboard/)), collector queues |
| Can people get into Kibana? | Login, status of `.kibana` and `.security` |
| What is the scope? | The whole cluster, specific indices, specific users |
| Since when? | Alert time, when the monitoring graphs changed |
| What changed recently? | Deployments, settings changes, upgrades, infrastructure work |

```console
GET _health_report?verbose=false
GET _cat/health?v
GET _cat/nodes?v&h=name,node.role,master,heap.percent,cpu,disk.used_percent,uptime&s=name
```

Start keeping a log at this point. Write one line each for the time (pick UTC or local time and stick to it), what you saw and what you did. This log is the first thing you need for the post-incident review and the support request.

## Minutes 5 to 10: save information before restarting

For search incidents, capture the target indices, time, partial-results setting and `_shards` together. In [two isolated 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) the same search returned 200 with partial results allowed and 503 with `allow_partial_search_results=false`. If replay would add too much load, save the original response first. After recovery, repeat under the original conditions and check both shard failures and the expected documents.

Before restarting a node or changing settings, save the following. This information can only be collected while the cluster is responding.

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

- If there is time, run the [collection script from 09](../09-offline-diagnostics/#if-you-cannot-send-them-out-collect-the-same-information-yourself) or support diagnostic once. If the symptom continues, run it again 5 minutes later.
- Copy the logs and GC logs of the problem node. If nodes are unstable, copy the elected master's log too.
- If a node is stuck with high heap, decide whether to take a heap dump before restarting. It costs disk and time, but it tells you the cause for certain ([03](../03-node-failure-triage/#narrowing-down-heap-pressure)).
- If the node has already died, save its log, `dmesg -T` and `journalctl -u elasticsearch` first.

## Minutes 10 to 20: branch by symptom

| Symptom | Article to read first |
| --- | --- |
| Health red or yellow | [02. Red and yellow](../02-red-yellow/) |
| A node restarted, 429 `circuit_breaking_exception` | [03. Node failures](../03-node-failure-triage/) |
| Writes fail with `read-only-allow-delete` | [04. Disk full](../04-disk-full/#clearing-read-only) |
| Slow search or indexing, 429 `es_rejected_execution_exception` | [05. Slow cluster](../05-slow-cluster/) |
| Slow because of particular users or dashboards | [06. Heavy queries](../06-expensive-queries/) |
| node-left keeps happening, master changes, 503 `master_not_discovered_exception` | [07. Unstable cluster](../07-unstable-cluster/) |
| The cluster is fine but ingest has stopped | The [Ingest series](../../ingest/), especially [03 Gap-free ingest](../../ingest/03-no-gap-ingest/) and [05 Count reconciliation](../../ingest/05-count-reconciliation/) |

With several symptoms at once, start with node membership. While nodes keep leaving and rejoining, red health, slowness and disk problems all follow from it, so the official documentation also recommends solving other problems only after the master and node membership are stable ([Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)).

## Minutes 20 to 30: mitigate

Take steps to reduce the impact even before you have found the full cause. Start with the ones that are easiest to undo.

| Order | Action | How to undo it |
| --- | --- | --- |
| 1 | Cancel heavy queries ([06](../06-expensive-queries/#finding-and-canceling-running-queries)) | Nothing to undo |
| 2 | Slow down indexing on the collector side. Collector queues and Kafka hold the data ([Ingest 03](../../ingest/03-no-gap-ingest/)) | Restore the collector settings |
| 3 | Free up space (delete old indices, reduce replicas temporarily) ([04](../04-disk-full/)) | Restore replicas |
| 4 | Move shards off the problem node (`cluster.routing.allocation.exclude._name`) | Clear the exclude |
| 5 | After saving information, restart only the problem node | None |
| 6 | Change settings temporarily (raise watermarks and so on) | Back to the original values. Log what you changed |

What not to do:

- Do not restart every node at once. All information about the cause is lost, and without the full cluster restart procedure, recovery takes a long time ([rolling restart in 08](../08-recoverability/#rolling-restart)).
- Do not raise circuit breaker limits. Instead of a 429, the node dies with an OOM ([03](../03-node-failure-triage/#circuit-breaker-429)).
- Do not rush to `allocate_empty_primary` or `allocate_stale_primary`. These commands throw data away. Do not use them while there is still a chance of recovering the node ([02](../02-red-yellow/#when-no-copy-is-left)).
- Do not delete or move files in the data directory. Free up disk through the API.
- Do not move on without logging the settings you changed. A cluster that stays yellow because `cluster.routing.allocation.enable` was not set back after a rolling restart is a common case.

## When nobody can log in

If the `.security` index is unavailable, native users cannot log in and APIs return 401. In that case, create a file realm user, which is stored in a local file on the node, and send requests to that node directly. The file realm is first in the realm chain by default, and changes to the file are picked up without a restart ([File-based access recovery](https://www.elastic.co/docs/troubleshoot/elasticsearch/file-based-recovery)).

```bash
# Run on the node you will send requests to. It does not apply to other nodes
bin/elasticsearch-users useradd recovery-admin -p '<temporary password>' -r superuser
curl -k -u recovery-admin https://<that node>:9200/_cluster/health
```

- The file realm applies only to that node. Send requests to the address of the node where you created the user, not the load balancer address.
- If `.security` itself has to be restored, you need a role with permission to work on system indices (`allow_restricted_indices: true`). Delete that role and user when the work is done (same page).

## What to attach to a support request

| Item | Contents |
| --- | --- |
| Symptom and impact | What does not work, the scope, when it started |
| Version and layout | Elasticsearch version, node count and roles, deployment type |
| Recent changes | Deployments, settings changes and infrastructure work in the 24 hours before the outage |
| Diagnostics | Support diagnostic output. If it is hard to send out, the methods in [09](../09-offline-diagnostics/) |
| Logs | Logs of the problem node and the elected master, GC logs (before and after the outage) |
| Actions so far | The log entries, in time order |

The official documentation also says that creating a diagnostic before opening a support request shortens the time to an answer ([Capture diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)). Use the same time reference (UTC recommended) in the diagnostics, the logs and your own log.

## Post-incident review template

Within a week of the incident ending, write it up with the template below. Write about what made it possible, not whose fault it was.

| Item | What to write |
| --- | --- |
| Summary | Three sentences on what happened, from when to when, and how much impact it had |
| Timeline | Times of the first signs, the alert, when it was noticed, actions and recovery |
| Direct cause | The technical cause, such as a node OOM, a disk at 95% or a heavy query |
| Root cause | What allowed that state. No retention policy, too many shards, no protection settings |
| What went well, what did not | Whether alerts arrived in time, whether information was saved, whether the runbook was right |
| Preventing a repeat | Tasks with an owner and a due date. Things to add to the [checklists in 01](../01-daily-checks/) or the alert thresholds |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before restarting, save the failed request’s time and response, running tasks and hot threads.**

A restart can erase this evidence. If mitigation cannot wait, note what you missed and repeat the request afterward.

</aside>

| Situation | Recommendation |
| --- | --- |
| An alert came in | Confirm impact first and start the log |
| You want to restart | Spend 5 minutes saving hot threads, tasks and logs first |
| Several symptoms | Node membership and master stability first |
| Cause unknown | Mitigations that are easy to undo first. Commands that throw away data come last |
| Nobody can log in | A file realm user, directly on a node |
| It is over | Confirm changed settings were restored, and write the review within a week |

## References

- [Troubleshoot an unstable cluster](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster)
- [File-based access recovery](https://www.elastic.co/docs/troubleshoot/elasticsearch/file-based-recovery)
- [Capture diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)
