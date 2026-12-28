---
title: "Checking Elasticsearch ML jobs and datafeeds when alerts stop"
description: "A restart can leave earlier gaps. Compare source records with finalized buckets to decide whether to replay data or check rule runs and delivery."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 06. Operations checklist
  order: 6
tags: [anomalies, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

Just before handoff, you find a 900 ms request in the order server logs. No notification arrived. The datafeed is running again after a stop. The source and the finalized bucket both show two requests for those five minutes. Was the slow request one of the two the job processed?

Empty results do not establish normal operation. First, check the request ID and latency in the input sent to the job at the time. If processing is uncertain and the missing request could change your assessment, replay the interval in a separate job. Once you verify processing, check which results the alerting rule evaluated.

:::note[Scope]
This checklist covers real-time anomaly detection jobs and Kibana Classic Alerting on Elasticsearch and Kibana 9.x. The documentation and subscription tables for [self-managed deployments](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) were checked on December 25, 2026. Anomaly detection alerting rules require Platinum or Enterprise. Only existing self-managed Platinum customers can renew or expand that subscription. Check the subscription and permissions for your notification connector separately.

[The alerting guide](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) covers the Stack and Elasticsearch, Observability and Security projects on Serverless. [Elastic’s availability guide](https://www.elastic.co/docs/get-started/versioning-availability) treats features as generally available (GA) unless it specifies another stage. For Serverless, check the project tier. Machine learning is available in [Observability](https://www.elastic.co/docs/solutions/observability/observability-serverless-feature-tiers) Complete and in [Security](https://www.elastic.co/docs/solutions/security/security-serverless-feature-tiers) Analytics Essentials and Complete. These tables alone cannot confirm the UI or behavior of either rule below.

The rule examples use [two fresh local environments](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local) running Elasticsearch and Kibana 9.6.0 with Trial licenses. Both followed a [preregistered plan](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/PLAN.md) on December 26, 2026. The data was synthetic and the rules had no external notification actions. Only a manual summary survives from the [earlier Elastic Cloud Hosted lab](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested), which we describe separately.
:::

[Key takeaway](#key-takeaway)

## What to check when no new alert appears

Start with the interval, time zone and server that should have received traffic. A datafeed retrieves the input for a job, which analyzes it in time intervals called buckets. Substitute your IDs below. The last two requests return the latest finalized buckets and those in a specific interval. Replace the last request’s time bounds with the interval you need. Increase `size` if you expect more than 12 buckets.

```json
GET _ml/anomaly_detectors/<job_id>/_stats
GET _ml/datafeeds/<datafeed_id>/_stats
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12
GET _ml/anomaly_detectors/<job_id>/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=12&start=1704067200000&end=1704070800000
```

The [five-minute bucket test](https://github.com/Munsik/engineering-notes/tree/9faa1b9253be9eaff6c6753a564e6001c6c63fe6/labs/editorial-103/restart-and-tools) expected one record per bucket from 00:00 UTC up to but excluding 01:00 on January 1, 2024. The latest 12 buckets started at 00:05 through 01:00. The last request above returned the intended range of start times, 00:00 through 00:55.

| Input sent to the job | 00:15 | 00:20 | Hourly total |
| --- | --- | --- | --- |
| One record per bucket | 1 | 1 | 12 |
| One timestamp moved from 00:15 to 00:20 | 0 | 2 | 12 |

Both runs on self-managed Elasticsearch 9.6.0 Trial gave the same counts. Moving the timestamp explains the empty bucket. The test sent synthetic records directly to the jobs, so it tells us nothing about datafeed delivery.

What if the handoff omits the 00:15 row? In the second case, the total stays at 12. Record zero only if the result shows `event_count: 0`. If the row is missing, mark that interval unverified. Each request with `size=12` returns at most 12 buckets. Split longer intervals into smaller windows and check for missing or duplicate rows by job ID and bucket start time.

We [repeated the second case twice with fresh jobs](https://github.com/Munsik/engineering-notes/tree/ee45ee6eb223811174e7309b184627f8afebb492/labs/editorial-103/bucket-and-source). We queried the same hour newest first and reduced the [bucket page size](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets) from 12 to 8. The response still reported `count: 12`, but the earliest row was 00:20. Restoring the page size to 12 brought back the zero at 00:15 in both runs. This comparison used the deprecated [post data API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-data).

1. Read `state` in both the [job stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) and the [datafeed stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats). Investigate a `stopped` datafeed during scheduled real-time monitoring. A historical run that reached its specified `end` should stop. When the feed is `started`, `running_state.search_interval` shows the latest search interval. It cannot confirm coverage of an earlier interval.
2. Query the source using the datafeed’s time field and filters. Compare each interval’s count with the `timestamp` and `event_count` of the corresponding [finalized bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). Check `data_counts.latest_record_timestamp` for the latest input. For [aggregated input](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), use the field named by `summary_count_field_name` to check how many raw events each row represents.
3. Find the order server’s request ID and latency in the source. If you retained a request-level copy of the input sent to the job, compare the latency for that ID. If all you have is the current source and the bucket count, mark that request’s processing status as **unverified** in the handoff.
4. If expected input is missing after allowing for `query_delay` and the polling interval, or if `model_size_stats.memory_status` is `hard_limit`, use [Failures and recovery](#failures-and-recovery) to decide whether to replay the interval. A zero count may be correct if the server received no requests. Check with the service owner whether expected traffic stopped.
5. Once you can account for that server’s input, check the rule’s result type, filters, score at evaluation time and threshold. If the result qualified, check which runs succeeded and how many matched in succession. If an alert opened, verify connector execution and receipt at the destination. Record the interval, job ID, last finalized bucket, score, threshold, run times, alert creation and notification receipt in the handoff. Mark missing evidence as unknown.

Consider the slow order request again. Suppose the job processed requests A (100 ms) and B (900 ms) in the five minutes starting at 00:20 UTC. Their mean latency is 500 ms. Substitute C (100 ms) for B and the mean drops to 100 ms. The count stays at two even as the mean changes by 400 ms. This calculation cannot tell us the job’s anomaly score.

In a [search test with five-minute windows](https://github.com/Munsik/engineering-notes/tree/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/editorial-103/arrival-and-delivery), synthetic event B occurred 1 ms before the first window ended and arrived exactly when the next began. Each window included its start and excluded its end. Grouping by event time gave A and B in the first window and C in the second. Grouping by arrival time gave A first, then B and C. Both runs on self-managed Elasticsearch 9.6.0 Basic agreed. Look for the same ID in the next window before reporting a loss. This test did not run a datafeed.

## Validate before turning on alerts

Would the team have caught past incidents at an alert volume it could handle? Check the initial training period and the period that follows separately, using the same criteria.

### 1. Write down success criteria first

Choose the incidents and criteria before running the job so you can compare configurations against the same baseline.

| Criterion | What to write |
| --- | --- |
| Incidents it must catch | Past outages or security incidents this job should have caught, with dates and time ranges |
| Acceptable alert volume | How many alerts the receiving team can actually check per day or week |
| Detection deadline | Allow for the time left in the [bucket](../02-bucket-span-and-data/#bucket-span), ingestion, polling and rule execution. Interim results may arrive sooner and disappear later. |

### 2. Run it on historical data

For a new job, the [start datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed) includes `start` and excludes `end`. At the end of the run, [the datafeed stops and the job closes](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs).
Set `start` well before the incident period. To capture several weekly cycles, this example reserves 22 days for training, from August 1 up to the start of evaluation on August 23. The job may need longer to learn the pattern ([02](../02-bucket-span-and-data/#how-much-data-training-needs)).

```json
POST _ml/anomaly_detectors/<job_id>/_open

POST _ml/datafeeds/datafeed-<job_id>/_start
{ "start": "2026-08-01T00:00:00+09:00", "end": "2026-11-01T00:00:00+09:00" }
```

Leave the early training period out of the evaluation. Results from historical runs are also not exactly the same as real-time results, because real time adds late-arriving data ([02](../02-bucket-span-and-data/#late-arriving-data)) and provisional (interim) results.

### 3. Compare with known incidents

Drag across the incident in Single Metric Viewer and add a description to save an [annotation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started). It also appears below the timeline in Anomaly Explorer.

The query below returns up to 20 finalized records, ranked by initial score. If the job splits results by server, narrow the search to the relevant server. Check rule execution times in the run history and top influencers in Anomaly Explorer.

- Was there an anomaly during the incident?
- How do the initial and current scores differ? [Renormalization](../04-reading-results/#renormalization) can change the score. Check the rule execution record for the value used at the time.
- How much time elapsed between the start of the incident and the first alert?
- Did the server identified in the incident investigation rank among the top influencers?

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
        { "term": { "is_interim": false } },
        { "range": { "timestamp": { "gte": "2026-10-12T21:00:00+09:00", "lt": "2026-10-13T03:00:00+09:00" } } }
      ]
    }
  }
}
```

<span id="4-count-the-alerts"></span>

### 4. Count qualifying buckets

Use Test in the rule editor to preview the alert count over a chosen period. To count results that meet a score threshold by week, query the results index directly.
This example counts finalized buckets with an initial score of at least 75. For Record or Influencer results, change `result_type` and the score field. Multiple results from the same bucket can then count separately.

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

To change a detector or the bucket span, clone the job and analyze the same period. Decide which results to preserve for comparison before [restoring or rerunning a model](../05-noise-and-exceptions/#restoring-and-rerunning-models).

A [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) requires a closed job and deletes all model state and results. Use a clone to preserve history. After validation, open the target job, start the datafeed without `end` and configure the rules below.

## Alert design

In Kibana, go to Stack Management → Rules and configure [both rule types](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts). **Anomaly detection** checks results. **Anomaly detection jobs health** checks for problems that could prevent analysis.
For an example of how to investigate an alert and decide what to do, see [From alert to Workflow in article 09](../09-manufacturing-aiops/#from-alert-to-workflow-ai-analysis-and-human-judgment).

### Anomaly detection rule

| Setting | Recommendation |
| --- | --- |
| Result type | Use Bucket for a summary and Record or Influencer for investigative leads. |
| Anomaly filter (KQL) | Available only for Record and Influencer on Stack 9.3 and later and on Serverless. To select one partition in Record results, use a filter such as `partition_field_value: "404"`. |
| Severity | The default is 75. Adjust it based on alert volume after training. |
| Check interval | With Alert delay, [test](#how-results-are-evaluated-since-96) an interval equal to the bucket span first. |
| Lookback interval | The default is calculated from the bucket span and the datafeed query delay. Setting it lower than the default can miss anomalies. |
| Number of latest buckets | Sets how many recent buckets to consider when looking for the highest score among matching results. |
| Alert delay | The rule needs N consecutive matching runs to open an alert. Several matching buckets in one run count as one match. |
| Flapping Detection | Reduces notification noise when alert status changes frequently. |
| Include interim results | Turn it on if speed matters. When the datafeed `frequency` is shorter than the bucket span, interim results for the latest bucket come out first and are later replaced by final results. Turn it off if you want alerts only on final results. |
| Message variables | Include `context.topInfluencers`, `context.topRecords` and `context.anomalyExplorerUrl` so the person receiving the alert can start investigating right away. |

A historical datafeed can stop at its configured end time. If a feed stops during live monitoring, investigate why it stopped.

<span id="how-results-are-evaluated-since-96"></span>

### How rules evaluated results in 9.6.0

Starting in [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana), anomaly detection rules query `event.ingested` when the result includes that field. The [advanced rule settings](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) distinguish the bucket start (`timestamp`) from the time the result was indexed (`event.ingested`). When the latter is present, the rule checks results indexed since the previous run. Older results without it use the lookback interval.

[Test A](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local) used a job with five-minute buckets and 780 synthetic samples, followed by 15 more samples simulating spikes. All four rules used a six-hour lookback and excluded interim results. We compared bucket snapshots and rule execution logs from [run 1](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/run1) and [run 2](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/run2). Start with rule1 and rule2, which checked every minute at severity 50.

- In both runs, rule1 failed nine times before Kibana recognized the job. For both rules, the first successful check opened an alert on a past anomaly. The next check marked it as recovered.
- The interim score for the second spike (spike2) rose from 35.0 to 55.9. In the four minutes between the first interim result and the final one, each rule ran four times without opening a new alert.
- After the final result for spike2 was written, rule1 opened a new alert 13.746 seconds later in run 1 and 14.239 seconds later in run 2. We compared the finalized bucket’s `event.ingested` with the time of `new-instance` in the event log.
- Renormalization changed the scores of 8 finalized buckets in run 1 and 9 in run 2. Their `event.ingested` values stayed the same across the saved observations. Rewriting an interim result could change this timestamp.

The [summary](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/results/summary.json) uses the `execute` timestamp for the rule run reporting a new alert. It gives 13.8 and 14.2 seconds for rule1. This timestamp differs slightly from the alert event time. Neither timestamp measures delivery to a recipient.

`recovered` describes the alert. To verify service recovery, check whether requests succeeded again on the affected path.

On the same job, rule3 and rule4 required two consecutive checks matching results at or above 25. We compared checks around the two results for the third spike (spike3).

| Rule | Check interval | New alerts in each run | Next check after a new alert |
| --- | --- | --- | --- |
| rule3 | 1 minute | None | Not applicable |
| rule4 | 5 minutes | One | `recovered` in run 1, `active` in run 2 |

In run 2, another finalized result scoring 35.7 appeared between the new alert and the next rule4 check. Run 1 had no new result at or above 25 in that gap. Compare result write times and execution order even when the check interval matches the bucket span.

The [earlier Hosted 9.6.0 summary](https://github.com/Munsik/engineering-notes/blob/cf2ffcc63b89d813a6712932a6f779096b3069e9/labs/anomaly-detection/alert-ingested/results/ech-9.6.0.json) reports an alert from the one-minute rule in a different interval. Neither local run reproduced it. The earlier execution logs are unavailable and the input timing differed. Check interval alone cannot predict whether an alert will open.

In the lab, a rule failed with `No known job with id` before Kibana synchronized the job created through the Elasticsearch API. Follow [article 11](../11-many-jobs/) to check visibility in the intended space.

### Anomaly detection jobs health rule

| Check | Alerts you when |
| --- | --- |
| Datafeed is not started | The job is open but its datafeed has not started |
| Model memory limit reached | Memory status becomes `soft_limit` (over 60% of the limit) or `hard_limit` (over the limit). At `soft_limit`, categorization jobs stop storing new category examples. |
| Data delay has occurred | Missing documents reach the threshold within the selected interval. Starting in [Kibana 9.6.0](https://www.elastic.co/docs/release-notes/kibana), you can set a count or a percentage. |
| Errors in job messages | An error appears in the job messages. Only errors that occur after the rule is created are checked. |

Target a group or use `*` to include new jobs at the next check. A closed job falls outside the Datafeed is not started check. Verify that jobs scheduled for real-time monitoring are open.

## Viewing split jobs together

Use the [overall buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) to compare scores across jobs.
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
| `query_delay` | A random value between 60 and 120 seconds by default. A longer delay can capture more late documents at the cost of later results. |
| `frequency` | How often the datafeed queries in real time. By default, the bucket span (when short) or a fraction of it. With aggregations, it must be divisible by the interval. |
| `delayed_data_check_config` | Checks real-time datafeeds for late documents. The default `check_window` is the larger of 2 hours or 8 times the bucket span. |
| `max_empty_searches` | If the feed has never seen data, even during training, the specified number of empty real-time searches stops it and closes the job. Unset by default. |
| `chunking_config` | Splits long searches into chunks. The [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) recommends `auto` without aggregations and `manual` with `time_span` for aggregations. |
| `runtime_mappings` | Calculated fields used only within the datafeed. Handy for creating influencer fields. |
| Permissions | With security enabled, [preview](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-preview-datafeed) uses the caller’s credentials. The running feed uses roles from its last creation or update. Check any secondary authorization credentials supplied. A successful preview alone cannot establish runtime access. |

The [delayed data check](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection) compares recent finalized buckets with a fresh count of source documents. An annotation flags a discrepancy. You still need to verify whether the earlier analysis included the late documents. The check is unreliable if aggregations filter the data or if you set `summary_count_field_name` without aggregations. To use the check with aggregated input, set `summary_count_field_name` to `doc_count`. If you specify a different field name, disable the delayed data check.

## Order for changing settings

The example changes the [job’s memory limit](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job). Check node capacity and the cluster limit before choosing a value. The example uses `2gb`. Use `_preview` to inspect the input structure. After restarting, check the job stats and the first finalized bucket to verify processing.

When changing a [custom rule](../05-noise-and-exceptions/#custom-rules), filter list or calendar event, record the scope and time of the change. The [evidence in article 10](../10-operating-loop/#when-does-a-change-take-effect) does not establish which bucket first reflected the change. Check finalized records on either side of the change.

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

For a `failed` job, record the job ID, node, failure time and message. Follow the [recovery procedure](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) to force stop the datafeed, force close the job, reopen the job and start the datafeed. [Force closing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-close-job) skips flushing buffers and saving a model snapshot. Use the normal shutdown procedure above for planned changes.
If the failure recurs, pause retries and search the node logs for exceptions that include the job ID.

For documents indexed while the feed was stopped, check the time field the job uses. If you set [`start`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed) earlier than the last processed record’s timestamp, the stopped datafeed resumes 1 ms after that timestamp.

Suppose the last processed record had a timestamp of 00:20:00.000 UTC. Setting `start` to 00:15 UTC puts the lower bound at 00:20:00.001 UTC. Consider three documents indexed during the stop.

| Document time field (UTC) | Search after restart |
| --- | --- |
| 00:19:59.999 | Excluded because it falls before the lower bound |
| 00:20:00.000 | Excluded even with a different request ID because it shares the last record’s millisecond |
| 00:20:00.001 | Eligible because it falls exactly on the lower bound |

The last document must also match the filters and be searchable when the query runs. The table applies the documented time boundary. Verify actual processing after the restart.

In [two runs on self-managed Elasticsearch 9.6.0 with a Trial license](https://github.com/Munsik/engineering-notes/tree/c5ffa1047b3c7a591ffa37d64ce4c331b3eeceb2/labs/editorial-103/identity-and-restart), we created a fresh five-minute count job each time. Call the first record’s timestamp T. After the feed stopped with one record processed, we added four documents at offsets of −1, 0, 1 and 2 ms from T. We requested a restart from T minus 1 ms up to, but excluding, T plus 2 ms. Both times, the cumulative count rose from one to two and the latest input timestamp advanced by 1 ms. Those statistics alone cannot identify an individual request.

If a skipped document could change the incident assessment, preserve the input and run a separate job starting with the training period before the incident. Compare both jobs and label the results separately in the handoff. [Reverting a model snapshot](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot) with the defaults also leaves that interval closed to older input. Setting `delete_intervening_results: true` deletes results after the snapshot so you can resend the data. Check [which results you would lose](../05-noise-and-exceptions/#restoring-and-rerunning-models) before doing so.

Recheck detection quality in production the same way as in [validate before turning on alerts](#validate-before-turning-on-alerts). Just keep adding new incidents to the list.

## Limitations to know

Check the [anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations) and [job creation API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) for the functions and inputs you use.

| Area | Details |
| --- | --- |
| Split field names | Fields named `by`, `count` or `over` cannot be used as `by_field_name` or `over_field_name`. |
| Array fields | Converted to a single comma-separated string for analysis. Sorting and deduplication apply only to aggregatable fields. Non-aggregatable arrays read from `_source` are joined as they are. Large arrays use a lot of resources, so filter them out in the datafeed query. |
| Time field | A runtime time field slows things down a lot. Use an indexed field. |
| Forecasts | An open job can run up to three forecasts at once. Requesting one for a closed job returns an error. The API does not support forecasts for jobs configured with `over_field_name`. `lat_long`, `rare`, `freq_rare`, `time_of_day` and `time_of_week` cannot be forecast either. For jobs that mix in a population detector, see [article 01](../01-job-design/#decision-guide). |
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
| 4. Reviewing results | During [historical validation](#validate-before-turning-on-alerts), compare results with known incidents, count anomalies above the threshold, check peak memory use and classify noise |
| 5. Tuning | Apply datafeed queries, filter lists, custom rules, calendars, directional functions and `exclude_frequent`, then evaluate again. Clone if detectors must change |
| 6. Alerting | Set severity, Alert delay, check interval and a job health rule together |
| 7. Operations | Memory status checks, results and snapshot retention, keeping event and DST calendars current, tracking configuration changes |

<span id="does-one-spike-satisfy-a-consecutive-check"></span>

## A single spike under a consecutive check

In [test B](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local), two jobs received the same 1,440 synthetic samples covering 24 hours in each run. Latency rose to 900 ms for 15 minutes. Both jobs used `high_mean` with five-minute buckets. Each job had two rules checking every minute with a six-hour lookback and a threshold of 25 for finalized buckets. The required number of consecutive matches was one or two.

For each job in each run, three finalized buckets exceeded the threshold, scoring 54.0, 33.8 and 33.8. Each rule ran successfully three times after the first result was written. The table measures time from the earliest `event.ingested` among those three results to the rule’s first `new-instance`.

| Job | One match, run 1 | One match, run 2 | Two consecutive matches, both runs |
| --- | --- | --- | --- |
| `timed-1` | After 42.015 s | After 40.988 s | No new alert |
| `timed-2` | After 45.029 s | After 45.036 s | No new alert |

A successful check can find no matches. The logs do not list every bucket read on each check. If the first anomaly requires action, test alert volume with one match required. Replaying historical input in a batch cannot measure the time from an actual incident to delivery.

The [runner](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/anomaly-detection/alert-ingested/rerun-local/run.py) did not retain Bulk request bodies or individual item responses. Separate files preserve the samples, buckets and execution logs for test B.

In a separate earlier test on a single cluster, we measured the time from each job’s first `event.ingested` timestamp to its first alert with one match required. It was 41.23 seconds for `timed-1` and 47.26 seconds for `timed-2`. We kept those observations separate from the two environments above. The links below document that earlier test.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [Archived code](https://github.com/Munsik/engineering-notes/tree/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay) · [spike.json](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay/results/spike.json) · [timing.json](https://github.com/Munsik/engineering-notes/blob/92e2d9a0088eba2840bdfd5abd73847b80dccad0/labs/replay/results/timing.json)

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Empty results do not prove normal operation. Withhold the all-clear until you verify that the job processed the incident interval.**

Even if the datafeed is running again, first compare the source count for each interval with the event count in the corresponding finalized bucket. Both jobs counted 12 events in an hour, but one had zero at 00:15 and two at 00:20. Even when counts match, check the request ID and the 900 ms latency in the original job input.

If processing cannot be verified, mark the interval as unverified in the handoff. If missing input could change the incident assessment, replay it in a separate job.

Once processing is verified and the selected score meets the threshold, check consecutive matches in the rule history. If an alert opened, check the recipient’s records too.

</aside>

| Decision | Guide |
| --- | --- |
| Before enabling alerts | Write success criteria first, run on historical data, match against known incidents, count the alert volume |
| Alert rules | Configure both Anomaly detection and Anomaly detection jobs health. |
| Split jobs | Combine them with the overall buckets API and `top_n`. Give jobs `groups` |
| Order of setting changes | Use a normal shutdown before changing the memory limit. Check job stats and finalized buckets after restarting. |
| Failures | For a `failed` job, force stop the feed, force close the job and restart both. Check the affected interval separately. |
| Historical replay | Preserve results by using a separate job. Check which results you would delete before reverting or resetting. |
| Quality in production | Recheck with the same validation method, adding new incidents to the list |

## References

- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
- [Anomaly detection limitations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations)
