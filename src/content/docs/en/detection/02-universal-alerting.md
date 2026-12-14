---
title: "Moving from Classic Alerting to Universal Alerting: where notifications quietly go missing"
description: What behaves differently when you move rules from Classic Alerting to Kibana Universal Alerting, which became GA in Stack 9.6. I ran a Classic rule and Universal Alerting rules with the same condition side by side on Elastic Cloud Hosted 9.6.0 and measured state transitions, how a service that stops sending data is handled, and what the action policy and workflow actually delivered.
translatedFrom: 40386b12c6d29cad85132e1ef1b55cc6874c5691
sidebar:
  label: 02. Moving to Universal Alerting
  order: 2
---

Universal Alerting became GA in Stack 9.6. On Elastic Cloud Hosted 9.6.0 it is on by default, and the Alerting menu in Observability switches to the new pages. Existing Classic rules keep running.
Moving to it is less about rewriting rules and more about redesigning the notification path. In Universal Alerting a rule does not send notifications. An action policy calls a workflow, and the workflow sends them. If any link in that chain is wrong, the alert stays open on screen while nothing reaches the people on call.
Below are the results of running a Classic rule and Universal Alerting rules on the same data, side by side, to see where the behavior differs and where notifications get lost.

:::note[Scope]
- Measured on Elastic Cloud Hosted 9.6.0 on December 14, 2026. Times in the text and screenshots are UTC. The official documentation was rechecked the same day.
- Universal Alerting is GA from Elastic Stack 9.6. It was experimental in 9.5 and changed a lot in 9.6. Recheck any settings you built on 9.5 against the 9.6 documentation.
- On Elastic Stack, sending notifications with Universal Alerting requires an Enterprise license ([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)). Using rules and rule events alone is a separate matter.
- The Classic Alerting design is in [01. Silence you can trust](../01-trustworthy-alerting/). Test code and results are in [`labs/detection/universal-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/universal-alerting).
:::

## What changes

Universal Alerting has five building blocks. You create rules, action policies and workflows. Kibana creates rule events and alerts from rule results ([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)).

```mermaid
flowchart LR
  R["rule<br/>ES|QL, every minute"] --> E[".rule-events<br/>one document appended per run"]
  E -->|"kind: alert"| A["alert<br/>pending, active, recovering, inactive"]
  E -->|"kind: signal"| S["recorded only<br/>not on the Alerts page"]
  A --> P["action policy<br/>eligibility, scope, frequency"]
  P --> W["workflow"]
  W --> C["chat, email, ticket"]
```

| Item | Classic Alerting | Universal Alerting |
| --- | --- | --- |
| Rule definition | Pick a rule type and fill in its parameters | An ES\|QL query. Per the documentation there is also a Threshold Alert rule builder |
| Where results go | `.alerts-*` documents updated in place | A new document per run in `.rule-events`. Nothing is overwritten |
| Notifications | Actions attached to each rule | An action policy selects rules by routing tag and calls a workflow |
| Delay before opening an alert | alert delay (`alert_delay.active`) | pending state (`state_transition.pending.count`) |
| Delay before closing | None. `alert_delay` has only `active` | recovering state (`state_transition.recovering.count`) |
| Group whose data stops | Depends on the rule type | `no_data.strategy`: `keep_last`, `resolve`, `ignore` (default) |
| Record without notifying | Not available | `kind: signal` |
| Severity | Depends on the rule type | A `severity` column in the query result |

I did not find a feature in the 9.6 documentation that converts a Classic rule into a Universal Alerting rule. Rules are created from the ES|QL editor, the rule builder, a query in Discover, or Agent Builder ([Create a rule](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/create-a-rule)). Each rule you move is rewritten in ES|QL.

## Test setup

I wrote the response time of three services every 10 seconds and put problems into two of them. T0 is 07:08.

| Service | What happens | When |
| --- | --- | --- |
| `checkout` | p95 goes over 2,000ms. For 4 minutes from 07:15 it also goes over 4,000ms | 07:11 to 07:23 |
| `inventory` | p95 goes over 2,000ms, then data stops at 07:20 | 07:11 to 07:20, no data after that |
| `payment` | Normal | Throughout |

All four rules run every minute, compute the p95 of `latency_ms` over the last 2 minutes per `service.name`, and treat a value over 2,000ms as a breach. They were created at 07:13.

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

For notifications, one action policy takes alerts from rules tagged with the `notes-96-route` routing tag and calls a workflow. The workflow writes the payload it receives into the `notes-96-ua-notify` index as is, so I can see exactly what arrived on the receiving side.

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

The workflow was created at 07:16, three minutes after the rules and the policy. My first create request went to `POST /api/workflows`, which is a bulk API in 9.6, and failed with 400. I created it again with the single-workflow API (`POST /api/workflows/workflow`). The action policy was saved while it pointed to a workflow ID that did not exist yet. I did not plan this order, but it is the same situation as deleting a workflow or changing its ID in production, so I kept the results as they were.

## State transitions: pending and recovering

These are the run results for the `checkout` group from `.rule-events`, in time order. `episode.status` is the alert state.

| Time | `notes-96-ua-keep` (pending 1, recovering 1) | `notes-96-ua-ignore` (0, 0) | Classic (`alert_delay.active: 2`) |
| --- | --- | --- | --- |
| 07:13 | pending | active | Condition met, no alert |
| 07:14 | active | active | Alert starts (07:14:27) |
| 07:15 to 07:24 | active | active | active |
| 07:25 | recovering | inactive | recovered (07:25:27) |
| 07:26 | inactive | | |

- Classic `alert_delay.active: 2` and Universal `pending.count: 1` give the same result. Both open the alert on the second consecutive run that meets the condition. The numbers differ by one, so do not copy the value across as is.
- `recovering.count: 1` keeps the first run where the condition clears in recovering and closes the alert as inactive on the next run. Classic has no delay before closing, so the alert recovers on the first run where the condition clears.
- With `pending.count: 0` and `recovering.count: 0`, the alert goes straight to active and inactive without pending or recovering.

The [recovery documentation](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-rule-recovery) says a recovering delay does not reduce flapping, because an alert that meets the condition again while recovering goes back to active. For a rule whose value hovers around the threshold, add a separate recovery condition so the alert closes only after the value drops well below the threshold (`recovery.strategy: condition`).

Severity changes within the same alert. The `checkout` alert recorded high 6 times and critical 6 times, all in one episode. The Alert series on the alert page shows the change in its Lifecycle and Severity bars.

![Overview tab of a Universal Alerting alert. The Trend shows the checkout p95 above the 2,000ms threshold line until 07:25. In the Alert series, the Lifecycle bar goes pending, active, recovering, and the Severity bar goes from high to critical and back to high.](../../../../assets/detection/ua-alert-overview.jpg)

## Services that stop sending data

`inventory` stopped sending data while it was breaching. The three rules handled that differently.

| Rule | Up to 07:21 | From 07:22 |
| --- | --- | --- |
| `notes-96-ua-ignore` (`no_data: ignore`) | active | inactive at 07:22, `status: recovered` |
| `notes-96-ua-keep` (`no_data: keep_last`) | active | One `status: no_data` event at 07:22, alert stays active. No rule events after that |
| Classic | active | recovered at 07:22:27 |

- `ignore` is the default. It treats "no data, so the condition is not met" as recovery. The Classic ES query rule does the same. A service that stopped sending data closes as if it were healthy again.
- `keep_last` runs a presence query when a group disappears and keeps the last state if there is no data ([No-data handling](https://www.elastic.co/docs/explore-analyze/alerting/esql/rules/configure-no-data-handling)). In the test, the `inventory` alert had no new rule events after the single `no_data` record at 07:22, and stayed Active on the Alerts page until the test ended.
- `resolve` closes the alert right away, without recovering, when there is no data. I did not measure it this time.

`keep_last` prevents a false recovery, but it does not tell you that ingest stopped. The alert stays active and its status does not change, so the `on_status_change` policy in the notifications section below sent nothing more for it. For a service where you need to know about an ingest gap, watch the `no_data` records separately. This query uses the same fields (`type`, `status`) I queried in the test.

```esql
FROM .rule-events
| WHERE type == "alert" AND status == "no_data"
| STATS last_no_data = MAX(@timestamp) BY rule.id, group_hash
```

I have not decided whether to look at this query on a schedule or build another rule on it. Using `.rule-events` as rule input is an approach the documentation describes ([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)), but I did not build and check such a rule this time (unverified).

## Notifications: action policies and workflows

Only two notifications reached the receiving index.

| Time | Alert | `alert_status` in the payload |
| --- | --- | --- |
| 07:25:29 | `checkout` on `notes-96-ua-keep` | `recovering` |
| 07:26:30 | `checkout` on `notes-96-ua-keep` | `inactive` |

During the 12 minutes `checkout` was in trouble, not a single "something is wrong" notification arrived. Only the two "it's over" notifications came. Nothing arrived for `inventory`. The Policy history tab on the alert page shows why.

![Policy history tab of a Universal Alerting alert. Failed with workflow_not_found at 07:13:31 and 07:14:26, then Throttled at 07:15:26 and 07:16:28.](../../../../assets/detection/ua-policy-history.jpg)

| Time | Outcome | Alert state at the time |
| --- | --- | --- |
| 07:13:31 | Failed, `workflow_not_found` | pending |
| 07:14:26 | Failed, `workflow_not_found` | active |
| 07:15:26 to 07:24:27, 10 times | Throttled | active |
| 07:25:27 | Dispatched | recovering |
| 07:26:27 | Dispatched | inactive |

- Failed calls were not retried. After the workflow appeared at 07:16, the active notification still never went out.
- `on_status_change` calls the workflow only when the status changes. From 07:15 the status stayed the same, so the calls were Throttled. The next call came at 07:25 after the change to recovering. In the test it attempted one call for each change: pending, active, recovering, inactive.
- The change from high to critical severity did not produce a new notification. The documentation also says a policy that already applied is not called again because of a severity change. If the alert newly enters another policy's scope, that policy is called ([About action policies](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies)).
- `inventory` also had Failed for the same reason at 07:13:31 and 07:14:26, then Throttled until 07:22:30, and no records after that. An alert held in active by `keep_last` does not change status, so the policy has no reason to be called again.
- `alerts[].data` was empty in the recovering and inactive payloads. If you want values like the p95 in a recovery notification, query them in the workflow.

Besides `workflow_not_found`, Failed reasons include `missing_api_key`, `workflow_disabled`, `schedule_error` and `license_not_supported` ([Review action policy execution history](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/review-action-policy-execution-history)). The Execution history page shows only the last 24 hours. For a longer view, or to build a watchdog rule, use the event log. In the test I checked the `dispatch_failed`, `throttled`, `dispatched` and `unmatched` records with a query of this shape.

```esql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting_v2" AND @timestamp > NOW() - 1 hour
| STATS n = COUNT(*), first_seen = MIN(@timestamp), last_seen = MAX(@timestamp) BY event.action
```

There were 13 `unmatched` records from 07:13:31 to 07:25:32. That matches the period when alerts on `notes-96-ua-ignore`, which has no routing tag, were open. An alert that no policy picks up does not appear in Execution history and is recorded only here. If you forget the routing tag on a rule you moved, this is how it slips by.

## Rules that record without notifying

A `kind: signal` rule only writes the rows that meet the condition to `.rule-events` as `type: signal`. In the test it wrote 12 for `checkout` and 9 for `inventory`, with no episode and no severity. They do not appear on the Alerts page and no action policy evaluates them.

In Classic Alerting, conditions you only want on record, with no notification, often became rules without actions that filled up the alerts page. When you move, turn those rules into signals and the Alerts page and the notification path stay clean. Look at the matching records in Discover or on a dashboard with ES|QL.

## Migration order

This is the order I use, based on this test.

1. Sort your Classic rules by rule type. Split them into rules you can move to ES|QL, rules that only record and never notify (signal candidates), and rules to keep in Classic (those that depend on a rule type's own features, such as the Anomaly Detection rule).
2. Create the workflow and connector first, and run the workflow manually to confirm that the receiving side gets it. Then create the action policy, and the rule last. In the other order, the first notification goes missing as it did in the test.
3. Run the new rule next to the Classic rule. Put `.rule-events` and the Classic `.alerts-*` on the same time range and compare when alerts open and close. The alert delay numbers differ by one, as in the table above.
4. Check Policy history or the event log for Failed and `unmatched`. Create the problem state on purpose at least once and confirm that the open notification arrives. If you pass the test on recovery notifications alone, you miss the problem this test found.
5. If a long-running alert needs to be notified again, change the frequency to `On status change + repeat at interval` or `At most once every…` ([Action policy reference](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/action-policy-reference)). If you need a notification when severity rises, add a separate policy scoped to `severity: "critical"`. I wrote both from the documentation only this time.
6. Once checked, disable the Classic rule.

Rules, action policies and workflows run with API keys ([overview](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview)). If the creator's privileges change or the key becomes invalid, it shows up as Failed with `missing_api_key`. API key management for Classic rules is in [Change management 05](../../change/05-kibana-objects/#rules-and-api-keys). In this test too, Kibana created internal API keys when I created the rules and the policy.

When Universal Alerting is on, the Observability Alerts page becomes a new page that shows alerts from both systems together. If you need the old page that shows only Classic alerts, turn on the space setting `alerting:v1:showV1ObservabilityAlertsTable` ([Set up](https://www.elastic.co/docs/explore-analyze/alerting/esql/setup)).

## Decision guide

| Question | Guide |
| --- | --- |
| How do I move alert delay? | Classic `alert_delay.active: N` opens the alert at the same point as Universal `pending.count: N-1` |
| What if the alert flaps as it closes? | Use a recovery condition (`recovery.strategy: condition`) for headroom rather than a recovering count |
| Data that may stop arriving | Use `keep_last` to prevent false recovery, and watch the `no_data` records separately |
| Data where a gap can close the alert | `resolve` (per the documentation). For example a queue length, where empty is normal |
| A condition that needs no notification | `kind: signal` |
| Why didn't the notification arrive? | Check Failed and Throttled in the alert's Policy history. If no policy picked it up, check `unmatched` in the event log |
| How do I notify again for a long-running alert? | `on_status_change` does not notify again. Use a repeat interval or `At most once every…` |
| What do I check after moving? | That the open notification actually arrives. Recovery notifications alone are not enough |
