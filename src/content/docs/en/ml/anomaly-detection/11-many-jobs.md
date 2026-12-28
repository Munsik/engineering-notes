---
title: "Capacity limits when running hundreds of Elasticsearch ML jobs"
description: "Find out why 101 of 600 jobs waited on one ML node. After an upgrade, check job assignment and the return to real-time processing separately."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 11. Many jobs
  order: 11
tags: [anomalies, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-27'
---

Some anomaly detection jobs are still waiting after a restart. Should you stagger starts or add ML nodes? Check [estimated memory per job](../03-memory-and-scale/) and how many more jobs each node can accept. Once the jobs reopen, check whether they’re processing live data. [Key takeaway](#key-takeaway)

:::note[Scope]
- This article covers generally available anomaly detection in Elastic Stack 9.x. The December 25, 2026 review covered ML settings, job statistics, upgrade mode and the datafeed and sync APIs. The node limits and operator privileges discussed here apply to self-managed deployments and Elastic Cloud Hosted.
- The original tests ran on Elastic Cloud Hosted 9.5.5 with one dedicated 32 GB ML node and ML autoscaling turned on. 13 other jobs were already open before the tests.
- The test script is in [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs), and the data generator is in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop).
- The 9.5.5 allocation test ran once and covered up to 600 test jobs on one ML node. The individual console responses are unavailable. The 9.6.0 comparison below uses final statistics from separate and partitioned jobs.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables list anomaly detection under Platinum and Enterprise. Footnote 18 of the self-managed table limits Platinum to existing subscribers, who can expand or renew. Alerting rules based on anomaly detection results also require Platinum or Enterprise on both deployments (self-managed footnote 5 and Hosted footnote 4). Use the limits below to work out how many jobs a node can accept.
:::

## Three limits to check when jobs wait

In the [ML settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings), `xpack.ml.max_open_jobs` is a dynamic, cluster-wide setting. When nodes specify different values, the lowest value sets the limit for every node. Count jobs separately on each node.

| Setting | Default | Meaning |
| --- | --- | --- |
| `xpack.ml.max_open_jobs` | 512 (range 1–512) | Combined limit for anomaly detection and data frame analytics jobs on one node |
| `xpack.ml.max_machine_memory_percent` | 30 (range 5–200) | Percentage of total node memory available to ML processes running outside the JVM |
| `xpack.ml.use_auto_machine_memory_percent` | `false` | If `true`, node size and JVM heap determine the share instead of the fixed percentage. Use it only on dedicated ML nodes |
| `xpack.ml.node_concurrent_job_allocations` | 2 | Number of jobs that can be in the `opening` state at once on one node |

Even with open slots, a node can’t accept a job if estimated memory use would exceed its limit. If both checks show room and several jobs are opening, watch whether the queue shrinks as those jobs reach `opened`. The effect of changing the concurrent opening limit remains unverified. On two local 9.6.0 nodes with no standby node, opening five jobs at once rejected the requests above the default limit of two opening jobs with HTTP 429 instead of queuing them ([`rerun-local`](https://github.com/Munsik/engineering-notes/tree/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local)).

The [9.5.5 allocation summary](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) reports a minimum of `26mb` for a job configured with a `model_memory_limit` of `16mb`. The 10 MiB difference in this case does not establish a fixed overhead per job.

When the [operator privileges feature](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) is enabled, only operators can change `node_concurrent_job_allocations`. Our request on Elastic Cloud Hosted (ECH) 9.5.5 failed because we lacked those privileges. Setting `max_open_jobs` to 600 failed because the maximum is 512. Two local 9.6.0 nodes also rejected it with `must be <= 512`.

The deployment used `use_auto_machine_memory_percent: true`, `max_lazy_ml_nodes: 1` and `max_ml_node_size: 65536Mb`. With operator privileges enabled, only operators can change these three settings as well. [Operator privileges are enabled on Elastic Cloud](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/operator-privileges), so deployment administrators can’t access these settings. Who set them on this deployment, and when, remains unverified. [`max_lazy_ml_nodes`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) defaults to 0. The existing ML node already met the configured count of 1. This setting alone wouldn’t request a second node.

## What happened when we tried to open 600 jobs on one node

The test sent requests to open 600 jobs in four batches. Each job had one `count` detector and no datafeed. The ML memory limit was 23.8 GB and the 13 existing jobs used 9.6 GB.

| Step | Job IDs requested | Observed assignment | ML memory used |
| --- | --- | --- | --- |
| 1 | 1 to 100 | About 16 seconds | 9.93 GB |
| 2 | 101 to 300 | All assigned at the 65 second check (intermediate times not recorded) | 17.3 GB |
| 3 | 301 to 500 | At about 56 seconds, 499 test jobs assigned and 1 waiting | 22.35 GB |
| 4 | 501 to 600 | No new assignments, 101 waiting in total | Not recorded |

![Machine Learning Overview. The Nodes section shows the memory usage bar of one 32 GB ML node, and the Anomaly Detection Jobs section below shows 562 jobs in total and 493 open.](../../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

**Machine Learning Overview** shows memory usage per node and the number of open jobs on one screen. The screenshot above shows 493 open jobs. Excluding the 13 jobs open before the test leaves 480, but we did not record when the screenshot was taken.

At step 3, the 13 existing jobs and 499 test jobs filled all 512 slots. That matches the 9.5.5 summary’s count of 101 of the 600 test jobs waiting at step 4. On two local 9.6.0 nodes we lowered the limit to 12, opened three existing jobs and then opened test jobs one at a time. Nine were assigned. The other six were rejected with `This node is full`, citing the limit of 12. The counts cannot identify which job waited first.

### The message when there is no room

The [archived summary](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) includes this message for a waiting job.

```text
Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

The displayed limit of 23.8 GB minus 22.35 GB used in step 3 gives about 1.45 GB. That arithmetic does not establish how much memory a new job could use. Reading `[0b]` alone as proof of memory exhaustion would miss the full job count. Check assignments per node and the reason for waiting.

Use `monitor_ml` to [retrieve anomaly detection job statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats). For each job in `opening`, check the node assignment and `assignment_explanation`. If a job stays in `opening` after assignment, check the deployed version and job messages. The [Elasticsearch release notes](https://www.elastic.co/docs/release-notes/elasticsearch) for 9.2.8 and 9.3.0 describe a fix that retries the transition to `opened` (#139668). The state alone can’t tell you whether the concurrent opening limit or this bug caused the delay.

```http
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.id,jobs.node.name,jobs.assignment_explanation

GET _ml/data_frame/analytics/_stats?from=0&size=100&filter_path=count,data_frame_analytics.id,data_frame_analytics.state,data_frame_analytics.node.id,data_frame_analytics.assignment_explanation
```

The [data frame analytics request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-data-frame-analytics-stats) returns up to 100 jobs per page. If `count` exceeds 100, increase `from` by 100 for each additional page. Count assigned jobs by node and type across all pages from both APIs. Record jobs waiting for assignment separately. If assignments change between requests, the combined counts cannot establish occupancy at a single point in time.

[On self-managed 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/5e814413bea8e9a95dfbc5060e506b846d96b1c6/labs/editorial-103/page-and-position), we created two data frame analytics jobs, `a` and `b`, without starting them. With one job per page, requesting `from=0` twice returned `a` both times. We found `b` at `from=1`. The response reported a `count` of 2, but both jobs were `stopped`, so neither occupied a slot. A second run on a fresh node gave the same result. Check for missing and repeated job IDs before counting assignments per node.

<span id="autoscaling-calculates-in-memory"></span>

### Scaling requests and new nodes

The `autoscaling_capacity` entry in the [ECH 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) shows a request for more memory after the queue exceeded its limit.

```text
[memory_decider] requesting scale up as number of jobs in queues exceeded configured limit ...
required total memory: 35715448832 (current: 34355544064)
```

The queue triggered a request for more memory. In this single observation, no new ML node appeared within ten minutes. We did not verify whether the deployment had reached its autoscaling limit. More memory on the same node leaves its job limit unchanged.

Cluster averages can hide a full node. At a limit of 512 jobs per node with no other workloads, 1,000 jobs need at least two nodes, or three to tolerate one failure. That minimum accounts for job count alone. On [dedicated, self-managed ML nodes](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale), include jobs that would move after a failure in each node’s memory estimate. The test didn’t compare autoscaling with adding nodes manually.

<span id="reopening-was-slower-than-the-first-open"></span>

### Reopening requests and assignment

In the single recorded run, the requests to reopen 480 jobs finished at 49.7 seconds. The checks showed 384 jobs assigned at 113 seconds and 480 at 132 seconds. The exact time of the last assignment is unknown. Batch sizes varied on the first run, so these results don’t tell us how much slower reopening was, if at all. [Key takeaway](#key-takeaway)

## When to combine hosts in one job

The 9.5.5 test compared 50 separate jobs with one partitioned job tracking average latency for the same 50 hosts. It used 201,600 samples at five-minute intervals over 14 days.

| Setup | Jobs | Total model_bytes |
| --- | --- | --- |
| One job per host (a `term` query per host) | 50 | Reported total 1,280.8 MB (one example job used 25.6 MiB) |
| One job with `partition_field_name: host.name` | 1 | 28.0 MiB |

The 9.5.5 summary stores the sum in a field ending in `_mb` without the 50 individual byte counts or a conversion formula. Only the example and partition have exact byte counts. The ratios below use the 9.6.0 records.

The ECH 9.5.5 test ran once. On December 18 the comparison ran twice back to back on one ECH deployment and twice on one local macOS node, both on 9.6.0 with identical latency inputs. On December 27 we reran the same code twice on each of two independent local Linux containers. Each run used fresh jobs, a 15-minute `high_mean` detector and 4,032 samples per host across 50 hosts, for 201,600 documents. The second run reversed the order.

In the [9.6.0 setup](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96), each per-host job requested a `16mb` [model memory limit](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) and used `service.name` as its influencer. The partitioned job requested `256mb` and added `host.name` as an influencer. Some jobs overlapped on ECH. Locally each job finished before the next one started.

| Environment | Sum of 50 jobs (MiB) | One partitioned job (MiB) | Ratio |
| --- | ---: | ---: | ---: |
| ECH run 1 | 1,314.21 | 28.69 | 45.81× |
| ECH run 2 | 1,314.96 | 28.63 | 45.93× |
| Local macOS arm64, each run | 2.20 | 2.02 | 1.09× |
| Local Linux container A, runs 1 / 2 | 1,198.29 / 1,194.88 | 25.88 / 25.88 | 46.31 / 46.18× |
| Local Linux container B, runs 1 / 2 | 1,196.41 / 1,194.38 | 25.87 / 25.84 | 46.25 / 46.23× |

The ratio is the sum of [`model_bytes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) for the 50 per-host jobs divided by the partitioned job’s value. The ratios calculated before rounding differed by 0.13 on ECH and 0 between the two runs on one macOS node. In the Linux containers the sums agreed within 0.33%, but individual jobs’ `model_bytes` differed by up to 7.34% across runs and environments. Every job processed the expected number of records and reported `memory_status` of `ok` at close.

In the [ECH captures](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-split.json), all 100 per-host jobs across the two runs reported `model_bytes` above the requested [`16mb` (16 MiB)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/api-conventions). In the [local captures](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-ml.json), 0 of 100 did. Neither capture includes `model_bytes_memory_limit` or `peak_model_bytes`. Both tests omitted these fields from the statistics request’s `filter_path`. In the [Linux container reruns](https://github.com/Munsik/engineering-notes/tree/bf45b96eea4bedd06b2699f0bae4481dfdf044a3/labs/anomaly-detection/many-jobs/rerun-local), all 50 per-host jobs exceeded 16 MiB in all four runs. Unfiltered statistics showed a 16 MiB limit, `model_bytes_exceeded` of 0 and `memory_status` of `ok`. So a local macOS tar node and local Linux containers gave different values. This comparison cannot tell whether the OS or the build accounts for the difference. The effective limits in the December 18 captures remain unverified.

Avoid sizing nodes from these ratios. The job count and configuration changed together, and the captures show only final statistics. Repeat the comparison on the target deployment under matched load. Check the effective limits, peak usage during concurrent execution, process overhead and headroom.

Before combining jobs, check how you would recover a single host or handle exceptions.

| When combined | Effect |
| --- | --- |
| Hosts share a bucket span and datafeed | If reporting intervals differ, check whether each host supplies enough data per bucket. |
| Opening, closing, restoring a snapshot and resetting apply to the whole job | Keep separate jobs if you need to revert a single host to an earlier snapshot |
| The memory limit applies to one job | As entities grow, a single job can hit `hard_limit`. See [03](../03-memory-and-scale/#reading-memory-status) |
| [Custom rules](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-detector-custom-rules) apply per detector. Assign [calendars](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-calendar-job) to jobs or groups. | For a host-specific exception, use a filter list and `scope` on the split field. |

Test a partitioned job if the hosts share a metric, bucket span and recovery plan. Keep separate jobs when individual hosts need independent recovery. To compare a host with a [group profile learned over time](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-populations), consider [population analysis in article 01](../01-job-design/#partition-by-over).

[In a separate test we changed only the memory limit](https://github.com/Munsik/engineering-notes/tree/7f87c7f4f926fbdfa737292faea6613674696ec4/labs/editorial-103/forecast-and-limits) for a mean job on self-managed 9.6.0. We used the same 336 synthetic observations and read the stats just after reopening each job. Both runs reported the configured limits of 16 and 32 MiB. For the 16 MiB job, `model_bytes` reached 24,510,464 and 24,641,536 bytes. Both exceeded the displayed limit, yet `model_bytes_exceeded` was zero and `memory_status` was `ok`. That difference alone cannot establish a `hard_limit` event or tell us which limit applied to the earlier Hosted jobs.

After reopening a job, capture current and peak usage, the limit, the amount exceeded and the status in one response. Mark missing fields as unknown.

```http
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.model_size_stats.model_bytes,jobs.model_size_stats.model_bytes_memory_limit,jobs.model_size_stats.peak_model_bytes,jobs.model_size_stats.model_bytes_exceeded,jobs.model_size_stats.memory_status
```

## Managing jobs as code

If you deploy job definitions through the API, check that the same jobs are available in Kibana.

<span id="jobs-created-through-the-api-do-not-show-up-in-kibana-right-away"></span>

### When an API-created job is missing

On ECH 9.5.5, an anomaly detection rule targeting an API-created job logged this error.

```text
No known job with id 'lab-loop-latency'
```

The sync record lists 602 anomaly detection objects created. It does not count failed rules. The [sync API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync) runs at Kibana startup and periodically afterward. Check access and job visibility in the intended space first. With `All` privileges for the Machine Learning feature in Kibana, preview the proposed changes in the default space.

```bash
curl -X GET "${KIBANA_URL}/api/ml/saved_objects/sync?simulate=true" \
  -H "Authorization: ApiKey ${API_KEY}" -H "kbn-xsrf: true"
```

`simulate=true` leaves the objects unchanged. If missing objects must be created immediately, review the list and scope, then omit that parameter. Check job visibility in the intended space and the next rule execution.

### Naming and group rules

Choose the job ID before creation. Use [editable groups](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-update-job) to track ownership and criticality.

| Item | Example rule | Why |
| --- | --- | --- |
| Job ID | `<domain>-<target>-<metric>` (`mes-host-memory-pct`) | Easy to sort and search in lists and results indices |
| Groups | Use a group for each team, domain and priority level (`team-payments`, `domain-mes`, `tier-1`) | Target groups with health rules and calendars |
| `custom_settings` | Owner, path of the definition file, revision | You can tell where a job came from by looking at it |
| `results_index_name` | A dedicated index per domain | Keeps any single results index from growing too large. See [03](../03-memory-and-scale/) |

A job can belong to several groups. For example, the same job can use the `tier-1` health rule and the `domain-mes` maintenance calendar.

## Route alerts by criticality

In Kibana Classic Alerting, [a job health rule](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts) can target job IDs, groups or `*` and exclude specific jobs. Jobs added to a group come under the rule at the next check. Use [separate rules](../06-operations/#anomaly-detection-jobs-health-rule) when recipients and response times differ.

| Rule | Target | Checks |
| --- | --- | --- |
| Critical jobs | Group `tier-1` | Datafeed hasn’t started for an open job, model memory limit reached, delayed data, errors in job messages |
| Other jobs | `*`, excluding the job IDs in `tier-1` | Model memory limit reached, errors in job messages |

Review the second rule’s exclusion list when group membership changes. The memory check covers both `soft_limit` and `hard_limit`. The job message check only covers errors that occur after you create the rule. If you set up the rule after a restart, look for earlier errors in the job messages themselves.

## Upgrades and restarts

The [upgrade guide](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) recommends closing ML jobs before an upgrade and reopening them afterward to reduce cluster load. You can keep jobs running during a rolling upgrade. The test used upgrade mode to pause tasks.

[Changing upgrade mode](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode) requires `manage_ml`. Enabling it pauses ML jobs and datafeeds across the cluster and blocks new starts. In an isolated lab, first check [ML information](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-info) with `GET _ml/info?filter_path=upgrade_mode`. Stop if upgrade mode is already active. Run the requests individually. Disable the mode with the last request only if you enabled it for this test.

```http
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

The [ECH 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) lists the enable request and reassignment separately for each run. Individual responses are unavailable.

| Open jobs | Enable request | Jobs observed reassigned after disabling and elapsed time |
| --- | --- | --- |
| 14 | 1.5 s | All 14 jobs, 3.6 s |
| 494 · run 1 | Tool timed out after 45 s, completion time unknown | 480 jobs, 96 s |
| 494 · run 2 | 42.9 s | 480 jobs, 124 s |

Whether all 494 jobs resumed processing within 124 seconds in run 2 is **unknown**. The 124-second check confirmed reassignment of 480 jobs. It gives no evidence that the other 14 failed. The earlier test with 600 jobs had no datafeeds, so it can’t fill this gap.

The [API timeout](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode) defaults to 30 seconds. The 45-second limit in run 1 belonged to the calling tool. Check the mode after a timeout. The check that confirmed reassignment of 480 jobs came 28 seconds later in run 2 than in run 1. The duration of any gap in detection remains unknown.

### Checking for a return to real-time processing

Before the change, list the jobs that should process live data and match each job ID to its datafeed ID in the [datafeed configuration](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeeds). With `monitor_ml`, record the time of each [job status](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) and [datafeed stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-datafeed-stats) check before and after the change. In the example below, replace `mes-host-memory-pct` in the last request with the job ID you’re checking.

```http
GET _ml/datafeeds?filter_path=datafeeds.job_id,datafeeds.datafeed_id

GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.id,jobs.assignment_explanation

GET _ml/datafeeds/_stats?filter_path=datafeeds.datafeed_id,datafeeds.state,datafeeds.running_state.real_time_configured,datafeeds.running_state.real_time_running

GET _ml/anomaly_detectors/mes-host-memory-pct/results/buckets?exclude_interim=true&sort=timestamp&desc=true&size=5&filter_path=buckets.timestamp,buckets.event_count,buckets.is_interim
```

| Observation | What to do |
| --- | --- |
| Job is `opened` | The job is ready to receive data. Check its datafeed. |
| Datafeed is `started`, `real_time_configured` is `true` and `real_time_running` is `false` | The datafeed is still catching up on historical data. Check again for the switch to real time. |
| Both flags are `true` | Pick an interval with known input after the change. Compare it with the timestamp and `event_count` of the [finalized bucket](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets). |

Set a deadline for each job ID. If you expect two jobs to resume and both confirmations refer to the same job, the other job remains unverified. Record late evidence with its arrival time and preserve the assessment you made at the deadline. For a job covering several hosts, the bucket total alone cannot tell you which hosts resumed reporting.

Hold off on restarting a job just because the latest five finalized buckets omit 10:00. [We tested two cases twice each on self-managed Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/blob/baaa30ce954b06035dc1e0de2c60be06f0eaeab5/labs/editorial-103/receipts-and-buckets/check.py). Starting at 10:00 UTC on January 1, 2026, we indexed 13 synthetic documents across six 15-minute intervals. With the datafeed set to end at 11:30, the `count` job processed all 13 documents, but we found only five finalized buckets.

We added one document at 11:30 and moved the end time to 11:45. This time we found six finalized buckets. The latest five ran from 10:15 through 11:15, leaving out 10:00. Passing the 10:00 start time in epoch milliseconds to the [get buckets API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-buckets) returned a final count of four in both cases. We changed both the input and the end time, so we cannot isolate the cause. Replace the job ID and timestamp below with your own.

```http
GET _ml/anomaly_detectors/mes-host-memory-pct/results/buckets/1767261600000?filter_path=buckets.timestamp,buckets.event_count,buckets.is_interim
```

If the target bucket has no final result, leave recovery unverified. Apply the datafeed’s query and aggregation rules to calculate the expected input count and compare it with `event_count`. A duplicate can hide a missing event. If you expected `a, b, c, d` but received `a, b, c, c`, the count is still four. Compare IDs in the source and processing records before ruling out gaps. If you didn’t retain the processed IDs, you can’t confirm that every input made it through.

Exclude batch jobs with a configured end time from the real-time recovery count. Count a target job as recovered only when it has processed input for the interval. Track jobs with no input or missing responses as unknown, separately from confirmed failures. Record the bucket timestamp and the time you first observed processing separately. To check alerts, continue to the [operations checklist](../06-operations/). [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Count a real-time anomaly detection job as recovered once you verify that it processed fresh input after reassignment.**

When jobs are waiting, check three things separately on each node. Count anomaly detection and data frame analytics jobs together to find the remaining slots. Check whether the next job fits in memory and whether the node has reached its concurrent opening limit. If 13 jobs stay open on a node that allows 512, only 499 slots remain. Staggering 600 starts still leaves 101 jobs waiting. Test staggered starts when the node has enough slots and memory and has reached the concurrent opening limit.

The 124-second check in the upgrade test covered reassignment of 480 of 494 jobs. For each job, verify that its datafeed returned to real time and that a finalized bucket reflects input after the change. Mark recovery as unknown wherever that evidence is missing.

</aside>

## References

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
