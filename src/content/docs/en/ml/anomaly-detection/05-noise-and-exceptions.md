---
title: "Reducing false positives in Elasticsearch anomaly detection"
description: "Consider rules and filter lists for recurring exceptions and calendars for scheduled maintenance. Check the effects on results and model updates separately."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 05. Noise and exceptions
  order: 5
---

A maintenance window recurs every week. One host also produces high values on ordinary days. If you apply the same exception to both, what happens to unrelated incidents and future learning?

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation and API reference were rechecked in November 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Export the target job and compare its rules with the examples before applying an exception. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Handling noise by type

People tend to lump everything together as noise, but the causes differ. Once you sort out the cause, the fix usually follows.
The algorithm itself is built to tolerate some missing values and noise. The methods below are what operators add on top of that.

| Type | Try first | Where |
| --- | --- | --- |
| Data that never needed analyzing (the collector's own logs, health check requests) | Exclude it with `must_not` in the datafeed query | datafeed |
| A spike that happens once and goes away | The algorithm already scores long anomalies higher. Alert only above the threshold (default 75) and use Alert delay so it fires only after N consecutive matches | alert rule |
| You only care about one direction but both are flagged | Directional functions such as `high_*` and `low_*` | detector (at creation) |
| Small changes that are statistically significant but do not matter to the business | Custom rule conditions that set a floor on `actual`, `typical` or `diff_from_typical` | detector rule |
| Entities known to behave oddly (batch servers, crawlers, admin tools) | Filter list plus custom rule scope | detector rule |
| Entities that always appear frequently take over the results | `exclude_frequent` (`all`, `none`, `by`, `over`). Not for rare functions. | detector (at creation) |
| Persistently unusual values keep distorting the model | The `skip_model_update` action. The API documentation describes exactly this use. | detector rule |
| Entities with very different behavior are mixed in one population | Split jobs with datafeed queries, or add a `partition` | job design |
| Events known in advance (maintenance, promotions) | Add scheduled events to a calendar | calendar |
| Alerts keep flipping on and off, or false positives come from provisional results | Flapping Detection, and turn off Include interim results | alert rule |

:::caution["Don't want to see it" is not the same as "shouldn't learn from it"]
Noise affects model training, not just the results screen.
`skip_result` removes only the result and still feeds the value into the model. `skip_model_update` does the opposite: the result stays, but the value is kept out of the model.
Decide which one you need first.
:::

## Custom rules

A custom rule (a job rule in Kibana) makes the detector take a specified action instead of its usual behavior when a condition is met.
Rules are attached per detector. They are also one of the few detector settings that can be changed while the job runs, through the update API or Kibana.

| Part | What it does (per the 9.x API) |
| --- | --- |
| `actions` | `skip_result` (the default) creates no result. Unless `skip_model_update` is also set, the model is still updated with that value as usual.<br/>`skip_model_update` keeps the value out of model updates. Unless `skip_result` is also set, results appear as usual. Use it when persistently unusual values distort the model and degrade other results.<br/>If both are set, both apply. |
| `scope` | Selects the time series the rule applies to, using filter lists. `filter_type` is `include` (default) or `exclude`. Only the detector's own `by`, `over` and `partition` fields can be used in a scope. |
| `conditions` | Compares `applies_to` (`actual`, `typical`, `diff_from_typical`, `time`) with `gt`, `gte`, `lt` or `lte`. Multiple conditions are combined with AND. A rule needs at least one scope or condition. |
| Function constraints | The API documentation says `lat_long`, `metric`, `rare` and `freq_rare` detectors can only use `time` conditions, while the rare functions page says condition rules cannot be added at all. The two pages disagree, so it is safest to handle rare functions with scope rules only. |

In Kibana, you can create or edit rules from Actions → Configure job rules on a row of the Anomalies table. The actual and typical values of the selected anomaly are shown, which makes it easier to pick a threshold.

![The Edit job rule screen, with Skip result and Skip model update checkboxes and the condition "WHEN actual IS LESS THAN 20".](../../../../../assets/ml-ad/job-rule.jpg)

### Suppressing a spike can leave high scores in later buckets

On ECH 9.6.0 I applied [`skip_result`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) when `actual > 120` during the [15-minute spike](../02-bucket-span-and-data/). I compared fresh 15-minute `high_mean` jobs twice.

| Same hour | Baseline | With rule |
| --- | ---: | ---: |
| Spike bucket record_score | 94.89 | No record |
| Next bucket record_score (56 ms mean) | 25.21 | 94.85 |
| Records scoring at least 75 | 1 | 2 |

Both runs agreed. The first record disappeared, yet more records crossed the threshold. This test did not isolate the cause of the increase. With `skip_result` alone the model continues to update. Compare threshold crossings and missed incidents across the full surrounding window. These are final records. The test did not measure rule executions or notifications. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

### Example rules by situation

| Situation | Rule |
| --- | --- |
| CPU iowait moves up and down at very low levels | Condition `actual lt 0.25`, `skip_result` ([Kibana 9.6.0 · `high_mean_cpu_iowait_ecs`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json)) |
| Low-information DNS query results | Condition `actual lt 350`, `skip_result` ([Kibana 9.6.0 · `dns_tunneling_ea`](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json)) |
| A housekeeping process runs now and then | Attach a filter list of process names to the scope, `skip_result` (example from the Elastic Security documentation) |
| Low-volume response codes wobble a little | Condition `actual lt N`, `skip_result` |
| A load-test server always looks unusual and muddies other results | Attach a filter list with that host to the scope, `skip_result` and `skip_model_update` |
| Collection gaps from decommissioned or long-stopped equipment | Attach a filter list of equipment names to the scope, `skip_result`. Example in [H6 in article 09](../09-manufacturing-aiops/#h6-collection-gaps-mes-host-telemetry-gap) |

```json
POST _ml/anomaly_detectors/<job_id>/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        {
          "actions": ["skip_result"],
          "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 20 } ]
        }
      ]
    }
  ]
}
```

Rules apply only to future results. Anomalies already created stay. To clean up past results too, clone the job and run it again.

You do not need to close the job. When you change a custom rule, or a filter list that a rule uses, on an open job, the change applies from the next bucket the job processes. Elasticsearch sends the changed rules and filters straight to the open job's process (source: `writeUpdateDetectorRulesMessage` and `writeUpdateFiltersMessage` in `AutodetectCommunicator`). The lab run in [chapter 10](../10-operating-loop/#when-does-a-change-take-effect) shows the same result. By contrast, the update API documentation says `background_persist_interval` needs the job to be closed and reopened.

You will rarely need a `time` condition yourself. The API documentation lists it only as a value with no unit, but the source shows it is epoch seconds. It compares against an absolute time, not a time of day, so it cannot express a recurring window such as "every day from 2 to 3 AM". The time it compares is the bucket midpoint for count and sum functions, and the time carried by the bucket value for metric functions such as mean, min and max (ml-cpp source `CRuleCondition.cc`, `sampleTime` in `ModelTypes.cc`).
Calendar scheduled events work through exactly this condition. Elasticsearch turns each event into two `time` conditions aligned to bucket boundaries (at or after the start, before the end) and sends them to the job (Elasticsearch source `ScheduledEvent.java`, `toDetectionRule`). To exclude a specific period, use a calendar. The event keeps a name and dates, which also makes it easier to explain later why there are no results.

## Calendars and scheduled events

Put periods you know about in advance, such as maintenance, promotions and holidays, into a calendar as scheduled events.
A calendar is linked to jobs or job groups, and its events apply to every detector in the linked jobs.

An event needs a start time, an end time and a description. Events are usually for rare occurrences lasting a few hours up to a day.

Bucket results are still created during an event, but their anomaly score is 0.
Each event can set `skip_result`, `skip_model_update` and `force_time_shift` (in seconds). `skip_result` and `skip_model_update` both default to true, so unless you say otherwise, the period produces no results and no model updates.

Calendars are not retroactive. Add the event before the job analyzes that period.

Recurring patterns such as weekly maintenance are already learned by the algorithm, so they do not need events. The documentation also notes that adding many long or frequent events can slow down learning and cause anomalies to be missed.

When you import an iCalendar (`.ics`) file, only the first occurrence of a recurring event comes in. Calendars and filter lists are visible in every Kibana space.

```json
PUT _ml/calendars/planned-maintenance
{ "description": "Planned maintenance", "job_ids": ["web-jobs"] }

POST _ml/calendars/planned-maintenance/events
{
  "events": [
    { "description": "DB maintenance", "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}
```

If you link a calendar to a job group, jobs added to that group later get the same events. [Article 09](../09-manufacturing-aiops/#planned-downtime-calendar) groups 13 jobs into one group and links a calendar to it, and when an operator decides an anomaly was planned downtime, a workflow adds an event to this calendar automatically.

In Kibana, manage Calendars, DST Calendars and Filter Lists under Machine Learning → Anomaly Detection → Settings.

![The Anomaly Detection Settings screen, with the Calendars, DST Calendars and Filter Lists panels side by side.](../../../../../assets/ml-ad/settings.jpg)

## DST

When clocks move an hour forward or back, the model takes a few days to adapt, and false positives can pile up in the meantime.
A DST calendar takes the time zone where the data is generated and automatically creates `force_time_shift` events that match that zone's transition schedule. The feature was added in Elasticsearch 8.16.

The time zone to choose is where **the data is generated**, not where you are.
In countries with several time zones and rules, such as the United States or Australia, split jobs by time zone and route the data with datafeed queries.

Korea has no DST, so if you only look at data from Korea there is nothing to do. Consider it when you include data from offices abroad, or when you analyze the time of day itself, as in [logins at unusual times](../07-scenarios/#logins-at-unusual-times).

## Restoring and rerunning models

| Method | When to use | Retroactive? Watch out for |
| --- | --- | --- |
| Custom rule | Skip results or model updates under specific conditions | Applies only to future results. Past anomalies stay |
| Calendar event | Exclude a period known in advance | Must be added before the period is analyzed |
| Model snapshot revert | Roll back a model damaged by a one-off event to an earlier point | Run with the job closed. Snapshots are kept 10 days by default (after one day, only the day's first snapshot remains). Retain them if needed |
| Job reset | Retrain from scratch with the same settings | Results and model state are deleted. Handy when rerunning lab data |
| Clone and rerun | Retrain with changed settings (including adding detectors or changing the bucket span) | Needs the training period again. Run it after the rules are settled |

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**When excluding a single value, check that other anomalies in the same interval still surface.**

Excluding a whole maintenance interval can hide unrelated anomalies. To exclude one recurring value, replay it alongside a different anomaly from the same interval. Narrow the exception if both disappear.

</aside>

| Decision | Guide |
| --- | --- |
| Handling noise | Split by cause first. Decide whether to drop only the result (`skip_result`) or keep it out of training (`skip_model_update`) |
| Custom rules | Attached per detector and applied only to future results. Changes on an open job apply from the next bucket |
| Known events | Scheduled events in a calendar, registered before the period is analyzed. Leave recurring patterns out |
| Excluding a time of day | A calendar rather than the `time` condition of a custom rule |
| DST | A DST calendar in the time zone where the data is produced. Not needed for Korean data only |
| Cleaning up past results | Clone the job and run it again |

## References

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Add scheduled events to the calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Daylight saving time calendars](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-dst-calendars)
- [Manage seasonal time changes smoothly in Elasticsearch (Elastic Blog)](https://www.elastic.co/blog/daylight-saving-time-calendar-elasticsearch)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
