---
title: "Practicing Elasticsearch anomaly detection with Kibana web logs"
description: "Run three supplied jobs and one advanced job on the same web logs. Compare results and check how rules and calendars affect scores and alerts."
translatedFrom: d3d2d9ebfc9fc03a9b9141893deea26d0cda743c
sidebar:
  label: 08. Hands-on lab
  order: 8
---

You want to exclude an anomaly in Kibana’s sample web logs. Which results disappear when you apply a rule or a calendar to the same interval? Save the original results so you can compare the two runs.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. Results and screenshots come from running these steps in order on Elastic Cloud Hosted 9.5.5. Sample data timestamps are based on the date the data was added, so your dates will differ. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The [ES|QL `.ml-anomalies` view](../04-reading-results/#querying-results-with-esql) was checked with this lab's job results on Elastic Cloud Hosted 9.6.0 on December 14, 2026.
- Follow-up on Elasticsearch 9.6.0 (local) covered Web logs forecasts and snapshot restore.

Viewing sample data alone does not establish that a job can run. The matrices list machine learning anomaly detection under Platinum and Enterprise. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)

[Console commands for the exercise](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/hands-on-lab.console)
:::

[Key takeaway](#key-takeaway)

## Setup

- Run the requests in Kibana Dev Tools Console. You need Machine Learning privileges (such as `machine_learning_admin`).
- The data is the [Kibana sample Web logs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) (`kibana_sample_data_logs`). Add it from the sample data screen on the Kibana home page. The field names used below (`timestamp`, `clientip`, `url.keyword`, `response.keyword`, `event.dataset`) match Kibana's sample job configuration. [Keep the same Web logs installation](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) for both trials. Each job processed 14,074 documents per run in the 9.6.0 replay. A reinstall can shift the time range even if the count stays the same.
- The sample data includes future timestamps. When you start a datafeed, do not run it in real time (No end time). Always set `end`.
- The flow: create the three Kibana sample jobs (Lab 1), build the same views as one advanced job (Lab 2), then compare the two (Lab 3).
- The Dev Tools requests on this page are collected in order in [`labs/anomaly-detection/hands-on-lab.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/hands-on-lab.console) in the repository. Paste the file into Console and run it from the top. Its descriptions and comments are in Korean.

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

`min_t` and `max_t` give the time range to analyze. The cardinality values are used in Lab 2 to estimate memory.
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

First, estimate memory. Replace `<codes>` and `<ips>` with the Lab 0 results.
`max_bucket_cardinality` is the maximum count within one bucket. If you do not know it, use the total to stay on the safe side.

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
  "max_bucket_cardinality": { "response.keyword": <codes>, "clientip": <ips> }
}
```

Now create the job and the datafeed. Set `model_memory_limit` with headroom above the estimate.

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
{ "start": "<min_t from Lab 0>", "end": "<max_t from Lab 0>" }
```

When the analysis reaches `end`, the datafeed stops and the job closes. It uses the same data and bucket span as the Kibana sample jobs, so the results can be compared directly.

:::tip[Estimate versus actual usage]
In my environment, the estimate API returned 16mb, but `peak_model_bytes` after the analysis was about 26MB. The estimate is only a starting point, so leave headroom.
:::

Search the Jobs list for `groups:(lab)` to see only the four lab jobs.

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

The influencer results also put the same IP (100) and 404 (99) at the top. One IP crawling a lot of URLs in a short time and triggering a flood of 404s is a common scanning pattern.
Total requests also rose sharply at this time, but detector 2 (`low_count`), which only looks at drops, caught nothing.

If you change `top_n` in overall buckets to 1, 2 and 3, the number of intervals with an `overall_score` of 50 or more drops to 3, 2 and 1. That shows in numbers how this setting makes the score high only when several jobs are unusual together.

Open `lab-weblogs-advanced` in Kibana Anomaly Explorer to see the same thing on screen (screenshots are in [article 04](../04-reading-results/)).

## Lab 4. Handling noise: filters and custom rules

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
Rules apply only to future results. To compare the effect, reset the job and run it again (Lab 8).

## Lab 5. Calendars

```json
PUT _ml/calendars/lab-maintenance
{ "description": "Lab: planned maintenance", "job_ids": ["lab"] }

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
The response shows `skip_result` and `skip_model_update` both set to `true` even though you did not specify them. That is because both default to true.
Events must be added before the period is analyzed, so in production add them as soon as the schedule is set.

## Lab 6. Alert rules (Kibana UI)

1. In the Jobs list, open the menu on the `lab-weblogs-advanced` row and click Create alert rule, or choose Anomaly detection under Stack Management → Rules → Create rule. Start with Result type Bucket and Severity 75.
2. Set the check interval to 1 hour, the same as the bucket span, set Alert delay to 2, and turn on Flapping Detection. Click Test to preview how many alerts would have fired over the chosen period.
3. Create another rule with Result type Record, and put `partition_field_value: "404"` in Anomaly filter (KQL) so that only one response code triggers alerts.
4. Also create an Anomaly detection jobs health rule targeting the job group `lab`. Start with a harmless action such as the Index connector.

The lab jobs only ran on historical data and stopped, so the rule screen shows the warning "The datafeed is not started". You can ignore it in the lab (screenshot in [article 06](../06-operations/#anomaly-detection-rule)).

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
| `lab-weblogs-advanced` | Finishes without an error. 672 forecast values = detector 0 (3 response codes × 168) + detector 2 (168). Only population detector 1 is left out |

The API documentation says a job with `over_field_name` returns an error, but in practice only the population-only job failed. In the mixed job, only that detector was left out.
To see forecast results, click the Forecast button in Single Metric Viewer.

![Single Metric Viewer for low_request_rate. A teal forecast continues for a week to the right of the gray model bounds.](../../../../../assets/ml-ad/smv-forecast.jpg)

## Lab 8. Snapshot restore and reset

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

Compare the five highest scores from the combined job in [run one](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json). The maximum was 99.62 both times, but the fifth score for the same timestamp and detector was 77.05 in one run and 84.74 in the other. At a hypothetical cutoff of 80 or higher, four of the five qualify in the first run and all five in the second. We kept only the top five. They cannot tell us how many of the 118 records crossed the cutoff or why the scores differed. Inspect the full results and the cases near the cutoff before setting a production threshold.

Seven-day forecasts returned 168 prediction documents for low_count alone and 672 for the combined job each time. Population alone returned HTTP 400. Counts sum rows across series and timestamps. More rows imply no accuracy gain. Separate forecastable series and check against actual values. Reinstalling samples shifts timestamps. UI steps and calendar setup were outside this replay.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [web1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) · [web2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test one exception at a time against the original results.**

Jobs can compare different populations in the same web logs. Pick one job and time window and save its anomaly results and notifications. If you changed both the rule and the calendar, you cannot attribute a drop in notifications to either one. Restore the baseline before testing each change separately.

</aside>

| Decision | Guide |
| --- | --- |
| Labs 1 and 2 | Put symptoms you want to see together in one advanced job. Split out metrics that need aggregation input or forecasting |
| Lab 3 | Candidate root-cause entities by influencer score, starting with those that appear across detectors |
| Lab 4 | Drop known-good clients and small counts from results with a filter list and custom rules. Use `skip_model_update` if they must also stay out of training |
| Lab 5 | Put known events in a calendar before they are analyzed |
| Lab 6 | An Anomaly detection rule together with a jobs health rule |
| Lab 7 | No forecast is produced for population detectors |
| Lab 8 | Revert a snapshot if the model breaks; reset to retrain from scratch |

## Lab 9. Clean up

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
