---
title: "Diagnosing Elasticsearch node exits and JVM or OS memory errors"
description: "Align Elasticsearch, JVM and operating system logs with the process exit time. Check what the exit code and container state establish, then investigate HTTP 429 separately."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Node failures
  order: 3
tags: [incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

The node is back, but its last log entry says nothing about a failure. A dashboard shows HTTP 429 at about the same time. Did that request bring the node down?

:::note[Scope]
On December 28, 2026, we checked the archived results against the documentation for self-managed Elasticsearch 9.x on Linux. On December 20, with security disabled, we sent [seven diagnostic requests](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-triage.console) to the nodes that started in an [isolated 9.6.0 Basic lab](https://github.com/Munsik/engineering-notes/tree/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit). With security enabled, check the cluster `monitor` privilege for the APIs below. The host configuration steps do not apply to Hosted. We excluded the earlier Hosted 9.5.5 test because the individual responses were unavailable.
:::

[Key takeaway](#key-takeaway)

## First, find out how the node stopped

Find the previous process ID and its start and exit times in the service manager or container records. Use one time zone and align the Elasticsearch, Java Virtual Machine (JVM) and operating system logs with the exit time. If the process stayed up but left the cluster, investigate [cluster membership](../07-unstable-cluster/) first.

| Evidence | What to check next |
| --- | --- |
| Exit code 143 | Check who requested the stop, the deployment history and the shutdown completion message. In a [test with two child shells](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/exit-status.sh), the parent saw 143 both for an explicit `exit 143` and for a shell that sent itself SIGTERM. Both runs agreed. |
| `OutOfMemoryError: Java heap space` | [Object allocation on the Java heap failed](https://docs.oracle.com/en/java/javase/21/troubleshoot/troubleshooting-memory-leaks.html). The error alone proves neither a leak nor an exit. The [heap dump](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) defaults to the data directory in 9.0 and the logs directory from 9.1. Check the effective `-XX:HeapDumpPath`. |
| Abrupt end to the log | Check that the process IDs and start times in the kernel and container logs refer to the same process. In [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html), the increase in `oom_kill` in `memory.events.local` counts processes in that group killed by an out-of-memory (OOM) killer. Compare readings within the lifetime of one group. The count excludes child groups and cannot identify which process caused the pressure. |
| Long garbage collection (GC) pause and delayed response | Compare [GC logs](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure) with heap usage after collection. A long pause alone does not establish a restart. |

## What a search for exit code 137 misses

On December 18 we started four isolated Elasticsearch 9.6.0 containers in sequence with networking off, a fixed 512 MiB heap and `AlwaysPreTouch`. We checked the [original code](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py) against the [exit records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/exit.json).

| Condition | Exit code, runs 1 / 2 | `State.OOMKilled`, runs 1 / 2 |
| --- | --- | --- |
| 1,400 MiB, SIGKILL after startup message | 137 / 137 | false / false |
| 384 MiB, exit during startup | 70 / 70 | true / true |

Compared with Docker’s flag in these four records, a rule that selects only 137 would misclassify both forced stops as OOM and miss both cases with `OOMKilled=true`. Code 70 alone cannot establish the cause either. The [original test](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks) varied both the memory limit and whether we forced a stop.

On December 20 we started two fresh containers in sequence per run without forcing a stop. We fixed the CPU limit at two cores and the heap at 512 MiB, kept `AlwaysPreTouch` on and allowed no additional swap. We varied only the [memory limit](https://docs.docker.com/engine/containers/resource_constraints/). We deliberately set the lower limit of 384 MiB below the heap size to examine startup failure. [Run one](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run1.json) and [run two](https://github.com/Munsik/engineering-notes/blob/53e50eed434bb0cca4006ee1f8e9b4f48ce3ced5/labs/operations/node-exit/raw/run2.json) agreed.

| December 20 limit | State at inspection | Diagnostic responses per run |
| --- | --- | --- |
| 1,400 MiB | Running in both runs, `OOMKilled=false` | HTTP 200 for all seven |
| 384 MiB | Exited during startup in both runs, code 70 and `OOMKilled=true` | No diagnostic responses recorded |

The version and license checks on each running node were separate from the seven diagnostics. We excluded `State.ExitCode` of zero for a running container from the exit results. Neither experiment captured host kernel logs, so the ID of the process killed by the kernel remains unknown. We did not exhaust the heap of a running JVM.

Before replacing the container, use [`docker inspect`](https://docs.docker.com/reference/cli/docker/inspect/) to save the relevant state and limits. Keep these records private and collect kernel logs for the same interval.

[Key takeaway](#key-takeaway)

## Circuit breaker 429

When a [circuit breaker](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors) rejects a request, look for HTTP 429 with `circuit_breaking_exception`. The [default limits](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) below are percentages of the heap. Breakers cannot track every allocation. Raising a limit reduces the safety margin.

| Breaker in the error | Default and scope |
| --- | --- |
| parent | 95% with real memory accounting by default. With `indices.breaker.total.use_real_memory=false`, 70% for reservations by child breakers |
| request | 60% for per-request structures such as large aggregations |
| fielddata | 40% for loading field data into heap |
| inflight_requests | 100% for incoming requests, still subject to the parent limit |

On both nodes that started on December 20, all four breakers showed `tripped` of zero when sampled. The startup test did not induce a 429. Counters from a new process cannot establish whether the previous process rejected a request.

Use [node stats](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats) to check how much each cumulative `breakers.*.tripped` count increased within the same process during the incident. [Full queues](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) and [indexing pressure](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/indexing-pressure-settings) can also produce 429s. For `es_rejected_execution_exception`, use the reason to decide whether to reduce [search concurrency](../05-slow-cluster/) or [bulk size](../../data/04-shards-and-bulk/) and retest.

## Check whether the heap recovers

The [node list](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) shows `heap.percent` for the whole heap at an instant. For [JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure), repeat this request on the same node.

```console
GET _nodes/stats/jvm?filter_path=nodes.*.name,nodes.*.jvm.mem.pools.old
```

For the old generation, calculate `100 × used_in_bytes / max_in_bytes`. Skip the calculation if the maximum is missing or nonpositive. Both nodes that started on December 20 reported 21% total heap usage in the first JVM sample. Old generation usage was 13.18% and 13.79%, a difference of 0.61 percentage points. A startup sample from each of two nodes cannot show how either recovers under load.

If pressure stays above 85%, reduce the load. If it spikes only when a dashboard opens, compare [running search tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) with [hot threads](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads). The task list API is experimental. If pressure stays high during quiet periods, review shard and field counts. [Diagnostic output](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) captures a point in time. Keep it with incident logs and out of public forums because it may identify hosts.

## Check host limits alongside heap size

The [JVM guide](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings) recommends automatic sizing based on roles and available memory. If setting heap manually, keep `Xms` and `Xmx` equal. In a container use 50% of the memory available inside it as an upper bound. Combined heaps on a shared host should also stay within 50% of available memory. Off-heap network buffers and the filesystem cache need room too.

| [Linux check](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration) | What to verify |
| --- | --- |
| [Swap](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/setup-configuration-memory) | Disable where possible. If using memory locking, check `process.mlockall` in [node info](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info). Do not assume it covers off-heap memory. |
| [File descriptors](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/file-descriptors) and [threads](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) | Verify that the service account can open at least 65,535 files and create at least 4,096 threads. Check the service limits even if the login shell looks fine. |
| [TCP retransmission](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/system-config-tcpretries) | Lowering `net.ipv4.tcp_retries2` can speed up failure detection but affects other TCP connections too. Avoid applying the example value of 5 indiscriminately on unreliable networks. |

Distinguish the [bootstrap check](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/bootstrap-checks) from the [recommendation](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count). For memory-mapped storage on Linux the check requires 262144 mappings, while Elastic recommends at least 1048576. On systemd distributions the RPM and Debian packages set 262144 in 9.0 through 9.5 and 1048576 from 9.6.

:::note[Correction]
We withdrew the claim that one file always takes precedence across distributions. We removed the earlier Ubuntu results because the original execution records were unavailable. To override the packaged value, consolidate the setting in `/etc/sysctl.d/elasticsearch.conf` and check for duplicate entries. Read the effective value with `sysctl vm.max_map_count` after upgrades or reboots.
:::

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If the process exited, use the exit time to align the JVM and operating system records.**

Before replacing a container, save the previous process ID, start and exit times, container state and memory limit. Even if exit code 137 and HTTP 429 appeared together, they cannot establish that memory ran out or why the process stopped.

If the same process kept running, do not report a JVM crash. First check whether the node left the cluster. Investigate the 429 separately. Compare the reason in the response with the increase in breaker trips or thread pool rejections for that process.

</aside>
