---
title: "Detector choices in 12 built-in Kibana anomaly detection scenarios"
description: "Check what each detector measures and which entities it compares. These 12 examples show why the splits and noise controls vary by scenario."
translatedFrom: dc1315a60b6ccb554ac97d5e5a2aeec546ab94f7
sidebar:
  label: 07. 12 practical scenarios
  order: 7
---

Overall traffic is steady, yet one host has stopped receiving requests. Which built-in Kibana jobs could see the change? Start with what each detector counts and how it groups the observations. The [manufacturing example](../09-manufacturing-aiops/) covers signals that need custom jobs.

:::note[Scope]
Elasticsearch and Kibana 9.x. We compared [18 job definitions and 18 datafeeds per release](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) in Kibana 9.5.5 and 9.6.0 on December 20, 2026. The synthetic tests below use separate inputs. Screenshots come from running the [lab](../08-hands-on-lab/) on Elastic Cloud Hosted 9.5.5. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The `low_count` detector was checked in the Kibana module definitions on Elastic Cloud Hosted 9.6.0 on December 14, 2026.
- Follow-up on Elasticsearch 9.6.0 (local) covered twelve detection and forecasting scenarios with synthetic data.

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. The prebuilt anomaly detection jobs used as references below appear in both tiers too. (December 19, 2026)

