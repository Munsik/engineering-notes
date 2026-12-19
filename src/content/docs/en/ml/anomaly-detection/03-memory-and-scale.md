---
title: "Estimating model_memory_limit and node capacity in Elasticsearch ML"
description: "Estimate memory from the number of distinct split values as well as job count. Check actual usage and model pruning when sizing ML nodes."
translatedFrom: aa3bfe669316daef5341ad1e95a45d42b10a5532
sidebar:
  label: 03. Memory and scale
  order: 3
---

The job count hasn’t changed, but model memory has grown since a service came online. How many more entities would the model track if you split by user instead of host?

:::note[Correction · December 19, 2026]
The previous explanation covered only the job’s waiting option. With no ML node, an accepted open request can leave the job unassigned.
:::

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

Both matrices list machine learning anomaly detection under Platinum and Enterprise. Check node assignment separately from entitlement. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Settings to check before scaling up

| Setting | Default and recommendation | Why it matters |
| --- | --- | --- |
| `model_memory_limit` | `1024mb` by default. Check against the estimate API or the estimate Kibana shows | Near the limit, pruning gets more aggressive. Past it, new entities are no longer modeled. |
| `model_prune_window` | For jobs created after 8.1, the larger of `30d` and 20 times the bucket span | Removes models of entities that have not been updated during this window. Too short a window removes information you still need. |
| `results_index_name` | A dedicated results index for large jobs | Much more efficient when deleting results or renormalizing. Elastic APM's prebuilt jobs use `custom-apm`. |
| `model_plot_config` | Off for large jobs, or keep only some values with `terms` | Expensive with many entities. You still need it to see model bounds (the shaded band) in Kibana. |
| `results_retention_days` | Unlimited by default. Elastic's log jobs use 120 days, for example | System-generated annotations are deleted along with results. Annotations added by users stay. |
| `renormalization_window_days` | By default, the longer of 30 days or 100 bucket spans | When a larger anomaly appears, scores within this window are recalculated. |
| Model snapshot retention | `model_snapshot_retention_days` defaults to 10 days, `daily_model_snapshot_retention_after_days` to 1 day | After one day, only the first snapshot of each day is kept. If you may need to roll back to the state before a big event, retain that snapshot or extend the period. |
| `background_persist_interval` | A random value between 3 and 4 hours by default, minimum 1 hour | A model of several GB can take 10 to 20 minutes just to save, so do not set it too short. |

## Reading memory status

Memory status is in `model_size_stats.memory_status` in the job stats.

| Status | Meaning |
| --- | --- |
| `ok` | Normal. |
| `soft_limit` | Over 60% of the configured limit. Models that have not been used for a while are pruned first. Categorization jobs stop storing new category examples. |
| `hard_limit` | Over the limit. Not all incoming data could be processed. |

```json
GET _ml/anomaly_detectors/<job_id>/_stats
// jobs[0].model_size_stats.memory_status
// jobs[0].model_size_stats.model_bytes / model_bytes_memory_limit / peak_model_bytes
```

In `hard_limit`, the datafeed may look stuck, but restarting the datafeed alone does not fix it.
You have to raise the limit, reduce the cardinality of the split fields (by splitting the job or narrowing the datafeed query), or both.
The order for changing the limit is in the [operations checklist](../06-operations/#order-for-changing-settings).

**When reported bytes exceed the configured limit.** With `model_memory_limit: 16mb` on a single 15-minute detector on ECH 9.6.0, [job stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) reported 27,312,128 and 27,570,176 bytes after 4,032 records (spread 258,048). Both reported `memory_status: ok`. Dividing these values by the configured limit alone would misclassify these runs. Check status, processed counts, peaks and pruning under load. The [50-host test](../11-many-jobs/) also varied by environment. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

## Estimating memory

Before creating a job, use the estimate API to gauge how much memory it will need.
Set `overall_cardinality` to the total number of distinct values of a field, and `max_bucket_cardinality` to the largest number of distinct values that can appear within one bucket. If you are not sure, use the total for both to stay on the safe side.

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

The estimate is only a starting point. Actual usage changes as training goes on, so watch `peak_model_bytes` in a PoC and set the limit with headroom.

[Memory estimates in article 09](../09-manufacturing-aiops/#memory-estimates) shows how sensitive the estimate is to cardinality assumptions. For the same log job, depending on how many `trace.id` values per bucket you assume, the estimate can exceed the limit set on the job.

From Elastic Stack 9.5 (GA), when you edit a closed job in the Anomaly Detection Jobs screen in Kibana and the current `model_memory_limit` differs from the estimate, Kibana shows the estimate and lets you apply it directly. You do not have to recreate the job, but you must stop the datafeed and close the job first ([order for changing settings](../06-operations/#order-for-changing-settings)).

I held the per-bucket maximum at 500 hosts and changed only total hosts from 500 to 5,000. The estimate rose from `26mb` to `167mb` in [both 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts). This API does not measure memory after training.

## ML node layout

On self-managed clusters, I recommend dedicated ML nodes. If nothing else runs on an ML node, you can raise `xpack.ml.max_machine_memory_percent` above the default of 30%. The documentation gives the example of raising it to 90% on a dedicated node with 24GB or more of memory and no other software.

On Elastic Cloud, turning on ML node autoscaling adds and removes nodes as needed.

**Check assignment after a successful open request.** Inspect the [job option](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) `allow_lazy_open` and the [cluster setting](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) `xpack.ml.max_lazy_ml_nodes` together.

I tested four combinations [twice on 9.6.0 without an ML node](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/lazy). With `false` and 0, the open request returned HTTP 429 and the job was `closed`. Enabling the job option, setting the cluster value to 1, or doing both returned HTTP 200 and `opened: true` with an empty `node`. All three jobs were still `opening` on the immediate stats check. Inspect `state` and `assignment_explanation` in `GET _ml/anomaly_detectors/<job_id>/_stats`. This test did not measure time to provision a node or an existing ML node running out of memory.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Measure split-field cardinality when sizing ML nodes.**

Equal job counts can hide different numbers of modeled entities. Compare estimates with actual memory over a representative period and revisit the split and limits if pruning occurs.

</aside>

| Decision | Guide |
| --- | --- |
| `model_memory_limit` | Start from the estimate API, then leave headroom over `peak_model_bytes` from the PoC |
| `hard_limit` | Restarting the datafeed alone does not help. Raise the limit or reduce cardinality |
| Large jobs | A dedicated results index. Turn model plot off or limit it with `terms` |
| Result retention | Set with `results_retention_days`. System annotations are deleted with it |
| `background_persist_interval` | Do not set it too short for large models |
| ML nodes | Check both waiting options, then verify assignment and state in job stats |

## References

- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Estimate job model memory usage (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory)
- [Update an anomaly detection job (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
