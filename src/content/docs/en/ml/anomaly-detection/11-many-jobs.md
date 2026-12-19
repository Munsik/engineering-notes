---
title: "Capacity limits when running hundreds of Elasticsearch ML jobs"
description: "Check job slots, available memory and concurrent openings separately. Compare memory usage for many jobs with one partitioned job on the same data."
translatedFrom: fb7ede4fee33ada9ce94ebf9e859972d6665610e
sidebar:
  label: 11. Many jobs
  order: 11
---

Some anomaly detection jobs fail to open after a restart. Even with spare memory, placement constraints or concurrent opening limits can delay them. Identify the binding constraint before adding capacity. [Estimating model memory](../03-memory-and-scale/) is the first placement check.

:::note[Scope]
- Elasticsearch and Kibana 9.x. I rechecked the per-node limit, upgrade mode and saved object sync API on December 19, 2026.
- The original tests ran on Elastic Cloud Hosted 9.5.5 with one dedicated 32 GB ML node and ML autoscaling turned on. 13 other jobs were already open before the tests.
- The test script is in [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs), and the data generator is in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop).
- The tests cover one ML node and up to 600 jobs. I did not test anything larger.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

The [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) matrices list ML anomaly detection under Platinum and Enterprise. Neither tier determines how many jobs will fit on a node. (December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## The order in which limits arrive

A job can only open if an ML node has room for it. Room is set by these settings.

| Setting | Default | Meaning |
| --- | --- | --- |
| `xpack.ml.max_open_jobs` | 512 (maximum 512) | Number of jobs that can be open on one node at the same time. Anomaly detection jobs and data frame analytics jobs count together |
| `xpack.ml.max_machine_memory_percent` | 30 | Share of node memory that ML processes can use. Separate from the JVM heap |
| `xpack.ml.use_auto_machine_memory_percent` | `false` | If `true`, the share is calculated from the node size and JVM heap instead of the percentage above. Turn it on only on dedicated ML nodes |
| `xpack.ml.node_concurrent_job_allocations` | 2 | Number of jobs that can be in the `opening` state on one node at the same time |

Distinguish the allocation requirement from model statistics after training. In the lab, a job with `model_memory_limit` set to 16 MB left the message "Job requires at least [26mb] free memory". The difference in this allocation example was about 10 MB.

On Elastic Cloud Hosted you cannot change some of these. In the lab, changing `node_concurrent_job_allocations` was rejected with "Operator privileges are required", and `max_open_jobs` could not go above 512. The deployment had `use_auto_machine_memory_percent: true`, `max_lazy_ml_nodes: 1` and `max_ml_node_size: 65536Mb` set as persistent settings.

## Measured: opening more and more jobs

I created 600 jobs with a single `count` detector and no datafeed, and opened them 25 at a time. The ML memory limit on the node was 23.8 GB, and the 13 existing jobs were using 9.6 GB.

| Step | Job IDs requested | Observed assignment | ML memory used |
| --- | --- | --- | --- |
| 1 | 1 to 100 | About 16 seconds | 9.9 GB |
| 2 | 101 to 300 | All assigned at the 65 second check (intermediate times not recorded) | 17.3 GB |
| 3 | 301 to 500 | At about 56 seconds, 499 test jobs assigned and 1 waiting | 22.4 GB |
| 4 | 501 to 600 | No new assignments, 101 waiting in total | Not recorded |

![Machine Learning Overview in Stack Management. The Nodes section shows the memory usage bar of one 32 GB ML node, and the Anomaly Detection Jobs section below shows 562 jobs in total and 493 open.](../../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

**Machine Learning Overview** in Stack Management shows memory usage per node and the number of open jobs on one screen. The screenshot above was taken with 480 test jobs open (493 including the 13 existing jobs).

At step 3, the 13 existing jobs and 499 test jobs filled all 512 slots. That accounts for 101 of the 600 test jobs waiting at step 4. The requests ran concurrently. The counts cannot identify which job waited first.

### The message when there is no room

The jobs that could not be assigned showed this state and message.

```text
assignment_explanation: persistent task is awaiting node assignment.

Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

The displayed limit of 23.8 GB minus 22.35 GB used in step 3 gives about 1.45 GB. That arithmetic does not establish how much memory a new job could use. Reading `[0b]` alone as proof of memory exhaustion would miss the full job count. Check assignments per node and the reason for waiting.

```json
GET _ml/anomaly_detectors/_stats?filter_path=jobs.job_id,jobs.state,jobs.node.name
```

### Autoscaling calculates in memory

The autoscaling decision at that point also gives memory as the reason.

```json
GET _autoscaling/capacity
```

```text
[memory_decider] requesting scale up as number of jobs in queues exceeded configured limit ...
required total memory: 35715448832 (current: 34355544064)
```

The queue triggered a request for more memory. No new ML node appeared within ten minutes. I did not verify whether the deployment had reached its autoscaling limit. More memory on the same node leaves its job limit unchanged.

If each node allows 512 jobs and there are no other jobs, 1,000 jobs need at least two nodes, or at least three to tolerate one failure. A lower configured limit or a memory constraint can raise that minimum.

<span id="reopening-was-slower-than-the-first-open"></span>

### Reopening requests and assignment

When reopening 480 jobs, the requests finished at 49.7 seconds. All 480 were observed assigned at 132 seconds. The initial batches had different sizes, so these observations do not give a restart slowdown factor. Check the last assignment and the resumption of data processing separately.

## Combine or split

The surest way to reduce the job count is to put the same analysis into one job. I built the same analysis, average latency of 50 hosts, in two ways. The data is 14 days at 5 minute intervals, about 200,000 documents.

| Setup | Jobs | Total model_bytes |
| --- | --- | --- |
| One job per host (a `term` query per host) | 50 | Reported total 1,280.8 MB (one example job used 25.6 MiB) |
| One job with `partition_field_name: host.name` | 1 | 28.0 MiB |

The 9.5.5 summary stores the sum in a field ending in `_mb` without the 50 individual byte counts or a conversion formula. Only the example and partition have exact byte counts. I use the 9.6.0 records below to calculate ratios.

The earlier ECH 9.5.5 comparison above ran once. On December 18 I repeated it on 9.6.0 with identical latency inputs on ECH and locally. Each run used fresh jobs for 50 hosts, 4,032 samples per host, a 15-minute `high_mean` detector and 201,600 documents. The second run reversed the order.

| Environment | Sum of 50 jobs (MiB) | One partitioned job (MiB) | Ratio |
| --- | ---: | ---: | ---: |
| ECH run 1 | 1,314.21 | 28.69 | 45.81× |
| ECH run 2 | 1,314.96 | 28.63 | 45.93× |
| Local macOS arm64, each run | 2.20 | 2.02 | 1.09× |

Divide the sum of the 50 closed jobs’ [`model_bytes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-get-job-stats) by the partitioned job’s value before rounding. The ECH ratios differed by 0.13 using unrounded values. The local results were identical. All jobs processed the expected records and reported `ok`. **The 45× result held on ECH only.** Platform and execution schedules differed. The test cannot isolate why. These are end-of-job statistics. To size a node, measure concurrent peaks, process overhead and headroom on the target deployment. [ECH](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-split.json) · [Local](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-ml.json)

You also give something up when you combine.

| When combined | Effect |
| --- | --- |
| Bucket span, datafeed and query must all be the same | If hosts report at different intervals, you cannot combine them |
| Per-job operations (open, close, revert a snapshot, reset) can no longer target one host | If one host's model breaks, you have to revert the whole job |
| The memory limit applies to one job | As entities grow, a single job can hit `hard_limit`. See [03](../03-memory-and-scale/#reading-memory-status) |
| Custom rules and calendars apply to the whole job | Handle per-host exceptions with filter lists and `scope` |

This is how I split them. Entities that are watched on the same metric at the same interval go into one partitioned job. I split jobs only when the bucket span or the collection path differs, or when a target is important enough to be reverted on its own. If the comparison is "other entities at the same moment", population analysis (`over_field_name`) is the better fit. The difference is in [01, partition, by, over](../01-job-design/#partition-by-over).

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

Job IDs cannot be changed, and groups are tedious to change later. Set rules up front.

| Item | Example rule | Why |
| --- | --- | --- |
| Job ID | `<domain>-<target>-<metric>` (`mes-host-memory-pct`) | Easy to sort and search in lists and results indices |
| Groups | Separate groups for owning team, domain and criticality (`team-payments`, `domain-mes`, `tier-1`) | Health rules, calendars and overall buckets can target groups |
| `custom_settings` | Owner, path of the definition file, revision | You can tell where a job came from by looking at it |
| `results_index_name` | A dedicated index per domain | Keeps any single results index from growing too large. See [03](../03-memory-and-scale/) |

A job can have several groups. With groups on separate axes like these, overlapping scopes such as "health rule only for tier-1 jobs" and "maintenance calendar only for domain-mes jobs" can each be handled on their own.

## Monitor by group

A job health rule targets job IDs, groups or `*`, and can exclude jobs separately. If you target a group, jobs added to that group later are included automatically ([06, health rule](../06-operations/#anomaly-detection-jobs-health-rule)).

With hundreds of jobs, do not cover everything with one rule. Split rules by criticality group, because the people who receive the alerts and the response times differ.

| Rule | Target | Checks |
| --- | --- | --- |
| tier-1 job health | Group `tier-1` | Datafeed not started, memory limit, delayed data, errors in job messages |
| Other job health | `*`, excluding `tier-1` | Memory limit, errors in job messages |

I compare assigned jobs with the configured limit on each node. A cluster average can hide a full node. Include memory and the work that would move after a failure.

## Upgrades and restarts

Jobs that keep running during a rolling upgrade add load. In this test I used upgrade mode to observe suspension and reassignment separately.

These requests affect ML tasks across the cluster. Run the example only in an isolated lab. Enable the mode, check its state, then disable it with the last request.

```json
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

**Check job count, memory and concurrent opening limits separately.**

Jobs can wait during startup even with free memory. Compare a staggered start before deciding to repartition the workload or add capacity.

</aside>

- As jobs grow, the limit of 512 open jobs per node can arrive before memory runs out. Even when the "no room" message talks about memory, count the open jobs first.
- When job count is the limit, add ML nodes instead of making them bigger. Size so that all jobs still fit after losing one node.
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
