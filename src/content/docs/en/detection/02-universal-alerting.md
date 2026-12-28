---
title: "Checking notification gaps during Kibana Universal Alerting migration"
description: "Compare when Classic and Universal Alerting rules activate. Keep Classic running until the destination records the required incident notifications."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 02. Moving to Universal Alerting
  order: 2
tags: [alerts, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

The Classic rule and the Universal Alerting rule using `keep_last` both activated alerts for `checkout` at 07:14. The first notification recorded for Universal Alerting arrived at 07:25, when the alert was already `recovering`. In this ECH test the workflow was created three minutes after the rules. The Classic rule had no actions configured, so we could compare alert timing only. Before disabling Classic, check both the new rule’s action policy and the destination’s records.

:::note[Scope]
- We ran two different experiments on Elastic Cloud Hosted (ECH) 9.6.0 on December 14, 2026. The first test compares Classic and Universal Alerting side by side. The [second experiment](#second-experiment), from 08:29, covers frequency, severity conditions, `resolve` and watchdog rules. Each experiment ran once, and only summaries remain, without the raw requests and responses. Times in the text and screenshots are UTC. We checked the documentation on setup, policy scope, execution history and missing data on December 24, 2026.
- [Kibana 9.6.0 release notes](https://www.elastic.co/docs/release-notes/kibana) list Universal Alerting as generally available and enabled by default. If you tried the experimental 9.5 release, [upgrade to 9.6 or later](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) and retest alert states and notification routing with the same input. Compatibility with your previous settings is unverified.
- On Elastic Stack, sending notifications with Universal Alerting requires an Enterprise license ([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)). On Serverless, Universal Alerting is available only in Observability projects.
- The Classic Alerting design is in [01. Silence you can trust](../01-trustworthy-alerting/). Code and results for the first test are in [`labs/detection/universal-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/universal-alerting), and for the second experiment in [`labs/detection/silencing/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing).
- On December 27, 2026, we [reran the first experiment](https://github.com/Munsik/engineering-notes/tree/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local) in two independent local 9.6.0 environments, adding rules that each change one setting and a test of policy scope. For the second experiment, we reanalyzed two local runs with the same input. External delivery, the 643-document input count, the original 400 response from ECH and the counts shown on screen were not rechecked.
- On local Kibana 9.6.0, we tested two services in sequence in the same environment. We checked the records the workflow wrote to a local index. External delivery and human acknowledgment were outside the test.
:::

[Key takeaway](#key-takeaway)

## What changes

Universal Alerting has five building blocks. You create rules, action policies and workflows. Kibana creates rule events and alerts from rule results ([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)).

```mermaid
flowchart LR
  R["rule<br/>ES|QL, every minute"] --> E[".rule-events<br/>one event per matching row"]
  E -->|"kind: alert"| A["alert<br/>pending, active, recovering, inactive"]
  E -->|"kind: signal"| S["recorded only<br/>not on the Alerts page"]
  A --> P["action policy<br/>eligibility, scope, frequency"]
  P --> W["workflow"]
  W --> C["chat, email, ticket"]
```

| Item | Classic Alerting | Universal Alerting |
| --- | --- | --- |
| Rule definition | Pick a rule type and fill in its parameters | An ES\|QL query. Per the documentation there is also a Threshold Alert rule builder |
| Where results go | Updates to `.alerts-*` documents | A new document in `.rule-events` for each matching row. [Recovery and no-data events](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/rule-event-field-reference) can add further documents |
| Notifications | Actions configured on each rule | A policy can filter by routing tag and KQL. Both must match when set together. An empty scope includes every eligible alert in the space |
| Delay before opening an alert | alert delay (`alert_delay.active`) | pending state (`state_transition.pending.count`) |
| Delay before closing | The ES query rule in this test closed on the first clear run | recovering state (`state_transition.recovering.count`) |
| Group whose data stops | Depends on the rule type | `no_data.strategy`: `keep_last`, `resolve`, `ignore` (default) |
| Recording without notification | A rule without actions still creates alerts | `kind: signal` records matches without creating alerts |
| Severity | Depends on the rule type | A `severity` column in the query result |

I did not find a feature in the 9.6 documentation that converts a Classic rule into a Universal Alerting rule. Rules are created from the ES|QL editor, the rule builder, a query in Discover, or Agent Builder ([Create a rule](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/create-a-rule)). Each rule you move is rewritten in ES|QL.

## Test setup

:::caution[Before running the Console file]
The generator below writes a file that starts with `DELETE notes-96-ua-lat`. Running the file [deletes the index and its documents](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-delete). Switching [Kibana spaces](https://www.elastic.co/docs/deploy-manage/manage-spaces) on the same cluster still targets the same index. Use a test cluster, confirm the index is safe to delete, and [prepare the notification route](#migration-order) first.
:::

The generator models three services at 10-second intervals with a reference time of 07:08. The [generator’s time windows](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/universal-alerting/gen.py) yield 270 + 270 + 102 = 642 samples. The [original summary](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/universal-alerting/results/ech-9.6.0.json) reports 643. The original input is unavailable, so the difference of one remains unexplained. The table shows input intervals with exclusive end times.

| Service | What happens | When |
| --- | --- | --- |
| `checkout` | Response time above 2,000 ms, rising above 4,000 ms from 07:15 until 07:19 | 07:11 to 07:23 |
| `inventory` | Response time above 2,000 ms. No data from 07:20 onward | 07:11 to 07:20 |
| `payment` | Normal | Throughout |

All four rules run every minute, compute the p95 of `latency_ms` over the last 2 minutes per `service.name`, and treat a value over 2,000 ms as a breach. They were created at 07:13.

| Rule | Type | Other settings |
| --- | --- | --- |
| `notes-96-ua-keep` | Universal, `kind: alert` | pending 1, recovering 1, `no_data: keep_last`, routing tag `notes-96-route` |
| `notes-96-ua-ignore` | Universal, `kind: alert` | pending 0, recovering 0, `no_data: ignore`, no routing tag |
| `notes-96-ua-signal` | Universal, `kind: signal` | Record only |
| `notes-96-classic-esql` | Classic ES query (ES\|QL) | `alert_delay.active: 2`, no actions |

This is the Universal Alerting rule query. A `severity` column created in the query becomes the alert severity ([Severity](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-a-rule)).

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua-keep
{
  "kind": "alert",
  "metadata": { "name": "notes-96 latency keep_last", "tags": ["notes-96"], "routing_tags": ["notes-96-route"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "2m" },
  "query": {
    "base": "FROM notes-96-ua-lat | STATS p95_latency_ms = PERCENTILE(latency_ms, 95), docs = COUNT(*) BY service.name | EVAL severity = CASE(p95_latency_ms >= 4000, \"critical\", p95_latency_ms >= 2000, \"high\", \"low\")",
    "breach": { "segment": "WHERE p95_latency_ms > 2000" }
  },
  "grouping": { "fields": ["service.name"] },
  "state_transition": { "pending": { "count": 1 }, "recovering": { "count": 1 } },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "keep_last" }
}
```

Compare the policy’s `matcher.tags` with the rule’s `metadata.routing_tags`. Both include `notes-96-route` here. Adding the same value to `metadata.tags` alone would only label the rule. The workflow that this policy invoked wrote the payload it received to the `notes-96-ua-notify` index.

```json
PUT kbn:/api/alerting/v2/action_policies/notes-96-ua-policy
{
  "name": "notes-96 ua policy",
  "destinations": [{ "type": "workflow", "id": "workflow-notes96-ua-notify" }],
  "matcher": { "tags": ["notes-96-route"] },
  "grouping": { "mode": "per_alert" },
  "throttle": { "strategy": "on_status_change" }
}
```

**If the KQL condition is false, the alert falls outside the [policy’s scope](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies) even when a routing tag matches.** Suppose another policy lists `notes-96-route` and `ops`. This rule passes the tag check because it shares the first tag. It must also pass any KQL condition on that policy. Adding a regular rule tag won’t change the outcome while KQL is false. [We modeled six scope checks](https://github.com/Munsik/engineering-notes/blob/5d2d67519cfddb1da47e4d76d30069eb37827629/labs/editorial-103/policies-and-tokens/policy-check.py). Real deliveries in [two local 9.6.0 environments](https://github.com/Munsik/engineering-notes/tree/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local) gave the same results. An alert with the matching routing tag reached the policies with one tag, two tags (adding `ops`), two tags with a true KQL condition and no scope, but not the policy with a false KQL condition. An alert with the value only in its regular tags reached only the unscoped policy. Creating a policy with an empty `matcher` (`{}`) returned 400. A policy with an empty scope applies to every eligible alert in the space. Before testing, check where both policies and any unscoped policies send notifications. Verify delivery at the destination even if the alert passed the scope check.

We created the rules and policy at 07:13. The workflow was ready at 07:16. The [Kibana API](https://www.elastic.co/docs/api/kibana/group/endpoint-workflows) uses `POST /api/workflows` for bulk creation and `POST /api/workflows/workflow` for a single workflow. Both alerts recorded `workflow_not_found` at two points while the workflow was missing. Both local reruns failed the same way, and `.alert-actions` still recorded those failures as `fire` and `notified`. `notified` alone does not show delivery. Comparing two policies that differed only in when their workflow was ready, the one ready three minutes later missed the first active and received only inactive.

## State transitions: pending and recovering

For `checkout` on ECH, we compared Universal Alerting events in `.rule-events` with Classic alert documents. The ECH query used `episode.status`. The local capture below stores the field as `alert.status`. Check the field names before replaying either query. The Kibana v9.6.0 [mapping](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/alerting_v2/server/resources/datastreams/alert_events.ts#L37-L55) writes new documents to `alert.*` and keeps `episode.*` as aliases that resolve to `alert.*` at query time.

| Time | `notes-96-ua-keep` (pending 1, recovering 1) | `notes-96-ua-ignore` (0, 0) | Classic (`alert_delay.active: 2`) |
| --- | --- | --- | --- |
| 07:13 | pending | active | No alert (the summary has no 07:13 record) |
| 07:14 | active | active | Alert starts (07:14:27) |
| 07:15 to 07:24 | active | active | active |
| 07:25 | recovering | inactive | recovered (07:25:27) |
| 07:26 | inactive | | |

- In this test the [Classic ES query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) with `alert_delay.active: 2` and the Universal rule with `pending.count: 1` both became active on the second consecutive breach. [A duration condition](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-alert-delay) or a different evaluation schedule can change when that happens. In local comparisons that changed one setting, pending 1 opened one evaluation later than pending 0 and closed on the same evaluation. Classic delay 1 opened on the first breaching run and delay 2 on the second.
- `recovering.count: 1` keeps the first run where the condition clears in recovering and closes the alert as inactive on the next run. The Classic ES query alert in this test recovered on the first clear run. In the local comparison, the rule with recovering 1 was recovering on the evaluation where the rule with recovering 0 closed, and became inactive on the next.
- With `pending.count: 0` and `recovering.count: 0`, the alert goes straight to active and inactive without pending or recovering.

The [recovery documentation](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery) says a recovering delay does not reduce flapping, because an alert that meets the condition again while recovering goes back to active. For a rule whose value hovers around the threshold, add a separate recovery condition so the alert closes only after the value drops well below the threshold (`recovery.strategy: condition`).

Severity changes within the same alert. In the single ECH summary, the `checkout` alert recorded high 6 times and critical 6 times, all in one episode. In both local reruns it also went from high to critical and back to high within one episode. The Alert series on the alert page shows the change in its Lifecycle and Severity bars.

![Overview tab of a Universal Alerting alert. The Trend shows the checkout p95 above the 2,000 ms threshold line through 07:24. In the Alert series, the Lifecycle bar goes pending, active, recovering, and the Severity bar goes from high to critical and back to high.](../../../../assets/detection/ua-alert-overview.jpg)

## Services that stop sending data

`inventory` stopped sending data while it was breaching. The three rules handled that differently. Besides `no_data`, the two Universal rules also differ in pending, recovering and routing tags.

| Rule | Up to 07:21 | From 07:22 |
| --- | --- | --- |
| `notes-96-ua-ignore` (`no_data: ignore`) | active | inactive at 07:22, `status: recovered` |
| `notes-96-ua-keep` (`no_data: keep_last`) | active | One `status: no_data` event at 07:22, alert stays active. No rule events after that |
| Classic | active | recovered at 07:22:27 |

- The default, `ignore`, skips the data presence check. With the default recovery strategy used here, a group recovers when it stops matching. The Classic ES query rule also closed the `inventory` alert. Neither outcome established that the service was healthy.
- `keep_last` runs a presence query when a group disappears and keeps the last state if there is no data ([No-data handling](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)). In the test, the `inventory` alert had no new rule events after the single `no_data` record at 07:22, and stayed Active on the Alerts page until the summary was taken. In both local reruns it stayed open with no new events for the 18 minutes between the data stopping and the last collection, and a rule that changed only `no_data` to `keep_last` did the same.
- In the [second experiment](#second-experiment), `delta` stopped reporting at 08:38. With `resolve`, the rule recorded `status: no_data` at 08:40:32 and immediately set the alert to inactive. Both `rep1` and `pst3` recorded an inactive receipt at 08:40. The alert closed because data stopped arriving. According to the [recovery delay documentation](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery), `resolve` closes the alert on the first no-data check even with a delay configured. The delay was zero in this test. Locally, a `resolve` rule with recovering 1 also became inactive on the evaluation that recorded `no_data`. In two local runs with the same input, `delta` closed with `no_data` about 170 seconds after the scheduled input cutoff in run 1 and 149 seconds after it in run 2.

`keep_last` prevents a false recovery, but it does not tell you that ingest stopped. The alert stays active and its status does not change, so the `on_status_change` policy in the notifications section below sent nothing more for it. Watch the `no_data` records separately in this case. The [presence check](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling) runs when a previously breaching group stops matching. To catch gaps that start while a service is healthy, monitor the time of the last input for each service separately. This query uses the same fields (`type`, `status`) I queried in the test.

```esql
FROM .rule-events
| WHERE type == "alert" AND status == "no_data"
| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash
```

This query finds the last gap event for each rule and group. The [watchdog rule](#a-watchdog-rule-that-reads-rule-events) in the second experiment filtered to one rule and counted `no_data` events over five minutes.

## Notifications: action policies and workflows

Only two notifications reached the receiving index in the first experiment.

| Time | Alert | `alert_status` in the payload |
| --- | --- | --- |
| 07:25:29 | `checkout` on `notes-96-ua-keep` | `recovering` |
| 07:26:30 | `checkout` on `notes-96-ua-keep` | `inactive` |

The receiving index had no pending or active notification for `checkout`. The first receipt showed `recovering`, when the rule was still checking for recovery. The alert closed at `inactive`. There were no receipts for `inventory`. The table shows Policy history for the `checkout` alert.

![Policy history tab of a Universal Alerting alert. Failed with workflow_not_found at 07:13:31 and 07:14:26, then Throttled at 07:15:26 and 07:16:28.](../../../../assets/detection/ua-policy-history.jpg)

| Time | Outcome | Alert state at the time |
| --- | --- | --- |
| 07:13:31 | Failed, `workflow_not_found` | pending |
| 07:14:26 | Failed, `workflow_not_found` | active |
| 07:15:26 to 07:24:27, 10 times | Throttled | active |
| 07:25:27 | Dispatched | recovering |
| 07:26:27 | Dispatched | inactive |

- The policy history showed no further active dispatch after the workflow became available at 07:16. The receipt index in both local reruns also held only recovering and inactive. This does not establish how other failures are retried.
- `on_status_change` calls the workflow only when the status changes. From 07:15 the status stayed the same, so the calls were Throttled. The next call came at 07:25 after the change to recovering. In the single ECH policy history it attempted one call for each change: pending, active, recovering, inactive. The local reruns matched.
- The change from high to critical severity did not produce a new notification. The documentation also says a policy that already applied is not called again because of a severity change. If the alert enters another policy’s scope for the first time and passes the other checks, that policy can invoke a workflow ([About action policies](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)).
- `inventory` also had Failed for the same reason at 07:13:31 and 07:14:26, then Throttled until 07:22:30, and no records after that. An alert held in active by `keep_last` does not change status, so the policy has no reason to be called again.
- If a recovery message needs the p95, check whether the received `alerts[].data` includes it. The ECH summary omits that field. If the value is missing, query the original time window in the workflow.

Besides `workflow_not_found`, Failed reasons include `missing_api_key`, `workflow_disabled`, `schedule_error` and `license_not_supported` ([Review action policy execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)). The Execution history page shows only the last 24 hours. For a longer view, or to build a watchdog rule, use the event log. In the test I checked the `dispatch_failed`, `throttled`, `dispatched` and `unmatched` records with a query of this shape.

```esql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting_v2" AND @timestamp > NOW() - 1 hour
| STATS n = COUNT(*), first_seen = MIN(@timestamp), last_seen = MAX(@timestamp) BY event.action
```

In the single ECH run, Policy history showed Throttled 10 times for `checkout` and 8 times for `inventory`. The event log query counted 10 `throttled` records. Both local reruns also counted 10, while `.alert-actions` held 18 throttled `suppress` records for the same period. Some timestamps appeared in both alerts’ histories. The difference between 18 entries across the two views and 10 log records tells us nothing about how many notifications went missing. Check the destination for receipts.

There were 13 `unmatched` records between 07:13:31 and 07:25:32. This overlaps the alerts for the untagged `notes-96-ua-ignore` rule. The aggregate omits rule IDs, so we cannot attribute all 13 to that rule. The local reruns logged 13 and 14 `unmatched` events, while `.alert-actions` held 23 `unmatched` records from the ignore rule across its two groups. The two extra records in the second environment came from the keep rule, whose first evaluation ran four seconds before the policy existed. The event log count appears to track runs, not alerts. If the underlying event log shows `unmatched` for that rule, check the routing tags and the policy’s KQL expression.

An empty [Execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history) alone is no reason to change tags. The view omits both alerts excluded before policy evaluation and alerts that matched no policy. Check whether the policy was enabled or snoozed at the time. For each alert, check the `reason` on `suppress` records in `.alert-actions` for [acknowledgment, alert snoozing, manual resolution, or maintenance coverage](../03-silencing/). Dispatched confirms a workflow invocation. Check each workflow step and the destination’s records next.

## Rules that record without notifying

A `kind: signal` rule only writes the rows that meet the condition to `.rule-events` as `type: signal`. In the test it wrote 12 for `checkout` and 9 for `inventory`, with no episode and no severity. Both local reruns gave the same counts and no `.alert-actions` records. 9.6.0 rejected a `kind: signal` rule with `state_transition`, routing tags, `recovery` or `no_data` with 400. They do not appear on the Alerts page and no action policy evaluates them.

If the on-call engineer uses the Alerts page to review and close alerts, keep `kind: alert` even if the Classic rule has no actions. Choose `kind: signal` only when [a record of matching rows](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/rule-event-field-reference) in Discover is enough.

## Second experiment

I ran a second test the same day from 08:29 to cover four things the first test left open: `resolve`, frequencies that notify again while an alert stays open, a policy that selects by severity, and rules that read `.rule-events`. The ack, snooze and maintenance window tests from the same run are in [03. Pausing notifications](../03-silencing/).

| Item | Setup |
| --- | --- |
| Services | We set response times above 2,000 ms from 08:31 until 08:55 for five services. `gamma` exceeded 4,000 ms. We stopped input for `delta` at 08:38. |
| Rule | `notes-96-ua2-main`. Same condition as the first test (p95 > 2,000 ms), pending 0, recovering 0, `no_data: resolve`, routing tag `notes-96-ua2` |
| Action policies | Four policies on the same routing tag. All call the same workflow, which writes the payload it receives to an index |
| Watchdog rules | Two rules that read `.rule-events`. No routing tag |

| Policy | Notify per and Frequency in the UI | `grouping.mode` and `throttle.strategy` in the API |
| --- | --- | --- |
| `rep1` | Alert, Every evaluation | `per_alert`, `every_time` |
| `pst3` | Alert, On status change + repeat at interval 3 min | `per_alert`, `per_status_interval` |
| `int3` | Group (`data.service.name`), At most once every 3 min. Created at 08:46:50 | `per_field`, `time_interval` |
| `crit` | Alert, On status change. Match condition `severity: "critical"` | `per_alert`, `on_status_change` |

### Notifying again

These are the minutes at which the workflow received notifications. `i` marks an inactive notification. The rest are active notifications. An operator closed the `beta` alert at 08:38, and a new alert opened at 08:39. At 08:47:16, I snoozed only the `rep1` policy. From 08:47 through 08:50, the workflow received no `rep1` notifications for `beta`. It received an `active` notification for `beta` from `pst3` at 08:50.

| Policy | `delta` (stopped sending at 08:38) | `beta` |
| --- | --- | --- |
| `rep1` Every evaluation | Every minute from 31 to 39, 40i | Every minute from 31 to 37, 39 to 46 and 51 to 56, 57i |
| `pst3` repeat 3 min | 31, 35, 39, 40i | 31, 35, 39, 43, 46, 50, 54, 57i |

- We set `pst3` to repeat every 3 minutes. For `beta` the active notifications at 08:43, 08:46, 08:50 and 08:54 were 3, 4 and 4 minutes apart on the minute clock. Without the original timestamps we cannot tell why the gaps varied. In [two local runs](https://github.com/Munsik/engineering-notes/blob/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local/results/exp1-reanalysis.json) of the same setup, the `beta` repeat gap was 180 seconds once and 237 to 244 seconds otherwise. A 3-minute repeat is sent on the one-minute evaluation schedule, so the actual gap can be 4 minutes.
- For `delta`, `pst3` recorded active at 08:39 and inactive at 08:40. A status change triggered a notification before 3 minutes had elapsed. Under `rep1`, 9 minutes had active entries and 1 had an inactive entry.
- The [reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference) lists `At most once every…` for Alert. The ECH 9.6.0 summary reports HTTP 400 when creating `int3` with `per_alert`. The Kibana v9.6.0 [policy schema](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/packages/shared/response-ops/alerting-v2-schemas/src/action_policy_data_schema.ts#L169-L246) accepts only `on_status_change`, `per_status_interval` and `every_time` with `per_alert`, and rejects `time_interval`. The original request and response are unavailable, so whether this check caused the 400 remains unverified. In two local 9.6.0 environments the same combination returned 400 with `Strategy "time_interval" is not valid for grouping mode "per_alert"`, and changing only to `per_field` succeeded. We used Group for a per-service limit. For periodic reminders about an individual alert, test `On status change + repeat at interval`.

**Did the same notification arrive twice in one minute?** In the [receipt summary](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json), counting minutes with a `rep1` receipt separately for each service gives 19 + 22 + 19 + 10 + 20 = 90. There are 97 `notified` records. The [collection query](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/08-results.console) uses [`VALUES`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/values) to collect distinct values. The saved table retains only minutes, and the dispatch totals have no recorded end time. We cannot classify the difference of 7 as duplicates. In one local run with the same input, 87 receipts fell into 60 service-minutes, yet no alert, status and event was received twice. Two one-minute calls just before and after the minute mark landed in the same minute.

[Two synthetic receipt logs](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/notifications.py) give these same totals with either 4 or 8 receipts at 08:54, even assuming one receipt per call and identical time windows. To check for duplicates, align the start and end times and match the policy, execution ID, alert ID and status to individual receipts. Recovery of the same alert is a new state transition. In [two further aggregation runs](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md), shifting seven synthetic entries by one minute preserved both totals. We sent no messages.

### Recovery notifications in a group

We configured `int3` to group by `data.service.name` and send at most once every 3 minutes. The active entries for `alpha`, `beta` and `gamma` fall in minutes 46, 50 and 54. For `eps`, snoozed until 08:50, they fall in minutes 50 and 54.

At 08:57 the rule recorded recovery for four services. The `int3` minute table has one inactive marker. A [group policy](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference) can bundle alerts with the same field value into one workflow call. The summary lacks the individual payloads needed to identify the members of a particular group. In two local runs, the recovery arrived as one payload carrying the inactive alerts of all four services. Both runs had empty `data` on recovery events.

If each service has a recovery ticket, test whether the payload preserves a key linking each alert to its incident. Leave unmatched tickets open and try reconciling them with individual recovery notifications.

### A policy that selects by severity

`crit` sent once when `gamma` opened at 08:31 and sent nothing when it recovered at 08:57. In between, `.alert-actions` recorded 23 throttled `suppress` records for this policy. Both local runs also received it once at open and not at recovery (20 and 21 throttled). A recovery event has no severity, so it does not match `severity: "critical"`. The [Action policy reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference) also says severity is not set during recovery, so a policy that selects by severity applies only to open alerts. If you route critical alerts somewhere else with their own policy, the close does not come through that path, so add a policy that receives recoveries.

### A watchdog rule that reads rule events

I ran two `kind: alert` rules that query `.rule-events` every minute. One watches the `no_data` records from the previous section, and the other watches alerts that stay open for a long time.

```json
PUT kbn:/api/alerting/v2/rules/notes-96-ua2-meta-nodata
{
  "kind": "alert",
  "metadata": { "name": "notes-96 ua2 no_data watch", "tags": ["notes-96"] },
  "time_field": "@timestamp",
  "schedule": { "every": "1m", "lookback": "5m" },
  "query": {
    "base": "FROM .rule-events | WHERE rule.id == \"notes-96-ua2-main\" AND status == \"no_data\" | STATS no_data_events = COUNT(*) BY group_hash",
    "breach": { "segment": "WHERE no_data_events > 0" }
  },
  "grouping": { "fields": ["group_hash"] },
  "recovery": { "strategy": "no_breach" },
  "no_data": { "strategy": "ignore" }
}
```

The long-open watchdog counts records with `type == "alert" AND episode.status == "active"` per `group_hash` over a 10-minute lookback, and meets the condition at 8 or more.

| Watchdog rule | Original alert record | What to check |
| --- | --- | --- |
| `no_data` watch | One `no_data` event for `delta` at 08:40:32 | Check for fresh input even after the event leaves the five-minute window |
| Long-open watch | The `beta` alert closed at 08:38 and a new one opened at 08:39 | Check whether the ten-minute window combines different alerts for the same group |

- The [saved query](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/detection/silencing/08-results.console) requests watchdog states. The summary omits the watchdog results. In two local runs both watchdog rules opened alerts, but without a routing tag they appeared in `.alert-actions` only as `unmatched`. Connect a policy if you need to receive watchdog alerts.
- Set both `recovery` and `no_data` for `kind: alert` in the [Kibana API](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-rules).
- A count of zero `no_data` events in the past five minutes cannot establish recovery. Check for source records after the last good input. Keep the investigation open if no fresh data has arrived.
- Look up the `group_hash` together with the original rule ID. Different rules can share a group hash.
- For a group such as `beta`, use `episode.id` to check how long each alert stayed open. A group total can span several episodes.
- Give watchdog rules a matching policy and check their routing tags. Group unmatched records by rule ID first. The same window can contain other rules.

### Counts in the event log and `.alert-actions`

I summed the policy counts in `alert_actions_counts_since_0829` from the [second experiment](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json), starting at 08:29 UTC.

| Record | Counts by policy | Total and unit |
| --- | --- | --- |
| `fire` | 1 + 19 + 36 + 97 | 153 alert actions |
| `notified` | 1 + 16 + 36 + 97 | 150 workflow calls |
| Throttled `suppress` | 23 + 32 + 74 | 129 suppressions, excluding other reasons such as acknowledgment |

The entire difference comes from `int3`, with 19 `fire` and 16 `notified` records. One group of four alerts would explain a difference of 3. So would three groups of two. You need individual receipts to identify delivery failures or attribute the difference to a particular recovery. In two local runs, the difference of 3 between 15 `fire` and 12 `notified` for `int3` matched one receipt that bundled the recoveries of four services.

[Execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history) counts dispatcher runs per policy. The summary lacks the individual dispatcher records and the unmatched total for that window. I did not derive a ratio between the two logs. In a [separate local test](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json), all ten unmatched records came from `notes-96-ua-ignore`. In the 2026-12-27 reruns, `unmatched` also came only from the rule without a routing tag. See [how to investigate suppressions](../03-silencing/).

## Migration order

1. List the features the on-call team uses for each Classic rule. Consider a signal if you only need matching rows. Whether you can replace features specific to rule types such as Anomaly Detection remains unverified. Keep those rules in Classic for now.
2. Before enabling the new rule, review the scope and destinations of every enabled [action policy](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies) in the space. Kibana evaluates policies independently. Even with a test routing tag, an eligible test alert still matches a production policy with an empty scope. If you cannot rule out a production page, use a [separate space](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup) with only test destinations.
3. Keep the existing paging route. Set up the test connector and workflow first. Run the workflow manually and verify receipt. Then create the policy and enable the rule last.
4. Feed both rules the same synthetic input. Compare Universal `.rule-events` and Classic `.alerts-*` over the same period. Record consecutive breaches, activation times and closure times by group. Match the test alert’s Policy history to the destination’s receipts and check for unexpected policies. If alert states match but notifications double, pause the migration. Compare receipt times with each policy’s history to distinguish scheduled repeats from multiple policies notifying on the same alert.
5. For [reminders](#notifying-again) about a long-running alert, test `On status change + repeat at interval` with Notify per Alert. Check the actual intervals between receipts. If you use a [severity filter](#a-policy-that-selects-by-severity) to send only critical alerts, add a policy that receives recoveries.
6. Agree on a test time with the on-call engineer. Use test input to activate a new alert on the production route, then send normal values to verify automatic recovery. [Manual resolution](../03-silencing/) can suppress notifications, so it cannot substitute for this test. For each rule, group and alert ID, record the required states, destinations, policy outcomes and receipt times. If any required notification remains unconfirmed, keep the existing route and retest that step.

Here’s how the first test looked for `checkout` on `notes-96-ua-keep`. The destination was the test index where the workflow wrote receipts.

| State | Policy history (UTC) | Test destination (UTC) |
| --- | --- | --- |
| Incident opens (`active`) | 07:14:26 Failed | No record |
| Checking recovery (`recovering`) | 07:25:27 Dispatched | 07:25:29 |
| Alert closes (`inactive`) | 07:26:27 Dispatched | 07:26:30 |

Test resumption separately. Stop input for one service only. Resume with values above the threshold, then send normal values. Compare the first fresh record, the p95 and alert state at the evaluation that includes it, and the recovery notification once normal values take effect. Exclude closures due to `no_data`, such as `delta`, when checking recovery on normal readings. This resumption test is a recommendation. Its outcome remains unverified.

On Elastic Stack, a rule’s Elasticsearch API key retains the privileges captured at issuance. Later role changes do not update that key. Check the rule execution history for query failures. An action policy with no stored key reports `missing_api_key`. A deleted or changed policy key can produce `schedule_error`. Workflow steps run with the policy key, so check each step even after a dispatch. See [Universal Alerting authorization](https://www.elastic.co/docs/explore-analyze/alerting/esql/manage/authorization) and [Classic API key management](../../change/05-kibana-objects/#rules-and-api-keys).

When Universal Alerting is on, the Observability Alerts page becomes a new page that shows alerts from both systems together. If you need the old page that shows only Classic alerts, turn on the space setting `alerting:v1:showV1ObservabilityAlertsTable` ([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)).

## State changes and receipts diverged

In one run in one local 9.6.0 environment, the first service had 16 samples at 5,000 ms and 16 at 100 ms. The second had 14 and 16 respectively. The rules ran every minute with a two-minute lookback. Each group recorded the same `breached / recovered` event counts, 4/2 for keep_last, 4/1 for ignore and 4/0 for signal. Only keep_last had the routing tag. The keep_last and ignore rules also differ in recovery delay and no-data handling.

For each group, the policy recorded four `fire` records, four `notified` records and two suppressions. `fire` counts dispatched alerts and `notified` counts workflow invocations. The eight receipts retain only the time and policy ID, so we cannot link them to individual dispatches.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## Why one group received four notifications

In a local 9.6.0 test, both rules used `keep_last`, `per_alert` and `on_status_change`. For each of two services we sent 14 samples at 5,000 ms and 20 at 100 ms, ten seconds apart. The rules evaluated the same input. Both the pending and recovering counts changed together. We ordered the states by source event time for each service in the same environment.

| pending / recovering | Service 1 | Service 2 |
| --- | --- | --- |
| 1 / 1 | pending → active → recovering → inactive | pending → active → recovering → inactive |
| 0 / 0 | active → inactive | active → inactive |

The 12 receipts contained two distinct `group_hash` values and four `payload.id` values. Grouping by hash and status gave eight combinations. Adding the rule ID yielded 12 because both rules sent active and inactive for the same groups. Matching rule, group, event time, alert ID and status confirmed one receipt per transition here. A status can recur, so this count alone cannot identify duplicate delivery in other incidents.

If volume is high, separate [state changes](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) from retries. For paging, forward only active events and handle recovery separately in the workflow. Fewer deliveries alone do not establish better detection accuracy.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

[We hid one receipt at a time](https://github.com/Munsik/engineering-notes/tree/f9c62329b732990173fb51b71840e2089eb98558/labs/editorial-103/labels-and-events). Matching the fire actions to the rule events first left one transition with unconfirmed delivery each time. A missing receipt alone cannot distinguish a delivery failure from a gap in the log. Separately, we ran the synthetic input generator twice with a fixed clock. Both runs produced 642 records.

Do 12 receipts account for all 12 transitions? We recomputed this twice with a [script](https://github.com/Munsik/engineering-notes/blob/bad136f1ac24ca598809cc163ead56033f76536f/labs/detection/universal-alerting/rerun-local/copy_check.py). In a copy of the [receipt log](https://github.com/Munsik/engineering-notes/blob/cdaecbfdaf6ba485a8e9818e210b2f49bc356507/labs/controlled/results/events.json), we selected two `active` receipts for the same group from different rules. Replacing the fifth receipt with a copy of the second left the counts by group and status unchanged. Matching by transition left one receipt unconfirmed and another recorded twice. This simulation provides no evidence of an actual retry.

[When to retire the old rule](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the Classic rule running if the opening notification is missing.**

Classic and the `keep_last` rule both activated for `checkout` at 07:14, but the first receipt on the new route showed `recovering` at 07:25:29. As the on-call engineer, [check who could get paged before testing](#migration-order). When testing the production route, match opening and recovery notifications for the same alert across policy history and the destination’s records. Test a reporting gap and resumption too. Disable the old rule only after verifying every required notification.

</aside>

| Question | Guide |
| --- | --- |
| How do I move alert delay? | Classic `alert_delay.active: 2` and Universal `pending.count: 1` both activated on the second consecutive breach in this test. Check duration conditions and evaluation schedules separately |
| What if the alert flaps as it closes? | Use a recovery condition (`recovery.strategy: condition`) for headroom rather than a recovering count |
| Data that may stop arriving | Use `keep_last` to prevent false recovery, and watch the `no_data` records separately |
| Data where a gap can close the alert | `resolve`. For example, an empty queue stops emitting records and you monitor ingest separately. The close leaves a `no_data` record, so you can tell it from a recovery |
| What if I need no notifications? | Choose `kind: signal` for matching rows alone. Use `kind: alert` to manage alerts on the Alerts page |
| Why didn't the notification arrive? | Check Policy history for Failed and Throttled. If execution history is empty, check exclusions such as maintenance and look for `unmatched` in the event log |
| How do I notify again for a long-running alert? | Set `On status change + repeat at interval` per Alert and check reminders and recovery notifications separately |
| What if I send only critical alerts separately? | Recovery events carry no severity, so that policy never sends the close. Add a policy that receives recoveries |
| How do I get told about an ingest gap? | Test the delivery path for the `no_data` watchdog. Confirm fresh input before declaring recovery, even if the watchdog closes |
| What do I check after moving? | That the open notification actually arrives. Recovery notifications alone are not enough |
