---
title: "Kibana alert suppression and what happens after maintenance"
description: "Choose between acknowledging one alert and snoozing a series. Check which services a maintenance window covers and who receives the first notification afterward."
translatedFrom: 41aed7f6f9ba9b9be45da5a42ad5b439e2ba7fdb
sidebar:
  label: 03. Pausing notifications
  order: 3
tags: [alerts, changes]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

A latency alert clears during a deployment, then the same service triggers another alert. Does the earlier acknowledgment still apply? Before handing off, check whether other services continued to send notifications during maintenance.

:::note[Scope]
- The December 14, 2026 tests on Elastic Cloud Hosted (ECH) 9.6.0 started with the rule and policies from the [second experiment in 02](../02-universal-alerting/#second-experiment). Times are UTC. The December 18 local tests used different inputs and a different environment.
- Documentation checked December 23, 2026. [Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) was experimental in Stack 9.5 and [became generally available in 9.6.0](https://www.elastic.co/docs/release-notes/kibana). The overview also lists Serverless Observability projects as generally available, but these tests did not cover Serverless. For [maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows), the Kibana Maintenance Windows privilege is `Read` for viewing and `All` for full access.
- Classic delivery remains unverified because the rule had no connector. These tests excluded disabling rules.
- Compare the [test code](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing) with the [ECH summary](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json). Each ECH experiment ran once, and the archive lacks a complete set of requests and payloads. On December 26 we repeated experiments 1 to 4 once each in two independent local 9.6.0 environments (new containers, empty data, trial license), using the same generators and the ECH operation times. Compared with ECH, receipt times differed by up to one minute and suppression counts by up to two. Locally, alert snoozes went through the internal API that the Alerts page calls instead of the page itself. A receipt here means the workflow received a notification. It says nothing about whether a person read it. [Plan, raw responses and comparison](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)

The [self-managed](https://www.elastic.co/subscriptions) and [ECH](https://www.elastic.co/subscriptions/cloud) subscription tables list Maintenance Windows under Platinum and Enterprise and Elastic Workflows under Enterprise. Self-managed Platinum is for existing customers only. To [invoke a workflow from a policy](https://www.elastic.co/docs/explore-analyze/alerting/esql/notifications-actions), you need a subscription that includes workflows and the appropriate role privileges. Individual entitlements remain unverified.
:::

[Key takeaway](#key-takeaway)

## Five ways to pause

The [dispatcher](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise) filters out silenced alerts before matching them to policies. Snoozing a policy pauses just that route. The last column reports what the ECH tests recorded.

| Method | What it stops | How it ends | What `.alert-actions` records |
| --- | --- | --- | --- |
| acknowledge | One alert | Until someone clears the acknowledgment or the alert closes. No automatic expiration | One `ack` and one `unack`. A `suppress` (reason `ack`) for every skipped run |
| resolve | Closes one alert | Closes at once. If the condition still matches, the next run opens a new alert. Notification depends on the policy | One `deactivate`, plus `suppress` (reason `deactivate`) |
| alert snooze | Alerts in the same series (`rule_id` and `group_hash`), including alerts that open after the snooze | Lifts on its own at the time you set, or when you click Unsnooze. Indefinitely lifts only with Unsnooze | One `snooze` (`expiry` holds the end time, null for Indefinitely). A `suppress` (reason `snooze`) for every skipped run. Nothing when it lifts on its own, one `unsnooze` when you click Unsnooze |
| action policy snooze | One policy, for every alert routed to it | Lifts on its own at the time you set | No `suppress` observed for the policy pause |
| maintenance window | The [create API](https://www.elastic.co/docs/api/kibana/operation/operation-post-maintenance-window) excludes V2 when you omit `scope.alerting_v2`. Enable that object and omit `query` to include all V2 alerts in the space. | Schedule ends | `suppress` (reason `maintenance_window:<id>`) |

The ECH summary includes `.alert-actions` counts for acknowledgments, alert snoozes and maintenance windows. It shows no `suppress` entry for a policy snooze. See [how to check the policy](#finding-forgotten-pauses). The `reason` values in the table above are the wording we observed. A [comment in the 9.6.0 source](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/alerting_v2/server/resources/datastreams/alert_actions.ts) says that wording is not stable and to rely on `action_type` and `action_subtype` instead. The ECH records did not capture `action_subtype`.

## Test setup

In the ECH test, rule `notes-96-ua2-main` evaluated the preceding two minutes of data every minute. It opened an alert when a service’s 95th percentile latency (p95) exceeded 2,000 ms. At exactly 2,000 ms, the rule assigns `high` severity but the breach condition `> 2000` is false. Four services had active events from 08:31 through 08:56, with one closure and reopening for `beta`. The fifth, `delta`, stopped reporting at 08:38 and closed at 08:40 with `no_data`. Of four policies sharing the routing tag, `int3` joined at 08:46:50. We compare two policies present from the start.

- `rep1`: per alert, Every evaluation. It sends on every run, so any gap in minutes is easy to see.
- `pst3`: per alert, On status change with a three-minute repeat interval. Notifications depend on a status change or eligibility for a repeat.

The workflow indexed incoming payloads. The saved minute lists cannot distinguish multiple receipts in the same minute.

| Time | Action | Target |
| --- | --- | --- |
| 08:38:20 | acknowledge | `alpha` alert |
| 08:38:30 | resolve | `beta` alert |
| 08:41 to 08:45 | maintenance window (scope KQL for `gamma` only) | `gamma` |
| 08:42:02 | unack | `alpha` alert |
| 08:44:22 | alert snooze, 6 minutes | `eps` alert |
| 08:47:16 | action policy snooze until 08:51 | `rep1` policy |

## What stops, and when notifications resume

These are the minutes when the workflow received a notification. `i` marks an inactive notification.

| Service | Pause | `rep1` Every evaluation | `pst3` repeat 3 min |
| --- | --- | --- | --- |
| `alpha` | ack 08:38, unack 08:42 | 31 to 37, 42 to 46, 51 to 56, 57i | 31, 35, 42, 46, 50, 54, 57i |
| `beta` | resolve 08:38 | 31 to 37, 39 to 46, 51 to 56, 57i | 31, 35, 39, 43, 46, 50, 54, 57i |
| `gamma` | maintenance window 08:41 to 08:45 | 31 to 40, 45, 46, 51 to 56, 57i | 31, 35, 39, 45, 49, 53, 57i |
| `eps` | alert snooze 08:44 to 08:50 | 31 to 43, 51 to 56, 57i | 31, 35, 39, 43, 50, 54, 57i |

There were no `rep1` receipts at minutes 47–50. `delta` had already closed, and `eps` also had an alert snooze. To check the policy pause, start with `alpha`, which was active and no longer acknowledged.

### Acknowledge

Neither policy recorded a receipt for `alpha` from 08:38 through 08:41. The four ack suppressions in `.alert-actions` count one alert per evaluation. They do not tell us how many notifications each policy would have sent. After the acknowledgment was cleared at 08:42:02, both policies recorded receipts at minute 42. The last `pst3` receipt was at minute 35, and the notification at minute 39 was suppressed. The minute list cannot establish whether the receipt at minute 42 was a retry.

In `.rule-events`, `alpha` stayed in the same episode through acknowledgment and clearing. An acknowledgment never expires automatically. If the alert is still open when you finish investigating, clear the acknowledgment to resume repeat notifications.

### Resolve

We [resolved](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-deactivate) `beta` at 08:38:30. An inactive event appeared in `.rule-events` at 08:38:33. No policy sent a recovery notification. A new alert opened at 08:39 and `pst3` sent a notification.

If the next evaluation still meets the condition after resolution, a new alert opens. The policy determines whether to send a notification. The rule ran once a minute here. If the new alert arrives without a closing notification for the first one, check both histories.

### Alert snooze

The test used the Alerts page to snooze `eps`. The dialog offered Indefinitely, 1h, 8h, 24h and Custom. The selected duration was Custom, 6 minutes.

![Snooze notifications dialog for a Universal Alerting alert. Custom is selected among Indefinitely, 1h, 8h, 24h and Custom, and under Duration 6 Minutes it says Alert will unsnooze on Dec 14, 2026 at 8:50 AM.](../../../../assets/detection/ua-alert-snooze.jpg)

Adding six minutes to the recorded action time of 08:44:22 gives 08:50:22. The recorded `expiry` for `eps` was earlier, at 08:50:11.334. We lack the original request needed to explain the discrepancy. The summary counts seven `suppress` entries for snooze. The `pst3` receipt list jumps from minute 43 to 50, and `rep1` resumes at 51. Without individual action timestamps, we cannot say that the entire minute 50 run was suppressed or that delivery resumed immediately on expiry. Automatic expiry left no `unsnooze` entry.

Record the start and expiration times alongside the receipts when checking the pause.

In this test no new alert opened for `eps` during the snooze. A separate rule, `notes-96-ua3-main`, tested what happens when a new alert opens during a snooze. Two services (`notes96-snz` and `notes96-ctl`) went over the threshold from 11:33 to 11:38, dropped back for a few minutes, and went over again from 11:43 to 11:48. The action policy was per alert with Every evaluation, like `rep1`. Only `notes96-snz` was snoozed for 1 hour at 11:34:23. The control, `notes96-ctl`, stayed unchanged.

In `.rule-events`, the first alert of both services closed at 11:40, and at 11:43 a new alert with a different `episode.id` opened. The workflow recorded the following notifications.

| | `notes96-ctl` (not paused) | `notes96-snz` (snoozed at 11:34) |
| --- | --- | --- |
| `.alert-actions` | 16 `fire` | 1 `fire` (11:33), 1 `snooze`, 15 `suppress` (reason `snooze`) |
| Notifications that went out | 14 active, 2 inactive (11:40, 11:50) | 1 active (11:33) |
| New alert opened at 11:43 | Notified on every run from 11:43 | No notification |

The combination of `rule_id` and `group_hash` identifies the series. For `notes96-snz`, the workflow recorded neither the first recovery nor the opening and recovery notifications for the new alert at 11:43.

If you need to hear about a recurrence during maintenance, acknowledge only the current alert. If you snooze the entire group, set the snooze to expire when maintenance ends.

### Action policy snooze

This request paused `rep1` from 08:47:16 until 08:51. Use a future timestamp when repeating the test. The [policy snooze API](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-action-policies-id-snooze) returns HTTP 400 for a current or past `snoozed_until`.

```
POST kbn:/api/alerting/v2/action_policies/notes-96-ua2-rep1/_snooze
{"snoozed_until": "2026-12-14T08:51:00.000Z"}
```

For `alpha`, `pst3` delivered at minute 50 and `rep1` resumed at 51. Check another policy for the same alert to see whether only one route went quiet.

Counting `suppress` entries alone cannot tell you how many notifications the policy would have sent. Keep the pause interval, repeat settings and run history together.

### Maintenance window

The four-minute maintenance window starting at 08:41 covered only `gamma`.

```
POST kbn:/api/maintenance_window
{
  "title": "notes-96 gamma maintenance",
  "enabled": true,
  "schedule": {"custom": {"start": "2026-12-14T08:41:00.000Z", "duration": "4m"}},
  "scope": {
    "alerting": {"enabled": true, "query": {"kql": "kibana.alert.rule.tags: \"notes-96\" and kibana.alert.instance.id: \"notes96-gamma\""}},
    "alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-gamma\""}}
  }
}
```

In the [create API](https://www.elastic.co/docs/api/kibana/operation/operation-post-maintenance-window), `scope.alerting` selects Classic and `scope.alerting_v2` selects Universal Alerting. Supplying `scope` without `alerting` excludes Classic. The example uses different KQL fields to select only `gamma` in each system.

On ECH, the workflow recorded no receipts for `gamma` from 08:41 through 08:44. Four suppressions in `.alert-actions` gave the reason `maintenance_window:<id>`. Both policies had receipts at 08:45, when the window ended. The `pst3` receipts after 08:39 came at 08:45, 08:49 and 08:53. Minute-level records cannot tell us when an internal timer reset.

`beta` had a `rep1` receipt every minute of the window. An acknowledgment for `alpha` and a snooze for `eps` partly overlapped it. Check the space-wide behavior described in the docs against your filter. Trigger the same condition on a matching and a nonmatching service and compare receipts.

In both local runs, Kibana suppressed four notifications for `gamma` during the window. In the first run, a notification dispatched just before maintenance triggered a workflow after the window began. The [`fire` event for `rep1`](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-alert-actions.json#L2445-L2450) was recorded at 16:02:59.874. The [window opened](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-meta.json#L10) at 16:03:00, and the [workflow started](https://github.com/Munsik/engineering-notes/blob/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local/results/run1/exp1-notify.json#L429-L432) at 16:03:01.

The [dispatcher](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/about-action-policies) runs on a separate schedule from the rule. If a notification arrives during maintenance, compare the `fire` timestamp in `.alert-actions` with the workflow start time to check whether Kibana dispatched it before the window opened.

## Alerts that open and close inside a maintenance window

The `gamma` alert was already open when maintenance began. In the second window, we compared alerts that opened during the eight minutes from 09:25 to 09:33 for `zeta` and `theta`.

| Service | When the alert was open | Notifications received |
| --- | --- | --- |
| `zeta` | 09:26 to 09:29, closed at 09:30. All inside the window | No active notification. All three policies sent an inactive notification at 09:30 |
| `theta` | 09:27 to 09:35, closed at 09:36. Still open after the window ended | All three policies sent an active notification at 09:33, when the window ended. Inactive notification at 09:36 |

In this run, the first evaluation after maintenance triggered a notification for `theta`. Measure receipt separately to account for scheduling and delivery delays.

All four active events for `zeta` were suppressed. Three policies sent a recovery at 09:30. The summary says the payload lacked the service name. A separate test added `group_hash` to check whether a name filter alone could miss a recovery.

### Stopping the recovery notification too

The next test used 14:27 as its reference time and one rule for three services. All three alerts opened at 14:31 and closed at 14:36, inside the window (14:29 to 14:43). The window scope was as below. Only `notes96-mw2` also got a `group_hash` condition.

```json
"alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-mw1\" or data.service.name: \"notes96-mw2\" or group_hash: \"<group_hash of notes96-mw2>\""}}
```

| Service | Scope conditions that match | 5 active notifications, 14:31 to 14:35 | Recovery notification at 14:36 |
| --- | --- | --- | --- |
| `notes96-mw1` | `data.service.name` | All skipped | Sent |
| `notes96-mw2` | `data.service.name`, `group_hash` | All skipped | Skipped. No receipt through 14:47, after the window ended |
| `notes96-out` | None | All sent | Sent |

`.alert-actions` recorded six suppressions for `notes96-mw2` and five for `notes96-mw1`. The workflow received recovery notifications at 14:36:25 for both `notes96-mw1`, which matched by name alone, and `notes96-out`, which was outside the scope. No receipt for `notes96-mw2` appeared through 14:47. Both local runs also showed no recovery notification only for `notes96-mw2` (five suppressions, four for `notes96-mw1`). That design changed the service and its filter together. On December 27, two local 9.6.0 environments repeated the test on one service and alternated only the window condition. In all eight cycles, the service name condition let the recovery notification through, and adding `group_hash` stopped it. The `data` of every recovery event was empty. In this test, the `group_hash` condition made the difference ([experiment 5](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)).

Read `group_hash` from `.rule-events` for the rule you plan to test. Replace the placeholder with the observed value. Check for the same value in other rules before expanding the filter to match on the hash alone.

When a recovery arrives without an opening notification, match it to the alert and ticket first. If no ticket matches, hold automatic closure and hand the case to the on-call engineer.

[Classic Alerting](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) suppresses recovery notifications for alerts that start during maintenance, even when recovery comes later. Alerts that started before maintenance and recover during or after it notify as usual. The 09:33 receipt for `theta` was an **active** notification in Universal Alerting. Test activation and recovery separately when migrating.

## What Classic Alerting records

The Classic rule `notes-96-ua2-classic` ran on the same data. Its event log and alert documents show different parts of the history.

| Service | Maintenance window id in the event log |
| --- | --- |
| `zeta` | Missing on the 09:26:41 new-instance and the first active-instance. Present on 3 active-instance entries from 09:27:40 to 09:29:39 and on the 09:30:39 recovered-instance |
| `theta` | Missing on the 09:27:40 new-instance and the first active-instance. Present on 5 entries from 09:28:39 to 09:32:39. Missing on the 3 active-instance entries and the recovered-instance after the window ended |

Neither first entry had a window ID. Did a notification get through?

The Classic rule had no connector. The first entry cannot establish delivery. Compare the event history with receipts over the same interval.

`kibana.alert.maintenance_window_ids` in the alert document (`.alerts-stack.alerts-default`) showed the last value written. `zeta`, which closed inside the window, had the window id. `theta`, which closed after the window, did not. Neither did `gamma`, which was open before its window started. If you pick alerts affected by a window from the alert documents alone, you miss some. Use the run records in the event log.

A [Classic rule snooze](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-rule-id-snooze-schedule) keeps evaluations running and pauses actions. The scheduling request returned HTTP 200 on ECH and in both local runs. The [rule details](https://www.elastic.co/docs/api/kibana/operation/operation-get-alerting-rule-id) response showed no snooze fields. Locally, the internal lookup that the Kibana UI uses (`GET kbn:/internal/alerting/rule/<id>`) included `snooze_schedule`. The local lookups ran after the schedule had ended. Responses during the schedule, in other versions, and actual delivery remain unverified.

## Finding forgotten pauses

Acknowledgments and indefinite group snoozes have no expiry. Both queries below return candidates for review. Missing history and the 50-row limit make them unsuitable for certifying that all pauses have ended.

Find acks and alert snoozes in `.alert-actions`. My first query selected series with more acks than unacks, or with a snooze `expiry` that has not passed.

```
POST _query
{"query": """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| STATS last_at = MAX(@timestamp),
        acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze"
  BY group_hash, rule_id
| WHERE acks > unacks OR snooze_until > NOW()
| LIMIT 50"""}
```

Without the last `WHERE`, the query returned the two series from the first test. `alpha` had 1 ack and 1 unack, and `eps` had a `snooze_until` of 08:50:11.334. With the `WHERE`, the result was empty because both had already been lifted. In `.alert-actions`, `actor` is an object, and the recorded `actor.type` was `user`.

For `notes-96-ua3-main`, this query missed an indefinite snooze and listed one that had already been canceled.

| Time | Action | `.alert-actions` record | First query | Second query |
| --- | --- | --- | --- | --- |
| 11:57:15 | Snoozed `notes96-ctl` Indefinitely | `snooze`, `expiry` null | Not listed (wrong) | Listed |
| 12:01:03 | Unsnoozed `notes96-ctl` | `unsnooze`, `expiry` null | Not listed | Not listed |
| 12:03:33 | Unsnoozed `notes96-snz` (snoozed until 12:34) | `unsnooze`, `expiry` null | Still listed at 12:05 (wrong) | Not listed |

The first query misses indefinite snoozes because `expiry` is null. Ending a timed snooze early leaves its original expiry in the history. The next query also checks the order of snooze and unsnooze events.

```
POST _query
{"query": """FROM .alert-actions
| WHERE action_type IN ("ack", "unack", "snooze", "unsnooze")
| EVAL indef_at = CASE(action_type == "snooze" AND expiry IS NULL, @timestamp, NULL)
| STATS acks = COUNT(*) WHERE action_type == "ack",
        unacks = COUNT(*) WHERE action_type == "unack",
        snooze_until = MAX(expiry) WHERE action_type == "snooze",
        last_snooze = MAX(@timestamp) WHERE action_type == "snooze",
        last_unsnooze = MAX(@timestamp) WHERE action_type == "unsnooze",
        last_indef = MAX(indef_at)
  BY group_hash, rule_id
| EVAL snoozed = last_snooze > COALESCE(last_unsnooze, TO_DATETIME("1970-01-01T00:00:00Z"))
    AND (last_indef == last_snooze OR snooze_until > NOW())
| WHERE acks > unacks OR snoozed
| LIMIT 50"""}
```

After both series were unsnoozed, the first query returned one row and the second returned none. But `MAX(expiry)` can outlive the latest snooze. Given the 50-row cap and possible gaps in history, verify the last action and its own expiry for each candidate. The ack count difference also cannot exclude closed alerts.

Check every page of the [action policy list](https://www.elastic.co/docs/api/kibana/operation/operation-get-alerting-v2-action-policies). This request fetches the first page.

```
GET kbn:/api/alerting/v2/action_policies?per_page=50
```

According to the list API documentation, the response omits `snoozed_until` when a policy is not snoozed. The ECH 9.6.0 summary still shows `2026-12-14T08:51:00.000Z` for `rep1` after expiration. The raw responses from both local runs also kept `snoozed_until` for `rep1` 11 minutes after expiration, and the policies that were never snoozed had no such field. Compare any timestamp with the current UTC time. A past timestamp alone cannot establish an active snooze.

Use `GET kbn:/api/maintenance_window/_find` to [search maintenance windows](https://www.elastic.co/docs/api/kibana/operation/operation-get-maintenance-window-find). The one-off window we checked showed `archived` after it ended, on ECH and in both local runs.

### When a new snooze ends earlier

We ran ES|QL on synthetic histories at a fixed cutoff in Elasticsearch 9.6.0. All three groups under one rule had a snooze from 11:00 to 13:00, canceled at 11:10. At 11:20, new snoozes set the respective end times to noon, 12:30 and 13:00.

At 12:30 the second expression returned three candidates. The earlier 13:00 expiry was still the maximum for each group. Our handoff rule excludes the end time, so only the group whose latest snooze ends at 13:00 qualifies. Checking each latest action’s own expiry returned just that group in both runs. Kibana delivery and whether anyone read a notification remain unverified.

[Inputs and responses for both runs](https://github.com/Munsik/engineering-notes/tree/c35de1f71f6539e941513ad238ddea80c027bb9e/labs/editorial-103/receipt-and-silence)

### When the same service triggers another alert

Both [acknowledge](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-ack) and [unacknowledge](https://www.elastic.co/docs/api/kibana/operation/operation-post-alerting-v2-alerts-id-unack) take an alert ID. Both queries evaluate `acks > unacks` across a rule and group. Check the current alert’s status against its own history on the Alerts page.

This synthetic handoff example uses a cutoff of 09:44 UTC. Under one rule and group, alert A opened at 09:33 and someone acknowledged it at 09:34. In all four cases, nobody cleared an acknowledgment. The separate ECH test with a recurrence at 11:43 used a group snooze.

| History at 09:44 | Group query | Current alert |
| --- | --- | --- |
| A stays open | 1 candidate | A acknowledged |
| A closes at 09:40 and B opens at 09:43 | 1 candidate | B has no acknowledgment |
| Someone also acknowledges B at 09:43:10 | 1 candidate | B acknowledged |
| Current alert ID unavailable | 1 candidate | Unresolved |

Suppose someone clears the acknowledgment for B at 09:43:20 in the third case. Two acknowledgments and one reversal still leave the group on the list, even though B is no longer acknowledged. Check the current status again if the history is incomplete or timestamps tie and you cannot establish the order.

If B has no acknowledgment, do not assume the person investigating A has taken B. Check whether the policy called for a notification and look for B at the destination. If the ID is missing, assign someone to follow up and revisit the [handoff decision](#key-takeaway) once you can match the alert to its history.

[Synthetic alert histories and results](https://github.com/Munsik/engineering-notes/tree/7bba83b5bd66e134b9e69ea1db56a3d220d5fb2b/labs/editorial-103/collector-and-alert)

<span id="does-omitting-scope-silence-every-notification"></span>

## Notification behavior when scope is omitted

On December 18, 2026 we fed 5,000 ms samples for `west` and `east` to a one-minute rule with a single every-time policy on isolated Kibana 9.6.0. We counted workflow writes to a local index as receipts. Neither configuration supplied KQL. One session alternated two windows of each configuration.

| Window setting | Window | fire / notified / suppress | Receipts |
| --- | --- | --- | ---: |
| Scope omitted, 120 s | Each of 1 and 2 | 4 / 4 / 0 | 4 |
| `scope.alerting_v2.enabled: true`, 90 s | Each of 1 and 2 | 2 / 2 / 2 | 2 |

Using action times from the UTC start inclusive to the end exclusive, calculate `suppress ÷ (fire + suppress)`. Exclude `notified` to avoid counting the same dispatch twice. The result was 0/4 with scope omitted and 2/4 with V2 enabled. The receiver stored group keys as `[object Object]`, so only receipt totals could be compared. In both V2 windows, an evaluation that began about five seconds before the start logged `fire` 5.28 and 5.39 seconds after the start. Only one evaluation fell inside each window, about 55 seconds after the start, and both groups logged `suppress` together about 64 seconds after the start. Window length (120 s and 90 s) and evaluation timing differed together, so the effect of the setting alone was unknown.

On December 26 we repeated the comparison in two independent local 9.6.0 environments, changing only the setting. With the same data, rule and policy, both configurations used 120-second windows that opened 29 to 30 seconds after the preceding evaluation, alternating omitted and V2 twice per run. Each window contained two evaluations.

| Window setting | Windows per run | fire / suppress per window | `scope` in the create response |
| --- | --- | --- | --- |
| Scope omitted, 120 s | 2 | 4 / 0 | null |
| `scope.alerting_v2.enabled: true`, 120 s | 2 | 0 / 4 | `alerting_v2.enabled: true`, `alerting.enabled: false` |

All eight windows across both runs agreed. In this test, windows with scope omitted suppressed no V2 alerts, and windows with V2 enabled suppressed every evaluation inside them with reason `maintenance_window`. We attribute the December 18 figure of 2/4 to a `fire` from the evaluation just before the window being logged inside it, plus only one evaluation inside the window. Before maintenance, check `scope` in the window's create response, then compare evaluations and receipts inside and outside the target group before applying the [Key takeaway](#key-takeaway).

[December 18 setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [alerts.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/alerts.py) · [windows.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/windows.json) · [explicit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/explicit.json) · [window-status.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/window-status.json) · [alerts.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/alerts.json) · [December 26 repeat](https://github.com/Munsik/engineering-notes/tree/6a598610d33301cafa17af45c9c0febd6672dace/labs/detection/silencing/rerun-local)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Run a separate test for alerts that start during maintenance and stay open afterward. Keep the maintenance task open if a notification due on the first evaluation hasn’t arrived.**

In Universal Alerting, the first evaluation after maintenance ended at 09:33 sent an active notification for `theta`. No active notification went out for `zeta`, which recovered during maintenance. As the on-call engineer, compare the policy and execution history with the receipts. Assign an owner to follow up on any missing delivery. Close the task once you confirm receipt.

To stop repeat notifications for just the current alert, check its ID on the Alerts page and acknowledge that alert. An earlier acknowledgment doesn’t tell you who owns a new alert. If the ID is missing, flag the alert as unverified at handoff. On ECH a group snooze silenced a new alert at 11:43. Set a timed group snooze only if repeat incidents can wait. Check for any remaining snooze on that group under the same rule and on the action policy.

</aside>

Two receipts need not cover two services. In [two isolated ES|QL runs](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff) on Elasticsearch 9.6.0, both A plus B and two copies of A produced two rows. A late receipt for B brought the second case to three rows. These were synthetic documents. If the service ID is missing, leave delivery to that service unconfirmed.

In the handoff, record the rule, target group, policy, end time, receipts before and after maintenance, and alerts that still need investigation.

| Situation | Method | Why |
| --- | --- | --- |
| Scheduled deployment or maintenance | Maintenance window with a KQL scope | The first run after maintenance triggered a notification for `theta`. For recoveries during maintenance, compare a scope using only `data` fields with one that includes `group_hash`. |
| You want to show someone is already on it and stop repeat notifications | Acknowledge | Applies to one alert only. It has no expiry, so check candidates from the group query against the current alert ID |
| A known problem, and you want a few quiet hours | Alert snooze with an end time | `expiry` is recorded and it lifts on its own. For indefinite snoozes, check the candidates from the query against the action history |
| The receiving side (chat, ticket system) is under maintenance | Action policy snooze | Stops that path only. The pause may be hard to spot in logs, so write down when and why you paused it |
| The problem is over but the alert is still open | Resolve | If the condition still matches, the next evaluation opens a new alert and the policy may send a notification. Do not use it to silence notifications |
