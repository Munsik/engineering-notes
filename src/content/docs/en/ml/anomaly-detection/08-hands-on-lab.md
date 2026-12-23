---
title: "Practicing Elasticsearch anomaly detection with Kibana web logs"
description: "Compare three separate jobs with one job running three detectors on Kibana sample logs. Test rules and calendars separately and distinguish results from notifications."
translatedFrom: 672f0d5062b89505adcca6e5ebad39aa5f86d502
sidebar:
  label: 08. Hands-on lab
  order: 8
---

You want to exclude an anomaly in Kibana’s sample web logs. Which results disappear when you apply a rule or a calendar to the same interval? Save the original results to compare against each test.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. The original results and screenshots came from Elastic Cloud Hosted 9.5.5. We did not rerun the revised end time or the separate exception tests on that deployment. Sample data timestamps are based on the date the data was added, so your dates will differ. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql) was checked with this lab's job results on Elastic Cloud Hosted 9.6.0 on December 14, 2026.

On December 23, 2026, we rechecked datafeed time bounds, exceptions and forecast restrictions against the official documentation.
- Two follow-up runs on a local Elasticsearch 9.6.0 instance covered Web logs forecasts and snapshot restore.

Even if you can view sample data, check whether your subscription lets you run ML jobs. The matrices list machine learning anomaly detection under Platinum and Enterprise. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)

