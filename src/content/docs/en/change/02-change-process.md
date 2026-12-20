---
title: "Elastic Stack change checks and rollback criteria"
description: "Record a baseline and rollback criteria before rollout. For template changes, verify ingestion into the next backing index after rollover."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 02. Change procedure
  order: 2
---

A template update finishes with no indexing errors. The next index won’t be created until early morning. Can you close the change now? Schedule observation and the rollback decision around the first use of the new settings.

:::note[Scope]
- Elasticsearch and Kibana 9.5.x. The official documentation was rechecked in November 2026.
- The check commands are in [`labs/change/change-process.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/change-process.console).
- All check commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. For the restore, I backed up a lab data stream to the lab repository (`found-snapshots`) and restored it with the same request.

Both matrices list Maintenance Windows under Platinum and Enterprise. Agree on a contact procedure for deployments without that option. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Classify the change

If every change gets the same procedure, the procedure gets ignored. Split changes by risk.

| Class | Examples | Approval | Test environment first | Maintenance window |
| --- | --- | --- | --- | --- |
| Standard | Adding a dashboard panel, a new data view, adjusting an alert threshold, adding a field to a `@custom` pipeline | One PR reviewer | Recommended | Not needed |
| Normal | Template and mapping changes, ILM policy changes, integration upgrades, adding nodes, cluster settings changes, certificate replacement | PR review plus approval from the operations owner | Required | A time with little business impact |
| High risk | Major and minor upgrades, replacing many nodes, data migration, reindex | A change board or equivalent approval, including a rollback plan | Required, including a rehearsal | A pre-announced maintenance window |
| Emergency | Security patches, incident mitigations | Approved afterward | If possible | Immediately |

Emergency changes still get the same record as normal changes afterward. Forgetting to revert a cluster setting changed during an incident is common ([Operations 10](../../operations/10-incident-runbook/)).

## Test environment

If the test environment differs from production, testing means less. In priority order, match these:

1. Version. The same version as production, or the target version when testing an upgrade
2. Settings. The same templates, pipelines, ILM, `elasticsearch.yml` and `kibana.yml`
3. Integrations and their versions
4. Data shape. The same fields and types, similar document sizes
5. Scale. You can reduce the node count or data volume, but it is better to match the shard count and shards per node

The easiest way to match data shape is to restore some indices from a production snapshot into the test cluster. Do not restore the Kibana feature state when you do this. Kibana system indices sometimes cannot be used as is on a cluster with a different version, and production rules can end up sending alerts from the test environment.

```console
POST _snapshot/prod-repo/nightly-2026.11.27/_restore
{
  "indices": "logs-app-default",
  "include_global_state": false
}
```

With `include_global_state` set to `false`, feature states are not restored by default ([Restore a feature state](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot#restore-feature-state)). If you specify a data stream, its backing indices are restored with it. If the same name already exists, restore under a different name with `rename_pattern` and `rename_replacement`, which renames the backing indices too. If production data contains personal information, the test environment needs the same access controls.

## Change plan

For normal changes and above, attach a plan with the following items to the PR.

| Item | What to write |
| --- | --- |
| What | The target layer and objects, values before and after |
| Why | The business reason, the related request or incident |
| Impact | Affected data streams, dashboards, rules, ML jobs, transforms, applications |
| Pre-checks | Cluster state, the latest snapshot, free disk |
| Steps | Requests or commands to run, in order |
| Verification | Metrics to watch right after the change and during the observation period, with expected values |
| Rollback conditions | Which signals trigger a rollback, who decides, and by when |
| Rollback steps | Requests or commands that revert it. For changes that cannot be reverted, the alternative |
| Owners and contacts | Who runs it, who approves it, affected teams |

Impact is the item most often left out. Renaming one field breaks the dashboards, detection rules, ML job datafeeds, transforms and alert queries that use it. How to find them is in [impact analysis in 04](../04-data-definitions/#impact-analysis).

## Pre-checks

Before the change, check that the cluster is healthy. If you change an unhealthy cluster and something goes wrong, you cannot tell what caused it.

```console
# Overall status and causes
GET _health_report

# Shard moves and recoveries in progress
GET _cat/recovery?active_only=true&v
GET _cluster/health?filter_path=status,relocating_shards,initializing_shards,unassigned_shards

# Free disk
GET _cat/allocation?v&s=disk.percent:desc

# Whether the latest snapshot succeeded
GET _slm/policy?filter_path=*.last_success,*.last_failure
GET _cat/snapshots/prod-repo?v&s=end_epoch:desc&h=id,status,end_epoch,indices
```

The thresholds are the same as in [Operations 01. Daily checks](../../operations/01-daily-checks/). For normal changes and above, postpone if health is not green.

## Suppressing alerts

Planned changes set off a flood of alerts. Restarting a node sets off node-down alerts, and an upgrade sets off indexing delay alerts. If you turn rules off for this, someone forgets to turn them back on.

Use Kibana maintenance windows. They are tech preview on 9.0 and 9.1 and GA from 9.2. A maintenance window applies to every rule in the space where it was created, and turning on **Filter alerts** lets you narrow the target alerts with KQL. The option to pick rule categories was removed in 9.2. The filter does not apply to some rules whose alerts lack the needed fields, such as Stack Monitoring rules. They behave like this ([Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)):

![The maintenance window creation screen. You set the schedule and recurrence, and turning on Filter alerts narrows the target alerts with KQL. Rule category selection no longer exists from 9.2, and the screen says so.](../../../../assets/change/maintenance-window-create.jpg)

- Alerts are still created. Only notifications are suppressed, and the records remain.
- Alerts created during a maintenance window do not send notifications even when they recover later. Alerts still open after the window ends have to be checked directly on the Alerts screen.
- Alerts created before the window starts send notifications as usual.

Maintenance windows depend on your subscription and need Kibana privileges. Check the tier on the [subscriptions page](https://www.elastic.co/subscriptions).

## Execution

- Change one thing at a time. If a template change and an integration upgrade share a maintenance window, you cannot tell which caused a problem.
- Keep the requests you ran and their responses as they are. A script's execution log is better than Dev Tools history.
- For changes that take effect at rollover, such as templates or ILM, roll over yourself within the maintenance window and check the result. If you wait for the next automatic rollover, the problem shows up in the early morning.

```console
# Create a new backing index right after the change to check the result
POST logs-app-default/_rollover

# Settings and mapping of the new write index
GET logs-app-default/_mapping
GET _data_stream/logs-app-default?filter_path=data_streams.indices,data_streams.template,data_streams.ilm_policy
```

## Post-change checks

Right after the change, look at the following in addition to the pre-check items.

| What to check | How | Warning sign |
| --- | --- | --- |
| Indexing failures | Document count in the failure store | Rising since the change |
| Indexing volume | Document counts against the source ([Ingest 05](../../ingest/05-count-reconciliation/)) | Lower than before the change |
| Deprecations | Deprecation log, `GET _migration/deprecations` | New warnings |
| Kibana rules | Rule execution status | Errors, delayed runs |
| Kibana task manager | `GET kbn:/api/task_manager/_health` | `status` is not OK |
| Search latency | Response time of representative queries, search slow log | Higher than before the change |

```console
# Documents in the failure store. From 9.2, logs-*-* data streams have the failure store on by default
GET logs-*::failures/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "now-1h" } } },
  "aggs": { "by_stream": { "terms": { "field": "data_stream.dataset", "size": 20 } } }
}

