---
title: "Practicing Elasticsearch anomaly detection with Kibana web logs"
description: "Compare three separate jobs with one job running three detectors on Kibana sample logs. Test rules and calendars separately and distinguish results from notifications."
translatedFrom: 21be7b55d1e30ec52d575d2278f70b71da1f7650
sidebar:
  label: 08. Hands-on lab
  order: 8
---

You want to exclude an anomaly in Kibana’s sample web logs. Which results disappear when you apply a rule or a calendar to the same interval? Save the original results to compare against each test.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. The original results and screenshots came from Elastic Cloud Hosted 9.5.5. We did not rerun the revised end time or the separate exception tests on that deployment. Sample data timestamps are based on the date the data was added, so your dates will differ. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql) was checked with this lab's job results on Elastic Cloud Hosted 9.6.0 on December 14, 2026.

On December 23, 2026, we rechecked datafeed time bounds, exceptions and forecast restrictions against the official documentation.
- Earlier, on December 18, 2026, two runs back to back on one local Elasticsearch 9.6.0 trial cluster covered Web logs forecasts and snapshot restore.
- On 2026-12-27, we installed the sample in two independent fresh 9.6.0 environments and repeated the same checks and the Lab 2, 3 and 7 requests once in each, keeping every full response ([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local)).

Even if you can view sample data, check whether your subscription lets you run ML jobs. On self-managed deployments and Elastic Cloud Hosted, anomaly detection jobs and the alert rules in Lab 6 require Platinum or Enterprise. The separate synthetic test in Lab 5 ran under an active trial license. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 24, 2026)

