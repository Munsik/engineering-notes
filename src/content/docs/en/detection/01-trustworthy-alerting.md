---
title: "Diagnosing missing Kibana alerts from data to delivery"
description: "Check data arrival, rule execution and connector delivery separately. Monitor missing input and failed runs so silence has a clear meaning."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 01. Silence you can trust
  order: 1
---

An application emits an error, but the on-call engineer hears nothing. Can you find the event, the rule execution that should have seen it and a delivery receipt? The first gap tells you where to test next.

:::note[Scope]
- Kibana 9.x Classic Alerting (today's rules, connectors and actions). Official documentation rechecked in November 2026. What changes when you move to Universal Alerting, GA in 9.6, is in [02](../02-universal-alerting/).
- Measured on Elastic Cloud Hosted 9.5.5. Times are given in minutes since the test started (T+minutes). The screenshots show KST.
- Test code and results are in [`labs/detection/trustworthy-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/trustworthy-alerting).
- Elastic Security detection rules run on the same alerting framework but are configured differently, so they are not covered. The execution-failure watchdog works for detection rules as well.
- Follow-up on Kibana 9.6.0 (local) covered time to first alert with consecutive checks.
:::

[Key takeaway](#key-takeaway)

## Five causes of silence

```mermaid
flowchart LR
  A["Ingest"] --> B["Index"]
  B --> C["Rule run"]
  C --> D["Alert"]
  D --> E["Action run"]
  E --> F["Chat, email, ticket"]
  A -. "① data stops" .-> X1(("silence"))
  B -. "② data arrives late" .-> X1
  C -. "③ rule run fails" .-> X1
  D -. "④ settings suppress it<br/>delay, flapping, disabled" .-> X1
  E -. "⑤ notification path fails" .-> X1
```

| # | Cause | What you see | Where to cover it |
| --- | --- | --- | --- |
| 1 | Data stops | Nothing crosses the threshold, so no alert | Rule no-data setting, count watchdog rule |
| 2 | Data arrives late | When the rule runs, the values are not there yet | Rule time window, ingest delay monitoring |
| 3 | Rule run fails | The rule list shows Failed, but nobody is notified | Event log watchdog rule |
| 4 | Settings suppress the notification | The alert exists, but no new notification goes out | Alert delay and flapping set on purpose. Check that no rule snooze, per-alert snooze (Stack 9.5+), maintenance window or untracked state is in effect |
| 5 | Notification path fails | The alert and action ran, but nothing reached the receiver | Event log watchdog rule, heartbeat rule |

## Test setup

For 40 minutes I wrote `latency_ms` for three hosts every 15 seconds and injected failures along the way.

| Time | What happened |
| --- | --- |
| T+0 to 6 | All three hosts normal (around 50 ms) |
| T+6 to 8 | host-a spikes to 400 ms |
| T+9 to 15 | host-b stops sending |
| T+12 to 18 | host-c data arrives 4 minutes late. The values are 400 ms |
| T+20 to 32 | host-a flips between 400 ms and normal every minute |
| T+34 to 40 | host-a stays at 400 ms |
| After T+40 | The collector stops, so no host sends data |

I scheduled four custom threshold rules to check every minute whether the previous minute’s average `latency_ms` exceeded 200 for each host. The two ES query rules below test missing data and execution failure separately.

Compare scheduled and actual run times. [Classic Alerting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-alerting-production-considerations) schedules recurring checks and separate tasks for actions. If ingestion is prompt but checks start late, inspect the [Task Manager](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-task-manager-scaling-considerations) backlog and scheduling delays. Production deployments require at least one replica of the `.kibana_task_manager` index.

| Rule | Type | Difference |
| --- | --- | --- |
| `lab-ct-recover` | Custom threshold | Recover active alerts when there is no data (`noDataBehavior: recover`) |
| `lab-ct-nodata` | Custom threshold | Raise a no-data alert (`alertOnNoData`) |
| `lab-ct-delay3` | Custom threshold | Recover + alert delay of 3 consecutive runs (`alert_delay.active: 3`) |
| `lab-ct-flapping` | Custom threshold | Recover + per-rule flapping (3 changes in the last 10 runs) |
| `lab-es-gap-host-b` | ES query | Alert when host-b has fewer than 1 document in the last 2 minutes. A deliberately broken webhook is attached |
| `lab-esql-missing-index` | ES query (ES\|QL) | Queries an index that does not exist, so every run fails |

An index connector wrote every notification into `lab-alert-notifications`, so I could see exactly what reached the receiving side. The screenshot is the Alerts page after the test.

![Observability Alerts page. 15 custom threshold alerts with the lab-5-2 tag. After the collector stopped, the lab-ct-nodata alerts for host-a, host-b and host-c remain Active.](../../../../assets/detection/alerts-table-lab.jpg)

## When there is no data

### Measured

Notifications while host-b was silent (T+9 to 15) and after the collector stopped (after T+40):

| Rule | host-b silent (T+9 to 15) | All ingest stopped (after T+40) |
| --- | --- | --- |
| `lab-ct-recover` | No notification | host-a **recovered** at T+44.0 |
| `lab-ct-nodata` | host-b no data at T+10.1, recovered at T+16.1 | host-a, host-b and host-c no data at T+41.1 |
| `lab-es-gap-host-b` | Active at T+11.5, recovered at T+16.5 | Active at T+42.4 |
| `lab-ct-delay3` | No notification | host-a recovered at T+41.1 |

The rule set to `recover` closed the open host-a alert as "recovered" when ingest stopped. The receiver was told the problem was over. In reality there was simply nothing left to look at.

### What to decide

Decide for each rule what happens when there is no data. Left at the defaults, most rules go quiet or recover when the data stops.

| Situation | Setting I recommend |
| --- | --- |
| Hosts or services are fixed, and missing data is itself an incident | No-data alert (custom threshold `alertOnNoData`) |
| Targets come and go, as with auto scaling | `recover` or do nothing, plus a separate rule that watches the total ingest count |
| ES query and index threshold rules | They have no no-data option, so add a separate "count below N" rule |

From Stack 9.4 the custom threshold rule lets you pick recover, alert, or do nothing when data is missing ([Create a custom threshold rule](https://www.elastic.co/docs/solutions/observability/incident-management/create-custom-threshold-rule#observability-create-custom-threshold-alert-rule-trigger-no-data-alerts-optional)). With group by, a group that has been seen at least once raises a no-data alert when it disappears. The documentation advises against this for infrastructure that scales in and out. Clean up decommissioned hosts with Mark as untracked on the Alerts page.

In `lab-ct-nodata` the no-data alert continues the same alert as the threshold alert. After T+40, host-a went from an active 400 ms alert to no data, and stayed open as long as ingest did not come back. Those are the three Active rows in the screenshot.

## Late data

### Measured

host-c wrote its data 4 minutes late between T+12 and 18, with values of 400 ms. Looking at the index after the test, host-c's one-minute average was clearly 400 ms.

| Minute (UTC) | host-c one-minute average (ms) |
| --- | --- |
| 07:29 | 140 |
| 07:30 | 400 |
| 07:31 | 400 |
| 07:32 | 400 |
| 07:33 | 313 |

Yet none of the rules raised a threshold alert for host-c's 400 ms. When the rule looked at "the last minute", the data was not there yet. When it arrived 4 minutes later, that minute was long gone. Only `lab-ct-nodata` raised a host-c no-data alert at T+13.1, which says "no values", not "values too high".

### What to decide

A rule's time window must be longer than the ingest delay. With a one-minute window and a four-minute delay, those values are never evaluated.

- Measure ingest delay first. Most Elastic integrations write `event.ingested`. The gap between `@timestamp` and `event.ingested` gives you the delay distribution.

```sql
FROM logs-*
| WHERE @timestamp > NOW() - 1 hour AND event.ingested IS NOT NULL
| EVAL delay_s = DATE_DIFF("second", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(delay_s, 50), p99 = PERCENTILE(delay_s, 99), worst = MAX(delay_s) BY data_stream.dataset
| SORT p99 DESC
```

- Make the rule window longer than the p99 delay. If you keep the schedule and only widen the window, the rule sees the same values several times, so set notifications to "on status change".
- Sources with long, irregular delays (batch shipping, files carried into an air-gapped network) are a poor fit for real-time threshold rules. Watch the ingest delay itself instead.

## Spikes and flapping

### Measured: alert delay

During the short spike at T+6 to 8 (two one-minute averages), `lab-ct-recover`, `lab-ct-nodata` and `lab-ct-flapping` notified at T+7.0. `lab-ct-delay3` did not.
When host-a stayed high from T+34, `lab-ct-delay3` notified at T+37.1, about 3 minutes after the problem started.

Alert delay (`alert_delay.active`) sets how many consecutive runs must meet the condition before an alert is created. It filters short spikes, and it delays real incidents by the same amount. Three runs on a one-minute schedule means at least two minutes later. Pick the number by asking how many minutes of this metric being high should get a person's attention.

### Measured: flapping

Between T+20 and 32 host-a flipped between 400 ms and normal every minute, which would be more than ten status changes in 12 minutes.

| Rule | Notifications in this period | Afterwards |
| --- | --- | --- |
| `lab-ct-recover`, `lab-ct-nodata` | 3 each (active, recovered, active) | Then marked flapping and kept active. No new notification when the real incident started at T+34 |
| `lab-ct-flapping` | 3 | Recovered at T+34.2, active again at T+35.2 |
| `lab-ct-delay3` | 0 | Never met the condition 3 times in a row |

Flapping detection is on by default. In this lab space it was "4 or more status changes in the last 20 runs". A flapping alert does not recover; it stays active, which stops a flood of notifications.
There is a cost. `lab-ct-recover` and `lab-ct-nodata` sent nothing new for the real incident that started at T+34, because the alert was already active. From the receiver's point of view, it went quiet a few minutes after the last notification.

Per-rule flapping settings are available from Stack 9.3 (before that, only space-wide). Lowering it to 3 changes in 10 runs, as in `lab-ct-flapping`, ended the flapping state sooner and sent a new notification at T+35.2.

### What to decide

| Metric | Setting |
| --- | --- |
| Short spikes are common and only sustained values matter | Alert delay of 2 to 3 |
| The flipping itself is the signal (repeated restarts and so on) | Turn flapping off for the rule or lower its threshold so the flips show |
| Most rules | Keep the space default for flapping, and combine "on status change" with a periodic summary |

An alert that stays in flapping state is worth a look in itself. Filter by flapping on the Alerts page on a regular schedule.

## Rule execution failures

### Measured

`lab-esql-missing-index` queries an index that does not exist, so it failed on every run of the test. The rule list shows Failed, but there was not a single alert or notification.

![The Rules page filtered by lab-. Only lab-esql-missing-index shows Last response Failed and a 0% success rate; the rest show Succeeded. An "Error found in 1 rule" banner is shown at the top.](../../../../assets/detection/rules-list-failed.jpg)

The reason is in the rule execution record, the event log (`.kibana-event-log-*`).

```text
verification_exception: Unknown index [lab-missing-index]
```

This lab is shared by several people who switch on rules for demos. Of the 2,162 rules that ran in the last 24 hours, 186 failed at least once. The most common reason was an ES|QL `verification_exception` because the index or field the rule queries does not exist. This is what usually happens when rules are enabled in bulk in an environment that does not receive the data.

### Watchdog rule

An ES|QL rule over the event log turns failed rules into notifications.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY rule.name
| KEEP rule.name, failures
```

I ran it every 5 minutes with a 15-minute window and one alert per row (`groupBy: row`). In the lab it raised an alert for each failing rule, including `lab-esql-missing-index`.

- The event log index is marked technical preview in the Kibana documentation ([Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)). Its fields can change, so check that this watchdog still runs after each upgrade.
- The user who saves this rule needs read access to `.kibana-event-log-*`. The rule runs with an API key created from the privileges of the user who saved it.
- If hundreds of rules are failing, you get hundreds of alerts. When you first turn it on, clean up the failing rules first, or group by failure reason instead of `rule.name`.

## The notification path

### Measured

`lab-es-gap-host-b` had an index connector and a webhook pointing at an address that does not exist. When the alert fired at T+11.5, the index connector succeeded and the webhook failed.

```text
error calling webhook, request failed: [ENOTFOUND] getaddrinfo ENOTFOUND lab-unreachable.invalid
```

The rule run itself succeeded, so the rule list showed Succeeded (`lab-es-gap-host-b` in the screenshot above). The action failure did not show in the rule status at all; it was only in the event log. Six webhook failures were recorded during the test, including retries.

### Watchdog rule and heartbeat

Watch action failures the same way.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "actions" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY kibana.action.name
| KEEP kibana.action.name, failures
```

After I ran the webhook once by hand to make it fail, this rule raised an alert for `lab-broken-webhook`.

One gap remains. If the watchdog notifications go out through the same chat connector, you cannot learn through that chat that the chat connector is broken. That is what a receiver-side heartbeat is for.

- Create a rule that always sends a notification at a fixed time each day. For example, a condition that is always true, such as "documents ingested in the last day is greater than 0", with notifications once a day.
- Someone on the operations team checks every day that it arrived. If your chat tool can alert when no message arrives by a set time, use that.
- Where possible, send watchdog notifications over a different path from operational alerts (email and chat, for example).

## Checking before production

Before a rule goes to production, actually cause each of the five failures.

| Check | How | Expected |
| --- | --- | --- |
| Alerts when the condition is met | Write documents above the threshold into a test index | Notification arrives over the configured path |
| Data stops | Stop ingest for a test target | The no-data behavior you chose. If it is recover, operators know that |
| Data is late | Measure the p99 ingest delay | The rule window is longer than p99 |
| Rule fails | Keep one rule with a deliberately wrong query | The execution-failure watchdog notifies |
| Notification path breaks | Point a connector at a wrong address briefly | The action-failure watchdog notifies over another path |
| Heartbeat | Next day at the set time | Arrives on the receiving side |

As a monthly review, look at rules that never sent a notification (the condition may not match reality, or there may be no data), alerts that have been flapping for a long time, and disabled or snoozed rules that were forgotten.

<span id="how-long-did-a-second-breach-take"></span>

## Time to a second breach

Two local Kibana 9.6.0 rules checked whether the two-minute p95 exceeded 2,000 ms per service every minute. We targeted 153 seconds at 5,000 ms followed by 160 seconds at 100 ms per group, sampling roughly every ten seconds. Scheduling delays left 16 and 14 high samples respectively and 16 normal samples each. From the first high sample to the event log’s `new-instance`, one required breach took 58.69 / 37.38 s and two consecutive breaches took 115.83 / 119.65 s. All four alerts recovered.

The observed gap was 57.14 / 82.27 s. Other work shared the cluster and rule schedules were offset. For a tight latency budget, check actual execution history alongside the configured interval before changing the consecutive count. This does not measure external delivery or false-positive reduction on short spikes.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [signal-input.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/signal-input.json) · [notifications.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/notifications.json)

## The cost of waiting for another check

Two Classic rules ran concurrently on 9.6.0. Each checked the two-minute p95 by service every minute for values above 2,000 ms. Each run used a new service and sent 14 samples at 5,000 ms followed by 20 at 100 ms, ten seconds apart. Delay starts at the scheduled time of the first high sample and ends at Kibana’s `new-instance` event. Send offset is the largest absolute difference between planned and actual request start.

| Measure | Run 1 | Run 2 |
| --- | ---: | ---: |
| One check (s) | 31.561 | 32.501 |
| Two checks (s) | 88.897 | 88.757 |
| Added delay (s) | 57.336 | 56.256 |
| Largest send offset (ms) | 5 | 5 |

The added delays differed by 1.080 seconds across runs. The checks ran at slightly different times, so the difference was also short of a full 60 seconds. If brief incidents require faster response, try fewer consecutive checks and track noisy alerts. External delivery time is excluded.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Use the last confirmed step to route a missing notification.**

If the event arrived, look up the corresponding rule execution. Route a missing run to the rule owner. If an alert opened but no receipt exists, involve the notification owner. Include the last confirmed timestamp and the gap in the handover.

</aside>

| Decision | Guide |
| --- | --- |
| No-data behavior | Alert for fixed targets; recover or do nothing plus a separate count watchdog for changing targets |
| ES query style rules | Add a separate "count below N" rule |
| Time window | Longer than the p99 ingest delay |
| Alert delay | Only for metrics that matter when sustained. Account for the added delay |
| Flapping | Keep the default. Turn it off or lower it for rules where the flipping is the signal |
| Rule execution failures | Event log ES\|QL watchdog rule |
| Action failures | Event log ES\|QL watchdog rule, notified over another path |
| The whole notification path | Daily heartbeat, checked on the receiving side |
