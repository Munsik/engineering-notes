---
title: "Reducing false positives in Elasticsearch anomaly detection"
description: "Limit a maintenance exception to the approved host and time window. Check final records for order server incidents during maintenance and batch server incidents outside it."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Noise and exceptions
  order: 5
tags: [anomalies, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

Every week, response times spike on the batch server during maintenance. Last time, the order server slowed down in the same 15 minutes. The on-call engineer wants to skip only the planned spike. How can you still catch the order server incident and a batch server incident after maintenance? Will you review fewer records over the hour? If you clone the job and edit the exception list, will the original job still cover the same hosts?

:::note[Scope]
This guide covers [detector rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules) and [scheduled events](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) on self-managed deployments and Elastic Cloud Hosted running [Elasticsearch](https://www.elastic.co/downloads/elasticsearch) and [Kibana](https://www.elastic.co/downloads/kibana) 9.6.0. Both features are generally available (GA) on Elastic Stack. We did not verify Serverless.

As of December 25, 2026, the [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables list single-metric and multi-metric anomaly detection under Platinum and Enterprise. Self-managed Platinum is closed to new customers.

[Environment and replay instructions for the December 18, 2026 measurements](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96)

:::

[Key takeaway](#key-takeaway)

## Handling noise by type

If you need to keep the [final records from article 04](../04-reading-results/) and pause delivery, start with [notification controls](../../../detection/03-silencing/). To change the analysis or its results, export the job configuration and locate the source of the noise.

| Type | Try first | Where |
| --- | --- | --- |
| Data that never needed analyzing (the collector's own logs, health check requests) | Exclude it with `must_not` in the datafeed query | datafeed |
| An isolated spike | If a single spike can wait, use [Alert delay](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) to require consecutive matches before an alert fires | alert rule |
| You only care about one direction but both are flagged | Directional functions such as `high_*` and `low_*` | detector (at creation) |
| Small changes that are statistically significant but do not matter to the business | Custom rule conditions that set a floor on `actual`, `typical` or `diff_from_typical` | detector rule |
| Expected behavior on specific hosts or processes | Use a filter list to limit the scope of the rule | detector rule |
| Frequent entities dominate the results | `exclude_frequent` (`all`, `none`, `by`, `over`). Do not use it with rare functions. | detector (at creation) |
| Repeated outliers distort the model and affect other results | Use `skip_model_update` to keep those values out of model updates | detector rule |
| Entities with very different behavior are mixed in one population | Split jobs with datafeed queries, or add a `partition` | job design |
| A one-time maintenance exception can cover the entire job | Add a scheduled event to a calendar before analysis | calendar |
| Alerts repeatedly fire and recover, or interim results cause false positives | Consider Flapping Detection for the first case. Turn off Include interim results for the second. | alert rule |

:::caution[Decide separately what to report and what to learn]
With `skip_result` alone, the detector suppresses the matching result and still learns from the value. With `skip_model_update` alone, it leaves that value out of model updates and evaluates results as usual. Both options preserve existing records.
:::

A [search-only test](https://github.com/Munsik/engineering-notes/tree/6c4a0ae51f507f5166fdb469d1111cc998490357/labs/editorial-103/vector-and-exclusions) used four synthetic requests from one minute on self-managed 9.6.0 Basic. Both probe A and user B called `/health`. Excluding that path left only C and D. Excluding requests labeled as probes kept B, C and D, whose origin was unknown. Removing the exclusion restored all four hits in both runs. If the origin label is unreliable, check the source records first. This test covered input selection only.

## Custom rules

Each detector has its own custom rules, called job rules in Kibana. You can change them while the job runs using the [update job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) or Kibana.

| Part | What it does (per the 9.x API) |
| --- | --- |
| `actions` | `skip_result` (the default) creates no result. Unless `skip_model_update` is also set, the model is still updated with that value as usual.<br/>`skip_model_update` keeps the value out of model updates. Unless `skip_result` is also set, results appear as usual. Use it when persistently unusual values distort the model and degrade other results.<br/>If both are set, both apply. |
| `scope` | Selects the time series the rule applies to, using filter lists. `filter_type` is `include` (default) or `exclude`. Only the detector's own `by`, `over` and `partition` fields can be used in a scope. |
| `conditions` | Compares `applies_to` (`actual`, `typical`, `diff_from_typical`, `time`) with `gt`, `gte`, `lt` or `lte`. Multiple conditions are combined with AND. A rule needs at least one scope or condition. |
| Function constraints | The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) limits `lat_long`, `metric`, `rare` and `freq_rare` to `time` conditions. The [rare functions reference](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) rules out all conditions for `rare` and `freq_rare`. Support for `time` on these two functions remains unverified. For these two functions, use scope alone. |

Compare the boundary value with the value from the interval you intend to exclude.

For example, `actual lt 20` matches only values below 20. An actual value of 101 falls outside the rule even if the typical value is low. Exactly 20 also falls outside it. This example illustrates the operator.

### Comparing 15-minute buckets with and without a rule

Predict how many records will score at least 75 after you suppress [one 15-minute spike](../02-bucket-span-and-data/). On Elastic Cloud Hosted 9.6.0, two `high_mean` jobs looked for increases in mean latency over 15-minute intervals. Both processed the same 4,032 synthetic samples. Only one used [`skip_result`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) when the mean (`actual`) exceeded 120 ms. Exactly 120 ms falls outside the rule.

The table compares final `record_score` values for four intervals from 18:00 up to but excluding 19:00 UTC on December 16, 2026. Higher scores indicate behavior the model found more unusual. The means come from the input samples.

| Start (UTC) | Mean latency | Baseline | With rule |
| --- | ---: | ---: | ---: |
| 18:00 | 203.33 ms | 94.89 | No record |
| 18:15 | 56 ms | 25.21 | 94.85 |
| 18:30 | 55 ms | 13.12 | 76.02 |
| 18:45 | 54 ms | 5.38 | 32.00 |

A recount of the [saved results](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/ech-ml.json) gave identical counts in two runs with fresh jobs. Total records fell from four to three, yet the count at or above 75 rose from one to two. At 90 or above, each job had one record, but the time changed from 18:00 to 18:15. We applied both thresholds before rounding. Counting records at or above 90 alone would hide the change in timing.

With a [different local input for host h12](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/local-ml.json), the [generator](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/anomaly-detection/operating-loop/gen_metrics.py) raised latency for 11 samples. At five minutes per sample, that represents 55 minutes. Both runs produced four final records for that hour in the baseline job and none in the job with the rule. The input differed, so the comparison cannot isolate the effect of duration.

On 2026-12-27 we tested the console input formula and the h12 input separately in [two local 9.6.0 Trial environments](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143), reversing job order in the second. In both environments, the console input produced 1 record scoring at least 75 before the rule and 2 afterward. The bucket scoring at least 90 moved from 18:00 to 18:15. For h12, final records fell from 4 to 0 in both environments.

These comparisons did not isolate the cause of the score changes. They did not separate the results by host, so they cannot establish whether another server’s incident would still surface. We did not measure alerts or notifications. [Key takeaway](#key-takeaway)

### Example rules by situation

| Situation | Rule |
| --- | --- |
| CPU iowait moves up and down at very low levels | Condition `actual lt 0.25`, `skip_result` ([Kibana 9.6.0 · `high_mean_cpu_iowait_ecs`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)) |
| Low-information DNS query results | Condition `actual lt 350`, `skip_result` ([Kibana 9.6.0 · `dns_tunneling_ea`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)) |
| A housekeeping process runs now and then | Attach a filter list of process names to the scope, `skip_result` (example from the Elastic Security documentation) |
| Counts fluctuate slightly for an uncommon response code | Condition `actual lt N`, `skip_result` |
| A load-test server produces repeated outliers that affect other results | Attach a filter list with that host to the scope, `skip_result` and `skip_model_update` |
| Collection gaps from decommissioned or long-stopped equipment | Attach a filter list of equipment names to the scope, `skip_result`. Example in [H6 in article 09](../09-manufacturing-aiops/#h6-collection-gaps-mes-host-telemetry-gap) |

This test illustrates the risk of restricting a rule by host alone. Assume the first detector in a test job has no existing rules, uses `host.name` as its `partition_field_name` and computes mean latency over 15 minutes. Suppress means above 120 ms only on `batch-01`. The rule has no time condition. A 15-minute mean above 120 ms on that host still matches after maintenance ends. If approval covers only the maintenance window, do not deploy this rule as written.

```json
PUT _ml/filters/batch-hosts
{ "items": ["batch-01"] }

POST _ml/anomaly_detectors/<job_id>/_update
{
  "detectors": [{
    "detector_index": 0,
    "custom_rules": [{
      "actions": ["skip_result"],
      "scope": { "host.name": { "filter_id": "batch-hosts", "filter_type": "include" } },
      "conditions": [{ "applies_to": "actual", "operator": "gt", "value": 120 }]
    }]
  }]
}
```

Remove `scope` and the rule also suppresses means above 120 ms on the order server. Remove the condition and even low values on the batch server fall within scope. A host field used solely as an influencer cannot serve as the scope.

### When both servers slow down

In a [separate experiment](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/editorial-103/restore-and-scope) on self-managed Elasticsearch 9.6.0 Trial, the jobs analyzed mean latency over 15 minutes for each `host`. Every job received the same 4,032 synthetic readings per host, one every five minutes. From 18:00 up to but excluding 18:15 UTC on December 14, 2025, `batch` and `orders` each averaged 203.33 ms.

Each job processed 8,064 samples. The [post data API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-data) used in this experiment is deprecated.

Without a rule, each host produced one final record. Applying `skip_result` to all means above 120 ms suppressed both. Restricting the same condition to `batch` left one record for `orders`. Both runs gave the same result. The order server scored 97.34, as it did without the rule. The [records request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) used `exclude_interim=true` to retrieve final records. Notification delivery remains unverified. [Key takeaway](#key-takeaway)

### A batch incident after maintenance

In a [separate test](https://github.com/Munsik/engineering-notes/tree/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143) we scheduled batch maintenance and an order incident at 18:00 UTC on 2026-12-16, followed by a batch incident alone at 20:00. Unexpectedly, both environments also returned a record for the order server at 20:00 with a mean of 56.33 ms. Checking timestamps alone could make you think the job had recorded the batch incident.

We moved the second incident to 21:00 and [specified the events to check](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/PLAN.md) before testing on two fresh nodes. Each job processed 4,032 samples per host, 8,064 in total. For [run 1](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/follow1.jsonl) and [run 2](https://github.com/Munsik/engineering-notes/blob/006509778ac489433ee2eb3b1d922268e236143b/labs/repeat-96/exceptions143/follow2.jsonl), we matched final records to the three events by host and bucket start. The table shows the same results for both runs.

| Exception | Batch maintenance at 18:00 | Order incident at 18:00 | Batch incident at 21:00 |
| --- | --- | --- | --- |
| None | Present | Present | Present |
| 15-minute mean above 120 ms | Absent | Absent | Absent |
| Same condition, batch server only | Absent | Present | Absent |
| Batch server only, from 18:00 up to but excluding 18:15 | Absent | Present | Present |

Before approving an exception, check both the other host during maintenance and the same host outside maintenance. Under the final rule, the order incident at 18:00 scored 97.34 and the batch incident at 21:00 scored 91.69. The unrounded scores agreed across runs. We configured rules before opening the jobs and did not test live changes or notification delivery.

### Checking filter lists when you clone a job

In the [article 10 test](../10-operating-loop/#when-does-a-change-take-effect), earlier records for `h07` remained after a filter or rule changed while the jobs were open. In [both local runs](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local), only the job without an exception had `h07` records at 02:00 and 02:15 KST on December 27. The first bucket affected by the change remains unknown. Keep the original job and use separate test jobs to replay historical data.

[Multiple jobs can use the same filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter). Suppose you start with two test jobs that exempt only `batch`. Both hosts average 203.33 ms in the same 15-minute interval as above. Both jobs use `include` on `host` and apply `skip_result` to means above 120 ms. If someone accidentally [adds `orders` to the proposed list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter) before replay, will the baseline rule also match the order server incident?

| Example filter IDs | Hosts matching the baseline rule | Hosts matching the proposed rule |
| --- | --- | --- |
| Both use `batch-control` | `batch`, `orders` | `batch`, `orders` |
| Baseline uses `batch-control`, proposed rule uses `batch-test` | `batch` | `batch`, `orders` |

[On each of two Elasticsearch 9.6.0 Trial nodes](https://github.com/Munsik/engineering-notes/tree/e1a0c2ebab12df489f5a86caf045e8208e8ce30e/labs/editorial-103/index-and-filter), we created one baseline job and two variants. We added `orders` to one list at a time, read the job configurations and filter contents, then removed it. In both runs, only the shared edit put `orders` on the baseline list. After each removal, both lists contained only `batch`. We left the jobs closed. The table shows which hosts the settings would exempt. We did not measure when a running job would pick up the change or how scores would change.

Withdraw the proposed change in both cases because it would also suppress the order server result. In the first row, the baseline scope changed too. Even if both jobs miss the order record, you cannot conclude that the original rule missed the incident.

Before editing, check `filter_id` and `filter_type` under the detector’s `custom_rules` → `scope` → `host` in the [job configuration](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-jobs). [Look up each filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-filters) and save its `items` with the configuration. The job lookup requires the `monitor_ml` cluster privilege and the filter lookup requires `manage_ml`. Defer the comparison if you cannot verify the lists. [Key takeaway](#key-takeaway)

## Calendars and scheduled events

If one job monitors both servers, excluding the entire maintenance window can hide an order server incident. For one-time maintenance, register the event before analysis only if the same exception is acceptable for every detector in each linked job. Earlier results stay unchanged. The model can learn weekly patterns, so check whether it still flags routine maintenance. Long or frequent events can slow learning or hide other anomalies.

The [scheduled events API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events) defaults both `skip_result` and `skip_model_update` to `true`. The job skips individual anomaly records and model updates. A [bucket summary](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) still appears with a score of zero. That zero cannot rule out an incident. Importing a recurring iCalendar (`.ics`) event adds only its first occurrence.

If the request to add a maintenance window times out, check the calendar for the approved times and description and note the event IDs before retrying. In [two runs on self-managed 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/64bca689a76b09db6bde3cb919f59162239f684b/labs/editorial-103/calendar-retry-and-direction), we submitted the same December 1 maintenance window (01:00–03:00 UTC) twice per run. Each run produced two distinct IDs. Deleting both test events left the calendar empty. No jobs were attached, so we cannot tell whether the duplicate affected scoring.

Replace the example group and dates with a test group and a UTC interval the jobs have yet to analyze.

```json
PUT _ml/calendars/planned-maintenance
{ "description": "Planned maintenance" }

PUT _ml/calendars/planned-maintenance/jobs/web-jobs

POST _ml/calendars/planned-maintenance/events
{
  "events": [
    { "description": "DB maintenance", "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}
```

Even when you add maintenance to the calendar for the [job group in article 09](../09-manufacturing-aiops/#planned-downtime-calendar), existing anomalies remain.

Record the jobs and dates covered by each calendar. For each filter, record its items and the jobs that use it.

## DST

A daylight saving time (DST) calendar creates `force_time_shift` events for the time zone where the data originates. If regions follow different clock changes, consider separate jobs per time zone and route data with datafeed queries.

Korea has no DST, so if you only look at data from Korea there is nothing to do. Consider it when you include data from offices abroad, or when you analyze the time of day itself, as in [logins at unusual times](../07-scenarios/#logins-at-unusual-times).

## Restoring and rerunning models

| Method | When to use | Retroactive? Watch out for |
| --- | --- | --- |
| Custom rule | Skip results or model updates under specific conditions | Applies only to future results. Past anomalies stay |
| Calendar event | Exclude a period known in advance | Must be added before the period is analyzed |
| Model snapshot revert | Roll back a model affected by a one-time event to an earlier point | [With the API, close the job first](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-reverting-model-snapshot). The default `delete_intervening_results` is false. Replaying that interval requires deleting intervening results |
| Job reset | Retrain from scratch with the same settings | Close the job first. This deletes results and model state |
| Clone and rerun | Retrain with changed settings (including adding detectors or changing the bucket span) | Needs the training period again. Run it after the rules are settled |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before excluding a single value, always check whether other anomalies in the same interval still appear in the final records.**

First, save both jobs’ filter IDs and items. Give the proposed rule its own list. If the shared list has changed, restore the original list for the baseline. Replay identical input. For each job and detector, match the host and bucket start against the incident log and record scores and omissions.

In the test, suppressing all 15-minute averages above 120 ms hid the simultaneous order incident. Applying that condition only to the batch server from 18:00 up to but excluding 18:15 preserved both the 18:00 order incident and the 21:00 batch incident.

Withdraw the change if it exempts the order server or loses an incident the baseline caught. Defer adoption if you cannot restore the original scope, the baseline missed an incident, or you could not test one outside maintenance.

</aside>

Use [article 06](../06-operations/) to compare these records with alert rule executions. Verify delivery separately.

## References

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Add scheduled events to the calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Daylight saving time calendars](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-dst-calendars)
- [Manage seasonal time changes smoothly in Elasticsearch (Elastic Blog)](https://www.elastic.co/blog/daylight-saving-time-calendar-elasticsearch)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
- [Run a job, calendars and scheduled events](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Create a filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-filter)
- [Add a job to a calendar](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Anomaly detection alerts](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Revert a model snapshot](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot)
- [Reset a job](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job)
