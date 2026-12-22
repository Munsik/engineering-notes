---
title: "Designing a manufacturing AIOps approval flow with Elastic Workflows"
description: "This design example covers 13 jobs for MES logs, APM and host metrics. A workflow passes the AI analysis to an operator for approval before action."
translatedFrom: 4fdbe1518316c0cffd4ad20244a2a75ef64f3518
sidebar:
  label: "09. Use case: factory AIOps"
  order: 9
---

Track-out reports from line 2 have stopped. Is the manufacturing execution system (MES) behind on reporting, or has the line stopped? What should the on-call operator check before asking the person in charge at the plant to approve an interface restart?

:::note[Scope]
- Elasticsearch and Kibana 9.x. The Workflow examples target 9.5 and later. Differences in 9.4 are listed in [feature status](#feature-status).
- The official documentation and API reference were rechecked in November 2026. The structure of Kibana's prebuilt jobs and alert documents comes from the main branch of [elastic/kibana](https://github.com/elastic/kibana), and workflow conventions follow the examples in [elastic/workflows](https://github.com/elastic/workflows).
- The design uses a fictional production network. Index names, field names and thresholds are illustrative. The measured subset is identified below.
- The full Workflow YAML is in [`labs/anomaly-detection/manufacturing/`](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/anomaly-detection/manufacturing) in the repository.
- The lab section before the rollout steps covers two runs of the four A2 detectors and a shortened approval flow on ECH 9.6.0.

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. [Elastic Workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/troubleshooting) requires Enterprise on both deployments. (December 22, 2026)
:::

[Key takeaway](#key-takeaway)

## Questions this article answers

- Which records should you compare when the Track-out count falls?
- Should you use `trace.id` or `transaction.id` to link logs and traces?
- Should maintenance on line 1 affect every job?
- If approval and rejection both show up as completed, how can you tell whether the action ran?

[Article 08](../08-hands-on-lab/) uses web logs to practice reading anomaly results. This separate manufacturing example asks when to act on them.

## Problem

A factory production network is an environment where every stop costs money right away. Yet real outages often start in ways that never trip a fixed threshold alert (CPU over 90%, for example).

- An equipment interface stops quietly without a single error log
- A server that normally runs at 40% climbs to 75% but never reaches the threshold
- A few exceptions never seen before start showing up right after a deployment
- Database latency spreads into production transaction latency

Anomaly detection is a tool for catching this kind of "different from usual". But detection alone does not finish the job. The person who receives the alert still has to move between Anomaly Explorer, Discover and APM to find out what else is unusual, which request is behind it, and whether action is needed.

This article connects detection → alert → Workflow → first-pass AI analysis → human judgment → follow-up into one flow, and records the design decisions made along the way.

```mermaid
---
config:
  layout: elk
---
flowchart LR
  subgraph SRC["Data"]
    LOG["MES logs<br/>logs-mes-*"]
    APM["APM<br/>traces, metrics"]
    HOST["Host metrics<br/>metrics-system.*"]
  end
  subgraph ML["13 anomaly detection jobs (group: mes-all)"]
    HJ["6 host jobs"]
    LJ["3 log jobs"]
    AJ["4 APM jobs"]
  end
  LOG --> LJ
  APM --> AJ
  HOST --> HJ
  HJ & LJ & AJ --> RES[(".ml-anomalies-*")]
  RES --> RULE["Anomaly detection rule<br/>Bucket, severity 75"]
  RULE -- "Run Workflow" --> WF["Workflow<br/>mfg-anomaly-triage"]
  WF -- "collect evidence" --> RES
  WF --> AI["ai.prompt<br/>first-pass classification and summary"]
  WF --> CASE["Case"]
  WF --> SLACK["Slack notification"]
  SLACK --> HUMAN(["On-call operator"])
  HUMAN -- "waitForInput response" --> WF
  WF -- "planned downtime" --> CAL["ML calendar"]
  CAL -. "bucket score 0 by default" .-> ML
  WF -- "after waitForApproval" --> OPS["Action API"]
```

## Representative scenarios

| # | Situation | Why the old approach falls short | Jobs that catch it | After automation |
| --- | --- | --- | --- | --- |
| 1 | Friday 22:00, the receiving thread of the line 2 equipment interface stops. Process, CPU and memory are normal, no ERROR logs. Only the next morning does someone notice zero Track-outs for 9 hours | Error counts and high CPU thresholds can miss a stalled receiver. | L3, A2 (count drop), H6 | AI classifies it as "line stop risk" and asks the on-call operator to decide. |
| 2 | Right after a deployment, one Track-in request for a particular lot keeps retrying on a DB lock. Thousands of identical WARNs in 15 minutes, and a `LockTimeoutException` never seen before in APM | A log volume alert fires, but telling a full outage from a single bad request means digging through logs by hand. | L1, A3 | If both jobs identify the same `trace.id`, check failures on other requests before treating the issue as isolated. |
| 3 | 10:00, database storage slows down. Ten minutes later, average Track-in response goes from 0.3 to 2 seconds, and iowait rises on the DB server | Alerts fire separately on each screen, which slows down finding the cause. | A4, A2, H3 | Use the overall score to select a window, then compare timestamps across jobs. |
| 4 | Memory on one of 12 AP servers rises 2% every day and hits OOM two weeks later | No signal until a fixed threshold is reached. | H1, H5 | Check the host trend and compare it with peers. The model may learn a gradual rise as normal. |

## Decision log

The decisions in this article are collected here first. The reasoning for each is in the linked section. When a "revisit when" condition comes up, review that decision again.

| # | Decision | Options | Choice in this article | Why | Revisit when |
| --- | --- | --- | --- | --- | --- |
| 1 | What to detect first | Resource spikes / error spikes / count drops | Count drops (`low_count`) first | Track-out reports can stop without any error logs. | Collection is already monitored separately |
| 2 | How to pass utilization | Raw ratio / integer % with a runtime field / ingest pipeline | Integer % with a runtime field | Takes effect immediately without touching the source index. [Converting utilization](#converting-utilization) | Use an ingest pipeline if dashboards and alerts need the same % field too |
| 3 | How to split jobs | One large job / by area / by role | Split by area and server role, then group them | Each job can have its own bucket span, datafeed and memory limit, and groups let calendars and rules apply all at once. [Article 01](../01-job-design/#decision-guide) | Split further when one job's memory reaches its limit |
| 4 | Bucket span | 5m / 15m / 1h | 15m | Balances detection delay against noise. Elastic APM's prebuilt jobs also use 15m. [Article 02](../02-bucket-span-and-data/#bucket-span) | Consider 5m for jobs that must catch a line stop within 5 minutes (such as L3) |
| 5 | Key linking logs and traces | None / `trace.id` / `transaction.id` | `trace.id`, only on per-event jobs (L1, A3) | One value ties together causes that cross service boundaries. Jobs with aggregated input do not have the field at all. [Influencers and correlation](#influencers-and-correlation) | Use `transaction.id` if a single trace can run for hours |
| 6 | Alert result type | Bucket / Record / Influencer | Bucket | The anomaly detection rule creates only one alert per run and includes the top records and influencers. The workflow looks up the cause entity in the results index again. [Step 1](#step-1-anomaly-detection-rule) | A different approach is needed if separate alerts per entity are required |
| 7 | Which alerts to pass to the workflow | Batched / one per alert | One per alert, status new | When one run handles one anomaly, analysis, Case and approval line up one to one. It is also less likely to hit step output size limits. [Execution unit and size](#execution-unit-and-size) | When many jobs become unusual at once and the number of runs becomes a burden |
| 8 | How far to use AI | None / classification and summary (`ai.prompt`) / agent investigation (`ai.agent`) / automatic action | Classification and summary with `ai.prompt` | Operators can check the evidence collected by the workflow separately from the AI interpretation. [Step 4](#step-4-first-pass-ai-analysis) | Once classification is stable and deeper investigation is needed, `ai.agent` |
| 9 | If AI fails | Fail the workflow / continue | Continue and hand it to a person as `needs_review` | An AI outage must not bury the detection itself. [Step 4](#step-4-first-pass-ai-analysis) | None |
| 10 | Whom to call, and when | Always / based on AI classification / never | Only when AI classifies it as `service_degradation`, `line_stop_risk` or `needs_review` | Reduces alert fatigue but still hands anything unclear to a person. [Steps 6 to 9](#steps-6-to-9-branching-human-judgment-follow-up) | Call every time if AI classifications and human decisions often disagree |
| 11 | How to get a decision | `waitForInput` / `waitForApproval` | `waitForInput` for the decision, `waitForApproval` only for high-impact actions | The decision has four options and needs a note and an end time. For actions that only need yes or no, approval is simpler. | On 9.4, use `waitForInput` for approvals too |
| 12 | Send approval links outside Kibana? | Slack links / inside Kibana only | Decision requests go to Slack, approval responses happen only inside Kibana | External response links can be clicked without signing in, and the official documentation advises against using them for high-impact actions. | Steps that only need a notification |
| 13 | If nobody responds | Wait forever / fail after a timeout | Decision 4h, approval 1h, whole run 8h | Keeps waiting runs from piling up. Failures are reported by a separate workflow. [When nobody responds](#when-nobody-responds) | Adjust to the shift schedule |
| 14 | Whose privileges it runs with | A personal account / a service account | Save the rule with a service account | An alert workflow runs with the privileges of the user who last saved the rule. [Permissions](#permissions) | Save the rule again when the owner or privileges change |
| 15 | Concurrency limit | None / per job / global | None | With a concurrency limit on a workflow that waits for human responses, the next alert can be delayed or dropped depending on how waiting runs are counted. [Concurrency](#concurrency) | When the same job alerts repeatedly at short intervals |
| 16 | Record downtime | Shared or dedicated calendar | Use the shared calendar only when all targets stop | A line name in the description does not narrow the scope. | Hold the shared update during partial maintenance |

## Overall design

| Area | Job ID | Detects | Scenario |
| --- | --- | --- | --- |
| Host | `mes-host-memory-pct` | Sustained memory increases and short peaks per host | 4 |
| Host | `mes-host-cpu-pct` | Sustained CPU increases and short peaks per host | |
| Host | `mes-host-iowait-pct` | Disk I/O bottlenecks | 3 |
| Host | `mes-host-disk-used-pct` | Sharp disk usage increases per mount point | |
| Host | `mes-host-peer-outlier` | One machine behaving differently from servers in the same role | 4 |
| Host | `mes-host-telemetry-gap` | Collection gaps (Agent, host, network) | 1 |
| Log | `mes-log-we-patterns` | Spikes in W/E log patterns, patterns never seen before | 2 |
| Log | `mes-log-rate-by-level` | Spikes and drops in log volume per service and level | |
| Log | `mes-log-heartbeat-drop` | Key INFO messages stopping | 1 |
| APM | Default APM job (created in the UI) | Latency, throughput and failure rate for whole services | |
| APM | `mes-apm-key-tx` | Latency, failure rate and count drops for key transactions | 1, 3 |
| APM | `mes-apm-error-groups` | Spikes in error groups, errors never seen before | 2 |
| APM | `mes-apm-dependency-latency` | Latency of DB and external interface calls | 3 |

Every job belongs to an area group (`mes-host-metrics`, `mes-logs`, `mes-apm`) and the common group `mes-all`. That way calendar links, overall buckets and alert rule targets can be set per group ([article 06](../06-operations/#viewing-split-jobs-together)).

The function for each signal was chosen with the guide below. How each function behaves is covered in [article 07](../07-scenarios/).

```mermaid
flowchart TD
  Q{"What is different from usual?"}
  Q -->|"Something that should arrive does not"| LOW["low_count<br/>H6, L3, A2"]
  Q -->|"Counts are higher or lower than usual"| CNT["high_count, low_count<br/>L2, A3"]
  Q -->|"Values are higher than usual"| MET["high_mean + max<br/>H1 to H4, A2, A4"]
  Q -->|"A pattern never seen before"| RARE["rare<br/>L1 mlcategory, A3 error group"]
  Q -->|"Different from peers in the same role"| POP["population, over_field_name<br/>H5"]
  MET --> RULE["Exclude low ranges from results with custom rules"]
```

### Values to adapt to your environment

The JSON bodies have no comments, so they can be pasted into Kibana Dev Tools as they are. Change only the values below to match your environment.

| Item | Example value in this article |
| --- | --- |
| Host metrics indices | `metrics-system.memory-*`, `metrics-system.cpu-*`, `metrics-system.filesystem-*` (Elastic Agent System integration) |
| MES log indices | `logs-mes-*` |
| Log level field / values | `log.level` / `W`, `E`, `I` |
| Field identifying the MES module | `event.dataset` |
| Server role | `host.name` prefix `mesap` |
| Equipment ID field | `labels.eqp_id` |
| APM environment | `service.environment: production` |
| Key transactions | `TrackIn`, `TrackOut`, `LotStart` |
| Key INFO messages | `TRACK_OUT COMPLETED`, `HEARTBEAT RECEIVED` |

## Design principles

### Converting utilization

CPU, memory and disk utilization are stored in the source as ratios between 0 and 1, such as `0.8123`. To display whole percentages in these results and alerts, a runtime field in the datafeed **converts the value to an integer between 0 and 100 before analysis**. It rounds at the first decimal place, so `0.8123` becomes `81` and `0.8150` becomes `82`. The source index does not change ([runtime fields in datafeeds](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform)).

```java
if (!doc.containsKey('SOURCE_FIELD') || doc['SOURCE_FIELD'].size() == 0) { return; }
double v = doc['SOURCE_FIELD'].value;
emit(Math.round(v * 100.0));
```

- For memory, use `system.memory.actual.used.pct`, which excludes page cache. It is the same basis as Memory Usage (%) in the Kibana Infrastructure UI ([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).
- The System integration's utilization fields are `scaled_float` ([field definitions](https://github.com/elastic/integrations/tree/main/packages/system/data_stream)), and Fleet's default `scaling_factor` is 1000 ([mappings.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/fleet/server/services/epm/elasticsearch/template/mappings.ts)). A scaled_float multiplies the value by the scaling factor and stores the nearest integer ([numeric field types](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number)). So when the source has four decimal places, values on the boundary get rounded twice. `0.8149` is stored as `0.815` and then becomes `82`.

```
GET metrics-system.memory-*/_mapping/field/system.memory.actual.used.pct
```

- **A change from 81 to 82 on screen can represent much less than a percentage point.** In [two Elasticsearch 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/rounding), `0.8144` and `0.8145` both rounded to 81 percent from a `double`. With a scaling factor of 1,000, the `scaled_float` doc values were 0.814 and 0.815. They rounded to 81 and 82 even though the inputs differed by only 0.01 percentage points.
- A larger difference of 0.09 percentage points between 0.8123 and 0.8132 left both at 81. If small changes matter for a machine, retain the original precision for analysis and round only for display. This test did not measure anomaly scores or how many false positives the [result filters](#result-filters) prevent.
- Metric functions only ignore values that cannot be converted to double, so a `long` runtime field is analyzed as is ([metric functions](https://www.elastic.co/docs/reference/machine-learning/ml-metric-functions)).

### Influencers and correlation

An influencer helps identify which entities contributed to an anomaly ([article 01](../01-job-design/#influencers)). Influencer values that contributed to an anomaly are stored in the `influencers` array of the record result ([get records API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-records)). So you can filter on those values in Anomaly Explorer, or put them in a custom URL that jumps straight to Discover or APM ([custom URLs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)).

With log correlation turned on in the APM agent, logs and traces both carry `trace.id` and `transaction.id`. The first decision is which of the two to use as an influencer.

| Aspect | `trace.id` | `transaction.id` |
| --- | --- | --- |
| Scope | The whole path of one request across several services ([Traces](https://www.elastic.co/docs/solutions/observability/apm/traces)) | The top-level unit of work within one service: request handling, a batch, a background job ([Transactions](https://www.elastic.co/docs/solutions/observability/apm/transactions)) |
| Across services | Ties logs and errors from the MES AP, the DB integration service and the equipment interface service together with one value. | Each service has its own value, so the same request is split by service. |
| Within one service | Mostly one to one with transaction.id. | Mostly one to one with trace.id. |
| Investigation screen | APM shows the whole call flow (waterfall) right away. | Shows one transaction of that service. |

This article uses `trace.id`. When an upstream service keeps retrying, as in scenario 2, errors in the downstream service pile up under the same trace.id, so the same value shows up as a cause in both the log job (L1) and the error job (A3). With transaction.id, that link breaks at each service. Within one service, the two values carry almost the same information, so adding both only doubles the memory.

However, if one trace spans many transactions over several hours, as in schedulers or message-based processing, trace.id covers too much. In middleware segments that do not propagate trace context, the trace breaks and starts again ([Traces](https://www.elastic.co/docs/solutions/observability/apm/traces)), so the two values end up practically the same. Check the actual structure with the query below before deciding.

```sql
FROM logs-mes-*, traces-apm*
| WHERE @timestamp >= NOW() - 1 day AND trace.id IS NOT NULL
| STATS tx = COUNT_DISTINCT(transaction.id), svc = COUNT_DISTINCT(service.name) BY trace.id
| STATS traces = COUNT(*), avg_tx = AVG(tx), max_tx = MAX(tx), avg_svc = AVG(svc), max_svc = MAX(svc)
```

```mermaid
flowchart TD
  S["Check the trace structure with the ES|QL above"] --> A{"Is the job input individual events?<br/>one log line, one error"}
  A -->|"No: aggregated metrics, host metrics"| N["Do not add as an influencer<br/>Query the anomaly period with ES|QL"]
  A -->|Yes| B{"Are there many long traces<br/>with max_tx in the hundreds or more?"}
  B -->|Yes| T["transaction.id"]
  B -->|No| R["trace.id"]
  R --> M["Estimate memory from distinct values per bucket<br/>before creating the job"]
  T --> M
```

| Handling | Jobs | How | Why |
| --- | --- | --- | --- |
| Included as an influencer | L1 W/E log patterns, A3 APM error groups | Set `trace.id` | They analyze one log line or one error at a time. Only W/E logs and errors are in scope, so volume is small and the cost stays under control. |
| Linked by query | All host jobs, L2, L3, A2, A4 | Look up trace.id for the anomaly period separately ([ES\|QL](#finding-traceid-values-in-the-anomaly-period)) | A2 and A4 use APM metrics pre-aggregated per minute, which have no trace.id ([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)). A job with aggregated input cannot analyze influencers that are not in the aggregation results ([aggregations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)). |

Know how the trace.id influencer behaves, too.

- An influencer score is set by checking whether the bucket is still unusual after removing data with a given value, and only statistically meaningful values remain in the results ([View the results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-view-results), [article 04](../04-reading-results/)). A `trace.id` in the results gives you a request to investigate. Check its spans and logs before attributing the incident to it. If no trace stands out, start with the service and time range.
- The more distinct influencer values in a bucket, the more memory it takes ([anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)). [Estimate memory](#memory-estimates) before creating the job.
- The guidance says three influencers are usually enough ([Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)), but L1 and A3 have four. These two jobs are the exception.

| Job | influencers |
| --- | --- |
| H1 to H6 Host | `host.name` |
| L1 W/E log patterns | `mlcategory`, `service.name`, `host.name`, `trace.id` |
| L2 Log volume | `service.name`, `log.level` |
| L3 Heartbeat | `labels.eqp_id`, `host.name`, `service.name` |
| A2 Key transactions | `service.name`, `transaction.name` |
| A3 APM errors | `service.name`, `error.grouping_key`, `host.name`, `trace.id` |
| A4 Dependency latency | `service.name`, `span.destination.service.resource` |

`host.name` and `service.name` use the same field names in every job, so that anomalies for the same server or service line up in one row when you look at several jobs together. The `service.name` values in MES logs must match those in APM for this to work, so check that first. A2 leaves out `host.name` because adding it to the composite aggregation sources would turn throughput into a per-host value instead of a per-service one.

### Splits and bucket span

| Principle | Details |
| --- | --- |
| Independent baseline per entity | `partition_field_name` builds a completely separate baseline for each value ([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)). |
| Population comparison | `over_field_name` (population) finds members that differ from the typical behavior of the group, and uses memory more efficiently than per-entity analysis. It does not fit groups of fewer than 10 ([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale), [Run a job](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs)). |
| Bucket span | Mostly 15 minutes. See [article 02](../02-bucket-span-and-data/#bucket-span) for how to choose. |
| Split by role | If server roles or data characteristics differ, split jobs with datafeed queries ([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)). |

### Result filters

A CPU increase from 5% to 15% alone cannot tell you whether to stop a job. Check queue depth and latency over the same interval. In Kibana 9.6.0 the [CPU iowait job](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/high_mean_cpu_iowait_ecs.json) skips results when the actual `high_mean` falls below 0.25. The [filesystem usage job](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/metricbeat_system_ecs/ml/max_disk_utilization_ecs.json) skips results when the actual `max` falls below 0.75. Both thresholds belong to specific jobs. Test exceptions against your latency objective using the [rules in 05](../05-noise-and-exceptions/#custom-rules).

### Training period and planned downtime

- The default APM job also starts training on the most recent four weeks of data ([APM and ML](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)). This article also starts training four to eight weeks back, and the alert score threshold is set after looking at the training results. See [article 02](../02-bucket-span-and-data/#how-much-data-training-needs) for training period guidelines.
- Stops known in advance, such as scheduled PM, holidays and shutdowns, go into a calendar ([article 05](../05-noise-and-exceptions/#calendars-and-scheduled-events)). The workflow later in this article adds an event to this calendar automatically when the operator answers "planned downtime".

## Host metrics jobs

### H1. Memory utilization `mes-host-memory-pct`

**Why** (scenario 4): Memory leaks, runaway batches and cache misconfiguration lead to service slowdowns and OOM. Normal utilization differs from server to server, so a fixed threshold rarely catches them early.

**What**: `high_mean` watches for the 15-minute average staying higher than usual, and `max` watches for short peaks within 15 minutes. The official documentation also has an example with both functions in one job ([metric functions](https://www.elastic.co/docs/reference/machine-learning/ml-metric-functions)). `max` also flags low values, so a result filter removes the low range.

```json
PUT _ml/anomaly_detectors/mes-host-memory-pct
{
  "description": "[Host] Memory utilization (%, rounded integer) anomalies: sustained increase (high_mean) + short peaks (max)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "Sustained increase: high_mean(memory_used_pct) partition host.name",
        "function": "high_mean",
        "field_name": "memory_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 70 }] }
        ]
      },
      {
        "detector_description": "Short peak: max(memory_used_pct) partition host.name",
        "function": "max",
        "field_name": "memory_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 80 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "custom_settings": { "unit": "percent 0-100, rounded to integer" },
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-memory-pct",
    "indices": ["metrics-system.memory-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.memory.actual.used.pct" } }] } },
    "runtime_mappings": {
      "memory_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.memory.actual.used.pct') || doc['system.memory.actual.used.pct'].size() == 0) { return; } double v = doc['system.memory.actual.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

- When a job is created through the API, model plot is off by default ([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)). This job turns it on, but turn it off if you have many hosts. Model plot creates extra result documents for every entity ([at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)).
- The default `query_delay` is 60 to 120 seconds. For late-arriving data, see [article 02](../02-bucket-span-and-data/#late-arriving-data).

### H2. CPU utilization `mes-host-cpu-pct`

**Why**: Lot processing, schedulers and report batches have clear time-of-day patterns. Judging by "higher than usual for this time of day" reduces false positives.

**What**: `system.cpu.total.norm.pct` is the share of CPU in use, excluding Idle and IOWait, normalized by the number of cores ([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).

```json
PUT _ml/anomaly_detectors/mes-host-cpu-pct
{
  "description": "[Host] CPU utilization (%, rounded integer) anomalies: sustained increase (high_mean) + short peaks (max)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "Sustained increase: high_mean(cpu_used_pct) partition host.name",
        "function": "high_mean",
        "field_name": "cpu_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 50 }] }
        ]
      },
      {
        "detector_description": "Short peak: max(cpu_used_pct) partition host.name",
        "function": "max",
        "field_name": "cpu_used_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 80 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "custom_settings": { "unit": "percent 0-100, rounded to integer" },
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-cpu-pct",
    "indices": ["metrics-system.cpu-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.cpu.total.norm.pct" } }] } },
    "runtime_mappings": {
      "cpu_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.total.norm.pct') || doc['system.cpu.total.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.total.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

### H3. CPU iowait `mes-host-iowait-pct`

**Why** (scenario 3): On MES database servers and file-based interface servers, iowait rises before CPU utilization does.

**What**: The same structure as Elastic's prebuilt job `high_mean_cpu_iowait_ecs` ([Metricbeat prebuilt jobs](https://www.elastic.co/docs/reference/machine-learning/ootb-ml-jobs-metricbeat)). To show a percentage, it uses `system.cpu.iowait.norm.pct`, which is normalized by the number of cores.

```json
PUT _ml/anomaly_detectors/mes-host-iowait-pct
{
  "description": "[Host] CPU iowait (%, rounded integer) rising abnormally: disk I/O bottleneck",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "10m",
    "detectors": [
      {
        "detector_description": "high_mean(iowait_pct) partition host.name",
        "function": "high_mean",
        "field_name": "iowait_pct",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 10 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-iowait-pct",
    "indices": ["metrics-system.cpu-*"],
    "query": { "bool": { "filter": [{ "exists": { "field": "system.cpu.iowait.norm.pct" } }] } },
    "runtime_mappings": {
      "iowait_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.iowait.norm.pct') || doc['system.cpu.iowait.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.iowait.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

If `system.cpu.iowait.norm.pct` is not collected, switch to the script below and change the query's `exists` target to `system.cpu.iowait.pct`. Kibana also calculates iowait % as `iowait.pct ÷ number of cores` ([Host metrics](https://www.elastic.co/docs/reference/observability/observability-host-metrics)).

```java
if (!doc.containsKey('system.cpu.iowait.pct') || doc['system.cpu.iowait.pct'].size() == 0 || doc['system.cpu.cores'].size() == 0) { return; }
double v = doc['system.cpu.iowait.pct'].value / doc['system.cpu.cores'].value;
emit(Math.round(v * 100.0));
```

### H4. Disk utilization `mes-host-disk-used-pct`

**Why**: Catches disks filling up in a short time because of runaway logs, dump files or failed archiving.

**What**: The same structure as Elastic's prebuilt job `max_disk_utilization_ecs`, with a split by mount point added. A slowly rising trend can be learned by the model as the new normal, so manage capacity together with fixed threshold alerts or forecasts ([forecasting capacity trends in article 07](../07-scenarios/#forecasting-capacity-trends)).

```json
PUT _ml/anomaly_detectors/mes-host-disk-used-pct
{
  "description": "[Host] Sharp disk utilization (%, rounded integer) increase: per host and mount point",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "max(fs_used_pct) by mount_point partition host.name",
        "function": "max",
        "field_name": "fs_used_pct",
        "by_field_name": "system.filesystem.mount_point",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 75 }] }
        ]
      }
    ],
    "influencers": ["host.name", "system.filesystem.mount_point"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-disk-used-pct",
    "indices": ["metrics-system.filesystem-*"],
    "query": {
      "bool": {
        "filter": [{ "exists": { "field": "system.filesystem.used.pct" } }],
        "must_not": [{ "terms": { "system.filesystem.type": ["tmpfs", "devtmpfs", "overlay", "squashfs"] } }]
      }
    },
    "runtime_mappings": {
      "fs_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.filesystem.used.pct') || doc['system.filesystem.used.pct'].size() == 0) { return; } double v = doc['system.filesystem.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

### H5. A machine that differs from its peers `mes-host-peer-outlier`

**Why** (scenario 4): When one of several load-balanced AP servers or identical line PCs behaves differently, a configuration difference, skewed sessions or a problem with a particular equipment interface is the likely cause. A per-host baseline learns "a machine that always runs high" as normal, and this job fills that gap.

**What**: Population analysis compares each server with the typical behavior of servers in the same role. Use it when each role has 10 or more machines ([article 01](../01-job-design/#partition-by-over)).

```json
PUT _ml/anomaly_detectors/mes-host-peer-outlier
{
  "description": "[Host] Machines with abnormal CPU/memory compared with servers in the same role (population)",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "high_mean(cpu_used_pct) over host.name",
        "function": "high_mean",
        "field_name": "cpu_used_pct",
        "over_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 50 }] }
        ]
      },
      {
        "detector_description": "high_mean(memory_used_pct) over host.name",
        "function": "high_mean",
        "field_name": "memory_used_pct",
        "over_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 70 }] }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-peer-outlier",
    "indices": ["metrics-system.cpu-*", "metrics-system.memory-*"],
    "query": { "bool": { "filter": [{ "prefix": { "host.name": "mesap" } }] } },
    "runtime_mappings": {
      "cpu_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.cpu.total.norm.pct') || doc['system.cpu.total.norm.pct'].size() == 0) { return; } double v = doc['system.cpu.total.norm.pct'].value; emit(Math.round(v * 100.0));"
        }
      },
      "memory_used_pct": {
        "type": "long",
        "script": {
          "source": "if (!doc.containsKey('system.memory.actual.used.pct') || doc['system.memory.actual.used.pct'].size() == 0) { return; } double v = doc['system.memory.actual.used.pct'].value; emit(Math.round(v * 100.0));"
        }
      }
    },
    "query_delay": "120s"
  }
}
```

### H6. Collection gaps `mes-host-telemetry-gap`

**Why** (scenario 1): In a factory, data not arriving is often the most important signal of all. Without data, the other host jobs cannot detect anything.

**What**: `low_count` watches for sharp drops in the number of metrics documents per host ([count functions](https://www.elastic.co/docs/reference/machine-learning/ml-count-functions)). A decommissioned host can keep showing up as an anomaly for the model prune window (30 days by default) ([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)), so it is excluded with a filter list.

```json
PUT _ml/filters/mes_retired_hosts
{
  "description": "Decommissioned or long-stopped hosts (excluded from collection gap alerts)",
  "items": ["placeholder-host-01"]
}
```

```json
PUT _ml/anomaly_detectors/mes-host-telemetry-gap
{
  "description": "[Host] Collection gap: sharp drop in metrics documents per host",
  "groups": ["mes-host-metrics", "mes-all"],
  "analysis_config": {
    "bucket_span": "10m",
    "detectors": [
      {
        "detector_description": "low_count partition host.name",
        "function": "low_count",
        "partition_field_name": "host.name",
        "custom_rules": [
          { "actions": ["skip_result"], "scope": { "host.name": { "filter_id": "mes_retired_hosts", "filter_type": "include" } } }
        ]
      }
    ],
    "influencers": ["host.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-host-telemetry-gap",
    "indices": ["metrics-system.cpu-*"],
    "query": { "match_all": {} },
    "query_delay": "120s"
  }
}
```

When a host is decommissioned, add it to the filter.

```json
POST _ml/filters/mes_retired_hosts/_update
{ "add_items": ["retired-host-02"] }
```

## MES log jobs

### L1. W/E log patterns `mes-log-we-patterns`

**Why** (scenario 2): Most MES logs are repetitive messages generated by the system. "The same error pattern more often than usual" and "an error pattern never seen before" are the most useful early signs of an outage.

**What**
- Watches `high_count` (spikes) and `rare` (new or rare patterns) per category (`mlcategory`), which groups similar messages ([categorization](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-categories)).
- Like Kibana's prebuilt Logs job, it builds categories separately per module (`event.dataset`) and drops modules that do not categorize well with `stop_on_warn` ([logs_ui_categories](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/logs_ui_categories/ml), [article 07](../07-scenarios/#spikes-in-log-message-patterns)).
- Values that change every time, such as lot IDs, must be removed with `categorization_filters`, or categories multiply for no reason. The regular expressions are examples.
- The default tokenizer is built for English logs. If the logs contain other languages, such as Korean, define a `categorization_analyzer` and check the results ([limitations in article 06](../06-operations/#limitations-to-know)).
- `rare` needs a training period of at least 20 buckets ([rare functions](https://www.elastic.co/docs/reference/machine-learning/ml-rare-functions)).

```json
PUT _ml/anomaly_detectors/mes-log-we-patterns
{
  "description": "[Log] MES W/E log pattern spikes (high_count) + new/rare patterns (rare), categorization per module",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "categorization_field_name": "message",
    "categorization_filters": [
      "\\b[A-Z]{2,4}\\d{6,}\\b",
      "\\b\\d{4}-\\d{2}-\\d{2}[ T]\\d{2}:\\d{2}:\\d{2}(\\.\\d+)?\\b"
    ],
    "per_partition_categorization": { "enabled": true, "stop_on_warn": true },
    "detectors": [
      {
        "detector_description": "Pattern spike: high_count by mlcategory partition event.dataset",
        "function": "high_count",
        "by_field_name": "mlcategory",
        "partition_field_name": "event.dataset",
        "use_null": true,
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 5 }] }
        ]
      },
      {
        "detector_description": "New/rare pattern: rare by mlcategory partition event.dataset",
        "function": "rare",
        "by_field_name": "mlcategory",
        "partition_field_name": "event.dataset",
        "use_null": true
      }
    ],
    "influencers": ["mlcategory", "service.name", "host.name", "trace.id"]
  },
  "analysis_limits": { "model_memory_limit": "256mb", "categorization_examples_limit": 4 },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_index_name": "mes-log-we-patterns",
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-we-patterns",
    "indices": ["logs-mes-*"],
    "query": { "bool": { "filter": [{ "terms": { "log.level": ["W", "E"] } }] } },
    "query_delay": "120s",
    "delayed_data_check_config": { "enabled": true }
  }
}
```

### L2. Log volume per service and level `mes-log-rate-by-level`

**Why**: Log volume itself tells you about health. A sharp drop in INFO means processing has stopped, zero logs from a service means the process is down, and a growing share of ERROR means quality is degrading.

**What**: Only counts are needed, so the data is pre-aggregated with a composite aggregation ([aggregations](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation), [article 02](../02-bucket-span-and-data/#sparse-data-and-aggregated-input)). A drop in W/E levels is good news, so they are excluded from drop detection. The `frequency` of a datafeed with aggregated input must be divisible by the date_histogram interval ([create job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job)).

```json
PUT _ml/filters/mes_warn_error_levels
{
  "description": "W/E levels: excluded from log volume drop alerts",
  "items": ["W", "E"]
}
```

```json
PUT _ml/anomaly_detectors/mes-log-rate-by-level
{
  "description": "[Log] Log volume spikes (high_count) / drops (low_count) per service and level",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "Spike: high_count by log.level partition service.name",
        "function": "high_count",
        "by_field_name": "log.level",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "Drop: low_count by log.level partition service.name (W/E excluded)",
        "function": "low_count",
        "by_field_name": "log.level",
        "partition_field_name": "service.name",
        "custom_rules": [
          { "actions": ["skip_result"], "scope": { "log.level": { "filter_id": "mes_warn_error_levels", "filter_type": "include" } } }
        ]
      }
    ],
    "influencers": ["service.name", "log.level"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-rate-by-level",
    "indices": ["logs-mes-*"],
    "query": { "match_all": {} },
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 1000,
          "sources": [
            { "time_bucket": { "date_histogram": { "field": "@timestamp", "fixed_interval": "15m", "time_zone": "UTC" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "log.level": { "terms": { "field": "log.level" } } }
          ]
        },
        "aggregations": {
          "@timestamp": { "max": { "field": "@timestamp" } }
        }
      }
    },
    "frequency": "15m",
    "chunking_config": { "mode": "manual", "time_span": "1d" },
    "query_delay": "120s"
  }
}
```

### L3. Key INFO messages stopping `mes-log-heartbeat-drop`

A collection delay can hide Track-out messages while the line keeps running. Compare the MES production ledger, equipment messages and host telemetry (H6) for the same 15 minutes. If the ledger still shows new completions, hold the restart and check log delivery first.

This `low_count` detector counts both message types together for each machine. Continued heartbeats can mask a loss of Track-out messages. Use separate jobs if each stream must be checked independently.

```json
PUT _ml/anomaly_detectors/mes-log-heartbeat-drop
{
  "description": "[Log] Key INFO messages (Track-out completed and others) dropping or stopping per equipment",
  "groups": ["mes-logs", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "detector_description": "low_count partition labels.eqp_id", "function": "low_count", "partition_field_name": "labels.eqp_id" }
    ],
    "influencers": ["labels.eqp_id", "host.name", "service.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-log-heartbeat-drop",
    "indices": ["logs-mes-*"],
    "query": {
      "bool": {
        "filter": [{ "term": { "log.level": "I" } }],
        "should": [
          { "match_phrase": { "message": "TRACK_OUT COMPLETED" } },
          { "match_phrase": { "message": "HEARTBEAT RECEIVED" } }
        ],
        "minimum_should_match": 1
      }
    },
    "query_delay": "120s"
  }
}
```

## APM jobs

### A1. Default APM job

- In Kibana **Applications**, go to **Anomaly detection** → **Create Job** → choose the environment. One job is created per environment, and it starts training on the most recent four weeks of data ([APM and ML](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)).
- Service health indicators appear only for transaction types `request` and `page-load`.
- The transaction count drop (low count) detector is included in APM jobs created from Elastic Stack 9.6 (GA). Jobs created earlier do not have it, and adding it means deleting and recreating the environment's APM job (existing results and models are lost). Closing it is not enough. After recreating it, select low transaction count under **Detector types** in each existing APM anomaly rule and save, or no alert fires. On 9.5 and earlier, or if recreating the job is hard, A2 fills the gap ([Detect low transaction counts](https://www.elastic.co/docs/solutions/observability/apm/machine-learning#apm-ml-low-transaction-count)).

### A2. Key MES transactions `mes-apm-key-tx`

**Why** (scenarios 1 and 3): Transactions tied directly to production, such as Track-in, Track-out and Lot Start, must not get lost in the service average.

**What**: Applies the four detectors of Elastic APM's prebuilt job (latency, throughput, failure rate, count drop) per transaction name ([apm_transaction](https://github.com/elastic/kibana/tree/main/x-pack/platform/plugins/shared/ml/server/models/data_recognizer/modules/apm_transaction/ml), [article 07](../07-scenarios/#four-core-apm-service-metrics)). The source is APM transaction metrics pre-aggregated per minute, and latency is in microseconds. When the number of transaction names exceeds the APM Server limit, the excess is grouped as `_other` ([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)), so first check that the key transaction names are kept as they are.

A displayed failure rate of 0% can also mean there were no known outcomes. The `bucket_script` below counts only `success` and `failure` in the denominator. In a [separate test of this formula on two Elasticsearch 9.6.0 nodes](https://github.com/Munsik/engineering-notes/tree/f95f59832597db5931dca9d899a0a9f044f76af4/labs/editorial-103/pipeline-and-outcomes), we kept the same two document IDs for line 2. Two successes gave 0%. Changing both outcomes to `unknown` still gave 0%, even though the denominator fell from two to zero. One success and one failure gave 50%. Restoring both successes gave 0% again. Both runs agreed. If neither outcome is known, report the rate as unknown and check the source records.

```json
PUT _ml/anomaly_detectors/mes-apm-key-tx
{
  "description": "[APM] Key MES transactions: latency increase, throughput change, failure rate increase, count drop",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "Latency increase (us): high_mean by transaction.name partition service.name",
        "function": "high_mean",
        "field_name": "transaction_latency",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "Throughput change (tpm): mean by transaction.name partition service.name",
        "function": "mean",
        "field_name": "transaction_throughput",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "Failure rate increase (%): high_mean by transaction.name partition service.name",
        "function": "high_mean",
        "field_name": "failed_transaction_rate",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      },
      {
        "detector_description": "Count drop: low_count by transaction.name partition service.name",
        "function": "low_count",
        "by_field_name": "transaction.name",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "transaction.name"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-key-tx",
    "indices": ["metrics-apm.transaction.1m-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "processor.event": "metric" } },
          { "term": { "metricset.name": "transaction" } },
          { "term": { "service.environment": "production" } },
          { "terms": { "transaction.name": ["TrackIn", "TrackOut", "LotStart"] } }
        ]
      }
    },
    "chunking_config": { "mode": "off" },
    "frequency": "5m",
    "query_delay": "120s",
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 5000,
          "sources": [
            { "date": { "date_histogram": { "field": "@timestamp", "fixed_interval": "60s" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "transaction.name": { "terms": { "field": "transaction.name" } } }
          ]
        },
        "aggs": {
          "@timestamp": { "max": { "field": "@timestamp" } },
          "transaction_throughput": { "rate": { "unit": "minute" } },
          "transaction_latency": { "avg": { "field": "transaction.duration.histogram" } },
          "error_count": {
            "filter": { "term": { "event.outcome": "failure" } },
            "aggs": { "actual_error_count": { "value_count": { "field": "event.outcome" } } }
          },
          "success_count": { "filter": { "term": { "event.outcome": "success" } } },
          "failed_transaction_rate": {
            "bucket_script": {
              "buckets_path": { "failure_count": "error_count>_count", "success_count": "success_count>_count" },
              "script": "if ((params.failure_count + params.success_count)==0){return 0;}else{return 100 * (params.failure_count/(params.failure_count + params.success_count));}"
            }
          }
        }
      }
    },
    "indices_options": { "ignore_unavailable": true }
  }
}
```

### A3. APM error groups `mes-apm-error-groups`

**Why** (scenario 2): Exceptions never seen before that appear right after a deployment or an equipment interface change are often the last warning before an outage.

**What**: APM errors of the same kind are grouped by `error.grouping_key` ([APM errors](https://www.elastic.co/docs/solutions/observability/apm/errors)). `high_count` watches for spikes and `rare` for error groups never seen before. With `trace.id` as an influencer, if the same trace.id also appears in L1, you know the logs and the error came from the same request.

```json
PUT _ml/anomaly_detectors/mes-apm-error-groups
{
  "description": "[APM] Error group spikes (high_count) + new/rare error groups (rare), per service",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      {
        "detector_description": "Error group spike: high_count by error.grouping_key partition service.name",
        "function": "high_count",
        "by_field_name": "error.grouping_key",
        "partition_field_name": "service.name",
        "custom_rules": [
          { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 5 }] }
        ]
      },
      {
        "detector_description": "New error group: rare by error.grouping_key partition service.name",
        "function": "rare",
        "by_field_name": "error.grouping_key",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "error.grouping_key", "host.name", "trace.id"]
  },
  "analysis_limits": { "model_memory_limit": "128mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": false },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-error-groups",
    "indices": ["logs-apm.error-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "processor.event": "error" } },
          { "term": { "service.environment": "production" } }
        ]
      }
    },
    "query_delay": "120s",
    "indices_options": { "ignore_unavailable": true }
  }
}
```

### A4. DB and external interface call latency `mes-apm-dependency-latency`

**Why** (scenario 3): MES latency often starts in downstream dependencies such as the database or the equipment interface rather than in the application.

**What**: APM aggregates call counts and total response time per call destination of each service, per minute ([APM metrics](https://www.elastic.co/docs/solutions/observability/apm/metrics)). The job calculates average call latency (ms) from these and analyzes it.

```json
PUT _ml/anomaly_detectors/mes-apm-dependency-latency
{
  "description": "[APM] Average call latency (ms) increase for downstream dependencies (DB, external interfaces) per service",
  "groups": ["mes-apm", "mes-all"],
  "analysis_config": {
    "bucket_span": "15m",
    "summary_count_field_name": "doc_count",
    "detectors": [
      {
        "detector_description": "high_mean(dependency_latency_ms) by destination resource partition service.name",
        "function": "high_mean",
        "field_name": "dependency_latency_ms",
        "by_field_name": "span.destination.service.resource",
        "partition_field_name": "service.name"
      }
    ],
    "influencers": ["service.name", "span.destination.service.resource"]
  },
  "analysis_limits": { "model_memory_limit": "64mb" },
  "data_description": { "time_field": "@timestamp" },
  "model_plot_config": { "enabled": true, "annotations_enabled": true },
  "results_retention_days": 60,
  "datafeed_config": {
    "datafeed_id": "datafeed-mes-apm-dependency-latency",
    "indices": ["metrics-apm.service_destination.1m-*"],
    "query": {
      "bool": {
        "filter": [
          { "term": { "metricset.name": "service_destination" } },
          { "term": { "service.environment": "production" } }
        ]
      }
    },
    "chunking_config": { "mode": "off" },
    "frequency": "5m",
    "query_delay": "120s",
    "aggregations": {
      "buckets": {
        "composite": {
          "size": 5000,
          "sources": [
            { "date": { "date_histogram": { "field": "@timestamp", "fixed_interval": "60s" } } },
            { "service.name": { "terms": { "field": "service.name" } } },
            { "span.destination.service.resource": { "terms": { "field": "span.destination.service.resource" } } }
          ]
        },
        "aggs": {
          "@timestamp": { "max": { "field": "@timestamp" } },
          "dest_sum_us": { "sum": { "field": "span.destination.service.response_time.sum.us" } },
          "dest_count": { "sum": { "field": "span.destination.service.response_time.count" } },
          "dependency_latency_ms": {
            "bucket_script": {
              "buckets_path": { "s": "dest_sum_us", "c": "dest_count" },
              "script": "if (params.c == 0) { return 0; } return params.s / params.c / 1000.0;"
            }
          }
        }
      }
    },
    "indices_options": { "ignore_unavailable": true }
  }
}
```

## Correlation and root cause

### Simultaneous anomalies across areas: overall score

The overall buckets API averages the top `top_n` of each job's highest bucket scores. With `top_n: 2`, the score is high only when two or more areas are unusual at the same time ([overall buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets), [article 06](../06-operations/#viewing-split-jobs-together)). The workflow later in this article also uses this value as evidence for the AI analysis.

```json
POST _ml/anomaly_detectors/mes-all/results/overall_buckets
{
  "top_n": 2,
  "bucket_span": "15m",
  "overall_score": 50,
  "exclude_interim": true,
  "start": "2026-11-17T00:00:00+09:00"
}
```

### From an anomaly to raw logs and transactions

You can attach custom URLs to each entry in the anomaly list. A URL can include the anomaly time range (`$earliest$`, `$latest$`), the analyzed values, influencer values and the log category (`$mlcategoryterms$`). For anomalies without a meaningful influencer, URLs that use influencer values do not work ([custom URLs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)), so link ① uses the log category or the service and error group. It does not require `trace.id`. Use link ② only when the record includes that influencer. Replace `<LOG_DATA_VIEW_ID>` and `<APM_ERROR_DATA_VIEW_ID>` with the correct data view IDs. In Kibana, test both links as the investigating user. Check the time range, substituted values and access to the target data before treating an empty result as evidence.

```json
POST _ml/anomaly_detectors/mes-log-we-patterns/_update
{
  "custom_settings": {
    "custom_urls": [
      {
        "url_name": "① Raw logs for this pattern (no trace ID required)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<LOG_DATA_VIEW_ID>',query:(language:lucene,query:'$mlcategoryterms$'))"
      },
      {
        "url_name": "② Logs for the selected trace (when there is a trace.id influencer)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<LOG_DATA_VIEW_ID>',query:(language:kuery,query:'trace.id:\"$trace.id$\"'))"
      }
    ]
  }
}
```

```json
POST _ml/anomaly_detectors/mes-apm-error-groups/_update
{
  "custom_settings": {
    "custom_urls": [
      {
        "url_name": "① APM error group details (no trace ID required)",
        "time_range": "auto",
        "url_value": "apm/services/$service.name$/errors/$error.grouping_key$?rangeFrom=$earliest$&rangeTo=$latest$"
      },
      {
        "url_name": "② Error documents for the selected trace (when there is a trace.id influencer)",
        "time_range": "auto",
        "url_value": "discover#/?_g=(time:(from:'$earliest$',mode:absolute,to:'$latest$'))&_a=(index:'<APM_ERROR_DATA_VIEW_ID>',query:(language:kuery,query:'trace.id:\"$trace.id$\"'))"
      }
    ]
  }
}
```

### Finding trace.id values in the anomaly period

Even for jobs that do not use trace.id as an influencer, once the anomaly period is known, you can find trace.id values directly in the source data. Run these in ES|QL mode in Discover. When A2 reports a latency anomaly, find the slowest requests in that period.

```sql
FROM traces-apm*
| WHERE @timestamp >= "2026-11-24T10:00:00+09:00" AND @timestamp < "2026-11-24T10:15:00+09:00"
| WHERE service.name == "mes-core" AND transaction.name == "TrackOut"
| SORT transaction.duration.us DESC
| KEEP @timestamp, trace.id, transaction.id, transaction.duration.us, event.outcome, host.name
| LIMIT 20
```

When L2 reports a log volume anomaly, find the traces that produced the most logs. If the logs are concentrated in the top one or two, it is a problem with specific requests. If they are spread evenly, treat it as a broad outage.

```sql
FROM logs-mes-*
| WHERE @timestamp >= "2026-11-24T10:00:00+09:00" AND @timestamp < "2026-11-24T10:15:00+09:00"
| WHERE service.name == "mes-core" AND log.level IN ("W", "E")
| STATS events = COUNT(*) BY trace.id
| SORT events DESC
| LIMIT 20
```

### Check whether the same trace.id shows up in several jobs

Influencer results are stored in the results index as field names and values. Look for a `trace.id` that appears in several jobs at the same time. Compare the spans in that trace in time order to investigate where the delay began. `.ml-anomalies-*` is a system index, so check your read privileges.

```json
GET .ml-anomalies-*/_search
{
  "size": 50,
  "sort": [{ "influencer_score": "desc" }],
  "query": {
    "bool": {
      "filter": [
        { "term": { "result_type": "influencer" } },
        { "term": { "influencer_field_name": "trace.id" } },
        { "range": { "influencer_score": { "gte": 50 } } },
        { "range": { "timestamp": { "gte": "now-24h" } } }
      ]
    }
  },
  "_source": ["job_id", "timestamp", "influencer_field_value", "influencer_score"]
}
```

## From alert to Workflow: AI analysis and human judgment

Someone who gets an alert at 3 a.m. wants to know three things first. Is the line affected right now? What are the likely causes? What do I need to decide right now? Elastic Workflows prepares these three answers before the alert reaches a person. Workflows are defined in YAML inside Kibana and called as an alert rule action ([Workflows](https://www.elastic.co/docs/explore-analyze/workflows)).

### Overall flow

```mermaid
sequenceDiagram
  autonumber
  participant R as AD rule
  participant W as Workflow
  participant E as Elasticsearch
  participant L as LLM
  participant C as Cases
  participant S as Slack
  actor H as On-call operator
  R->>W: 1 alert (event.alerts[0])
  W->>W: resolve: extract only needed fields
  W->>E: top records, overall buckets, trace.id candidates, W/E logs
  E-->>W: evidence
  W->>L: ai.prompt (evidence + JSON Schema)
  L-->>W: category, summary, evidence
  W->>C: create Case, attach alert, record AI analysis
  alt planned_or_benign or single_request
    W->>S: informational message for single_request only
  else service_degradation, line_stop_risk, needs_review
    W->>S: decision request with link to the run
    W->>W: waitForInput (up to 4h)
    H->>W: choose escalate, monitor, false_positive or planned_maintenance
    W->>C: record decision
    opt planned_maintenance
      W->>E: add event to ML calendar
    end
    opt escalate and line_stop_risk
      W->>W: waitForApproval (up to 1h, inside Kibana only)
      H->>W: approve
      W->>W: call action API (http)
    end
  end
```

| Stage | What happens | What it uses |
| --- | --- | --- |
| 1. Detect | The anomaly detection rule evaluates anomalies in the `mes-all` group and creates an alert. | Anomaly detection rule |
| 2. Call | The rule action runs the workflow. The alert document is passed as `event.alerts`. | Run Workflow action, `type: alert` trigger |
| 3. Collect evidence | Extracts only the needed fields and collects top records for the same period, the overall score, trace.id candidates and W/E log counts per service. | `data.set`, `elasticsearch.search`, `elasticsearch.request`, `elasticsearch.esql.query` |
| 4. First-pass AI analysis | Classifies the impact using only the evidence, and produces a summary, evidence and recommended action as JSON. On failure, falls back to `needs_review`. | `ai.prompt`, `data.set` |
| 5. Record | Opens a Case and attaches the alert and the AI analysis. | `cases.createCase`, `cases.addAlerts`, `cases.addComment` |
| 6. Branch | Decides whether to call a person based on the AI classification. | `switch`, `slack` |
| 7. Human judgment | Waits until the on-call operator picks one of four options and leaves a note. | `waitForInput` |
| 8. Follow-up | Escalates, adds an ML calendar event, or runs an action after approval. | `if`, `elasticsearch.request`, `waitForApproval`, `http` |
| 9. Audit record | Records in the Case who decided what, and whether it matched the AI classification. | `cases.addComment` |

The flow follows a few principles.

- AI helps people decide. People make the decision. The situations the official documentation names for human-in-the-loop (HITL) are actions with real impact, unclear AI classifications and escalation points ([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)).
- AI only gets the evidence the workflow collected. If there is no evidence, it is told to say "no evidence".
- When the operator chooses planned downtime, the workflow [adds a calendar event](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events). With the defaults used here, the job skips model updates during the event and [writes bucket results with a score of zero](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-ad-run-jobs). Earlier results stay unchanged.

### Feature status

| Feature | Elastic Stack | Elastic Cloud Serverless | Source |
| --- | --- | --- | --- |
| Workflows, alert trigger, workflow settings | Preview in 9.3, GA from 9.4 | GA | [Workflows](https://www.elastic.co/docs/explore-analyze/workflows), [Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers) |
| `ai.prompt`, `ai.agent` | Preview in 9.3, GA from 9.4 | GA | [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) |
| `ai.classify`, `ai.summarize` | GA from 9.4 | GA | [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps) |
| `waitForInput` | GA from 9.4. The step's `timeout` and `channels` are preview from 9.5 | GA (`timeout` and `channels` are preview) | [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input) |
| `waitForApproval` | Preview from 9.5 | Preview | [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval) |
| HITL external channels (Slack response links) | Preview from 9.5 | Preview | [Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop) |
| Concurrency `queue` strategy | GA from 9.5 | GA | [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings) |
| `workflows.failed` trigger | Preview in 9.4, GA from 9.5 | GA | [Event-driven triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/event-driven-triggers) |

| Item | 9.4 | 9.5 and later |
| --- | --- | --- |
| Default timeout of wait steps | `waitForInput` has no default timeout. Limit it with `settings.timeout`. | `waitForInput` 72 hours, `waitForApproval` 24 hours. Without a response, the step fails. |
| `waitForInput` response path | `steps.review.output.decision` | `steps.review.output.response.decision`, responder in `output.respondedBy` |
| Liquid in top-level fields of AI steps (`connector-id` and others) | Not evaluated, so write the value directly. | Evaluated. |
| Model used when `connector-id` is omitted | The default AI connector | The model set per step in Feature Settings, otherwise the default AI connector |

On 9.4, drop `.response` from the `waitForInput` response path and replace `waitForApproval` with `waitForInput` (a single approval boolean).
From 9.5, the Generative AI connector is marked as deprecated. Even so, `ai.prompt`, `ai.classify` and `ai.summarize` still take only `connector-id`. Only `ai.agent` takes an inference endpoint (`inference-id`) ([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). What you can use of Workflows and ML depends on your subscription level ([Elastic subscriptions](https://www.elastic.co/subscriptions)).

### Step 1: Anomaly detection rule

The rule settings themselves are covered in [alert design in article 06](../06-operations/#alert-design). Only the values to decide for this flow are listed here.

| Setting | Value | Why |
| --- | --- | --- |
| Target jobs | Group `mes-all` | One workflow receives and classifies anomalies regardless of area. To handle areas differently, split rules by group. |
| Result type | Bucket | A summary of "is this time period unusual?", which suits an alert threshold. |
| Severity | Start at 75 | After at least four weeks of training, adjust by looking at the scores of anomalies that turned out to matter. |
| Check interval | Close to the bucket span (15m) | Same as the recommendation in [article 06](../06-operations/#anomaly-detection-rule). |
| Action | Workflows → `mfg-anomaly-triage` | Declaring a `type: alert` trigger alone does not run the workflow. You must choose Workflows under the rule's Actions ([Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)). Only enabled workflows can be selected. |
| Action frequency, status | Run per alert, new only | Keeps the workflow from running again and again while the same anomaly continues. Attaching a separate workflow to the recovered status lets you send recovery notifications. |

The alert document created by the anomaly detection rule contains the following fields ([register_anomaly_detection_alert_type.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/ml/server/lib/alerts/register_anomaly_detection_alert_type.ts), [alerts.ts](https://github.com/elastic/kibana/blob/main/x-pack/platform/plugins/shared/ml/common/constants/alerts.ts)).

| Field | Contents |
| --- | --- |
| `kibana.alert.job_id` | The job with the anomaly |
| `kibana.alert.anomaly_score` | Score history (array) |
| `kibana.alert.anomaly_timestamp` | Time of the anomalous bucket |
| `kibana.alert.is_interim` | Whether it is an interim result |
| `kibana.alert.top_records` | Top records: `partition_field_value`, `by_field_value`, `function`, `actual`, `typical`, `record_score` and more |
| `kibana.alert.top_influencers` | Top influencers: `influencer_field_name`, `influencer_field_value`, `influencer_score` |
| `kibana.alert.reason`, `kibana.alert.url` | Human-readable description, link to Anomaly Explorer |

In a workflow, read these values with dot notation, as in `event.alerts[0].kibana.alert.job_id`. Elastic's observability examples do the same ([RCA example](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis), [elastic/workflows](https://github.com/elastic/workflows)). If you open the alert trigger in the workflow editor, you can see the actual payload and copy field paths from it, so take the paths from there the first time.

The source code shows that this rule reports only one alert per run and puts the lists of top records and influencers inside it. So it does not fit a design that expects a separate alert per entity, such as "one alert per host". The workflow in this article takes one alert as its starting point and looks up related anomalies in the results index again.

### Step 2: Workflow basics

The full YAML is in [`labs/anomaly-detection/manufacturing/mfg-anomaly-triage.yaml`](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/anomaly-detection/manufacturing).

```yaml
name: mfg-anomaly-triage
description: >-
  Receives a production network anomaly detection alert, collects related anomalies
  from the same period, classifies the impact with AI, then gets an operator's
  decision and carries out follow-up actions.
enabled: true
tags: ["anomaly-detection", "aiops", "manufacturing", "hitl"]

consts:
  results_index: ".ml-anomalies-*"
  job_group: "mes-all"
  calendar_id: "mes-planned-downtime"
  log_index: "logs-mes-*"

settings:
  # Overall limit, including the waitForInput (4h) and waitForApproval (1h) waits.
  timeout: "8h"

triggers:
  - type: alert

steps:
```

- `settings.timeout` is the limit for the whole workflow and includes time spent waiting in `waitForInput` ([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). It is set to 8h, comfortably more than 4h for the decision plus 1h for approval.
- Up to 9.4, Liquid is not evaluated in the `connector-id` of AI steps ([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). So the connector ID is written directly in each step instead of in `consts`.

#### Permissions

| Check | Details |
| --- | --- |
| Whose privileges it runs with | A workflow run by an alert runs with the privileges of **the user who last saved the rule** ([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)). |
| Required privileges | Read on `.ml-anomalies-*` and `logs-mes-*`, ML calendar changes (`manage_ml`), Cases (Observability), Workflows, and the connectors used |
| API key | `elasticsearch.*` and `kibana.*` steps share one stored API key. Connector steps reach external systems with the credentials stored in the connector. |
| When privileges change | Disabling the user or changing roles does not update the stored key automatically. Save the rule or workflow again, or turn Enabled off and on, to refresh the key. |

That is why I recommend saving the rule and the workflow with a service account rather than a personal account. Then the automation does not quietly break when the owner changes.

#### Execution unit and size

- Set the rule action to run per alert. When one run handles one anomaly, AI analysis, Case and approval line up one to one.
- Alert documents carry a lot of `kibana.*` metadata, such as rule parameters, so they are bigger than you might expect. Workflows have a size limit on each step's output (`max-step-size`), and a step that exceeds it fails ([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). So the first step (`resolve`) extracts only the needed fields, and later steps and the AI prompt use only those values instead of the whole alert. The execution record also gets smaller.

#### Concurrency

`settings.concurrency` limits concurrent runs with the same key, and handles overflow with `queue` (from 9.5), `drop` or `cancel-in-progress` ([Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)). This workflow does not set it. The official documentation does not say how runs waiting for a human response count toward concurrency, so with a limit in place, a pending decision could delay or drop the next alert. Duplicate runs are prevented by the rule's action status (new only). If the same job alerts repeatedly at short intervals, consider a separate short workflow without human judgment, and put a concurrency limit only on that one.

#### Kibana Task Manager

Workflows run in Kibana Task Manager. On self-managed clusters with many alert rules and other tasks, a busy Task Manager can delay the start of workflows. If step durations on the run screen look normal but the start is late, check the [Task Manager health API](https://www.elastic.co/docs/deploy-manage/monitor/kibana-task-manager-health-monitoring) (`GET api/task_manager/_health`) first.

### Step 3: Extract only the values you need from the alert and collect evidence

```yaml
  # -------------------------------------------------------------------------
  # Step 3: Extract only the needed values from the alert and collect evidence
  # -------------------------------------------------------------------------
  - name: resolve
    type: data.set
    with:
      job_id: "{{ event.alerts[0].kibana.alert.job_id | default: 'unknown' }}"
      anomaly_time: "{{ event.alerts[0].kibana.alert.anomaly_timestamp | default: event.alerts[0].kibana.alert.start }}"
      reason: "{{ event.alerts[0].kibana.alert.reason | default: '' }}"
      explorer_url: "{{ event.alerts[0].kibana.alert.url | default: '' }}"
      top_records: "${{ event.alerts[0].kibana.alert.top_records }}"
      top_influencers: "${{ event.alerts[0].kibana.alert.top_influencers }}"
      window_start: "{{ 'now' | date: '%s' | minus: 7200 | date: '%Y-%m-%dT%H:%M:%S' }}.000Z"
      execution_url: "{{ kibanaUrl }}/app/workflows/{{ workflow.id }}?executionId={{ execution.id }}&tab=executions"

  - name: related_records
    type: elasticsearch.search
    with:
      index: "{{ consts.results_index }}"
      size: 20
      sort:
        - record_score: desc
      _source:
        - job_id
        - timestamp
        - record_score
        - function
        - field_name
        - partition_field_value
        - by_field_value
        - over_field_value
        - actual
        - typical
      query:
        bool:
          filter:
            - term:
                result_type: record
            - range:
                record_score:
                  gte: 25
            - range:
                timestamp:
                  gte: "now-2h"

  - name: cross_domain
    type: elasticsearch.request
    with:
      method: POST
      path: "/_ml/anomaly_detectors/{{ consts.job_group }}/results/overall_buckets"
      body:
        top_n: 2
        bucket_span: "15m"
        overall_score: 50
        exclude_interim: true
        start: "{{ steps.resolve.output.window_start }}"

  - name: trace_candidates
    type: elasticsearch.search
    with:
      index: "{{ consts.results_index }}"
      size: 10
      sort:
        - influencer_score: desc
      _source:
        - job_id
        - timestamp
        - influencer_field_value
        - influencer_score
      query:
        bool:
          filter:
            - term:
                result_type: influencer
            - term:
                influencer_field_name: trace.id
            - range:
                influencer_score:
                  gte: 50
            - range:
                timestamp:
                  gte: "now-2h"

  - name: log_evidence
    type: elasticsearch.esql.query
    on-failure:
      continue: true
    with:
      format: json
      query: |
        FROM {{ consts.log_index }}
        | WHERE @timestamp >= NOW() - 30 minutes AND log.level IN ("W", "E")
        | STATS events = COUNT(*) BY service.name, log.level
        | SORT events DESC
        | LIMIT 20
```

- `top_records` and `top_influencers` are read with `${{ }}` so the arrays pass through as arrays. `{{ }}` always produces a string, while `${{ }}` keeps arrays, objects and numbers as they are ([Templating](https://www.elastic.co/docs/explore-analyze/workflows/templating)).
- The time range for searching the results index uses Elasticsearch date math (`now-2h`). For the overall buckets API's `start`, an ISO 8601 string is built with Liquid. This format follows Elastic's own workflow examples ([run rules on demand example](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/security/manage-detection-rules/run-rules-on-demand)).
- `execution_url` links to the run screen of the workflow that is currently running. `waitForInput` does not send a notification by itself, so this link goes into the Slack message to show where to respond. The link format follows the official example ([AI-driven alert triage](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/security/automate-security-operations/ai-driven-alert-triage)). If you are not in the default space, add the space path, as in `{{ kibanaUrl }}/s/{{ workflow.spaceId }}/app/...`.
- The log evidence step has `on-failure: continue`, because a missing log index or an unmapped field must not stop the whole analysis ([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).

### Step 4: First-pass AI analysis

```yaml
  # -------------------------------------------------------------------------
  # Step 4: First-pass AI analysis (structured output). The flow continues even if it fails.
  # -------------------------------------------------------------------------
  - name: triage
    type: ai.prompt
    connector-id: mfg-llm
    timeout: "2m"
    on-failure:
      retry:
        max-attempts: 2
        delay: "10s"
      continue: true
    with:
      temperature: 0.1
      systemPrompt: |
        You are an SRE analyst supporting operations of a manufacturing production network (MES, equipment interfaces, databases).
        Use only the evidence given below. Do not guess anything that is not in the evidence; write "no evidence" instead.
        People make the decision. Your job is to lay out the evidence and options needed to decide.
      prompt: |
        ## Alert
        Reason: {{ steps.resolve.output.reason }}
        Job: {{ steps.resolve.output.job_id }}
        Anomaly time: {{ steps.resolve.output.anomaly_time }}
        Top records: {{ steps.resolve.output.top_records | json }}
        Top influencers: {{ steps.resolve.output.top_influencers | json }}

        ## Top anomaly records in the last 2 hours (record_score 25 or higher)
        {{ steps.related_records.output.hits.hits | json }}

        ## Cross-area score (overall buckets, top_n=2, 50 or higher)
        {{ steps.cross_domain.output | json }}

        ## Candidate causing traces (trace.id influencer, 50 or higher)
        {{ steps.trace_candidates.output.hits.hits | json }}

        ## W/E log counts per service in the last 30 minutes
        {{ steps.log_evidence.output | json }}

        Based on the evidence above, determine the following.
        - category: scope of impact
          - planned_or_benign: planned work or a change with no operational meaning
          - single_request: a problem concentrated in one request (trace)
          - service_degradation: degradation at the service or dependency level
          - line_stop_risk: risk of a line stop, such as a sharp drop in production transactions or equipment messages stopping
          - needs_review: evidence is insufficient or conflicting
        - summary: one or two sentence summary
        - suspected_cause: the most likely cause
        - evidence: the evidence used (including job, entity, time and values)
        - affected_entities: affected services, hosts, equipment and trace.id values
        - recommended_actions: next actions a person can choose from
        - confidence: low, medium, high
      schema:
        type: object
        properties:
          category:
            type: string
            enum: ["planned_or_benign", "single_request", "service_degradation", "line_stop_risk", "needs_review"]
          summary:
            type: string
          suspected_cause:
            type: string
          evidence:
            type: array
            items:
              type: string
          affected_entities:
            type: array
            items:
              type: string
          recommended_actions:
            type: array
            items:
              type: string
          confidence:
            type: string
            enum: ["low", "medium", "high"]
        required: ["category", "summary", "evidence", "confidence"]

  # If the AI step failed, fall back to needs_review so a person looks at it.
  - name: decide
    type: data.set
    with:
      category: "{{ steps.triage.output.content.category | default: 'needs_review' }}"
      confidence: "{{ steps.triage.output.content.confidence | default: 'low' }}"
      summary: "{{ steps.triage.output.content.summary | default: steps.resolve.output.reason }}"
      suspected_cause: "{{ steps.triage.output.content.suspected_cause | default: 'no evidence' }}"
      ai_failed: "{% if steps.triage.error %}true{% else %}false{% endif %}"
```

- When `ai.prompt` gets a JSON Schema, the result comes out as `steps.triage.output.content.<field>` ([AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)). That is what lets the later `switch` branch on `category`.
- `category` is constrained to an enum with `needs_review` in it, so the model has somewhere to go when it is unsure. If you only need classification, `ai.classify` with `fallbackCategory` is another option, and the official documentation recommends always setting `fallbackCategory` in production.
- The AI step has a `timeout` and retries, and if it still fails, `continue: true` moves on. The very next step, `decide`, checks `steps.triage.error` and sets the classification to `needs_review`, so even during an AI outage, a Case is created and handed to a person ([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).
- Data in the prompt is sent to the connected LLM. Use a model and connector approved by your organization, and if the logs contain personal or business information, pass even fewer fields from the workflow.

| AI approach | Pros | Cons | In this article |
| --- | --- | --- | --- |
| `ai.classify` | Fast, simple classification only. `fallbackCategory` always gives a usable result | Summary and evidence need separate handling | Alternative if only classification is needed |
| `ai.prompt` + schema | Classification, summary, evidence and recommended actions in one fixed format | The workflow must collect the evidence itself | Chosen |
| `ai.agent` | The agent queries more data with tools and investigates in depth | The path differs on every run, so time and cost are less predictable | Extension once classification is stable ([RCA example](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)) |

### Step 5: Record a Case

```yaml
  # -------------------------------------------------------------------------
  # Step 5: Record a Case
  # -------------------------------------------------------------------------
  - name: create_case
    type: cases.createCase
    with:
      title: "[Production network anomaly] {{ steps.decide.output.summary | truncate: 80 }}"
      description: |
        {{ steps.resolve.output.reason }}

        - AI classification: {{ steps.decide.output.category }} (confidence {{ steps.decide.output.confidence }})
        - Suspected cause: {{ steps.decide.output.suspected_cause }}
        - Anomaly Explorer: {{ steps.resolve.output.explorer_url }}
        - Workflow run: {{ steps.resolve.output.execution_url }}
      owner: observability
      severity: "{% if steps.decide.output.category == 'line_stop_risk' %}critical{% elsif steps.decide.output.category == 'service_degradation' %}high{% else %}medium{% endif %}"
      tags: ["anomaly-detection", "ai-triage", "{{ steps.decide.output.category }}"]

  - name: attach_alert
    type: cases.addAlerts
    with:
      case_id: "{{ steps.create_case.output.case.id }}"
      alerts:
        - alertId: "{{ event.alerts[0]._id }}"
          index: "{{ event.alerts[0]._index }}"
          rule:
            id: "{{ event.rule.id }}"
            name: "{{ event.rule.name }}"

  - name: add_analysis
    type: cases.addComment
    with:
      case_id: "{{ steps.create_case.output.case.id }}"
      comment: |
        {% if steps.decide.output.ai_failed == 'true' %}
        ## First-pass AI analysis failed
        The AI step failed, so this was classified as needs_review. Please check the evidence directly in Anomaly Explorer.
        {% else %}
        ## First-pass AI analysis ({{ steps.decide.output.category }}, confidence {{ steps.decide.output.confidence }})

        {{ steps.decide.output.summary }}

        **Evidence**
        {% for e in steps.triage.output.content.evidence %}
        - {{ e }}
        {% endfor %}

        **Affected entities**
        {% for a in steps.triage.output.content.affected_entities %}
        - {{ a }}
        {% endfor %}

        **Recommended actions**
        {% for r in steps.triage.output.content.recommended_actions %}
        - {{ r }}
        {% endfor %}
        {% endif %}

        _The AI analysis only organizes the evidence. Actions run after the operator decides._
```

- Parameters of `cases.*` steps are snake_case, as in `case_id` ([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)). Observability Cases are opened with `owner: observability` ([RCA example](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)).
- With the AI classification in the Case tags, you can later compare it with human decisions and measure how far the AI classification can be trusted.

### Steps 6 to 9: Branching, human judgment, follow-up

```mermaid
flowchart TD
  D{"AI classification<br/>steps.decide.output.category"}
  D -->|planned_or_benign| B1["Record in the Case only"]
  D -->|single_request| B2["Informational Slack message<br/>no on-call page"]
  D -->|"service_degradation<br/>line_stop_risk<br/>needs_review"| N["Slack decision request<br/>with link to the run"]
  N --> WI["waitForInput<br/>timeout 4h"]
  WI -->|no response| F["step fails<br/>reported via workflows.failed"]
  WI --> REC["Record decision in the Case"]
  REC --> X{"decision"}
  X -->|monitor| M["Record only"]
  X -->|false_positive| FP["Record, review custom rules<br/>in the weekly review"]
  X -->|planned_maintenance| CAL["Add ML calendar event<br/>from now until the end time"]
  X -->|escalate| ESC["Escalation notification"]
  ESC --> L{"line_stop_risk?"}
  L -->|No| END["End"]
  L -->|Yes| AP["waitForApproval<br/>timeout 1h, inside Kibana only"]
  AP -->|rejected| END
  AP -->|approved| OPS["Call action API<br/>record in the Case"]
```

```yaml
  # -------------------------------------------------------------------------
  # Steps 6 to 9: Branching, human judgment, follow-up
  # -------------------------------------------------------------------------
  - name: route
    type: switch
    expression: "{{ steps.decide.output.category }}"
    cases:
      - match: planned_or_benign
        steps:
          - name: note_benign
            type: cases.addComment
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "Classified as planned work or a change with no operational meaning, so it was recorded without paging the on-call operator."
      - match: single_request
        steps:
          - name: notify_single_request
            type: slack
            connector-id: mfg-ops-slack
            with:
              message: |
                [Info] This anomaly is concentrated in a specific request. A line-wide response does not appear to be needed.
                {{ steps.decide.output.summary }}
                Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}
    default:
      - name: notify_oncall
        type: slack
        connector-id: mfg-ops-slack
        with:
          message: |
            [Decision needed] Production network anomaly: {{ steps.decide.output.category }} (confidence {{ steps.decide.output.confidence }})
            {{ steps.decide.output.summary }}
            Suspected cause: {{ steps.decide.output.suspected_cause }}
            Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}
            Decide on a response (within 4 hours): {{ steps.resolve.output.execution_url }}

      - name: review
        type: waitForInput
        timeout: 4h
        with:
          message: |
            ## Please decide on a response

            **AI classification:** {{ steps.decide.output.category }} (confidence {{ steps.decide.output.confidence }})

            **Summary:** {{ steps.decide.output.summary }}

            **Suspected cause:** {{ steps.decide.output.suspected_cause }}

            **Evidence**
            {% for e in steps.triage.output.content.evidence %}
            - {{ e }}
            {% endfor %}

            **Recommended actions**
            {% for r in steps.triage.output.content.recommended_actions %}
            - {{ r }}
            {% endfor %}
          schema:
            type: object
            properties:
              decision:
                type: string
                title: "Response decision"
                enum: ["escalate", "monitor", "false_positive", "planned_maintenance"]
              maintenance_until:
                type: string
                title: "Planned downtime end time (for planned_maintenance, e.g. 2026-12-06T20:00:00+09:00)"
              notes:
                type: string
                title: "Notes"
            required: ["decision"]

      - name: record_decision
        type: cases.addComment
        with:
          case_id: "{{ steps.create_case.output.case.id }}"
          comment: |
            **Operator decision:** {{ steps.review.output.response.decision }}
            **Notes:** {{ steps.review.output.response.notes | default: '-' }}
            **Responder:** {{ steps.review.output.respondedBy }}
            **Compared with AI classification:** {{ steps.decide.output.category }} → {{ steps.review.output.response.decision }}

      - name: on_escalate
        type: if
        condition: 'steps.review.output.response.decision : "escalate"'
        steps:
          - name: notify_escalation
            type: slack
            connector-id: mfg-ops-slack
            with:
              message: |
                [Escalation] {{ steps.decide.output.summary }}
                Decided by: {{ steps.review.output.respondedBy }}
                Case: {{ kibanaUrl }}/app/observability/cases/{{ steps.create_case.output.case.id }}

          # Only for line stop risk, get a second approval for the high-impact action.
          # No channels are set, so the approval link is never sent outside Kibana.
          - name: approve_restart
            type: waitForApproval
            if: 'steps.decide.output.category : "line_stop_risk"'
            timeout: 1h
            with:
              message: |
                ## Restart the equipment interface adapter?

                {{ steps.decide.output.summary }}

                Affected: {{ steps.triage.output.content.affected_entities | join: ", " }}
              approveLabel: "Restart"
              rejectLabel: "Do not restart"

          - name: restart_adapter
            type: http
            if: "steps.approve_restart.output.response.approved : true"
            connector-id: mfg-ops-api
            with:
              method: POST
              url: "https://ops-api.example.internal/eqp-adapter/restart"
              body:
                case_id: "{{ steps.create_case.output.case.id }}"
                requested_by: "{{ steps.approve_restart.output.respondedBy }}"

          - name: record_restart
            type: cases.addComment
            if: "steps.approve_restart.output.response.approved : true"
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "Requested a restart of the equipment interface adapter. Approved by: {{ steps.approve_restart.output.respondedBy }}"

      - name: on_planned_maintenance
        type: if
        condition: 'steps.review.output.response.decision : "planned_maintenance"'
        steps:
          - name: register_calendar_event
            type: elasticsearch.request
            with:
              method: POST
              path: "/_ml/calendars/{{ consts.calendar_id }}/events"
              body:
                events:
                  - description: "workflow {{ execution.id }}: {{ steps.review.output.response.notes | default: 'planned downtime' }}"
                    start_time: "{{ now | date_to_xmlschema }}"
                    end_time: "{{ steps.review.output.response.maintenance_until }}"

          - name: record_calendar
            type: cases.addComment
            with:
              case_id: "{{ steps.create_case.output.case.id }}"
              comment: "Judged to be planned downtime, so an event was added to ML calendar `{{ consts.calendar_id }}` until {{ steps.review.output.response.maintenance_until }}."
```

- Who gets notified depends on the AI classification. `planned_or_benign` and `single_request` are only recorded in the Case and nobody is woken up. Only the rest go to Slack and wait for a decision. `switch.cases` is an array, not a map ([cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)).
- The decision is collected with `waitForInput`. There are four options plus a note and an end time, so a JSON Schema form fits ([waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input)). It follows the official guidance: state what needs deciding in the first line of the message, put the evidence in the message, and keep the fields few ([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)).
- Decide where responses come from. Responses can come from the workflow run screen in Kibana, the resume API (`POST /api/workflows/executions/{executionId}/resume`), and from 9.5, Slack response links (preview). Response tokens are single-use, so even if several people click in a shared channel, only the first response counts ([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)). Here, the decision request goes out as a regular `slack` step, and the response is collected on the run screen.
- High-impact actions get a second approval. If the classification is `line_stop_risk` and the operator chooses escalate, the workflow asks again with `waitForApproval` before restarting the equipment interface adapter. A rejection still ends the step successfully, so always put an `if` condition on the step that executes the action ([waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)).
- Approval links stay inside Kibana. External channels send short-lived links that can be clicked without signing in, and the official documentation advises against using them for high-impact or hard-to-reverse actions. So the restart approval has no `channels`. To turn off external response links entirely, set `workflowsManagement.hitlExternalResume.enabled` and `workflowsExecutionEngine.hitlExternalResume.enabled` to `false` in `kibana.yml`.
- Calendar events apply only to future buckets. Results already analyzed do not change retroactively ([article 05](../05-noise-and-exceptions/#calendars-and-scheduled-events)), so the start time is now (`{{ now | date_to_xmlschema }}`, ISO 8601). The calendar events API accepts epoch milliseconds or ISO 8601 strings ([calendar events API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)).

#### When nobody responds

A run whose wait step gets no response moves through the states below. From 9.5, each step type has a default timeout, and the step fails once it passes ([Human-in-the-loop](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop), [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)).

```mermaid
stateDiagram-v2
  [*] --> running
  running --> WAITING_FOR_INPUT: waitForInput or waitForApproval
  WAITING_FOR_INPUT --> running: response (run screen, resume API, Slack link)
  WAITING_FOR_INPUT --> failed: step timeout passed
  running --> timed_out: settings.timeout passed
  running --> completed
  completed --> [*]
  failed --> [*]
  timed_out --> [*]
```

So that failed runs are not missed, add one more short workflow that uses the `workflows.failed` trigger and notifies the on-call channel. The trigger fires when a run ends in the `failed` state and runs with the same privileges as the failed workflow ([Event-driven triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/event-driven-triggers)). A run that exceeds `settings.timeout` ends as `timed_out`, not `failed`, so this trigger does not catch it. That is why the overall timeout is set comfortably above the sum of the step timeouts: without a response, the step timeout makes the run `failed` first ([Anatomy of a workflow](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/anatomy)). The privilege rules are described in [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization).

```yaml
# Notify the on-call channel when mfg-anomaly-triage ends in the failed state.
# Basis: the workflows.failed trigger is GA from Elastic Stack 9.5 (preview in 9.4)
name: mfg-workflow-failure-alert
description: Notifies the on-call channel when the production network anomaly analysis workflow fails.
enabled: true
tags: ["anomaly-detection", "aiops", "manufacturing", "error-handler"]

triggers:
  - type: workflows.failed
    on:
      condition: "event.workflow.name : 'mfg-anomaly-triage'"

steps:
  - name: notify_failure
    type: slack
    connector-id: mfg-ops-slack
    with:
      message: |
        [Workflow failed] {{ event.workflow.name }}
        Failed step: {{ event.error.stepName }}
        Error: {{ event.error.message }}
        Run: {{ kibanaUrl }}/app/workflows/{{ event.workflow.id }}?executionId={{ event.execution.id }}&tab=executions
```

### Extending it

| Extension | How |
| --- | --- |
| Deeper root cause analysis | Call an Elastic Agent Builder agent with `ai.agent` instead of `ai.prompt`. The official documentation has an example that keeps the conversation with `create-conversation: true` and links it in the Case ([RCA example](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)). From 9.5, `connector-id` on `ai.agent` is deprecated, so use `inference-id`. |
| Routing by owner | Add a `switch` on the job or influencer values to route to separate channels for DB, equipment interfaces and AP. |
| Learning from false positives | Store cases answered as false positives in a separate index, and turn them into custom rules or filter lists in the weekly review. |
| Recovery notifications | Add another rule action for the recovered status, and attach a short workflow that records the recovery time in the Case. |

## Operational APIs

### Right after creation

Once all jobs are created, the group badges in the Anomaly Detection Jobs screen show the layout by area at a glance. The jobs have not been opened yet, so their state is closed and their datafeeds are stopped.

![The Anomaly Detection Jobs list searched for mes-. Each job carries group badges such as mes-all, mes-apm and mes-host-metrics. Job descriptions appear in Korean in this screenshot.](../../../../../assets/ml-ad/mfg-jobs-list.jpg)

```
GET _ml/datafeeds/datafeed-mes-host-memory-pct/_preview
```

This previews the data the datafeed passes to the job ([runtime fields in datafeeds](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-transform)). Check that utilization comes out as integers, and that the results of aggregated-input jobs include both the split fields and the influencer fields.

### Memory estimates

For an accurate estimate, provide the total number of distinct values of the split fields (`overall_cardinality`) and the maximum number of distinct influencer values per bucket (`max_bucket_cardinality`) ([estimate model memory API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-estimate-model-memory), [article 03](../03-memory-and-scale/#estimating-memory)).

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "detectors": [
      { "function": "high_mean", "field_name": "memory_used_pct", "partition_field_name": "host.name" },
      { "function": "max", "field_name": "memory_used_pct", "partition_field_name": "host.name" }
    ],
    "influencers": ["host.name"]
  },
  "overall_cardinality": { "host.name": 200 },
  "max_bucket_cardinality": { "host.name": 200 }
}
```

For L1 and A3, which use trace.id as an influencer, first check how many distinct trace.id values there are per bucket (15 minutes).

```json
GET logs-mes-*/_search
{
  "size": 0,
  "query": { "bool": { "filter": [{ "terms": { "log.level": ["W", "E"] } }, { "range": { "@timestamp": { "gte": "now-7d" } } }] } },
  "aggs": {
    "per_bucket": {
      "date_histogram": { "field": "@timestamp", "fixed_interval": "15m" },
      "aggs": { "trace_ids": { "cardinality": { "field": "trace.id" } } }
    },
    "max_trace_ids": { "max_bucket": { "buckets_path": "per_bucket>trace_ids" } }
  }
}
```

Use `max_trace_ids` from that result in the estimate. If the estimate exceeds `model_memory_limit`, raise the limit, and if the ML nodes do not have enough headroom, keep the trace.id influencer only on A3.

```json
POST _ml/anomaly_detectors/_estimate_model_memory
{
  "analysis_config": {
    "bucket_span": "15m",
    "categorization_field_name": "message",
    "per_partition_categorization": { "enabled": true, "stop_on_warn": true },
    "detectors": [
      { "function": "high_count", "by_field_name": "mlcategory", "partition_field_name": "event.dataset" },
      { "function": "rare", "by_field_name": "mlcategory", "partition_field_name": "event.dataset" }
    ],
    "influencers": ["mlcategory", "service.name", "host.name", "trace.id"]
  },
  "overall_cardinality": { "event.dataset": 20, "mlcategory": 500 },
  "max_bucket_cardinality": { "mlcategory": 100, "service.name": 30, "host.name": 50, "trace.id": 3000 }
}
```

Running these two requests as written on a 9.5.5 lab cluster returned `29mb` for H1 and `491mb` for L1. H1 fits comfortably within its 128mb limit, but L1 exceeds its 256mb setting when you assume 3,000 trace.id values per bucket. The number of distinct trace.id values is the input that moves the estimate the most, so estimate again with the actual `max_trace_ids` before setting the limit.

### Starting jobs

The open API takes one job at a time ([open job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-open-job)). Give `start` as ISO 8601 with a time zone or as epoch ms. If you leave out `end`, the datafeed trains on historical data and then keeps analyzing in real time ([start datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-start-datafeed)).

```
POST _ml/anomaly_detectors/mes-host-memory-pct/_open
```

```json
POST _ml/datafeeds/datafeed-mes-host-memory-pct/_start
{ "start": "2026-10-27T00:00:00+09:00" }
```

### Planned downtime calendar

A calendar can be linked to many jobs at once through a group name ([calendar job API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job)). This is also the calendar the workflow adds events to.

```json
PUT _ml/calendars/mes-planned-downtime
{ "description": "MES planned downtime: scheduled PM, public holidays, year-end shutdown" }
```

```
PUT _ml/calendars/mes-planned-downtime/jobs/mes-all
```

```json
POST _ml/calendars/mes-planned-downtime/events
{
  "events": [
    { "description": "2026-12 scheduled PM (line 1)", "start_time": "2026-12-06T08:00:00+09:00", "end_time": "2026-12-06T20:00:00+09:00" },
    { "description": "Year-end shutdown", "start_time": "2026-12-31T00:00:00+09:00", "end_time": "2027-01-02T00:00:00+09:00" }
  ]
}
```

![The calendar edit screen in Kibana. mes-all is linked under Groups, and two events, scheduled PM and the year-end shutdown, are listed with Korean descriptions.](../../../../../assets/ml-ad/mfg-calendar.jpg)

The browser displays the times in KST. **Even though the first description names line 1, the event covers all 13 jobs in `mes-all`.** Omit the first event if line 2 is running. The full YAML does not check the affected lines. Until line 1 has dedicated jobs and a separate calendar, disable automatic writes to the shared calendar and record maintenance in the Case only.

### Adjusting result filters in production

```json
POST _ml/anomaly_detectors/mes-host-cpu-pct/_update
{
  "detectors": [
    {
      "detector_index": 0,
      "custom_rules": [
        { "actions": ["skip_result"], "conditions": [{ "applies_to": "actual", "operator": "lt", "value": 60 }] }
      ]
    }
  ]
}
```

Custom rules, groups, custom URLs, model plot and results retention can be changed in production. Detectors, split fields and the bucket span cannot, so changing them means recreating the job ([article 01](../01-job-design/#components)).

## What can go wrong

| Symptom | Cause | Check and fix |
| --- | --- | --- |
| Alerts are created but the workflow does not run | The workflow is not attached under the rule's Actions, or the workflow is disabled | Check Workflows under Actions in the rule edit screen. `type: alert` alone does not run it. |
| A step fails with a permission error | The user who last saved the rule lacks the privileges | Check the error on the failed step in the run screen. Save the rule again with a service account that has the privileges |
| An `elasticsearch` step fails with an API key error | The stored API key is invalid (for example, a role it depended on was deleted). The list screen does not show this | Save the workflow again or turn Enabled off and on to refresh the key ([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)) |
| Runs start several minutes late | Kibana Task Manager is saturated (on self-managed clusters with many rules and tasks) | Task Manager health API, [Task Manager troubleshooting](https://www.elastic.co/docs/troubleshoot/kibana/task-manager) |
| The first step fails on the output size limit | Many alerts received at once, or the whole alert document copied | Run the action per alert, and extract only the needed fields in the first step. Adjust `settings.max-step-size` if needed |
| AI classification is always `needs_review` | AI connector errors or timeouts, or no model specified | Check the error on the `triage` step in the run screen. Check the connector ID and the model in Feature Settings |
| The on-call operator never saw the decision request | `waitForInput` does not send notifications by itself | Check that the Slack message includes the run screen link and that the Slack connector works |
| The workflow fails without a response | The wait step timeout passed | This is intended. Get notified through the `workflows.failed` workflow, and match the timeout to the shift schedule |
| Adding the calendar event fails | No `manage_ml` privilege, or a malformed end time | Check the response values in the run screen. The end time must be ISO 8601 with a time zone, like `2026-12-06T20:00:00+09:00` |
| The workflow runs several times for the same anomaly | ongoing is enabled in the action status | Keep only new in the Action frequency status |
| An action ran without approval | The action step is missing its `if` condition. A rejection also ends the step successfully | Check that every action step has `if: "steps.<approval step>.output.response.approved : true"` |

## A2 detection and the approval gate in a lab

On December 18, 2026, two fresh jobs on ECH 9.6.0 (four data nodes) each processed 1,352 synthetic 15-minute summaries for `mes / TrackIn`. Counts ranged from 1,500 to 1,590 for 14 days. We injected one incident in the first interval of day 15 and appended seven normal intervals. Both jobs closed after processing all rows.

| A2 detector | Model estimate → observed during the incident | Record score at retrieval, runs 1 / 2 |
| --- | --- | --- |
| Latency | 50.54 → 600 ms | 94.89 / 94.89 |
| Transactions per minute | 100.06 → 10 | 94.89 / 94.89 |
| Failure rate | 1.19 → 35% | 94.89 / 94.89 |
| Count per 15 minutes | 1,497.98 → 150 | 94.89 / 94.89 |

For the same 15 minutes a day earlier, the input represented 1,530 `TrackIn` transactions. Neither job returned a finalized anomaly record for that interval. During the incident each job returned four anomaly records for 150 transactions. The generator set the failure rate to 35% independently of the count, so you cannot infer how many transactions failed. `typical` is the model estimate. The [record score](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ml-get-records) normalizes the model probability on a 0–100 scale. Higher values indicate more unusual behavior. Four identical scores can reflect a single incident. Here, throughput equals count divided by 15. Group alerts by service and time. If a known incident scores low, check the aggregation interval and missing buckets first.

For each job we manually ran the workflow twice with the incident response and once with the previous day’s response. The deployed connector was `.anthropic-claude-4.8-opus-chat_completion`. The `ai.prompt` instruction specified `line_stop_risk` when failures exceeded 20% and count fell below half of typical. We answered the [approval step](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval) through the [resume API](https://www.elastic.co/docs/api/kibana/operation/operation-post-workflows-executions-executionid-resume).

| Input and decision | AI step time in ms, runs 1 / 2 | Reached approval | Ran simulated action |
| --- | --- | --- | --- |
| Incident, approve | 1,817 / 1,619 | 2/2 | 2/2 |
| Incident, reject | 1,615 / 1,549 | 2/2 | 0/2 |
| Previous day, no anomaly records | 1,551 / 1,615 | 0/2 | 0/2 |

Both rejected runs had a `completed` gate with `response.approved` set to `false` and no `marker`. Both approved runs had `marker.output.simulated` set to `true`. The lab README reports that all six executions completed. The published JSON contains step records, so it cannot independently verify the overall execution statuses.

The simulated action ran after 0 of 2 rejections. Exclude the two previous-day controls because neither reached the gate. With no rejections the rate is undefined. If even one rejection leads to action, suspend automated actions and inspect the response path and the `approved : true` condition. AI time is the step's `executionTimeMs` and excludes the approval wait.

Repeating one incident with an explicit rule cannot establish classification accuracy. We used preaggregated input and a short prompt. Without factory telemetry, on-call staff or an equipment API, this test leaves the one-minute rollup, alert wiring, Cases, Slack, operator response time and restarts unverified. Approval only wrote a `data.set` marker.

[Inputs and procedure](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation) · [ML responses](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/mes.json) · [Workflow YAML](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/mes.yaml) · [Step outputs](https://github.com/Munsik/engineering-notes/blob/89735c400ca5f95de6626bb5f440d62c6199f261/labs/field-validation/steps.json)

[Key takeaway](#key-takeaway)

A [separate audit of approval records](https://github.com/Munsik/engineering-notes/tree/89735c400ca5f95de6626bb5f440d62c6199f261/labs/editorial-103/approval-and-grades) used five synthetic documents. Three had action markers. A recorded approval, C recorded rejection and D had no response field. Among marked documents, the ES|QL condition `approved == false` returned C alone. Adding `OR approved IS NULL` inside the parentheses returned C and D. Both runs on self-managed Elasticsearch 9.6.0 Basic agreed. Approval for D is unknown. Check the original request and response before rerunning the workflow.

## Validation and rollout order

### How to validate

1. **Jobs**: Look at the datafeed output with `_preview`, and after four weeks of training, compare the top anomalies with the actual outage history ([article 06](../06-operations/#checklist-by-rollout-stage)).
2. **Workflow alone**: Use a Test run in the workflow editor or the Test workflow API to check each step's input and output. Point the Slack connector at a test channel.
3. **Connected to the rule**: In a test space, create a rule with lower severity for the same job group and run the workflow on real alerts. Start by checking in the run screen that the output of the `resolve` step is not empty.
4. **Human judgment**: Measure how long it actually takes the on-call operator to receive the link and respond, and set the timeout from that.
5. **Trust in AI classification**: Collect the "compared with AI classification" records left in Cases over a few weeks and look at the agreement rate. Do not drop classifications with low agreement from the notification criteria.

### Rollout order

| Stage | Roll out | Why |
| --- | --- | --- |
| 1 | H6, A1, H1, H2, A3 | Simple to set up and the effect shows right away. |
| 2 | L2, L1, A4 | Roll out after checking that the log fields are consistent. |
| 3 | L3, A2, H3, H4, H5, custom URLs | Needs business information such as key messages, transactions and server roles. |
| 4 | Rule and workflow (up to recording and classification) | Collect AI classifications in Cases only, without Slack notifications, and compare them with human decisions. |
| 5 | Slack notifications, `waitForInput`, calendar integration, `workflows.failed` notifications | Turn on the steps that call people once the classification is trustworthy. |
| 6 | Actions behind `waitForApproval` | Turn these on last. Settle the idempotency and rollback of the target API first. |

## Summary

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If Track-out reports stop, wait for explicit approval from the person in charge at the plant before requesting an interface restart.**

The person in charge at the plant sets the limits on automation. Collect evidence automatically. The on-call operator should compare the manufacturing execution system (MES) ledger with APM and host collection records for the same interval. If the ledger still shows completions, investigate collection first. A high anomaly score alone must never stop the line automatically.

If plant staff confirm an interface fault, review the restart target and recovery procedure. In the lab, two of the four completed approval steps were rejections. Match each decision to the action request for that run. Suspend automated actions if any request follows a rejection. After a request, check the actual restart outcome and record separately when production reports resumed.

</aside>

Use these records in [article 10](../10-operating-loop/) to review when the on-call operator should intervene.

## References

- [Workflows](https://www.elastic.co/docs/explore-analyze/workflows)
- [Alert triggers](https://www.elastic.co/docs/explore-analyze/workflows/triggers/alert-triggers)
- [Workflow settings](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/settings)
- [Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)
- [AI steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/ai-steps)
- [Human-in-the-loop workflows](https://www.elastic.co/docs/explore-analyze/workflows/authoring-techniques/human-in-the-loop)
- [waitForInput](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-input) / [waitForApproval](https://www.elastic.co/docs/explore-analyze/workflows/steps/wait-for-approval)
- [Elasticsearch action steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch)
- [Templating](https://www.elastic.co/docs/explore-analyze/workflows/templating)
- [Workflows cheat sheet](https://www.elastic.co/docs/explore-analyze/workflows/reference/cheat-sheet)
- [Automate root cause analysis for an observability alert](https://www.elastic.co/docs/explore-analyze/workflows/use-cases/observability/root-cause-analysis)
- [Kibana Task Manager health monitoring](https://www.elastic.co/docs/deploy-manage/monitor/kibana-task-manager-health-monitoring)
- [Adding custom URLs to machine learning results](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-url)
- [Detecting anomalous categories of data](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-categories)
- [Aggregating data for faster performance](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-aggregation)
- [Integrate Elastic APM with machine learning](https://www.elastic.co/docs/solutions/observability/apm/machine-learning)
- [Metrics in Elastic APM](https://www.elastic.co/docs/solutions/observability/apm/metrics)
- [Traces](https://www.elastic.co/docs/solutions/observability/apm/traces) / [Transactions](https://www.elastic.co/docs/solutions/observability/apm/transactions) / [Errors](https://www.elastic.co/docs/solutions/observability/apm/errors)
- [Get overall bucket results (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-overall-buckets)
- [Add scheduled events to calendar (API)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-post-calendar-events)
- [elastic/workflows example library](https://github.com/elastic/workflows)
