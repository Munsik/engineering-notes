---
title: "Choosing a bucket span and datafeed delay for Elasticsearch ML"
description: "Compare anomaly duration with the number of events per bucket. Measure arrival delays before setting the datafeed query delay."
translatedFrom: e6d857f773dc6dcd63e1a106919fe9193594dcab
sidebar:
  label: 02. Bucket span and data
  order: 2
---

Response times spiked for 15 minutes, but no alert fired. Some logs arrived late. Did hourly averaging hide the spike? Or were the slow requests missing when the datafeed ran?

:::note[Scope]
This article covers Elasticsearch and Kibana 9.x on self-managed deployments and Elastic Cloud Hosted (ECH). I checked the documentation and the saved measurements on December 22, 2026. I rechecked [Kibana 9.5.5 and 9.6.0 job definitions](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md) and datafeed settings on December 20, 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Check the datafeed’s read privileges separately from the subscription for running detection. (December 22, 2026)
:::

[Key takeaway](#key-takeaway)

## Bucket span

The model summarizes observations over a `bucket_span`. In a [datafeed](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed), `frequency` sets how often a real-time query runs and `query_delay` sets how far behind the present it reads. Querying every five minutes does not finalize a 15-minute bucket every five minutes. [Including interim results in alerts](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) can give earlier notice, but the anomaly may disappear when the bucket closes.

The [create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) defaults to `5m`. Typical spans range from 5 minutes to 1 hour. Choose a span that divides a day evenly or spans a whole number of days.
Choose it by weighing the resolution you want, how often data arrives, how long anomalies usually last, and how quickly you need the alert.

Jobs that look for the same kind of anomaly can use different spans. The [rare-process jobs](../07-scenarios/) below use these settings in both versions.

| Purpose | Bucket span | Prebuilt job |
| --- | --- | --- |
| Rare process on a Linux host | 45m | `v3_rare_process_by_host_linux_ea` |
| Rare process on a Windows host | 2h | `v3_rare_process_by_host_windows_ea` |

[Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions) track whether a value appears at least once in a bucket. A longer span makes an appearance more likely, so an unusual event can look less distinctive.
The documentation suggests a span under an hour as a starting point. The two-hour Windows job illustrates why you should also check the data and the detection goal.

To see whether a longer average hides a short spike, replay the same input at several spans and compare scores. Create a fresh job for each candidate because you cannot change `bucket_span` in `analysis_config` after job creation. Measure alert latency separately in real time.
[Short spans and fields with many distinct values](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) can increase resource use. Monitor that cost as well.

With an [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), both the bucket span and any explicit query `frequency` must be whole multiples of the histogram interval. For example, a 15-minute span works with a 5-minute interval, but a 3-minute query frequency does not.

<span id="does-a-15-minute-spike-disappear-in-an-hourly-bucket"></span>

### A 15-minute spike in a one-hour bucket

On ECH 9.6.0 each job processed 4,032 synthetic latency samples taken five minutes apart over 14 days. Values ranged from 50 to 60 ms except for the first three samples of the hour starting at 18:00 UTC on December 16, 2026. Those rose to 200, 207 and 203 ms. Each span had two fresh `high_mean` jobs with a fixed five-minute query frequency. The table shows measurements for that hour.

| Bucket span | Mean latency in the bucket where the spike began | Final records in that hour | Peak `record_score` |
| --- | ---: | ---: | ---: |
| 5 minutes | 200 ms | 12 | 94.89 |
| 15 minutes | 203.33 ms | 4 | 94.89 |
| 1 hour | 92.08 ms | 1 | 92.49 |

All three measures matched across [both runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json). The hourly mean was 1,105 ms divided by 12, or 92.08 ms. [Final records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) are anomaly results with `is_interim: false`. The 12 records and the single record cover the same hour with one spike. Neither count tells you how many incidents or alerts there were.

The peak is the largest `record_score` returned for that hour in each job. Higher values on this normalized 0–100 scale indicate more unusual observations for that model. The [bucket score](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) combines record results.

Suppose you review peaks of 90 or higher. All three spans qualify. Raise that cutoff to 93 and only the hourly span drops out. Both cutoffs are examples. The baseline was stable and the spike began on a bucket boundary. Repeat the comparison with the spike straddling two buckets. Historical replay cannot measure live alert latency.

[Key takeaway](#key-takeaway)

A [separate aggregation test](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows) held the interval at 15 minutes. Starting at minute zero, we recorded 10, 10, 100, 100, 100 and 10 ms at five-minute intervals. The two means were 40 and 70 ms. Shifting the boundaries by ten minutes put all three high values in the window from minute 10 up to but excluding minute 25, averaging 100 ms. Restoring the boundaries brought the highest mean back to 70 ms in both runs. We ran only an Elasticsearch aggregation here. To see how anomaly scores change, run a separate ML job.

## How much data training needs

| Function type | Minimum data |
| --- | --- |
| Sampled metrics such as `mean`, `min`, `max`, `median` | 8 non-empty buckets or 2 hours, whichever is longer |
| Other non-zero, non-null and count-based values | 4 non-empty buckets or 2 hours, whichever is longer |
| `count`, `sum` (functions where empty buckets matter) | 8 buckets or 2 hours, whichever is longer |
| `rare` | Plan for at least 20 buckets for typical data. Population models may learn faster depending on participation per bucket |

The [FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting) distinguishes minimum data requirements from practical guidance on how much history to use.
For periodic data, start with more than three weeks of history. For nonperiodic data, try a few hundred buckets. Three weeks cannot guarantee that the model has learned a weekly pattern.
For forecasts, aim for at least as much history as the forecast horizon.

Before enabling alerts, [replay known incidents and normal periods](../06-operations/#validate-before-turning-on-alerts) and check for missed events and false alarms.

## Filtering in the datafeed

Suppose you only analyze successful authentications. This example assumes that `event.outcome` and `process.name` are `keyword` fields. A [term query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query) matches an exact indexed term. Remove the `must_not` clause if authentications from those processes also need investigation.

```json
{
  "query": {
    "bool": {
      "filter": [{ "term": { "event.outcome": "success" } }],
      "must_not": [{ "terms": { "process.name": ["elastic-agent", "metricbeat", "filebeat"] } }]
    }
  }
}
```

Fields that need calculation, such as converting a ratio (0 to 1) into an integer percentage, can be created with the datafeed's `runtime_mappings` without touching the source index. [Converting utilization in article 09](../09-manufacturing-aiops/#converting-utilization) does this to make custom rule thresholds easier to read.

## Late-arriving data

When a document becomes searchable after a real-time datafeed has read that interval, the initial analysis can miss it.

The [datafeed’s `query_delay`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) sets how far behind real time to query. The default is chosen at random between 60 and 120 seconds to spread the load across jobs.

If ingest delays recur on a regular basis, functions such as `low_count` can produce false positives, because a bucket that has not received all its data looks like a drop in volume.

For real-time datafeeds, the [delayed data check](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection) compares document counts over a window ending at the latest finalized bucket. The [default window](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) is the larger of two hours and eight bucket spans. The check runs every 15 minutes or once per window, whichever is shorter. With a 30-minute span, the default check looks back four hours every 15 minutes.

The check is unreliable if an aggregation filters data or if you set `summary_count_field_name` without aggregations. For aggregated input, set this field to `doc_count` to use the check. If you choose another field name, you must disable the check. Compare source and aggregated counts in the same units even when no warning appears.

## Checking when missing documents became searchable

1. For a job that takes one input per source document, use the same indices, filters and time field as the datafeed. Recount source documents from the start of the bucket up to but excluding its end. Compare this count with [`event_count` for the finalized bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). This field counts inputs the job processed. Anomaly records count results.
2. For example, 120 source documents and 100 processed inputs leave a gap of 20. That gap alone cannot establish the cause. Check clock skew and filters, then see whether the missing documents became searchable after the query. [`event.ingested`](https://www.elastic.co/docs/reference/ecs/ecs-event) marks arrival at the central store. You need separate search logs to check visibility.
3. Once you confirm late arrival, hold the span and query frequency constant and test a longer `query_delay`. The 95th percentile (P95) of event-to-ingest time is one candidate. If the time from incident onset to alert exceeds the deadline, hold off on the change and investigate the ingest pipeline even if fewer events go missing. If search logs are missing, record query times and when each document first appears in a search during the next live test.

## Sparse data and aggregated input

`count` and `sum` are strongly affected by empty buckets, because they learn periods with no data as a meaningful "zero". If data naturally arrives in bursts and empty periods do not matter, use [`non_zero_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions) or [`non_null_sum`](https://www.elastic.co/docs/reference/machine-learning/ml-sum-functions). Neither supports population analysis.

`count` and `mean` look in both directions, up and down. If you only care about one direction, use directional functions such as `high_count`, `low_count` or `high_mean`. Results in the other direction will not appear at all.

An [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation) summarizes data on the data nodes. Check the following settings.

- Use `date_histogram` or a top-level `composite` with a `max` aggregation on the time field. A `composite` must have exactly one `date_histogram` source, sorted in ascending order.
- `time_zone` must be UTC.
- Match the aggregation name to its field. Set `summary_count_field_name` to the field holding the number of raw observations. The [function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions) excludes the `metric` function from use with `summary_count_field_name`. Check the `doc_count` requirement above if you use delayed data checks.
- The recommended interval is one tenth of the bucket span for metric and sum functions, and equal to the bucket span for count and rare.
- Consider `composite` when a field has more than 1,000 distinct values or you have several influencers or partition fields.
- The [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) recommends `auto` for `chunking_config.mode` without aggregations. With aggregations use `manual` and test different `time_span` values to control the time covered by each search. With `off`, searches are not split into time chunks. Check the stored configuration for existing jobs.

A real example of reading an APM metrics index with a `composite` aggregation is in [A2 in article 09](../09-manufacturing-aiops/#a2-key-mes-transactions-mes-apm-key-tx).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a long bucket hides a brief spike despite complete input, test a shorter bucket span.**

More empty buckets do not tell you whether the anomaly disappeared. For jobs with one input per document, compare source counts with the finalized bucket’s `event_count` under matching conditions. If missing documents became searchable after the query, hold the span fixed and increase only `query_delay`. Reject the change if alerts miss their deadline.

The synthetic 15-minute spike reached a peak record score of 92.49 with hourly buckets and 94.89 with both five- and 15-minute buckets. Raising the review cutoff from 90 to 93 rules out only the hourly span.

</aside>

| Decision | Guide |
| --- | --- |
| Bucket span | Divide a day evenly or use whole days. Test whether a spike crossing a boundary still meets your review cutoff |
| Training history | Try more than three weeks for periodic data. Replay incidents and normal periods to check misses and false alarms |
| Data not worth analyzing | Exclude it in the datafeed query with `term` filters |
| Late data | Test `query_delay` against observed ingest delays, search visibility and alert latency |
| Direction | `high_` or `low_` functions when only one side matters |
| Aggregation datafeeds | Set `summary_count_field_name`, use UTC and the recommended interval. Use `composite` above 1,000 cardinality |

For each candidate, record the span, query delay, missing input count, peak score, actual alert time and reason for the decision. Next, check [memory per job and available node capacity](../03-memory-and-scale/).

## References

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
