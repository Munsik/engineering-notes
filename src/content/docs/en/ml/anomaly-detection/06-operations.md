---
title: "Monitoring Elasticsearch anomaly detection jobs and datafeeds"
description: "Monitor job health separately from anomaly alerts. When results stop, check datafeed status, missed data and model memory limits."
translatedFrom: 1be6c3554f3c228876c27516e4b1619e0d2abd9c
sidebar:
  label: 06. Operations checklist
  order: 6
---

There have been no anomaly scores since yesterday. Is the service stable? Compare the last processed bucket with the newest source event before interpreting the silence.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. Where features became GA in different versions, the text says so. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). I measured how the rule evaluates results in 9.6, and how Alert delay behaves, on Elastic Cloud Hosted 9.6.0 on December 14, 2026. The requests are in [`labs/anomaly-detection/alert-ingested/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/alert-ingested).
- Follow-up on Elasticsearch 9.6.0 (local) covered scheduled rules on identical spikes.

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. ML anomaly detection rule types have the same two tiers. Check the notification connector separately. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Validate before turning on alerts

If you add an alert as soon as the job is created, early training results and noise you have not dealt with yet go straight out as notifications. Once people start ignoring a few of them, real anomalies get buried later.
So before turning on alerts, check whether the job is worth using.
The steps below are the approach I use. Every feature used along the way is a standard, documented feature.

### 1. Write down success criteria first

Before running the job, write down three things. If you set the criteria after seeing the results, you end up fitting the criteria to the results.

| Criterion | What to write |
| --- | --- |
| Incidents it must catch | Past outages or security incidents this job should have caught, with dates and time ranges |
| Acceptable alert volume | How many alerts the receiving team can actually check per day or week |
| How quickly you need to know | You cannot know faster than one bucket span ([02](../02-bucket-span-and-data/#bucket-span)). If this target is shorter than the bucket span, revisit the design. |

### 2. Run it on historical data

If you start the datafeed with `start` set to a past time, it learns from the data in order from that point and produces results. With `end`, it analyzes only up to that point, then the datafeed stops and the job closes automatically.
Set `start` well before the incident period. For data with periodicity, there should be at least three weeks of training before the incident ([02](../02-bucket-span-and-data/#how-much-data-training-needs)).

```json
POST _ml/anomaly_detectors/<job_id>/_open

POST _ml/datafeeds/datafeed-<job_id>/_start
{ "start": "2026-08-01T00:00:00+09:00", "end": "2026-11-01T00:00:00+09:00" }
```

Leave the early training period out of the evaluation. Results from historical runs are also not exactly the same as real-time results, because real time adds late-arriving data ([02](../02-bucket-span-and-data/#late-arriving-data)) and provisional (interim) results.

### 3. Compare with known incidents

In Single Metric Viewer, drag across an incident period and add a description to save it as a user annotation. The annotation also appears below the timeline in Anomaly Explorer, so you can see incidents and anomalies side by side.

For each incident, check four things:

- Was there an anomaly during the incident?
- What was the score? Renormalization may have lowered the current score, so look at the initial score ([04](../04-reading-results/#renormalization)).
- Did it appear before or after the incident?
- Was the actual cause entity near the top of the influencers?

```json
GET .ml-anomalies-*/_search
{
  "size": 20,
  "sort": [{ "initial_record_score": "desc" }],
  "_source": ["timestamp", "detector_index", "partition_field_value", "by_field_value",
              "over_field_value", "actual", "typical", "initial_record_score", "record_score"],
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "record" } },
        { "range": { "timestamp": { "gte": "2026-10-12T21:00:00+09:00", "lt": "2026-10-13T03:00:00+09:00" } } }
      ]
    }
  }
}
```

### 4. Count the alerts

On the alert rule creation screen, Test shows how many alerts would have fired over a chosen period. To see the distribution over time, aggregate the results index directly.
The example below counts per week for the Bucket result type at the default threshold of 75. If you plan to alert on Record or Influencer results, change `result_type` and the score field accordingly.

```json
GET .ml-anomalies-*/_search
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "term": { "job_id": "<job_id>" } },
        { "term": { "result_type": "bucket" } },
        { "term": { "is_interim": false } },
        { "range": { "initial_anomaly_score": { "gte": 75 } } },
        { "range": { "timestamp": { "gte": "2026-08-22T00:00:00+09:00" } } }
      ]
    }
  },
  "aggs": {
    "per_week": { "date_histogram": { "field": "timestamp", "calendar_interval": "week", "time_zone": "Asia/Seoul" } }
  }
}
```

This count is close to an upper bound, as if the rule condition fired every time. The actual number of alerts is lower depending on Alert delay, Flapping Detection and the check interval.

### 5. Decide and adjust

| Result | Check first |
| --- | --- |
| It missed the incident | Whether the function direction and split are right, and whether the incident was shorter than the bucket span ([01](../01-job-design/#decision-guide), [02](../02-bucket-span-and-data/#bucket-span)). Like `low_request_rate` in the [lab](../08-hands-on-lab/), a `low_count` detector only looks at drops and will not flag a period where requests spiked. |
| It caught the incident but sends too many alerts | Sort out the cause of the noise first ([05](../05-noise-and-exceptions/#handling-noise-by-type)), then adjust severity and Alert delay |
| It caught the incident but the score was low | Check with overall buckets whether other jobs were also unusual at the same time. If several jobs tend to rise together at low scores, looking at them together works better than a threshold on one job ([viewing jobs together](#viewing-split-jobs-together)). |
| False positives cluster only early in training | That is normal. Move the evaluation period to after training. |

If you need to change the detectors or bucket span, clone the job, run the clone over the same period, and compare it with the earlier results. To keep using the existing job, you can rerun it from scratch with reset, as described in [restoring and rerunning models](../05-noise-and-exceptions/#restoring-and-rerunning-models).

Once validation is done, restart the datafeed in real time (without `end`) and add the alert rules below.

## Alert design

In Kibana, under Stack Management → Rules, create an **Anomaly detection** rule and an **Anomaly detection jobs health** rule together.
A setup that continues from the alert into investigation and decision with Workflows is in [From alert to Workflow in article 09](../09-manufacturing-aiops/#from-alert-to-workflow-ai-analysis-and-human-judgment).
With only the alert rule, a stopped datafeed or a job at its memory limit stays silent, because no results come out, and that looks like "no anomalies".

### Anomaly detection rule

| Setting | Recommendation |
| --- | --- |
| Result type | Bucket for summary alerts. Use Record or Influencer if you want the cause in the alert. |
| Anomaly filter (KQL) | For Record and Influencer, narrows the scope by partition value or by `actual` / `typical` conditions. Example: `partition_field_value: "404"`. GA from Elastic Stack 9.3. |
| Severity | 75 by default. Adjust after training while watching the alert count. |
| Check interval | The same as the job's bucket span. Match them whenever you use Alert delay ([below](#how-results-are-evaluated-since-96)). |
| Lookback interval | The default is calculated from the bucket span and the datafeed query delay. Setting it lower than the default can miss anomalies. |
| Alert delay | Sends an alert only after N rule runs in a row find an anomaly. Use it to filter out one-off spikes. From 9.6 it may never fire if the check interval is shorter than the bucket span. |
| Flapping Detection | Reduces alerts whose status keeps changing. |
| Include interim results | Turn it on if speed matters. When the datafeed `frequency` is shorter than the bucket span, interim results for the latest bucket come out first and are later replaced by final results. Turn it off if you want alerts only on final results. |
| Message variables | Include `context.topInfluencers`, `context.topRecords` and `context.anomalyExplorerUrl` so the person receiving the alert can start investigating right away. |

![The Create rule screen, with lab-weblogs-advanced selected as the job, Result type Record, Severity 75, an Anomaly filter field and the Include interim results toggle. A warning at the top says the datafeed has not started.](../../../../../assets/ml-ad/alert-rule.jpg)

At the top of the screenshot is the warning "The datafeed is not started". Kibana shows this when the target job's datafeed is stopped while you create the rule. For a job that only analyzed historical data and stopped, like the lab job, you can ignore it. If you see it for a real-time job, check the datafeed before the rule.

Before saving the rule, use the Test button to preview how many alerts would have fired over a chosen period.

### How results are evaluated since 9.6

From Elastic Stack 9.6, if results have `event.ingested` (the time the result was written), the rule evaluates only results written since its last run.
The rule's first run, and older results without that field, use the lookback interval. This is based on the Kibana source code (`buildAnomalyAlertTimeFilter`).
I checked it on Elastic Cloud Hosted 9.6.0 with a Bucket rule on a job with a 5-minute bucket span. The lookback was 6 hours, the check interval 1 minute and severity 50. On this lab, bucket results written before the upgrade to 9.6 (November 2026) also had `event.ingested`.

- The first run used the lookback, picked up a bucket from more than three hours earlier (score 53.1) and opened an alert. The next run, a minute later, recovered it. That bucket was still inside the 6-hour lookback but was not picked up again.
- A new spike bucket (score 56.2) opened an alert on the run 13 seconds after the result was written, and the next run a minute later recovered it. When only one bucket is anomalous, the alert stays active for a single run.
- Renormalization changed the old bucket's score from 53.1 to 35.7, but `event.ingested` kept the time it was first written. The changed score did not trigger another alert.
- A rule that only failed for its first few minutes also used the lookback on its first successful run. Failed runs do not count as the last run (Kibana alerting `get_state.ts`).

Because alerts recover so quickly, I tell the receiving team in advance not to read a recovered notification as "the problem is fixed".

Be careful with Alert delay under this behavior. Alert delay counts how many rule runs in a row found an anomaly.
Each run sees only new results, so if the check interval is shorter than the bucket span, the runs in between find nothing and the count starts over, even when anomalous buckets come one after another.
I added two rules to the same job with severity 25 and Alert delay 2, changing only the check interval. Two consecutive buckets, with scores 56.2 and 35.7, both met the condition.

| Check interval | Runs that found an anomaly | Runs in between | Result |
| --- | --- | --- | --- |
| 1 minute | 12:25:55, 12:30:56 | 4, none with new results | No alert |
| 5 minutes | 12:25:42, 12:30:44 | None | Alert at 12:30:44, recovered at 12:35:43 |

The 1-minute rule opened an alert only once, right after I created it. I read that as the first run, which used the lookback, and the very next run each finding an anomalous bucket.
So for a rule with Alert delay, I set the check interval to the bucket span. If run times and result write times drift apart, I expect a single run could see two results or none. In this test, each run of the 5-minute rule picked up exactly one bucket result.

When I added a rule right after creating the job through the Elasticsearch API, every run failed with `No known job with id` because Kibana did not have the ML saved object yet.
Kibana syncs ML saved objects every hour (source `sync_task.ts`). In the test I called an internal API that creates only the missing saved objects, and the rule succeeded from the next run. Before adding a rule, check that the job shows up in the Machine Learning app.

### Anomaly detection jobs health rule

| Check | Alerts you when |
| --- | --- |
| Datafeed is not started | The job is open but its datafeed has not started |
| Model memory limit reached | Memory status becomes `soft_limit` (over 60% of the limit) or `hard_limit` (over the limit) |
| Data delay has occurred | The number of missed documents exceeds a threshold you set |
| Errors in job messages | An error appears in the job messages. Only errors that occur after the rule is created are checked. |

The target can be a job group or `*`. With a group, jobs added to that group later are included automatically.

## Viewing split jobs together

Even if you split the work into several jobs, you can view them together with the overall buckets API.
Given a list of job IDs or a job group, it takes each job's highest bucket score per time interval, averages the top `top_n` of them, and returns the result as `overall_score`.

With `top_n` set to 1, a big spike in a single job produces a high score. With `top_n` equal to the number of jobs, the score is high only when every job is unusual at the same time.
In the [lab](../08-hands-on-lab/#lab-3-querying-and-comparing-results), with three sample jobs, the number of intervals with an `overall_score` of 50 or more drops from 3 with `top_n` 1, to 2 with `top_n` 2, to 1 with `top_n` 3.

```json
GET _ml/anomaly_detectors/web-jobs/results/overall_buckets
{ "top_n": 2, "overall_score": 50, "exclude_interim": true }
```

Give jobs `groups`. Then calendar links, health rule targets and overall bucket queries can all work at the group level.

Write detailed `description` values on jobs and detectors that explain what is being watched and why. Elastic also always fills in description, groups and `custom_settings` (who created it, configuration revision) on its prebuilt jobs.

## Datafeed operations

| Setting | Details |
| --- | --- |
| `query_delay` | A random value between 60 and 120 seconds by default, spread out so jobs on the same node do not all query at once. Increase it if ingest delay is long. |
| `frequency` | How often the datafeed queries in real time. By default, the bucket span (when short) or a fraction of it. With aggregations, it must be divisible by the interval. |
| `delayed_data_check_config` | Checks for late-arriving data. The default `check_window` is the larger of 2 hours or 8 times the bucket span. |
| `max_empty_searches` | Stops a real-time datafeed that has never seen data after N empty searches, and closes the job. There is no default, so without it the datafeed keeps running. Elastic Security's prebuilt jobs use 10. |
| `chunking_config` | Queries long periods in chunks. The default is `auto`. When you need to tune search speed for a datafeed with aggregations, set `manual` and try different `time_span` values. The Elastic APM supplied job uses `off` for its aggregation datafeed. |
| `runtime_mappings` | Calculated fields used only within the datafeed. Handy for creating influencer fields. |
| Permissions | A datafeed stores the roles of the user who created or last updated it and queries with those roles' privileges. If the stored roles' privileges change, the datafeed runs with the new privileges, but adding or removing roles on that user is not reflected. To refresh the stored roles, send an empty JSON object (`{}`) to the update datafeed API. If the datafeed was created with an API key, it follows that key's privileges. |

## Order for changing settings

When changing the memory limit or datafeed settings, this order is the safe one. Some settings are not applied to an open job right away, or are rejected. Custom rules, filter lists and calendar events are the exception. They apply to an open job right away, so you do not need to close it ([05](../05-noise-and-exceptions/#custom-rules), [10](../10-operating-loop/#when-does-a-change-take-effect)).

```json
POST _ml/datafeeds/datafeed-<job_id>/_stop
POST _ml/anomaly_detectors/<job_id>/_close

