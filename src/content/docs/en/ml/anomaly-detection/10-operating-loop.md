---
title: "Tracking false positives and tuning Elasticsearch anomaly alerts"
description: "Decide whether to keep a nightly batch exception. Match analyst verdicts to incidents, count unresolved alerts at the deadline and test a daytime outage on the same host."
translatedFrom: c4398e52bc69c3bac7e410a6fefba02cb560c6b9
sidebar:
  label: 10. Operating loop
  order: 10
---

The same host triggers a latency alert during the 2 a.m. batch every night. The on-call engineer wants to add the host to an exception list. Can you silence the batch alerts and still get paged for a daytime outage on that host? Check the host and window in the [manufacturing approval record](../09-manufacturing-aiops/) and mark gaps caused by [stalled jobs](../06-operations/).

:::note[Correction · December 19, 2026]
The completion rate assumes at most one matching verdict per alert. I added a check for duplicate matches.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.x. Documentation and API references checked on December 25, 2026.
- I measured on Elastic Cloud Hosted 9.5.5. The data generator and requests are in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop). The 9.5.5 results file holds summary values only, with no raw responses or repeat runs.
- The Stack Management **Alerts** page in Kibana 9.5.5 displayed **Technical preview**. The [documentation](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts) flags list filtering as a technical preview. The table below describes what worked in the lab.
- Use an isolated lab. The generator deletes the existing `lab-loop-metrics` index, and cleanup can stop other jobs with the same prefix.
- Creating anomaly detection jobs through Agent Builder is experimental in Stack 9.6. I tested it on Elastic Cloud Hosted 9.6.0 on December 14, 2026, and no test jobs remained when I checked again on December 20. I can no longer verify the original processing counts.
- Two follow-up runs on one local Elasticsearch 9.6.0 node checked the true-positive share with unresolved alerts.
- On December 27, 2026, I [reran the lab](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local) with the same generator and requests in two independent local 9.6.0 environments. The version and the time of day differ from the 9.5.5 run, so the scores differ.

Anomaly detection rules require Platinum or Enterprise on [self-managed deployments](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud). Only existing customers can renew or expand a self-managed Platinum subscription. The [custom workflow](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting) in this lab requires Enterprise on both. Even if the verdict query succeeds, check permissions to run ML jobs and alerting rules separately.
:::

