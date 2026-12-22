---
title: "Kibana alert suppression and what happens after maintenance"
description: "Choose the scope first, from one alert to an entire policy. Test whether an alert that starts during maintenance and stays active triggers a later notification."
translatedFrom: 42162f0f6ea9bfa4636bb4318099f18a69f0d527
sidebar:
  label: 03. Pausing notifications
  order: 3
---

You want to silence one service for an hour during deployment. Will a failure in another service in the same space still page someone? Check what happens to alerts that remain open past the end of maintenance, too.

:::note[Scope]
- The December 14, 2026 tests on Elastic Cloud Hosted (ECH) 9.6.0 started with the rule and policies from the [second experiment in 02](../02-universal-alerting/#second-experiment). Times are UTC. The December 18 local tests used different inputs and a different environment.
- [Kibana Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) became generally available in Stack 9.6. [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) let you pause notifications for planned work.
- The Classic rule had no connector. On the Classic side I could not see whether a notification went out, only what was recorded.
- Compare the [test code](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing) with the [ECH summary](https://github.com/Munsik/engineering-notes/blob/main/labs/detection/silencing/results/ech-9.6.0.json). The archive lacks a complete set of requests and payloads. A receipt here means the workflow received a notification. It says nothing about whether a person read it.

The [self-managed](https://www.elastic.co/subscriptions) and [ECH](https://www.elastic.co/subscriptions/cloud) subscription tables checked on December 21, 2026 list Maintenance Windows under Platinum and Enterprise and Elastic Workflows under Enterprise. To [call a workflow from a policy](https://www.elastic.co/docs/explore-analyze/alerting/esql/notifications-actions) as in this test, check both the workflow entitlement and role privileges.
:::

[Key takeaway](#key-takeaway)

## Five ways to pause

The [dispatcher](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise) filters out silenced alerts before matching them to policies. Snoozing a policy pauses just that route. The last column reports what the ECH tests recorded.

| Method | What it stops | How it ends | What `.alert-actions` records |
| --- | --- | --- | --- |
| acknowledge | One alert | When someone unacknowledges it. No expiry | One `ack` and one `unack`. A `suppress` (reason `ack`) for every skipped run |
| resolve | Closes one alert | Closes at once. If the condition still matches, the next run opens a new alert. Notification depends on the policy | One `deactivate`, plus `suppress` (reason `deactivate`) |
| alert snooze | Alerts in the same series (`rule_id` and `group_hash`), including alerts that open after the snooze | Lifts on its own at the time you set, or when you click Unsnooze. Indefinitely lifts only with Unsnooze | One `snooze` (`expiry` holds the end time, null for Indefinitely). A `suppress` (reason `snooze`) for every skipped run. Nothing when it lifts on its own, one `unsnooze` when you click Unsnooze |
| action policy snooze | One policy, for every alert routed to it | Lifts on its own at the time you set | No `suppress` observed for the policy pause |
| maintenance window | Check V2 enablement and scope KQL. See the omitted-scope test below | Lifts when the schedule ends | A `suppress` (reason `maintenance_window:<id>`) for every skipped run |

The ECH summary includes `.alert-actions` counts for acknowledgments, alert snoozes and maintenance windows. It shows no `suppress` entry for a policy snooze. See [how to check the policy](#finding-forgotten-pauses).

## Test setup

Rule `notes-96-ua2-main` opens an alert when a service’s 95th percentile latency (p95) exceeds 2,000 ms. Four services had active events from 08:31 through 08:56, with one closure and reopening for `beta`. The fifth, `delta`, stopped reporting at 08:38 and closed at 08:40 with `no_data`. Of four policies sharing the routing tag, `int3` joined at 08:46:50. We compare two policies present from the start.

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

The ack did not change the alert's episode. In `.rule-events`, `alpha` stayed the same alert from start to finish. An ack has no end time, so if nobody unacknowledges it, no notification goes out until the alert closes.

### Resolve

I resolved `beta` (the `_deactivate` API) at 08:38:30. An inactive (recovered) event went into `.rule-events` at 08:38:33, outside the rule's normal schedule. No policy sent an inactive notification for it. The condition still matched, so the 08:39 run opened a new alert, and `pst3` treated it as new and sent at minute 39. The documentation also says that a new alert starts if the condition still matches after a resolve.

If the next evaluation still meets the condition after resolution, a new alert opens. The policy determines whether to send a notification. The rule ran once a minute here. If the new alert arrives without a closing notification for the first one, check both histories.

### Alert snooze

I snoozed `eps` from the Alerts page. The dialog offered Indefinitely, 1h, 8h, 24h and Custom. I chose Custom and 6 minutes.

![Snooze notifications dialog for a Universal Alerting alert. Custom is selected among Indefinitely, 1h, 8h, 24h and Custom, and under Duration 6 Minutes it says Alert will unsnooze on Dec 14, 2026 at 8:50 AM.](../../../../assets/detection/ua-alert-snooze.jpg)

Adding six minutes to the recorded action time of 08:44:22 gives 08:50:22. The recorded `expiry` for `eps` was earlier, at 08:50:11.334. We lack the original request needed to explain the discrepancy. The summary counts seven `suppress` entries for snooze. The `pst3` receipt list jumps from minute 43 to 50, and `rep1` resumes at 51. Without individual action timestamps, we cannot say that the entire minute 50 run was suppressed or that delivery resumed immediately on expiry. Automatic expiry left no `unsnooze` entry.

Record the start and expiration times alongside the receipts when checking the pause.

In this test no new alert opened for `eps` during the snooze. So I checked whether a newly opened alert is also stopped with a separate rule, `notes-96-ua3-main`. Two services (`notes96-snz` and `notes96-ctl`) went over the threshold from 11:33 to 11:38, dropped back for a few minutes, and went over again from 11:43 to 11:48. The action policy was per alert with Every evaluation, like `rep1`. I snoozed only `notes96-snz`, for 1 hour at 11:34:23, and left `notes96-ctl` alone.

In `.rule-events`, the first alert of both services closed at 11:40, and at 11:43 a new alert with a different `episode.id` opened. This is where notifications went.

| | `notes96-ctl` (not paused) | `notes96-snz` (snoozed at 11:34) |
| --- | --- | --- |
| `.alert-actions` | 16 `fire` | 1 `fire` (11:33), 1 `snooze`, 15 `suppress` (reason `snooze`) |
| Notifications that went out | 14 active, 2 inactive (11:40, 11:50) | 1 active (11:33) |
| New alert opened at 11:43 | Notified on every run from 11:43 | No notification |

An alert snooze applies to the group (`group_hash`), not to one alert. After the snooze, the inactive notification for the first alert, and the notifications for the alert that opened at 11:43 and for its close, were all skipped. On the Alerts page, both `notes96-snz` alerts showed an Unsnooze button. This matches the documentation, which says an alert snooze stops every alert with the same `rule_id` and `group_hash`.

If a problem ends and then starts again, you get no notification until the snooze lifts. So I keep alert snoozes short and set them to end when the maintenance work ends.

### Action policy snooze

I snoozed the `rep1` policy at 08:47:16 until 08:51.

```
POST kbn:/api/alerting/v2/action_policies/notes-96-ua2-rep1/_snooze
{"snoozed_until": "2026-12-14T08:51:00.000Z"}
```

For `alpha`, `pst3` delivered at minute 50 and `rep1` resumed at 51. Check another policy for the same alert to see whether only one route went quiet.

Counting `suppress` entries alone cannot tell you how many notifications the policy would have sent. Keep the pause interval, repeat settings and run history together.

### Maintenance window

I created a maintenance window scoped to `gamma` only, for 4 minutes from 08:41.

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

The scope is set separately for Classic (`alerting`) and Universal Alerting (`alerting_v2`), because the two systems use different alert fields.

`gamma` got nothing from minute 41 to 44, and `.alert-actions` recorded 4 entries with the reason `maintenance_window:<id>`. When the window ended at 08:45, both policies sent in that minute's run. For `pst3` that came 6 minutes after its last notification (minute 39), and from then on it counted the interval from minute 45.

`beta` had a `rep1` receipt every minute of the window. An acknowledgment for `alpha` and a snooze for `eps` partly overlapped it. Check the space-wide behavior described in the docs against your filter. Trigger the same condition on a matching and a nonmatching service and compare receipts.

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
| `notes96-mw2` | `data.service.name`, `group_hash` | All skipped | Skipped. Nothing arrived after the window ended either |
| `notes96-out` | None | All sent | Sent |

`.alert-actions` recorded six suppressions for `notes96-mw2` and five for `notes96-mw1`. The workflow received recovery notifications at 14:36:25 for both `notes96-mw1`, which matched by name alone, and `notes96-out`, which was outside the scope. No receipt for `notes96-mw2` appeared through 14:47. This single comparison varied both the service and its filter.

Read `group_hash` from `.rule-events` for the rule you plan to test. Replace the placeholder with the observed value. Check for the same value in other rules before expanding the filter to match on the hash alone.

When a recovery arrives without an opening notification, match it to the alert and ticket first. If no ticket matches, hold automatic closure and hand the case to the on-call engineer.

[Classic Alerting](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) suppresses recovery notifications for alerts that start during maintenance, even when recovery comes later. Alerts that started before maintenance and recover during or after it notify as usual. The 09:33 receipt for `theta` was an **active** notification in Universal Alerting. Test activation and recovery separately when migrating.

## What Classic Alerting records

I also read the event log and alert documents for a Classic rule (`notes-96-ua2-classic`) that ran on the same data.

| Service | Maintenance window id in the event log |
| --- | --- |
| `zeta` | Missing on the 09:26:41 new-instance and the first active-instance. Present on 3 active-instance entries from 09:27:40 to 09:29:39 and on the 09:30:39 recovered-instance |
| `theta` | Missing on the 09:27:40 new-instance and the first active-instance. Present on 5 entries from 09:28:39 to 09:32:39. Missing on the 3 active-instance entries and the recovered-instance after the window ended |

Neither first entry had a window ID. Did a notification get through?

The Classic rule had no connector. The first entry cannot establish delivery. Compare the event history with receipts over the same interval.

`kibana.alert.maintenance_window_ids` in the alert document (`.alerts-stack.alerts-default`) showed the last value written. `zeta`, which closed inside the window, had the window id. `theta`, which closed after the window, did not. Neither did `gamma`, which was open before its window started. If you pick alerts affected by a window from the alert documents alone, you miss some. Use the run records in the event log.

I also snoozed the Classic rule (`POST kbn:/api/alerting/rule/{id}/snooze_schedule`, response 200). The public API, `GET kbn:/api/alerting/rule/{id}`, returned no snooze fields at all. `snooze_schedule`, `is_snoozed_until` and `active_snoozes` appeared only in the response from `/internal/alerting/rule/{id}`, which is not in the public API documentation.

## Finding forgotten pauses

Of the five pauses, the ones with no end time are acknowledge and an alert snooze set to Indefinitely. A pause with a very long end time amounts to the same thing. These are the checks I confirmed against the records from this test.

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

Without the last `WHERE`, the query returned the two series from the first test. `alpha` had 1 ack and 1 unack, and `eps` had a `snooze_until` of 08:50:11.334. With the `WHERE`, the result was empty because both had already been lifted. In `.alert-actions`, `actor` is an object, and the `actor.type` I saw was `user`.

This query gets two cases wrong, though. I checked them with `notes-96-ua3-main`.

| Time | What I did | `.alert-actions` record | First query | Fixed query |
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

For policies, check every page of the list. This request fetches the first page.

```
GET kbn:/api/alerting/v2/action_policies?per_page=50
```

Policies that had never been snoozed had a null `snoozed_until`, and `rep1` had `2026-12-14T08:51:00.000Z`. The value stayed there after the snooze lifted. A value does not mean the policy is paused now, so compare it with the current time.

For maintenance windows, use `GET kbn:/api/maintenance_window/_find`. A one-off window had its `status` changed to `archived` after it ended. While a window was running, the Classic Alerts page showed a "One or more maintenance windows are running" banner.

### When a new snooze ends earlier

At 11:00 we set up three groups under one rule with snoozes ending at 13:00. We canceled them at 11:10. At 11:20 we set new snoozes ending at noon, 12:30 and 13:00 respectively. At 12:30 the second query still returned all three groups because the maximum expiry was still 13:00 in each history.

Our handoff rule excludes the end time, so only the group snoozed until 13:00 should still be paused. Looking up the latest action for each rule and group and checking its own expiry gave that result twice. We ran ES|QL on synthetic histories at a fixed cutoff in Elasticsearch 9.6.0. We did not test notification delivery in Kibana here. If records are missing or the order of actions is unclear, verify the current state before signing off.

[Inputs and responses for both runs](https://github.com/Munsik/engineering-notes/tree/c35de1f71f6539e941513ad238ddea80c027bb9e/labs/editorial-103/receipt-and-silence)

<span id="does-omitting-scope-silence-every-notification"></span>

## Notification scope when the filter is omitted

On December 18, 2026 we fed 5,000 ms samples for `west` and `east` to a one-minute rule with a single every-time policy on isolated Kibana 9.6.0. We counted workflow writes to a local index as receipts. Neither configuration supplied KQL.

| Window | Runs | fire / notified / suppress | Receipts |
| --- | --- | --- | ---: |
| Scope omitted, 120 s | Each of 1 and 2 | 4 / 4 / 0 | 4 |
| `scope.alerting_v2.enabled: true`, 90 s | Each of 1 and 2 | 2 / 2 / 2 | 2 |

Using action times from the UTC start inclusive to the end exclusive, calculate `suppress ÷ (fire + suppress)`. Exclude `notified` to avoid counting the same dispatch twice. Each run yielded 0/4 with scope omitted and 2/4 with V2 enabled, a difference of zero percentage points between runs of each configuration. The receiver stored group keys as `[object Object]`, so only receipt totals could be compared.

For the two V2 windows the preceding evaluations were 5.12 and 5.05 seconds before the start. `fire` followed 5.28 and 5.39 seconds after the start. The first evaluations inside the windows came at +54.90 and +54.94 seconds. Both groups logged `suppress` at +63.97 and +63.94 seconds, respectively. In each window, both receipt documents had an `executed_at` time six seconds after the start. The 50% figure counts two suppressions among four actions within the window. Both groups evaluated inside the window showed suppression. Different durations and evaluation offsets prevent isolating the effect of scope or recommending a lead time. Status polling started after the first unscoped window ended. Compare evaluations and receipts inside and outside the target group before applying the [Key takeaway](#key-takeaway).

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [alerts.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/alerts.py) · [windows.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/windows.json) · [explicit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/explicit.json) · [window-status.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/window-status.json) · [alerts.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/alerts.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test when recipients hear about alerts that remain open after maintenance.**

In the Universal Alerting test, `theta` stayed active and generated a notification on the first run after maintenance at 09:33. Classic Alerting suppresses recovery notifications for alerts that started during maintenance, even after the window ends. Test existing and new alerts separately and hand off any gaps.

</aside>

Two receipts need not cover two services. In [two isolated ES|QL runs](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff) on Elasticsearch 9.6.0, both A plus B and two copies of A produced two rows. A late receipt for B brought the second case to three rows. These were synthetic documents. If the service ID is missing, leave delivery to that service unconfirmed.

In the handoff, record the rule, target group, policy, end time, receipts before and after maintenance, and alerts that still need investigation.

| Situation | Method | Why |
| --- | --- | --- |
| Scheduled deployment or maintenance | Maintenance window with a KQL scope | The first run after maintenance triggered a notification for `theta`. For recoveries during maintenance, compare a scope using only `data` fields with one that includes `group_hash`. |
| You want to show someone is already on it and stop repeat notifications | Acknowledge | Applies to one alert only. It has no expiry, so keep the query that finds forgotten acks |
| A known problem, and you want a few quiet hours | Alert snooze with an end time | `expiry` is recorded and it lifts on its own. For indefinite snoozes, check the candidates from the query against the action history |
| The receiving side (chat, ticket system) is under maintenance | Action policy snooze | Stops that path only. The pause may be hard to spot in logs, so write down when and why you paused it |
| The problem is over but the alert is still open | Resolve | If the condition still matches, the next evaluation opens a new alert and the policy may send a notification. Do not use it to silence notifications |
