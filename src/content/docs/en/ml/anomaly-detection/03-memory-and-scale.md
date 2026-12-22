---
title: "Estimating model_memory_limit and node capacity in Elasticsearch ML"
description: "Estimate memory from the number of distinct split values as well as job count. Check actual usage and model pruning when sizing ML nodes."
translatedFrom: 6567cdf3ff4566ff14a311aebac2032c5bc03b0a
sidebar:
  label: 03. Memory and scale
  order: 3
---

After a service launch, you still see at most 500 hosts in each 15-minute bucket. Hosts rotate, though, and the monthly total reaches 5,000 distinct hosts. Can you keep the same memory limit for a job that learns a separate baseline for each host?

:::note[Correction · December 19, 2026]
The previous explanation covered only the job’s waiting option. With no ML node, an accepted open request can leave the job unassigned.
:::

:::note[Scope]
This covers self-managed Elasticsearch and Kibana 9.x and Elastic Cloud Hosted (ECH). We checked the documentation and the 9.6.0 synthetic tests on December 22, 2026. The month in the opening example is hypothetical.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

Machine learning anomaly detection is listed under Platinum and Enterprise in the [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices. Self-managed Platinum is for existing customers.
:::

[Key takeaway](#key-takeaway)

## Estimating memory

The [estimate API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory) uses different counts for different field roles. It requires the `manage_ml` cluster privilege.

| Input | What to count |
| --- | --- |
| `overall_cardinality` | Distinct values across the analysis period for each field a detector uses as `by_field_name`, `over_field_name` or `partition_field_name` |
| `max_bucket_cardinality` | The highest distinct count in any one bucket for each influencer. Adding a non-influencer to this input leaves the estimate unchanged. |

This job learns a separate baseline for each `host.name` (`partition_field_name`) and looks for hosts that contributed to an anomaly (`influencers`). Start with 500 for both inputs, then change only the overall count to 5,000. Summing per-bucket counts can double-count hosts that appear in multiple buckets.

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "function": "count", "partition_field_name": "host.name" }
    ],
    "influencers": ["host.name"]
  },
  "overall_cardinality": { "host.name": 500 },
  "max_bucket_cardinality": { "host.name": 500 }
}
```

The test held the per-bucket maximum at 500 hosts and changed only total hosts from 500 to 5,000. The estimate rose from `26mb` to `167mb` in [both 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts). The test did not train a model. Actual usage for 5,000 hosts remains unknown and could fall above or below the estimate.

In the [log job in article 09](../09-manufacturing-aiops/#memory-estimates), the count to check is the number of distinct `trace.id` values per bucket. Label any assumed maximum and measure it again across a period that includes peak traffic.

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking), each of two 15-minute buckets contained two hosts. With a and b in both buckets, the union held two hosts. Replacing only the second pair with c and d brought the total to four. Restoring a and b brought it back to two in both runs. All three cases had four documents. Checking the count alone would have missed the host turnover. This test compared host IDs without training a model for each host.

## Reading memory status

Save [job stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) at intervals while replaying a representative period. The request requires the `monitor_ml` cluster privilege.

```http
GET _ml/anomaly_detectors/<job_id>/_stats
```

Compare `jobs[0].data_counts.processed_record_count` with the expected count for that job. Under `jobs[0].model_size_stats`, record current usage (`model_bytes`), limit (`model_bytes_memory_limit`) and peak (`peak_model_bytes`) with the observation time and [memory status](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts).

| `memory_status` | Interpretation and action |
| --- | --- |
| `ok` | Normal at this observation. Check counts and earlier samples too. |
| `soft_limit` | The alerting guide describes usage above 60% of the limit. The job prunes older unused models more aggressively. Categorization jobs also stop storing new category examples. If this recurs, check the split and peak usage. |
| `hard_limit` | The job stops modeling new entities. Check capacity for a higher limit or divide the workload. Restarting the datafeed alone does not establish that missed entities have been recovered. |

A separate ECH 9.6.0 test set `16mb` on a job with one `high_mean` detector for latency and a 15-minute bucket span. Only IDs ending in `-15m` from the [two runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json) appear below.

| Run | Records processed | Final `model_bytes` | `memory_status` |
| --- | ---: | ---: | --- |
| 1 | 4,032 | 27,312,128 | `ok` |
| 2 | 4,032 | 27,570,176 | `ok` |

The readings differed by 258,048 bytes. Both jobs were `closed` and reported values above the requested 16 MiB. The stats request used `filter_path` to keep only `model_bytes` and `memory_status` from the model size statistics. The response therefore cannot establish the effective limit or the peak. Without those fields or a history of status changes, we cannot tell whether the jobs hit the limit or why the readings exceeded the requested value.

In a [separate 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades), we set the limit to `16mb`. After the job opened but before it received any data, the unfiltered stats showed `16` in the limit field and no peak. Applying the same filter removed both fields. Removing the filter still gave no peak.

We repeated those steps on two fresh nodes, processed two synthetic records per job and closed the jobs. Both limit fields now read `16,777,216`. Peak usage was 23,068,672 and 23,592,960 bytes, a difference of 524,288 bytes. Both jobs reported `ok`. We did not isolate when the values changed between ingestion and closure. Avoid computing utilization from the initial reading or inferring status during processing from the final state.

On the next replay, run the stats request above without a response filter. Compare usage and the effective limit from the same observation of the same job. If either the limit or the peak is missing, defer the decision to keep the limit. The requested value cannot fill in for the effective limit, and the last reading cannot fill in for the peak. [Key takeaway](#key-takeaway)

## Settings to check before scaling up

The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) and [scaling guide](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) describe `model_memory_limit` as an approximate limit for analysis. Shortening results retention leaves the learned model unchanged.

| Setting | Default and decision |
| --- | --- |
| `model_memory_limit` | Defaults to `1024mb`. If the cluster setting `xpack.ml.max_model_memory_limit` is positive and below `1024mb`, its value becomes the default. |
| `model_prune_window` | New 9.x jobs use the longer of `30d` and 20 bucket spans. Set a custom window to a multiple of the bucket span. A short window can prune models for infrequent entities. |
| `results_index_name` | Consider a dedicated results index for a large job. Switching from a shared index requires cloning or creating a job. |
| `model_plot_config` | When enabled, model plot writes one result document per bucket for each split value it tracks. If you restrict collection with `terms`, only the specified values appear in Single Metric Viewer. Turning model plot off removes the shaded bounds. |
| `results_retention_days` | The default is unlimited. Predefined log configurations use 120 days. Age is relative to the latest bucket result. |
| `renormalization_window_days` | The score adjustment window defaults to the longer of 30 days and 100 bucket spans. |
| `model_snapshot_retention_days` | New jobs keep 10 days by default, relative to the latest snapshot. With `daily_model_snapshot_retention_after_days` at its default of one day, only the first snapshot per day survives beyond that threshold. |
| `background_persist_interval` | The default varies randomly between 3 and 4 hours. The minimum is 1 hour. Saving a model of several GB can take 10 to 20 minutes. |

[Stop the datafeed and close the job](../06-operations/#order-for-changing-settings) before raising the limit. Starting in [Kibana 9.5.0](https://www.elastic.co/docs/release-notes/kibana), select Apply when the estimate in the job editor differs from the current setting. Lowering the limit below current model usage requires a new job. If you need to cover entities missed during `hard_limit`, check source retention and capacity, then replay the period in a new job with a higher limit.

## ML node layout

The largest job must fit on a single ML node. Also check aggregate capacity for all jobs that will be open together. The [50-host comparison and placement limits](../11-many-jobs/) cover constraints on running multiple jobs.

On self-managed clusters, enabling `xpack.ml.use_auto_machine_memory_percent` overrides the fixed percentage. With manual sizing, `xpack.ml.max_machine_memory_percent` defaults to 30%. The guide’s 90% example assumes a dedicated node with at least 24 GB of RAM, a 2 GB JVM heap and no other software. On ECH, check the maximum node size even with autoscaling enabled.

Inspect the [job option](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) `allow_lazy_open` and the [cluster setting](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) `xpack.ml.max_lazy_ml_nodes` together.

The test covered four combinations [twice on 9.6.0 without an ML node](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy). With `false` and 0, the open request returned HTTP 429 and the job was `closed`. Enabling the job option, setting the cluster value to 1, or doing both returned HTTP 200 and `opened: true` with an empty `node`. All three jobs were still `opening` on the immediate stats check. Inspect `state` and `assignment_explanation` in `GET _ml/anomaly_detectors/<job_id>/_stats`. We left earlier jobs waiting for assignment within each run. We did not test provisioning time or what happens when an existing ML node runs out of memory.

If `node` is empty in the [open response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job), defer the cutover. Once stats show an assigned node and state `opened`, start the datafeed and verify that the processed count rises.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Check the number of distinct values in the split field before sizing memory. Job count alone cannot tell you how much you need.**

A job that models each host separately can track more hosts as machines turn over. Holding the maximum at 500 hosts per 15 minutes and raising the total from 500 to 5,000 increased the estimate from `26mb` to `167mb`.

Compare the host lists and the expected and processed counts. Defer the decision if the effective limit or peak usage is unknown. Keep the limit if the hosts and counts match, status stays `ok` and there is headroom even at peak usage. If you see `hard_limit`, consider a higher limit or split the job. Defer cutover until the job has a node.

</aside>

## References

- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Estimate job model memory usage (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
