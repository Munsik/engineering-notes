---
title: "Why Elasticsearch anomaly scores change after detection"
description: "Use bucket scores to find the time, then compare actual and typical values in the records. A larger anomaly can trigger renormalization of earlier scores."
translatedFrom: 5dc44b229c328df4de915498c93b91fc1462c67c
sidebar:
  label: 04. Reading the results
  order: 4
---

The anomaly score you saw on call last night is lower this morning. Should you mark yesterday’s alert as a false positive? Decide what evidence you would need to reconstruct the decision.

:::note[Scope]
Scope covers Elasticsearch and Kibana 9.x as documented on December 21, 2026. The [lab](../08-hands-on-lab/) screenshots are from Elastic Cloud Hosted (ECH) 9.5.5. The [ES|QL query](#querying-results-with-esql) ran on ECH 9.6.0.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Replaying a saved score does not exercise the job that generates it. (December 21, 2026)
:::

[Key takeaway](#key-takeaway)

## Three kinds of results

| Result | Meaning | Mainly used for |
| --- | --- | --- |
| Bucket `anomaly_score` | A statistical, normalized summary of how unusual the records in that bucket are. With several detectors, all of them are combined into one value. | Overall summary and alerting. It tells you "the system was unusual at 16:05". |
| `record_score` | How unusual one detector and one entity are, on a scale of 0 to 100. Stored with `detector_index`, `actual` and `typical`. | Seeing which detector caught what, and by how much it deviated |
| `influencer_score` | How much an entity contributed to the anomaly. Not tied to a particular detector. | Choose which entity to investigate across detectors. Check request logs to establish what caused the incident. |

In Kibana Anomaly Explorer, the timeline uses bucket scores, the influencer swim lanes and Top influencers use influencer scores, and the Anomalies table uses record scores.
That is why the numbers for the same moment can differ slightly from one panel to another.

The result’s `timestamp` marks the [start of the bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). A 15-minute bucket labeled 11:45 includes events at 11:45. An event at noon belongs to the next bucket.

![Anomaly Explorer. Top influencers by clientip and response.keyword on the left, and the Overall and per-client-IP swim lanes on the right.](../../../../../assets/ml-ad/explorer-overview.jpg)

The screenshot shows a job from the [lab](../08-hands-on-lab/). In Top influencers on the left, one client IP (99) and response code 404 (98) stand out, and in the swim lanes on the right, that IP turns red in only one time slot.
The Overall lane tells you when, and the influencers tell you who.

:::tip[Choosing what to investigate]
A bucket score summarizes the whole time slot, so it cannot tell you who. To pick candidate causes, look at the influencer results for that bucket, sorted by `influencer_score`.
An IP address that appears in several jobs might belong to a shared proxy. Check request paths and error timestamps. Keep candidates that appear in just one job in scope.
[Article 09](../09-manufacturing-aiops/#check-whether-the-same-traceid-shows-up-in-several-jobs) looks for the same `trace.id` in log and APM results.
:::

## How scores are set

The model first calculates the probability of the observed value, and the lower the probability, the higher the score.
A score is not absolute. It is a relative position among the anomalies the job has seen so far, and a score near 100 means the largest anomaly seen so far.

Three factors shape the initial score.

| Factor | What it does |
| --- | --- |
| Single bucket impact | How the probability of this bucket’s value affects the score. This factor often dominates a brief spike or dip. |
| multi-bucket impact | Looks at the current bucket together with the previous 11, 12 buckets in all. The score can be high even when the current value is within the normal range, if the preceding stretch was unusual. Kibana shows these with a `+` instead of a dot. |
| anomaly characteristics impact | Compares the length and size of the anomaly with past averages. By default, long-lasting anomalies score higher than short spikes, because short anomalies are often data errors. |

![Diagram of a time series moving within its model bounds, with a one-bucket spike and a long-lasting anomaly](../../../../../assets/ml-ad/spike-vs-sustained.png)

Two factors lower the score:

- **High variance**: in periods that are naturally volatile (such as a batch job that runs every midnight), the model bounds are wide and the score is lower.
- **Incomplete bucket**. Fewer samples than expected can lower the score. Check arrival times to distinguish a delay from a drop in traffic.

These factors are shown in the `anomaly_score_explanation` field of record results, and in Anomaly explanation when you expand a row in the Kibana Anomalies table.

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

Match the job ID, result type, bucket start, detector index and entity where applicable. If the [rule](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) included interim results, an anomaly can disappear once the bucket closes. The first score alone cannot reconstruct what the rule saw. Keep the threshold and score at evaluation time.

**Recounting the same 12 records**

The counts come from [two archived ECH 9.6.0 runs](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json) with 4,032 synthetic latency values including a [15-minute spike](../02-bucket-span-and-data/). The [job](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/console.py) used `high_mean` on `latency_ms` in five-minute buckets. The comparison uses finalized results in chronological order for December 16, 2026, from 18:00 UTC up to but excluding 19:00.
At 18:00, 18:05 and 18:10 the observed values were 200, 207 and 203 ms. In both runs all three scores started at 90.65 and ended at 94.89, 94.89 and 85.03. Two went up. Scores are shown to two decimal places.

Using unrounded scores, 3 of 12 records initially scored at least 90 and 2 of 12 still did at the end. At a cutoff of 75 the count stayed at 3 of 12. Counts differed by zero between runs. The records do not show how many notifications were sent or delivered. [Key takeaway](#key-takeaway)

Log the initial, alert-time and current scores alongside the actual and typical values. Defer the false-positive decision if the evidence is missing. If the same cause recurs and you can rule out an impact, [review possible exceptions](../05-noise-and-exceptions/).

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

The Detector column shows the `detector_description` written for each detector. The descriptions in the screenshot are in Korean: URL variety per client IP, requests per response code, and overall request drop. Without a description, only the function and field names appear there, which gets hard to read as the number of detectors grows.

In the API, tell detectors apart by `detector_index` in the record results. `detector_index` is numbered from 0 in the order the detectors appear in `analysis_config`.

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

**Review the original evidence before questioning yesterday’s response to a score that fell today.**

A larger anomaly can change earlier scores. Save the score at investigation time and compare it with the actual and typical values for that bucket during review.

</aside>

Compare the original score with the threshold before rounding. In [two isolated ES|QL runs](https://github.com/Munsik/engineering-notes/tree/aac508b961f4e1673109a7521703c801519f170a/labs/editorial-103/handoff) on Elasticsearch 9.6.0, just one of two synthetic scores (89.996 and 90) met a cutoff of 90. Both qualified after rounding to two decimals. We set aside one interim result and one missing score. We tested only the reporting query.

| Decision | Guide |
| --- | --- |
| When and who | "When" from the bucket score, "who" from that bucket's influencers ordered by `influencer_score` |
| Possible causes | Check for shared proxies and compare request paths and error timestamps |
| Scores | A relative position within the job. High-variance periods and incomplete buckets score lower |
| Reviewing a past decision | Keep the initial score, evaluation-time score and threshold, and current score separate. Defer judgment if the historical evidence is missing |
| Low scores | When several jobs show them at the same time, look at overall buckets |
| Multiple detectors | Tell them apart by `detector_description` and `detector_index` |

## References

- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
- [Anomaly score explanation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)
- [Get anomaly records (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
