---
title: "Capacity limits when running hundreds of Elasticsearch ML jobs"
description: "Check job slots, available memory and concurrent openings separately. Compare memory usage for many jobs with one partitioned job on the same data."
translatedFrom: 4f94002876d2036dafed133e565baa35b91b50fe
sidebar:
  label: 11. Many jobs
  order: 11
---

Some anomaly detection jobs fail to open after a restart. Even with spare memory, placement constraints or concurrent opening limits can delay them. Identify the binding constraint before adding capacity. [Estimating model memory](../03-memory-and-scale/) is the first placement check.

:::note[Scope]
- Elasticsearch and Kibana 9.x. I checked node allocation limits, job statistics, upgrade mode and the saved object sync API on December 21, 2026.
- The original tests ran on Elastic Cloud Hosted 9.5.5 with one dedicated 32 GB ML node and ML autoscaling turned on. 13 other jobs were already open before the tests.
- The test script is in [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs), and the data generator is in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop).
- The 9.5.5 allocation test covered up to 600 test jobs on one ML node. The individual console responses are unavailable. The 9.6.0 comparison below uses final statistics from separate and partitioned jobs.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Neither tier determines how many jobs will fit on a node. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Three limits to check when jobs wait

When jobs wait, check the [ML settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) for job count, memory and concurrent openings per node. Automatic memory sizing overrides the fixed percentage in the table.

| Setting | Default | Meaning |
| --- | --- | --- |
| `xpack.ml.max_open_jobs` | 512 (maximum 512) | Number of jobs that can be open on one node at the same time. Anomaly detection jobs and data frame analytics jobs count together |
| `xpack.ml.max_machine_memory_percent` | 30 | Share of node memory that ML processes can use. Separate from the JVM heap |
| `xpack.ml.use_auto_machine_memory_percent` | `false` | If `true`, the share is calculated from the node size and JVM heap instead of the percentage above. Turn it on only on dedicated ML nodes |
| `xpack.ml.node_concurrent_job_allocations` | 2 | Number of jobs that can be in the `opening` state on one node at the same time |

The [9.5.5 allocation record](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) reports a minimum of `26mb` for a job configured with a `model_memory_limit` of `16mb`. The 10 MiB difference in this case does not establish a fixed overhead per job.

On this ECH 9.5.5 deployment, changing `node_concurrent_job_allocations` required operator privileges. Setting `max_open_jobs` to 600 failed because the maximum is 512. The deployment used `use_auto_machine_memory_percent: true`, `max_lazy_ml_nodes: 1` and `max_ml_node_size: 65536Mb`. Elasticsearch uses [`max_lazy_ml_nodes`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings) to determine whether more lazy nodes are available. The existing node already met the configured count of one. This setting alone gave no reason to expect a second node.

## What happened when we tried to open 600 jobs on one node

We sent open requests for 600 jobs in four batches. Each job had one `count` detector and no datafeed. The ML memory limit was 23.8 GB and the 13 existing jobs used 9.6 GB.

| Step | Job IDs requested | Observed assignment | ML memory used |
| --- | --- | --- | --- |
| 1 | 1 to 100 | About 16 seconds | 9.9 GB |
| 2 | 101 to 300 | All assigned at the 65 second check (intermediate times not recorded) | 17.3 GB |
| 3 | 301 to 500 | At about 56 seconds, 499 test jobs assigned and 1 waiting | 22.35 GB |
| 4 | 501 to 600 | No new assignments, 101 waiting in total | Not recorded |

