---
title: "Choosing a bucket span and datafeed delay for Elasticsearch ML"
description: "Compare anomaly duration with the number of events per bucket. Measure arrival delays before setting the datafeed query delay."
translatedFrom: f2bc2f118e6424d46fcb7e84dc95345973c52f3e
sidebar:
  label: 02. Bucket span and data
  order: 2
---

Errors spike for a few minutes. Some logs arrive late. Would shorter analysis intervals, or buckets, surface the incident? Test bucket span separately from how long the datafeed waits for late events.

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. Bucket spans of the prebuilt jobs come from the configuration on the main branch of elastic/kibana on GitHub.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Check the datafeed’s read privileges separately from the subscription for running detection. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Bucket span

Time to a final result depends on where the event falls in its bucket, datafeed delay and rule scheduling. Including interim results can produce alerts before the bucket is final.
The API default is `5m`, and values between 5 minutes and 1 hour are typical. Most periodic patterns follow a daily cycle, so the official documentation says values that divide an hour or a day cleanly work best ([Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)).
Choose it by weighing the resolution you want, how often data arrives, how long anomalies usually last, and how quickly you need the alert.

Elastic's prebuilt jobs use quite different bucket spans depending on what they watch.

| Purpose | Bucket span | Prebuilt job |
| --- | --- | --- |
| Spike in authentication attempts per host | 5m | `suspicious_login_activity_ea` |
| CPU iowait, collection outages | 10m | `high_mean_cpu_iowait_ecs`, `metricbeat_outages_ecs` |
| Web response codes, APM metrics, log volume | 15m | `status_code_rate_ecs`, `apm_tx_metrics`, `log-entry-rate` |
| Rare processes per host | 45m | `v3_rare_process_by_host_linux_ea` |
| IPs scanning URLs (population) | 1h | `source_ip_url_count_ecs`, `url_scanning` |

Rare functions look at whether a value appeared at least once in a bucket. With long buckets, most values show up at least once, so they look less rare.
That is why the documentation recommends keeping rare under one hour, usually in minutes.

On the other hand, a long bucket span can dilute short spikes. If you need to catch anomalies that last a few minutes, shorten the bucket span first.
Shorter spans and higher cardinality both use more resources, though.

With an aggregation datafeed, the bucket span must be evenly divisible by the date histogram interval.

<span id="does-a-15-minute-spike-disappear-in-an-hourly-bucket"></span>

### A 15-minute spike in a one-hour bucket

On ECH 9.6.0, latency was 50–60 ms every five minutes for 14 days except for the first three samples of one hour at 200, 207 and 203 ms. I created fresh `high_mean` jobs twice per condition.

| Span | First bucket mean | Final records in the hour | Peak record_score |
| --- | ---: | ---: | ---: |
| 5 minutes | 200 ms | 12 | 94.89 |
| 15 minutes | 203.33 ms | 4 | 94.89 |
| 1 hour | 92.08 ms | 1 | 92.49 |

All three metrics agreed across runs. The hourly mean divides the sum of 12 samples by 12. The mean fell sharply, yet **the score stayed above 90**. The baseline was stable and the spike aligned with a bucket boundary. If short incidents disappear, vary duration, start offset and baseline variability. Historical replay cannot measure live alert latency. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

## How much data training needs

| Function type | Minimum data |
| --- | --- |
| Sampled metrics such as `mean`, `min`, `max`, `median` | 8 non-empty buckets or 2 hours, whichever is longer |
| Other non-zero, non-null and count-based values | 4 non-empty buckets or 2 hours, whichever is longer |
| `count`, `sum` (functions where empty buckets matter) | 8 buckets or 2 hours |
| `rare` | Usually about 20 buckets. Can be faster with population analysis |

These are only the minimums before results start to appear.
The rule of thumb in the documentation is at least three weeks for data with periodicity and a few hundred buckets for data without it. Learning a weekly pattern takes at least three weeks.
If you plan to use forecasts, you also need at least as much history as the period you want to forecast.

Results from early training are hard to trust. Turn alerts on only after the training period has passed and you have [validated with historical data](../06-operations/#validate-before-turning-on-alerts).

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

Documents indexed after the datafeed has already moved past their time range are not analyzed.

Increasing `query_delay` makes the datafeed wait for late documents before reading. The default is a random value between 60 and 120 seconds, deliberately spread out so that jobs on the same node do not all query at once.

If ingest delays recur on a regular basis, functions such as `low_count` can produce false positives, because a bucket that has not received all its data looks like a drop in volume.

By default, the delayed data check rescans the longer of 2 hours or 8 times the bucket span. If documents were missed, it adds an annotation and logs the message `Datafeed missed XXXX documents due to ingest latency`.
Measure the gap between event time and ingestion time first. If documents arrive late, increase `query_delay` in a test and compare both missed data and detection latency. Check clock skew and delays isolated to one pipeline before settling on a longer wait.

:::tip
I find it works well to set `query_delay` to a high percentile of the actual ingest delay (P95, for example) plus a small margin. You can see the delay distribution from the difference between the document's time field and `event.ingested`.
:::

## Sparse data and aggregated input

`count` and `sum` are strongly affected by empty buckets, because they learn periods with no data as a meaningful "zero". If data naturally arrives in bursts and empty periods do not matter, use `non_zero_count` or `non_null_sum`. Neither supports population analysis.

The default functions look in both directions, up and down. If you only care about one direction, use directional functions such as `high_count`, `low_count` or `high_mean`. Results in the other direction will not appear at all.

An aggregation datafeed lets the data nodes summarize data before passing it on, which reduces the load on ML nodes. It comes with conditions:

- There must be a `date_histogram` or `composite` aggregation, with a `max` aggregation on the time field inside it.
- `time_zone` must be UTC.
- Aggregation names must match field names, and the job must set `summary_count_field_name`.
- The recommended interval is one tenth of the bucket span for metric and sum functions, and equal to the bucket span for count and rare.
- Use a `composite` aggregation when field cardinality is over 1,000.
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
| Training period | Three weeks or more for periodic data. No alerts before that |
| Data not worth analyzing | Exclude it in the datafeed query with `term` filters |
| Late data | Set `query_delay` to a high percentile of the real ingest delay plus some margin |
| Direction | `high_` or `low_` functions when only one side matters |
| Aggregation datafeeds | Set `summary_count_field_name`, use UTC and the recommended interval. Use `composite` above 1,000 cardinality |

## References

- [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)
- [Handling delayed data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-delayed-data-detection)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Function reference](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-functions)
- [Rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)
- [Troubleshooting and FAQ](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-troubleshooting)
