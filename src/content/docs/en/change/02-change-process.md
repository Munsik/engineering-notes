---
title: "Elastic Stack change checks and rollback criteria"
description: "Record a baseline and rollback criteria before rollout. For template changes, verify ingestion into the next backing index after rollover."
translatedFrom: 883ce85cda84525edf6cd86ab21891cd5f5b8cce
sidebar:
  label: 02. Change procedure
  order: 2
---

You changed the index template for an order data stream. Ingestion looks fine, but the next write index is due overnight. Can you extend the change to other services now? Decide what to check during the change window and who will make the overnight decision.

:::note[Scope and prerequisites]
Checked December 21, 2026. The [restore and rollover trials](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate) used self-managed Elasticsearch 9.6.0 Basic. Notification guidance follows the documentation for Kibana 9.6. The [execution summary](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/README.md) lists HTTP 200 for all 13 [earlier requests](https://github.com/Munsik/engineering-notes/blob/384c9adde09f1915e6b228dba9b16e8fcd607f91/labs/change/change-process.console) on Elastic Cloud Hosted 9.5.5. The response bodies are unavailable, so that record cannot establish recovery.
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

In the [isolated test](https://github.com/Munsik/engineering-notes/tree/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate) we deliberately omitted the destination template to reproduce the failure. We took a snapshot of a stream with one primary, no replica and one synthetic order. After restoring it under a new name, we sent the same `POST trial-events/_rollover` request before and after adding the matching template.

| Observation | Request result | Write generation | Orders found |
| --- | --- | ---: | ---: |
| Just restored | Restore 200, zero failed shards | 1 | 1 |
| No matching template | Rollover 400 | 1 | 1 |
| Template added, then a write with a new ID | Rollover 200, write 201 | 2 | 2 |

In [run one](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/078bb55e71a75a417b28eb4641aa7a134bdb3b22/labs/change/restore-gate/raw/run2.jsonl), the stream was `green` at all three checkpoints. The first rollover failed in both runs because no template matched. After adding the template, both runs placed the second order in the new write index. Generation numbers and hit counts were identical across runs at each checkpoint. We did not compare recovery times.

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

![Example maintenance window set to repeat daily in the Seoul time zone with the end set to Never and alert filtering enabled.](../../../../assets/change/maintenance-window-create.jpg)

The screenshot repeats daily with no end date. Turn off repetition for a one-time job. The default scope covers all rules in the space. Starting in 9.2, new windows cannot select rule categories, and editing an older window removes its saved category restriction. Even with a KQL expression in `Filter alerts`, [filters do not affect some rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows), including Stack Monitoring.

An alert that starts during the window sends no recovery notification even if it recovers afterward. An alert that started earlier and recovers during or after the window follows normal notification behavior. Check [alerts and rule execution](../../detection/03-silencing/) directly when the work ends.

## Execution and rollback decisions

A [template update](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) leaves existing mappings intact. Before forcing [rollover](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-rollover) during a change window, check capacity and authorization to create a new index. An unconditional request changes the write target. The example below is for the lab. If you wait for automatic rollover, hold further rollout until you can verify it.

```console
POST trial-events/_rollover
GET _data_stream/trial-events
GET trial-events/_mapping
```

The last entry in the [data stream’s](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-data-stream) `indices` array identifies the current write index. Find that name in the [mapping response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping), check the intended field type and compare it with `_index` in the test write response. [Index lifecycle management (ILM)](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/index-lifecycle) caches the phase definition on entry and updates that copy only when safe. A policy edit need not take effect at the next rollover.

### When writes still fail after reverting the template

An [earlier 9.6.0 alias experiment](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness) was separate from the data stream restore. Both runs wrote `pending` to `amount`. Immediately after the template changed from `keyword` to `long`, updating an existing document returned 200. After rollover the same input returned 400. Reverting only the template still returned 400. A second rollover applied `keyword` and the write created a document in the new index with status 201.

In a [separate pipeline test](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103), the pipeline started writing `pending` into an existing `long` field. Both runs returned 400 **before** rollover. After rollover to `keyword` the same input returned 201. Watch transformations as soon as they change and verify the first write to the new generation after a template edit.

## Post-change checks

The [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) is generally available from Stack 9.1. From 9.2 it is enabled by default for new `logs-*-*` streams using the built-in `logs` template. Check custom streams individually. An item with `failure_store: used` went to the failure store even if its status is 201. Check client errors for authorization failures, version conflicts and backpressure rejections.

| Check | Decision and action |
| --- | --- |
| Ingestion error rate | Divide rejected or redirected attempts by all write attempts in the same interval. Count each attempt once and retries separately. Defer judgment if there were no attempts. |
| Orders delivered | Even at low error rates, reconcile order IDs for the same interval at [source and destination](../../ingest/05-count-reconciliation/). Separate duplicates after replay from missing orders. |
| Performance regression | Repeat the same queries at the same concurrency at least twice before and after the change. Record throughput and tail latency per run. Pause expansion and investigate deviations beyond normal variation. |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not expand the rollout on the strength of an error-free template update.**

Writes may still use the old settings. Send the same test document before and after rollover. Verify that the intended [index template](https://www.elastic.co/docs/manage-data/data-store/templates) took effect. Proceed only after the new index accepts the write and its ingestion error rate is within the normal range.

</aside>

For example, if recovery must finish by 02:00 and recovery plus verification takes 40 minutes, start by 01:20 even before allowing for a safety margin. If the failing input is still rejected, stop the rollout and use the approved recovery path. Reconcile earlier failed orders separately and hand over the requests, responses, decision times and outstanding items.
