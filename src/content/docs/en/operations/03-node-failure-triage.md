---
title: "Diagnosing Elasticsearch node exits and JVM or OS memory errors"
description: "Align Elasticsearch, JVM and OS logs at the time of exit. A circuit breaker can return HTTP 429 while the node is still running."
translatedFrom: 35c65ecd053df6a524206b8c715f2151166e19d8
sidebar:
  label: 03. Node failures
  order: 3
---

A node restarts with no final error in the Elasticsearch log. Which timestamps can distinguish a JVM exit from an operating system termination?

:::note[Correction · December 19, 2026]
The previous version generalized the precedence of one file to all distributions. The test covered Ubuntu 24.04. Elsewhere, inspect the symlink and TuneD settings and check the effective value after reboot.
:::

:::note[Scope]
- Elasticsearch 9.x on Linux. The official documentation was rechecked in November 2026.
- The commands are in [`labs/operations/node-triage.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/node-triage.console).
- All commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026 and returned 200. The OS commands could not be run on the lab and were not checked.
:::

[Key takeaway](#key-takeaway)

## Memory layout

| Area | Size | When it runs out |
| --- | --- | --- |
| JVM heap | Set automatically from node roles and memory by default. If you set it yourself, keep it at or below 50% of physical memory and below the compressed oops threshold (26GB is safe on most systems, 30GB on some) | Circuit breaker 429s, more GC, JVM OOM |
| off-heap (network buffers, direct memory) | Outside the heap | Process memory grows, OS OOM killer |
| OS page cache | All remaining memory | Search and indexing slow down when it shrinks (the node does not die) |

Source: [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings). The same page recommends automatic heap sizing and says that if several nodes share a host, their combined heap should not exceed 50% of memory.

## First, find out how the node stopped

| Evidence | Meaning | Where to check |
| --- | --- | --- |
| Exit code 143 and a shutdown message | A SIGTERM is possible. Verify who requested the stop and whether it finished | Service or container termination reason, shutdown completion log and deployment history |
| `OutOfMemoryError` in the log, an `.hprof` file was created | JVM heap OOM | Heap dump location (the logs directory by default from 9.1, the data directory on 9.0) |
| Log stops abruptly, `Out of memory: Killed process` in the kernel log | OS OOM killer | `dmesg -T`, `journalctl -k` |
| Long GC pauses and no response at the end of the log, then a restart | GC could not reclaim heap and the node stalled | GC log, heap graph in monitoring |

In [two runs on Linux with Bash 5.2.37](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/operations/exit-status.sh), one child shell exited explicitly with `exit 143` and another sent itself SIGTERM. The parent saw 143 in both cases on both runs. The exit code alone cannot establish what signal Elasticsearch received. The default heap dump location is in [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings).

If the kernel killed the process, check host memory pressure and the container limit at that time. Include memory outside the heap and other processes sharing the limit. The process selected for termination may have been a bystander.

## Circuit breaker 429

A circuit breaker protects the node by rejecting a request when it expects the request to push past a heap limit. Rejected requests get HTTP 429 and `circuit_breaking_exception` ([Circuit breaker errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)).

| Breaker | Default limit |
| --- | --- |
| parent | 95% of heap with `indices.breaker.total.use_real_memory: true` (the default), otherwise 70% |
| request (per-request structures such as aggregations) | 60% of heap |
| fielddata | 40% of heap |
| inflight_requests (size of requests in transit) | 100% of heap (bounded by parent) |

Source: [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings).

```console
GET _cat/circuit_breaker?v
GET _nodes/stats?filter_path=nodes.*.name,nodes.*.breakers.*.tripped,nodes.*.breakers.*.estimated_size,nodes.*.breakers.*.limit_size
```

Node stats on 9.5.5 also show `model_inference` and `eql_sequence` breakers (checked locally). `[parent]`, `[request]` or `[fielddata]` in the error message tells you which breaker tripped. `[parent]` means the whole heap is high, so look at heap pressure itself rather than one request. `[request]` is usually a large aggregation.
Circuit breakers are not the only source of 429s. A full thread pool queue or going over the indexing pressure limit (10% of heap by default) also returns 429, with `es_rejected_execution_exception`. Tell them apart by the error name ([Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)).

Raising a breaker limit does not fix anything. It switches off a safeguard that protects the node, and it can lead to an OOM.

## Narrowing down heap pressure

The official documentation recommends reducing pressure if heap usage stays above 85% ([High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)).

| Step | What to check | Command |
| --- | --- | --- |
| 1 | Which node, and since when | `GET _cat/nodes?v&h=name,node.role,heap.percent,ram.percent,cpu&s=heap.percent:desc` |
| 2 | Whether GC is outside the targets (young under 50ms, old under 1 second and no more than once every 10 minutes) | GC log, `GET _nodes/stats/jvm` |
| 3 | What is running right now | `GET _tasks?detailed=true&actions=*search*`, `GET _nodes/hot_threads` |
| 4 | Structural load | Shard, field and segment counts (`GET _cluster/stats`) |
| 5 | The exact cause | A heap dump while heap usage is high |

Common causes:

| Cause | Signal | Fix |
| --- | --- | --- |
| Large aggregations (high-cardinality terms, a large `size`) | request breaker, dashboards at particular times of day | Protection settings in [06](../06-expensive-queries/), composite aggregations |
| Large bulks, too many concurrent bulks | Indexing pressure rejections, coordinating node heap | Smaller bulks ([Data 04](../../data/04-shards-and-bulk/)) |
| Too many shards, indices or fields | Heap stays high even at quiet times and does not come down | Clean up shards, size-based rollover, prevent mapping explosion |
| fielddata (aggregating on text fields) | fielddata breaker | Aggregate on keyword instead of text |

When GC keeps running but heap does not come down, the node often does not recover on its own. If you cannot cancel the request causing it, restarting that node shortens the outage. Save hot threads and tasks before the restart.

## Checking OS settings

These come from the important system configuration section of the official documentation ([Important system configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration)).

| Item | Official recommendation | How to check |
| --- | --- | --- |
| swap | Turning it off completely comes first. If you cannot, lower swappiness or use `bootstrap.memory_lock` | `GET _nodes?filter_path=**.mlockall`, `free -m` |
| `vm.max_map_count` | If lower than 1048576, set it to 1048576 | `sysctl vm.max_map_count` |
| File descriptors | At least 65,535. Applied by default in the RPM and Debian packages | `GET _nodes/stats/process?filter_path=**.max_file_descriptors` |
| Threads | At least 4,096 | `ulimit -u` |
| TCP retransmission | Lower `net.ipv4.tcp_retries2` (for example to 5) to detect failures sooner | `sysctl net.ipv4.tcp_retries2` |
| Antivirus | Exclude the data directory from scanning | [Important settings configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration) |

`vm.max_map_count` can change after a package upgrade.

- The 9.5.5 RPM and Debian packages put `vm.max_map_count=262144` in `/usr/lib/sysctl.d/elasticsearch.conf` and restart `systemd-sysctl` on install and upgrade (Elasticsearch 9.5.5 source, `distribution/packages`). The packaged value is 262144 from 9.0 to 9.5 and 1048576 from 9.6 ([vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)).
- systemd applies sysctl.d files in lexical order of file name, regardless of directory. If the same setting is in several files, the file whose name sorts last wins. A value in `/etc/sysctl.d/99-custom.conf` is overridden by `elasticsearch.conf`, which sorts later (`e` comes after `9`). A file with the same name, such as `/etc/sysctl.d/elasticsearch.conf`, replaces the package file in `/usr/lib/sysctl.d` ([systemd sysctl.d(5)](https://www.freedesktop.org/software/systemd/man/latest/sysctl.d.html)).
- For package installs, the official documentation also says to put the value in `/etc/sysctl.d/elasticsearch.conf`, the same name as the package file, and to remove any old entry in `/etc/sysctl.conf` or another sysctl.d file ([vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)). Some distributions, such as Debian 13, no longer read `/etc/sysctl.conf` at boot. `systemd-sysctl` does not read `/etc/sysctl.conf` directly. It reads it only when the distribution links it under the name `99-sysctl.conf`, and that name sorts before `elasticsearch.conf`, so the package value wins.
- Reproduced on Ubuntu 24.04 (systemd 255, procps-ng 4.0.4), with 1048576 in `/etc/sysctl.conf` and 262144 in `/usr/lib/sysctl.d/elasticsearch.conf`. Instead of installing the package, a file with the same content as the 9.5.5 package file was placed in the same location.

| How it is applied | When it runs | Result |
| --- | --- | --- |
| `systemd-sysctl` | Boot, package install and upgrade (postinst) | 262144. The package value wins |
| `sysctl --system` (procps) | When someone runs it by hand | 1048576. It reads `/etc/sysctl.conf` last |
| 1048576 in `/etc/sysctl.d/elasticsearch.conf` | Both | 1048576. The same name replaces the package file |

- Check the file names and the effective value together. For example, 1048576 in `10-map-count.conf` can be overridden by 262144 in a later `elasticsearch.conf`.
- The test above ran on Ubuntu 24.04. On other systems, check where `/etc/sysctl.d/99-sysctl.conf` actually points. The [Debian 13 release notes](https://www.debian.org/releases/trixie/release-notes/issues.html#etc-sysctl-conf-is-no-longer-honored) explain the effect of removing this link.
- [Red Hat’s public question](https://access.redhat.com/solutions/3726391) concerns RHEL 7 without TuneD and a missing or broken `/etc/sysctl.d/99-sysctl.conf` link. Check the link on your host. If TuneD is running, also check whether [`reapply_sysctl`](https://github.com/redhat-performance/tuned/blob/master/tuned-main.conf) reloads system settings after the profile takes effect. We did not reproduce the RHEL boot sequence.
- For the tested package, `/etc/sysctl.d/elasticsearch.conf` overrode the vendor file of the same name. Check the effective value with `sysctl vm.max_map_count` after upgrades and reboots. If it differs, identify which setting was applied last.

Tuning such as THP (transparent huge pages) or glibc malloc arenas is not in the official important system configuration. Do not change these without evidence.

## What a search for exit code 137 misses

On December 18, 2026, we started fresh Elasticsearch 9.6.0 containers on Rancher Desktop with networking disabled, a fixed 512 MiB heap and `AlwaysPreTouch`. We varied the memory limit and compared Docker's recorded exit states.

| Condition | Exit code, runs 1 / 2 | `State.OOMKilled`, runs 1 / 2 |
| --- | --- | --- |
| 1,400 MiB limit, SIGKILL after the startup log | 137 / 137 | false / false |
| 384 MiB limit, memory exhaustion during startup | 70 / 70 | true / true |

Both outcomes repeated exactly. Classifying only 137 as OOM would misclassify both forced stops and miss both events the runtime recorded as OOM. Code 70 alone cannot identify an OOM either. Capture `docker inspect` state, memory limits and kernel logs for the same interval before replacing the container.

This test constrained memory during startup. We did not exhaust the heap of a running JVM or the memory of the entire host. Host kernel logs were unavailable inside the container, so we could not establish which process the kernel killed.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [diagnostics.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/diagnostics.py) · [exit.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/exit.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Anchor a node investigation to the process exit time.**

A 429 response alone does not establish a JVM exit. Compare Elasticsearch, JVM and operating system logs for that interval. If the process stayed up, investigate request rejection.

</aside>

| Situation | First step |
| --- | --- |
| A node restarted | Use the shutdown evidence to tell SIGTERM, JVM OOM, OS OOM and a GC stall apart |
| Occasional 429s | Check the breaker type. `request` points to aggregations, `parent` to the whole heap |
| Heap above 85% even at quiet times | Reduce shard and field counts first. Add heap after that |
| OS OOM killer | Heap ratio, other processes, container limits |

## References

- [JVM settings](https://www.elastic.co/docs/reference/elasticsearch/jvm-settings)
- [Circuit breaker errors](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors)
- [Circuit breaker settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings)
- [Rejected requests](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests)
- [High JVM memory pressure](https://www.elastic.co/docs/troubleshoot/elasticsearch/high-jvm-memory-pressure)
- [Important system configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-system-configuration)
- [Important settings configuration](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/important-settings-configuration)
- [systemd sysctl.d(5)](https://www.freedesktop.org/software/systemd/man/latest/sysctl.d.html)
- [vm.max_map_count](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/vm-max-map-count)
- [Red Hat solution 3726391](https://access.redhat.com/solutions/3726391)
- [Debian 13 release notes 5.1.15](https://www.debian.org/releases/trixie/release-notes/issues.html)
- [TuneD · reapply_sysctl](https://github.com/redhat-performance/tuned/blob/master/tuned-main.conf)
