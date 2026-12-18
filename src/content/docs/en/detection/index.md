---
title: Alerting design
description: How to design Kibana alerting rules so that silence can be trusted. Missing data, rule execution failures, broken notification paths, spikes and flapping are each handled with rule settings or a watchdog rule.
translatedFrom: ace4fadbb9f2bf790c24078f42587d637fbb8745
sidebar:
  label: Overview
  order: 0
---

An alert that never arrives is more dangerous than a noisy one. From the outside you cannot tell whether things are quiet because nothing is wrong, or because the data stopped or the rule stopped running.
This series covers how to tell those apart when you put Kibana alerting rules into production. For SIEM use cases and hands-on rule comparisons, see [Security detection engineering](../security-detection/).

:::note[Scope]
- Elasticsearch and Kibana 9.x. Each article states its version and test environment at the top.
- Kibana has Classic Alerting, which most deployments use today, and Universal Alerting, which became GA in 9.6. Article 01 is about Classic Alerting. Article 02 covers what behaves differently when you move Classic rules to Universal Alerting, and article 03 covers the ways to pause notifications in Universal Alerting. On Elastic Cloud Hosted 9.6.0 on December 14, 2026, the Universal Alerting advanced setting (`alerting:v2:enabled`) was on by default.
- Test code and results are in [`labs/detection/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection) in the repository.
:::

## Contents

| # | Topic | What it covers |
| --- | --- | --- |
| 01 | [Silence you can trust](01-trustworthy-alerting/) | Five causes of silence, no-data handling, late data, alert delay and flapping, watchdog rules for rule and connector failures, and a pre-production check list |
| 02 | [Moving to Universal Alerting](02-universal-alerting/) | Classic versus Universal Alerting, pending and recovering, groups whose data stops, notifications lost between action policies and workflows, signal rules, and a migration order |
| 03 | [Pausing notifications](03-silencing/) | What acknowledge, resolve, alert snooze, action policy snooze and maintenance windows each stop and when notifications resume, alerts that open and close inside a maintenance window, and finding forgotten pauses |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| Will a threshold rule tell me when ingest stops? | Not by default. The custom threshold rule lets you choose the no-data behavior from 9.4. For an ES query rule you build a separate "count below N" rule. | [01](01-trustworthy-alerting/#when-there-is-no-data) |
| What if data arrives a few minutes late? | A rule that looks at a short time window never sees the late values. Use a window longer than the delay, or watch ingest delay itself. | [01](01-trustworthy-alerting/#late-data) |
| How do I stop short spikes from alerting? | Use alert delay so the condition must hold for several runs in a row. | [01](01-trustworthy-alerting/#spikes-and-flapping) |
| A rule fails and nobody notices | Rule runs are recorded in the event log. Add a rule that looks for failed runs. | [01](01-trustworthy-alerting/#rule-execution-failures) |
| How do I find out the chat integration is broken? | Send a heartbeat alert at a fixed time every day and check on the receiving side that it arrived. | [01](01-trustworthy-alerting/#the-notification-path) |
| Can I move a Classic rule to Universal Alerting directly? | I did not find a conversion feature in the 9.6 documentation. Rewrite the rule in ES\|QL and run it next to the Classic rule to compare. | [02](02-universal-alerting/#migration-order) |
| A Universal Alerting alert is open but no notification arrived | Check Failed and Throttled in the alert's Policy history. For alerts no policy picked up, check `unmatched` in the event log. | [02](02-universal-alerting/#notifications-action-policies-and-workflows) |
| What should I use to pause notifications during a deployment? | For work with a known start and end, use a maintenance window scoped with KQL. Alerts still open when it ends are notified right away, but the recovery notification for an alert that opened and closed inside the window went out during the window. | [03](03-silencing/#alerts-that-open-and-close-inside-a-maintenance-window) |
| How do I find an acknowledge or snooze that someone forgot to lift? | Acks and alert snoozes are recorded in `.alert-actions`, so find them with ES\|QL. An action policy snooze leaves no record, so read `snoozed_until` on the policy. | [03](03-silencing/#finding-forgotten-pauses) |