![Machine Learning Overview in Stack Management. The Nodes section shows the memory usage bar of one 32 GB ML node, and the Anomaly Detection Jobs section below shows 562 jobs in total and 493 open.](../../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

**Machine Learning Overview** in Stack Management shows memory usage per node and the number of open jobs on one screen. The screenshot above was taken with 480 test jobs open (493 including the 13 existing jobs).

At step 3, the 13 existing jobs and 499 test jobs filled all 512 slots. That accounts for 101 of the 600 test jobs waiting at step 4. The counts cannot identify which job waited first.

### The message when there is no room

The [archived summary](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) includes this message for a waiting job.

```text
Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

The displayed limit of 23.8 GB minus 22.35 GB used in step 3 gives about 1.45 GB. That arithmetic does not establish how much memory a new job could use. Reading `[0b]` alone as proof of memory exhaustion would miss the full job count. Check assignments per node and the reason for waiting.

Use `monitor_ml` to [retrieve anomaly detection job statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats). For each job in `opening`, check the node assignment and `assignment_explanation`. If the reason is missing, leave the cause of the delay open.

```http
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.id,jobs.node.name,jobs.assignment_explanation

GET _ml/data_frame/analytics/_stats?from=0&size=100&filter_path=count,data_frame_analytics.id,data_frame_analytics.state,data_frame_analytics.node.id,data_frame_analytics.assignment_explanation
```

The [data frame analytics request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-data-frame-analytics-stats) returns up to 100 jobs per page. If `count` exceeds 100, increase `from` by 100 for each additional page. Count assigned jobs by node and type across both responses. Record jobs waiting for assignment separately. If assignments change between requests, the combined counts cannot establish occupancy at a single point in time.

<span id="autoscaling-calculates-in-memory"></span>

### Scaling requests and new nodes

The `autoscaling_capacity` entry in the [ECH 9.5.5 record](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) shows a request for more memory after the queue exceeded its limit.

```text
[memory_decider] requesting scale up as number of jobs in queues exceeded configured limit ...
required total memory: 35715448832 (current: 34355544064)
```

The queue triggered a request for more memory. No new ML node appeared within ten minutes. I did not verify whether the deployment had reached its autoscaling limit. More memory on the same node leaves its job limit unchanged.

If each node allows 512 jobs and there are no other jobs, 1,000 jobs need at least two nodes, or at least three to tolerate one failure. A lower configured limit or a memory constraint can raise that minimum.

<span id="reopening-was-slower-than-the-first-open"></span>

### Reopening requests and assignment

When reopening 480 jobs, the requests finished at 49.7 seconds. All 480 were observed assigned at 132 seconds. The initial batches had different sizes, so these observations do not give a restart slowdown factor. Check the last assignment and the resumption of data processing separately. [Key takeaway](#key-takeaway)

## When to combine hosts in one job

The 9.5.5 test compared 50 separate jobs with one partitioned job tracking average latency for the same 50 hosts. It used 201,600 samples at five-minute intervals over 14 days.

| Setup | Jobs | Total model_bytes |
| --- | --- | --- |
| One job per host (a `term` query per host) | 50 | Reported total 1,280.8 MB (one example job used 25.6 MiB) |
| One job with `partition_field_name: host.name` | 1 | 28.0 MiB |

The 9.5.5 summary stores the sum in a field ending in `_mb` without the 50 individual byte counts or a conversion formula. Only the example and partition have exact byte counts. I use the 9.6.0 records below to calculate ratios.

The earlier ECH 9.5.5 comparison above ran once. On December 18 I repeated it on 9.6.0 with identical latency inputs on ECH and locally. Each run used fresh jobs for 50 hosts, 4,032 samples per host, a 15-minute `high_mean` detector and 201,600 documents. The second run reversed the order.

In the [9.6.0 setup](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96), each per-host job requested a `16mb` [model memory limit](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-job) and used `service.name` as its influencer. The partitioned job requested `256mb` and added `host.name` as an influencer. Some jobs overlapped on ECH. Locally each job finished before the next one started.

| Environment | Sum of 50 jobs (MiB) | One partitioned job (MiB) | Ratio |
| --- | ---: | ---: | ---: |
| ECH run 1 | 1,314.21 | 28.69 | 45.81× |
| ECH run 2 | 1,314.96 | 28.63 | 45.93× |
| Local macOS arm64, each run | 2.20 | 2.02 | 1.09× |

Divide the sum of [`model_bytes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) for the 50 per-host jobs by the partitioned job’s value. The ratios calculated before rounding differed by 0.13 on ECH and 0 locally. Every job processed the expected number of records and reported `memory_status` of `ok` at close.

In the [ECH captures](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-split.json), all 100 per-host jobs across the two runs reported `model_bytes` above the requested [`16mb` (16 MiB)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/api-conventions). In the [local captures](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-ml.json), 0 of 100 did. Neither capture includes `model_bytes_memory_limit` or `peak_model_bytes`. Both tests omitted these fields from the statistics request’s `filter_path`. The effective limits and the reason for the difference remain unverified.

