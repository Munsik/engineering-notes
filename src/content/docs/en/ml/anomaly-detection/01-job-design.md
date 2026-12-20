---
title: "Designing detectors and partitions for Elasticsearch ML jobs"
description: "Decide which entities share a baseline and which need separate models. Changing the detectors or bucket span later requires a new job."
translatedFrom: 6b4de670777ef9eb4168638a847b4b5bd3b0f64e
sidebar:
  label: 01. Job design
  order: 1
---

A user’s download count jumps. Are you looking for someone who downloads more than their peers or more than they usually do? Those questions use the same logs but require different baselines in an anomaly detection job.

:::note[Scope]
For Elasticsearch and Kibana 9.x. I rechecked job creation, update options and influencer selection on December 20, 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The matrices list machine learning anomaly detection under Platinum and Enterprise. Check privileges and ML capacity separately. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## When anomaly detection is the right tool

The official documentation lists three conditions for data that suits anomaly detection. It should be time series data, it should be a key indicator of how a system or business is doing, and ideally it lives in Elasticsearch so a datafeed can read it in real time ([Getting started](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)).

One more question is worth asking: could a fixed threshold rule or an SLO solve the same problem more simply?
The table below is not from the documentation. It is the guide I use in the field.

| Situation | Better fit | Why |
| --- | --- | --- |
| The normal range can be stated as a number (disk usage over 90%, certificate expiring in 7 days) | Threshold rule | With a clear threshold there is nothing to learn, and it is easy to explain why the alert fired. |
| A regulation or contract defines the threshold | Threshold rule | Audits and reports ask "what rule did you detect this with?", and the answer has to be a fixed value. An anomaly score is relative to the anomalies the job has seen so far, so it does not fit this purpose ([04](../04-reading-results/#how-scores-are-set)). |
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
| datafeed | Reads data from Elasticsearch and passes it to the job. Settings such as `query`, `frequency`, `query_delay` and `aggregations` live here. | A job has exactly one datafeed. It is also where you filter out data you do not want analyzed. |
| bucket span | The time interval used to summarize and model the data. The default is `5m`, and values between 5 minutes and 1 hour are typical. | Values that divide an hour or a day cleanly work best. It cannot change after the job is created. |
| Detector | Selects the function, input field and split fields (`by`, `over`, `partition`). | A job can have several detectors. A new function or input field requires a new job. |
| influencer | A field that may explain an anomaly. Usually the `by`, `over` and `partition` fields, but fields not used in any detector work too. | With several detectors, influencers are a good idea because they roll results up by entity. |
| model | The baseline that holds past patterns. It stays in memory and keeps updating while the job is open. | There is one `model_memory_limit` per job. |

:::caution[When to create a new job]
The `bucket_span`, analysis function and split fields are fixed at [job creation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job). To change them, clone the job or create a new one and train it on the same history.
The [update API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) lets you change a detector’s description and `custom_rules`. Identify the detector by its zero-based `detector_index`.
Switching from latency to error counts changes what the model analyzes. Excluding maintenance windows while keeping the latency metric calls for checking the current rules or calendar first.
:::

## Job types and wizards

The Kibana wizards are only screens that make jobs easier to create. Every one of them produces the same kind of job configuration for the same analytics engine.
Through the API, any job can have several detectors. The wizards differ in how many detectors they allow and how they handle split fields.

| Wizard | Detectors | Split field handling | When to use |
| --- | --- | --- | --- |
| Single metric | 1 | No split | Watching one key KPI spike or drop. A good place to start |
| Multi-metric | 1 or more | One split field, added to every detector as `partition_field_name` | Watching several metrics for the same entities together |
| Population | 1 or more | One population field, added to every detector as `over_field_name`. A `by` field can be set per detector | Many entities that you want to compare with each other |
| Advanced | 1 or more | `by`, `over` and `partition` set per detector. All options, including custom rules and `exclude_frequent`, are available | When detectors need different splits or detailed options |
| Categorization | 1 | Groups a message field into categories and runs count or rare on `mlcategory` | Watching for changes in log message patterns |
| Rare, Geo | 1 | Only rare functions or the `lat_long` function | Finding rare values or unusual locations |

The multi-metric and population wizards fix one split method for the whole job.
So when detectors need different splits, for example "count per response code as a partition, and URL variety per client IP as a population", you need the advanced wizard or the API.
A job created with a wizard can still be opened with Clone in the Jobs list and edited in the advanced screen.

![The job type selection screen shown after choosing a data view. Preconfigured jobs that match the data are at the top, and the seven wizards are below.](../../../../../assets/ml-ad/kibana-job-wizards.jpg)

:::note[What comes from the documentation]
The documentation says that splitting a multi-metric job by a field gives each value its own independent baseline, which is the definition of `partition_field_name`.
Which split property each wizard uses is not documented, so that part comes from the Kibana source code ([job_creator](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/public/application/jobs/new_job/common/job_creator)).
:::

## One detector or several

Think of a job with several detectors as a bundle of independent single metric jobs run together.
Each detector gets its own time series model, but the datafeed, bucket span, influencers, memory limit, results index and calendars are shared at the job level.
So the question is whether those things can be shared.

![Diagram of a job with three detectors, with results coming out in three layers: bucket, record and influencer](../../../../../assets/ml-ad/job-detector-structure.png)

### What is shared and what is per detector

| Level | Setting | What it means in practice |
| --- | --- | --- |
| Job | datafeed (indices, query, aggregations, runtime fields) | You cannot give detectors different indices or query conditions. |
| Job | `bucket_span` | Detectors cannot have different time resolutions. |
| Job | `summary_count_field_name` | Whether aggregated input is used applies to every detector. It cannot be combined with the `metric` function. |
| Job | `influencers` | Every detector's results get the same influencers. |
| Job | `model_memory_limit`, results index, model snapshots, calendars | Detectors share one memory limit. Calendar events apply to every detector in the job. |
| Job | forecast | Forecasts are requested per job. Population (`over`) detectors and functions such as `rare` and `time_of_day` cannot be forecast. What actually happens in a job that mixes in a population detector is described below. |
| Per detector | `function`, `field_name`, `by`, `over`, `partition` | Each detector can ask a different question. |
| Per detector | `custom_rules`, `exclude_frequent`, `use_null` | Noise handling can differ per detector. |

### Comparing the two approaches

| Aspect | Several jobs with one detector each | One job with several detectors |
| --- | --- | --- |
| Viewing results | Each job is viewed separately. To combine them, merge their scores with the overall buckets API ([06](../06-operations/#viewing-split-jobs-together)). | A single overall bucket score tells you the system was unusual at that time, and Anomaly Explorer also shows which detector caught it. |
| Finding the cause | Influencers are aggregated only within each job. | Top influencers are aggregated across all detectors as a maximum and a sum. |
| Scale and management | Every job is one more thing to manage. | The documentation says a multi-metric job scales better than several single metric jobs. |
| Flexibility | Each job can have its own bucket span, datafeed, aggregation, calendars and alert policy. | All of those must be shared. |
| Changes | Retrain only the job whose function changes. | Changing one detector’s function requires retraining the entire job. |
| Failure impact | If one job stops, the rest keep running. | If the job stops or hits its memory limit, every detector is affected. |

:::note[Forecast and population detectors: what I saw]
The API documentation says requesting a forecast for a job with `over_field_name` returns an error.
On 9.5.5 (Elastic Cloud Hosted), the behavior was slightly different.

- A job with only a population detector (`url_scanning`) failed with `Forecast is not supported for population analysis`.
- A job mixing a population detector with regular detectors (`lab-weblogs-advanced` from the [lab](../08-hands-on-lab/)) finished without an error and produced forecasts only for detectors 0 and 2, the non-population ones.

This may differ by version. If a metric really needs a forecast, check it yourself.
:::

**How many records for one incident?** I loaded 4,032 five-minute samples over 14 days on ECH 9.6.0, with latency and errors rising together for 15 minutes. Across two fresh runs of 15-minute `high_mean` jobs, latency alone yielded one record in the spike bucket. Adding an error detector yielded two. Detector 0 averaged 203.33 ms and detector 1 averaged 26 errors. The full hour contained four versus five final records in both runs.

When record volume rises, check which metrics moved together. This fixture has one incident. Group by entity and time for triage and retain detector-level evidence for diagnosis. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

### Decision guide

This is the guide I use, based on the constraints above.

| Situation | Recommendation |
| --- | --- |
| Watching symptom metrics (latency, throughput, error rate, counts) for the same service or host at the same bucket span | One job with several detectors. The [APM scenario](../07-scenarios/#four-core-apm-service-metrics) is a good example. |
| Metrics need different bucket spans (for example, short for rare, long for trend metrics) | Split into separate jobs. |
| Only one detector should read through an aggregation datafeed | Split into separate jobs. `summary_count_field_name` applies to the whole job. |
| You want forecasts for some metrics and population analysis for others | Splitting is cleaner. In one job, the forecast silently leaves out the population detector, which makes it easy to misread what was forecast. |
| The data source (index) or filter conditions differ | Split into separate jobs. There is only one datafeed per job. |
| Different teams receive the alerts, or severity thresholds differ | Split the jobs, or manage them together as a job group. |
| The split field has very high cardinality | Consider population analysis, or split the range across jobs with datafeed queries. |

[The decision log in article 09](../09-manufacturing-aiops/#decision-log) shows jobs from several areas split by these rules and then grouped again.

:::tip
If two detectors in a job have exactly the same `function`, `field_name`, `by`, `over` and `partition`, the job cannot be created.
Also, always fill in `detector_description` for every detector. It is the only way to tell detectors apart in the results screens and in alerts.
:::

## partition, by, over

There are three ways to split data by field value, and they differ in what each value is compared with. The definitions below follow the 9.x API reference.

| Setting | Compared with (API definition) | Examples | Watch out for |
| --- | --- | --- | --- |
| `partition_field_name` | Splits the analysis itself. Each value gets a completely independent baseline. | Count per response code, CPU iowait per host. Useful when values differ a lot in scale | Memory grows with the number of values (cardinality). |
| `by_field_name` | Each value is compared with its own history. Finds unusual values within a split. | Rare processes per host (`rare` by process, partition host), latency per APM transaction type | `rare` and `freq_rare` require a `by` field. Can be combined with `partition`. |
| `over_field_name` | Compared with the history of all splits. Finds values that stand out from the population. | An IP that crawls far more URLs than other clients, a customer who spends far more than others | No forecasts. May not work well with a cardinality below 10. |

![Diagram comparing partition, where each host has its own baseline, with over, where clients are compared with each other within the same bucket](../../../../../assets/ml-ad/partition-vs-over.png)

`by` and `partition` both model each value separately, but they play different roles.
`partition` splits the analysis from the outside, and `by` looks at each value's history inside that split.
That is why Elastic's prebuilt jobs often combine the two: "per host (`partition`), processes that are rare on that host (`by`)", or "per service (`partition`), latency by transaction type (`by`)".

Population analysis uses fewer resources than building a separate time series for every entity, even with hundreds of thousands or millions of entities.
It works less well when entities behave very differently from each other. In that case, split the groups with datafeed queries or add a `partition`.

By default, documents with no value in the `by` or `partition` field are left out of the analysis. With `use_null: true`, they are analyzed as their own time series.
Elastic's prebuilt log jobs use this option to keep watching logs that are missing dataset information.

Fields named `by`, `count` or `over` cannot be used as `by_field_name` or `over_field_name`. The Kibana wizard also shows a memory warning when the split field's cardinality is over 1,000.

## Influencers

[Elastic recommends](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) starting with three or fewer influencers in most cases. Adding fields produces more results to interpret and adds some processing overhead.

For example, the [Kibana 9.6.0 rare-process jobs](../07-scenarios/) share several fields. The Linux job also uses `process.executable` and `process.args`, while the Windows job uses `user.id`.
Add one field at a time and compare memory use and result counts on the same input.

An influencer does not have to be a field used in a detector. If the datafeed reads with a query, though, the influencer must be in the same documents as the detector fields. If it reads with aggregations, the influencer must be included in the aggregation.
If needed, you can create influencer fields with the datafeed's `runtime_mappings`.

A design that follows the cause across different jobs by joining their results on a shared influencer value (`trace.id`) is covered in [Influencers and correlation in article 09](../09-manufacturing-aiops/#influencers-and-correlation).

[Influencer results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) indicate how much a value contributed to an anomaly by reassessing the bucket without the data associated with that value. If excluding one host’s requests reduces the apparent latency spike, start with its requests. Check the request logs to distinguish a surge in traffic from a slow downstream service.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Use the customer’s own history to detect a spike in that customer’s activity.**

The total can stay flat. Replay the same incident against both baselines. If the total hides the spike, validate a job that models customers separately.

</aside>

| Decision | Guide |
| --- | --- |
| Choosing the tool | Threshold rules when the normal range is a number or set by regulation, SLOs for user-facing targets, anomaly detection when normal differs by time and entity |
| Starting point | A single metric job on one key metric |
| When to retrain | Retrain for a new bucket span, function, split field or influencer. Update descriptions and custom rules on the existing detector |
| Grouping detectors | One job for symptom metrics of the same service at the same bucket span. Separate jobs when bucket span, datafeed, aggregation, forecasting or alert policy differ |
| How to split | `partition` when values differ in scale, `by` to compare with its own past, `over` to compare with the population |
| Influencers | Start with up to three. Measure memory and result counts as you add fields needed for investigations |
| Detector descriptions | Always set `detector_description` |

## References

- [Job types](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-anomaly-detection-job-types)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Performing population analysis](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations)
- [Create an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)
- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
