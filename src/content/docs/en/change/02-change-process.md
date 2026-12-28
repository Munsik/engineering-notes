---
title: "Elastic Stack change checks and rollback criteria"
description: "A template change leaves existing mappings in place. Decide who will check the first order and error rate on the next write index, and when recovery must begin."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 02. Change procedure
  order: 2
tags: [changes, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

You changed the index template for an order data stream. Ingestion looks fine, but the next write index is due overnight. Can you extend the change to other services now? Decide what to check during the change window and who will make the overnight decision.

:::note[Scope and prerequisites]
We checked the archived results against the documentation on December 28, 2026. The [restore and rollover trials](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate) used self-managed Elasticsearch 9.6.0 Basic. Notification guidance follows the Kibana 9.6 documentation. The [execution summary](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/README.md) lists HTTP 200 for all 13 [earlier requests](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/change-process.console) on Elastic Cloud Hosted 9.5.5. The earlier trial deleted the existing stream before restoring it. Here we restored under a new name. The earlier response bodies are unavailable, so that record cannot establish recovery.
:::

[Key takeaway](#key-takeaway)

## Classify the change

Changes to the same field may affect different inputs at different times. The following is an example team policy. Identify the [affected objects and their authoritative copies](../01-change-map/), then classify the work by impact and recovery effort.

| Class | Example | Agree before starting |
| --- | --- | --- |
| Routine | Edit a panel label | Ask a peer to compare the old view and locate the original. |
| Normal | Change an order field mapping | Replay existing inputs in a test environment. Assign the rollout decision to the operations lead. |
| High risk | Upgrade or bulk migration | Rehearse recovery separately and approve a cutoff and fallback. |
| Emergency | Mitigate an incident | Have the on-call engineer log the scope and who will undo temporary measures. Review afterward. |

Record the old and new values, affected collectors, queries and rules, baseline metrics, stop conditions, operator, decision owner and latest recovery start time. Move the work if observation would overlap a freeze such as financial close.

If rollover is due overnight, give the on-call engineer the baseline, test input and recovery procedure. Hold the rollout unless someone on that shift has authority to decide whether to proceed or recover.

## Test environment and recovery

Match the version, templates, ingest pipelines and representative inputs. Start with synthetic data. If you need a real snapshot, restore only approved data in a restricted environment. A [snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) can capture each shard at a different point between its start and end. Account separately for orders arriving during that interval.

Prepare a data stream template matching the **destination name** before [restoring a stream](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot). Check for `data_stream` and review [priority](https://www.elastic.co/docs/manage-data/data-store/templates) if patterns overlap. [Simulate the template](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-simulate-index-template) to inspect the effective mapping. This example assumes a registered [lab repository](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/shared-file-system-repository), a snapshot named `before` and an unused destination name.

```console
POST _index_template/_simulate_index/trial-events

POST _snapshot/lab/before/_restore?wait_for_completion=true
{
  "indices": "source-events",
  "include_global_state": false,
  "rename_pattern": "source-(.+)",
  "rename_replacement": "trial-$1"
}
```

With `include_global_state: false`, the [restore API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-restore) omits feature states by default. Setting `wait_for_completion=true` waits for primary shard recovery attempts to finish. The request can return even if some attempts failed, so check `snapshot.shards.failed`. On a secured cluster, restore requires the cluster `manage` privilege.

### When restored documents are visible but rollover fails

In the [isolated test](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate), we deliberately restored a stream without a matching destination template. Each run started on a fresh node with one primary shard and no replicas. We took a snapshot of `source-events` with one synthetic order, restored it as `trial-events` and sent the same `POST trial-events/_rollover` request before and after adding the destination template.

| Checkpoint | Response | Write generation / orders found |
| --- | --- | --- |
| Restored | Restore 200, no failed shards | 1 / 1 |
| No matching template | Rollover 400 | 1 / 1 |
| Template added | Rollover 200, write with a new ID 201 | 2 / 2 |

[Run one](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run2.jsonl) each recorded 21 request and response pairs. All three health checks in each run returned `green`. Yet the first rollover failed in both runs because no index template matched. After we added the template, both rollover responses showed `rolled_over: true`.

We wrote the same payload under a new ID. The first order remained in generation 1 and the second landed in generation 2. Both generations mapped `amount` as `keyword` in both runs. Generation numbers and hit counts matched across runs at each checkpoint. This test kept the field type fixed. It did not measure duplicates on retry or recovery time.

## Pre-checks

A `green` [health response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) means all shards in scope are assigned. Check separately whether the next index can be created. For a normal change, investigate degraded health or extensive shard relocation using the [health report](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report) and available disk space. Check the [snapshot state](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get) for `SUCCESS` and confirm that it contains the intended data.

```console
GET _cluster/health/trial-events?wait_for_status=green&timeout=20s
GET _health_report
GET _snapshot/lab/before
```

The 20 seconds in this example bound the wait. If `timed_out` is true, inspect the current status and cause before allowing automation to proceed.

## Suppressing alerts

[Kibana maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) are generally available from Stack 9.2. In Kibana 9.6 Classic Alerting, alerts continue to fire while notifications are suppressed. The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) subscription matrices list Platinum and Enterprise. Managing windows requires `All` access to Maintenance Windows in the relevant space. If unavailable, tell the on-call team which alerts to expect and how to escalate.

For example, a window that repeats daily in the Seoul time zone with the end set to `Never` can silence notifications again the next day. Turn off repetition for a one-time job. By default, the window covers all rules in the space. From 9.2, new windows cannot select rule categories, and editing an older window removes its saved category restriction. Even if you enable `Filter alerts` and enter a KQL expression, [filters do not affect some rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows), including Stack Monitoring.

An alert that starts during the window sends no recovery notification even if it recovers afterward. An alert that started earlier and recovers during or after the window follows normal notification behavior. Check [alerts and rule execution](../../detection/03-silencing/) directly when the work ends.

## Execution and rollback decisions

A [template update](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) leaves existing mappings intact. Before forcing [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover) during a change window, check capacity and authorization to create a new index. An unconditional request changes the write target. The example below is for the lab. If you wait for automatic rollover, hold further rollout until you can verify it.

```console
POST trial-events/_rollover
GET _data_stream/trial-events
GET trial-events/_mapping
```

The last entry in the [data stream’s](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-stream) `indices` array identifies the current write index. Find that name in the [mapping response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping), check the intended field type and compare it with `_index` in the test write response. [Index lifecycle management (ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle) caches the phase definition on entry and updates that copy only when safe. A policy edit need not take effect at the next rollover.

Another rollover can occur while you check. If `_index` differs from the expected name, pause the rollout and compare the write generation at the time of the request with the actual destination.

### When writes still fail after reverting the template

An [earlier 9.6.0 test](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) used an alias, separate from the data stream restore. Each write used the same document ID and set `amount` to `pending`. In both runs, updating the existing document returned 200 just after the template changed from `keyword` to `long`. The same write returned 400 after rollover and still returned 400 after reverting the template. A second rollover applied `keyword` and the write returned 201 on the new index.

In each run, the final count showed one document in the first index and one in the third. When reconciling replayed orders, include older generations even if the document ID stayed the same.

In a [separate pipeline test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103), the pipeline began writing `pending` into the existing `long` field `code`. Both runs returned 400 **before** rollover. After rollover to `keyword`, the same input returned 201. Watch the next event after changing a transformation. After changing a template, follow through to the first write on the new generation.

[Key takeaway](#key-takeaway)

## Post-change checks

The [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) is generally available from Stack 9.1. From 9.2 it is enabled by default for new `logs-*-*` streams using the built-in `logs` template. Check custom streams individually. An item with `failure_store: used` went to the failure store even if its status is 201. Check client errors for authorization failures, version conflicts and backpressure rejections.

The following are example rollout criteria. The trials above did not measure production error rates or performance. Set the observation interval and acceptable range before the change. After rollover, track attempts directed to the new write index separately.

| Check | Decision and action |
| --- | --- |
| Ingestion error rate | Divide attempts rejected or sent to the failure store by all write attempts in the interval. Count each attempt once and retries separately. Defer the decision if there were no attempts or if any outcome is unknown. |
| Orders delivered | Even at low error rates, reconcile order IDs for the same interval at [source and destination](../../ingest/05-count-reconciliation/). Separate duplicates after replay from missing orders. |
| Performance regression | Repeat the same queries at the same concurrency at least twice before and after the change. Record throughput and tail latency per run. Pause expansion and investigate deviations beyond normal variation. |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not expand the rollout just because a template change produced no errors.** Writes to the old index leave the new mapping untested.

Send the same input before and after rollover in a test environment. The on-call engineer should compare the new write index mapping with the [index template](https://www.elastic.co/docs/manage-data/data-store/templates). Expansion requires the first order to land there and the ingestion error rate to stay within its normal range. Keep the rollout on hold if there were no attempts or responses are missing. Investigate any rejection immediately. If rejections persist, stop the rollout and start recovery by the agreed deadline.

</aside>

For example, if recovery must finish by 02:00 and recovery plus verification takes 40 minutes, start by 01:20 even before allowing for a safety margin. The on-call engineer should review the stop conditions before that deadline. Keep expansion on hold if rollover is still pending. If the failing input is still rejected, stop the rollout and start the approved recovery procedure. Reconcile failed orders separately after service returns. Give the next engineer the new write index, observation interval, counts of failures and attempts, decision times and outstanding items. Link to the access-controlled request and response records.
