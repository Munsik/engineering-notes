---
title: "Reducing false positives in Elasticsearch anomaly detection"
description: "Consider rules and filter lists for recurring exceptions and calendars for scheduled maintenance. Check the effects on results and model updates separately."
translatedFrom: d1f7bb19e59caeaf51978ed3d9bd9c6ec9fa372b
sidebar:
  label: 05. Noise and exceptions
  order: 5
---

Every week, response times spike on a batch server during maintenance. Last time, the order server slowed down in the same 15 minutes. If you suppress the batch spike, will you still see the slowdown? How many records will need review over the hour?

:::note[Scope]
Elasticsearch and Kibana 9.x on self-managed deployments and Elastic Cloud Hosted. As of December 22, 2026, the [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables list single-metric and multi-metric anomaly detection under Platinum and Enterprise. Self-managed Platinum is closed to new customers.

[Environment and replay instructions for the December 18, 2026 measurements](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96)

:::

[Key takeaway](#key-takeaway)

## Handling noise by type

If you need to keep the [final records from article 04](../04-reading-results/) and pause delivery, start with [notification controls](../../../detection/03-silencing/). To change the analysis or its results, export the job configuration and locate the source of the noise.

| Type | Try first | Where |
| --- | --- | --- |
| Data that never needed analyzing (the collector's own logs, health check requests) | Exclude it with `must_not` in the datafeed query | datafeed |
| A spike that happens once and goes away | If a single spike can wait, use Alert delay to require consecutive matches before an alert fires | alert rule |
| You only care about one direction but both are flagged | Directional functions such as `high_*` and `low_*` | detector (at creation) |
| Small changes that are statistically significant but do not matter to the business | Custom rule conditions that set a floor on `actual`, `typical` or `diff_from_typical` | detector rule |
| Entities known to behave oddly (batch servers, crawlers, admin tools) | Filter list plus custom rule scope | detector rule |
| Entities that always appear frequently take over the results | `exclude_frequent` (`all`, `none`, `by`, `over`). Not for rare functions. | detector (at creation) |
| Persistently unusual values keep distorting the model | The `skip_model_update` action. The API documentation describes exactly this use. | detector rule |
| Entities with very different behavior are mixed in one population | Split jobs with datafeed queries, or add a `partition` | job design |
| Events known in advance (maintenance, promotions) | Add scheduled events to a calendar | calendar |
| Alerts keep flipping on and off, or false positives come from provisional results | Flapping Detection, and turn off Include interim results | alert rule |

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
| Function constraints | The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) limits `lat_long`, `metric`, `rare` and `freq_rare` to `time` conditions. The [rare functions reference](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) rules out all conditions for `rare` and `freq_rare`. Support for `time` on these two functions remains unverified. Use scope alone for these examples. |

In Kibana’s Anomalies table, open Actions → Configure job rules for a row. Would the condition in the screenshot match the selected anomaly?

![The Edit job rule screen, with Skip result and Skip model update checkboxes and the condition "WHEN actual IS LESS THAN 20".](../../../../../assets/ml-ad/job-rule.jpg)

The selected anomaly has an `actual` value of 101 and a `typical` value of 1.17. The condition checks whether the actual value is below 20. Neither 101 nor exactly 20 qualifies for suppression. The screenshot shows the rule editor. It gives no evidence that anyone saved the rule or reran the analysis.

### Comparing 15-minute buckets with and without a rule

Predict how many records will score at least 75 after you suppress [one 15-minute spike](../02-bucket-span-and-data/). On Elastic Cloud Hosted 9.6.0, two `high_mean` jobs looked for increases in mean latency over 15-minute intervals. Both processed the same 4,032 synthetic samples. Only one used [`skip_result`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) when the mean (`actual`) exceeded 120 ms. Exactly 120 ms falls outside the rule.

The table compares final `record_score` values for four intervals from 18:00 up to but excluding 19:00 UTC on December 16, 2026. Higher scores indicate behavior the model found more unusual. The means come from the input samples.

| Start (UTC) | Mean latency | Baseline | With rule |
| --- | ---: | ---: | ---: |
| 18:00 | 203.33 ms | 94.89 | No record |
| 18:15 | 56 ms | 25.21 | 94.85 |
| 18:30 | 55 ms | 13.12 | 76.02 |
| 18:45 | 54 ms | 5.38 | 32.00 |

A recount of the [saved results](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/ech-ml.json) gave identical counts in two runs with fresh jobs. Total records fell from four to three, yet the count at or above 75 rose from one to two. At 90 or above, each job had one record, but the time changed from 18:00 to 18:15. Both thresholds are for comparison.

With a [different local input for host h12](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/repeat-96/local-ml.json), latency stayed high for 55 minutes. Both runs produced four final records for that hour in the baseline job and none in the job with the rule. The input differed, so the comparison cannot isolate the effect of duration.

The test did not isolate the cause of the score changes. The input had no host field, so it cannot show whether another host's incident would still surface. The test did not measure alerts or notifications. [Key takeaway](#key-takeaway)

### Example rules by situation

| Situation | Rule |
| --- | --- |
| CPU iowait moves up and down at very low levels | Condition `actual lt 0.25`, `skip_result` ([Kibana 9.6.0 · `high_mean_cpu_iowait_ecs`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)) |
| Low-information DNS query results | Condition `actual lt 350`, `skip_result` ([Kibana 9.6.0 · `dns_tunneling_ea`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)) |
| A housekeeping process runs now and then | Attach a filter list of process names to the scope, `skip_result` (example from the Elastic Security documentation) |
| Low-volume response codes wobble a little | Condition `actual lt N`, `skip_result` |
| A load-test server always looks unusual and muddies other results | Attach a filter list with that host to the scope, `skip_result` and `skip_model_update` |
| Collection gaps from decommissioned or long-stopped equipment | Attach a filter list of equipment names to the scope, `skip_result`. Example in [H6 in article 09](../09-manufacturing-aiops/#h6-collection-gaps-mes-host-telemetry-gap) |

The following two-host example is a proposed test. Assume the first detector in a test job has no existing rules, uses `host.name` as its `partition_field_name` and computes mean latency over 15 minutes. Suppress means above 120 ms only on `batch-01`. A real incident on that host could also match.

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

In a [separate experiment](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/editorial-103/restore-and-scope) on self-managed Elasticsearch 9.6.0 Trial, we analyzed mean latency over 15 minutes for each `host`. Every job received the same 4,032 synthetic readings per host, one every five minutes. From 18:00 up to but excluding 18:15 UTC on December 14, 2025, `batch` and `orders` each averaged 203.33 ms.

Without a rule, each host produced one final record. Applying `skip_result` to all means above 120 ms suppressed both. Restricting the same condition to `batch` left one record for `orders`. Both runs gave the same result. The order server scored 97.34, as it did without the rule. We did not verify notification delivery.

In the [article 10 test](../10-operating-loop/#when-does-a-change-take-effect), changing a rule or filter list on an open job affected buckets processed after the change. To compare historical results, keep the original job and replay the data in a clone.

## Calendars and scheduled events

For one-off maintenance, register the event before analysis if the same exception is acceptable for every detector in each linked job. Earlier results stay unchanged. For weekly maintenance, first check whether past runs keep flagging the pattern. Long or frequent events can slow learning or hide other anomalies.

The [scheduled events API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events) defaults both `skip_result` and `skip_model_update` to `true`. The job skips individual anomaly records and model updates. A [bucket summary](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) still appears with a score of zero. That zero cannot rule out an incident. Importing a recurring iCalendar (`.ics`) event adds only its first occurrence.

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

In Kibana, manage Calendars, DST Calendars and Filter Lists under Machine Learning → Anomaly Detection → Settings.

![The Anomaly Detection Settings screen, with the Calendars, DST Calendars and Filter Lists panels side by side.](../../../../../assets/ml-ad/settings.jpg)

## DST

A daylight saving time (DST) calendar creates `force_time_shift` events for the time zone where the data originates. If regions follow different clock changes, consider separate jobs per time zone and route data with datafeed queries.

Korea has no DST, so if you only look at data from Korea there is nothing to do. Consider it when you include data from offices abroad, or when you analyze the time of day itself, as in [logins at unusual times](../07-scenarios/#logins-at-unusual-times).

## Restoring and rerunning models

| Method | When to use | Retroactive? Watch out for |
| --- | --- | --- |
| Custom rule | Skip results or model updates under specific conditions | Applies only to future results. Past anomalies stay |
| Calendar event | Exclude a period known in advance | Must be added before the period is analyzed |
| Model snapshot revert | Roll back a model damaged by a one-off event to an earlier point | Run with the job closed. The default `delete_intervening_results` is false. Replaying that interval requires deleting intervening results |
| Job reset | Retrain from scratch with the same settings | Close the job first. This deletes results and model state |
| Clone and rerun | Retrain with changed settings (including adding detectors or changing the bucket span) | Needs the training period again. Run it after the rules are settled |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before you adopt an exception for the batch server, verify that the job still detects the order server incident in the same window.**

In the synthetic test, both servers averaged over 120 ms for 15 minutes. Suppressing results by latency alone hid both records. Restricting the rule to the batch server kept the order server record visible.

As the on-call engineer, replay the same input with and without the exception and compare both runs against the order incident log. Record final scores and misses by job, detector and host before, during and after maintenance. Withdraw the exception if it hides the incident. If the baseline missed it too, defer the change. Choose a default calendar event if all linked jobs should skip both anomaly records and learning throughout that window.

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
