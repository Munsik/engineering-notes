---
title: "Designing detectors and partitions for Elasticsearch ML jobs"
description: "Decide which entities share a baseline and which need separate models. Changing a detector’s function or split fields, or the bucket span, later requires a new job."
translatedFrom: 5a20801d8c51eaabc58ec4c59985e1f08477cbe5
sidebar:
  label: 01. Job design
  order: 1
tags: [anomalies]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-26'
---

Suppose Minsu usually downloads 10 files at this hour and Sujin downloads 70. Today they each download 40. The total is still 80, and a ranking puts them level.

To spot Minsu’s spike, compare each user with their own history at this hour. If each document represents one download, use [`high_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions) with `partition_field_name` set to `user.id` for independent baselines. To find someone who stands out among peers, narrow the group to users doing similar work and set `over_field_name` to `user.id`. The two counts alone tell you little about what’s typical for the group.

:::note[Scope]
This guide covers self-managed Elastic Stack and Elastic Cloud Hosted at 9.6.0. Serverless is outside its scope. The latency and error records came from Hosted. The download comparison and forecasts used a local trial.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The matrices list machine learning anomaly detection and time series forecasting under Platinum and Enterprise. Self-managed Platinum is closed to new customers. Check privileges and ML capacity separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 26, 2026)
:::

[Key takeaway](#key-takeaway)

## When anomaly detection is the right tool

The official documentation lists three conditions for data that suits anomaly detection. It should be time series data, it should be a key indicator of how a system or business is doing, and ideally it lives in Elasticsearch so a datafeed can read it in real time ([Getting started](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)).

Check whether a fixed threshold rule or an SLO would solve the same problem more simply.

| Situation | Better fit | Why |
| --- | --- | --- |
| You can specify the alert threshold (e.g., disk usage at or above 90%, certificate expiring in 7 days) | Threshold rule | With a clear threshold there is nothing to learn, and it is easy to explain why the alert fired. |
| A contract or regulation specifies a threshold | Threshold rule | Compare the observation directly with that threshold. The [anomaly score](../04-reading-results/#how-scores-are-set) depends on past anomalies and cannot tell you whether the threshold was crossed. |
| You want to manage user-facing targets (availability, response time) | SLO | Judge by how fast the error budget is being used up against the target (burn rate). |
| Normal values change by hour and weekday, so no fixed value works | Anomaly detection | Check for a recurring pattern in the [training period](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting). |
| There are too many entities for people to set a threshold for each (hundreds of hosts, equipment, users) | Anomaly detection | `partition` models each entity, `over` compares each entity with the population. |
| You want to find rare processes or log message types | Anomaly detection | Use [`rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) for values such as process names. For free text, [categorize the messages](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) first, then look for rare categories. |
| A new service has little history | Start with a threshold rule | For periodic data, try [more than three weeks of history](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) and [validate against past events](../02-bucket-span-and-data/#how-much-data-training-needs). |
| A single occurrence of a specific event must be caught right away (a particular error code, a login from a particular account) | Condition rule | If one occurrence is the incident, you do not need a probabilistic model. |

You can pair a rule for a known event with anomaly detection for changes in behavior.
[Article 09](../09-manufacturing-aiops/) does exactly this: custom rules filter out low utilization that means nothing to the business, and anomaly detection only looks at unusual changes on top of that.

Start with a single metric. Review the results before adding metrics or splitting the data by user.

## Components

Anomaly detection cuts a time series into fixed time intervals (buckets), summarizes each one, and then calculates how likely that value is given past patterns.
If the training data covers only weekdays, check how the job handles past incidents once you have weekend data too.

| Component | What it does | Worth knowing |
| --- | --- | --- |
| Datafeed | Reads data from Elasticsearch for a job. Use `query` to select events and set `frequency`, `query_delay` and `aggregations` here. | A job can have [at most one datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed). |
| Bucket span | The time interval used to summarize and model data. The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `5m`. | Choose a span that fits the input frequency and the alert deadline. If the datafeed uses a date histogram, `bucket_span` must be a multiple of its interval. |
| [Detector](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | Selects a function and split fields. For a mean, set `field_name` to the measurement field. | `high_count` counts events, so omit `field_name`. |
| [Influencer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) | A field to investigate when an anomaly occurs. Look for values that contributed across detectors. | Adding a user ID here alone won’t give each user a separate baseline. |
| Model | A baseline learned from past observations. | Check the timestamps of processed data to see how much history the model has seen. |

:::caution[When to create a new job]
The `bucket_span`, analysis function and split fields are fixed at [job creation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). To change them, clone the job or create a new one and train it on the same history.
The [update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) lets you change a detector’s description and `custom_rules`. Identify the detector by its zero-based `detector_index`.
Switching from latency to error counts changes what the model analyzes. Excluding maintenance windows while keeping the latency metric calls for checking the current rules or calendar first.
:::

## Job types and wizards

Choose a Kibana [job type](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types) based on the comparison you need. Check the resulting settings in `analysis_config.detectors`.

| Job type | What to check | When to use it |
| --- | --- | --- |
| Single metric | One detector | Look for spikes or drops in one metric. |
| Multi-metric | You can analyze multiple metrics. Splitting by a field gives each value an independent baseline. | Track latency and errors for the same service. |
| Population | Set `over_field_name` to the ID of the entity you want to compare with its peers. | Find users who download far more than others doing similar work. |
| Advanced | Set `by`, `over` and `partition` per detector and inspect the JSON. | Count requests per response code while checking whether one IP requests more distinct URLs than its peers. |
| Categorization | Group messages into categories and analyze them with `count` or `rare`. | Look for changes in log volume or rare message patterns. |
| Rare, Geo | Use `rare` or `freq_rare` for rare values and `lat_long` for locations. | Investigate rare values or unusual locations. |

![The Kibana 9.5.5 job type selection screen shown after choosing a data view. Preconfigured jobs that match the data are at the top, and the seven wizards are below.](../../../../../assets/ml-ad/kibana-job-wizards.jpg)

Check the fields generated by the wizard in your version of Kibana. Compare the function and split fields of each detector in the [job configuration](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job).

## One detector or several

Two detectors can share a job if they read latency and error flags from the same raw requests in 15-minute buckets. Split the jobs if you need five-minute error counts. If you aggregate the data first, check how many requests each value represents. When some requests lack latency measurements, mean latency covers only the measured requests, while the overall error rate uses all requests as its denominator.

![Diagram of a job with three detectors, with results coming out in three layers: bucket, record and influencer](../../../../../assets/ml-ad/job-detector-structure.png)

### What is shared and what is per detector

| Level | Setting | What it means in practice |
| --- | --- | --- |
| Job | datafeed (indices, query, aggregations, runtime fields) | You cannot give detectors different indices or query conditions. |
| Job | `bucket_span` | Detectors cannot have different time resolutions. |
| Job | [`summary_count_field_name`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) | Names the field that holds the number of raw observations each summary represents. All detectors share this field. You cannot use it with the `metric` function. |
| Job | `influencers` | Detectors share a list of fields to investigate. The [results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) report only values with a statistically significant impact on the anomaly in that bucket. |
| Job | `model_memory_limit`, results index, model snapshots, calendars | Detectors share one memory limit. Calendar events apply to every detector in the job. |
| Job | Forecast | [Forecast restrictions](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations) apply to the job. Forecasting is unsupported for jobs with `over_field_name` or functions such as `rare` and `time_of_day`. |
| Per detector | `function`, `field_name`, `by`, `over`, `partition` | Each detector can ask a different question. |
| Per detector | `custom_rules`, `exclude_frequent`, `use_null` | Check the function first. [`rare` and `freq_rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) reject rules based on the observed value. See the job creation test below for time conditions. Elastic advises against combining either function with `exclude_frequent`. |

### Comparing the two approaches

| Aspect | Several jobs with one detector each | One job with several detectors |
| --- | --- | --- |
| Viewing results | Combine scores across jobs with the [overall buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets) ([06](../06-operations/#viewing-split-jobs-together)). | Use the [bucket score](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) to find an unusual interval, then check which detectors responded in Anomaly Explorer. |
| Finding the cause | Influencers are aggregated only within each job. | You can investigate shared influencers across detectors in the same job. |
| Scale and management | Every job is one more thing to manage. | Manage one datafeed and one set of calendars for all the metrics. |
| Flexibility | Choose a bucket span, datafeed, aggregation and calendar for each job. | Detectors share these settings. |
| Changes | Retrain only the job whose function changes. | Changing one detector’s function requires retraining the entire job. |
| Failure impact | You can stop individual jobs. Losing a shared ML node can affect several jobs. | Stopping the job stops every detector. At the [memory limit](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale), a status of `hard_limit` means the job no longer models new entities. |

:::note[Checking forecast coverage]
Put the metric you need for capacity planning in a separate job from population analysis. The [forecast API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast) does not support jobs with `over_field_name`. The [lab](../08-hands-on-lab/) reports that a mixed job finished forecasting on Elastic Cloud Hosted 9.5.5. The original per-detector forecast documents for that run remain unverified.

**Which series account for 672 documents?** In the [first capture](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web1.json) and [second capture](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/web2.json) from a local 9.6.0 trial, each job processed the same 14,074 Web logs samples for a seven-day forecast in hourly buckets. Both times, the population-only job returned HTTP 400, the `low_count` job produced 168 forecast documents and the mixed job produced 672.

The mixed job tracked requests by response code (0), distinct URLs per IP compared with peers (1) and drops in total requests (2). The saved `detector_index` values belong to anomaly records. The captures give only the total for forecast documents. Four series with 168 documents each would total 672, as would four series with 167, 169, 168 and 168 documents. Both distributions are hypothetical.

**Do 24 documents cover the entire next day?** In a [separate experiment](https://github.com/Munsik/engineering-notes/tree/7f87c7f4f926fbdfa737292faea6613674696ec4/labs/editorial-103/forecast-and-limits), we requested a 24-hour forecast on each of two fresh self-managed 9.6.0 nodes using 336 synthetic observations from two hosts over 168 hours. In both runs, all 24 documents from the mixed job came from the overall mean (detector 0). Population analysis (detector 1) contributed none. The population-only job returned HTTP 400.

Both the mixed and mean-only jobs forecast from the last input hour, January 7, 2026 at 23:00 UTC, through January 8 at 22:00 UTC. That covers 23 of the 24 hours required for January 8. The 23:00 bucket is missing. This experiment cannot reconstruct the earlier 672 documents.

Even after splitting the jobs, group the forecast documents for one `forecast_id` by detector and series. Compare each `timestamp` with the list of required hours. Resolve gaps or duplicates before using the forecast for capacity planning.

In a [follow-up test](https://github.com/Munsik/engineering-notes/tree/b7b9c79ae4aa55d10c129bb453689c947e81e0a3/labs/editorial-103/window-and-forecast) on self-managed 9.6.0 with a trial license, two mean-only jobs used the same 336 observations. We requested 24 hours from one and 25 from the other. In both runs, only the 25-hour request covered 23:00 UTC on January 8. The forecast starts at the [last processed record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-forecast). Size the request to reach the last hour you need. This test did not measure forecast accuracy.

If you plan to compare predictions with actual values three weeks later, set the forecast horizon (`duration`) and result retention period (`expires_in`) separately. Request the forecast while the job is open and record the request settings and `forecast_id`.

In a [retention test](https://github.com/Munsik/engineering-notes/tree/c230d7dda3e3ad494ca220bfab5011669dbc700b/labs/editorial-103/payload-and-expiry), we requested a 24-hour forecast from each of two mean-only jobs trained on the same 336 observations. In both runs on self-managed 9.6.0 with a trial license, each job produced 24 hourly predictions. Results were scheduled to expire 14 days after creation by default and 30 days after creation with `expires_in` set to `30d`. Only the latter covered the three-week review interval. We did not observe when the results were actually deleted.

For the choice between an individual and a group baseline, see the [key takeaway](#key-takeaway).
:::

**One spike produced two anomaly records.** On ECH 9.6.0, the test used 4,032 synthetic samples over 14 days and 15-minute buckets. The three five-minute samples in the spike bucket had latencies of 200, 207 and 203 ms and 26 errors each. A `high_mean` job tracking latency alone produced one record with a mean of 203.33 ms. Adding an error detector produced two records, one for latency (detector 0) and one for the mean of 26 errors per sample (detector 1). The full hour contained four and five final records respectively in both runs.

When record volume rises, check which metrics moved together. The synthetic data contains one incident. Group by entity and time for triage and retain detector-level evidence for diagnosis. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

### Decision guide

| Situation | Recommendation |
| --- | --- |
| Metrics for one service or host can share the same input and bucket span | One job with several detectors. The [APM scenario](../07-scenarios/#four-core-apm-service-metrics) is a good example. |
| Metrics need different bucket spans (for example, short for rare, long for trend metrics) | Split into separate jobs. |
| Only one detector needs aggregated input, or the summaries need different count fields | If the detectors cannot share raw input, split the jobs and check the count field for each summary. |
| You need both forecasts and population analysis | Use a separate job for the forecast. A completed request does not establish which series it covered. |
| Metrics need separate queries | Split the jobs. If only the indices differ, [one datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) can list several in `indices`. |
| Different teams receive the alerts, or severity thresholds differ | Split the jobs, or manage them together as a job group. |
| The split field has many distinct values | Consider population analysis for peer comparisons. To retain individual baselines, you can split users into groups and run a job for each group. |

[The decision log in article 09](../09-manufacturing-aiops/#decision-log) shows jobs from several areas split by these rules and then grouped again.

:::tip
[Duplicate detectors](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) cause job creation to fail. Compare the combination of `function`, `field_name`, `by_field_name`, `over_field_name` and `partition_field_name`.
Name the metric in `detector_description`. To identify the detector behind an [anomaly record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records), match its `detector_index` to the detector list for that job. Numbering starts at 0.
:::

## partition, by, over

In the [detector configuration](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job), decide which entities need independent baselines and which values to track within each one.

| Setting | Role | Examples | Watch out for |
| --- | --- | --- | --- |
| `partition_field_name` | Splits the analysis itself. Each value gets a completely independent baseline. | Count per response code, CPU iowait per host | [High cardinality](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) increases memory requirements. |
| `by_field_name` | Identifies the values to track. With `high_count` and no `over`, each count is compared with its own history. | Within each user’s partition, specify `file.extension` to compare Minsu’s PDF downloads with his usual PDF count. | Some functions also require `over`. |
| `over_field_name` | Compares each entity with a profile learned from the population over time. | An IP that crawls far more URLs than other clients, a customer who spends far more than others | Forecasting is unsupported for population analysis. May not work well with a cardinality below 10. |

![Host baselines on the left and client observations for one bucket on the right. The population baseline is learned over time.](../../../../../assets/ml-ad/partition-vs-over.png)

The bars on the right show one bucket. To assess client-17, `over` compares its behavior with the [group profile learned over time](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types). Its rank in that bucket alone cannot establish an anomaly.

For [`rare` and `freq_rare`](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions), `by` identifies the potentially rare values and `over` identifies the population members. Both functions require `by`. Without `over`, `rare` looks for values that occur rarely over time. `freq_rare` requires `over` as well.

For example, set `by` to the response code and `over` to the client IP. If a code that is rare across the population appears 20 times for one IP in a single bucket, it contributes one distinct value to `rare` and 20 occurrences to `freq_rare`. Neither count tells you the anomaly score.

For typical data, [modeling rare values](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) requires at least 20 buckets of training. At 15 minutes per bucket, that’s five hours. [Population models can learn faster](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) depending on how many users are active per bucket. An alert at the five-hour mark is not guaranteed. If the first occurrence of a particular code requires action, set up a rule that matches that code directly.

The [rare functions guide](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) rules out conditional rules, but the [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) lists a time exception under `applies_to`. We [tested job creation on self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/f72ed2c811cf76d6b420bf588a6972df3c677563/labs/editorial-103/rules-and-short-files). We used five-minute buckets, response code as `by`, and IP address as `over`. With a `skip_result` rule for `actual > 1`, only `count` succeeded. Both `rare` and `freq_rare` returned HTTP 400. In two follow-up runs, all three jobs accepted `time > 1`. We chose that value to test which conditions the API accepts. We didn't run the jobs to check which results they skipped.

[Population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations) works best when members behave similarly. Combining users whose behavior differs widely can make it less effective. Narrow the group with a datafeed query or use `partition` to separate groups.

[`use_null`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `false`. Set it to `true` to model missing `by` or `partition` values as a separate series.

You cannot use fields named [`by`, `count` or `over`](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations) for `by_field_name` or `over_field_name`. [Kibana wizards](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) warn about memory use when the split field has more than 1,000 distinct values. With fewer than 10 distinct `over` values, they suggest checking whether the field suits population analysis.

## Influencers

[Elastic recommends](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) starting with three or fewer influencers in most cases. Adding fields produces more results to interpret and adds some processing overhead.

In the opening example, if you add `user.id` only to [`influencers`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job), a `high_count` detector counting all downloads still sees a total of 80. To spot Minsu’s increase from 10 to 40, set the detector’s `partition_field_name` to `user.id`.

[Synthetic download records](https://github.com/Munsik/engineering-notes/tree/ec7ed0cbb70c20b4269c04e19328614ac64eb23f/labs/editorial-103/counters-and-partitions) let us compare the two settings. For 14 days, A downloaded 10 files an hour and B downloaded 70. In the next hour each downloaded 40. Both jobs used `user.id` as an influencer. Only one partitioned the counts by user.

When the input ended with the spike, both jobs processed 26,960 events and returned no final anomaly records for that hour. After we added an hour of normal traffic and moved the datafeed end time forward by an hour, each job processed 27,040 events and reported 80 events in the final bucket for the hour of the spike. The aggregate job returned no anomaly records for that hour. The partitioned job returned one for A, with an actual count of 40 and a typical value of about 10.01.

Both runs of each test agreed. If the last hour has no anomaly records, check whether that hour has a finalized bucket before drawing conclusions. We changed both the input and the end time, so we can’t tell whether changing the end time alone would have produced the same result.

An [influencer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) can be a field outside the detector. A datafeed query must return that field in the same document as the detector fields. With aggregations, include the influencer in the aggregation results. If the fields come from different indices, both indices must use the same time field name.
If necessary, define an influencer field in the datafeed’s [`runtime_mappings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed).

A design that follows the cause across different jobs by joining their results on a shared influencer value (`trace.id`) is covered in [Influencers and correlation in article 09](../09-manufacturing-aiops/#influencers-and-correlation).

[Influencer results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) indicate how much a value contributed to an anomaly by reassessing the bucket without the data associated with that value. If excluding one host’s requests reduces the apparent latency spike, start with its requests. Check the request logs to distinguish a surge in traffic from a slow downstream service.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Use the customer’s own history as the baseline for a spike in that customer’s usage.**

First check for a finalized bucket for that hour. Defer the decision if it’s missing. In the job partitioned by customer, compare `actual` and `typical` in the customer’s anomaly record. In the download example, A had 40 downloads against a typical value of about 10.01. A drop elsewhere can leave the total unchanged. If the question is who stands out among people doing similar work, switch to a peer baseline. For forecasts, put the metric in a separate job and verify the start and end of each series.

</aside>

| Decision | Guide |
| --- | --- |
| Choosing the tool | Threshold rules when the normal range is a number or set by regulation, SLOs for user-facing targets, anomaly detection when normal differs by time and entity |
| Starting point | A single metric job on one key metric |
| When to retrain | Retrain for a new bucket span, function, split field or influencer. Update descriptions and custom rules on the existing detector |
| Grouping detectors | One job if the metrics for the same service can share the input and bucket span. Separate jobs when bucket span, datafeed, aggregation, forecasting or alert policy differ |
| How to split | Use `partition` for independent baselines, `by` for values to track and `over` for entities to compare with peers |
| Influencers | Start with up to three. Measure memory and result counts as you add fields needed for investigations |
| Detector descriptions | Consider naming the metric in `detector_description` at creation to help distinguish results |

## References

- [Job types](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Performing population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
