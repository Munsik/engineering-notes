---
title: "Estimating model_memory_limit and node capacity in Elasticsearch ML"
description: "When hosts change, count distinct names across the full period and per 15-minute bucket. Check peak memory, the effective limit and node assignment."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Memory and scale
  order: 3
tags: [anomalies, performance]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-27'
---

A service replaces servers every night. Your job counts requests per host in 15-minute buckets. You still see at most 500 hosts in any bucket, but the number of distinct host names in a month has risen from 500 to 5,000. Can you keep the current memory limit?

Recalculate the estimate using both counts, 5,000 for the month and 500 for the busiest bucket by host count. Then replay a period that includes host turnover and compare the job’s observed memory usage with the limit in effect at the time.

:::note[Correction · December 19, 2026]
The previous explanation covered only the job’s waiting option. With no ML node, an accepted open request can leave the job unassigned.
:::

:::note[Scope]
This covers self-managed Elasticsearch and Kibana 9.x and Elastic Cloud Hosted (ECH). The opening scenario is hypothetical. On December 25, 2026, we compared the [Elasticsearch 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch) test records with the documentation. Elastic lists [anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection) as generally available on the Elastic Stack and [ML settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) as generally available on self-managed deployments and ECH.

On December 27, 2026, we rechecked the [local 9.6.0 Trial records from chapter 11](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/README.md). The [December 18 setup and inputs](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96) belong to an earlier test.

