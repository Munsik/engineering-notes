---
title: "Practicing Elasticsearch anomaly detection with Kibana web logs"
description: "Compare three separate jobs with one job running three detectors on Kibana sample logs. Test rules and calendars separately and distinguish results from notifications."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 08. Hands-on lab
  order: 8
tags: [anomalies]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

You want to exclude an anomaly in Kibana’s sample web logs. Which results disappear when you apply a rule or a calendar to the same interval? Save the original results to compare against each test.

:::note[Scope]
This lab covers Elasticsearch and Kibana 9.x. On December 27, 2026, we installed Web logs once in each of two independent local 9.6.0 Trial environments. The comparisons below use the [test plan](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/PLAN.md) and [saved responses](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local). The separate synthetic tests in Labs 5 and 8 used different inputs.

The original responses from Labs 3 and 7 on Elastic Cloud Hosted 9.5.5 are unavailable. We use only 9.6.0 records for numerical comparisons. The repeat runs did not test Kibana UI steps or notification delivery. Chapter 04 covers queries using the [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql).

On [self-managed deployments](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), Platinum and Enterprise include anomaly detection jobs and the anomaly detection alert rules in Lab 6. You can also try ML with an [active trial](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning). Check permissions to view the sample and to create jobs separately.

[Console commands for the exercise](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[Key takeaway](#key-takeaway)

## Setup

- Use Kibana Dev Tools Console in an isolated lab. To [create the datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), you need the `manage_ml` cluster privilege and `read` on the sample index.
- Add the [Web logs sample](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) in Kibana (`kibana_sample_data_logs`). Keep [the same installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) for all comparisons. Log timestamps depend on the installation date.
- The sample data includes future timestamps. When you start a datafeed, do not run it in real time (No end time). Always set `end`.
- Create three sample jobs in Kibana (Lab 1). Analyze the same metrics in a single advanced job (Lab 2), then compare the results (Lab 3).
- The Dev Tools requests on this page are collected in order in [`labs/anomaly-detection/hands-on-lab.console`](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console) in the repository. Run one request at a time. Adjust the end time in Lab 2 and the scheduled event in Lab 5 as described below. Its descriptions and comments are in Korean.

:::note[Elastic Stack 9.6 and later, Elastic Cloud Serverless]
On Elastic Stack 9.6 and later or on Serverless, use the [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql) to query [buckets, records and influencers](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results). You need the `read` privilege on `.ml-anomalies*`. For job statistics and overall buckets, use the `_stats` and `overall_buckets` APIs respectively.
:::

## Lab 0. Check the data

```json
GET kibana_sample_data_logs/_search
{
  "size": 0,
  "aggs": {
    "min_t": { "min": { "field": "timestamp" } },
    "max_t": { "max": { "field": "timestamp" } },
    "codes": { "cardinality": { "field": "response.keyword" } },
    "ips":   { "cardinality": { "field": "clientip" } },
    "urls":  { "cardinality": { "field": "url.keyword" } }
  }
}
```

The aggregation finds `min_t` and `max_t` across the whole index. The Lab 2 datafeed reads only documents with `event.dataset` set to `sample_web_logs`. Apply the same filter and time range when counting source documents for comparison. The cardinality values are used in Lab 2 to estimate memory.

In each environment 14,074 documents matched the filter. The full index spanned about 61 days and returned 3 response codes, 1,001 client IPs and 448 URLs.

To align the isolated sample with an earlier installation, the [test driver](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/run.py) moved `@timestamp` back 14 days. The first request tried to read `timestamp` from the source and failed with HTTP 400. We changed the script to read `@timestamp` and handle numbers and strings separately, then started over in two fresh environments. Leave your sample unchanged and use your own `min_t` and `max_t`. The requests and responses are available for both runs ([environment 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/requests.json) · [environment 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/requests.json)).

## Lab 1. Create the three Kibana sample jobs

1. In Machine Learning, create a job and select the `kibana_sample_data_logs` data view.
2. Select the preconfigured Kibana sample data web logs jobs. Check whether datafeeds will start automatically so you can use the same time range as in Lab 2.
   - `low_request_rate`: `low_count`
   - `response_code_rates`: `count`, partitioned by `response.keyword`
   - `url_scanning`: `high_distinct_count` over `clientip`
   - All three use a 1h bucket span.
3. Check that you have three jobs and three feeds. `url_scanning` counts distinct `url.keyword` values per IP. If the feeds have not started, open the three jobs and start their feeds with the bounds from Lab 2.

Both environments used the Kibana sample module to create these jobs ([environment 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e4-sample-jobs.json) · [environment 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e4-sample-jobs.json)). Only `low_request_rate` used `summary_count_field_name: doc_count`. It processed 1,216 aggregated rows. The other two jobs processed 14,074 records each.

## Lab 2. Three detectors in one advanced job

Run three detectors on the same logs in a single job.
The first detector builds a separate baseline for each response code (`partition`). The second compares each client IP with the population (`over`). The third looks for drops in total requests.

For the [model memory estimate](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory), apply the datafeed filter in Lab 0 and use the distinct response code and IP counts over the whole period for `<codes>` and `<ips>`.
Both fields also serve as influencers. Count distinct values in each one-hour UTC bucket and take the maximum for each field separately. Use those values for `<hourly_codes>` and `<hourly_ips>`. The [cardinality aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-cardinality-aggregation) returns estimates.

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "1h",
    "detectors": [
      { "function": "count", "partition_field_name": "response.keyword" },
      { "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" },
      { "function": "low_count" }
    ],
    "influencers": ["clientip", "response.keyword"]
  },
  "overall_cardinality":    { "response.keyword": <codes>, "clientip": <ips> },
  "max_bucket_cardinality": { "response.keyword": <hourly_codes>, "clientip": <hourly_ips> }
}
```

In each environment the overall counts for response codes and IPs were 3 and 1,001. The hourly maxima were 3 and 41. The estimate was `16mb`. The example sets a lab limit of `64mb`. Check your own estimate and available node capacity before creating the job and feed.

The [start datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed) includes `start` and excludes `end`. Replace the placeholders with integer millisecond values from Lab 0. Start at `min_t.value` and add one millisecond to `max_t.value` for the end so the feed includes every document at the last timestamp.

```json
PUT _ml/anomaly_detectors/lab-weblogs-advanced
{
  "description": "Lab: advanced job combining the three views of the sample module as three detectors",
  "groups": ["lab"],
  "analysis_config": {
    "bucket_span": "1h",
    "detectors": [
      { "detector_description": "Requests per response code",
        "function": "count", "partition_field_name": "response.keyword" },
      { "detector_description": "URL variety per client IP (population)",
        "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" },
      { "detector_description": "Overall request drop",
        "function": "low_count" }
    ],
    "influencers": ["clientip", "response.keyword"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "timestamp" },
  "model_plot_config": { "enabled": false },
  "results_index_name": "lab-weblogs-advanced"
}

PUT _ml/datafeeds/datafeed-lab-weblogs-advanced
{
  "job_id": "lab-weblogs-advanced",
  "indices": ["kibana_sample_data_logs"],
  "query": { "bool": { "filter": [ { "term": { "event.dataset": "sample_web_logs" } } ] } }
}

POST _ml/anomaly_detectors/lab-weblogs-advanced/_open

POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_start
{ "start": "<min_t.value>", "end": "<max_t.value + 1>" }
```

Once the feed stops and the job closes, compare the same hours across the four jobs. The `low_request_rate` job uses aggregated input, so its processed row count need not match the raw document count.

:::tip[Estimate versus actual usage]
After the job closed, [job statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) showed 14,074 processed records and memory status `ok` in both environments. Both `model_bytes` and `peak_model_bytes` were 25,034,752 bytes. The displayed limit was 67,108,864 bytes ([environment 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e2-lab2.json) · [environment 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e2-lab2.json)). The estimate fell short of the observed peak. A final reading cannot tell you how the status changed during the run.
:::

Find the combined job by its ID, `lab-weblogs-advanced`, or the `lab` group. Find the sample jobs by ID. In the `lab-weblogs-advanced` configuration, note the detector indices. Detector 0 counts requests per response code, 1 tracks URL diversity per IP and 2 looks for a drop in total requests.

## Lab 3. Querying and comparing results

```json
# Job status and model memory
GET _ml/anomaly_detectors/lab-weblogs-advanced/_stats

# Records: detector_index tells you which detector caught it (0, 1, 2)
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/records
{ "record_score": 50, "exclude_interim": true, "sort": "record_score", "desc": true, "page": { "size": 10 } }

# Use contributing values across detectors to decide where to investigate.
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/influencers
{ "influencer_score": 50, "sort": "influencer_score", "desc": true, "page": { "size": 10 } }

# Comparison 1: bucket scores of the single advanced job
GET _ml/anomaly_detectors/lab-weblogs-advanced/results/buckets
{ "anomaly_score": 50, "exclude_interim": true, "sort": "anomaly_score", "desc": true, "page": { "size": 5 } }

# Comparison 2: the three sample jobs combined with overall buckets
GET _ml/anomaly_detectors/low_request_rate,response_code_rates,url_scanning/results/overall_buckets
{ "top_n": 1, "overall_score": 50, "exclude_interim": true }
```

First, check in `_stats` that `model_size_stats.memory_status` is `ok` and that `data_counts.processed_record_count` matches what you expect.

Before comparing exceptions in Labs 4 and 5, [query the records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) again. The records request above shows at most 10 records scoring 50 or higher. Once each job closes, use the same analysis window, keep `exclude_interim: true` and remove `record_score`. Save every page, starting at `page.from` 0 and advancing by 10. Check the number of records collected against the response’s `count`. Distinguish a score that fell below 50 from a record that disappeared.

Each Lab 2 job produced 118 final records. We removed the score filter and saved all 12 pages ([environment 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e3-results.json) · [environment 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e3-results.json)). In both environments the two highest scores fell in the hour starting at 12:00 UTC on January 16, 2027.

| Detector and entity | Actual | Typical | Record score |
| --- | ---: | ---: | ---: |
| 1 · URLs for one IP | 88 | 1 | 99.62 |
| 0 · 404 responses | 101 | about 1.17 | 98.81 |

For detector 1 the values came from `causes[0]` on that record. The same IP and 404 led the influencer results, with scores that round to 99.62 and 98.81. Did that IP receive all 101 of the 404 responses?

In the source logs for that hour the distinct URL aggregation returned 88 for that IP. Filtering for 404 and grouping by IP yielded 100 responses for that IP and one for another. These results alone cannot establish scanning. Total requests reached 124 against an hourly median of 6. Detector 2, which looks for drops, had no record in that hour.

For the three sample jobs, [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) averages the highest `top_n` scores after taking each job’s maximum bucket score. Setting `top_n` to 1, 2 and 3 gave 3, 2 and 1 intervals scoring at least 50 in both environments. An average of at least 50 does not mean every job scored at least 50.

We saved only the top 100 of 222 influencer results and the top 100 of 1,460 buckets. See [chapter 04](../04-reading-results/) to select the same job and time range in Anomaly Explorer.

## Lab 4. Filters and custom rules

Record the timestamp, detector and entity for each case you would investigate in Lab 3. Predict which records should disappear. Would the rule for detector 0 apply to exactly 20 requests?

For each rule, create a fresh job and feed from Lab 2 with distinct IDs and a separate results index. Check that no calendar applies. Leave the job closed and the feed stopped until you apply the rule. Skip the stop and close requests below, use the new job ID in `_update` and `_open`, and keep only the detector under test in the `detectors` array of the `_update` request.

```json
# Register clients known to behave this way in a filter list
PUT _ml/filters/lab-trusted-clients
{ "description": "Known legitimate clients", "items": ["<legitimate IP 1>", "<legitimate IP 2>"] }

# Stop the datafeed and close the job before making changes
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close

# Detector 0 (count per response code): skip results below 20
# Detector 1 (population): skip results for legitimate clients (over field scope)
POST _ml/anomaly_detectors/lab-weblogs-advanced/_update
{
  "detectors": [
    { "detector_index": 0,
      "custom_rules": [ { "actions": ["skip_result"],
        "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 20 } ] } ] },
    { "detector_index": 1,
      "custom_rules": [ { "actions": ["skip_result"],
        "scope": { "clientip": { "filter_id": "lab-trusted-clients", "filter_type": "include" } } } ] }
  ]
}

POST _ml/anomaly_detectors/lab-weblogs-advanced/_open
```

Check the job configuration to make sure that only the detector under test has a custom rule (see [chapter 05](../05-noise-and-exceptions/#custom-rules)).
Check the [rule actions](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). With `skip_result` alone, the job skips the matching result and still updates the model. Start the feed over the same interval and compare the records with Lab 3. The rule for detector 0 applies to counts below 20. At exactly 20, the rule allows a result, but the model still has to flag an anomaly to produce a record.

## Lab 5. Calendars

To isolate the calendar, return to the Lab 2 configuration without custom rules. Create a fresh job and feed with new IDs and a different results index. If you also leave the Lab 4 rule enabled, you cannot attribute a change to either exception alone.

December 1 is a placeholder. The 9.6.0 replay logs start on December 6, so the example dates miss the entire sample. Set both UTC times to cover the interval you chose in Lab 3 and replace `<calendar-test-job-id>` with the new job ID. Register the event before you open the job and start the feed.

```json
PUT _ml/calendars/lab-maintenance
{ "description": "Lab: planned maintenance", "job_ids": ["<calendar-test-job-id>"] }

POST _ml/calendars/lab-maintenance/events
{
  "events": [
    { "description": "planned maintenance",
      "start_time": "2026-12-01T01:00:00Z", "end_time": "2026-12-01T03:00:00Z" }
  ]
}

GET _ml/calendars/lab-maintenance/events
```

Using the group name `lab` in `job_ids` applies the calendar to every job in the group. Use only the test job ID to preserve your baseline.
The [scheduled event API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events) defaults both `skip_result` and `skip_model_update` to `true`. Replay the same data and compare results inside and outside the maintenance window with Lab 3.

A [separate synthetic test](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py) fed 168 hourly values into a 9.6.0 `high_mean` job. We injected 150 at hour 144 and 100 at hour 160. Only the first spike represented maintenance. We tested a rule that skips results above 125 and a calendar covering just the first spike, separately. Which of the two injected hours should remain? Would a cutoff of 50 reveal the difference?

We [regrouped the final records](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/recount.py) from [run one](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run2.json) by hours since the start.

| Configuration | Hours with any record | Hours with a score of 50 or higher |
| --- | --- | --- |
| No exception | 144, 145, 146, 160 | 144, 160 |
| Rule only | 145, 146, 160 | 160 |
| Calendar only | 160, 161, 162 | 160 |
| Fresh job without exceptions | 144, 145, 146, 160 | 144, 160 |

Of the two injected hours, we expected only hour 160 to remain for each exception. Both runs matched that prediction. We noticed changes at other times after the test. With the calendar, records at hours 145 and 146 immediately after maintenance disappeared and new ones appeared at hours 161 and 162. A cutoff of 50 hides these changes. We did not establish missed incidents or a reduction in notifications.

[Decide whether to keep the exception](#key-takeaway)

## Lab 6. Alert rules (Kibana UI)

Before you start, check that at least one anomaly detection job is running and that you have permission to create and manage alert rules. If the historical run has ended and all jobs are closed, defer this exercise until you have a running test job. Keep the completed runs for comparison. To send notifications, configure a connector for the test destination first.

1. Follow the [alert rule instructions](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts). Open Stack Management → Rules and choose Anomaly detection. Select `lab-weblogs-advanced`, choose Bucket as the result type and start with severity 75.
2. Set the check interval to 1 hour to match the bucket span. Set Alert delay to 2 and turn on Flapping Detection. Click Test to preview how many alerts would have fired over the chosen period.
3. Create a second rule with Result type set to Record. Enter `partition_field_value: "404"` in Anomaly filter (KQL) and verify that only records for response code 404 match.
4. Limit the Anomaly detection jobs health rule to the jobs you created for this test. If you test an Index connector, use a dedicated index and match the rule executions to the documents written there.

To compare notifications from Labs 4 and 5, target each test job in turn. Keep the alert rule type, conditions and destination the same. Comparing Bucket with Record changes the alert criteria along with the exception.

A warning in the rule editor about a stopped datafeed does not establish that a health alert fired. The “Datafeed is not started” health check applies when the job is open but its datafeed is stopped. Check the job state and the scheduled end of the historical run ([article 06](../06-operations/#anomaly-detection-rule)). The preview cannot establish delivery. Leave delivery unconfirmed without a rule execution history and receipts.

## Lab 7. Checking forecasts

```json
# Sample job: a forecast is created
POST _ml/anomaly_detectors/low_request_rate/_open
POST _ml/anomaly_detectors/low_request_rate/_forecast
{ "duration": "7d" }

# Population-only job: error
POST _ml/anomaly_detectors/url_scanning/_open
POST _ml/anomaly_detectors/url_scanning/_forecast
{ "duration": "7d" }

# Job that mixes in a population detector
POST _ml/anomaly_detectors/lab-weblogs-advanced/_open
POST _ml/anomaly_detectors/lab-weblogs-advanced/_forecast
{ "duration": "7d" }
```

Submit the seven-day requests one at a time. Save the `forecast_id` or error from each response. For successful requests, wait for completion and count the result documents for that ID. In both 9.6.0 environments the two sample jobs used the Lab 2 window. The combined job figures came from a [separate replay](#repeating-forecasts-and-restore-with-fixed-web-logs) with a slightly wider window.

| Job | Result in each environment |
| --- | --- |
| `low_request_rate` | 7 days × 24 hours, or 168 rows |
| `url_scanning` | Population forecast rejected, HTTP 400 |
| Combined `e-advanced` | Detector 0 returned 168 rows for each of 200, 404 and 503. Detector 2 returned 168, for 672 in total. Detector 1 returned none. |

The [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) excludes jobs with `over_field_name` from support. The mixed job returned forecasts for other detectors in this version. That does not establish support for population forecasts. Put the series you intend to forecast in a separate job.

Open `low_request_rate` in Single Metric Viewer. Distinguish the seven forecast days after training from the observed values. Row counts cannot tell you how accurate a forecast is. Compare predictions with actual values for the same timestamps when they arrive.

## Lab 8. Snapshot restore and reset

Export the test job’s results. Stop any running feed and close the job if it is open. Choose just one of the following operations, [revert](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot) or [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job). The revert example deletes intervening results and lets the job accept data from that interval again. Reset removes model state and results. Skip the stop and close requests if the feed has stopped and the job is closed.

To replay from a particular bucket, check the [`model_snapshots`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-model-snapshots) response first. The `timestamp` field gives the snapshot creation time. Check that both the last input the job processed (`latest_record_time_stamp`) and the last bucket result (`latest_result_time_stamp`) predate the start of that bucket. If you can’t verify this, hold off on the revert request below.

```json
GET _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots

POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close

POST _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots/<snapshot_id>/_revert
{ "delete_intervening_results": true }

```

```json
# Keep the configuration, delete results and the model, and train again from scratch
POST _ml/anomaly_detectors/lab-weblogs-advanced/_reset
```

## Repeating forecasts and restore with fixed Web logs

The [separate replay](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local) created a combined `e-advanced` job in each environment. It used the Lab 2 detectors but started the feed one millisecond before the first log and ended it one hour after the last log. Lab 2 ended just one millisecond after the last log. Each replay processed 14,074 records ([environment 1](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run1/e1-replay.json) · [environment 2](https://github.com/Munsik/engineering-notes/blob/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local/results/run2/e1-replay.json)).

| Observation | Environment 1 | Environment 2 |
| --- | ---: | ---: |
| Final records | 118 | 118 |
| Third score | 97.03 | 97.03 |
| Fifth score | 91.92 | 77.05 |
| Scores of 80 or higher | 5 | 4 |
| Before revert → after revert → after reset | 118 → 118 → 0 | 118 → 118 → 0 |

We expected the third score to be within 0.005 of 97.24162. Both replays returned 97.02662. The jobs using the Lab 2 window returned 97.02662 and 97.24162 respectively for third place. We cannot explain the difference.

**Both jobs still had 118 records immediately after the revert.** In both snapshots the latest input time was 2027-02-04 21:45:26 UTC, 749 milliseconds before the last log. The latest result time was 20:00 UTC that day. Both times were after the January 16 interval under investigation. Equal counts alone cannot establish that all results matched. Compare the final records before and after the revert before replaying data. To distinguish the two operations, the test also ran a reset after the revert.

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/1641fc77288ce03dd93e7308c55f7ec593a0eca8/labs/editorial-103/revert-and-context), we took a snapshot after the first 168 of 192 hours. In both runs the final 24 hours yielded four final records before the revert, zero immediately after reverting with deletion enabled, four after replay and zero after reset. All four timestamps and scores matched their original values.

The [first](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) and [second](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json) runs took place back to back on one cluster on 2026-12-18. The [collector](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/hands.py) saved only the top five records and did not count records immediately after the revert. The two new environments cannot fill those gaps.

If you only have the top five records and the fifth scored at least 80, at least five qualify. Query again with a score filter to get the exact count.

When you repeat the test, hold the time range and interim result setting fixed. Set `record_score` to 80 in the [get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) and save the response’s `count`. Count notifications separately.

Both runs on 2026-12-18 produced 672 seven-day forecast rows for the combined job and 168 for the `low_count` variant. These runs were consecutive on one cluster, so we did not count them as independent environments.

On 2026-12-27 we also tested single-detector variants of the combined job. The `low_count` variant returned 168 forecast rows over seven days in each environment. The population-only variant returned HTTP 400. The `low_request_rate` sample job in Lab 1 used aggregated data. The `low_count` variant here used raw logs. The two population jobs used the same data filter but covered different periods. The sample job used only `clientip` as an influencer. This variant also used `response.keyword`.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[Decide whether to keep the exception](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If you enabled the rule and calendar together, you cannot attribute a change to either one alone. Hold off on rollout if you have compared only the top results.**

First, have the ML operator save every final record from the baseline job with no exceptions. To isolate the calendar, restore the settings from before the rule change in a fresh job and add only the calendar. In a second copy of the baseline, apply only the rule. Keep the logs and time window identical. Compare each job with the baseline by timestamp, detector and entity.

In both runs of the synthetic test the rule and calendar produced the same set of hours scoring at least 50. The full records showed that the calendar job lost records for the two hours after maintenance and gained records in two other hours. Reconsider rollout only when the missing cases match your predictions and you can explain the new results.

The records cannot tell us whether notification counts changed or by how much. To find out, compare alert rule execution logs with delivery receipts for the same period.

</aside>

| Decision | Guide |
| --- | --- |
| Labs 1 and 2 | Put symptoms you want to see together in one advanced job. Split out metrics that need aggregation input or forecasting |
| Lab 3 | Use influencer scores to prioritize the investigation. Check the IP and response code together in the raw logs. |
| Lab 4 | Limit rules to known-good IPs or specific counts. Add `skip_model_update` to skip model updates as well. |
| Lab 5 | Put known events in a calendar before they are analyzed |
| Lab 6 | Set up separate rules for anomalies and job health. |
| Lab 7 | Keep the series you forecast in a job separate from population analysis |
| Lab 8 | Restore a snapshot to return to an earlier model or reset the job to retrain from scratch. |

## Lab 9. Clean up

Disable the test alert rules first and save the results and receipts. The example below cleans up one baseline job. Use the IDs you created for the other jobs in Labs 4 and 5. Skip the stop and close requests if the feed has stopped and the job is closed. Check all jobs that reference the filter or calendar and delete only resources dedicated to this lab. Stop if ownership is unclear. Before [deleting the filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-delete-filter), remove its references from the rules in any test jobs you plan to keep. Otherwise, delete the test jobs that reference it first.

```json
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close
DELETE _ml/datafeeds/datafeed-lab-weblogs-advanced
DELETE _ml/anomaly_detectors/lab-weblogs-advanced
DELETE _ml/calendars/lab-maintenance
DELETE _ml/filters/lab-trusted-clients
```

Remove the three sample jobs you created from the Jobs list.
