---
title: "Kibana alert suppression and what happens after maintenance"
description: "Choose the scope first, from one alert to an entire policy. Test whether an alert that starts during maintenance and stays active triggers a later notification."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 03. Pausing notifications
  order: 3
---

You want to silence one service for an hour during deployment. Will a failure in another service in the same space still page someone? Check what happens to alerts that remain open past the end of maintenance, too.

:::note[Scope]
- Measured on Elastic Cloud Hosted 9.6.0 on December 14, 2026. I used the same rule and action policies as the [second experiment in 02](../02-universal-alerting/#second-experiment), ran a separate maintenance window test from 09:22, from 11:33 ran another one on whether an alert snooze also stops a newly opened alert and on what Indefinitely and Unsnooze record, and from 14:27 ran one more on whether a `group_hash` scope stops the recovery notification of an alert that closed inside the window. Times in the text are UTC. The official documentation was rechecked the same day.
- Universal Alerting, and maintenance windows applied to Universal Alerting, are GA from Elastic Stack 9.6 ([Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows)).
- The Classic rule had no connector. On the Classic side I could not see whether a notification went out, only what was recorded.
- Test code and results are in [`labs/detection/silencing/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/silencing).

Both matrices list Maintenance Windows under Platinum and Enterprise. Check the separate notification requirements for Universal Alerting. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Five ways to pause

The [Reduce notification noise](https://www.elastic.co/docs/explore-analyze/alerting/esql/action-policies/reduce-notification-noise) page lists acknowledge, snooze, resolve, action policy snooze and maintenance windows as the ways to cut notifications in Universal Alerting. According to that page, the dispatcher filters out silenced alerts before it evaluates any policy. This is the scope and end behavior I measured.

| Method | What it stops | How it ends | What `.alert-actions` records |
| --- | --- | --- | --- |
| acknowledge | One alert | When someone unacknowledges it. No expiry | One `ack` and one `unack`. A `suppress` (reason `ack`) for every skipped run |
| resolve | Closes one alert | Closes at once. If the condition still matches, the next run opens a new alert | One `deactivate`, plus `suppress` (reason `deactivate`) |
| alert snooze | Alerts in the same series (`group_hash`), including alerts that open after the snooze | Lifts on its own at the time you set, or when you click Unsnooze. Indefinitely lifts only with Unsnooze | One `snooze` (`expiry` holds the end time, null for Indefinitely). A `suppress` (reason `snooze`) for every skipped run. Nothing when it lifts on its own, one `unsnooze` when you click Unsnooze |
| action policy snooze | One policy, for every alert routed to it | Lifts on its own at the time you set | Nothing. Nothing in the event log either |
| maintenance window | Check V2 enablement and scope KQL. See the omitted-scope test below | Lifts when the schedule ends | A `suppress` (reason `maintenance_window:<id>`) for every skipped run |

The `alerting_v2` entries in the event log (`.kibana-event-log-*`) had no record of runs skipped by ack, snooze or a maintenance window. `.alert-actions` is where pauses leave a trace. Only the policy snooze leaves nothing anywhere, so you have to read `snoozed_until` on the policy itself ([Finding forgotten pauses](#finding-forgotten-pauses)).

## Test setup

The rule `notes-96-ua2-main` opens an alert when the p95 of one of five services goes above 2,000ms. All five services were above the threshold from 08:31 to 08:56. `delta` stopped sending data at 08:38 and its alert closed at 08:40. Four action policies matched the same routing tag. This page looks at two of them.

- `rep1`: per alert, Every evaluation. It sends on every run, so any gap in minutes is easy to see.
- `pst3`: per alert, On status change + repeat at interval 3 minutes. This is a setting many teams will use in production.

The workflow wrote each payload it received to an index, so I could count notifications to the second. Each pause went on a different service.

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

`rep1` has nothing for any service from minute 47 to 50. That gap is the policy snooze.

### Acknowledge

Neither policy sent anything for `alpha` from the ack at 08:38 until 08:41. `pst3` was due at minute 39 and skipped it. When I unacknowledged at 08:42:02, both policies sent in that minute's run. `pst3` did not restart its 3-minute count first; it sent the overdue notification right away. `.alert-actions` had 4 records of runs skipped because of the ack (minutes 38 to 41).

The ack did not change the alert's episode. In `.rule-events`, `alpha` stayed the same alert from start to finish. An ack has no end time, so if nobody unacknowledges it, no notification goes out until the alert closes.

### Resolve

I resolved `beta` (the `_deactivate` API) at 08:38:30. An inactive (recovered) event went into `.rule-events` at 08:38:33, outside the rule's normal schedule. No policy sent an inactive notification for it. The condition still matched, so the 08:39 run opened a new alert, and `pst3` treated it as new and sent at minute 39. The documentation also says that a new alert starts if the condition still matches after a resolve.

Resolve does not pause notifications so much as cut the alert. If you resolve while the problem continues, you get notified again a minute later about a new alert. To the receiver it looks like one more alert, with no close notification for the first one.

### Alert snooze

I snoozed `eps` from the Alerts page. The dialog offered Indefinitely, 1h, 8h, 24h and Custom. I chose Custom and 6 minutes.

![Snooze notifications dialog for a Universal Alerting alert. Custom is selected among Indefinitely, 1h, 8h, 24h and Custom, and under Duration 6 Minutes it says Alert will unsnooze on Dec 14, 2026 at 8:50 AM.](../../../../assets/detection/ua-alert-snooze.jpg)

`.alert-actions` recorded a `snooze` at 08:44:23 with an `expiry` of 08:50:11.334. Seven runs, from minute 44 to 50, were skipped because of the snooze. `pst3` was due at minute 47 and skipped it, then sent in the minute 50 run after the snooze lifted. No separate record such as `unsnooze` appeared when it lifted on its own at the set time.

While the alert was snoozed, the Alerts page showed an Unsnooze button where the Snooze button usually is, and the Snoozed count in the summary at the top went to 1. The Suppressed column in the list kept its empty marker during the snooze.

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

`rep1` sent nothing for any of the five services from minute 47 to 50 and resumed at 51. During the same minutes `pst3` and the other policies sent as usual. If receivers are split across several policies, only one path goes quiet.

This snooze left no record in `.alert-actions` or in the event log. The documentation only says that the dispatcher skips snoozed or disabled policies. There is no way to count afterwards which alerts were not sent while it was paused.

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

During the same minutes `alpha`, `beta` and `eps` got notifications as usual. The documentation says every action policy in the space stops during a maintenance window, but a window with a scope KQL stopped only the alerts that matched the scope. The local test below covers windows without scope.

## Alerts that open and close inside a maintenance window

In the first test, `gamma` was already open before the window started. To see what happens to an alert that opens inside a window, I created a second window at 09:22. It covered `zeta` and `theta` for 8 minutes from 09:25.

| Service | When the alert was open | Notifications received |
| --- | --- | --- |
| `zeta` | 09:26 to 09:29, closed at 09:30. All inside the window | No active notification. All three policies sent an inactive notification at 09:30 |
| `theta` | 09:27 to 09:35, closed at 09:36. Still open after the window ended | All three policies sent an active notification at 09:33, when the window ended. Inactive notification at 09:36 |

In this run, the first evaluation after maintenance triggered a notification for `theta`. Measure receipt separately to account for scheduling and delivery delays.

`zeta` opened and closed inside the window. All 4 active notifications were skipped, but the inactive notification went out at 09:30, while the window was still running. The payloads had no service name. A group-level policy had `groupKey` set to `{"data.service.name": null}`, and the alert-level policies had only `groupHash`. The recovery event has an empty `data`, so I believe it did not match the scope KQL written on `data.service.name`. The recovery event still carries `group_hash`, so I ran the test again with `group_hash` in the scope KQL.

### Stopping the recovery notification too

At 14:27 I ran one rule over three services. All three alerts opened at 14:31 and closed at 14:36, inside the window (14:29 to 14:43). The window scope was as below. Only `notes96-mw2` also got a `group_hash` condition.

```json
"alerting_v2": {"enabled": true, "query": {"kql": "data.service.name: \"notes96-mw1\" or data.service.name: \"notes96-mw2\" or group_hash: \"<group_hash of notes96-mw2>\""}}
```

| Service | Scope conditions that match | 5 active notifications, 14:31 to 14:35 | Recovery notification at 14:36 |
| --- | --- | --- | --- |
| `notes96-mw1` | `data.service.name` | All skipped | Sent |
| `notes96-mw2` | `data.service.name`, `group_hash` | All skipped | Skipped. Nothing arrived after the window ended either |
| `notes96-out` | None | All sent | Sent |

`.alert-actions` had 6 `suppress` entries for `notes96-mw2`, from 14:31 to 14:36. The recovery event has an empty `data`, so the 14:36 entry matched on `group_hash`. `notes96-mw1` behaved like `zeta` in the previous test: only the 5 active notifications were recorded as `suppress`, and the recovery went out as `fire`.

`group_hash` is the sha256 of the grouping field names and values joined with `|`. For this rule, grouped by `service.name` alone, it is `sha256("service.name|notes96-mw2")`. This is from the Kibana 9.6.0 source (`buildGroupHash` in `x-pack/platform/plugins/shared/alerting_v2/server/lib/rule_executor/build_alert_events.ts`). The rule id is not part of it, so going by the source, the condition also matches the same service in other rules grouped by the same field. If computing it is a hassle, read the service's `group_hash` from `.rule-events`.

If the scope uses only `data` fields, the receiver gets a recovery notification during maintenance for an alert that was never announced as open. When you know which series the maintenance covers, add `group_hash` to the scope as well. If you can't, make any workflow that closes incident tickets on recovery notifications alone ignore recoveries that have no open ticket.

The documentation describes different behavior for Classic Alerting. The [Maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) page says that for Classic rules, an alert that occurs during a window does not notify even if it recovers after the window ends. In Universal Alerting, `theta` notified as soon as the window ended. If you have procedures that rely on Classic staying silent after maintenance, review them when you migrate.

## What Classic Alerting records

I also read the event log and alert documents for a Classic rule (`notes-96-ua2-classic`) that ran on the same data.

| Service | Maintenance window id in the event log |
| --- | --- |
| `zeta` | Missing on the 09:26:41 new-instance and the first active-instance. Present on 3 active-instance entries from 09:27:40 to 09:29:39 and on the 09:30:39 recovered-instance |
| `theta` | Missing on the 09:27:40 new-instance and the first active-instance. Present on 5 entries from 09:28:39 to 09:32:39. Missing on the 3 active-instance entries and the recovered-instance after the window ended |

For an alert that opened inside the window, the first run did not carry the window id. It appeared from the second run on. The documentation does not describe this.

The Kibana 9.6.0 source (`x-pack/platform/plugins/shared/alerting/server/task_runner/`) runs each execution in this order:

1. Run the rule and write the event log (`logAlerts` in `rule_type_runner.ts`).
2. Find the alerts that match a window with a scope KQL and attach the window id. Only alerts that opened in this run get it (`getAlertsToUpdateWithMaintenanceWindows`, called from `task_runner.ts`).
3. Schedule actions. Alerts with a window id are skipped (`hasActiveMaintenanceWindow` in `per_alert_action_scheduler.ts`).

The event log is written before the window id is attached, so the first record has no id. Actions are filtered after the id is attached, so going by the source, no notification goes out on the first run either. I did not attach a connector and send one for real.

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

An Indefinitely snooze has a null `expiry`, so it never matches `snooze_until > NOW()`. The query misses the snooze that is easiest to forget, because it has no end time. The other way round, if you Unsnooze before the set time, only an `unsnooze` record is added and the earlier `expiry` stays, so a lifted snooze looks like it is still active. I changed the query to select series whose last snooze is later than their last unsnooze, and where that snooze was Indefinitely or its `expiry` has not passed.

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

After I unsnoozed both series, the first query returned one row for `notes96-snz` and the fixed query was empty. If you turn this query into a Universal Alerting rule, you get notified about pauses that stay in place too long.

A policy snooze leaves no record, so read the policy list directly.

```
GET kbn:/api/alerting/v2/action_policies?per_page=50
```

Policies that had never been snoozed had no `snoozed_until`, and `rep1` had `2026-12-14T08:51:00.000Z`. The value stayed there after the snooze lifted. A value does not mean the policy is paused now, so compare it with the current time.

For maintenance windows, use `GET kbn:/api/maintenance_window/_find`. A one-off window had its `status` changed to `archived` after it ended. While a window was running, the Classic Alerts page showed a "One or more maintenance windows are running" banner.

<span id="does-omitting-scope-silence-every-notification"></span>

## Notification scope when the filter is omitted

On December 18, 2026 we fed 5,000 ms samples for `west` and `east` to a one-minute rule with a single every-time policy on isolated Kibana 9.6.0. We counted workflow writes to a local index as receipts. Neither configuration supplied KQL.

| Window | Runs | fire / notified / suppress | Receipts |
| --- | --- | --- | ---: |
| Scope omitted, 120 s | Each of 1 and 2 | 4 / 4 / 0 | 4 |
| `scope.alerting_v2.enabled: true`, 90 s | Each of 1 and 2 | 2 / 2 / 2 | 2 |

Count `suppress ÷ (fire + suppress)` inside the scheduled interval. Exclude `notified` because it confirms dispatch. Both pairs differed by zero percentage points. We saw 0% with scope omitted and 50% with V2 enabled. Timing explains why the latter is a poor measure of policy effectiveness.

In both V2 windows, dispatches about five seconds after the start followed evaluations about **five seconds before** the start. Both groups first evaluated inside each window were suppressed around +64 seconds. Check evaluation and action times separately. Test the suppression reason and the actual destination before maintenance. Different durations and evaluation offsets preclude isolating a scope effect or prescribing a lead time. Status polling began after the first omitted-scope window, so that interval uses schedule and event timestamps alone.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [alerts.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/alerts.py) · [windows.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/windows.json) · [explicit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/explicit.json) · [window-status.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/window-status.json) · [alerts.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/alerts.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test when recipients hear about alerts that remain open after maintenance.**

In the Universal Alerting test, `theta` stayed active and generated a notification on the first run after maintenance at 09:33. Classic Alerting suppresses recovery notifications for alerts that started during maintenance, even after the window ends. Test existing and new alerts separately and hand off any gaps.

</aside>

This is the guide I use, based on these measurements.

| Situation | Method | Why |
| --- | --- | --- |
| Scheduled deployment or maintenance | Maintenance window with a KQL scope | The first run after maintenance triggered a notification for `theta`. For recoveries during maintenance, compare a scope using only `data` fields with one that includes `group_hash`. |
| You want to show someone is already on it and stop repeat notifications | Acknowledge | Applies to one alert only. It has no expiry, so keep the query that finds forgotten acks |
| A known problem, and you want a few quiet hours | Alert snooze with an end time | `expiry` is recorded and it lifts on its own. I do not use Indefinitely, and if someone did, the query above finds it |
| The receiving side (chat, ticket system) is under maintenance | Action policy snooze | Stops that path only. Nothing is recorded, so write down when and why you paused it |
| The problem is over but the alert is still open | Resolve | If the condition still matches, a new alert opens a minute later. Do not use it to silence notifications |
