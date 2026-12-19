---
title: "Capacity limits when running hundreds of Elasticsearch ML jobs"
description: "Check job slots, available memory and concurrent openings separately. Compare memory usage for many jobs with one partitioned job on the same data."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 11. Many jobs
  order: 11
---

Create one job per service or per machine and you soon have hundreds. From that point the number of jobs drives operations more than how well any single job is built.
Jobs fail to open because the ML nodes have no room, it takes minutes for every job to be reassigned after a restart, and Kibana shows only some of the jobs. None of this shows up while you have a few dozen jobs.
[03](../03-memory-and-scale/) covered the memory of a single job. This article measures what happens as the job count grows and looks at when to combine jobs and when to split them.

:::note[Scope]
- Elasticsearch and Kibana 9.x. I checked the official documentation and settings reference again in November 2026.
- The original tests ran on Elastic Cloud Hosted 9.5.5 with one dedicated 32 GB ML node and ML autoscaling turned on. 13 other jobs were already open before the tests.
- The test script is in [`labs/anomaly-detection/many-jobs/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/many-jobs), and the data generator is in [`labs/anomaly-detection/operating-loop/`](https://github.com/Munsik/engineering-notes/tree/main/labs/anomaly-detection/operating-loop).
- The tests cover one ML node and up to 600 jobs. I did not test anything larger.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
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

| Step | Jobs opened | Until all were assigned | ML memory used |
| --- | --- | --- | --- |
| 1 | 1 to 100 | About 16 seconds | 9.9 GB |
| 2 | 101 to 300 | All assigned at the 65 second check (intermediate times not recorded) | 17.3 GB |
| 3 | 301 to 500 | Up to job 499 in about 56 seconds; job 500 was never assigned | 22.4 GB |
| 4 | 501 to 600 | None assigned | 22.4 GB |

![Machine Learning Overview in Stack Management. The Nodes section shows the memory usage bar of one 32 GB ML node, and the Anomaly Detection Jobs section below shows 562 jobs in total and 493 open.](../../../../../assets/ml-ad/many-jobs-ml-overview.jpg)

**Machine Learning Overview** in Stack Management shows memory usage per node and the number of open jobs on one screen. The screenshot above was taken with 480 test jobs open (493 including the 13 existing jobs).

At step 3 the node reached exactly 512 open jobs, including the 13 existing ones, and every job after that stayed in the `opening` state. 1.4 GB of memory was still free, so the limit hit first was not memory but the number of jobs per node.

### The message when there is no room

The jobs that could not be assigned showed this state and message.

```text
assignment_explanation: persistent task is awaiting node assignment.

Job requires at least [26mb] free memory on a machine learning node to run; [0b] are available.
The current total capacity for ML [total: 23.7gb, largest node: 23.7gb].
```

The message says no memory is free, but 1.4 GB was. The free memory in this message leaves out nodes that have reached the job count limit. It shows the largest free memory among the remaining ML nodes, and 0 when none remain (Elasticsearch 9.5.5 source `JobNodeSelector.java`, `currentCapacityAndMaxFreeMemory`). This audit message is only written while the job waits for a lazy node (`AbstractJobPersistentTasksExecutor.java`), which is the case on ECH with ML autoscaling. On a cluster without lazy nodes, `assignment_explanation` gives a reason per node, and a node at the limit shows `This node is full` (`JobNodeSelector.java`). Lowering `model_memory_limit` or adding memory because of this message will not open the jobs. Count the open jobs first.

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

The reason mentions the number of queued jobs, but what it asks for is memory. It adds up the memory the waiting jobs need and asks for a larger node or more total memory. If the scale-up makes the node bigger, the limit of 512 jobs per node stays the same and the job count problem is not solved. When job count is the limit, you need more ML nodes. In the lab, no new node appeared after more than 10 minutes. I did not check whether the deployment had already reached its ML autoscaling maximum.

If an environment will have hundreds of jobs, spread them over several ML nodes instead of making one node bigger. One node holds at most 512 jobs, so 1,000 jobs need at least 2 nodes. To keep all jobs running after losing one node, you need 3.

### Reopening was slower than the first open

After closing all jobs and opening 480 again, it took 132 seconds until all were assigned. For the first 40 seconds jobs were assigned at about one per second, then at about five per second. I did not find out why this was slower than the first open. Plan for "several minutes until hundreds of jobs are assigned again" when you schedule a restart.

## Combine or split

The surest way to reduce the job count is to put the same analysis into one job. I built the same analysis, average latency of 50 hosts, in two ways. The data is 14 days at 5 minute intervals, about 200,000 documents.

| Setup | Jobs | Total model_bytes |
| --- | --- | --- |
| One job per host (a `term` query per host) | 50 | 1,280.8 MB (25.6 MB per job) |
| One job with `partition_field_name: host.name` | 1 | 28.0 MB |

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

With hundreds of jobs you cannot create them by hand in Kibana. Keep the definitions in files and deploy them through the API. The part that is easy to miss is Kibana.

### Jobs created through the API do not show up in Kibana right away

Jobs created with the Elasticsearch API have no Kibana saved object, so they do not appear in the Machine Learning UI. In the lab there was a bigger problem. An anomaly detection rule on an API-created job failed on every run with this error.

```text
No known job with id 'lab-loop-latency'
```

Calling the Kibana sync API created saved objects for 602 jobs, and the rule worked from its next run.

```bash
curl -X GET "${KIBANA_URL}/api/ml/saved_objects/sync" \
  -H "Authorization: ApiKey ${API_KEY}" -H "kbn-xsrf: true"
```

The official documentation says this sync runs automatically when Kibana starts and periodically after that. Rules fail while you wait for the next run, though, so it is safer to call it from the deployment script right after creating the jobs. If you use several spaces, call `/s/<space_id>/api/ml/saved_objects/sync` in the target space, or set the spaces a job appears in with the `update_jobs_spaces` API.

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

Health rules do not watch how close the open job count is to the node limit. Count open jobs regularly and alert at around 80% of node count × 512. The number is an example.

## Upgrades and restarts

The more jobs you have, the longer a restart takes. The official upgrade preparation guide lists closing ML jobs before the upgrade and opening them afterward as optional. Jobs can run during a rolling upgrade, but they add load to the cluster.

Instead of closing and opening jobs one by one, you can use upgrade mode. When it is on, all job and datafeed tasks stop and no new job can open.

```json
POST _ml/set_upgrade_mode?enabled=true&timeout=10m

GET _ml/info?filter_path=upgrade_mode

POST _ml/set_upgrade_mode?enabled=false&timeout=10m
```

I measured it in the lab with different numbers of open jobs.

| Open jobs | Until the enable request returned | Until all jobs were assigned again after disabling |
| --- | --- | --- |
| 14 | 1.5 seconds | About 4 seconds |
| 494 | 42.9 seconds | 96 seconds, 124 seconds on a second run |

While upgrade mode is on, jobs stay in the `opened` state but are removed from the node. The assignment explanation reads "persistent task cannot be assigned while upgrade mode is enabled.", and ML memory use drops to 0. An attempt to open a job is rejected with "Cannot perform cluster:admin/xpack/ml/job/open action while upgrade mode is enabled".

Two things to plan for. The default timeout of the enable request is 30 seconds, so with hundreds of jobs it may not finish in time. Give it a generous timeout. And for the two minutes or so after disabling, while jobs are being reassigned, detection is stopped. No alerts in that window does not mean everything is fine. Put that window in the maintenance window and the change notice.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Check job count, memory and concurrent opening limits separately.**

Jobs can wait during startup even with free memory. Compare a staggered start before deciding to repartition the workload or add capacity.

</aside>

- As jobs grow, the limit of 512 open jobs per node can arrive before memory runs out. Even when the "no room" message talks about memory, count the open jobs first.
- When job count is the limit, add ML nodes instead of making them bigger. Size so that all jobs still fit after losing one node.
- Put entities watched on the same metric at the same interval into one partitioned job. Measure the savings on your target deployment.
- Call the Kibana saved objects sync right after creating jobs through the API. Until you do, anomaly detection rules cannot find the jobs.
- Give jobs several groups along team, domain and criticality, and split health rules by criticality group.
- Turning upgrade mode on and off takes longer as the job count grows. Give the requests a generous timeout and put the time when detection is stopped in the change plan.

## References

- [Machine learning settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/machine-learning-settings)
- [Working with anomaly detection at scale](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/anomaly-detection-scale)
- [Set upgrade mode API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-set-upgrade-mode)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Sync machine learning saved objects API](https://www.elastic.co/docs/api/kibana/operation/operation-mlsync)
- [Setting up machine learning: feature visibility in spaces](https://www.elastic.co/docs/explore-analyze/machine-learning/setting-up-machine-learning)
- [Generating alerts for anomaly detection jobs](https://www.elastic.co/docs/explore-analyze/machine-learning/anomaly-detection/ml-configuring-alerts)
