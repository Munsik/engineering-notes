---
title: "Designing detectors and partitions for Elasticsearch ML jobs"
description: "Decide which entities share a baseline and which need separate models. Changing the detectors or bucket span later requires a new job."
translatedFrom: 71ef97005a849c5808bbe9b311be8239b10852fa
sidebar:
  label: 01. Job design
  order: 1
---

Suppose Minsu usually downloads 10 files at this hour and Sujin downloads 70. Today they each download 40. The total is still 80, and a ranking puts them level.

To spot Minsu’s spike, compare each user with their own history at this hour. If each document represents one download, use [`high_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions) with `partition_field_name` set to `user.id` for independent baselines. To find someone who stands out among peers, narrow the group to users doing similar work and set `over_field_name` to `user.id`. The two counts alone tell you little about what’s typical for the group.

:::note[Scope]
This guide covers job design in Elasticsearch and Kibana 9.x. I checked the job settings and forecast restrictions on December 21, 2026. The tests used Elastic Cloud Hosted 9.6.0 for anomaly records and a local Elasticsearch 9.6.0 trial for forecasts.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The matrices list machine learning anomaly detection under Platinum and Enterprise. Check privileges and ML capacity separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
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
| Normal values change by hour and weekday, so no fixed value works | Anomaly detection | It learns periodicity on its own. |
| There are too many entities for people to set a threshold for each (hundreds of hosts, equipment, users) | Anomaly detection | `partition` models each entity, `over` compares each entity with the population. |
| You cannot define in advance what counts as abnormal (log patterns never seen before, rare processes) | Anomaly detection | This is what `rare` and categorization are for. |
| A new service has little history | Start with a threshold rule | For periodic data, try [more than three weeks of history](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) and [validate against past events](../02-bucket-span-and-data/#how-much-data-training-needs). |
| A single occurrence of a specific event must be caught right away (a particular error code, a login from a particular account) | Condition rule | If one occurrence is the incident, you do not need a probabilistic model. |

In practice you rarely pick just one. Threshold rules handle the parts with a clear threshold, and anomaly detection handles the parts where a threshold is hard to define.
[Article 09](../09-manufacturing-aiops/) does exactly this: custom rules filter out low utilization that means nothing to the business, and anomaly detection only looks at unusual changes on top of that.

If you are just starting, the documentation also recommends building a single metric job on one key indicator, looking at the results, and only then moving on to multi-metric jobs or more splits.

## Components

Anomaly detection cuts a time series into fixed time intervals (buckets), summarizes each one, and then calculates how likely that value is given past patterns.
You decide what to look at and at what granularity. Finding periodicity and adapting to change is the algorithm's job.

| Component | What it does | Worth knowing |
| --- | --- | --- |
| Datafeed | Reads data from Elasticsearch for a job. Use `query` to select events and set `frequency`, `query_delay` and `aggregations` here. | A job can have [at most one datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed). |
| Bucket span | The time interval used to summarize and model data. The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `5m`. | Choose a span that fits the input frequency and the alert deadline. If the datafeed uses a date histogram, `bucket_span` must be a multiple of its interval. |
| Detector | Selects the function, input field and split fields (`by`, `over`, `partition`). | A job can have several detectors. A new function or input field requires a new job. |
| influencer | A field that may explain an anomaly. Usually the `by`, `over` and `partition` fields, but fields not used in any detector work too. | With several detectors, influencers are a good idea because they roll results up by entity. |
| model | The baseline that holds past patterns. It stays in memory and keeps updating while the job is open. | There is one `model_memory_limit` per job. |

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

![The job type selection screen shown after choosing a data view. Preconfigured jobs that match the data are at the top, and the seven wizards are below.](../../../../../assets/ml-ad/kibana-job-wizards.jpg)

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
| Per detector | `custom_rules`, `exclude_frequent`, `use_null` | Noise handling can differ per detector. |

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
| The data source (index) or filter conditions differ | Split into separate jobs. There is only one datafeed per job. |
| Different teams receive the alerts, or severity thresholds differ | Split the jobs, or manage them together as a job group. |
| The split field has very high cardinality | Consider population analysis, or split the range across jobs with datafeed queries. |

[The decision log in article 09](../09-manufacturing-aiops/#decision-log) shows jobs from several areas split by these rules and then grouped again.

:::tip
[Duplicate detectors](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) cause job creation to fail. Compare the combination of `function`, `field_name`, `by_field_name`, `over_field_name` and `partition_field_name`.
Name the metric in `detector_description`. To identify the detector behind an [anomaly record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records), match its `detector_index` to the detector list for that job. Numbering starts at 0.
:::

## partition, by, over

There are three ways to split data by field value, and they differ in what each value is compared with. The definitions below follow the 9.x API reference.

| Setting | Compared with (API definition) | Examples | Watch out for |
| --- | --- | --- | --- |
| `partition_field_name` | Splits the analysis itself. Each value gets a completely independent baseline. | Count per response code, CPU iowait per host. Useful when values differ a lot in scale | [High cardinality](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) increases memory requirements. |
| `by_field_name` | Each value is compared with its own history. Finds unusual values within a split. | Rare processes per host (`rare` by process, partition host), latency per APM transaction type | `rare` and `freq_rare` require a `by` field. Can be combined with `partition`. |
| `over_field_name` | Compares each entity with a profile learned from the population over time. | An IP that crawls far more URLs than other clients, a customer who spends far more than others | Forecasting is unsupported for population analysis. May not work well with a cardinality below 10. |

![Host baselines on the left and client observations for one bucket on the right. The population baseline is learned over time.](../../../../../assets/ml-ad/partition-vs-over.png)

The bars on the right show one bucket. To assess client-17, `over` compares its behavior with the [group profile learned over time](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types). Its rank in that bucket alone cannot establish an anomaly.

`by` and `partition` both model each value separately, but they play different roles.
`partition` splits the analysis from the outside, and `by` looks at each value's history inside that split.
That is why Elastic's prebuilt jobs often combine the two: "per host (`partition`), processes that are rare on that host (`by`)", or "per service (`partition`), latency by transaction type (`by`)".

In [population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations), combining users with different roles can make ordinary differences in workload look unusual. Narrow the group with a datafeed query or use `partition` to separate groups.

[`use_null`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `false`. Set it to `true` to model missing `by` or `partition` values as a separate series.

You cannot use fields named [`by`, `count` or `over`](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-limitations) for `by_field_name` or `over_field_name`. [Kibana wizards](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) warn about memory use when the split field has more than 1,000 distinct values. With fewer than 10 distinct `over` values, they suggest checking whether the field suits population analysis.

## Influencers

[Elastic recommends](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) starting with three or fewer influencers in most cases. Adding fields produces more results to interpret and adds some processing overhead.

For example, the [Kibana 9.6.0 rare-process jobs](../07-scenarios/) share several fields. The Linux job also uses `process.executable` and `process.args`, while the Windows job uses `user.id`.
Add one field at a time and compare memory use and result counts on the same input.

An [influencer](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) can be a field outside the detector. A datafeed query must return that field in the same document as the detector fields. With aggregations, include the influencer in the aggregation results. If the fields come from different indices, both indices must use the same time field name.
If necessary, define an influencer field in the datafeed’s [`runtime_mappings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed).

