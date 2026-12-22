---
title: "Monitoring Elasticsearch anomaly detection jobs and datafeeds"
description: "Monitor job health separately from anomaly alerts. When results stop, check datafeed status, missed data and model memory limits."
translatedFrom: b27a35b1814d8b8dd069b4a04962e0918f427b5d
sidebar:
  label: 06. Operations checklist
  order: 6
---

No new alerts have appeared since yesterday. Before handing over the shift, how can you tell whether the input stopped or an anomaly went unreported?

:::note[Scope]
This checklist covers real-time jobs on Elasticsearch and Kibana 9.x. The documentation and subscription matrices for [self-managed deployments](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) were checked on December 22, 2026. ML anomaly detection alerting requires Platinum or Enterprise. Check the requirements for your notification connector separately.

The rule execution examples come from the [Elastic Cloud Hosted 9.6.0 lab](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested) and a local replay of synthetic data on 9.6.0.
:::

[Key takeaway](#key-takeaway)

## What to check when no new alert appears

Record the interval and time zone for the handoff. Substitute the actual IDs below. Check the start times of the 12 latest finalized five-minute buckets. Suppose processing should cover 09:00 up to but excluding 10:00. Twelve consecutive buckets starting at 08:55 through 09:50 still leave the 09:55 bucket unaccounted for. For an older incident, query the affected interval.

```json
GET _ml/anomaly_detectors/<job_id>/_stats
GET _ml/datafeeds/<datafeed_id>/_stats
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12
```

In a [five-minute bucket test](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools), we expected one record per bucket from 00:00 UTC up to but excluding 01:00. The latest 12 finalized buckets started at 00:05 through 01:00. We appended `&start=1704067200000&end=1704070800000` to the request above to isolate that hour on January 1, 2024. Both jobs had 12 records in that hour. Moving one timestamp left one job with zero records at 00:15 and two at 00:20. Both runs on self-managed Elasticsearch 9.6.0 Trial gave the same counts. We sent synthetic input directly to the jobs. Check datafeed delivery separately.

1. Check `state` in the [job stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) and [datafeed stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats). Investigate a `stopped` datafeed during scheduled real-time monitoring. A historical run that reached its specified `end` is expected to stop.
2. Use the datafeed’s filter and time field to find the source count and latest timestamp for the interval. Compare them with `data_counts.latest_record_timestamp` and the start time and `event_count` of each [finalized bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). The latest timestamp alone cannot rule out earlier gaps. With aggregated input, check what each analyzed record represents before comparing counts.
3. If expected input is missing after allowing for `query_delay` and the polling interval, or if `model_size_stats.memory_status` is `hard_limit`, withhold the all-clear. If input and finalized results cover the interval and the score met the threshold, check which rule runs succeeded and how many matched in succession.
4. If an alert opened, check the connector execution and the recipient’s records. Log the interval, job ID, last finalized bucket, score, threshold and rule execution times. Record alert creation and receipt separately. Mark missing evidence as unknown.

In a [search test with five-minute windows](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery), synthetic event B occurred 1 ms before the first window ended and arrived exactly when the next began. Each window included its start and excluded its end. Grouping by event time gave A and B in the first window and C in the second. Grouping by arrival time gave A first, then B and C. Both runs on self-managed Elasticsearch 9.6.0 Basic agreed. Look for the same ID in the next window before reporting a loss. This test did not run a datafeed.

## Validate before turning on alerts

Would the team have caught past incidents at an alert volume it could handle? Check the initial training period and the period that follows separately, using the same criteria.

### 1. Write down success criteria first

Before running the job, write down three things. If you set the criteria after seeing the results, you end up fitting the criteria to the results.

| Criterion | What to write |
| --- | --- |
| Incidents it must catch | Past outages or security incidents this job should have caught, with dates and time ranges |
| Acceptable alert volume | How many alerts the receiving team can actually check per day or week |
| Detection deadline | Allow for the time left in the [bucket](../02-bucket-span-and-data/#bucket-span), ingestion, polling and rule execution. Interim results may arrive sooner and disappear later. |

### 2. Run it on historical data

For a new job, the [start datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed) includes `start` and excludes `end`. At the end of the run the datafeed stops and the job closes.
Set `start` well before the incident period. For periodic data, start by testing with more than three weeks of history before the incident. The job may need longer to learn the pattern ([02](../02-bucket-span-and-data/#how-much-data-training-needs)).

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
- How do the initial and current scores differ? [Renormalization](../04-reading-results/#renormalization) can change the score. Check the rule execution record for the value used at the time.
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

<span id="4-count-the-alerts"></span>

### 4. Count qualifying buckets

On the alert rule creation screen, Test shows how many alerts would have fired over a chosen period. To see the distribution over time, aggregate the results index directly.
The example counts finalized buckets per week at an initial score of 75 or above. If you plan to alert on Record or Influencer results, change `result_type` and the score field accordingly.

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
        { "range": { "timestamp": { "gte": "2026-08-23T00:00:00+09:00", "lt": "2026-11-01T00:00:00+09:00" } } }
      ]
    }
  },
  "aggs": {
    "per_week": { "date_histogram": { "field": "timestamp", "calendar_interval": "week", "time_zone": "Asia/Seoul" } }
  }
}
```

The evaluation runs from midnight on August 23 up to but excluding midnight on November 1, Seoul time. The first and last weeks are partial. This counts finalized buckets with an initial score of at least 75. The score at evaluation time and the rule schedule can change the number of new alerts. Do not use the count as an upper bound on alerts.

### 5. Decide and adjust

| Result | Check first |
| --- | --- |
| It missed the incident | Whether the function direction and split are right, and whether the incident was shorter than the bucket span ([01](../01-job-design/#decision-guide), [02](../02-bucket-span-and-data/#bucket-span)). Like `low_request_rate` in the [lab](../08-hands-on-lab/), a `low_count` detector only looks at drops and will not flag a period where requests spiked. |
| It caught the incident but sends too many alerts | Sort out the cause of the noise first ([05](../05-noise-and-exceptions/#handling-noise-by-type)), then adjust severity and Alert delay |
| It caught the incident but the score was low | Check with overall buckets whether other jobs were also unusual at the same time. Compare grouped and individual thresholds to see which incidents each would miss ([viewing jobs together](#viewing-split-jobs-together)). |
| False positives cluster only early in training | Check for early gaps and configuration changes, then see whether false positives persist after training. |

If you need to change the detectors or bucket span, clone the job, run the clone over the same period, and compare it with the earlier results. To keep using the existing job, you can rerun it from scratch with reset, as described in [restoring and rerunning models](../05-noise-and-exceptions/#restoring-and-rerunning-models).

A [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) requires a closed job and deletes all model state and results. Use a clone to preserve history. After validation, open the target job, start the datafeed without `end` and configure the rules below.

## Alert design

In Kibana, under Stack Management → Rules, create an **Anomaly detection** rule and an **Anomaly detection jobs health** rule together.
A setup that continues from the alert into investigation and decision with Workflows is in [From alert to Workflow in article 09](../09-manufacturing-aiops/#from-alert-to-workflow-ai-analysis-and-human-judgment).
Monitoring scores alone can hide a stalled datafeed or incomplete processing under memory pressure.

### Anomaly detection rule

| Setting | Recommendation |
| --- | --- |
| Result type | Use Bucket for a summary and Record or Influencer for investigative leads. |
| Anomaly filter (KQL) | Available for Record and Influencer. To select one partition in Record results, use a filter such as `partition_field_value: "404"`. |
| Severity | 75 by default. Adjust after training while watching the alert count. |
| Check interval | With Alert delay, [test](#how-results-are-evaluated-since-96) an interval equal to the bucket span first. |
| Lookback interval | The default is calculated from the bucket span and the datafeed query delay. Setting it lower than the default can miss anomalies. |
| Alert delay | An alert requires N consecutive matching checks. Count matching runs separately from qualifying buckets. |
| Flapping Detection | Reduces alerts whose status keeps changing. |
| Include interim results | Turn it on if speed matters. When the datafeed `frequency` is shorter than the bucket span, interim results for the latest bucket come out first and are later replaced by final results. Turn it off if you want alerts only on final results. |
| Message variables | Include `context.topInfluencers`, `context.topRecords` and `context.anomalyExplorerUrl` so the person receiving the alert can start investigating right away. |

![The Create rule screen, with lab-weblogs-advanced selected as the job, Result type Record, Severity 75, an Anomaly filter field and the Include interim results toggle. A warning at the top says the datafeed has not started.](../../../../../assets/ml-ad/alert-rule.jpg)

At the top of the screenshot is the warning "The datafeed is not started". Kibana shows this when the target job's datafeed is stopped while you create the rule. For a job that only analyzed historical data and stopped, like the lab job, you can ignore it. If you see it for a real-time job, check the datafeed before the rule.

Before saving the rule, use the Test button to preview how many alerts would have fired over a chosen period.

<span id="how-results-are-evaluated-since-96"></span>

### How rules evaluated results in 9.6.0

The [advanced rule settings](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) distinguish the bucket start (`timestamp`) from the time the result was indexed (`event.ingested`). When the latter is present, the rule checks results indexed since the previous run. Older results without it use the lookback interval.

The [December 14, 2026 ECH 9.6.0 log](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json) uses UTC. The job used five-minute buckets. The rules looked back six hours and excluded interim results. Start with the two rules that checked every minute at severity 50.

- The first run used the lookback, picked up a bucket from more than three hours earlier (score 53.1) and opened an alert. The next run, a minute later, recovered it. That bucket was still inside the 6-hour lookback but was not picked up again.
- The 12:00 bucket scored 56.2 and was indexed at 12:05:30. Rule 1 opened an alert 13 seconds later at 12:05:43 and recovered at 12:06:46.
- Renormalization changed the old bucket's score from 53.1 to 35.7, but `event.ingested` kept the time it was first written. The changed score did not trigger another alert.
- Rule 1 failed for several minutes, then opened an alert for the 08:00 bucket on its first successful run at 11:24:44.

`recovered` describes the alert. To verify service recovery, check whether requests succeeded again on the affected path.

Be careful with Alert delay under this behavior. Alert delay counts how many rule runs in a row found an anomaly.
Two other rules on the same job used severity 25 and Alert delay 2. The 12:20 and 12:25 buckets scored 56.2 and 35.7. Their results were indexed at 12:25:30 and 12:30:30.

| Check interval | First runs after each write | Intervening runs | Result for this pair |
| --- | --- | --- | --- |
| 1 minute | 12:25:55, 12:30:56 | Individual run times unavailable | No new alert |
| 5 minutes | 12:25:42, 12:30:44 | None | Alert at 12:30:44, recovered at 12:35:43 |

The one-minute rule had already opened an alert at 12:10:55. A short interval can still produce consecutive matches. Even with a five-minute interval, review execution history because result writes and checks can drift apart.

In the lab, a rule failed with `No known job with id` before Kibana synchronized the job created through the Elasticsearch API. Follow [article 11](../11-many-jobs/) to check visibility in the intended space.

### Anomaly detection jobs health rule

| Check | Alerts you when |
| --- | --- |
| Datafeed is not started | The job is open but its datafeed has not started |
| Model memory limit reached | Memory status becomes `soft_limit` (over 60% of the limit) or `hard_limit` (over the limit). At `soft_limit`, categorization jobs stop storing new category examples. |
| Data delay has occurred | The number of missed documents exceeds a threshold you set |
| Errors in job messages | An error appears in the job messages. Only errors that occur after the rule is created are checked. |

The target can be a job group or `*`. With a group, jobs added to that group later are included automatically.

## Viewing split jobs together

Even if you split the work into several jobs, you can view them together with the overall buckets API.
The default interval is the longest bucket span among the selected jobs. Within each interval, the API takes the maximum score per job and averages the highest `top_n` scores to produce `overall_score`. If you request a longer `bucket_span`, the API returns the maximum of those interval scores. Averaging per-job peaks across the longer span could combine spikes that happened at different times.

With `top_n` set to 1, you get the maximum. With all jobs included, check the individual scores too. For example, 90 and 10 average to 50 even though only one job reached 50.
Use the same three jobs and time range in the [lab](../08-hands-on-lab/#lab-3-querying-and-comparing-results). Change only `top_n` from 1 to 2 to 3. For intervals with an `overall_score` of at least 50, record the start time and each job’s score. Check the individual scores to see which jobs met the threshold.

```json
GET _ml/anomaly_detectors/web-jobs/results/overall_buckets
{ "top_n": 2, "overall_score": 50, "exclude_interim": true }
```

Give jobs `groups`. Then calendar links, health rule targets and overall bucket queries can all work at the group level.

Use the job and detector `description` fields to explain what you monitor and why.

## Datafeed operations

| Setting | Details |
| --- | --- |
| `query_delay` | A random value between 60 and 120 seconds by default, spread out so jobs on the same node do not all query at once. Increase it if ingest delay is long. |
| `frequency` | How often the datafeed queries in real time. By default, the bucket span (when short) or a fraction of it. With aggregations, it must be divisible by the interval. |
| `delayed_data_check_config` | Checks for late-arriving data. The default `check_window` is the larger of 2 hours or 8 times the bucket span. |
| `max_empty_searches` | If the feed has never seen data, even during training, the specified number of empty real-time searches stops it and closes the job. Unset by default. |
| `chunking_config` | Splits long searches into chunks. The [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) recommends `auto` without aggregations and `manual` with `time_span` for aggregations. |
| `runtime_mappings` | Calculated fields used only within the datafeed. Handy for creating influencer fields. |
| Permissions | With security enabled, [preview](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-preview-datafeed) uses the caller’s credentials. The running feed uses roles from its last creation or update. Check any secondary authorization credentials supplied. A successful preview alone cannot establish runtime access. |

## Order for changing settings

When changing the memory limit or datafeed settings, this order is the safe one. Some settings are not applied to an open job right away, or are rejected. Custom rules, filter lists and calendar events are the exception. They apply to an open job right away, so you do not need to close it ([05](../05-noise-and-exceptions/#custom-rules), [10](../10-operating-loop/#when-does-a-change-take-effect)).

```json
POST _ml/datafeeds/datafeed-<job_id>/_stop
POST _ml/anomaly_detectors/<job_id>/_close

POST _ml/anomaly_detectors/<job_id>/_update
{ "analysis_limits": { "model_memory_limit": "2gb" } }

POST _ml/datafeeds/datafeed-<job_id>/_preview

POST _ml/anomaly_detectors/<job_id>/_open
POST _ml/datafeeds/datafeed-<job_id>/_start
```

## Failures and recovery

A `hard_limit` value for `memory_status` indicates incomplete processing. Review the limit and cardinality in [memory and scale](../03-memory-and-scale/#reading-memory-status). Investigate a stopped datafeed or delayed input separately.

If a job goes into the failed state, stop the datafeed with the force option, force close the job, and start them again.
If the failure recurs, pause retries and investigate. Find the node the job was assigned to in the job stats, and look in that node's logs for exceptions that include the job ID. Job messages are also in the `.ml-notifications-*` index.

If the model is damaged, revert to a snapshot or reset the job. See [restoring and rerunning models](../05-noise-and-exceptions/#restoring-and-rerunning-models).

Recheck detection quality in production the same way as in [validate before turning on alerts](#validate-before-turning-on-alerts). Just keep adding new incidents to the list.

## Limitations to know

| Area | Details |
| --- | --- |
| Split field names | Fields named `by`, `count` or `over` cannot be used as `by_field_name` or `over_field_name`. |
| Array fields | Converted to a single comma-separated string for analysis. Sorting and deduplication apply only to aggregatable fields. Non-aggregatable arrays read from `_source` are joined as they are. Large arrays use a lot of resources, so filter them out in the datafeed query. |
| Time field | A runtime time field slows things down a lot. Use an indexed field. |
| Forecasts | Up to 3 at a time per job. The API does not support forecasts for jobs configured with `over_field_name`. `lat_long`, `rare`, `freq_rare`, `time_of_day` and `time_of_week` cannot be forecast either. For jobs that mix in a population detector, see [article 01](../01-job-design/#decision-guide). |
| Kibana charts | `freq_rare`, `time_of_day` and `time_of_week` have no chart in Single Metric Viewer or Anomaly Explorer, so read them from lists and tables. `lat_long` shows a map in Anomaly Explorer instead of a chart. `info_content` and `varp` functions need model plot on to show a chart. |
| Frozen tier, rollups | Jobs on frozen tier data cannot be created with the Kibana wizards and need the API. Rollup indices and data views that include them cannot be used for jobs and datafeeds in Kibana. |
| Categorization | The default tokenizer (`ml_standard`) and dictionary are built for English logs. For logs in other languages, such as Korean, define a `categorization_analyzer` and check the results. |
| `multivariate_by_fields` | Marked as internal in the API documentation, so I do not use it. |

## Checklist by rollout stage

| Stage | What to check |
| --- | --- |
| 1. Data | Whether the time field is indexed, the ingest delay distribution, split field cardinality, the period available for training, data to exclude in the datafeed |
| 2. Job design | Rules for splitting jobs and detectors ([01](../01-job-design/#decision-guide)), functions and splits, bucket span, influencers, memory estimate with the estimate API |
| 3. Training | Minimum data, more than three weeks of history as a starting point for periodic data, alerts off during training |
| 4. Reviewing results | [Validation with historical data](#validate-before-turning-on-alerts): compare with known incidents, count anomalies above the threshold, peak memory usage, classify noise types |
| 5. Tuning | Apply datafeed queries, filter lists, custom rules, calendars, directional functions and `exclude_frequent`, then evaluate again. Clone if detectors must change |
| 6. Alerting | Set severity, Alert delay, check interval and a job health rule together |
| 7. Operations | Memory status checks, results and snapshot retention, keeping event and DST calendars current, tracking configuration changes |


<span id="does-one-spike-satisfy-a-consecutive-check"></span>

## A single spike under a consecutive check

We ran two new local 9.6.0 jobs on the same 1,440 samples spanning 24 hours. Each used high_mean over five-minute buckets with a 15-minute spike to 900 ms. Before starting, we registered one-minute rules with a six-hour lookback and a final bucket threshold of 25. Only the consecutive evaluation count varied between one and two.

Each job produced three qualifying buckets with a peak score of 53.99. Each rule ran three times after the first result arrived. With one match required, both jobs opened an alert. The elapsed times from each job’s first `event.ingested` to the corresponding rule’s first `new-instance` were 41.23 and 47.26 seconds. With two consecutive matches required, neither job opened an alert during observation.

Several buckets in one matching run count as one match. If the first anomaly warrants action, test alert volume with one match required. The replay processed historical input in a batch and the rules had no notification actions. The time from a live incident to receipt remains unknown.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/timing.json)

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If you cannot verify that the job processed the expected input, do not give the all-clear.**

First, the on-call engineer should compare source records with finalized buckets for each expected interval. If input is missing, check the datafeed and ingestion path, then verify the same interval after recovery. If processing is complete and the score met the threshold, count consecutive matches in the rule execution history. In the local replay, each job had three qualifying buckets but neither produced a new alert with two consecutive matches required. If an alert opened, verify receipt separately.

</aside>

| Decision | Guide |
| --- | --- |
| Before enabling alerts | Write success criteria first, run on historical data, match against known incidents, count the alert volume |
| Alert rules | An Anomaly detection rule together with a jobs health rule |
| Split jobs | Combine them with the overall buckets API and `top_n`. Give jobs `groups` |
| Order of setting changes | For the memory limit and datafeed, stop the datafeed and close the job, change it, check with `_preview`, then reopen. Change custom rules, filter lists and calendar events with the job open |
| Failures | Check `memory_status` and input. For a `failed` job, force stop the feed, force close the job and restart both. Check node logs if the failure recurs. |
| Broken model | Revert a snapshot or reset |
| Quality in production | Recheck with the same validation method, adding new incidents to the list |

## References

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
