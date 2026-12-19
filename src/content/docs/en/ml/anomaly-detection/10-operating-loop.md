---
title: "Tracking false positives and tuning Elasticsearch anomaly alerts"
description: "Record triage decisions in a form you can aggregate. Apply the same criteria before and after tuning to measure the change in alerts requiring review."
translatedFrom: 1be6c3554f3c228876c27516e4b1619e0d2abd9c
sidebar:
  label: 10. Operating loop
  order: 10
---

Raising the threshold cuts the page count. Did it also hide a real incident? Match the suppressed cases to earlier investigations before deciding whether to keep the change. Flag gaps from [stalled jobs](../06-operations/) and keep evidence of the action taken, such as the [manufacturing approval record](../09-manufacturing-aiops/).

:::note[Correction · December 19, 2026]
The completion rate assumes at most one matching verdict per alert. I added a check for duplicate matches.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.x. I checked the official documentation and API reference again in November 2026.
- I measured on Elastic Cloud Hosted 9.5.5. The data generator and requests are in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop).
- The Stack Management **Alerts** page shows a **Technical preview** label in Kibana 9.5.5. In the [official documentation](https://www.elastic.co/docs/explore-analyze/alerting/alerts/view-alerts), the technical preview part is filtering the list. **Acknowledge** is GA from Stack 9.4, alert tags from 9.3, and per-alert snooze from 9.5.
- Statements based on source code refer to the Elasticsearch main branch, and the file names are in the text.
- Features added in 9.6 are described from the 9.6.0 documentation (released December 2026). I ran job creation with Agent Builder myself on Elastic Cloud Hosted 9.6.0 on December 14, 2026, and deleted the jobs and datafeeds it created after checking them.
- Follow-up on Elasticsearch 9.6.0 (local) covered true-positive share with unresolved alerts.

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Replaying the query on investigation outcomes does not test whether the detection job can run. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Operating loop

I treat the steps below as one round. If the steps that record verdicts and feed them back are missing, the rest just repeats the same work.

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
I look at three things together: the score, how important the entity is, and how many buckets in a row the anomaly lasted.

| Priority | Condition (example values) | Response time target | Owner |
| --- | --- | --- | --- |
| 1 | Record score 90 or higher on a high-criticality entity, or anomalies in two or more jobs in the same time range | Look within 30 minutes | On call |
| 2 | Record score 75 or higher, lasting more than 2 buckets | Look within 4 business hours | Owning team |
| 3 | Any other alert | Next business day, decided in bulk at the weekly review | Owning team |

The numbers in the table are a starting point. Tune them to the alert volume the team can handle, which you settled in [06, counting the alerts](../06-operations/#4-count-the-alerts).

Keep entity criticality outside the job configuration. The list of machines changes, and you cannot edit the jobs every time it does. If you keep it in a lookup index, ES|QL `LOOKUP JOIN` (Stack GA 9.1+) can attach it to the results.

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

This query takes the record results from the last 24 hours, attaches criticality, and returns the highest score and the number of anomalous buckets per entity. Everything you need to assign a priority comes back in one result.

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

On the lab data it returned two rows.

| host.name | max_score | buckets | criticality | Priority |
| --- | --- | --- | --- | --- |
| h12 | 99 | 6 | high | 1 |
| h27 | 94 | 1 | (none) | 3 |

`h12` is the host where I injected a real incident, so it is priority 1. `h27` has nothing but noise, yet it scored 94 in one bucket. On score alone it looks close to priority 1, but it ended after one bucket and has no criticality entry, so it goes to priority 3. Rows with an empty criticality also tell you which machines are missing from the lookup index.

## Where to record verdicts

A verdict only helps if you can count it later. If you cannot answer "what share of this job's alerts were false positives?", you cannot decide what to fix.
There are four places in Elastic where a verdict can live.

| Where | Strengths | Limits |
| --- | --- | --- |
| The alert's workflow status and workflow tags | **Acknowledge** and **Edit tags** right on the Alerts page. Stored in `kibana.alert.workflow_status` and `kibana.alert.workflow_tags` on the alert document, so ES\|QL can count them | The Alerts page shows a technical preview label in 9.5.5 (Acknowledge and tags themselves are GA). In the lab, Acknowledge worked but the document did not record who changed it, and Edit tags failed with "Failed to update tags for alert". I found no public API that changes the status or tags of ML alerts (only APIs for Security detection alerts) |
| Case | Keeps the investigation, several alerts and attachments in one place | Hard to count verdicts in fixed fields |
| A verdict index | Fixed fields make counting easy. Can be joined to alerts with `LOOKUP JOIN` | You have to build the way verdicts get written |
| Annotation | Shows on the Single Metric Viewer and Anomaly Explorer charts | I found no API that creates annotations in the public Elasticsearch or Kibana API reference. You create them in the Kibana UI |

![The row menu of an anomaly detection alert on the Stack Management Alerts page. The alert is already acknowledged, so the menu shows Unacknowledge, then Mark as untracked, Snooze and Edit tags. The page title has a Technical preview label.](../../../../../assets/ml-ad/loop-alert-row-actions.jpg)

This is the approach I use. Verdicts go into a verdict index with fixed values. The investigation goes into a Case, and notes you want to see on the chart later go into annotations. The alert's workflow status only shows who is currently looking at it.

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

[The Workflow in 09](../09-manufacturing-aiops/#steps-6-to-9-branching-human-judgment-follow-up) already asks a person for the decision with `waitForInput`. 09 only wrote the result as a Case comment. Add one more step in the same place that writes to the verdict index.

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

`decided_at` has to be the time after the person responds, or you cannot measure the time to a verdict. Do not use the workflow start time (`execution.startedAt`). The time format is the same as in the `resolve` step of 09.

To keep 09's decision values (`escalate`, `monitor`, `false_positive`, `planned_maintenance`), change the `verdict` values in the table to those names. Once you pick the values, keep them. If they change, you can no longer compare with past verdicts.

## Feeding verdicts back into the job

Different verdicts need different fixes. Pick from the tools in [05](../05-noise-and-exceptions/) by verdict type.

| Verdict | Feedback | Note |
| --- | --- | --- |
| Repeated false positives on known entities | Add the entity to a filter list (the custom rule `scope`) | Only the list changes, so this is the easiest change to make in production |
| Anomalies too small to matter | Custom rule `conditions` (`actual`, `diff_from_typical`) | Pick the threshold from the verdict records |
| Work on known dates | Calendar scheduled events | For recurring work, see [05, calendars](../05-noise-and-exceptions/#calendars-and-scheduled-events) |
| The same kind of false positive keeps showing up across entities | Redesign the job (detector, bucket span, datafeed query) | Clone into a new job, run both side by side, then switch |

### When does a change take effect

I checked this in the lab. `h07` is a host whose latency goes up four times every day at 02:00. I treated it as a planned nightly batch. With no exceptions, both the first and the second night are flagged as anomalies.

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

![Anomaly Explorer for the lab-loop-latency job. The h07 row has anomalies only on the early mornings of 11-28 and 11-29, and none on 11-30 after h07 was added to the filter list. The real incident shows at the end of the h12 row.](../../../../../assets/ml-ad/loop-explorer-h07.jpg)

Both methods took effect on the open jobs, and results disappeared from the buckets processed after the change. The results already written for 11-28 and 11-29 stayed. To remove past results as well, you have to revert the job to a model snapshot from that point and run it again ([05, restoring models](../05-noise-and-exceptions/#restoring-and-rerunning-models)).

The Elasticsearch source shows the same behavior. When a filter list changes, open jobs that use it get a process update (`JobManager.notifyFilterChanged`), and a job update that changes a detector's custom rules is passed to the open process (`UpdateJobProcessNotifier`).

The changes are recorded in job messages. Without keeping a separate log, you can query `.ml-notifications-*` for what changed and when.

```text
Filter [lab-loop-planned-hosts] has been modified; added items: ['h07'], removed items: ['h99']
Job updated: [detectors]
```

The drop from 100 to 71 on the second night is also worth noticing. Once the pattern repeated, the model started to learn it. `skip_result` only drops the results; the model still learns. If the model should not learn the planned window, add `skip_model_update` as well. The difference is in [05, custom rules](../05-noise-and-exceptions/#custom-rules).

## Measuring the effect

You can only tell whether anomaly detection helps if verdicts are recorded. I track three things per job.

| Metric | Meaning | What to suspect when it gets worse |
| --- | --- | --- |
| Share of confirmed issues | Share of completed verdicts marked `true_positive` | The score threshold is too low, or noise is not filtered out |
| Share of alerts without a verdict | Share of alerts with a missing or `unknown` verdict | Check for a review backlog or insufficient evidence |
| Time to verdict | From alert start to verdict | The priority rules do not match reality |

Join the alert documents and the verdict index and count everything in one query. Alerts created by anomaly detection rules are in `.alerts-ml.anomaly-detection.alerts-default`.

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

`kibana.alert.anomaly_score` on an alert document collects a value every time the alert is updated, so it becomes an array. In the lab, one alert held the same value four times. Use `MV_MAX(kibana.alert.anomaly_score)` when you sort or filter by score.

Alert documents follow the Kibana-managed `.alerts-ilm-policy`. The policy I saw in the lab only rolls over in the hot phase at 30 days or a 50 GB primary shard, and never deletes. The data for long-term trends stays, but do not edit a managed policy yourself ([Change management 03](../../../change/03-managed-assets/)).

## Quarterly review

Every quarter I check the items below. Most come from APIs you already have.

| Check | Where to look | Signs that call for a redesign |
| --- | --- | --- |
| Verdict breakdown | The ES\|QL query above | False positives with the same `cause` come back every quarter |
| Feedback history | "Filter ... modified" and "Job updated" in `.ml-notifications-*` | The same filter list keeps growing. The exception has become the rule |
| Memory status | `model_size_stats.memory_status` in `_ml/anomaly_detectors/<job>/_stats` | `soft_limit`, `hard_limit` ([03](../03-memory-and-scale/#reading-memory-status)) |
| Share of new entities | Number of entities in record results over time | Machines keep coming and going, so most models are still in early training |
| Data changes | Fields and collection interval of the datafeed indices | The collection method or field names changed |
| Incidents the job must catch | [06, the incident list](../06-operations/#3-compare-with-known-incidents) | The job missed last quarter's incident |

The last row matters most. Add the incidents that actually happened last quarter to the incident list, and check whether the job raised anomalies in those windows. If it missed them, check whether the detector and bucket span can even see that kind of incident before you lower the score threshold.

### Creating candidate jobs with Agent Builder

From Elastic Stack 9.6, Agent Builder can create anomaly detection jobs from a conversation. The feature is experimental in 9.6.0, and the anomaly-detection skill only appears after you turn on the `agentBuilder:experimentalFeatures` Kibana advanced setting ([Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder)). It is not available in 9.5. It is useful for trying out candidate jobs quickly when the quarterly review calls for a redesign.

I ran it in the Kibana AI Agent panel on ECH 9.6.0 on December 14, 2026. The setting was already on in that lab. I made the request in one message: build a job on `metrics-system.cpu-*` that finds unusual CPU spikes per host, give it an ID starting with `notes-96-`, test it on historical data first, create the real job only after I confirm, and leave existing indices and jobs alone. The data was 72,631 documents from one host, collected from September 11 to 23, 2026.

The agent worked in this order:

1. It loaded the anomaly-detection skill and checked permissions.
2. It noted that a matching module (`metricbeat_system_ecs`) exists, then said it would build a custom job because the request was for one CPU metric per host.
3. It queried the fields, the host count, the time range and the distribution of `system.cpu.total.norm.pct`.
4. It validated the job configuration. It skipped the memory estimate, saying it needed cardinality input, and set `model_memory_limit` to 32MB.
5. It showed the full `PUT` requests for the job and datafeed and asked whether to run the historical test. This took about 55 seconds.
6. After I approved, it created `notes-96-cpu-by-host` in the `ml-agent-scratch` group and ran the datafeed over the historical range. It used job stats to confirm that all 72,631 documents were processed, memory status was `ok`, and no data was missing or out of order. It then attached one anomaly (score about 21) to the conversation as swim lane and Single Metric Viewer charts.
7. It asked whether to create the real-time job. After I approved, it created a new job, `notes-96-cpu-by-host-realtime`, with no group, and started its datafeed from the start of the data with no end time. The model is trained again on historical data and then moves to real time.

The proposed job used a 15-minute bucket span, `high_mean` on `system.cpu.total.norm.pct`, and `host.name` as the partition field and influencer. It created nothing before I approved, and it kept the ID prefix and the condition not to touch existing jobs.

Three things still needed a person:

- The test job stays after the real-time job is created. The agent offers to clean it up, but if you don't answer, jobs pile up in the `ml-agent-scratch` group. Delete the jobs and datafeeds in that group at the end of the quarterly review.
- The memory limit was set without an estimate. The agent reported that the real-time job used about 27MB of its 32MB limit. Check memory status on the new job as described in [03](../03-memory-and-scale/#reading-memory-status).
- No data had arrived after September 23, but the agent did not mention it when creating the real-time job. It only said the job would detect anomalies as new data arrives. Check that recent data keeps arriving in the source indices with the "Data changes" row in the table above.

I told it not to create an alert rule, so it did not. After the test I deleted both jobs, their datafeeds and the conversation.

<span id="which-denominator-handles-unresolved-alerts"></span>

## Denominators for unresolved alerts

We rebuilt synthetic alerts and a verdict lookup twice on 9.6.0 and ran the LOOKUP JOIN above. Two true positives, one false positive, one unknown and one missing verdict gave identical completion of 3/5 (60%), true positives among completed verdicts of 2/3 (66.7%) and unresolved share of 2/5 (40%). Median time to decision was two minutes.

The old 2/5 is the confirmed share among all alerts. Count planned as complete and leave unknown pending. A second group with two unresolved cases returned null for both the true-positive share and median wait in both runs. Clear a low-completion backlog first and keep one latest verdict per alert UUID to avoid multiplying rows. These are synthetic timestamps, so they cannot measure analyst response times.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [verdict1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/verdict1.json) · [verdict2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/verdict2.json)

## Decision guide

Across these five alerts, the confirmed-positive share would be 2/5 if both unresolved cases were false positives and 4/5 if both were true positives. This range excludes incidents that generated no alert. To assess misses, compare against a separate incident ledger.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Evaluate exceptions against analyst dispositions.**

A drop in alert volume may include important cases. Score both periods with the same rubric and revisit the exception if misses increase.

</aside>

- Do not triage on score alone. Look at entity criticality and how long the anomaly lasted. Keep criticality in a lookup index outside the job.
- Record verdicts with fixed values in a place you can count. I use a verdict index, and keep Cases and annotations for investigation and notes.
- Custom rules and filter lists take effect from the next bucket even when you change them on an open job. Results already written stay.
- With `skip_result` alone, the model keeps learning. To keep planned work out of the model, add `skip_model_update`.
- When the share of alerts without a verdict goes up, do not start by raising the score threshold. Check the alert volume and the priority rules first.

## References

- [Customizing detectors with custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
- [Update a filter API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-filter), [Update an anomaly detection job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job)
- [ES|QL LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join)
- [Workflows: Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Create anomaly detection jobs with AI in chat](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-jobs-from-agent-builder) (Stack experimental 9.6)
