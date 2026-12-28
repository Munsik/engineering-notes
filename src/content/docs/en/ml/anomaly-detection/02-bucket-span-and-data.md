---
title: "Choosing a bucket span and datafeed delay for Elasticsearch ML"
description: "Compare anomaly duration with the number of events per bucket. Measure arrival delays before setting the datafeed query delay."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 02. Bucket span and data
  order: 2
tags: [anomalies, modeling]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-25'
---

Response times spiked for 15 minutes, but no alert fired. Some logs arrived late. Did hourly averaging hide the spike? Or were the slow requests missing when the datafeed ran? Check what the job actually read before choosing between a shorter bucket and a longer query delay.

:::note[Scope]
This article covers Elasticsearch and Kibana 9.x on self-managed deployments and Elastic Cloud Hosted (ECH). [Anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection) is generally available (GA) on the Elastic Stack. We checked the documentation against the saved results on December 25, 2026. The prebuilt jobs below use the [Kibana 9.5.5 and 9.6.0 definitions](https://github.com/Munsik/engineering-notes/blob/87edbea41ecb69450b1eea71859c01b004297e97/labs/editorial-103/provenance/README.md).

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list single-metric and multi-metric anomaly detection under Platinum and Enterprise. Self-managed Platinum is for existing customers only. Check the datafeed’s read privileges separately.
:::

### Do two documents contribute two values?

Two requests took 10 and 90 ms in the window from 00:00 UTC up to but excluding 00:15. A 500 ms request at 00:15 belongs to the next window. What happens to the [average](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-avg-aggregation) if the second request loses its latency field?

[Both runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/307b7ae28c110a10a0292dbf62b3c0e5ff2a3859/labs/editorial-103/pairs-and-values) returned the same two documents, but the mean fell from 50 to 10 ms. By default the average excludes documents missing the field. Restoring the 90 ms measurement brought the mean back to 50 ms. If you expect one latency per request, check [`value_count`](https://www.elastic.co/docs/reference/aggregations/search-aggregations-metrics-valuecount-aggregation) too. This test ran search aggregations only.

What if the value count still comes back as two? In a [separate aggregation test](https://github.com/Munsik/engineering-notes/tree/c49414adecd1342cb7a145c587493da91423ca7a/labs/editorial-103/ownership-and-expansion), we put both 10 ms and 90 ms on request a and left the latency off b. In two runs on self-managed 9.6.0 Basic, we still had two documents, two values and a mean of 50 ms. Counting values by request ID revealed two for a and zero for b. Moving 90 ms back to b restored one value per request. Before changing the bucket span, check that each measurement belongs to the right request.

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
The documentation recommends shorter spans, such as under an hour, for rare events and notes that the ideal span depends on the data. Some prebuilt jobs, such as the two-hour Windows job, use longer spans.

To see whether a longer average hides a short spike, replay the same input at several spans and compare scores. Create a fresh job for each candidate because you cannot change `bucket_span` in `analysis_config` after job creation. Measure alert latency separately in real time.
[Short spans and fields with many distinct values](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale) can increase resource use. Monitor that cost as well.

With an [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), both the bucket span and any explicit query `frequency` must be whole multiples of the histogram interval. For example, a 15-minute span works with a 5-minute interval, but a 3-minute query frequency does not.

<span id="does-a-15-minute-spike-disappear-in-an-hourly-bucket"></span>

### A 15-minute spike in a one-hour bucket

On ECH 9.6.0 each job processed 4,032 synthetic latency samples taken five minutes apart over 14 days. Values ranged from 50 to 60 ms except for the first three samples of the hour starting at 18:00 UTC on December 16, 2026. Those rose to 200, 207 and 203 ms. Each span had two fresh `high_mean` jobs with `frequency` set to five minutes. Would the same cutoff favor the same span at first scoring and at retrieval? Here are the records returned for that hour.

| Bucket span | Mean latency in the bucket where the spike began | Final records | Peak initial score | Peak score at retrieval |
| --- | ---: | ---: | ---: | ---: |
| 5 minutes | 200 ms | 12 | 90.65 | 94.89 |
| 15 minutes | 203.33 ms | 4 | 90.65 | 94.89 |
| 1 hour | 92.08 ms | 1 | 92.49 | 92.49 |

All values in the table matched across [both runs](https://github.com/Munsik/engineering-notes/blob/265b67dc8b30e78dad5bdef247fafb3ea76ecb8e/labs/repeat-96/ech-ml.json). The hourly mean was 1,105 ms divided by 12, or 92.08 ms. [Final records](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) are anomaly results with `is_interim: false`. The 12 records and the single record cover the same hour with one spike. Neither count tells you how many incidents or alerts there were.

For each job, we took two maxima over that hour. The first uses `initial_record_score` from the time each bucket was processed. The second uses `record_score` at retrieval. Even a final record’s score can [change as more data arrives](../04-reading-results/#renormalization). Higher values on this normalized 0–100 scale indicate more unusual observations for that model. The [bucket score](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) combines record results.

With a cutoff of 90 or higher, all three spans qualify at both points. At 93 or higher, none qualify on initial scores. At retrieval, the five- and 15-minute spans qualify. We chose both cutoffs after seeing the results. If the [alert rule](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) evaluated bucket scores, peak record scores cannot reproduce its decision. Even for a record rule, you need the scores it read when it ran to tell whether it met the threshold.

The baseline was stable and the spike began on a bucket boundary. Repeat the comparison with the spike straddling two buckets. Historical replay cannot measure live alert latency.

[Key takeaway](#key-takeaway)

A [separate aggregation test](https://github.com/Munsik/engineering-notes/tree/9c2371efd8a4815b28734f917ca57d20c341f087/labs/editorial-103/receipt-windows) held the interval at 15 minutes. Starting at minute zero, we recorded 10, 10, 100, 100, 100 and 10 ms at five-minute intervals. The two means were 40 and 70 ms. Shifting the boundaries by ten minutes put all three high values in the window from minute 10 up to but excluding minute 25, averaging 100 ms. Restoring the boundaries brought the highest mean back to 70 ms in both runs. We ran only an Elasticsearch aggregation here. To see how anomaly scores change, run a separate ML job.

## How much data training needs

| Function type | Training data |
| --- | --- |
| Sampled metrics such as `mean`, `min`, `max`, `median` | 8 non-empty buckets or 2 hours, whichever is longer |
| Other metrics that exclude zeros or nulls and other count-based quantities | 4 non-empty buckets or 2 hours, whichever is longer |
| `count`, `sum` (functions where empty buckets matter) | 8 buckets or 2 hours, whichever is longer |
| `rare` | Typically around 20 buckets. Population models may learn faster depending on participation per bucket |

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

The [datafeed’s `query_delay`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) sets how far behind real time to query. The default is chosen at random between 60 and 120 seconds, which improves query performance when several jobs run on the same node.

If ingest delays recur on a regular basis, functions such as `low_count` can produce false positives, because a bucket that has not received all its data looks like a drop in volume.

For real-time datafeeds, the [delayed data check](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection) compares document counts over a window ending at the latest finalized bucket. The [default window](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) is the larger of two hours and eight bucket spans. The check runs every 15 minutes or once per window, whichever is shorter. With a 30-minute span, the default check looks back four hours every 15 minutes.

If Kibana shows a delayed data annotation, record the affected interval. The check flags missing documents but doesn’t automatically incorporate them into finalized results. After increasing `query_delay`, look for fewer missed documents in newly queried intervals. Reconcile previously finalized intervals separately.

The check is unreliable if an aggregation filters data or if you set `summary_count_field_name` without aggregations. For aggregated input, set this field to `doc_count` to use the check. If you choose another field name, you must disable the check. Compare source and aggregated counts in the same units even when no warning appears.

## Checking when missing documents became searchable

Which interval gets a request that falls exactly on the boundary?

[In two runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/c3d8ba51e07101dec75a62efbb0d68c45b135a2c/labs/editorial-103/sample-boundaries), we used [range queries](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) for two consecutive 1-minute intervals. Request x occurred 1 millisecond before the boundary, y exactly on it and z 1 millisecond later. Including the start and excluding the end (`gte`, `lt`) put x in the first interval and y and z in the second. Including just the first interval’s end (`lte`) counted y twice, raising the total from 3 to 4. Check the range bounds and request IDs before attributing a discrepancy to a delay. We didn’t run a datafeed in this comparison.

1. For a job that takes one input per source document, use the same indices, filters and time field as the datafeed. Recount source documents from the start of the bucket up to but excluding its end. Compare this count with [`event_count` for the finalized bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). This field counts inputs the job processed. Anomaly records count results.
2. For example, 120 source documents and 100 processed inputs leave a gap of 20. That gap alone cannot establish the cause. Even if both counts are 100, substituting another request for one slow request can change the mean. Compare request IDs and latencies captured at query time. Without that evidence, record only what you verified about the counts. Check clock skew and filters, then see whether the missing documents became searchable after the query. [`event.ingested`](https://www.elastic.co/docs/reference/ecs/ecs-event) marks arrival at the central store. You need separate search logs to check visibility.
3. Once you confirm late arrival, hold the span and query frequency constant and test a longer `query_delay`. The 95th percentile (P95) of event-to-ingest time is one candidate. You need ingest timestamps to calculate it. A document may still take time to become searchable after ingestion. If the time from incident onset to alert exceeds the deadline, hold off on the change and investigate the ingest pipeline even if fewer events go missing. If search logs are missing, record query times and when each document first appears in a search during the next live test.

## Sparse data and aggregated input

`count` and `sum` are strongly affected by empty buckets, because they learn periods with no data as a meaningful "zero". If data naturally arrives in bursts and empty periods do not matter, use [`non_zero_count`](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions) or [`non_null_sum`](https://www.elastic.co/docs/reference/machine-learning/ml-sum-functions). Neither supports population analysis.

`count` and `mean` look in both directions, up and down. If you only care about one direction, use directional functions such as `high_count`, `low_count` or `high_mean`. For instance, `high_count` alone will miss drops in volume.

An [aggregation datafeed](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation) lets Elasticsearch distribute the summary calculations across the cluster. Check the following settings.

- Use `date_histogram` or a top-level `composite` with a `max` aggregation on the time field. A `composite` must have exactly one `date_histogram` source, sorted in ascending order. Month intervals are unsupported because months vary in length.
- Include the job’s influencers and partition fields in the aggregation. Without `composite`, make sure the `size` of your `terms` aggregation accommodates all distinct values.
- `time_zone` must be UTC.
- Match the aggregation name to its field. Set `summary_count_field_name` to the field holding the number of raw observations. The [function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions) excludes the `metric` function from use with `summary_count_field_name`. Check the `doc_count` requirement above if you use delayed data checks.
- The recommended interval is one tenth of the bucket span for metric and sum functions, and equal to the bucket span for count and rare.
- Consider `composite` when a field has more than 1,000 distinct values or you have several influencers or partition fields.
- The [datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) recommends `auto` for `chunking_config.mode` without aggregations. With aggregations use `manual` and test different `time_span` values to control the time covered by each search. With `off`, searches are not split into time chunks. Check the stored configuration for existing jobs.

A real example of reading an APM metrics index with a `composite` aggregation is in [A2 in article 09](../09-manufacturing-aiops/#a2-key-mes-transactions-mes-apm-key-tx).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If you missed a spike, first check whether the datafeed read the latency values for the slow requests.**

If you operate a job with one input per document, compare source counts with the finalized bucket’s `event_count` under matching conditions. Even if counts match, leave completeness unverified without request IDs and latencies from query time. If missing documents became searchable after the query, hold the span fixed and test a longer `query_delay` without changing the query frequency. Hold off on the change if alerts would miss their deadline.

If the input was complete but averaging hid the spike, test a shorter span. For the synthetic 15-minute spike, all three initial peaks were below 93. Only the five- and 15-minute spans exceeded 93 at retrieval. If you lack the execution time, result type, score or threshold the rule used, leave the alert decision unresolved.

</aside>

| Decision | Guide |
| --- | --- |
| Bucket span | Divide a day evenly or use whole days. Test whether a spike crossing a boundary still meets your review cutoff |
| Training history | Try more than three weeks for periodic data. Replay incidents and normal periods to check misses and false alarms |
| Data not worth analyzing | Use `filter` to include values and `must_not` to exclude them in the datafeed query |
| Late data | Test `query_delay` against observed ingest delays, search visibility and alert latency |
| Direction | `high_` or `low_` functions when only one side matters |
| Aggregation datafeeds | Check the summary count field, UTC setting and aggregation interval. Consider `composite` for more than 1,000 distinct values |

For each candidate, record the span, query delay, missing input count, peak initial and retrieved scores, actual alert time and reason for the decision. Next, check [memory per job and available node capacity](../03-memory-and-scale/).

## References

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
