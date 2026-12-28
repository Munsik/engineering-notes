---
title: "Diagnosing missing Kibana alerts from data to delivery"
description: "Check data arrival, rule execution and connector delivery separately. Monitor missing input and failed runs so silence has a clear meaning."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Silence you can trust
  order: 1
tags: [alerts, incidents, audit]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

An application emits an error, but the on-call engineer hears nothing. Can you find the event, the rule execution that should have seen it and a delivery receipt? The first gap tells you where to test next.

:::note[Scope]
- This covers Kibana Classic Alerting. We checked missing data, rule privileges and connector requirements against the documentation on December 25, 2026. [Universal Alerting](https://www.elastic.co/docs/explore-analyze/alerting/esql/system-overview) was experimental in Stack 9.5 and became generally available in 9.6. See [02](../02-universal-alerting/) for migration.
- We ran one test with synthetic input on Elastic Cloud Hosted 9.5.5 on November 30, 2026, starting at 07:17:31 UTC. T+ gives elapsed minutes. Screenshots use KST.
- Test code and results are in [`labs/detection/trustworthy-alerting/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection/trustworthy-alerting).
- We did not test Elastic Security detection rules. Check `minimum_license_required` and `enabled_in_license` for each [rule type](https://www.elastic.co/docs/api/kibana/operation/operation-getruletypes) and [connector type](https://www.elastic.co/docs/api/kibana/operation/operation-get-actions-connector-types) in your deployment. The [ECH subscription matrix](https://www.elastic.co/subscriptions/cloud) lists Index starting at Standard and Webhook starting at Gold. [Self-managed Basic](https://www.elastic.co/subscriptions) includes Index but excludes Webhook. Check `enabled_in_config` too. Kibana settings can disable a connector type even when the license permits it.
- Two follow-up tests on local Kibana 9.6.0 measured time to first alert with consecutive checks.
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
  D -. "④ settings suppress it<br/>delay, flapping, snooze" .-> X1
  E -. "⑤ notification path fails" .-> X1
```

| # | Cause | What you see | Where to cover it |
| --- | --- | --- | --- |
| 1 | Data stops | An alert can close, stay open or report missing data, depending on the settings | Check no-data settings and monitor counts for each expected source |
| 2 | Data arrives late | When the rule runs, the values are not there yet | Rule time window, ingest delay monitoring |
| 3 | Rule run fails | The rule list shows Failed, but nobody is notified | Event log watchdog rule |
| 4 | Alert creation is delayed or notifications are suppressed | A rule can wait for consecutive matches, or an open alert can go quiet | Check consecutive runs, flapping, snooze and [maintenance windows](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) |
| 5 | Notification path fails | The alert and action ran, but nothing reached the receiver | Event log watchdog rule, heartbeat rule |

## Test setup

The generator was configured to write `latency_ms` for three hosts every 15 seconds for 40 minutes. The plan below includes the start and excludes the end of each interval. The last write in the saved summary was at T+39.6.

| Time | What happened |
| --- | --- |
| T+0 to 6 | All three hosts normal (around 50 ms) |
| T+6 to 8 | host-a spikes to 400 ms |
| T+9 to 15 | host-b stops sending |
| T+12 to 18 | Delay host-c by four minutes. Values are 400 ms from T+12 until T+16, then at least 50 ms and below 60 ms |
| T+20 to 32 | host-a flips between 400 ms and normal every minute |
| T+34 to 40 | host-a stays at 400 ms |
| After T+40 | The collector stops, so no host sends data |

We scheduled four custom threshold rules to check every minute whether the previous minute’s average `latency_ms` exceeded 200 for each host. The two ES query rules below test missing data and execution failure separately.

Compare scheduled and actual run times. [Classic Alerting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-alerting-production-considerations) schedules recurring checks and separate tasks for actions. If ingestion is prompt but checks start late, inspect the [Task Manager](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-task-manager-scaling-considerations) backlog and scheduling delays. Production deployments require at least one replica of the `.kibana_task_manager` index.

| Rule | Type | Difference |
| --- | --- | --- |
| `lab-ct-recover` | Custom threshold | Recover active alerts when there is no data (`noDataBehavior: recover`) |
| `lab-ct-nodata` | Custom threshold | Raise a no-data alert (`alertOnNoData`) |
| `lab-ct-delay3` | Custom threshold | Recover + alert delay of 3 consecutive runs (`alert_delay.active: 3`) |
| `lab-ct-flapping` | Custom threshold | Recover + per-rule flapping (3 changes in the last 10 runs) |
| `lab-es-gap-host-b` | ES query | Alert when host-b has fewer than 1 document in the last 2 minutes. A deliberately broken webhook is attached |
| `lab-esql-missing-index` | ES query (ES\|QL) | Queries an index that does not exist, so every run fails |

We counted documents written by the Index connector to `lab-alert-notifications`. These receipts cannot tell us whether a webhook succeeded or anyone saw a message. The screenshot shows the Alerts page after the test.

![Observability Alerts page. 15 custom threshold alerts with the lab-5-2 tag. After the collector stopped, the lab-ct-nodata alerts for host-a, host-b and host-c remain Active.](../../../../assets/detection/alerts-table-lab.jpg)

## When there is no data

### Measured

Notifications while host-b was silent (T+9 to 15) and after the collector stopped (after T+40):

| Rule | host-b silent (T+9 to 15) | All ingest stopped (after T+40) |
| --- | --- | --- |
| `lab-ct-recover` | No notification | host-a **recovered** at T+44.0 |
| `lab-ct-nodata` | host-b no data at T+10.1, recovered at T+16.1 | host-a, host-b and host-c no data at T+41.1 |
| `lab-es-gap-host-b` | Active at 07:28:58 UTC, recovered at 07:34:00 UTC | Active at 07:59:57 UTC |
| `lab-ct-delay3` | No notification | host-a recovered at T+41.1 |

The `lab-ct-recover` rule closed the host-a alert after input stopped. The Index connector recorded `recovered` even though the host had supplied no fresh normal sample.

### What to decide

Decide whether missing data should open, keep or close an alert. To find hosts that never reported, compare against a list of expected hosts.

| Situation | Setting I recommend |
| --- | --- |
| Hosts or services are fixed, and missing data is itself an incident | No-data alert (custom threshold `alertOnNoData`) |
| Targets come and go, as with auto scaling | `recover` or do nothing, plus a separate rule that watches the total ingest count |
| ES query and index threshold rules | Filter to an expected target and check for a count below the threshold. [Checking only top groups](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-index-threshold) can omit a missing target entirely |

The [custom threshold rule](https://www.elastic.co/docs/solutions/observability/incident-management/create-custom-threshold-rule) can recover active alerts, flag missing data or leave alerts unchanged. The [Observability release notes](https://www.elastic.co/docs/release-notes/observability) list these options in both 9.4.0 and 9.2.8. If you use `Do nothing` with groups, check the patch version. Releases 9.4.7 and 9.5.4 fixed a problem with keeping grouped alerts active when data stops.

Without grouping, a failed Elasticsearch query can also trigger a no-data alert. Check the run history before diagnosing an ingest outage. Grouped no-data alerts apply to previously observed groups that stop reporting. In an autoscaling environment, a retired host may trigger an alert. Confirm retirement before selecting Mark as untracked in Alerts.

In `lab-ct-nodata` the no-data alert continues the same alert as the threshold alert. After T+40, host-a went from an active 400 ms alert to no data, and stayed open as long as ingest did not come back. Those are the three Active rows in the screenshot.

## Late data

### Measured

For six minutes, the generator held each host-c sample for four minutes. Only the first four minutes contained 400 ms values. The table reports one-minute averages by event time after the data arrived.

| Minute (UTC) | host-c one-minute average (ms) |
| --- | --- |
| 07:29 | 140 |
| 07:30 | 400 |
| 07:31 | 400 |
| 07:32 | 400 |
| 07:33 | 313 |

Yet none of the rules raised a threshold alert for host-c's 400 ms. When the rule looked at "the last minute", the data was not there yet. When it arrived 4 minutes later, that minute was long gone. Only `lab-ct-nodata` raised a host-c no-data alert at T+13.1, which says "no values", not "values too high".

### What to decide

A one-minute event-time window misses a sample that arrives four minutes late. Allow time from when the sample becomes searchable to the next rule check, too.

A [GET by ID](https://www.elastic.co/docs/api/elasticsearch/operation/operation-get) doesn’t establish that a rule could find the document. In [two tests on self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/07f4f57c2e2744aea50cc2f1294e35722654b701/labs/editorial-103/visibility-and-rollover), we disabled automatic refresh. GET returned the document, but a search for the same ID returned zero hits. After a refresh, the search returned one hit. Record when the rule actually ran and when a search of the same indices first found that ID. If you first found it after the check, leave visibility at check time unconfirmed.

- When both fields exist, subtract `@timestamp` from [`event.ingested`](https://www.elastic.co/docs/reference/ecs/ecs-event) to estimate time to the central store. This query covers searchable documents with event times in the past hour. The window excludes the instant exactly one hour ago and includes the current instant. Missing documents and documents without `event.ingested` are outside the denominator. Without the upper bound, a fast clock can put future events in the sample.

```sql
FROM logs-*
| WHERE @timestamp > NOW() - 1 hour AND @timestamp <= NOW() AND event.ingested IS NOT NULL
| EVAL delay_s = DATE_DIFF("second", @timestamp, event.ingested)
| STATS p50 = PERCENTILE(delay_s, 50), p99 = PERCENTILE(delay_s, 99), worst = MAX(delay_s) BY data_stream.dataset
| SORT p99 DESC
```

- The p99 is the 99th percentile of observed delays. Suppose every event becomes searchable at age 50 seconds. A first check at age 60 seconds with a 55-second window misses the event even though the window exceeds p99. Compare delays with [check intervals](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) and test how a wider window changes averages and repeat notifications.
- Sources with long, irregular delays (batch shipping, files carried into an air-gapped network) are a poor fit for real-time threshold rules. Watch the ingest delay itself instead.

### When a search finds the same event twice

We [queried 60 synthetic documents twice in separate Elasticsearch 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/92c332d5ee3831033e163d797d6347004583e1fa/labs/editorial-103/windows-and-turns). We assumed one event per second from second 0 through 59 and a 50-second delay before each became searchable. We stored both times as integers. At seconds 0, 60, 120 and 180, we selected visible events that occurred after the window start and at or before its end.

In both runs, a 55-second window found only the five events from seconds 6 through 10. Widening just the window to 111 seconds found all 60 events. The event from second 10 matched at both 60 and 120 seconds, bringing the total to 61 matches. We ran search queries. To find out whether anyone received two notifications, compare rule executions with receipts.

## Spikes and flapping

### Measured: alert delay

For the spike from T+6 until T+8, the Index connector recorded active for `lab-ct-recover` at 07:24:31, `lab-ct-nodata` at 07:24:34 and `lab-ct-flapping` at 07:24:40 UTC. There was no receipt for `lab-ct-delay3`.
When host-a stayed high from T+34, `lab-ct-delay3` notified at T+37.1, about 3 minutes after the problem started.

Alert delay (`alert_delay.active`) sets how many consecutive evaluations must meet the condition. A count of three requires two more qualifying checks after the first. Measure elapsed time from the actual runs.

### Measured: flapping

Between T+20 and 32 host-a flipped between 400 ms and normal every minute, which would be more than ten status changes in 12 minutes.

| Rule | Notifications in this period | Afterwards |
| --- | --- | --- |
| `lab-ct-recover`, `lab-ct-nodata` | 3 each (active, recovered, active) | No new active entry when the sustained increase began at T+34 |
| `lab-ct-flapping` | 3 | Recovered at T+34.2, active again at T+35.2 |
| `lab-ct-delay3` | 0 | No active receipt for three consecutive matches |

In the test space, Kibana checked for four status changes in the last 20 runs. When alerts repeatedly open and close, flapping detection can [delay recovery](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts) to reduce notifications.
When the sustained increase began at T+34, neither `lab-ct-recover` nor `lab-ct-nodata` produced a new active entry. The destination recorded no recovery between the preceding active entry and T+34. We have no record of how Kibana classified flapping on each run.

For `lab-ct-flapping` we changed two [flapping settings](https://www.elastic.co/docs/explore-analyze/alerting/alerts/create-manage-rules) together. The window dropped from 20 checks to 10 and the change threshold from four to three. We saw an active entry at T+35.2. This comparison cannot isolate the effect of either setting.

### What to decide

| Metric | Setting |
| --- | --- |
| Short spikes are common and only sustained values matter | Alert delay of 2 to 3 |
| Transitions matter, as with repeated restarts | Lowering the threshold within the same window makes flapping easier to trigger. Count transitions separately and vary one setting at a time to compare missed changes and notification volume |
| Most rules | Keep the space default for flapping, and combine "on status change" with a periodic summary |

An alert that stays in flapping state is worth a look in itself. Review flapping alerts on the Alerts page on a regular schedule.

## Rule execution failures

### Measured

`lab-esql-missing-index` queries an index that does not exist, so it failed on every run of the test. The rule list shows Failed, but there was not a single alert or notification.

![The Rules page filtered by lab-. Only lab-esql-missing-index shows Last response Failed and a 0% success rate; the rest show Succeeded. An "Error found in 1 rule" banner is shown at the top.](../../../../assets/detection/rules-list-failed.jpg)

The reason is in the rule execution record, the event log (`.kibana-event-log-*`).

```text
verification_exception: Unknown index [lab-missing-index]
```

The event log recorded 34 failed executions of `lab-esql-missing-index` between 07:19 and 08:10 UTC. Those runs could not evaluate the condition. Leave service health unconfirmed for that interval.

### Watchdog rule

An ES|QL rule over the event log turns failed rules into notifications.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "alerting" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY rule.name
| KEEP rule.name, failures
```

The watchdog checked the last 15 minutes every five minutes with one alert per row (`groupBy: row`). The summary confirms an alert for `lab-esql-missing-index`. Rules sharing a name can merge into one row, and overlapping windows can include the same failure. Check each original rule ID and execution time.

- The event log index is marked technical preview in the Kibana documentation ([Event log index](https://www.elastic.co/docs/explore-analyze/alerting/alerts/event-log-index)). Its fields can change, so check that this watchdog still runs after each upgrade.
- After an edit, check that the watchdog can still read `.kibana-event-log-*`. [Saving a rule in Kibana](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup) on Hosted or self-managed deployments updates its Elasticsearch API key with the editor’s privileges at that time. Serverless uses an Elastic Cloud API key scoped to the editor’s roles. We did not test event log access on Serverless.
- When many rules fail, the watchdog can produce many notifications. Group failures by cause and address them before enabling notifications.

## The notification path

### Measured

The `lab-es-gap-host-b` rule used both Index and Webhook connectors. The destination index recorded active at 07:28:58 UTC. The Webhook connector targeted a nonexistent test address.

```text
error calling webhook, request failed: [ENOTFOUND] getaddrinfo ENOTFOUND lab-unreachable.invalid
```

Between 07:19 and 08:10 UTC we counted 34 successful `lab-es-gap-host-b` executions and six failed webhook executions. The saved totals lack the identifiers needed to link individual attempts. They cannot establish how many attempts were retries or which notifications failed to arrive.

If an incident requires both email and a webhook, are two receipts enough? In [two tests on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/e67fbe457b3685ec73444ee441538ada60b309d6/labs/editorial-103/identity-and-receipts), we queried synthetic receipts for incident X. One receipt per channel and two email receipts both gave us a total of two. The second case left webhook delivery unconfirmed. A third dataset with two email receipts and one webhook receipt confirmed both channels. Investigate the extra email record separately. We didn’t send notifications or reproduce the earlier failures.

### Watchdog rule and heartbeat

Watch action failures the same way.

```sql
FROM .kibana-event-log-*
| WHERE event.provider == "actions" AND event.action == "execute" AND event.outcome == "failure"
| STATS failures = COUNT(*) BY kibana.action.name
| KEEP kibana.action.name, failures
```

In a separate manual test, a failed Webhook call triggered a watchdog alert for `lab-broken-webhook`. We could not verify delivery of that alert to an external destination.

One gap remains. If the watchdog notifications go out through the same chat connector, you cannot learn through that chat that the chat connector is broken. That is what a receiver-side heartbeat is for.

- Send a daily test event with a unique ID independently of production logs. A check for more than zero production records can fail during an ingest outage, leaving you unable to distinguish a missing input from a broken notification path.
- At the destination, check for the expected ID by the deadline. If it is missing, trace the test input, rule execution and connector result in order.
- Where possible, send watchdog notifications over a different path from operational alerts (email and chat, for example).

## Checking before production

Test each condition in an isolated environment before rollout. The table lists expected outcomes.

| Check | How | Expected |
| --- | --- | --- |
| Alerts when the condition is met | Write documents above the threshold into a test index | Notification arrives over the configured path |
| Data stops | Stop ingest for a test target | The no-data behavior you chose. If it is recover, operators know that |
| Data arrives late | Make otherwise identical late inputs searchable just before and just after a check | Identify the run that evaluated each input and record any misses |
| Rule fails | Keep one rule with a deliberately wrong query | The execution-failure watchdog notifies |
| Notification path fails | Trigger a delivery failure on a dedicated test connector | A different channel receives the failure notification |
| Heartbeat | Next day at the set time | Arrives on the receiving side |

As a monthly review, look at rules that never sent a notification (the condition may not match reality, or there may be no data), alerts that have been flapping for a long time, and disabled or snoozed rules that were forgotten.

<span id="how-long-did-a-second-breach-take"></span>

## Time to a second breach

Two local Kibana 9.6.0 rules checked whether the two-minute p95 exceeded 2,000 ms per service every minute. We targeted 153 seconds at 5,000 ms followed by 160 seconds at 100 ms per group, sampling roughly every ten seconds. Time spent on generator requests and interim sampling left 16 and 14 high samples respectively and 16 normal samples each. From the first high sample to the event log’s `new-instance`, one required breach took 58.69 / 37.38 s and two consecutive breaches took 115.83 / 119.65 s. All four alerts recovered.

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

The two services differed by 1.080 seconds in the added delay. The rules ran at slightly different times, so the observed gap was not exactly 60 seconds. External delivery time is excluded. For a late notification, follow the [Key takeaway](#key-takeaway) and check what happened after the alert opened.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [inputs.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/inputs.json) · [events.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/events.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Start tracing a missing notification from the last confirmed stage for that incident.**

If all you have is an event you can find now, start with the ingest team. Compare when it became searchable with the actual run time from the rule owner. You don’t yet know whether an alert opened. If the run is missing, ask the rule owner to investigate. If the alert opened but there’s no receipt, ask the notification owner to trace the dispatch.

The test recorded 34 successful rule runs and six failed webhook attempts. We don’t know whether any attempts were retries, so the number of missing notifications is unknown. Confirm delivery only when you have a matching receipt for every required channel.

</aside>

| Decision | Guide |
| --- | --- |
| No-data behavior | Alert for fixed targets. For changing targets, recover or do nothing and monitor counts separately |
| ES query style rules | Add a separate "count below N" rule |
| Time window | Compare search visibility with the next check and verify that delayed samples are evaluated |
| Alert delay | Only for metrics that matter when sustained. Account for the added delay |
| Flapping | If changes matter, count transitions separately and vary the window and threshold one at a time |
| Rule execution failures | Event log ES\|QL watchdog rule |
| Action failures | Event log ES\|QL watchdog rule, notified over another path |
| The whole notification path | Daily heartbeat, checked on the receiving side |
