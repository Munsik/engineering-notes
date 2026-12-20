---
title: "Sizing CPU and memory for Elastic Agent, Logstash and Fleet Server"
description: "Measure throughput, event size, CPU and memory on representative input. Size disk buffers for the outage duration the pipeline must absorb."
translatedFrom: d17da638302c3e791a1189a4ab8d785bc92a30e7
sidebar:
  label: 07. Collector sizing
  order: 7
---

The event rate is steady, yet the queue fills sooner than forecast. Which sample should you use to size CPU for normal parsing, and which tells you how much disk you need during an outage?

:::note[Scope]
- Checked December 20, 2026 for self-managed collectors and Fleet Server on Elastic Cloud Hosted (ECH). The local runs used Agent and Logstash 9.5.5 with Elasticsearch 9.6.0. The [self-managed](https://www.elastic.co/subscriptions) and [ECH](https://www.elastic.co/subscriptions/cloud) matrices list Elastic Agent, Logstash and Fleet Server starting at Basic and Standard respectively. The listing does not imply that ECH runs a separate Logstash server for you.
- The published reference test and the local file test below used different hardware and monitoring settings.

[Collector samples and settings](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## Elastic Agent

These are measurements from the official documentation. A single log file was collected as fast as possible on an AWS `m7i.large` (2 vCPU, 8GB memory), with self-monitoring included ([Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)).

| Resource | throughput preset | scale preset |
| --- | --- | --- |
| CPU | about 67% | about 20% |
| RSS memory | about 280MB | about 220MB |
| Write network throughput | about 3.5MB/s | about 480KB/s |

- Memory usage grows with each integration you add (same page).
- Disk is 1.5GB on Linux (9.0), 705MB on Windows and 775MB on macOS, and twice that is needed during upgrades to download the new binary (same page).
- Measure CPU and memory at your actual input rate and with the integrations you plan to use. A bulk file test cannot predict that workload.

### Output performance presets

The Elasticsearch output changes related settings all at once with `preset`. The default is `balanced` ([Elasticsearch output settings](https://www.elastic.co/docs/reference/fleet/es-output-settings)).

| Setting | balanced | throughput | scale | latency |
| --- | --- | --- | --- | --- |
| `bulk_max_size` | 1600 | 1600 | 1600 | 50 |
| `worker` | 1 | 4 | 1 | 1 |
| `queue.mem.events` | 6400 | 25600 | 6400 | 4100 |
| `queue.mem.flush.min_events` | 1600 | 1600 | 1600 | 2050 |
| `queue.mem.flush.timeout` (s) | 10 | 5 | 20 | 1 |
| `idle_connection_timeout` (s) | 3 | 15 | 1 | 60 |

- The table shows the current presets for a 9.6 deployment. The older table gives `queue.mem.events` as 3,200 for balanced and scale and 12,800 for throughput. Check the effective output settings if you kept an older policy.
- In the documented large-file test, events per second (EPS) were roughly four times higher with throughput than with balanced, similar with scale and about 20% lower with latency. The local 16,000-event runs below used a different setup.
- `queue.mem.events` sets the event capacity of the memory queue. Memory use depends on event size too. Neither [Fleet-managed nor standalone Agent](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison) lets users configure an internal disk queue. Check separately whether the source file remains available for replay.

How to choose:

| Host | Preset |
| --- | --- |
| Regular business servers with few logs | balanced or scale |
| Thousands to tens of thousands of hosts | scale (fewer connections and less memory) |
| Dedicated Agents for syslog or high-volume reception | throughput |
| Small volumes of events where detection latency matters | latency |

## Logstash

### JVM heap

The official recommendations ([Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)):

- For typical ingest, set the heap between 4GB and 8GB.
- A heap that is too small causes frequent GC and wastes CPU. You can check by doubling the heap and seeing whether performance improves.
- Leave room for the OS and other processes. The 50–75% of physical memory in the guide is a range for the upper limit, which depends on the host.
- Set `Xms` and `Xmx` to the same value.

Leave memory outside the JVM heap for memory-mapped files when using a persistent queue (PQ).

### Pipeline settings

See the [Logstash settings reference](https://www.elastic.co/docs/reference/logstash/logstash-settings-file) for the defaults. The `pipeline.batch.metrics.sampling_mode` setting has been in technical preview since 9.2. Its default, `minimal`, samples a subset of batches. We used external counters for throughput and CPU time and did not measure the overhead of that feature.

| Setting | Default | When to adjust |
| --- | --- | --- |
| `pipeline.workers` | Processors available to the JVM | Increase it if events back up while filters and outputs are not using all the CPU. If outputs spend a lot of time waiting on I/O, it can be higher than the core count |
| `pipeline.batch.size` | 125 | Measure throughput, memory and waiting time together as you increase the batch size |
| In-flight events | `workers` x `batch.size` | Factor into heap sizing |

These come from [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash). The same page recommends using flow metrics as the basis for tuning. A `worker_utilization` that stays near 100 means every worker is tied up in filter and output processing.

### Persistent queue disk

The [Logstash persistent queue guide](https://www.elastic.co/docs/reference/logstash/persistent-queues) suggests 1.10 as a starting factor for serialization overhead. Taking 1 KB as 1,000 bytes, 1,000 events per second for 12 hours produce 43.2 GB of input. A factor of 1.10 gives 47.52 GB. Budget operating headroom separately.

```text
queue.max_bytes ≈ events per second × raw bytes per event × outage seconds × serialization factor
```

- In the guide’s plaintext example, 1,212 bytes become 1,416 bytes in the queue, a factor of about 1.17. Compare raw and serialized bytes for your own sample. Check that the sum of `queue.max_bytes` across pipelines sharing a disk fits in its available space.
- Make the disk redundant (RAID on premises) ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- Set "time to hold out" from your target response time for Elasticsearch outages. If it has to last through a weekend, that is tens of hours.

### Node count

Allow for one unavailable node at peak. Suppose the peak is 25,000 events per second and one node sustains 10,000 with the same pipeline. Round 2.5 up to three nodes, then add a spare. Four nodes is an illustrative calculation.

```text
nodes needed = ceil(peak EPS / EPS one node handles reliably) + 1
```

- Measure "EPS one node handles reliably" yourself, with representative samples and the same pipelines as production, using the procedure below. Do not use numbers from other environments.
- The `+1` is headroom so the rest can handle the peak while one node is being upgraded or is lost. The deployment guide recommends at least two nodes for high availability.
- A persistent queue adds disk writes and checkpoints. Include the production queue settings in your test.

## Fleet Server

This is the official scalability table for Elastic Cloud Hosted ([Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)). Memory is the total across zones.

| Agents | Fleet Server memory | Fleet Server vCPU | Elasticsearch hot tier | Kibana memory |
| --- | --- | --- | --- | --- |
| 2,000 | 2GiB | 8 | 16GiB RAM, 8 vCPU | 4GiB |
| 5,000 | 2GiB | 8 | 16GiB RAM, 8 vCPU | 4GiB |
| 10,000 | 4GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 15,000 | 8GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 25,000 | 8GiB | 8 | 32GiB RAM, 16 vCPU | 4GiB |
| 50,000 | 16GiB | 16 | 256GiB RAM, 96 vCPU | 16GiB |
| 75,000 | 16GiB | 16 | 256GiB RAM, 96 vCPU | 16GiB |
| 100,000 | 32GiB | 24 | 512GiB RAM, 128 vCPU | 32GiB |

- The table comes from regular tests on Elastic Cloud, judged by whether Agents become `Healthy` after installation, upgrades, policy changes, and adding and removing integrations (same page). If you cannot reproduce the same environment on self-managed infrastructure, leave headroom.
- A Fleet instance supports up to 1,000 Agent policies. For 10,000 or more Agents, the same page recommends setting Elasticsearch’s `xpack.security.authc.api_key.cache.max_keys` to twice the maximum Agent count. Check for frequent evictions where you manage the cache settings.
- For availability, run several Fleet Servers behind a load balancer ([03](../03-no-gap-ingest/#fleet-server)).

## syslog relays and Kafka

- On a relay, measure CPU with filtering and transport encryption enabled. Divide actual queue growth in bytes during an outage by the number of events received to estimate disk use per event.
- For Kafka, estimate storage from compressed bytes actually written over the retention period and the number of copies per partition. Check free space where the largest partition resides and reserve additional capacity for recovery.

<span id="what-does-each-preset-cost-for-the-same-file"></span>

## Resource use by preset for the same file

We recalculated the table from archived runs. Elasticsearch stayed up and the preset order was fixed, so we could not isolate order effects.

On December 18, 2026, Agent 9.5.5 and Elasticsearch 9.6.0 shared a Rancher Desktop Linux VM (arm64, 2 vCPUs, 5.79 GiB). Each run started a fresh Agent with self-monitoring off and read 16,000 lines of 512 bytes each through `filestream`. Each cell shows the two direct runs without an outage.

| [Preset](https://www.elastic.co/docs/reference/fleet/es-output-settings) | Searchable EPS, runs 1 / 2 | Mean Agent CPU (%) | Peak sampled RSS (MiB) |
| --- | --- | --- | --- |
| balanced | 4,270 / 6,956 | 11.2 / 16.5 | 467 / 470 |
| throughput | 11,626 / 11,616 | 29.0 / 26.4 | 524 / 525 |
| scale | 6,844 / 6,838 | 16.6 / 16.1 | 480 / 460 |
| latency | 5,734 / 4,285 | 25.2 / 21.1 | 451 / 457 |

- Divide 16,000 by the seconds from making the file visible until the first poll that found all documents. The `balanced` runs differed by 2,686 EPS. Refresh timing and polling roughly every 0.45 seconds affect short batches disproportionately. To test per-event delay with `latency`, feed a steady trickle and time each document separately.
- CPU is the increase in Agent container CPU time divided by elapsed time, expressed as a percentage of one core. We read the CPU counter after each count, so the measurement intervals differ slightly. For RSS we summed `VmRSS` across container processes at each poll and kept the maximum. Shared pages can count twice and peaks between samples can escape detection.
- `throughput` had the highest mean CPU utilization and peak sampled RSS in both runs. Yet the [container CPU time](https://docs.kernel.org/admin-guide/cgroup-v2.html) consumed for 16,000 events was 399.024 / 363.814 ms for `throughput` versus 420.825 / 380.311 ms for `balanced`. Completing a batch sooner can raise average utilization even as total CPU time falls. For contention, check application latency during the batch. For processing cost, compare CPU time for equal event counts. Two runs cannot establish long-term cost.

With Logstash 9.5.5 (a 512 MiB test heap and two workers), completion took **6.59 / 3.70 seconds** with a memory queue and **4.78 / 3.79 seconds** with a [persistent queue](https://www.elastic.co/docs/reference/logstash/persistent-queues). The first full count for the persistent queue came earlier in run one and 0.09 seconds later in run two, less than one poll. Each queue started with a fresh JVM, so these runs cannot isolate the cost of disk writes. Measure sustained capacity with a production-sized queue under load. Worker count and checkpoint policy stayed fixed. The test cannot establish throughput per core or the cost of checkpointing every write.

[Environment and settings](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation) · [Raw samples](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/samples) · [Calculations](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/report.py)

## Measuring throughput yourself

These are the steps I use.

1. Prepare one Logstash node with the same specs as production. Keep the pipelines, PQ settings and JVM heap the same as production too.
2. Generate synthetic events matching the expected sizes and field distribution. Record raw bytes and event counts for normal and peak loads separately.
3. Use an isolated Elasticsearch target comparable to production. Repeat with a discard output in the test environment. If the rates differ materially, inspect output latency and retries.
4. Change `pipeline.workers` and `pipeline.batch.size` one at a time, and record flow metrics (`input_throughput`, `worker_utilization`, `queue_backpressure`), CPU and heap.
5. Raise the input rate in steps. Find the rate that meets the latency target without sustained queue growth. Workers may be busy waiting for output even with spare CPU. Scale the test setup to the proposed node count. Repeat the peak load with one node unavailable and verify that the backlog drains within the recovery target.

On a representative test host, compare CPU, memory and application latency under the same load for several days with and without the Agent integrations.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Compare CPU time for equal event counts when sizing a collector.**

Higher average CPU need not mean more CPU time per event. In both 16,000-event runs, `throughput` used less total CPU time than `balanced`. Compare CPU time for equal event counts and check application latency. Size outage storage from the bytes that actually accumulate in the queue.

</aside>

| Component | Starting point | How to adjust |
| --- | --- | --- |
| Agent | Official measurements, preset balanced or scale | Compare both configurations under the same load |
| Logstash | 4GB to 8GB heap, workers based on processors available to the JVM, at least two nodes for high availability | Test failover capacity with representative samples |
| Logstash PQ | Outage seconds × raw bytes per second × serialization factor | Verify the factor with representative events |
| Fleet Server | Use the sizing table and check redundancy | Grow with the number of Agents |

## References

- [Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output settings: Performance tuning](https://www.elastic.co/docs/reference/fleet/es-output-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
