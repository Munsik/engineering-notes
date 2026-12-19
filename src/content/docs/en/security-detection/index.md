---
title: Security detection engineering
description: Choose the behaviors to detect, identify logs that distinguish them from ordinary work and design SIEM rules. Change conditions and see which cases become false positives or false negatives.
translatedFrom: ef89dcfed699dfb8b164178faf425e48b0d481d9
sidebar:
  label: Overview
  order: 0
---

“Alert us when someone downloads a lot of customer data.” Before choosing a threshold, ask who may send which data to which destinations. That tells you how to distinguish an approved bulk export from a small unauthorized transfer.

## Reading order

| Article | What you can try |
| --- | --- |
| [01. What should we detect?](01-what-to-detect/) | Design detections for an external intrusion, insider data loss and an AI agent exceeding its authority. |
| [02. Does a longer attack path mean greater risk?](02-path-length/) | [Choose between a scheduled report with four handoffs and a payroll read with just one.](02-path-length/#decision-03) |
| [04. When should you correlate events instead of using one alert?](04-event-link/) | [Separate a confirmed violation from a sequence that needs two records.](04-event-link/#decision-08) |

- [Exercise 1 · Triage](01-what-to-detect/#triage-lab) distinguishes a blocked attempt from an approval mismatch or an unavailable approval record.
- [Exercise 2 · Rule comparison](01-what-to-detect/#rule-lab) lets you change one condition at a time and inspect the records you missed across the same 20 cases.

Both exercises in the first article run in the browser with synthetic data. No login or cluster is required. See the [reproduction code and results](https://github.com/Munsik/engineering-notes/tree/main/labs/security-detection).

## Common questions

### Can I start with prebuilt rules?

Choose a workflow and a behavior first. If a rule already covers it, check that the required fields arrive. Replay one approved action and one violation. Use the results to narrow exceptions or decide whether you need a new rule.

### Where do access control and alert delivery fit?

[Security and access control](../access/) covers who can read the data and which audit records to keep. [Alerting design](../detection/) covers ingestion and rule execution checks when no alerts arrive.
