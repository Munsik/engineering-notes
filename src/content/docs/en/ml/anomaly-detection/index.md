---
title: Anomaly Detection in Production
description: The decisions needed to run Elasticsearch ML anomaly detection in production, in order from job design to reading results, handling noise and day-to-day operations.
translatedFrom: 4dd4fd9f45f9c9f13b7f24724033ead92a26dabf
sidebar:
  label: Overview
  order: 0
---

Running an anomaly detection job is much harder than creating one.
The handful of values you choose at creation decide detection quality, detection delay and memory usage all at once, and a poor choice often shows up only after the job is in production. Many of those values cannot be changed after the job is created.

This collection starts with whether anomaly detection fits the problem at all, then covers how to split jobs and detectors, how to read result scores, how to handle noise and exceptions, how to validate before turning on alerts, and what to watch in production.
It also includes scenarios that analyze the actual configuration of the jobs Elastic ships with Kibana, and a lab you can run directly in Dev Tools.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Where behavior differs by version or deployment type (Elastic Cloud Serverless and others), the text says so.
- The official documentation and API reference were rechecked in November 2026. Kibana's prebuilt job configurations come from the main branch of [elastic/kibana](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules) on GitHub.
- Statements taken from the official documentation link to their source. Judgments and recommendations without a source come from my field experience, and anything not yet verified is marked "(unverified)". Statements checked against source code or by running them name that evidence.
- Each article also states its own scope at the top.
:::

## Contents

| # | Topic | Covers |
| --- | --- | --- |
| 01 | [Job design](01-job-design/) | Problems that suit anomaly detection and ones that do not, job components, how the wizards differ, one detector or several, `partition` / `by` / `over`, influencers |
| 02 | [Bucket span and data preparation](02-bucket-span-and-data/) | Decide whether to test a shorter span or a longer query delay when a spike goes missing |
| 03 | [Memory and scale](03-memory-and-scale/) | Use distinct host counts to estimate memory, then check job stats and assignment before changing limits |
| 04 | Comparing initial and current scores for the same record, checking interim results and reading jobs with multiple detectors | Bucket / record / influencer scores, how scores are calculated and renormalized, reading jobs with several detectors |
| 05 | [Noise and exceptions](05-noise-and-exceptions/) | Compare incident logs and final scores before and after a batch host rule or a calendar event |
| 06 | [Operations checklist](06-operations/) | Validating with historical data before turning on alerts, alert rules and job health rules, viewing jobs together, datafeed operations, failure handling, limitations |
| 07 | [12 practical scenarios](07-scenarios/) | Detector layouts and noise handling in Elastic's prebuilt jobs |
| 08 | [Hands-on lab](08-hands-on-lab/) | Building three jobs and one advanced job on Kibana sample data and comparing them |
| 09 | [Use case: factory AIOps](09-manufacturing-aiops/) | Designing 13 jobs on MES logs, APM and host metrics, `trace.id` influencers, and calling a Workflow from the alert for AI analysis and human approval |
| 10 | [Operating loop](10-operating-loop/) | A triage table, where to record verdicts so you can count them, when custom rule and filter list changes take effect, ES\|QL metrics for the effect, a quarterly review |
| 11 | [Many jobs](11-many-jobs/) | Open jobs per node and memory limits, measurements from opening more and more jobs, the memory difference when combining with partitions, syncing API-created jobs into Kibana, upgrade mode |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| Should I use anomaly detection instead of threshold alerts? | If the normal range can be stated as a number, or a regulation requires a fixed threshold, a threshold rule is better. Anomaly detection fits when normal values change by time of day, when there are too many entities, or when you cannot define in advance what is abnormal. Many setups use both. | [01](01-job-design/#when-anomaly-detection-is-the-right-tool) |
| One detector or several? | Metrics that look at the same data at the same bucket span and are investigated with the same entities and influencers can share one job. If any of bucket span, datafeed, aggregation, forecast or alert policy has to differ, split the jobs. | [01](01-job-design/#one-detector-or-several) |
| How is an advanced job different from a multi-metric job? | Both can have several detectors. The multi-metric wizard applies one split field to every detector the same way, while the advanced wizard sets `by`, `over` and `partition` per detector. | [01](01-job-design/#job-types-and-wizards) |
| How do `partition`, `by` and `over` differ? | `partition` gives each value a completely separate baseline, `by` compares each value with its own history, and `over` compares each entity with the population’s typical behavior learned over time. | [01](01-job-design/#partition-by-over) |
| What are bucket, record and influencer scores? | A bucket score summarizes the whole job for that time period, a record score is the anomaly for one detector and entity, and an influencer score is an entity's contribution across detectors. All three range from 0 to 100. | [04](04-reading-results/) |
| Was yesterday’s response a mistake if the score is lower today? | Match the job, detector, time and entity. Check the score and rule settings saved at the time. If those records are missing, leave the decision open. | [04](04-reading-results/) |
| What if noise gets mixed in? | Sort out the cause first. Leaving data out in the datafeed query, removing only results with a custom rule, and keeping values out of model training are different fixes. | [05](05-noise-and-exceptions/) |
| Can I add exceptions while a job is running? | Changing a custom rule on an open job leaves existing results in place. Clone the job and replay the same interval to compare. | [05](05-noise-and-exceptions/) |
| When should I turn on alerts? | After the training period, once a run on historical data shows that the job catches known incidents and that the alert volume is manageable. | [06](06-operations/#validate-before-turning-on-alerts) |
| Can investigation and decisions after an alert be automated? | The alert rule can call a Workflow that collects evidence, classifies it with AI, and then gets an operator's decision before follow-up actions. | [09](09-manufacturing-aiops/#from-alert-to-workflow-ai-analysis-and-human-judgment) |
| Alerts pile up and nobody looks at them | The verdicts never go back into the jobs. Set priorities and owners, record verdicts where you can count them, and turn repeated false positives into custom rules and filter lists. | [10](10-operating-loop/) |
| When does a custom rule change take effect on a running job? | Even on an open job, it takes effect from the next bucket. Results already written stay as they are. | [10](10-operating-loop/#when-does-a-change-take-effect) |
| How should ML nodes be sized for hundreds of jobs? | Compare job counts with the configured limit on each node and check memory. If job slots run out, test additional nodes or partitioning. Allow for a node failure. | [11](11-many-jobs/) |
| Jobs created through the API do not show up in Kibana | Check permissions and job visibility in the intended space. Preview any missing saved objects with `simulate=true` before deciding whether to trigger sync. | [11](11-many-jobs/#jobs-created-through-the-api-do-not-show-up-in-kibana-right-away) |
| What must not be skipped in production? | Training period, model memory, late-arriving data, a pair of alert rule and job health rule, event and DST calendars, and results and snapshot retention. | [06](06-operations/) |

## Reading order

If you are new to this, I recommend reading from 01 in order. Decisions made early narrow the choices later on.
If you are here because of noise or failures in jobs already running, start with 05 and 06 and go back to earlier articles only as needed.
If you want to see how it applies to a real environment first, read 09 and follow its links back to the earlier articles.
If your jobs are already running in production, you can start with 10 and 11.

Which anomalies warrant a response? For one job, record the observation, score at review time, rule threshold and action taken. Close the review by stating what would make you change the rule or keep it.