[Console commands for the exercise](https://github.com/Munsik/engineering-notes/blob/7e891b7f7c49af5a90a7c1d4f83722a606544981/labs/anomaly-detection/hands-on-lab.console)
:::

[Key takeaway](#key-takeaway)

## Setup

- Use Kibana Dev Tools Console in an isolated lab. To [create the datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), you need the `manage_ml` cluster privilege and `read` on the sample index.
- The data is the [Kibana sample Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) (`kibana_sample_data_logs`). Add it from the sample data screen on the Kibana home page. The field names used below (`timestamp`, `clientip`, `url.keyword`, `response.keyword`, `event.dataset`) match Kibana's sample job configuration. [Keep the same Web logs installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) for both trials. Each job processed 14,074 documents per run in the 9.6.0 replay (one installation, two runs on one cluster). That replay started each feed 1 ms before `min_t.value` and set the end 1 hour after `max_t.value`, which differs from the end time procedure in Lab 2. A reinstall can shift the time range even if the count stays the same. Reinstalling in two fresh environments on 2026-12-27 gave the same counts and span, with timestamps exactly 14 days later.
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
In the 9.6.0 replay, this aggregation returned 3 response codes, 1,001 client IPs and 448 URLs over about two months of logs.

## Lab 1. Create the three Kibana sample jobs

1. In Stack Management → Anomaly Detection Jobs, click Create job and choose Kibana Sample Data Logs as the data view.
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
After the combined job closed in the 9.6.0 replay, [job statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) showed `model_bytes` of 25,690,112 bytes in run one and 25,165,824 in run two. The collector saved only `model_bytes`, so `peak_model_bytes` is unknown. Before choosing a limit, record the estimate request and response, peak usage and memory status for the same job.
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

Before comparing exceptions in Labs 4 and 5, [query the records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) again. The records request above shows at most 10 records scoring 50 or higher. Once each job closes, use the same analysis window, keep `exclude_interim: true` and remove `record_score`. Save every page, starting at `page.from` 0 and advancing by 10. Check the number of records collected against the response’s `count`. Distinguish a score that fell below 50 from a record that disappeared.

In the single run of the original lab on Elastic Cloud Hosted 9.5.5, two detectors reported high scores for the same one-hour bucket. The repository has no raw responses for the 9.5.5 values in this section (the table below, influencers, detector 2 and the overall bucket counts). In the 9.6.0 replay, detectors 1 and 0 also scored 99.62 and 98.81 in the bucket starting at 2027-01-16 12:00 UTC, but the collector did not save actual or typical values. On 2026-12-27 we aligned the sample timestamps with the 2026-12-18 installation and reran the analysis in two independent environments. The two records had actual values of 88 and 101 and typical values of 1 and about 1.17. The raw logs for that hour also showed 88 distinct URLs for that IP and 101 responses with a 404 status. The numbers match the 9.5.5 table, but they come from analysing the same sample on 9.6.0 and do not replace the 9.5.5 raw responses.

| Detector | Entity | Actual | Typical | Record score |
| --- | --- | --- | --- | --- |
| 1 (URL variety per client IP) | One client IP | 88 URLs | 1 | 99 |
| 0 (requests per response code) | 404 | 101 | about 1.2 | 98 |

On 9.5.5, the same IP (100) and 404 (99) led the influencer results. In the two environments they scored 99.62 and 98.81. Did that IP receive all 101 responses with a 404 status? Aggregating the raw logs for that hour by IP and response code in both environments showed 100 from that IP and 1 from another IP. Check the raw logs like this before attributing the spike to scanning.
Total requests rose sharply that hour. In both environments that hour had 124 requests, far above the hourly median of 6. On 9.5.5, detector 2 (`low_count`), which looks for drops, reported no anomaly, and in both environments this bucket had no detector 2 record. Detector 2 peaked in another bucket (2027-01-05 12:00).

For these one-hour buckets, [overall buckets](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) averages the top `top_n` scores after taking the maximum per job. In the single 9.5.5 run, with 1, 2 and 3 jobs in the average, we saw 3, 2 and 1 intervals scoring at least 50, respectively. Running the three Kibana sample jobs over the same interval in two environments on 2026-12-27 also gave 3, 2 and 1. An average of 50 does not mean every job scored at least 50.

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

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py) on Elasticsearch 9.6.0, each `high_mean` job processed 168 hourly observations. The value spiked to 150 at hour 144 and to 100 at hour 160. We treated only the first spike as maintenance. We tested a rule that skipped results for values above 125 and, separately, a calendar covering just the first spike’s hour. Would the cutoff of 50 in Lab 3 reveal the difference?

We [regrouped the final records](https://github.com/Munsik/engineering-notes/blob/747068ca5f8a67f6c2ea49a776639b7d440cd6cc/labs/editorial-103/context-cut/recount.py) from [run one](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/c90476d77b97f189f57013325d644192a29f1c98/labs/editorial-103/rank-and-calendar/run2.json) by hours since the start.

| Configuration | Hours with any record | Hours with a score of 50 or higher |
| --- | --- | --- |
| No exception | 144, 145, 146, 160 | 144, 160 |
| Rule only | 145, 146, 160 | 160 |
| Calendar only | 160, 161, 162 | 160 |

In both runs, the filtered results suggest that only the maintenance hour disappeared. The full comparison shows that the calendar job also lost records at hours 145 and 146 and gained records at hours 161 and 162. You still need to check whether those differences represent missed incidents. We did not test notification delivery.

[Decide whether to keep the exception](#key-takeaway)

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

These were the results from a single run on 9.5.5. The repository has no raw responses for them. Repeating with the Kibana sample jobs in two independent environments on 2026-12-27 again gave 168 for `low_request_rate` and the same 400 error for `url_scanning`. In those two environments the combined job’s 672 forecast rows were 168 for each of the 3 response codes of detector 0 and 168 for detector 2, with none for population detector 1. The [9.6.0 replay](#repeating-forecasts-and-restore-with-fixed-web-logs) used the Lab 2 configuration and single-detector variants of it instead of the sample jobs, and both runs produced the same counts and error.

| Job | Result |
| --- | --- |
| `low_request_rate` | Works. 7 days × 24 hours = 168 forecast values |
| `url_scanning` | Error: `Forecast is not supported for population analysis` |
| `lab-weblogs-advanced` | 672 predictions. The breakdown by detector is unknown. |

The [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) does not support forecasting jobs with `over_field_name`. Even when a mixed job returns results, the total cannot tell us which detectors contributed. Use a separate job for the series you need to forecast.
To see forecast results, click the Forecast button in Single Metric Viewer.

![Single Metric Viewer for low_request_rate. A teal forecast continues for a week to the right of the gray model bounds.](../../../../../assets/ml-ad/smv-forecast.jpg)

## Lab 8. Snapshot restore and reset

Close the disposable job and export its results. Choose either [revert](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-revert-model-snapshot) or [reset](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-reset-job) below. The example revert request deletes results since the snapshot so the job can accept data for that period again. Reset deletes all model state and results.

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

On 2026-12-18 we installed Kibana 9.6.0 sample logs once and ran two fresh sets of jobs back to back on the same cluster over the same 14,074 documents. Sample timestamps spanned 2026-12-06 to 2027-02-04 UTC. In each run the combined hourly job with three detectors produced 118 records and peaked at 99.62.

In both runs, the job created its only snapshot on 2026-12-18. Yet the highest-scoring record before the revert came from the bucket starting at 12 noon UTC on January 16, 2027. The sample includes future timestamps. The saved snapshot lists contain only IDs and creation times, so we can’t tell whether either snapshot would take the model back to a point before that bucket.

On 2026-12-27 we aligned the sample timestamps with the 2026-12-18 installation and [repeated](https://github.com/Munsik/engineering-notes/tree/01b6dbf3e082c89bfa33202ef5450d5caa345088/labs/anomaly-detection/hands-on-lab/rerun-local) this in two independent environments. Both runs again had 118 records and the same first and second scores (99.62, 98.81). The third (detector 2, 2027-01-05 12:00) was 97.03 in both runs, unlike 97.24 on 2026-12-18, and the fifth was 91.92 and 77.05. Lower-ranked scores can vary between runs even with the same input and image. This time we kept the full snapshot response. Its latest record time matched the last log, and the count was 118 both immediately before and after the revert and 0 after the reset.

**We measured zero records after the reset.** Neither run counted records immediately after the revert, so we don’t know how many it removed. Run the Lab 3 records query without the score filter for the same interval immediately before and after the revert. With 10 records per page, increase `page.from` by 10 each time. Compare all final records before replaying any data.

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/1641fc77288ce03dd93e7308c55f7ec593a0eca8/labs/editorial-103/revert-and-context) on an Elasticsearch 9.6.0 trial, we took a snapshot after processing the first 168 of 192 hours. In both runs, the final 24 hours yielded four final records before the revert, zero immediately after reverting with deletion enabled, four after replaying the same data and zero after reset. All four timestamps and scores matched their original values. This result does not tell us the post-revert count for the earlier Web logs runs.

In [run one](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json), the [collector](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/hands.py) saved only the five highest-scoring records from the combined job, in descending order. If you investigate scores of 80 or higher, how many of the 118 records qualify?

In the first run, **exactly four** qualify. The fourth scored 94.70 and the fifth scored 77.05, so every remaining score was below 80. In the second run, **at least five** qualify. The fifth scored 84.74 and we lack the other 113 scores. In the two environments on 2026-12-27, counting with `record_score: 80` gave 5 and 4. Both fifth-place records have the same timestamp and detector index. We can’t establish whether they refer to the same entity or why the scores differed.

When you repeat the test, hold the time range and interim result setting fixed. Set `record_score` to 80 in the [get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) and save the response’s `count`. Count notifications separately.

Seven-day forecasts returned 168 prediction documents for low_count alone and 672 for the combined job in both 2026-12-18 runs and both 2026-12-27 environments. Population alone returned HTTP 400. Each row represents a series at a point in time. A higher row count alone tells you nothing about forecast accuracy. Separate forecastable series and check against actual values. Reinstalling samples shifts timestamps. UI steps and calendar setup were outside this replay.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

[Decide whether to keep the exception](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold off on rolling out an exception if you’ve compared only the top results.** In both synthetic runs, the rule and the calendar produced the same set of hours scoring 50 or higher. The calendar job also lost records in the two hours immediately after maintenance.

Have the ML operator save all final records from a baseline job with no exceptions. Test the rule and the calendar in separate fresh jobs over the same logs and time window. Record missing and new cases by timestamp, detector and entity. This rule skips results only. The calendar also skips model updates by default.

Reconsider rollout only when the missing cases match your predictions exactly and you can explain any new results. Check alert rule execution logs against receipts to verify delivery.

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