[Console commands for the exercise](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[Key takeaway](#key-takeaway)

## Setup

- Use Kibana Dev Tools Console in an isolated lab. To [create the datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), you need the `manage_ml` cluster privilege and `read` on the sample index.
- The data is the [Kibana sample Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) (`kibana_sample_data_logs`). Add it from the sample data screen on the Kibana home page. The field names used below (`timestamp`, `clientip`, `url.keyword`, `response.keyword`, `event.dataset`) match Kibana's sample job configuration. [Keep the same Web logs installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) for both trials. Each job processed 14,074 documents per run in the 9.6.0 replay. A reinstall can shift the time range even if the count stays the same.
- The sample data includes future timestamps. When you start a datafeed, do not run it in real time (No end time). Always set `end`.
- Create three sample jobs in Kibana (Lab 1). Analyze the same metrics in a single advanced job (Lab 2), then compare the results (Lab 3).
- The Dev Tools requests on this page are collected in order in [`labs/anomaly-detection/hands-on-lab.console`](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console) in the repository. Run one request at a time. Adjust the end time in Lab 2 and the scheduled event in Lab 5 as described below. Its descriptions and comments are in Korean.

:::note[Elastic Stack 9.6 and later, Elastic Cloud Serverless]
Instead of the results APIs in Lab 3, you can use the [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql).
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
The original lab covered about two months of logs. The 14,074 documents contained 3 response codes, 1,001 client IPs and 448 URLs.

## Lab 1. Create the three Kibana sample jobs

1. In Machine Learning → Anomaly Detection → Jobs, click Create job and choose Kibana Sample Data Logs as the data view.
2. Under Use preconfigured jobs at the top, you will see "Kibana sample data web logs". Click it and click Create Jobs with the defaults. This creates three jobs and three datafeeds.
   - `low_request_rate`: `low_count`
   - `response_code_rates`: `count`, partitioned by `response.keyword`
   - `url_scanning`: `high_distinct_count` over `clientip`
   - All three use a 1h bucket span.
3. In the Jobs list, expand each job, open the JSON tab and check the detector and datafeed settings. Only `low_request_rate` uses aggregated input (`summary_count_field_name: doc_count`).

![The Create job screen. The Kibana sample data web logs preconfigured job is at the top, and the seven wizards are below.](../../../../../assets/ml-ad/kibana-job-wizards.jpg)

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

Now create the job and the datafeed. Set `model_memory_limit` with headroom above the estimate.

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
After the combined job closed in the 9.6.0 replay, [job statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) showed `model_bytes` of 25,690,112 bytes in run one and 25,165,824 in run two. The saved responses omit `peak_model_bytes`. Before choosing a limit, record the estimate request and response, peak usage and memory status for the same job.
:::

Search for `groups:(lab)` to see the jobs in the `lab` group. Find any sample jobs outside the group by ID.

![The Jobs list filtered by groups:(lab), showing lab-weblogs-advanced and the three sample jobs.](../../../../../assets/ml-ad/jobs-list.jpg)

Expand `lab-weblogs-advanced` and open the Job config tab to see the three detectors and their split settings.

![The Job config tab of lab-weblogs-advanced. Detectors lists count partition, high_distinct_count over clientip and low_count with their detector descriptions, which were written in Korean when this screenshot was taken.](../../../../../assets/ml-ad/job-config.jpg)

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

In the original lab, two detectors reported high scores for the same one-hour bucket.

| Detector | Entity | Actual | Typical | Record score |
| --- | --- | --- | --- | --- |
| 1 (URL variety per client IP) | One client IP | 88 URLs | 1 | 99 |
| 0 (requests per response code) | 404 | 101 | about 1.2 | 98 |

The same IP (100) and 404 (99) led the influencer results. Did that IP receive all 101 responses with a 404 status? Check the IP and response code together in the logs for that hour before attributing the spike to scanning.
Total requests rose sharply that hour. Detector 2 (`low_count`) looks for drops and reported no anomaly.

For these one-hour buckets, [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) averages the top `top_n` scores after taking the maximum per job. With 1, 2 and 3 jobs in the average, we saw 3, 2 and 1 intervals scoring at least 50, respectively. An average of 50 does not mean every job scored at least 50.

Open `lab-weblogs-advanced` in Kibana Anomaly Explorer to see the same thing on screen (screenshots are in [article 04](../04-reading-results/)).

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

In Kibana’s Anomalies table, select Actions → Configure job rules to verify that only the intended detector has a rule (see [article 05](../05-noise-and-exceptions/#custom-rules)).
Check the [rule actions](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). With `skip_result` alone, the job skips the matching result and still updates the model. Start the feed over the same interval and compare the records with Lab 3. The rule for detector 0 applies to counts below 20. At exactly 20, the rule allows a result, but the model still has to flag an anomaly to produce a record.

## Lab 5. Calendars

To test the calendar alone, restore the original rule settings first. If you keep the rule from Lab 4 and add a calendar, you can’t tell which exception changed the results. Create a fresh job and feed from the Lab 2 configuration without custom rules. Use new IDs and a separate results index.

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

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py) on Elasticsearch 9.6.0, each `high_mean` job processed 168 hourly observations. The value spiked to 150 at hour 144 and to 100 at hour 160. We treated only the first spike as maintenance. The baseline produced four final anomaly records. Skipping results for values above 125 left three records. Scheduling just the first spike’s hour on a calendar also left three. Only the second spike’s timestamp appeared in both sets. The counts hid that difference in both runs. We did not test notification delivery.

## Lab 6. Alert rules (Kibana UI)

1. In the Jobs list, open the menu on the `lab-weblogs-advanced` row and click Create alert rule, or choose Anomaly detection under Stack Management → Rules → Create rule. Start with Result type Bucket and Severity 75.
2. Set the check interval to 1 hour to match the bucket span. Set Alert delay to 2 and turn on Flapping Detection. Click Test to preview how many alerts would have fired over the chosen period.
3. Create a second rule with Result type set to Record. Enter `partition_field_value: "404"` in Anomaly filter (KQL) and verify that only records for response code 404 match.
4. Limit the Anomaly detection jobs health rule to the jobs you created for this test. If you test an Index connector, use a dedicated index and match the rule executions to the documents written there.

To compare notifications from Labs 4 and 5, target each test job in turn. Keep the alert rule type, conditions and destination the same. Comparing Bucket with Record changes the alert criteria along with the exception.

After a historical run, you may see “The datafeed is not started” ([article 06](../06-operations/#anomaly-detection-rule)). The preview cannot establish delivery. Leave delivery unconfirmed without a rule execution history and receipts.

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

These were the results on 9.5.5.

| Job | Result |
| --- | --- |
| `low_request_rate` | Works. 7 days × 24 hours = 168 forecast values |
| `url_scanning` | Error: `Forecast is not supported for population analysis` |
| `lab-weblogs-advanced` | The lab notes report 672 predictions. The breakdown by detector is unknown. |

The [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) does not support forecasting jobs with `over_field_name`. Even when a mixed job returns results, the total cannot tell us which detectors contributed. Use a separate job for the series you need to forecast.
To see forecast results, click the Forecast button in Single Metric Viewer.

![Single Metric Viewer for low_request_rate. A teal forecast continues for a week to the right of the gray model bounds.](../../../../../assets/ml-ad/smv-forecast.jpg)

## Lab 8. Snapshot restore and reset

Choose either [revert](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot) or [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) below. Export the results and close the disposable job first. This revert request deletes results since the snapshot. Reset deletes all model state and results.

```json
GET _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots

POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close

POST _ml/anomaly_detectors/lab-weblogs-advanced/model_snapshots/<snapshot_id>/_revert
{ "delete_intervening_results": true }

# Keep the configuration, delete results and the model, and train again from scratch
POST _ml/anomaly_detectors/lab-weblogs-advanced/_reset
```

## Repeating forecasts and restore with fixed Web logs

We installed Kibana 9.6.0 sample logs once and ran two fresh sets of jobs over the same 14,074 documents. Sample timestamps spanned 2026-12-06 to 2027-02-04 UTC. In each run the combined hourly job with three detectors produced 118 records and peaked at 99.62. It had one snapshot. After reverting to it and then resetting, zero records remained.

In [run one](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json), the [collector](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/hands.py) saved only the five highest-scoring records from the combined job, in descending order. If you investigate scores of 80 or higher, how many of the 118 records qualify?

In the first run, **exactly four** qualify. The fourth scored 94.70 and the fifth scored 77.05, so every remaining score was below 80. In the second run, **at least five** qualify. The fifth scored 84.74 and we lack the other 113 scores. Both fifth-place records have the same timestamp and detector index. We can’t establish whether they refer to the same entity or why the scores differed.

When you repeat the test, hold the time range and interim result setting fixed. Set `record_score` to 80 in the [get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) and save the response’s `count`. Count notifications separately.

Seven-day forecasts returned 168 prediction documents for low_count alone and 672 for the combined job each time. Population alone returned HTTP 400. Each row represents a series at a point in time. A higher row count alone tells you nothing about forecast accuracy. Separate forecastable series and check against actual values. Reinstalling samples shifts timestamps. UI steps and calendar setup were outside this replay.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[Decide whether to keep the exception](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If notifications dropped after you applied a rule and a calendar together, hold off on rollout.** You can’t tell which change reduced notifications.

Have the ML operator save a baseline for the same logs and time window without exceptions. Test the rule alone. To isolate the calendar, restore the original rule settings and add only the event to a fresh job with no custom rules. The rule in this lab suppresses results. The calendar also skips model updates by default.

Keep the rollout on hold if you lack a baseline or lose a case outside the exception. Match timestamps, detectors and entities. Reconsider rollout only if the missing cases match your predictions exactly. Check alert rule execution logs against receipts to verify delivery.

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

Disable the test alert rules first. Save the results and receipts, then remove the rules, jobs and feeds you created using their individual IDs. Check that you created the calendar and filter below and that no other job uses them. Stop if ownership is unclear.

```json
POST _ml/datafeeds/datafeed-lab-weblogs-advanced/_stop
POST _ml/anomaly_detectors/lab-weblogs-advanced/_close
DELETE _ml/datafeeds/datafeed-lab-weblogs-advanced
DELETE _ml/anomaly_detectors/lab-weblogs-advanced
DELETE _ml/calendars/lab-maintenance
DELETE _ml/filters/lab-trusted-clients
```

Remove the three sample jobs you created from the Jobs list. Delete any test jobs that reference a filter before deleting that filter.
