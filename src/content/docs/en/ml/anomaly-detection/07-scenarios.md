---
title: "Detector choices in 12 built-in Kibana anomaly detection scenarios"
description: "Compare 12 Kibana anomaly detection configurations. Match source averages to final records before adopting a rule that can hide 16% iowait."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 07. 12 practical scenarios
  order: 7
tags: [anomalies, alerts]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

A host’s CPU I/O wait ratio (iowait) rose from about 1% to 16%. You can see the value in the source data, but the anomaly results are empty. Should the on-call engineer lower the score threshold or change the exception in the prebuilt Kibana job?

Use the [operations checklist in article 06](../06-operations/) to verify the input and confirm that analysis finished for that hour. Of the 12 configurations below, start with the [host example](#host-resource-metrics-and-a-built-in-noise-rule). Predict which records will remain with and without the exception. [Key takeaway](#key-takeaway)

:::note[Scope]
Elasticsearch and Kibana 9.x. We compared [18 job definitions and 18 datafeeds per release](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) in Kibana 9.5.5 and 9.6.0 on December 20, 2026. The synthetic tests below use separate inputs. Screenshots come from running the [lab](../08-hands-on-lab/) on Kibana 9.5.5. The deployment type was not recorded. The measurements come from synthetic inputs on local Elasticsearch 9.6.0 Trial. We recalculated the results from two saved runs. These jobs differ from the prebuilt configurations.

We checked the [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) and [get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) on December 23, 2026. Check access to anomaly detection and prebuilt jobs separately in the [self-managed](https://www.elastic.co/subscriptions) or [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) subscription matrix. Both features are listed for Platinum and Enterprise in each table. Self-managed Platinum is limited to existing customers. Running a job on Trial does not establish production entitlement. The [anomaly detection documentation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection) lists the feature as generally available (GA) in Elastic Stack and in Serverless Elasticsearch, Observability and Security projects. We did not run the prebuilt jobs on Serverless.

[Reproduction steps for the comparison](https://github.com/Munsik/engineering-notes/tree/main/labs/replay)
:::

| # | Scenario | Setup |
| --- | --- | --- |
| 1 | [Drop in total service requests](#drop-in-total-service-requests) | 1 detector, no split, `low_count` |
| 2 | [Anomalies by response code](#anomalies-by-response-code) | `count`, `partition` |
| 3 | [Four core APM service metrics](#four-core-apm-service-metrics) | 4 detectors, `by` and `partition` together, aggregation |
| 4 | [IPs scanning URLs](#ips-scanning-urls) | Population (`over`), `high_distinct_count` |
| 5 | [Detecting collection outages](#detecting-collection-outages) | `partition`, `low_count` for Metricbeat, `count` with `use_null` for logs |
| 6 | [Host resource metrics and a built-in noise rule](#host-resource-metrics-and-a-built-in-noise-rule) | `high_mean`, `partition`, custom rule |
| 7 | [Rare processes per host](#rare-processes-per-host) | `rare`, `by` and `partition` together |
| 8 | [Logins at unusual times](#logins-at-unusual-times) | `time_of_day`, `by` and `over` together |
| 9 | [Suspected DNS tunneling](#suspected-dns-tunneling) | `high_info_content`, population, custom rule |
| 10 | [Spikes in log message patterns](#spikes-in-log-message-patterns) | Categorization, per-partition categorization |
| 11 | [Forecasting capacity trends](#forecasting-capacity-trends) | Forecast |
| 12 | [Same goal: three jobs or one advanced job](#same-goal-three-jobs-or-one-advanced-job) | Choosing a detector layout |

## Drop in total service requests

If requests drop, compare the deployment history with counts at the service edge. Ingest delays can look similar.

| Item | Details |
| --- | --- |
| What it watches | Moments when total requests fall below the usual pattern |
| Detector | One `low_count`, no split |
| Bucket span and more | 1h in the Kibana sample job, 15m in the Nginx prebuilt job. Both use aggregated input with `summary_count_field_name` set to `doc_count` |
| Why this setup | Use [`low_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions) to investigate drops. The sample sets a 10mb memory limit. |
| Noise and caveats | Check `query_delay` and the delayed data check for ingest delays. Register planned maintenance in a calendar. |
| Prebuilt jobs used as reference | `low_request_rate` (Kibana sample web logs), `low_request_rate_ecs` (Nginx, Apache) |

```json
{ "function": "low_count" }
// analysis_config.summary_count_field_name: "doc_count"
```

![Single Metric Viewer for the low_request_rate job. Requests spiked sharply on December 26, but nothing was flagged as an anomaly.](../../../../../assets/ml-ad/smv-lowcount-spike.jpg)

The lab chart shows a spike on December 26. The `low_count` detector looks only for drops, so it did not flag the spike. Consider `count` to investigate changes in either direction. Use [the detector labels in article 04](../04-reading-results/#reading-a-job-with-several-detectors) to distinguish total requests from counts by response code. The chart alone cannot explain the spike.

## Anomalies by response code

Response codes such as 200, 404 and 500 differ a lot in their usual volume. If you look at them combined, a spike in a low-volume code gets lost.

| Item | Details |
| --- | --- |
| What it watches | Unusual changes per response code and clients to investigate |
| Detector | One `count`, `partition_field_name`: response code |
| Influencers | Client IP, response code |
| Bucket span and more | 1h in the sample job (memory 10mb), 15m in the Nginx prebuilt job (memory 100mb) |
| Why this setup | Each code gets its own baseline with `partition`. The `count` function looks for changes in both directions. |
| Noise and caveats | Filtering low counts can hide a drop in 200 responses. Consider `high_count` if only increases matter. |
| Investigation flow | Look for an IP among the influencers during the 404 spike. Check the URLs and request sequence before attributing it to scanning. |
| Prebuilt jobs used as reference | `response_code_rates` (sample), `status_code_rate_ecs` (Nginx, Apache) |

```json
{ "function": "count", "partition_field_name": "response.keyword" }
```

## Four core APM service metrics

Compare latency, throughput, failure rate and transaction count for each service over the same period.

| Item | Details |
| --- | --- |
| What it watches | Four symptoms per service and transaction type at once, summarized into one overall score for symptoms at the same time |
| Detectors | `high_mean` (latency), `mean` (throughput), `high_mean` (failure rate), `low_count` (transaction count). All with `by: transaction.type` and `partition: service.name` |
| Influencers | `transaction.type`, `service.name` |
| Datafeed | Reads data summarized by a composite aggregation (60-second date_histogram plus `transaction.type` and `service.name` terms). `summary_count_field_name: doc_count`, chunking off |
| Bucket span and more | 15m, memory 32mb, model plot on, results index `custom-apm` |
| Why this setup | The four metrics share the same entity keys, bucket span and aggregated input, so one job is the natural fit. Throughput matters in both directions, so it uses `mean`, which looks both ways. Latency and failure rate only look upward. |
| Noise and caveats | Memory grows with the number of partitions as services are added. You cannot add another detector to an existing job, so a new metric means a new job. |
| Prebuilt job used as reference | In the Kibana 9.6.0 tag, the `apm_tx_metrics` definition in the `apm_transaction` module has four detectors including `low_count`. The 9.5.5 definition has three. Selecting that detector in an [APM anomaly rule](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-apm-anomaly-rule) does not update an existing job. Compare the deployed detector list with **Detector types** in the alert rule. |

```json
"detectors": [
  { "function": "high_mean", "field_name": "transaction_latency",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "mean", "field_name": "transaction_throughput",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "high_mean", "field_name": "failed_transaction_rate",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" },
  { "function": "low_count",
    "by_field_name": "transaction.type", "partition_field_name": "service.name" }
]
```

## IPs scanning URLs

When client IPs change often, each has little history. Compare distinct URL counts across clients to select an IP to investigate.

| Item | Details |
| --- | --- |
| What it watches | IPs that request far more distinct URLs than other clients |
| Detector | `high_distinct_count(url)`, `over_field_name`: client IP |
| Influencers | Client IP |
| Bucket span and more | 1h |
| Why this setup | With the client IP in `over`, the detector compares each IP’s distinct URL count with the population. |
| Noise and caveats | Search engine crawlers and internal monitoring bots naturally crawl many URLs. Exclude them in the datafeed query, or attach a filter list to the scope of the `over` field (client IP). This is a population-only job, so a forecast request returns an error. |
| Prebuilt jobs used as reference | `url_scanning` (sample), `source_ip_url_count_ecs` (Nginx, Apache) |

```json
{ "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" }
```

## Detecting collection outages

A drop in logs could reflect lower traffic or a collection outage. Compare counts by dataset with collector health.

| Item | Details |
| --- | --- |
| What it watches | Drops in collection volume per data source (dataset) |
| Detector | The Metricbeat job uses `low_count` partitioned by `event.dataset`. The log job uses `count` partitioned by `event.dataset` with `use_null: true` |
| Bucket span and more | Metricbeat job 10m (memory 15mb). Log job 15m, `results_retention_days` 120 |
| Why this setup | Each dataset has its own collection interval and volume, so each needs its own baseline. With `use_null` on, documents missing the dataset value are watched as their own series. |
| Noise and caveats | Register Agent upgrades and maintenance windows in a calendar. If ingest delays are frequent, increase `query_delay`. |
| Prebuilt jobs used as reference | `metricbeat_outages_ecs`, `log-entry-rate` (logs_ui_analysis) |

```json
{ "function": "count", "partition_field_name": "event.dataset", "use_null": true }
```

## Host resource metrics and a built-in noise rule

Here `actual` is the host’s mean for the bucket. A ratio of 0.25 means 25%. The investigation threshold uses a different unit, 25 score points. An average of exactly 0.25 falls outside the [strict less-than condition](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). The hourly Elasticsearch test below did not include that boundary.

Suppose one host reports one value every 10 minutes. Six readings of 16% have the same hourly mean as 25%, 14%, 14%, 14%, 14%, and 15%. Both average 16%. With 10-minute buckets, all six match the exception in the first case. Only the first bucket escapes it in the second case. [Two Elasticsearch 9.6.0 runs](https://github.com/Munsik/engineering-notes/blob/0e49559d8b4fa19b767e2fe071e894e707234794/labs/editorial-103/windows-and-buckets/check.py) confirmed the bucket means. We applied the condition separately. A value of 25% does not guarantee an anomaly record. If a sample is missing, resolve the gap before comparing the same intervals again.

| Item | Details |
| --- | --- |
| What it watches | Periods where iowait per host rises above normal |
| Detector | `high_mean(system.cpu.iowait.pct)`, partitioned by `host.name` |
| Custom rule | `skip_result` when `actual` is below 0.25 |
| Bucket span and more | 10m, memory 25mb, influencer `host.name` |
| Why this setup | Load levels differ per host, so it uses `partition`. With `skip_result` alone, the detector omits matching results and still updates the model with those values. |
| Noise and caveats | Reset the 0.25 threshold to match your own operating criteria. |
| Prebuilt job used as reference | [`high_mean_cpu_iowait_ecs` · 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json) (metricbeat_system_ecs) |

```json
{
  "function": "high_mean",
  "field_name": "system.cpu.iowait.pct",
  "partition_field_name": "host.name",
  "custom_rules": [
    { "actions": ["skip_result"],
      "conditions": [ { "applies_to": "actual", "operator": "lt", "value": 0.25 } ] }
  ]
}
```

## Rare processes per host

Every server has its own list of processes that usually run. A process that is common on other servers is still worth a look if this server has never run it before.

| Item | Details |
| --- | --- |
| What it watches | Processes that rarely run on each host |
| Detector | `rare` by `process.name`, partitioned by `host.name` |
| Influencers | Both jobs use `host.name`, `host.id`, `process.name`, `user.name` and `event.module`. Windows also uses `user.id`. Linux used `user.id` in 9.5.5 and replaced it with `process.executable` and `process.args` in 9.6.0. |
| Bucket span and memory limit | Linux uses 45 minutes and Windows uses two hours. Each job has a `256mb` limit. |
| Why this setup | `partition` runs a separate analysis per host, and within it `by` tracks each process's history. Check the Linux job revision before relying on executable paths or arguments. |
| [Rare function constraints](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) | Avoid `exclude_frequent`. Conditions in rules and forecasts are unsupported. Typical data requires at least 20 training buckets. Compare shorter spans first because rare events appear less rare in longer buckets. |
| Noise and caveats | Register deployment and patch windows in a calendar. For approved admin tools, attach a filter list to the scope of the `by` field (`process.name`). |
| Prebuilt jobs used as reference | `v3_rare_process_by_host_linux_ea`, `v3_rare_process_by_host_windows_ea` |

```json
{ "function": "rare", "by_field_name": "process.name", "partition_field_name": "host.name" }
```

## Logins at unusual times

An employee who rarely signs in at night signs in at 3 a.m. Check for a new shift or a business trip before treating the timing as evidence of an account takeover.

| Item | Details |
| --- | --- |
| What it watches | Successful logins at unusual times for each user |
| Detector | `time_of_day` by `user.name`, over `source.geo.region_iso_code` |
| Influencers | `source.ip`, `source.geo.region_iso_code`, `host.name`, `user.name`, `user.id`, `host.id`, `event.module` |
| Bucket span and more | 15m, memory 128mb |
| Caveats | `time_of_day` cannot be forecast and does not appear in Kibana charts (check it in lists and tables). Because it analyzes the time of day itself, DST transitions can affect it directly. If data from other countries is mixed in, consider a DST calendar. |
| Noise and caveats | Check shift and travel records first. When testing an exception, review which logins it excludes. |
| Prebuilt job used as reference | `auth_rare_hour_for_a_user_ea` (security_auth) |

```json
{ "function": "time_of_day", "by_field_name": "user.name", "over_field_name": "source.geo.region_iso_code" }
```

## Suspected DNS tunneling

When DNS query names have high information content, check the original queries and requesting process. This metric alone cannot establish data theft.

| Item | Details |
| --- | --- |
| What it watches | DNS queries with higher information content than other domains (eTLDs) |
| Detector | `high_info_content(dns.question.name)`, over `dns_question_etld` |
| Custom rule | `skip_result` when `actual` is below 350 |
| Influencers | `destination.ip`, `host.name`, `host.id`, `dns_question_etld`, `dns.question.type`, `dns.question.name`, `source.ip` |
| Bucket span and more | 15m, memory 256mb |
| Why this setup | Population analysis compares domains with each other, and a rule removes results below a certain level of information content. The Elastic Security documentation also gives an `actual` condition rule on the DNS tunneling job as a way to reduce results (the documentation's example uses a job named `packetbeat_dns_tunneling`). |
| Prebuilt job used as reference | [`dns_tunneling_ea` · 9.6.0](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/security_network/ml/dns_tunneling_ea.json) (security_network) |

## Spikes in log message patterns

Even for the same error, the message string changes slightly every time because of IDs, timestamps and numbers. Categorization builds categories from the parts of messages that do not change and analyzes the count per category.

| Item | Details |
| --- | --- |
| What it watches | Periods where a particular message type appears more than usual, per dataset |
| Settings | `categorization_field_name: message`. Detector: `count` by `mlcategory`, partitioned by `event.dataset`, `use_null: true` |
| Per-partition categorization | `enabled: true`, `stop_on_warn: true`. Every detector that uses `mlcategory` must use the same partition field. |
| Bucket span and more | 15m, memory 100mb, `results_retention_days` 120, influencers `event.dataset` and `mlcategory` |
| Why this setup | Message types differ by dataset, so categories are also built per dataset. With `stop_on_warn`, analysis stops only for datasets where categorization does not work well, so resources are not wasted on them. |
| Non-English logs | The default tokenizer (`ml_standard`) is built for English logs. For messages in other languages, such as Korean, define a `categorization_analyzer` and check the results. |
| Prebuilt job used as reference | `log-entry-categories-count` (logs_ui_categories) |

```json
"categorization_field_name": "message",
"per_partition_categorization": { "enabled": true, "stop_on_warn": true },
"detectors": [
  { "function": "count", "by_field_name": "mlcategory",
    "partition_field_name": "event.dataset", "use_null": true }
]
```

## Forecasting capacity trends

For metrics that keep growing, such as disk usage or traffic, you also want to know where they are heading, not just whether they are unusual. A forecast uses the trained model to calculate future values and their range.

| Item | Details |
| --- | --- |
| What it watches | The trend of a metric per host or service over the next 1 to 4 weeks |
| Setup | A function that supports forecasts (`count`, `mean`, `max` and so on) with a `partition` or `by` split. Population, `rare`, `freq_rare`, `lat_long`, `time_of_day` and `time_of_week` cannot be forecast. |
| Running it | Call the forecast API on an open job. `duration` defaults to 1d, result retention `expires_in` to 14d, and `max_model_memory` to 20mb (maximum 500mb) |
| Caveats | The [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) starts at the last processed record. If `max_model_memory` reaches 40% of the job memory limit or more, Elasticsearch reduces it below that threshold. |
| When designing | Keep metrics that need forecasts in a different job from population detectors ([article 01](../01-job-design/#decision-guide)). |

```json
POST _ml/anomaly_detectors/<job_id>/_forecast
{ "duration": "14d", "expires_in": "30d" }
```

## Same goal: three jobs or one advanced job

The Kibana sample web logs module splits three views into three jobs. The same three detectors could also go into one advanced job ([Lab 2 in the lab](../08-hands-on-lab/#lab-2-three-detectors-in-one-advanced-job)).
Which is right depends on what can be shared.

| Aspect | Three jobs (Kibana sample module) | One advanced job (three detectors) |
| --- | --- | --- |
| Setup | `low_request_rate` (`low_count`), `response_code_rates` (`count` partitioned by response code), `url_scanning` (`high_distinct_count` over client IP). All 1h | The same three detectors in one job, sharing a 1h bucket span |
| Viewing results | Each job has its own swim lane. | One overall score, plus top influencers (client IP, response code) across detectors. |
| Aggregation | Only `low_request_rate` uses aggregated input (`summary_count_field_name: doc_count`). | `summary_count_field_name` applies to every detector, so it cannot be carried over. The job reads source documents. |
| Forecast | Forecast `low_request_rate` and `response_code_rates` separately. Forecasts are unsupported for `url_scanning`. | The earlier Hosted summary does not identify which detectors produced forecasts. In the separate local comparison in part 08, only detectors 0 and 2 returned forecasts. The API does not support forecasts for jobs with `over_field_name`. Keep metrics that need forecasts separate. |
| Model plot | Can be turned on or off per job. | Set once for the whole job. |
| Alerting | Three rules, or one job group. | One rule covers everything. To route detectors differently, use record results and a KQL filter. |
| Changes | Recreate only the job that changes. | Changing even one detector means recreating and retraining the whole job. |

If the goal is to see symptoms together on one screen, group the detectors. If forecasts, aggregation, bucket span or alert policy need to differ for any of them, separate jobs work better.

## Replaying the twelve designs on one timeline

Each of two runs on local 9.6.0 Trial analyzed 504 hours of synthetic data in hourly buckets. The runner closed 16 fresh jobs per run and excluded interim results from the last 24 hours. The tables show the highest [`record_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) for hour 492, from 12:00 up to but excluding 13:00 UTC on 2026-12-03. Higher scores on this normalized 0–100 scale indicate more unusual records. Later data can change the score. Both runs agreed to two decimal places.

| 01 | 02 | 03 | 04 | 05 | 06 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 94.05 | 96.45 | 96.44 | 99.64 | 96.44 | 98.21 |

| 07 | 08 | 09 | 10 | 11 | 12 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 51.39 | No record | 99.64 | 96.44 | forecast | 99.64 |

In 11, the six forecast timestamps span hours 503 through 508. The first overlaps the last input bucket. The final prediction was 149.29. The generator formula `100 + 0.1h` gives 150.80.

In 12, the distinct URL detector (`detector_index: 2`) scored 99.64. The overall request drop detector at index 0 and its standalone counterpart `12s0` returned no records. In 01, restricting the input to `service: web` yielded 94.05. Check the detector index before deciding which incident the job found. In 12, `model_bytes` was 182,092 bytes for the combined job and 196,642 bytes across the separate jobs. These figures describe model size for this input only.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [ml1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml1.json) · [ml2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml2.json)

## An exception can hide a smaller incident

The prebuilt job in 06 uses 10-minute buckets. A separate synthetic test recorded one `wait` value per hour for each of four hosts. Jobs `06base` and `06` processed the same 2,016 host records. Only the exception differed in their detector settings. The test varied the value for `app0` at hour 492. The saved runs used 14 fresh jobs per profile and reversed the profile order in run 2.

| Synthetic input | No rule → rule, run 1 | No rule → rule, run 2 | Other hours scoring at least 25 out of 23, each run |
| --- | --- | --- | --- |
| Normal 0.01 | 0.03 → no record | 0.03 → no record | 2 → 0 |
| Mild 0.16 | 88.24 → no record | 88.24 → no record | 3 → 0 |
| Strong 0.85 | 92.07 → 98.21 | 92.07 → 98.21 | 3 → 0 |

In the mild profile, the other three hours were 486, 487 and 493. At hour 486 the same host reached 0.18 and scored 98.18. If 0.16 warrants investigation, can you count the loss of the 0.18 result as one fewer false positive? The saved summary sets `score` to zero even when there is no record. In both runs of the mild profile, the job with the rule had `records.count` of zero for the entire final 24 hours. [Key takeaway](#key-takeaway)

In 08, the mild and strong profiles each added one off-hours login. Neither run returned a record, with or without regional peers. One user and 21 days of history cannot isolate the cause. Results for the prebuilt 15-minute job, notification receipt and detection rates remain unverified.

<details>
<summary>Read the four stored scores for hour 492</summary>

Each cell lists the baseline for 06, the exception for 06, regional peers for 08 and the user alone for 08. Every `0.00` here is a placeholder for a missing record. Check the record list before interpreting the summary.

| Profile | Run 1 | Run 2 |
| --- | --- | --- |
| Normal | 0.03 · 0.00 · 0.00 · 0.00 | 0.03 · 0.00 · 0.00 · 0.00 |
| Mild | 88.24 · 0.00 · 0.00 · 0.00 | 88.24 · 0.00 · 0.00 · 0.00 |
| Strong | 92.07 · 98.21 · 0.00 · 0.00 | 92.07 · 98.21 · 0.00 · 0.00 |

</details>

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [anomaly1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly1.json) · [anomaly2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before lowering the score threshold for a missed incident, check how the detector groups data. If one host stops while total traffic holds steady, check for per-host grouping.**

If the on-call team investigates per-host iowait averages as low as 16%, hold off on the built-in rule excluding values below 25%. Defer the decision until ingestion and analysis are complete. Compare the source average against the exception for that host and bucket. Log the host, time and final records with and without the rule.

In both synthetic runs, `app0` averaged 16% over one hour. It scored 88.24 without the rule and had no record with it. Lowering the review threshold below 25 points cannot recover a record the rule suppressed. Neither run measured notification delivery time.

Reconsider the rule only if values below 25% fall outside review and a retest using the production bucket span preserves every required incident. In the [lab in article 08](../08-hands-on-lab/), compare results by detector when combining web log jobs.

</aside>

| Decision | Guide |
| --- | --- |
| Overall drop in volume | `low_count`, no split |
| Metrics whose values differ in scale | `partition` |
| An entity unlike its own past | `by`, combined with `partition` for the outer unit |
| An entity unlike the population | `over` (population) |
| Rare values | `rare` with a short bucket span |
| Sources that stop sending | Split by `event.dataset`. Use `low_count` for Metricbeat and `count` with `use_null` for logs. |
| Unusual time of day | `time_of_day` |
| Changes in log message patterns | Categorization |
| Capacity trends | Forecast. Population, `rare` and `time_of_day` detectors cannot be forecast |
| Values with no business meaning | Custom rules |
| Grouping detectors | One job to see symptoms together on one screen. Separate jobs when forecasting, aggregation, bucket span or alert policy differ |

## References

- [Kibana anomaly detection job wizards (list of supplied configurations)](https://www.elastic.co/docs/reference/machine-learning/supplied-anomaly-detection-configurations)
- [Kibana supplied job configurations (data_recognizer modules)](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
- [Optimizing anomaly results (Elastic Security)](https://www.elastic.co/docs/solutions/security/advanced-entity-analytics/optimizing-anomaly-results)
- [Predict future behavior of a time series (forecast API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast)