# Deprecations that appeared after an upgrade or settings change
GET _migration/deprecations
```

When each request is useful:

| Request | When to use it |
| --- | --- |
| `GET _health_report` | When health is not green and you want the cause and the fix at once. `_cluster/health` only gives the color and shard counts. The health report gives the cause and affected indices per indicator, such as disk, shard availability, ILM, SLM and master stability |
| `GET _cluster/health?wait_for_status=green` | When a script needs to wait during a rolling restart or node replacement before moving to the next step |
| `GET _migration/deprecations` | After a minor upgrade or settings change, to see whether new settings or indices will block the next major. On 8.19, use it to find the critical items that block an upgrade to 9.x |
| `GET kbn:/api/task_manager/_health` | When rules run late or alerts arrive minutes late. Shows the task backlog, throughput and status per Kibana instance |
| `GET <data stream>::failures/_search` | To see whether part of the indexing fails after a change. The collector may report success while documents went to the failure store |

The failure store went GA in 9.1, and from 9.2 new data streams matching `logs-*-*` have the failure store turned on through the built-in `logs` template ([Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)). On data streams without the failure store, failed documents end as errors on the collector side, so also watch collector logs and output error metrics ([Ingest 03](../../ingest/03-no-gap-ingest/)).

## Observation period and rollback decisions

Restoring the template still left us with a 400 on the same document. In [both 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/416d56e5286b02e3967a332feec99033248845e5/labs/editorial-103/readiness), we wrote `pending` to `amount`, then changed the template from `keyword` to `long`. Writes succeeded until rollover. Restoring the template left the write index on `long`. Only a second rollover created a `keyword` field and returned 201 on the next write. Before declaring recovery, retest the rejected input against the current write index.

Some changes show problems late even if everything looks fine right after.

| Change | When problems show up | Example observation period |
| --- | --- | --- |
| Templates, mappings | The next rollover | At least one rollover |
| ILM policies | The next phase transition | One transition of the shortest phase |
| Ingest pipelines | When documents of a particular shape arrive | One business cycle (a day if it is daily) |
| Upgrades | Rare jobs such as weekly batches and month-end aggregation | 1 to 2 weeks |
| Integration upgrades | The first data sent by the new Agent version | One day after the Agent rollout finishes |

Further observation can consume the time reserved for recovery. Before starting, have the change owner record a stop condition and the latest time to start rollback. For example, use the following checks.

- Roll back if documents from the changed data stream keep piling up in the failure store for 10 minutes
- Roll back if the p95 of representative queries stays at twice the pre-change value or more for 30 minutes
- The operations owner decides, not the person who ran the change

For changes that cannot be reverted (upgrades, deletions, replacing the original through reindex), decide on alternatives in advance instead of a rollback. See [comparing rollback alternatives in 08](../08-major-upgrade/#comparing-rollback-alternatives).

## Checking for performance regressions

Upgrades, mapping changes and index mode changes (LogsDB, TSDS) can change performance. Before checking in production, compare under the same load in the test environment.

I run the same track before and after the change with [Rally](https://esrally.readthedocs.io/) and compare with `esrally compare`. A custom track modeled on production data means more than the public tracks. Look at indexing throughput, the latency distribution of representative queries, merge and refresh time, and disk usage. Repeat the measurement at least twice and look at the variance too. Judging a regression from a single run mistakes noise for a regression.

## Change freezes

Stop changes during periods when an outage would hurt the business most. Large sales events, financial closing and audit periods are typical. During a freeze, allow only emergency changes, and do not make high-risk changes in the two weeks before a freeze. That keeps the observation period after an upgrade from overlapping with the freeze.

## Records

When the change is done, add the results to the plan: actual time taken, what differed from the plan, problems found, and what to change next time. For work done once every few years, such as upgrades, this record is the only material the next owner will have.

## Decision guide

The current index kept its numeric mapping after the template changed. As soon as the pipeline emitted text, indexing failed before rollover. The same input succeeded after rollover. Monitoring had to start with the pipeline change. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not expand the rollout on the strength of an error-free template update.**

Writes may still use the old settings. Send the same test document before and after rollover. Verify that the intended [index template](https://www.elastic.co/docs/manage-data/data-store/templates) took effect. Proceed only after the new index accepts the write and its ingestion error rate is within the normal range.

</aside>

| Decision | Guide |
| --- | --- |
| Change classes | Standard, normal, high risk and emergency. Normal and above go through a staging environment first |
| Staging environment | Match production in this order: version, settings, integrations, data shape. Restore a few indices from a production snapshot, without the Kibana feature state |
| Change plan | For normal changes and above, attach a plan to the PR with the impact scope, rollback conditions and who decides |
| Go condition | Postpone normal changes and above unless the cluster is GREEN |
| Alert suppression | Use a maintenance window (GA in 9.2) instead of disabling rules |
| Execution | One change at a time. For changes that apply at rollover, roll over yourself during the work window |
| Post-checks and observation | Failure store, ingest volume, deprecations, rule and task manager status. Observe for at least one rollover or business cycle, depending on the change |
| Rollback | Only on the conditions written in the plan, decided by the operations owner rather than the person running the change. Plan alternatives for irreversible changes |
| Change freeze | Emergency changes only in high-impact periods. No high-risk changes in the two weeks before |

## References

- [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)
- [Failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store)
- [Restore a snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot)
- [Rally](https://esrally.readthedocs.io/)