A design that follows the cause across different jobs by joining their results on a shared influencer value (`trace.id`) is covered in [Influencers and correlation in article 09](../09-manufacturing-aiops/#influencers-and-correlation).

[Influencer results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) indicate how much a value contributed to an anomaly by reassessing the bucket without the data associated with that value. If excluding one host’s requests reduces the apparent latency spike, start with its requests. Check the request logs to distinguish a surge in traffic from a slow downstream service.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Use the customer’s own history as the baseline for a spike in that customer’s usage.**

In the customer’s time series, compare usage now with what’s typical for that customer at this time. A drop elsewhere can leave the total unchanged. If the question is who stands out among people doing similar work, switch to a peer baseline. For forecasts, put the metric in a separate job and verify the start and end of each series.

</aside>

| Decision | Guide |
| --- | --- |
| Choosing the tool | Threshold rules when the normal range is a number or set by regulation, SLOs for user-facing targets, anomaly detection when normal differs by time and entity |
| Starting point | A single metric job on one key metric |
| When to retrain | Retrain for a new bucket span, function, split field or influencer. Update descriptions and custom rules on the existing detector |
| Grouping detectors | One job if the metrics for the same service can share the input and bucket span. Separate jobs when bucket span, datafeed, aggregation, forecasting or alert policy differ |
| How to split | `partition` when values differ in scale, `by` to compare with its own past, `over` to compare with the population |
| Influencers | Start with up to three. Measure memory and result counts as you add fields needed for investigations |
| Detector descriptions | Always set `detector_description` |

## References

- [Job types](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Performing population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