In the [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices, the Anomaly detection rows of the machine learning section, such as Single metric and multi-metric, are listed under Platinum and Enterprise. Self-managed Platinum is for existing customers.
:::

[Key takeaway](#key-takeaway)

## Estimating memory

The [estimate API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory) uses different counts for different field roles. It requires the `manage_ml` cluster privilege.

| Input | What to count |
| --- | --- |
| `overall_cardinality` | Distinct values across the analysis period for each field a detector uses as `by_field_name`, `over_field_name` or `partition_field_name` |
| `max_bucket_cardinality` | The highest distinct count in any one bucket for each influencer. Adding a non-influencer to this input leaves the estimate unchanged. |

This job learns a separate baseline for each `host.name` (`partition_field_name`) and looks for hosts that contributed to an anomaly (`influencers`). Start with 500 for both inputs, then change only the overall count to 5,000. Summing per-bucket counts can double-count hosts that appear in multiple buckets.

```http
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

The test held the per-bucket maximum at 500 hosts and changed only total hosts from 500 to 5,000. The estimate rose from `26mb` to `167mb` in [both 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts). The API returned `167mb` in `model_memory_estimate`. This test trained no model, so the actual peak and whether that limit would suffice remain unknown.

What if you only know the busiest bucket’s host count? In [two separate 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/582aa64c1163a9871eed52af7c76461bee4e7560/labs/editorial-103/collector-and-cardinality), omitting just `overall_cardinality` from the request above returned HTTP 400. The per-bucket maximum alone was insufficient for this partitioned job. Restoring the overall count to 500 brought the estimate back to `26mb` both times.

In the [log job in article 09](../09-manufacturing-aiops/#memory-estimates), the count to check is the number of distinct `trace.id` values per bucket. Label any assumed maximum and measure it again across a period that includes peak traffic.

What if only some hosts change? In the first 15 minutes, a and b each send one record. The next 15 minutes bring two more records. The total number of distinct hosts depends on who sent them.

| Hosts in the second bucket | Hosts across both buckets | Overall count | Bucket maximum |
| --- | --- | ---: | ---: |
| a, b | a, b | 2 | 2 |
| a, c | a, b, c | 3 | 2 |
| c, d | a, b, c, d | 4 | 2 |

Adding the bucket counts in the middle row counts a twice. The [original synthetic test](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking) switched from the first row to the last and back in two runs. The middle row is a separate calculation to illustrate partial turnover. Even a processed count of four cannot tell you which hosts the job modeled.

## Reading memory status

Save [job stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) at intervals while replaying a representative period. The request requires the `monitor_ml` cluster privilege.

```http
GET _ml/anomaly_detectors/<job_id>/_stats
```

Use the datafeed’s time range and query to list the input `host.name` values and compare them with the expected hosts. For the same job, compare the change in `jobs[0].data_counts.processed_record_count` across the replay with the expected number of records sent to the job. If the datafeed aggregates the input, [the job receives aggregated input](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), so count the expected records after aggregation. If the count falls short, check for increases in `invalid_date_count` and `out_of_order_timestamp_count` over the same period.

For each response, save the server’s timestamp for the statistics (`log_time`), usage (`model_bytes`), limit (`model_bytes_memory_limit`), peak (`peak_model_bytes`) and [memory status](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) from `jobs[0].model_size_stats`. Mark the limit or peak as missing if the response omits it. The peak covers the model’s history. If it was already that high before the replay, you cannot tell from that figure whether usage reached it again.

| `memory_status` | Interpretation and action |
| --- | --- |
| `ok` | Normal at this observation. Check counts and earlier samples too. |
| `soft_limit` | The alerting guide describes usage above 60% of the limit. The job prunes older unused models more aggressively. Categorization jobs also stop storing new category examples. If this recurs, check the split and peak usage. |
| `hard_limit` | The job stops modeling new entities. Check capacity for a higher limit or divide the workload. Restarting the datafeed alone does not establish that missed entities have been recovered. |

Does a final `ok` mean the job has memory to spare? Consider the [host comparison in chapter 11](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/PLAN.md). We rechecked its saved statistics. This test used one `high_mean` job per host to track latency in 15-minute buckets, separate from the `count` estimate above.

In each of two independent Linux environments, a single node ran [jobs for 50 hosts](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/split.py) twice, the second time in reverse order. Each job requested `16mb` and processed 4,032 synthetic records. All 200 closed jobs reported `ok`. Each peak matched the final `model_bytes` and exceeded the displayed limit of 16,777,216 bytes.

| First run, host `h46` | Peak (bytes) | `model_bytes_exceeded` |
| --- | ---: | ---: |
| [Environment 1](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/results/env1/split/stats-unfiltered.json) | 26,906,624 | 0 |
| [Environment 2](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/results/env2/split/stats-unfiltered.json) | 25,067,520 | 0 |

The plan expected at most 1% variation. Across the [four comparisons](https://github.com/Munsik/engineering-notes/blob/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local/analyze.py), the largest relative difference for the same host was 7.34%, using the second row as the denominator. Don't size a job from one of these peaks.

The [alerting guide](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) defines `model_bytes_exceeded` as the excess at the last allocation failure. It can be zero even when the peak exceeds the limit. The test stops if the final status differs from `ok`. We cannot infer the status history or a failure rate.

The [December 18 ECH records](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json) kept only `model_bytes` and `memory_status` from the model size statistics. The response filter omitted the limit and peak. We cannot use those records to judge headroom.

A [separate 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/034ff133aec8d684630cc9e1deea25b8c33bdaa3/labs/editorial-103/limits-and-grades) requested `16mb` for a `count` job. We expected to see 16,777,216 and a peak before sending data. Both predictions failed on both nodes. On two fresh nodes we repeated the initial check, sent two synthetic records to each job in one batch and closed the jobs.

| Observation | Limit field as returned | Peak |
| --- | ---: | --- |
| After opening, before input | `16` | Field absent |
| Immediately after processing the first record | No stats request | No stats request |
| After processing two records and closing | `16,777,216` | 23,068,672 bytes in run 1 and 23,592,960 bytes in run 2 |

The test sent both records in one request. Both the limit and the peak immediately after the first record are unknown. The test recorded `16` only before input. We cannot tell when the reported limit changed, so avoid calculating utilization from the initial reading. Both peaks exceeded the limit shown after closure and differed by 524,288 bytes. Both jobs reported `ok` after closure. That final status leaves their status during processing unknown.

On the next replay, save unfiltered stats before and after hosts change. Compare usage and peak with the limit for the same job over a period when that limit stayed constant. Defer the decision to keep the limit if the limit or peak is missing. Substituting the requested limit or the last usage reading for a missing value can give a misleading picture of headroom. [Key takeaway](#key-takeaway)

## Settings to check before scaling up

The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) and [scaling guide](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) describe `model_memory_limit` as an approximate limit for analysis. If usage grows as hosts turn over, check the partition field and `model_prune_window`. Twenty 15-minute buckets span five hours, so a new job in this example uses the longer default window of 30 days. Shortening results retention reduces stored results. A separate setting governs when to prune inactive host models.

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

On self-managed clusters, check the cluster cap first. If you omit it, the default is `0` (unlimited) with manual sizing. With automatic memory sizing, it defaults to the largest limit the current cluster can accommodate. In [two runs on self-managed Elasticsearch 9.6.0 with a Trial license](https://github.com/Munsik/engineering-notes/tree/a0e4978968b962c597ac4a8ae0bf5e3cc7749e0f/labs/editorial-103/latest-and-cap), we set the cap to `64mb`. A job with no explicit limit and one requesting `64mb` both received `64mb`. A request for `65mb` returned HTTP 400. After we lowered the cap to `32mb`, both existing jobs kept `64mb`. Only the new job without an explicit limit received `32mb`. We did not open the jobs, so we cannot tell whether a node could run them.

[Stop the datafeed and close the job](../06-operations/#order-for-changing-settings) before raising the limit. Starting in [Kibana 9.5.0](https://www.elastic.co/docs/release-notes/kibana), select Apply when the estimate in the job editor differs from the current setting. Lowering the limit below current model usage requires a new job. If you need to cover entities missed during `hard_limit`, check source retention and capacity, then replay the period in a new job with a higher limit.

## ML node layout

The largest job must fit on a single ML node. Also check aggregate capacity for all jobs that will be open together. The [50-host comparison and placement limits](../11-many-jobs/) cover constraints on running multiple jobs.

On self-managed clusters, enabling `xpack.ml.use_auto_machine_memory_percent` overrides the fixed percentage. With manual sizing, `xpack.ml.max_machine_memory_percent` defaults to 30%. The guide’s 90% example assumes a dedicated node with at least 24 GB of RAM, a 2 GB JVM heap and no other software. On ECH, check the maximum node size even with autoscaling enabled.

Inspect the [job option](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) `allow_lazy_open` and the [cluster setting](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) `xpack.ml.max_lazy_ml_nodes` together. On self-managed clusters, waiting for a node only helps if an external process can add one. When operator privileges are enabled, only operators can change this cluster setting.

The test covered four combinations [twice on 9.6.0 without an ML node](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy). With `false` and 0, the open request returned HTTP 429 and the job was `closed`. Enabling the job option, setting the cluster value to 1, or doing both returned HTTP 200 and `opened: true` with an empty `node`. All three jobs were still `opening` on the immediate stats check. Inspect `state` and `assignment_explanation` in `GET _ml/anomaly_detectors/<job_id>/_stats`. We left earlier jobs waiting for assignment within each run. We did not test provisioning time or what happens when an existing ML node runs out of memory.

If `node` is empty in the [open response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job), defer the cutover. Once stats show an assigned node and state `opened`, start the datafeed and verify that the processed count rises.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Estimate memory from distinct split values, then compare peak usage with the effective limit to decide whether to keep it.**

Even with the same number of jobs, host turnover can increase the number of hosts to model. Holding the maximum at 500 hosts per 15 minutes and raising the total from 500 to 5,000 increased the estimate from `26mb` to `167mb`.

Compare the host lists and the expected and processed counts across the replay. Defer the decision if the effective limit or peak usage is unknown. Keep the limit if the hosts and counts match, status stays `ok` and there is headroom even at peak usage. If you see `hard_limit`, consider a higher limit or split the job. Defer cutover until the job has a node.

</aside>

## References

- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Estimate job model memory usage (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