[Key takeaway](#key-takeaway)

## Operating loop

Keep one change record with the owner, approved hosts and times, old and new settings, completed verdict count and missed incidents. Count each alert UUID once even if it generated several notifications.

```mermaid
flowchart LR
  A["Detection<br/>jobs, alert rules"] --> B["Triage<br/>priority and owner"]
  B --> C["Record the verdict<br/>real issue, false positive, planned work"]
  C --> D["Feed back<br/>custom rule, filter list,<br/>calendar, job redesign"]
  D --> A
  C --> E["Measure<br/>ES|QL aggregations"]
  E --> F["Quarterly review<br/>signs a redesign is needed"]
  F --> D
```

| Step | What happens | Covered in |
| --- | --- | --- |
| Detection | Jobs and anomaly detection rules turn anomalies into alerts | [01](../01-job-design/) to [06](../06-operations/) |
| Triage | Assign a priority, an owner and a response time | This article |
| Record the verdict | Record whether it was a real issue, a false positive or planned work | This article |
| Feed back | Turn the verdict into job settings | This article, [05](../05-noise-and-exceptions/) |
| Measure | Track alert counts, the share of confirmed issues and the time to a verdict | This article |
| Quarterly review | Check that the data and the jobs still fit | This article |

## Triage table

When an alert fires, you first need to know who looks at it and by when. If you start with "look at anything above score 75", a short spike on an unimportant box and a long anomaly on a critical one end up in the same pile with the same weight.
Consider the score, the importance of the entity and the number of consecutive anomalous buckets. If several priorities apply, use the most urgent one.

| Priority | Condition (example values) | Response time target | Owner |
| --- | --- | --- | --- |
| 1 | Record score 90 or higher on a high-criticality entity, or anomalies in two or more jobs in the same time range | Look within 30 minutes | On call |
| 2 | Record score 75 or higher, lasting more than 2 buckets | Look within 4 business hours | Owning team |
| 3 | Any remaining alert after verifying criticality | Check by the next business day and decide at the weekly review | Owning team |

The numbers in the table are a starting point. Tune them to the alert volume the team can handle, which you settled in [06, counting the alerts](../06-operations/#4-count-the-alerts).

Keep entity criticality outside the job configuration. The list of machines changes, and you cannot edit the jobs every time it does. If you keep it in a lookup index, ES|QL `LOOKUP JOIN` can attach it to the results.

```json
PUT lab-asset-criticality
{
  "settings": { "index.mode": "lookup" },
  "mappings": {
    "properties": {
      "host.name": { "type": "keyword" },
      "criticality": { "type": "keyword" },
      "owner_team": { "type": "keyword" }
    }
  }
}

POST lab-asset-criticality/_bulk?refresh=true
{ "index": {} }
{ "host.name": "h12", "criticality": "high", "owner_team": "payments" }
{ "index": {} }
{ "host.name": "h07", "criticality": "low", "owner_team": "batch" }
```

For one job, find the peak score per host across buckets with a record score of at least 50 in the last 24 hours. [`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) estimates the number of distinct bucket timestamps. Check other jobs separately for simultaneous anomalies. Three timestamps can be hours apart. For priority 2, check the underlying records for at least three consecutive 15-minute buckets scoring 75 or higher.

```sql
FROM .ml-anomalies-*
| WHERE job_id == "lab-loop-latency" AND result_type == "record"
    AND record_score >= 50 AND timestamp > NOW() - 24 hours
| RENAME partition_field_value AS host.name
| LOOKUP JOIN lab-asset-criticality ON host.name
| STATS max_score = MAX(record_score), buckets = COUNT_DISTINCT(timestamp)
    BY host.name, criticality, owner_team
| SORT max_score DESC
```

The two rows saved in the [9.5.5 lab results](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop/results/ech-9.5.5.json) give these provisional priorities. They are summary values from one run.

| host.name | max_score | buckets | criticality | Priority |
| --- | --- | --- | --- | --- |
| h12 | 99.27 | 6 | high | 1 |
| h27 | 94.47 | 1 | (none) | 3 |

`h12` has high criticality and a peak above 90. We assigned priority 3 to `h27` because the generator applied daily variation and noise without injecting an incident. In production, leave the priority open until you verify a missing criticality with the asset inventory and owner. In both local 9.6.0 reruns, the first row was also `h12` with high criticality (peak 99.27). It had four buckets, and no other row appeared.

## Where to record verdicts

A verdict only helps if you can count it later. If you cannot answer "what share of this job's alerts were false positives?", you cannot decide what to fix.
There are four places in Elastic where a verdict can live.

| Where | Strengths | Limits |
| --- | --- | --- |
| The alert's workflow status and workflow tags | **Acknowledge** and **Edit tags** right on the Alerts page. Stored in `kibana.alert.workflow_status` and `kibana.alert.workflow_tags` on the alert document, so ES\|QL can count them | The Alerts page shows a technical preview label in 9.5.5. In one test on the 9.5.5 lab, Acknowledge worked but the document did not record who changed it, and Edit tags failed with "Failed to update tags for alert". This test did not verify a public API for updating ML alert status or tags |
| Case | Keeps the investigation, several alerts and attachments in one place | Hard to count verdicts in fixed fields |
| A verdict index | Fixed fields make counting easy. Can be joined to alerts with `LOOKUP JOIN` | You have to build the way verdicts get written |
| Annotation | Shows on the Single Metric Viewer and Anomaly Explorer charts | I found no API that creates annotations in the public Elasticsearch or Kibana API reference. You create them in the Kibana UI |

![The row menu of an anomaly detection alert on the Stack Management Alerts page. The alert is already acknowledged, so the menu shows Unacknowledge, then Mark as untracked, Snooze and Edit tags. The page title has a Technical preview label.](../../../../../assets/ml-ad/loop-alert-row-actions.jpg)

Store the verdict and reviewer in the verdict index, the investigation in a Case and chart notes in annotations. In the 9.5.5 lab the acknowledgment status alone could not identify the reviewer.

Create the verdict index in lookup mode. It has to sit on the right side of a `LOOKUP JOIN` with the alert documents.

```json
PUT lab-ad-verdicts
{
  "settings": { "index.mode": "lookup" },
  "mappings": {
    "properties": {
      "kibana.alert.uuid": { "type": "keyword" },
      "verdict": { "type": "keyword" },
      "cause": { "type": "keyword" },
      "action": { "type": "keyword" },
      "decided_by": { "type": "keyword" },
      "decided_at": { "type": "date" },
      "note": { "type": "text" }
    }
  }
}
```

| Field | Values | How to decide |
| --- | --- | --- |
| `verdict` | `true_positive`, `false_positive`, `planned`, `unknown` | Always keep `unknown`. Forcing a case with no evidence into "false positive" creates the wrong exception at the feedback step |
| `cause` | A predefined cause code | With free text, the same cause scatters under several names |
| `action` | `none`, `rule_added`, `calendar_added`, `job_redesign`, `incident` | Records what you did at the feedback step |

[The workflow in 09](../09-manufacturing-aiops/#steps-6-to-9-branching-human-judgment-follow-up) asks what to do next. Here the on-call engineer selects one of four verdicts. After declaring `type: alert` in `verdict-workflow.yaml`, attach the workflow to the rule using a [**Run Workflow** action](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers). Pass one alert at a time because the step below reads only `alerts[0]`.

The [output of `waitForInput`](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input) varies by version. This example uses the preview format on Stack 9.5 and later and on Serverless. It reads the verdict from `output.response.decision` and the responder from `output.respondedBy`. On Stack 9.4 the verdict is in `output.decision`, so the example won’t work as written.

```yaml
      - name: record_verdict
        type: elasticsearch.request
        with:
          method: POST
          path: /lab-ad-verdicts/_doc
          body:
            kibana.alert.uuid: "{{ event.alerts[0].kibana.alert.uuid }}"
            verdict: "{{ steps.review.output.response.decision }}"
            decided_by: "{{ steps.review.output.respondedBy }}"
            decided_at: "{{ 'now' | date: '%Y-%m-%dT%H:%M:%S' }}.000Z"
            note: "{{ steps.review.output.response.notes | default: '' }}"
```

This example sets `decided_at` when the write step runs after the review. It formats the time to whole seconds and appends `.000Z`. Suppose the clock starts on a whole second and responses count through 1,000 ms, inclusive. Even if the write step runs immediately, responses at 1,000 ms and 1,001 ms can get the same timestamp. A retry that recalculates the timestamp can also put an on-time response past the deadline in the saved record.

To isolate the effect of precision, we used five synthetic alerts on [self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/5ed47408e4e1d74cf407abd0744e7ad09005becb/labs/editorial-103/vector-and-deadline). The response times were 999 ms, 1,000 ms, 1,001 ms, 1,000 ms, and one missing value. Three responses met the deadline with millisecond precision. Truncating to whole seconds made four appear on time. Both runs counted the missing value separately. We did not run a workflow in this test.

To check whether the reviewer met the deadline, keep the original response time at the precision you need alongside the alert UUID. Count cases with insufficient timing evidence separately. Hold off on comparing on-time rates for the affected period.

In 09, `escalate` and `monitor` describe actions. Keep the verdict `unknown` until the investigation resolves the case. Map verified `planned_maintenance` to `planned` and retain `false_positive` for a confirmed false alarm. Collect `cause` and `action` separately for root cause analysis. This step writes neither field.

Retrying the [index request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) above without a document ID can create multiple verdict documents for one alert. Keep history separately. Populate the lookup with the last approved verdict per UUID as of the reporting cutoff. If the order is ambiguous, defer the report.

## Feeding verdicts back into the job

Different verdicts need different fixes. Pick from the tools in [05](../05-noise-and-exceptions/) by verdict type.

| Verdict | Feedback | Note |
| --- | --- | --- |
| Repeated false positives on known entities | Add the entity to a filter list (the custom rule `scope`) | First check which hosts and times each rule using the list covers |
| Anomalies too small to matter | Custom rule `conditions` (`actual`, `diff_from_typical`) | Pick the threshold from the verdict records |
| Work on known dates | Calendar scheduled events | For recurring work, see [05, calendars](../05-noise-and-exceptions/#calendars-and-scheduled-events) |
| The same kind of false positive keeps showing up across entities | Redesign the job (detector, bucket span, datafeed query) | Clone into a new job, run both side by side, then switch |

### When does a change take effect

The lab grouped five-minute samples from 50 simulated hosts into 15-minute buckets. For the last three days the generator quadrupled latency on `h07` from 02:00 up to but excluding 02:30 KST. Both jobs processed the first two nights before the change. Which of the following configurations could also suppress a daytime result?

1. I created two jobs. `lab-loop-latency` had a custom rule from the start that uses a filter list as its `scope`, and the list did not contain `h07`. `lab-loop-latency-rule` started with no custom rule.
2. I ran the datafeeds up to the second night's batch, then opened the jobs again.
3. With the jobs open, I added `h07` to the filter list, and used `_update` to give the second job a custom rule that uses the same filter list.
4. I ran the rest of the data.

```json
POST _ml/filters/lab-loop-planned-hosts/_update
{ "add_items": ["h07"], "remove_items": ["h99"] }

POST _ml/anomaly_detectors/lab-loop-latency-rule/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        {
          "actions": ["skip_result"],
          "scope": { "host.name": { "filter_id": "lab-loop-planned-hosts", "filter_type": "include" } },
          "conditions": [{ "applies_to": "actual", "operator": "gt", "value": 0 }]
        }
      ]
    }
  ]
}
```

| Batch time (KST) | Before or after the change | `h07` record score (same in both jobs) |
| --- | --- | --- |
| 11-28 02:00, 02:15 | Before | 100, 99 |
| 11-29 02:00, 02:15 | Before | 71, 51 |
| 11-30 02:00 | After | No record |

![Anomaly Explorer for the lab-loop-latency job. The h07 row has anomalies only on the early mornings of 11-28 and 11-29, and none on 11-30 after h07 was added to the filter list. The simulated incident appears at the end of the h12 row.](../../../../../assets/ml-ad/loop-explorer-h07.jpg)

Both jobs retained their earlier results. Neither had a record at 02:00 on November 30. The saved table does not show the first bucket immediately after the update or the 02:15 result that night. For another comparison on historical data, see [05, restoring and rerunning models](../05-noise-and-exceptions/#restoring-and-rerunning-models).

The 9.5.5 lab had no control job without the exception. The local 9.6.0 [rerun](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local) added one and ran twice. All four jobs had the same scores on the two nights before the change. On the third night, the three jobs with the exception had no `h07` record, while the control job still recorded 02:00 and 02:15 with low scores (30.7 and 26.0). With this input, learning alone did not remove the result. Two jobs that differed only in the `actual > 0` condition, and two that differed only in when the rule was added, also matched.

Neither change restricts the time of day. The first job skips results for listed hosts. The second adds only `actual > 0`. A daytime latency spike on the same host could meet both rules. The incident on `h12` tells us nothing about daytime coverage on `h07`.

If approval covers only the batch window, hold both changes. A [calendar](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs) can also affect other hosts in a subscribed job. Test an incident on another host during the batch and one on the same host outside the window. Before moving the host to a separate job, check [job slots and available memory per node](../11-many-jobs/).

The lab captured these messages in `.ml-notifications-*`. The second omits the conditions, so attach both configurations to the approval record.

```text
Filter [lab-loop-planned-hosts] has been modified; added items: ['h07'], removed items: ['h99']
Job updated: [detectors]
```

The 02:00 score dropped from 100 to 71 before the update. Two observations cannot establish why. With `skip_result` alone the model continues to learn. Add `skip_model_update` if you also need to exclude the value from training ([05, custom rules](../05-noise-and-exceptions/#custom-rules)).

## Measuring the effect

Use equal observation windows and allow the same amount of review time in each. Assign alerts to a window by start time and wait for the review deadline before comparing results.

| Metric | Meaning | What to suspect when it gets worse |
| --- | --- | --- |
| Share of confirmed issues | Share of completed verdicts marked `true_positive` | The score threshold is too low, or noise is not filtered out |
| Share of alerts without a verdict | Share of alerts with a missing or `unknown` verdict | Check for a review backlog or insufficient evidence |
| Time to verdict | From alert start to verdict | The priority rules do not match reality |

The example takes a single 90-day snapshot in the lab’s default space. For a comparison, set an inclusive start and exclusive end in `WHERE` for each period. Freeze the verdict lookup at each review deadline. Check the source for missing or duplicate UUIDs and compare row counts before and after the join.

```sql
FROM .alerts-ml.anomaly-detection.alerts-default
| WHERE kibana.alert.start > NOW() - 90 days
| LOOKUP JOIN lab-ad-verdicts ON kibana.alert.uuid
| EVAL decided = CASE(verdict IN ("true_positive", "false_positive", "planned"), 1, 0),
       tp = CASE(verdict == "true_positive", 1, 0),
       wait_min = CASE(verdict IN ("true_positive", "false_positive", "planned"), DATE_DIFF("minute", kibana.alert.start, decided_at), null)