[Reproduction steps for the comparison](https://github.com/Munsik/engineering-notes/tree/main/labs/replay)
:::

| # | Scenario | Setup |
| --- | --- | --- |
| 1 | [Drop in total service requests](#drop-in-total-service-requests) | 1 detector, no split, `low_count` |
| 2 | [Anomalies by response code](#anomalies-by-response-code) | `count`, `partition` |
| 3 | [Four core APM service metrics](#four-core-apm-service-metrics) | 4 detectors, `by` and `partition` together, aggregation |
| 4 | [IPs scanning URLs](#ips-scanning-urls) | Population (`over`), `high_distinct_count` |
| 5 | [Detecting collection outages](#detecting-collection-outages) | `low_count`, `partition`, `use_null` |
| 6 | [Host resource metrics and a built-in noise rule](#host-resource-metrics-and-a-built-in-noise-rule) | `high_mean`, `partition`, custom rule |
| 7 | [Rare processes per host](#rare-processes-per-host) | `rare`, `by` and `partition` together |
| 8 | [Logins at unusual times](#logins-at-unusual-times) | `time_of_day`, `by` and `over` together |
| 9 | [Suspected DNS tunneling](#suspected-dns-tunneling) | `high_info_content`, population, custom rule |
| 10 | [Spikes in log message patterns](#spikes-in-log-message-patterns) | Categorization, per-partition categorization |
| 11 | [Forecasting capacity trends](#forecasting-capacity-trends) | Forecast |
| 12 | [Same goal: three jobs or one advanced job](#same-goal-three-jobs-or-one-advanced-job) | Choosing a detector layout |

[Key takeaway](#key-takeaway)

## Drop in total service requests

When total requests to a web service drop sharply, the likely causes are an outage, a failed deployment or a network problem in front of the service. This is usually the first KPI job people build.

| Item | Details |
| --- | --- |
| What it watches | Moments when total requests fall below the usual pattern |
| Detector | One `low_count`, no split |
| Bucket span and more | 1h in the Kibana sample job, 15m in the Nginx prebuilt job. Both use aggregated input with `summary_count_field_name` set to `doc_count` |
| Why this setup | Increases do not matter, only drops do, so it uses `low_count`, which only looks at the low side. With a single time series, it needs little memory (10mb in the prebuilt job) and the results are easy to read. |
| Noise and caveats | Recurring ingest delays make `low_count` produce false positives. Check `query_delay` and the delayed data check first. Register planned maintenance in a calendar. |
| Prebuilt jobs used as reference | `low_request_rate` (Kibana sample web logs), `low_request_rate_ecs` (Nginx, Apache) |

```json
{ "function": "low_count" }
// analysis_config.summary_count_field_name: "doc_count"
```

![Single Metric Viewer for the low_request_rate job. Requests spiked sharply on December 26, but nothing was flagged as an anomaly.](../../../../../assets/ml-ad/smv-lowcount-spike.jpg)

Running it on the lab data shows right away how a directional function behaves. On December 26, scanning pushed requests to several times their usual level, yet this job flagged nothing, because `low_count` only looks at drops. A `count` detector, which looks in both directions, caught the same moment with a high score (see the table in [article 04](../04-reading-results/#reading-a-job-with-several-detectors)).

## Anomalies by response code

Response codes such as 200, 404 and 500 differ a lot in their usual volume. If you look at them combined, a spike in a low-volume code gets lost.

| Item | Details |
| --- | --- |
| What it watches | Unusual increases or decreases per response code, and the clients behind them |
| Detector | One `count`, `partition_field_name`: response code |
| Influencers | Client IP, response code |
| Bucket span and more | 1h in the sample job (memory 10mb), 15m in the Nginx prebuilt job (memory 100mb) |
| Why this setup | Each code has a different scale, so `partition` gives each a completely separate baseline. `count` looks in both directions, so it catches both a drop in 200s and a rise in 404s. |
| Noise and caveats | Codes with very low volume produce scores on small wobbles. Add a condition rule that applies `skip_result` when `actual` is below N. If you only care about increases, use `high_count`. |
| Investigation flow | Click the period where 404s spiked and a specific client IP shows up in the influencers, so you can tell right away whether it is scanning (the example from the Kibana tutorial). |
| Prebuilt jobs used as reference | `response_code_rates` (sample), `status_code_rate_ecs` (Nginx, Apache) |

```json
{ "function": "count", "partition_field_name": "response.keyword" }
```

## Four core APM service metrics

Latency, throughput, failure rate and transaction count for a service are different faces of the same outage. The job Elastic APM provides puts these four metrics into one job as four detectors.

| Item | Details |
| --- | --- |
| What it watches | Four symptoms per service and transaction type at once, summarized into one overall score for symptoms at the same time |
| Detectors | `high_mean` (latency), `mean` (throughput), `high_mean` (failure rate), `low_count` (transaction count). All with `by: transaction.type` and `partition: service.name` |
| Influencers | `transaction.type`, `service.name` |
| Datafeed | Reads data summarized by a composite aggregation (60-second date_histogram plus `transaction.type` and `service.name` terms). `summary_count_field_name: doc_count`, chunking off |
| Bucket span and more | 15m, memory 32mb, model plot on, results index `custom-apm` |
| Why this setup | The four metrics share the same entity keys, bucket span and aggregated input, so one job is the natural fit. Throughput matters in both directions, so it uses `mean`, which looks both ways. Latency and failure rate only look upward. |
| Noise and caveats | Memory grows with the number of partitions as services are added. You cannot add another detector to an existing job, so a new metric means a new job. |
| Prebuilt job used as reference | `apm_tx_metrics` (apm_transaction module). The `low_count` detector is included in APM jobs created from Elastic Stack 9.6. Jobs created earlier have three detectors, and adding it means deleting and recreating the job. Closing the old job is not enough: while the environment's APM job exists, APM does not create a new one. After recreating it, open each existing APM anomaly rule, select low transaction count under **Detector types**, and save, or traffic drops won't alert. On Elastic Cloud Hosted 9.6.0, `apm_tx_metrics` in the `apm_transaction` module had four detectors including `low_count`, and the lab APM job created before the upgrade still had three. |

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

External IPs are numerous and most of them only show up briefly, so building a baseline for each IP is hard. Comparing each IP with other IPs in the same time period works better.

| Item | Details |
| --- | --- |
| What it watches | IPs that request far more distinct URLs than other clients |
| Detector | `high_distinct_count(url)`, `over_field_name`: client IP |
| Influencers | Client IP |
| Bucket span and more | 1h |
| Why this setup | Population analysis uses fewer resources than analyzing each entity separately, even with many entities, and an IP never seen before can still be compared with other IPs in the same period. |
| Noise and caveats | Search engine crawlers and internal monitoring bots naturally crawl many URLs. Exclude them in the datafeed query, or attach a filter list to the scope of the `over` field (client IP). This is a population-only job, so a forecast request returns an error. |
| Prebuilt jobs used as reference | `url_scanning` (sample), `source_ip_url_count_ecs` (Nginx, Apache) |

```json
{ "function": "high_distinct_count", "field_name": "url.keyword", "over_field_name": "clientip" }
```

## Detecting collection outages

When log or metric collection stops silently, every other piece of monitoring becomes useless. This job checks whether volume per dataset has dropped below normal.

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

For metrics whose values are naturally very small, such as CPU iowait, a statistically large change often has no real impact. Elastic's prebuilt job blocks this kind of noise in advance with a custom rule.

| Item | Details |
| --- | --- |
| What it watches | Periods where iowait per host rises above normal |
| Detector | `high_mean(system.cpu.iowait.pct)`, partitioned by `host.name` |
| Custom rule | `skip_result` when `actual` is below 0.25 |
| Bucket span and more | 10m, memory 25mb, influencer `host.name` |
| Why this setup | Load levels differ per host, so it uses `partition`. The rule removes only results below a meaningful level and still feeds them into model training (because only `skip_result` is set). |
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
| [Rare function constraints](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) | Avoid `exclude_frequent`. Conditions in rules and forecasts are unsupported. Typical data requires at least 20 training buckets. Compare shorter spans first because longer buckets can make rare events appear routine. |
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
| Noise and caveats | For shift workers and people who travel, attach a filter list to the scope of the `by` field (`user.name`). |
| Prebuilt job used as reference | `auth_rare_hour_for_a_user_ea` (security_auth) |

```json
{ "function": "time_of_day", "by_field_name": "user.name", "over_field_name": "source.geo.region_iso_code" }
```

## Suspected DNS tunneling

When data is smuggled out inside DNS query names, the information content (randomness) of the query strings rises above normal.

| Item | Details |
| --- | --- |
| What it watches | DNS queries with higher information content than other domains (eTLDs) |
| Detector | `high_info_content(dns.question.name)`, over `dns_question_etld` |
| Custom rule | `skip_result` when `actual` is below 350 |
| Influencers | `destination.ip`, `host.name`, `host.id`, `dns_question_etld`, `dns.question.type`, `dns.question.name`, `source.ip` |
| Bucket span and more | 15m, memory 256mb |
| Why this setup | Population analysis compares domains with each other, and a rule removes results below a certain level of information content. The Elastic Security documentation also gives an `actual` condition rule on the DNS tunneling job as a way to reduce results (the documentation's example uses the job's older name, `packetbeat_dns_tunneling`). |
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
| Caveats | Up to 3 forecasts can run at once per job. Forecasts run only when memory status is normal, and forecasts made early in training are not accurate. You need at least as much history as the period you want to forecast. |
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
| Forecast | `low_request_rate` and `response_code_rates` can be forecast. `url_scanning` returns an error. | On 9.5.5, it finishes without an error and produces forecasts only for the two non-population detectors. |
| Model plot | Can be turned on or off per job. | Set once for the whole job. |
| Alerting | Three rules, or one job group. | One rule covers everything. To route detectors differently, use record results and a KQL filter. |
| Changes | Recreate only the job that changes. | Changing even one detector means recreating and retraining the whole job. |

If the goal is to see symptoms together on one screen, group the detectors. If forecasts, aggregation, bucket span or alert policy need to differ for any of them, separate jobs work better.
Elastic's choice to split the sample module into three jobs also looks like a way to keep the right input method (aggregation) and forecasts for each job.

## Replaying the twelve designs on one timeline

We replayed 504 synthetic hours in hourly buckets twice on local 9.6.0 Trial. Each run closed 16 fresh jobs before reading final records for the last 24 hours. The table gives the maximum `record_score` in the incident bucket at hour 492. Zero stands in for a missing record here. Both runs agreed to two decimals.

| 01 | 02 | 03 | 04 | 05 | 06 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 94.05 | 96.45 | 96.44 | 99.64 | 96.44 | 98.21 |

| 07 | 08 | 09 | 10 | 11 | 12 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 51.39 | 0 | 99.64 | 96.44 | forecast | 99.64 |

At an investigation threshold of 25, skipping results with `actual < 0.25` in 06 cut other flagged hours from three of 23 to zero. Check which small changes matter before applying the rule. In 08 a single off-hours login produced no record either time. Revisit user history and peer selection before treating a low score as reassurance.

For the linear capacity trend in 11 both runs returned six predictions. At the last timestamp (h=508) the prediction was 149.29 versus 150.80 from `100 + 0.1h`. On identical mixed input in 12 the combined `model_bytes` was 182,092, 7.4% below the separate sum of 196,642. The standalone unfiltered low_count also scored zero. Compare its scope with the service filter in 01. Simplified fields cannot establish attack recall or out-of-box package performance.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [ml1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml1.json) · [ml2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/ml2.json)

## An exception can hide a smaller incident

On 9.6.0 we held background traffic fixed and changed hour 492. Each normal, mild and strong profile ran twice with 14 new jobs per run. Cells show peak final scores in the following order, **06 baseline / 06 with exception / 08 regional peers / 08 user only**. Zero stands in for a missing record.

| Profile | Run 1 | Run 2 |
| --- | --- | --- |
| Normal | 0.03 · 0.00 · 0.00 · 0.00 | 0.03 · 0.00 · 0.00 · 0.00 |
| Mild | 88.24 · 0.00 · 0.00 · 0.00 | 88.24 · 0.00 · 0.00 · 0.00 |
| Strong | 92.07 · 98.21 · 0.00 · 0.00 | 92.07 · 98.21 · 0.00 · 0.00 |

At a mild host wait ratio of 0.16 the baseline scored 88.24. The exception `actual < 0.25` removed that result. It also reduced other hours at or above 25 from three of 23 to zero. At 0.85 the stronger incident still scored 98.21 after filtering. Tune with both expected noise and small incidents you cannot afford to miss.

A single off-hours login still went undetected in both runs after removing the region comparison. One user, 21 days of history and hourly buckets cannot isolate the cause or establish performance for the 15-minute example.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [anomaly1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly1.json) · [anomaly2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/controlled/results/anomaly2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before lowering a threshold, check whether the detector grouped a known incident into a larger total.**

A service outage can disappear in a steady global error count. Keep the threshold fixed and replay a known outage. If the total hides it, compare the same interval grouped by service.

</aside>

| Decision | Guide |
| --- | --- |
| Overall drop in volume | `low_count`, no split |
| Metrics whose values differ in scale | `partition` |
| An entity unlike its own past | `by`, combined with `partition` for the outer unit |
| An entity unlike the population | `over` (population) |
| Rare values | `rare` with a short bucket span |
| Sources that stop sending | `low_count`, `partition`, `use_null` |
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
