---
title: "Choosing a bucket span and datafeed delay for Elasticsearch ML"
description: "Compare anomaly duration with the number of events per bucket. Measure arrival delays before setting the datafeed query delay."
translatedFrom: 6b4de670777ef9eb4168638a847b4b5bd3b0f64e
sidebar:
  label: 02. Bucket span and data
  order: 2
---

Errors spike for a few minutes. Some logs arrive late. Would shorter analysis intervals, or buckets, surface the incident? Test bucket span separately from how long the datafeed waits for late events.

:::note[Scope]
For Elasticsearch and Kibana 9.x. I rechecked [Kibana 9.5.5 and 9.6.0 job definitions](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) and datafeed settings on December 20, 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Check the datafeed’s read privileges separately from the subscription for running detection. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Bucket span

Time to a final result depends on where the event falls in its bucket, datafeed delay and rule scheduling. Including interim results can produce alerts before the bucket is final.
The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `5m`. Typical spans range from 5 minutes to 1 hour. Choose a span that divides a day evenly or spans a whole number of days.
Choose it by weighing the resolution you want, how often data arrives, how long anomalies usually last, and how quickly you need the alert.

Jobs that look for the same kind of anomaly can use different spans. The [rare-process jobs](../07-scenarios/) below use these settings in both versions.

| Purpose | Bucket span | Prebuilt job |
| --- | --- | --- |
| Rare process on a Linux host | 45m | `v3_rare_process_by_host_linux_ea` |
| Rare process on a Windows host | 2h | `v3_rare_process_by_host_windows_ea` |

[Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) track whether a value appears at least once in a bucket. A longer span makes an appearance more likely, so an unusual event can look less distinctive.
The documentation suggests a span under an hour as a starting point. The two-hour Windows job illustrates why you should also check the data and the detection goal.

To see whether a longer average hides a short spike, replay the same input at several spans and compare the scores and detection delays.
[Short spans and fields with many distinct values](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) can increase resource use. Monitor that cost as well.

With an [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), both the bucket span and any explicit query `frequency` must be whole multiples of the histogram interval. For example, a 15-minute span works with a 5-minute interval, but a 3-minute query frequency does not.

<span id="does-a-15-minute-spike-disappear-in-an-hourly-bucket"></span>

### A 15-minute spike in a one-hour bucket

On ECH 9.6.0, latency was 50–60 ms every five minutes for 14 days except for the first three samples of one hour at 200, 207 and 203 ms. I created fresh `high_mean` jobs twice per condition.

| Bucket span | Mean latency in the bucket where the spike began | Final records in that hour | Peak `record_score` |
| --- | ---: | ---: | ---: |
| 5 minutes | 200 ms | 12 | 94.89 |
| 15 minutes | 203.33 ms | 4 | 94.89 |
| 1 hour | 92.08 ms | 1 | 92.49 |

All three measures matched across [both runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json). The hourly mean is the sum of 12 five-minute observations divided by 12. The mean fell to 92.08 ms, yet the **peak score was 92.49**. A higher [score](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) indicates a larger departure from the expected pattern. Here the baseline was stable and the spike began on a bucket boundary. If a low score hides an incident, vary its start time, duration and baseline variability one at a time. Historical replay cannot measure live alert latency.

## How much data training needs

| Function type | Minimum data |
| --- | --- |
| Sampled metrics such as `mean`, `min`, `max`, `median` | 8 non-empty buckets or 2 hours, whichever is longer |
| Other non-zero, non-null and count-based values | 4 non-empty buckets or 2 hours, whichever is longer |
| `count`, `sum` (functions where empty buckets matter) | 8 buckets or 2 hours |
| `rare` | Usually about 20 buckets. Can be faster with population analysis |

The [FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) distinguishes minimum data requirements from practical guidance on how much history to use.
For periodic data, start with more than three weeks of history. For nonperiodic data, try a few hundred buckets. Three weeks cannot guarantee that the model has learned a weekly pattern.
For forecasts, aim for at least as much history as the forecast horizon.

