---
title: Alerting design
description: How to design Kibana alerting rules so that silence can be trusted. Missing data, rule execution failures, broken notification paths, spikes and flapping are each handled with rule settings or a watchdog rule.
translatedFrom: 5d7eab95c07bf589155b0f575dac9d2492d09145
sidebar:
  label: Overview
  order: 0
---

An alert that never arrives is more dangerous than a noisy one. From the outside you cannot tell whether things are quiet because nothing is wrong, or because the data stopped or the rule stopped running.
This collection covers how to tell those apart when you put Kibana alerting rules into production. It does not cover detection rule design in Elastic Security.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Each article states its version and test environment at the top.
- Kibana has Classic Alerting, which most deployments use today, and Universal Alerting, which became GA in 9.6. Article 01 is about Classic Alerting. Universal Alerting gets its own article. On Elastic Cloud Hosted 9.6.0 on December 14, 2026, the Universal Alerting advanced setting (`alerting:v2:enabled`) was on by default.
- Test code and results are in [`labs/detection/`](https://github.com/Munsik/engineering-notes/tree/main/labs/detection) in the repository.
:::

## Contents

| # | Topic | What it covers |
| --- | --- | --- |
| 01 | [Silence you can trust](01-trustworthy-alerting/) | Five causes of silence, no-data handling, late data, alert delay and flapping, watchdog rules for rule and connector failures, and a pre-production check list |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| Will a threshold rule tell me when ingest stops? | Not by default. The custom threshold rule lets you choose the no-data behavior from 9.4. For an ES query rule you build a separate "count below N" rule. | [01](01-trustworthy-alerting/#when-there-is-no-data) |
| What if data arrives a few minutes late? | A rule that looks at a short time window never sees the late values. Use a window longer than the delay, or watch ingest delay itself. | [01](01-trustworthy-alerting/#late-data) |
| How do I stop short spikes from alerting? | Use alert delay so the condition must hold for several runs in a row. | [01](01-trustworthy-alerting/#spikes-and-flapping) |
| A rule fails and nobody notices | Rule runs are recorded in the event log. Add a rule that looks for failed runs. | [01](01-trustworthy-alerting/#rule-execution-failures) |
| How do I find out the chat integration is broken? | Send a heartbeat alert at a fixed time every day and check on the receiving side that it arrived. | [01](01-trustworthy-alerting/#the-notification-path) |