| STATS alerts = COUNT(*), decided = SUM(decided), tp = SUM(tp),
        median_wait_min = MEDIAN(wait_min)
    BY kibana.alert.job_id
| EVAL decided_ratio = ROUND(decided * 100.0 / alerts, 1),
       tp_ratio = CASE(decided > 0, ROUND(tp * 100.0 / decided, 1), null),
       undecided_ratio = ROUND((alerts - decided) * 100.0 / alerts, 1)
```

Check the denominator before using the rate. We [joined three synthetic alerts to two verdicts on 9.6.0](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting), then duplicated one verdict. In both runs the join grew from three to four rows, and labeled rows rose from two to three. The apparent completion rate went from 2/3 to 3/4 even though only two alerts had a decision. Compare row counts before and after the join. If the lookup holds a history, retain only the verdict in effect for each alert ID at the reporting cutoff.

In the [9.5.5 lab record](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/anomaly-detection/operating-loop/results/ech-9.5.5.json), five of the six 15-minute buckets for `h12` scored at least 75. From 09:15 through 10:15 KST the scores were 99 four times and then 81. The 10:30 score was 53. One alert document for this host contained four values in `kibana.alert.anomaly_score`. This was seen once on 9.5.5, and the record keeps only a summary of the rule settings (severity 75, record, a 12-hour lookback, topNBuckets 48).

Did the rule miss a bucket? The saved record doesn’t map each alert score to a bucket. Check the window the rule used at execution time. Match each incident in the ledger to an alert UUID and a notification record. Use `MV_MAX(kibana.alert.anomaly_score)` to sort by the highest score.

In both local 9.6.0 reruns, a rule rebuilt with the same settings opened an `h12` alert. Four buckets scored 75 or more, and the alert document held one score. In the local document, `kibana.alert.top_records` gave the bucket time for that score. The original rule body was not saved, so I rebuilt it from the summary values.

The 9.5.5 lab record shows a hot-phase rollover at 30 days or a 50 GB primary shard in `.alerts-ilm-policy`. That policy had no delete phase. Verify retention in your deployment. Do not edit a managed policy yourself ([Change management 03](../../../change/03-managed-assets/)). Both local 9.6.0 reruns showed the same conditions.

Check for late reviews, too. In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/editorial-103/review-denominators), three alerts shared a review deadline of 1,000 ms from the same starting point. A was marked true positive at 1,000 ms and B false positive at 1,001 ms. C had no verdict. How many reviews were complete by the deadline, including the boundary?

In both runs on local Elasticsearch 9.6.0 Basic, the latest verdicts counted A and B. Only A qualified at the deadline. The join returned three rows either way. This test allowed at most one verdict per alert. A time filter cannot recover an overwritten verdict.

Even a complete history can leave a tie. In a [9.6.0 Trial test with two verdicts for one alert](https://github.com/Munsik/engineering-notes/tree/b597961440bf76c03b82abb9248b81ac1a9d956e/labs/editorial-103/ties-and-copies), the true positive arrived at the inclusive deadline of 1,000 ms. A false positive at 999 ms was earlier, and one at 1,001 ms missed the cutoff. At 1,000 ms, both verdicts shared the latest timestamp in both runs. Leave the alert unresolved until the on-call lead confirms which verdict stands. Result order alone cannot settle the tie.

## Quarterly review

Every quarter I check the items below. Most come from APIs you already have.

| Check | Where to look | Signs that call for a redesign |
| --- | --- | --- |
| Verdict breakdown | Group confirmed false positives in the lookup by `cause` | The same cause recurs each quarter |
| Feedback history | "Filter ... modified" and "Job updated" in `.ml-notifications-*` | The same filter list keeps growing. The exception has become the rule |
| Memory status | `model_size_stats.memory_status` in `_ml/anomaly_detectors/<job>/_stats` | `soft_limit`, `hard_limit` ([03](../03-memory-and-scale/#reading-memory-status)) |
| Share of new hosts | Divide hosts absent from the previous quarter by all hosts in this quarter’s source data | Frequent replacements leave little time to learn baselines |
| Data changes | Fields and collection interval of the datafeed indices | The collection method or field names changed |
| Incidents the job must catch | [06, the incident list](../06-operations/#3-compare-with-known-incidents) | The job missed last quarter's incident |

The last row matters most. Add the incidents that actually happened last quarter to the incident list, and check whether the job raised anomalies in those windows. If it missed them, check whether the detector and bucket span can even see that kind of incident before you lower the score threshold.

### Creating candidate jobs with Agent Builder

[Creating anomaly detection jobs through Agent Builder](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) is experimental in Stack 9.6 and Serverless and unavailable in Stack 9.5. Turn on `agentBuilder:experimentalFeatures` in Kibana advanced settings and check that your agent has the `anomaly-detection` skill. Your user also needs Kibana and Elasticsearch privileges to create and run the jobs.

For a host CPU investigation, try asking the agent a question like this.

> Find periods of unusually high CPU usage per host in `metrics-system.cpu-*`. Show me the proposed historical test first. Leave existing indices and jobs unchanged. Ask separately before starting real-time monitoring and before deleting the test jobs.

A useful historical result can hide a silent feed. I make three decisions before closing the review.

1. **Before testing**, check the host count and the timestamp of the newest event. One candidate uses `high_mean` on `system.cpu.total.norm.pct` in 15-minute buckets partitioned by `host.name`. Compare a shorter span if brief spikes matter. If the proposal lacks a memory estimate, [check job sizing](../03-memory-and-scale/#reading-memory-status) first.
2. **Before going live**, compare source counts for the test interval with input and processed counts in the [job statistics](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-job-stats). Zero missing fields and zero out-of-order timestamps cannot tell you whether events were lost upstream. Defer the switch if fresh data has stopped arriving.
3. **Before cleanup**, compare the test job and datafeed IDs from this run with the real-time IDs. Other tests can share the `ml-agent-scratch` group. Remove only the IDs approved for this run.

I removed the test jobs after the December 14, 2026 test on ECH 9.6.0. I kept no record of deleting the datafeeds or the conversation. On December 20, requesting statistics for two specific job IDs returned HTTP 404. [Querying the test prefix](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/anomaly-detection/operating-loop/results/agent-recheck.json) returned HTTP 200 with zero jobs. Current statistics cannot confirm the original counts or scores. Before cleaning up the next test, save the time range, approved IDs, job statistics and corresponding source counts together.

<span id="which-denominator-handles-unresolved-alerts"></span>

## Denominators for unresolved alerts

Completion measures the share of all alerts marked `true_positive`, `false_positive` or `planned`. Both `unknown` and missing verdicts remain unresolved. Divide true positives by completed reviews only. If no reviews are complete, the true-positive share and median time to verdict are both `null`.

Two runs on one 9.6.0 node rebuilt the synthetic alerts and verdict lookup with the same fixed query time. Two true positives, one false positive, one `unknown` and one missing verdict yielded 3/5 complete (60%), 2/3 true positives among completed reviews (66.7%) and 2/5 unresolved (40%) both times. The completed waits of one, two and three minutes had a median of two minutes. A separate pair of unresolved alerts returned both expected nulls. [Two independent fresh environments](https://github.com/Munsik/engineering-notes/tree/e13efccda2b21604d5e0e6fdb1e24c6dac3f77e9/labs/anomaly-detection/operating-loop/rerun-local) (2026-12-27) gave the same results. Changing one input at a time there, removing the `unknown` verdict or adding `unknown` to the missing one left every metric unchanged. Changing one true positive to `planned` kept completion at 60% and lowered only the true-positive share to 33.3%. Adding one true-positive verdict after one minute to the all-unresolved pair made its true-positive share 100% and its median one minute. Synthetic timestamps cannot establish actual on-call response times.

Incidents that generated no alert are absent from this calculation. Check the incident ledger before returning to the [key takeaway](#key-takeaway).

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [verdict1.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/verdict1.json) · [verdict2.json](https://github.com/Munsik/engineering-notes/blob/28869e7a0bbbf1ba76a3c1954fbdc9417f1100f5/labs/replay/results/verdict2.json)

### Two verdicts before the cutoff

We checked the deadline with [synthetic verdicts](https://github.com/Munsik/engineering-notes/tree/2a406dcb2b5a21a7234d29dc59284c7180a54fdc/labs/editorial-103/verdict-and-rank). Alerts a and b were due before minute 10. The query found both verdicts at minutes 0 and 9. Moving b to minute 10 and recording a again at minute 1 still returned two rows, both for a. Only one alert had a verdict on time. Removing the duplicate and moving b back to minute 9 restored both IDs. Both runs on self-managed Elasticsearch 9.6.0 Basic agreed. We did not test notification delivery.

## Decision guide

In the earlier example with five synthetic alerts, the true-positive share across all alerts would be 2/5 if both unresolved cases were false positives and 4/5 if both were true positives. This range excludes incidents that generated no alert. To assess misses, compare against a separate incident ledger.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**A drop in alert volume alone doesn’t justify keeping a nightly batch exception or concluding that false positives fell.**

After the change, the lab showed no 2 a.m. anomaly record for `h07`. In the local reruns, a control job without the exception kept a record at the same time. The incident alert came from `h12`. We still don’t know whether a daytime outage on `h07` would trigger an alert.

As the on-call lead, match verdicts by alert ID to the incident ledger before and after the change. Count alerts still awaiting a verdict at the deadline separately. Replay the same input to test another host during the batch and the affected host outside the window. Keep the exception only if batch alerts decline and every required alert still fires. If any are missing, restore the previous settings and verify that the alerts return.

</aside>

## References

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Update a filter API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter), [Update an anomaly detection job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [ES|QL LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)
- [Workflows: Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) (Stack experimental 9.6)
