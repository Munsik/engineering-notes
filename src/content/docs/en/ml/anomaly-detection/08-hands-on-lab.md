---
title: "Practicing Elasticsearch anomaly detection with Kibana web logs"
description: "Compare three separate jobs with one job running three detectors on Kibana sample logs. Test rules and calendars separately and distinguish results from notifications."
translatedFrom: 210861f9cb5f90f9c44278d512d9f2bda2c55391
sidebar:
  label: 08. Hands-on lab
  order: 8
---

You want to exclude an anomaly in Kibana’s sample web logs. Which results disappear when you apply a rule or a calendar to the same interval? Save the original results so you can compare the two runs.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. The original results and screenshots came from Elastic Cloud Hosted 9.5.5. We did not rerun the revised end time or the separate exception tests on that deployment. Sample data timestamps are based on the date the data was added, so your dates will differ. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql) was checked with this lab's job results on Elastic Cloud Hosted 9.6.0 on December 14, 2026.

On December 23, 2026, we rechecked datafeed time bounds, exceptions and forecast restrictions against the official documentation.
- Follow-up on Elasticsearch 9.6.0 (local) covered Web logs forecasts and snapshot restore.

Viewing sample data alone does not establish that a job can run. The matrices list machine learning anomaly detection under Platinum and Enterprise. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)

[Console commands for the exercise](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[Key takeaway](#key-takeaway)

## Setup

- Use Kibana Dev Tools Console in an isolated lab. To [create the datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), you need the `manage_ml` cluster privilege and `read` on the sample index.
- The data is the [Kibana sample Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) (`kibana_sample_data_logs`). Add it from the sample data screen on the Kibana home page. The field names used below (`timestamp`, `clientip`, `url.keyword`, `response.keyword`, `event.dataset`) match Kibana's sample job configuration. [Keep the same Web logs installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) for both trials. Each job processed 14,074 documents per run in the 9.6.0 replay. A reinstall can shift the time range even if the count stays the same.
- The sample data includes future timestamps. When you start a datafeed, do not run it in real time (No end time). Always set `end`.
- The flow: create the three Kibana sample jobs (Lab 1), build the same views as one advanced job (Lab 2), then compare the two (Lab 3).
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
When I ran it, there were 14,074 documents over about two months, with 3 response codes, 1,001 client IPs and 448 URLs.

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

This lab puts the views of the three sample jobs into one job as three detectors.
Each detector splits differently (`partition`, `over`, none), so the multi-metric wizard cannot build this.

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

The most striking thing in my results happened within one hour. Two detectors produced high scores in the same bucket.

| Detector | Entity | Actual | Typical | Record score |
| --- | --- | --- | --- | --- |
| 1 (URL variety per client IP) | One client IP | 88 URLs | 1 | 99 |
| 0 (requests per response code) | 404 | 101 | about 1.2 | 98 |

The same IP (100) and 404 (99) led the influencer results. Did that IP receive all 101 responses with a 404 status? Check the IP and response code together in the logs for that hour before attributing the spike to scanning.
Total requests also rose sharply at this time, but detector 2 (`low_count`), which only looks at drops, caught nothing.

For these one-hour buckets, [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) averages the top `top_n` scores after taking the maximum per job. With 1, 2 and 3 jobs in the average, we saw 3, 2 and 1 intervals scoring at least 50, respectively. An average of 50 does not mean every job scored at least 50.

Open `lab-weblogs-advanced` in Kibana Anomaly Explorer to see the same thing on screen (screenshots are in [article 04](../04-reading-results/)).

## Lab 4. Filters and custom rules

Record the timestamp, detector and entity for each case you would investigate in Lab 3. Predict which records should disappear. Test one detector change at a time. Create a fresh job and feed from Lab 2 with distinct IDs and a separate results index. Apply the selected rule before opening the job. The example below updates an existing job. For a fresh copy, skip the stop and close requests, substitute its ID in `_update` and `_open`, and keep only the entry under test in the `detectors` array.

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

Note that rules are attached to each detector separately. In Kibana, click Actions → Configure job rules on a row of the Anomalies table to see the rule you just added (screenshot in [article 05](../05-noise-and-exceptions/#custom-rules)).
Check the [rule actions](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). With `skip_result` alone, the job skips the matching result and still updates the model. Start the feed over the same interval and compare the records with Lab 3.

## Lab 5. Calendars

Use another fresh job without custom rules. December 1 is a placeholder. The 9.6.0 replay logs start on December 6, so the example dates miss the entire sample. Set both UTC times to cover the interval from Lab 3 and replace `<calendar-test-job-id>` with this test job’s ID. Register the event before analysis starts.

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

Putting the job group (`lab`) in `job_ids` applies the calendar to every job in that group.
The [scheduled event API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events) defaults both `skip_result` and `skip_model_update` to `true`. Replay the same data and compare results inside and outside the maintenance window with Lab 3.

## Lab 6. Alert rules (Kibana UI)

1. In the Jobs list, open the menu on the `lab-weblogs-advanced` row and click Create alert rule, or choose Anomaly detection under Stack Management → Rules → Create rule. Start with Result type Bucket and Severity 75.
2. Set the check interval to 1 hour, the same as the bucket span, set Alert delay to 2, and turn on Flapping Detection. Click Test to preview how many alerts would have fired over the chosen period.
3. Create another rule with Result type Record, and put `partition_field_value: "404"` in Anomaly filter (KQL) so that only one response code triggers alerts.
4. Limit the Anomaly detection jobs health rule to the jobs you created for this test. If you test an Index connector, use a dedicated index and match the rule executions to the documents written there.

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

Seven-day forecasts returned 168 prediction documents for low_count alone and 672 for the combined job each time. Population alone returned HTTP 400. Counts sum rows across series and timestamps. More rows imply no accuracy gain. Separate forecastable series and check against actual values. Reinstalling samples shifts timestamps. UI steps and calendar setup were outside this replay.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[Decide whether to keep the exception](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold the change if a case outside the exception disappears or you lack a baseline.**

As the operator, save results for the same logs and time window without exceptions. Test each change separately. The rule above suppresses results, while the calendar also skips model updates by default. Match timestamps, detectors and entities. Reconsider the change if only the intended cases disappear. Verify delivery separately against rule executions and receipts.

</aside>

| Decision | Guide |
| --- | --- |
| Labs 1 and 2 | Put symptoms you want to see together in one advanced job. Split out metrics that need aggregation input or forecasting |
| Lab 3 | Candidate root-cause entities by influencer score, starting with those that appear across detectors |
| Lab 4 | Drop known-good clients and small counts from results with a filter list and custom rules. Use `skip_model_update` if they must also stay out of training |
| Lab 5 | Put known events in a calendar before they are analyzed |
| Lab 6 | An Anomaly detection rule together with a jobs health rule |
| Lab 7 | Keep the series you forecast in a job separate from population analysis |
| Lab 8 | Revert a snapshot if the model breaks; reset to retrain from scratch |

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

Delete the three sample jobs from the Jobs list. A filter may fail to delete while a job uses it, so delete the jobs first.
Also delete the rules you created under Stack Management → Rules.