Avoid sizing nodes from these ratios. The job count and configuration changed together, and the captures show only final statistics. Repeat the comparison on the target deployment under matched load. Check the effective limits, peak usage during concurrent execution, process overhead and headroom.

Before combining jobs, check how you would recover a single host or handle exceptions.

| When combined | Effect |
| --- | --- |
| Hosts share a bucket span and datafeed | If reporting intervals differ, check whether each host supplies enough data per bucket. |
| Per-job operations (open, close, revert a snapshot, reset) can no longer target one host | You cannot revert a snapshot for just one host |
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
| Groups | Separate groups for owning team, domain and criticality (`team-payments`, `domain-mes`, `tier-1`) | Health rules, calendars and overall buckets can target groups |
| `custom_settings` | Owner, path of the definition file, revision | You can tell where a job came from by looking at it |
| `results_index_name` | A dedicated index per domain | Keeps any single results index from growing too large. See [03](../03-memory-and-scale/) |

A job can have several groups. For example, apply a health rule to `tier-1` and a maintenance calendar to `domain-mes`. A job in both groups receives both.

## Route alerts by criticality

A job health rule targets job IDs, groups or `*`, and can exclude jobs separately. If you target a group, jobs added to that group later are included automatically ([06, health rule](../06-operations/#anomaly-detection-jobs-health-rule)).

With hundreds of jobs, do not cover everything with one rule. Split rules by criticality group, because the people who receive the alerts and the response times differ.

| Rule | Target | Checks |
| --- | --- | --- |
| tier-1 job health | Group `tier-1` | Datafeed not started, memory limit, delayed data, errors in job messages |
| Other job health | `*`, excluding `tier-1` | Memory limit, errors in job messages |

I compare assigned jobs with the configured limit on each node. A cluster average can hide a full node. Include memory and the work that would move after a failure.

## Upgrades and restarts

[Running ML jobs during a rolling upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) adds load to the cluster. This test used upgrade mode to observe suspension and reassignment separately.

[These requests require `manage_ml`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode) and suspend ML jobs and datafeeds across the cluster. In an isolated lab, check [ML information](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-info) with `GET _ml/info?filter_path=upgrade_mode` before starting. Stop if upgrade mode is already active. Disable it with the last request only if you enabled it for this test, then check that jobs and datafeeds resume.

```http
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

The [ECH 9.5.5 record](https://github.com/Munsik/engineering-notes/blob/main/labs/anomaly-detection/many-jobs/results/ech-9.5.5.json) separates the enable request from reassignment.

| Open jobs | Enable request | Jobs observed reassigned after disabling and elapsed time |
| --- | --- | --- |
| 14 | 1.5 s | All 14 jobs, 3.6 s |
| 494 · run 1 | Tool timed out after 45 s, completion time unknown | 480 jobs, 96 s |
| 494 · run 2 | 42.9 s | 480 jobs, 124 s |

While upgrade mode was active, assignment was suspended and an attempt to open a job was rejected. The records do not time the other 14 of the 494 jobs or the resumption of data processing.

The [API timeout](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode) defaults to 30 seconds. The 45-second limit in run 1 belonged to the calling tool. Check the state after a timeout. Reassignment was observed 28 seconds later in run 2. This difference measures neither a detection outage nor a linear cost per job.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If jobs won’t open, check available memory and the concurrent startup limit separately.**

First check node IDs and assignment explanations in job stats. Count anomaly detection and data frame analytics jobs together on each node. A node with 13 jobs and a limit of 512 has room for at most 499 more. Staggering starts cannot create more slots. If both slots and memory are available, start fewer jobs at once. Verify assignment and then check that data processing resumes.

</aside>

- As jobs grow, the limit of 512 open jobs per node can arrive before memory runs out. Even when the "no room" message talks about memory, count the open jobs first.
- Staggering starts cannot free slots on a full node. Check whether you can consolidate jobs. If more slots are still needed, add enough nodes to accommodate the workload after losing one node.
- If schedules and recovery requirements match, test partitioning and compare memory and throughput on the target deployment.
- If an API-created job is missing, check permissions, its space and the sync preview.
- Give jobs several groups along team, domain and criticality, and split health rules by criticality group.
- During an upgrade, record request completion, reassignment and resumed processing separately.

## References

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