POST _ml/anomaly_detectors/<job_id>/_update
{ "analysis_limits": { "model_memory_limit": "2gb" } }

POST _ml/datafeeds/datafeed-<job_id>/_preview   // check that the changed datafeed reads the data you expect

POST _ml/anomaly_detectors/<job_id>/_open
POST _ml/datafeeds/datafeed-<job_id>/_start
```

## Failures and recovery

Check memory first. If `memory_status` is `hard_limit`, most symptoms that follow (a stopped datafeed, missing data warnings) are consequences of it. Raise the limit or reduce cardinality before looking at settings like `query_delay`. Details are in [memory and scale](../03-memory-and-scale/#reading-memory-status).

If a job goes into the failed state, stop the datafeed with the force option, force close the job, and start them again.
If it fails again right after restarting, the problem is not temporary. Find the node the job was assigned to in the job stats, and look in that node's logs for exceptions that include the job ID. Job messages are also in the `.ml-notifications-*` index.

If the model is damaged, revert to a snapshot or reset the job. See [restoring and rerunning models](../05-noise-and-exceptions/#restoring-and-rerunning-models).

Recheck detection quality in production the same way as in [validate before turning on alerts](#validate-before-turning-on-alerts). Just keep adding new incidents to the list.

## Limitations to know

| Area | Details |
| --- | --- |
| Split field names | Fields named `by`, `count` or `over` cannot be used as `by_field_name` or `over_field_name`. |
| Array fields | Converted to a single comma-separated string for analysis. Sorting and deduplication apply only to aggregatable fields; non-aggregatable arrays read from `_source` are joined as they are. Large arrays use a lot of resources, so filter them out in the datafeed query. |
| Time field | A runtime time field slows things down a lot. Use an indexed field. |
| Forecasts | Up to 3 at a time per job. Population-only jobs return an error. `lat_long`, `rare`, `freq_rare`, `time_of_day` and `time_of_week` cannot be forecast either. For jobs that mix in a population detector, see [article 01](../01-job-design/#decision-guide). |
| Kibana charts | `freq_rare`, `time_of_day` and `time_of_week` have no chart in Single Metric Viewer or Anomaly Explorer, so read them from lists and tables. `lat_long` shows a map in Anomaly Explorer instead of a chart. `info_content` and `varp` functions need model plot on to show a chart. |
| Frozen tier, rollups | Jobs on frozen tier data cannot be created with the Kibana wizards and need the API. Rollup indices and data views that include them cannot be used for jobs and datafeeds in Kibana. |
| Categorization | The default tokenizer (`ml_standard`) and dictionary are built for English logs. For logs in other languages, such as Korean, define a `categorization_analyzer` and check the results. |
| `multivariate_by_fields` | Marked as internal in the API documentation, so I do not use it. |

## Checklist by rollout stage

| Stage | What to check |
| --- | --- |
| 1. Data | Whether the time field is indexed, the ingest delay distribution, split field cardinality, the period available for training, data to exclude in the datafeed |
| 2. Job design | Rules for splitting jobs and detectors ([01](../01-job-design/#decision-guide)), functions and splits, bucket span, influencers, memory estimate with the estimate API |
| 3. Training | Minimum data, at least three weeks for data with periodicity, alerts off during training |
| 4. Reviewing results | [Validation with historical data](#validate-before-turning-on-alerts): compare with known incidents, count anomalies above the threshold, peak memory usage, classify noise types |
| 5. Tuning | Apply datafeed queries, filter lists, custom rules, calendars, directional functions and `exclude_frequent`, then evaluate again. Clone if detectors must change |
| 6. Alerting | Set severity, Alert delay, check interval and a job health rule together |
| 7. Operations | Memory status checks, results and snapshot retention, keeping event and DST calendars current, tracking configuration changes |

:::note
Elastic Agent Builder can create anomaly detection jobs through conversation. It is experimental on both Elastic Cloud Serverless and Elastic Stack 9.6. According to the documentation, the agent explores the data, tests a configuration against historical data, and creates a real-time job once the user approves the results.
:::

<span id="does-one-spike-satisfy-a-consecutive-check"></span>

## A single spike under a consecutive check

We ran two new local 9.6.0 jobs on the same 1,440 samples spanning 24 hours. Each used high_mean over five-minute buckets with a 15-minute spike to 900 ms. Before starting, we registered one-minute rules with a six-hour lookback and a final bucket threshold of 25. Only the consecutive evaluation count varied between one and two.

Both jobs had three qualifying buckets and a peak score of 53.99. From first `event.ingested` to `new-instance` the single check took 41.23 / 47.26 s. Neither double check opened an alert during observation. Multiple buckets arriving together need not satisfy successive evaluations. For first notification, consider reducing the delay and inspect execution history. Historical batch processing cannot measure live incident latency.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/timing.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Verify that the job processed the interval before interpreting an empty result.**

A stalled datafeed can resemble a quiet period. Check the last processed time, input gaps and memory status before giving the all-clear.

</aside>

| Decision | Guide |
| --- | --- |
| Before enabling alerts | Write success criteria first, run on historical data, match against known incidents, count the alert volume |
| Alert rules | An Anomaly detection rule together with a jobs health rule |
| Split jobs | Combine them with the overall buckets API and `top_n`. Give jobs `groups` |
| Order of setting changes | For the memory limit and datafeed, stop the datafeed and close the job, change it, check with `_preview`, then reopen. Change custom rules, filter lists and calendar events with the job open |
| Failures | Start with `memory_status`. If failed, force stop and force close, then restart; if it repeats, read the node logs |
| Broken model | Revert a snapshot or reset |
| Quality in production | Recheck with the same validation method, adding new incidents to the list |

## References

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
