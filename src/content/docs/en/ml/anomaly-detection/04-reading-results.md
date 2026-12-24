---
title: "Why Elasticsearch anomaly scores change after detection"
description: "Use bucket scores to find the time, then compare actual and typical values in the records. A larger anomaly can trigger renormalization of earlier scores."
translatedFrom: 0fb3022d572eb846db6fcceb1223203d036a3a5a
sidebar:
  label: 04. Reading the results
  order: 4
---

You take over the morning shift and see that an anomaly score has dropped overnight. Should you mark the alert as a false positive? First, check whether the result on screen is the one the rule evaluated.

:::note[Scope]
We checked the Elasticsearch and Kibana 9.x documentation on December 22, 2026. The [lab](../08-hands-on-lab/) screenshots are from Elastic Cloud Hosted (ECH) 9.5.5. The [ES|QL query](#querying-results-with-esql) ran on ECH 9.6.0.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Replaying a saved score does not exercise the job that generates it. (December 22, 2026)
:::

[Key takeaway](#key-takeaway)

## Three kinds of results

| Result | Meaning | Mainly used for |
| --- | --- | --- |
| Bucket `anomaly_score` | A summary score for one time interval (bucket) in a job, even if the job has several detectors | Find the time of an anomaly |
| `record_score` | A score from 0 to 100 for an individual anomaly. Use `detector_index` to identify the detector. | Compare `actual` (observed) with `typical` (expected) |
| `influencer_score` | How much a value such as an IP address or response code contributed to the anomaly | Pick candidates to investigate across detectors |

In Kibana Anomaly Explorer, the timeline uses bucket scores, the influencer swim lanes and Top influencers use influencer scores, and the Anomalies table uses record scores.
That is why the numbers for the same moment can differ slightly from one panel to another.

The result’s `timestamp` marks the [start of the bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). A 15-minute bucket labeled 11:45 includes events at 11:45. An event at noon belongs to the next bucket.

![Anomaly Explorer. Top influencers by clientip and response.keyword on the left, and the Overall and per-client-IP swim lanes on the right.](../../../../../assets/ml-ad/explorer-overview.jpg)

The screenshot shows a job from the [lab](../08-hands-on-lab/). In Top influencers on the left, one client IP (99) and response code 404 (98) stand out, and in the swim lanes on the right, that IP turns red in only one time slot.
Use Overall to narrow down the time window and the influencers to pick an IP address or response code to investigate.

:::tip[Choosing what to investigate]
A bucket score summarizes the whole time slot, so it cannot tell you who. To pick candidate causes, look at the influencer results for that bucket, sorted by `influencer_score`.
An IP address that appears in several jobs might belong to a shared proxy. Check request paths and error timestamps. Keep candidates that appear in just one job in scope.
[Article 09](../09-manufacturing-aiops/#check-whether-the-same-traceid-shows-up-in-several-jobs) looks for the same `trace.id` in log and APM results.
:::

## How scores are set

The model estimates the probability of the observed value in the bucket. That probability is one input to the [score calculation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain).
A score near 100 places the anomaly among the most unusual observations in this job so far. The score alone cannot tell you how much harm an incident caused.

Three factors can affect a record’s initial score.

| Factor | What it does |
| --- | --- |
| Single bucket impact | How the probability of this bucket’s value affects the score. This factor often dominates a brief spike or dip. |
| Multi-bucket impact | Combines the current bucket with the preceding 11. An unusual stretch can have a strong effect even if the current value falls within the expected range. Kibana shows a `+` in place of a dot when this effect clearly outweighs the single-bucket impact. |
| Anomaly characteristics impact | Compares duration and magnitude with historical averages. By default, longer anomalies tend to score higher than brief spikes. |

![Diagram of a time series moving within its model bounds, with a one-bucket spike and a long-lasting anomaly](../../../../../assets/ml-ad/spike-vs-sustained.png)

Two other factors can reduce a score.

- **High variance**. A large deviation may be less unusual during a period of high variability, such as a nightly batch run.
- **Incomplete bucket**. Fewer samples than expected can lower the score. Check arrival times to distinguish a delay from a drop in traffic.

Check `anomaly_score_explanation` in the [records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) or expand a row in Kibana’s Anomalies table and open Anomaly explanation.

| Field | Contents |
| --- | --- |
| `anomaly_type` | `spike` or `dip` |
| `anomaly_length` | Number of buckets the anomaly lasted |
| `single_bucket_impact`, `multi_bucket_impact`, `anomaly_characteristics_impact` | Effect of the three factors above |
| `high_variance_penalty`, `incomplete_bucket_penalty` | Whether a score-lowering factor was applied |
| `typical_value`, `lower_confidence_bound`, `upper_confidence_bound` | Typical value and 95% confidence interval |

![The Anomalies table with the row for response code 404 expanded. Actual 101, typical 1.17, record score 98.8, and the Anomaly explanation on the right shows Single bucket impact and High variance interval: Yes.](../../../../../assets/ml-ad/anomaly-explanation.jpg)

The screenshot shows 101 responses with status 404 against a typical value of 1.17. `High variance interval` reads `Yes`. The flag alone cannot tell you how many points the penalty cost.

## Renormalization

[Renormalization](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain) adjusts earlier scores as new data arrives. A larger anomaly can lower earlier scores. `renormalization_window_days` controls how far back the adjustment can reach.
In a [record](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records), `initial_record_score` is the first score and `record_score` is the score at query time. For buckets, compare `initial_anomaly_score` with `anomaly_score`.

Check whether the [rule](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) evaluated a bucket, record or influencer. Match the job ID and bucket start. For a record, check the detector index and, if the job splits results by entity, the entity value.where applicable. If the rule included interim results, an anomaly can disappear once the bucket closes.

The bucket start can differ from the time the rule ran. Compare the score the rule evaluated with the threshold in effect at the time. If either is missing, record the threshold check as unknown. Neither the initial nor the current score can fill in for a missing evaluation score.

Even if the score met the threshold, check the filter that was in effect. Suppose a job partitions records by response code and the rule filters for `partition_field_value: "404"`. A 500 response falls outside that filter even if it scores higher. Kibana Classic Alerting supports these KQL filters for record and influencer rules.

In a [separate synthetic example](https://github.com/Munsik/engineering-notes/tree/d0e4e16af9b91b70e506a4bf4f7f6635423d29db/labs/editorial-103/membership-and-score), every case started at 91 and ended at 85. We chose 90 for comparison. An evaluation score of 90 met that cutoff, while 89 fell short. A missing evaluation score left the decision unknown. Two ES|QL queries against the same inputs on separate Elasticsearch 9.6.0 nodes gave the same results. We queried stored values without running an alert rule.

**Recounting the same 12 records**

The counts come from [two archived ECH 9.6.0 runs](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96/ech-ml.json) with 4,032 synthetic latency values including a [15-minute spike](../02-bucket-span-and-data/). The [job](https://github.com/Munsik/engineering-notes/blob/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/repeat-96/console.py) used `high_mean` on `latency_ms` in five-minute buckets. The comparison uses finalized results in chronological order for December 16, 2026, from 18:00 UTC up to but excluding 19:00.
At 18:00, 18:05 and 18:10 the observed values were 200, 207 and 203 ms. In both runs all three scores started at 90.65 and ended at 94.89, 94.89 and 85.03. Two went up. Scores are shown to two decimal places.

The default threshold for an anomaly detection rule is 75. We also counted records at or above 90 for comparison. In each run, 3 of 12 records scored at least 75 initially and the same number did at job close. At 90, the count fell from 3 of 12 to 2 of 12. We compared unrounded scores.

At a cutoff of 92, the count went up instead. In both runs, none of the 12 records initially scored 92 or higher. At job close, two did, at 18:00 and 18:05 UTC. These three comparisons count matching records. They can’t tell you how many alerts fired.

The 18:10 UTC record dropped below 90. The observed latency was 203 ms against a typical value of about 56.29 ms. What goes in the handoff for that interval?

- **Defer reclassification.** The score the rule evaluated and the threshold in effect are unknown. Look for the rule execution record. Check request logs and incident reports for the same interval to establish the cause of the delay and its impact on users.
- **Notification receipt unknown.** Compare the outbound notification log with records from the receiving system. If you lack evidence of receipt, leave the case out of the delivery failure count.

[Key takeaway](#key-takeaway)

If the same cause recurs and you can rule out an impact, [review possible exceptions](../05-noise-and-exceptions/).

## Severity bands

[Kibana’s severity bands](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) include the lower bound, so exactly 50 is major. The table applies to 9.5.5 and 9.6.0. On Stack 9.0, scores from 0 up to but excluding 25 are all warning.

The [anomaly detection rule](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) defaults to a threshold of 75. Adapt the example actions to the actual impact and the cost of a miss.

| Score | Label | How to use it in operations |
| --- | --- | --- |
| 75 through 100 | critical | Check user impact and paging criteria immediately |
| 50 to under 75 | major | Ask the owner to review |
| 25 to under 50 | minor | Look for a recurring pattern |
| 3 to under 25 | warning | Check related metrics for changes |
| 0 to under 3 | low | Check the source data if someone reported an incident at the same time |

Low-scoring anomalies still matter when they appear in several jobs at the same time. Do not look only at the high scores of a single job. Also check for simultaneous anomalies with [overall buckets](../06-operations/#viewing-split-jobs-together).

## Reading a job with several detectors

The overall swim lane shows the job's bucket score, and the influencer swim lanes show influencer scores. They come from different results, so color and numbers can differ for the same time slot. Adding up the influencer swim lanes does not give the overall value.

Compare the maximum and the sum in Top influencers. Inspect individual intervals to distinguish a single large spike from a recurring contributor.

For jobs with multiple detectors, the [Anomalies table](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started) shows the most severe anomaly for each detector and entity by default. Set `Interval` to `Show all` to inspect lower-scoring anomalies for the same entity.

![The Anomalies table for a job with three detectors. The Detector column shows each detector_description, so it is clear which detector caught each anomaly.](../../../../../assets/ml-ad/explorer-anomalies.jpg)

The Detector column in this screenshot shows the `detector_description` for each of the three detectors. The Korean labels refer to URL variety per client IP, requests per response code and a drop in total requests.

Match the record’s `detector_index` to the detectors in the job configuration. The index alone cannot identify a detector across jobs.

## Where to look in Kibana

| Screen | What you see there |
| --- | --- |
| Machine Learning → Anomaly Detection → Anomaly Explorer | The overall picture across jobs: timeline swim lane, influencer swim lanes, Top influencers, the Anomalies table, and an Alerts panel if there is an alert rule |
| Machine Learning → Anomaly Detection → Single Metric Viewer | Actual values and model bounds (95% confidence interval) for one time series. The shading appears only for jobs with model plot on. |
| Expand a row in the Anomalies table → Anomaly explanation | Anomaly type, contributing factors, and factors that lowered the score |
| Anomalies table → Actions → Raw data | Opens the source documents for that period in Discover. |

![Single Metric Viewer. The gray shading is the model bounds, and the teal section on the right is a forecast.](../../../../../assets/ml-ad/smv-forecast.jpg)

## Querying results with ES|QL

The [`.ml-anomalies` reserved view](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results) exposes bucket, record and influencer results. It is generally available on Serverless and on Stack 9.6 and later. On Stack 9.5, use the [records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records). Cross-cluster search cannot query the reserved view directly.

If you get `Unknown index [.ml-anomalies]`, check that an anomaly detection job exists in the cluster or project and that you have `read` on `.ml-anomalies*`. Keep the result unknown if the query fails.

```sql
FROM .ml-anomalies
| WHERE job_id == "response_code_rates"
| WHERE is_interim == false
| STATS max_score = MAX(score)
    WHERE result_type == "record"
    BY timestamp = BUCKET(timestamp, 600s)
| WHERE max_score > 0
| SORT max_score DESC NULLS LAST
```

In the [lab](../08-hands-on-lab/), this query groups current scores for finalized records into ten-minute intervals and keeps only positive maxima. A lower score in the same interval disappears from the summary. The first row cannot reconstruct an individual alert. The screenshot documents a single query.

![Running the `.ml-anomalies` view query in Dev Tools Console. The query is on the left and the result on the right, and the top row has a max_score of 98.8.](../../../../../assets/ml-ad/esql-ml-anomalies-view.jpg)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Don’t mark the alert as a false positive just because its score fell.** If either the score the rule evaluated or the threshold in effect is missing, record the threshold check as unknown.

The synthetic record for 18:10 UTC scored 90.65 initially and 85.03 at job close. Both met the default threshold of 75. Only the initial score met the example cutoff of 90. The score at evaluation time is unknown.

First, find the rule execution record. Match the job ID, bucket start and result type. For a record, check the detector index and, if the job splits results by entity, the entity value. Check the filters and interim result setting in effect then. Compare the score the rule evaluated with its threshold. Include the actual value (203 ms) and typical value (about 56.29 ms) in the handoff.

Once you know which results the rule covered and whether the score met the threshold, check request logs and incident reports for that interval. Revisit the classification when you know the cause and impact on users. Check receipt separately by comparing outbound and receiver logs. Without receiver evidence, as in this case, leave receipt unknown and exclude the case from the count of missed notifications.

</aside>

Compare unrounded scores with the threshold. Round only for display. In [two isolated ES|QL runs](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff) on Elasticsearch 9.6.0, just one of two synthetic scores (89.996 and 90) met a cutoff of 90. Both qualified after rounding to two decimals. We set aside one interim result and one missing score. We tested only the reporting query.

If the count stays the same, do the same records qualify? Of [five separate synthetic records](https://github.com/Munsik/engineering-notes/tree/7b2adcb9a6f998980b738313f8a55545158ee3b6/labs/editorial-103/means-and-scores), we set aside one without a current score and one interim result. The remaining scores changed from 90 to 89 for `a` and from 88 to 90 for `b`, while `c` stayed at 92. In both searches on Elasticsearch 9.6.0 Basic, two records scored at least 90, but the pair changed from `a` and `c` to `b` and `c`. We queried stored values without running a model or an alerting rule.

| Decision | Guide |
| --- | --- |
| When and who | "When" from the bucket score, "who" from that bucket's influencers ordered by `influencer_score` |
| Possible causes | Check for shared proxies and compare request paths and error timestamps |
| Scores | A relative position within the job. High variance and incomplete buckets can reduce the score |
| Reviewing a past decision | Keep the initial score, evaluation-time score and threshold, and current score separate. Defer judgment if the historical evidence is missing |
| Low scores | When several jobs show them at the same time, look at overall buckets |
| Multiple detectors | Tell them apart by `detector_description` and `detector_index` |

## References

- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
- [Anomaly score explanation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)
- [Get anomaly records (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
