---
title: "Why Elasticsearch anomaly scores change after detection"
description: "Use bucket scores to find the time, then compare actual and typical values in the records. A larger anomaly can trigger renormalization of earlier scores."
translatedFrom: 6a308f7f67c7dd4c18da1da7c317f051a94b12c2
sidebar:
  label: 04. Reading the results
  order: 4
---

The same interval shows one anomaly score when the page arrives and another the next morning. Did the underlying values change, or did a larger anomaly change the relative score?

:::note[Scope]
Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. Screenshots come from running the [lab](../08-hands-on-lab/) on Elastic Cloud Hosted 9.5.5. Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). The query in [Querying results with ES|QL](#querying-results-with-esql) was run on Elastic Cloud Hosted 9.6.0 on December 14, 2026.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Replaying a saved score does not exercise the job that generates it. (December 19, 2026)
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

A result's timestamp is the start of its bucket. The result for the 15-minute bucket from 11:45 to 12:00 is stamped 11:45.

![Anomaly Explorer. Top influencers by clientip and response.keyword on the left, and the Overall and per-client-IP swim lanes on the right.](../../../../../assets/ml-ad/explorer-overview.jpg)

The screenshot shows a job from the [lab](../08-hands-on-lab/). In Top influencers on the left, one client IP (99) and response code 404 (98) stand out, and in the swim lanes on the right, that IP turns red in only one time slot.
The Overall lane tells you when, and the influencers tell you who.

:::tip[Picking the entity behind an anomaly]
A bucket score summarizes the whole time slot, so it cannot tell you who. To pick candidate causes, look at the influencer results for that bucket, sorted by `influencer_score`.
An entity that scores high in several jobs at the same time is likely the root cause. An entity that shows up in only one job is often on the receiving end.
[Article 09](../09-manufacturing-aiops/#check-whether-the-same-traceid-shows-up-in-several-jobs) checks this by looking for the same `trace.id` in both log jobs and APM jobs.
:::

## How scores are set

The model first calculates the probability of the observed value, and the lower the probability, the higher the score.
A score is not absolute. It is a relative position among the anomalies the job has seen so far, and a score near 100 means the largest anomaly seen so far.

Three factors shape the initial score.

| Factor | What it does |
| --- | --- |
| single bucket impact | The probability of the value in that bucket. Scores for short spikes and dips come mostly from this. |
| multi-bucket impact | Looks at the current bucket together with the previous 11, 12 buckets in all. The score can be high even when the current value is within the normal range, if the preceding stretch was unusual. Kibana shows these with a `+` instead of a dot. |
| anomaly characteristics impact | Compares the length and size of the anomaly with past averages. By default, long-lasting anomalies score higher than short spikes, because short anomalies are often data errors. |

![Diagram of a time series moving within its model bounds, with a one-bucket spike and a long-lasting anomaly](../../../../../assets/ml-ad/spike-vs-sustained.png)

Two factors lower the score:

- **High variance**: in periods that are naturally volatile (such as a batch job that runs every midnight), the model bounds are wide and the score is lower.
- **Incomplete bucket**: a bucket that received less data than usual is less reliable, so its score is lowered. Ingest delay is often the cause.

These factors are shown in the `anomaly_score_explanation` field of record results, and in Anomaly explanation when you expand a row in the Kibana Anomalies table.

| Field | Contents |
| --- | --- |
| `anomaly_type` | `spike` or `dip` |
| `anomaly_length` | Number of buckets the anomaly lasted |
| `single_bucket_impact`, `multi_bucket_impact`, `anomaly_characteristics_impact` | Effect of the three factors above |
| `high_variance_penalty`, `incomplete_bucket_penalty` | Whether a score-lowering factor was applied |
| `typical_value`, `lower_confidence_bound`, `upper_confidence_bound` | Typical value and 95% confidence interval |

![The Anomalies table with the row for response code 404 expanded. Actual 101, typical 1.17, record score 98.8, and the Anomaly explanation on the right shows Single bucket impact and High variance interval: Yes.](../../../../../assets/ml-ad/anomaly-explanation.jpg)

In this example, 404s, which usually ran at just over one per hour, jumped to 101, so single bucket impact hit its maximum. High variance interval was also Yes, so the score was lowered slightly.

## Renormalization

When a larger anomaly appears, earlier scores go down. This is called renormalization.
That is why there is an initial score (`initial_record_score`, `initial_anomaly_score`) and a current score (`record_score`, `anomaly_score`).

If you build alerts or reports by querying the results index directly, use the initial score. Otherwise, records can drop out later when their scores go down.

The Kibana Anomaly detection rule has no option for this. You pick a result type (bucket, record or influencer) and a severity, and when the rule runs it compares the current score (`anomaly_score`, `record_score` or `influencer_score`). The rule only looks at recent results within its lookback interval, so I expect the two scores to be close at that point. The initial score is used when you preview the rule over a past time range. Past results may already have been renormalized, so the preview recalculates whether an alert would have fired at the time using the original score (based on the Kibana source, [`alerting_service.ts`](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/ml/server/lib/alerts/alerting_service.ts)).

Questions like "a score that was 90 yesterday is 55 today" are almost always about renormalization. Before suspecting the configuration, look at the two scores side by side.
How far back scores are recalculated is set by `renormalization_window_days`.

**Initial and later scores on the same records.** I analyzed the [15-minute spike](../02-bucket-span-and-data/) in five-minute buckets on ECH 9.6.0. In both runs the first three records started at 90.65. At job completion their scores in time order were 94.89, 94.89 and 85.03. A cutoff of 90 would count three initially and two later. The experiment did not send alerts.

[`record_score`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records) normalizes anomalousness to 0–100. Higher means more unusual for this model. Before classifying a past alert as a false positive, compare the initial, alert-time and current scores for the same timestamp and detector. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-ml.json)

## Severity bands

Kibana groups anomalies by score as shown below. The band boundaries are defined in the Kibana source code ([`anomaly_threshold.ts`](https://github.com/elastic/kibana/blob/main/x-pack/platform/packages/shared/ml/anomaly_utils/anomaly_threshold.ts)), and the Anomaly score legend in Anomaly Explorer (0-3, 3-25, 25-50, 50-75, 75-100) uses the same values.

The right-hand column is how I use them.

| Score | Label | How to use it in operations |
| --- | --- | --- |
| 75 and above | critical | Alert right away. The alert rule's default threshold is 75. |
| 50 to 75 | major | Weekly review or a low-priority alert |
| 25 to 50 | minor | Watching trends or collecting tuning candidates |
| 3 to 25 | warning | Normal noise level |
| Below 3 | low | Nothing to look at |

Low-scoring anomalies still matter when they appear in several jobs at the same time. Do not look only at the high scores of a single job. Also check for simultaneous anomalies with [overall buckets](../06-operations/#viewing-split-jobs-together).

## Reading a job with several detectors

The overall swim lane shows the job's bucket score, and the influencer swim lanes show influencer scores. They come from different results, so color and numbers can differ for the same time slot. Adding up the influencer swim lanes does not give the overall value.

The Top influencers list collects each influencer's highest score per bucket across all detectors and also shows the sum. Entities that appear in several symptoms at once rise to the top.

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

The `.ml-anomalies` reserved view lets you query bucket, record and influencer results with ES|QL. It is GA on Elastic Cloud Serverless, and GA on Elastic Stack (self-managed and Elastic Cloud Hosted) from 9.6. On 9.5 and earlier, use the results APIs or search the `.ml-anomalies-*` indices. The view cannot be queried through cross-cluster search.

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

Run as is against the `response_code_rates` job from the [lab](../08-hands-on-lab/) on Elastic Cloud Hosted 9.6.0, it returns the highest record score in each 10-minute bucket, largest first. A warning that the default limit of 1000 was added also appears, because the query has no `LIMIT`. Results written before the upgrade to 9.6 were returned by this view as well.

![Running the `.ml-anomalies` view query in Dev Tools Console. The query is on the left and the result on the right, and the top row has a max_score of 98.8.](../../../../../assets/ml-ad/esql-ml-anomalies-view.jpg)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Review the original evidence before questioning yesterday’s response to a score that fell today.**

A larger anomaly can change earlier scores. Save the score at investigation time and compare it with the actual and typical values for that bucket during review.

</aside>

| Decision | Guide |
| --- | --- |
| When and who | "When" from the bucket score, "who" from that bucket's influencers ordered by `influencer_score` |
| Root cause candidates | Entities that score high in several jobs at once |
| Scores | A relative position within the job. High-variance periods and incomplete buckets score lower |
| Alerts and reports built on direct queries | Use `initial_record_score` and `initial_anomaly_score`. Current scores can drop through renormalization. The Kibana Anomaly detection rule compares the current score for the chosen result type |
| Low scores | When several jobs show them at the same time, look at overall buckets |
| Multiple detectors | Tell them apart by `detector_description` and `detector_index` |

## References

- [View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results)
- [Anomaly score explanation](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-explain)
- [Get anomaly records (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)
- [Tutorial: Getting started with anomaly detection](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-getting-started)