Before enabling alerts, [replay known incidents and normal periods](../06-operations/#validate-before-turning-on-alerts) and check for missed events and false alarms.

## Filtering in the datafeed

The cleanest way to handle data you do not need to analyze is to leave it out in the datafeed query.
It never reaches the model, so it saves memory and creates no noise.

Elastic Security's authentication jobs do this. The query excludes the collectors' own processes, such as Elastic Agent and Beats, with `must_not`, and selects only successful authentication events with `filter`.
Use simple, fast conditions like `term` filters rather than `match`.

It looks roughly like this. The values are for illustration and differ from the actual prebuilt job.

```json
"query": {
  "bool": {
    "filter": [ { "term": { "event.outcome": "success" } } ],
    "must_not": [ { "terms": { "process.name": ["elastic-agent", "metricbeat", "filebeat"] } } ]
  }
}
```

Fields that need calculation, such as converting a ratio (0 to 1) into an integer percentage, can be created with the datafeed's `runtime_mappings` without touching the source index. [Converting utilization in article 09](../09-manufacturing-aiops/#converting-utilization) does this to make custom rule thresholds easier to read.

## Late-arriving data

When a document becomes searchable after a real-time datafeed has read that interval, the initial analysis can miss it.

The [datafeed’s `query_delay`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) sets how far behind real time to query. The default is chosen at random between 60 and 120 seconds to spread the load across jobs.

If ingest delays recur on a regular basis, functions such as `low_count` can produce false positives, because a bucket that has not received all its data looks like a drop in volume.

For real-time datafeeds, the [delayed data check](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection) compares document counts over a window ending at the latest finalized bucket. The [default window](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) is the larger of two hours and eight bucket spans. The check runs every 15 minutes or once per window, whichever is shorter. With a 30-minute span, the default check looks back four hours every 15 minutes.

The check can be unreliable if an aggregation filters data, if aggregated input uses a `summary_count_field_name` other than `doc_count`, or if you set this field without aggregations. In those cases, reconcile source and analyzed counts per bucket even when no warning appears.
If you see `Datafeed missed XXXX documents due to ingest latency`, measure the time from the event to ingestion. Check for clock skew and pipeline delays. Then test a larger `query_delay` and compare both missed events and detection latency.

:::tip
One starting point is the 95th percentile (P95) of the time from the event to ingestion. The `event.ingested` timestamp alone cannot tell you when a document became searchable. Check search visibility and remaining gaps after changing the delay.
:::

## Sparse data and aggregated input

`count` and `sum` are strongly affected by empty buckets, because they learn periods with no data as a meaningful "zero". If data naturally arrives in bursts and empty periods do not matter, use `non_zero_count` or `non_null_sum`. Neither supports population analysis.

The default functions look in both directions, up and down. If you only care about one direction, use directional functions such as `high_count`, `low_count` or `high_mean`. Results in the other direction will not appear at all.

An [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation) summarizes data on the data nodes. Check the following settings.

- Use `date_histogram` or a top-level `composite` with a `max` aggregation on the time field. A `composite` must have exactly one `date_histogram` source, sorted in ascending order.
- `time_zone` must be UTC.
- Match the aggregation name to its field. Set `summary_count_field_name` to the field holding the number of raw observations. Check the `doc_count` requirement above if you use delayed data checks.
- The recommended interval is one tenth of the bucket span for metric and sum functions, and equal to the bucket span for count and rare.
- Consider `composite` when a field has more than 1,000 distinct values or you have several influencers or partition fields.
- The [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) recommends `auto` for `chunking_config.mode` without aggregations. With aggregations use `manual` and test different `time_span` values to control the time covered by each search. With `off`, searches are not split into time chunks. Check the stored configuration for existing jobs.

A real example of reading an APM metrics index with a `composite` aggregation is in [A2 in article 09](../09-manufacturing-aiops/#a2-key-mes-transactions-mes-apm-key-tx).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test bucket spans against the duration of the event you need to catch.**

Late arrivals can leave short buckets empty. Check counts and arrival delays per bucket. If lateness explains the gaps, adjust the datafeed delay first.

</aside>

| Decision | Guide |
| --- | --- |
| Bucket span | Analysis interval. Usually 5 minutes to 1 hour, a value that divides an hour or a day cleanly. Short for rare, smaller to catch short spikes |
| Training history | Try more than three weeks for periodic data. Replay incidents and normal periods to check misses and false alarms |
| Data not worth analyzing | Exclude it in the datafeed query with `term` filters |
| Late data | Test `query_delay` against observed ingest delays, search visibility and alert latency |
| Direction | `high_` or `low_` functions when only one side matters |
| Aggregation datafeeds | Set `summary_count_field_name`, use UTC and the recommended interval. Use `composite` above 1,000 cardinality |

## References

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
