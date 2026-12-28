---
title: "Sizing CPU and memory for Elastic Agent, Logstash and Fleet Server"
description: "Compare CPU time and application latency for the same workload. Size the Logstash queue for the bytes that accumulate during a downstream outage."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 07. Collector sizing
  order: 7
tags: [ingest, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Mean CPU utilization rose after you switched Agent presets. Should you switch back? Meanwhile, the Logstash queue fills sooner than expected at the same event rate. Which measurements will tell you how much CPU and disk to provision?

:::note[Scope and prerequisites]
- On December 28, 2026, we reviewed the documentation and archived results for self-managed collectors and Fleet Server on Elastic Cloud Hosted (ECH). The [self-managed](https://www.elastic.co/subscriptions) and [ECH](https://www.elastic.co/subscriptions/cloud) matrices list Elastic Agent, Logstash and Fleet Server starting at Basic and Standard respectively. The listing does not imply that ECH runs a separate Logstash server for you.
- The local comparison used Agent and Logstash 9.5.5 with Elasticsearch 9.6.0 Trial. Hardware and monitoring settings differed from the published reference test.

[Collector samples and settings](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## Elastic Agent

In [Elastic’s resource test](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements), an AWS `m7i.large` instance with 2 vCPUs and 8 GB of memory ingested a single log file as fast as possible with self-monitoring enabled. Resident set size (RSS) measures the physical memory a process occupies.

| Resource | throughput preset | scale preset |
| --- | --- | --- |
| CPU | about 67% | about 20% |
| RSS memory | about 280MB | about 220MB |
| Write network throughput | about 3.5MB/s | about 480KB/s |

- Adding integrations increases memory use by the Agent and its processes.
- The Agent 9.0 column lists 1.5 GB on Linux, 705 MB on Windows and 775 MB on macOS. During upgrades, allow twice that space to hold the new binary as well.
- Measure CPU and memory at your actual input rate and with the integrations you plan to use. A bulk file test cannot predict that workload.

### Output performance presets

Changing the `preset` in the [Elasticsearch output settings](https://www.elastic.co/docs/reference/fleet/es-output-settings) changes several values together. The default preset is `balanced`. The values below come from the first preset table in the Fleet documentation.

| Setting | balanced | throughput | scale | latency |
| --- | --- | --- | --- | --- |
| `bulk_max_size` | 1600 | 1600 | 1600 | 50 |
| `worker` | 1 | 4 | 1 | 1 |
| `queue.mem.events` | 6400 | 25600 | 6400 | 4100 |
| `queue.mem.flush.min_events` | 1600 | 1600 | 1600 | 2050 |
| `queue.mem.flush.timeout` (s) | 10 | 5 | 20 | 1 |
| `idle_connection_timeout` (s) | 3 | 15 | 1 | 60 |

- In the second table, `queue.mem.events` is 3,200 for `balanced` and `scale` and 12,800 for `throughput`. Both tables include 9.5. Check the Agent version, the active output policy and the queue size each component uses. The 9.5.5 comparison below selected presets by name. The archived results do not establish whether the queue sizes matched the first table.
- In the documented large-file test, `throughput` processed about four times as many events per second (EPS) as `balanced`. The `scale` preset was similar to `balanced` and `latency` was about 20% lower. The 16,000-event comparison below used a different setup, so these ratios do not carry over.
- `queue.mem.events` sets the event capacity of the memory queue. Memory use depends on event size too. Neither [Fleet-managed nor standalone Agent](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison) lets users configure an internal disk queue. Check separately whether the source file remains available for replay.

Use these presets as starting points. Rule out configurations that exceed the application latency or memory budget.

| Host | Preset |
| --- | --- |
| Regular business servers with few logs | balanced or scale |
| Thousands to tens of thousands of hosts | Check connection count and memory use with `scale` |
| Dedicated Agents for syslog or high-volume reception | throughput |
| Small volumes of events where detection latency matters | latency |

## Logstash

### JVM heap

Follow the [Logstash JVM guidance](https://www.elastic.co/docs/reference/logstash/jvm-settings) and set aside memory for the operating system and other processes first.

- For a typical ingest workload, start with a JVM heap of 4 to 8 GB.
- A small heap can raise CPU use through frequent garbage collection (GC). Where memory permits, try a larger heap in a test environment and compare GC frequency and throughput.
- The guide gives 50–75% of physical memory as a range for the upper limit, depending on the host.
- Set `Xms` and `Xmx` to the same value.

Leave memory outside the JVM heap for memory-mapped files when using a persistent queue (PQ).

### Pipeline settings

See the [Logstash settings reference](https://www.elastic.co/docs/reference/logstash/logstash-settings-file) for the defaults. The `pipeline.batch.metrics.sampling_mode` setting has been in technical preview since 9.2. Its default, `minimal`, samples a subset of batches. We used external counters for throughput and CPU time and did not measure the overhead of that feature.

| Setting | Default | When to adjust |
| --- | --- | --- |
| `pipeline.workers` | Processors available to the JVM | Check spare CPU and downstream backpressure first. If workers spend time waiting for I/O, try more workers than cores. |
| `pipeline.batch.size` | 125 | Measure throughput, memory and waiting time together as you increase the batch size |
| In-flight events | `workers` × `batch.size` | Factor into heap sizing |

The [Logstash tuning guide](https://www.elastic.co/docs/reference/logstash/tuning-logstash) recommends checking `worker_utilization`. A value consistently near 100 means the workers spend nearly all their time on filters and outputs. They may be waiting on downstream responses. Check `worker_millis_per_event` by plugin alongside CPU utilization.

### Persistent queue disk

The [Logstash persistent queue guide](https://www.elastic.co/docs/reference/logstash/persistent-queues) explains that PQs are off by default. With `queue.type: persisted`, the `queue.max_bytes` limit applies per pipeline. The guide suggests 1.10 as a starting factor for serialization.

In this worked example, 1 KB is 1,000 bytes and 1 GB is one billion bytes. At 1,000 events per second and 1 KB per event, a complete output outage of 12 hours (43,200 seconds) leaves 43.2 GB of raw input. Multiplying by 1.10 gives 47.52 GB. Allow separately for the existing backlog and operating headroom.

```text
queue.max_bytes ≈ events per second × raw bytes per event × outage seconds × serialization factor
```

- In the guide’s plaintext example, 1,212 bytes become 1,416 bytes in the queue, a factor of about 1.17. At the same 1,000 events per second for 12 hours, this larger sample would occupy about 61.17 GB after serialization. Derive the factor from raw and serialized sizes in your own sample. If you use the serialized size directly, apply no further multiplier.
- Compare the sum of `queue.max_bytes` across pipelines sharing a disk with the available space. The [Logstash deployment guide](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash) recommends RAID for on-premises disk redundancy.
- Use the time you must keep accepting events with the output unavailable. After recovery, check that the pipeline can drain the backlog while handling new input.

### Node count

Suppose the peak is 25,000 events per second and one node sustains 10,000 with the same pipeline. Round 2.5 up to three nodes and add a spare for a total of four. With one unavailable, the other three have a combined capacity of 30,000 events per second. At peak input that leaves a theoretical 5,000 events per second to drain a backlog.

```text
nodes needed = ceil(peak EPS / EPS one node handles reliably) + 1
```

- Measure sustained EPS per node with representative input and the intended pipeline, using the procedure below. Uneven load or a blocked output can consume the apparent headroom.
- The `+1` is headroom so the rest can handle the peak while one node is being upgraded or is lost. The deployment guide recommends at least two nodes for high availability.
- A persistent queue adds disk writes and checkpoints. Include production queue settings in the test. The PQ does not replicate events to other nodes. Even if the remaining nodes accept new input, check delivery of events queued on the failed node separately.

## Fleet Server

The [Fleet Server sizing table](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability) lists minimum resources for Elastic Cloud Hosted. The memory figures are totals you can distribute across availability zones.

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

- Elastic checks whether Agents reach `Healthy` after installation, upgrades, policy changes and adding or removing integrations. That criterion cannot establish time to searchability or ingest throughput. In a self-managed environment, verify management operations and data collection separately on your own configuration.
- A Fleet instance supports up to 1,000 Agent policies. For 10,000 or more Agents, the same page recommends setting Elasticsearch’s `xpack.security.authc.api_key.cache.max_keys` to twice the maximum Agent count. Check for frequent evictions where you manage the cache settings.
- For [Fleet Server availability](../03-no-gap-ingest/#fleet-server), run several instances behind a load balancer.

## syslog relays and Kafka

- On a relay, measure CPU with filtering and transport encryption enabled. With output completely stopped and spare queue capacity, divide queue growth in bytes by the number of events actually enqueued to estimate bytes per event. If some events still leave the queue, net growth alone cannot establish that size.
- For each Kafka partition, estimate how many compressed bytes one copy retains under the [topic’s retention policy](https://kafka.apache.org/43/configuration/topic-configs/). Multiply by the [number of copies, including the leader](https://kafka.apache.org/43/design/design/), then add the estimates across partitions. Skip this multiplier if the recorded total already includes all copies. Check free space where the largest partition resides and reserve additional capacity for recovery.

<span id="what-does-each-preset-cost-for-the-same-file"></span>

<span id="resource-use-by-preset-for-the-same-file"></span>

## Resource use by preset for equal-sized batches

We recalculated the table from archived runs. Elasticsearch stayed up and the preset order was fixed, so we could not isolate order effects.

On December 18, 2026, Agent 9.5.5 and Elasticsearch 9.6.0 shared a Rancher Desktop Linux VM (arm64, 2 vCPUs, 5.79 GiB). Each run started a fresh Agent with self-monitoring off. It read 16,000 synthetic lines of 512 bytes each through `filestream`. The [input generator](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/collect.py) wrote a run and configuration label, a sequence number and 479 copies of the character `x` on each line. The batch totaled 8,192,000 bytes including newlines. The table shows two direct runs without an outage.

| [Preset](https://www.elastic.co/docs/reference/fleet/es-output-settings) | Searchable EPS, runs 1 / 2 | Mean Agent CPU (%) | Peak sampled RSS (MiB) |
| --- | --- | --- | --- |
| balanced | 4,270 / 6,956 | 11.2 / 16.5 | 467 / 470 |
| throughput | 11,626 / 11,616 | 29.0 / 26.4 | 524 / 525 |
| scale | 6,844 / 6,838 | 16.6 / 16.1 | 480 / 460 |
| latency | 5,734 / 4,285 | 25.2 / 21.1 | 451 / 457 |

- Divide 16,000 by the seconds from making the file visible until the first poll that found all documents. The `balanced` runs differed by 2,686 EPS. Refresh timing and polling roughly every 0.45 seconds affect short batches disproportionately. To test per-event delay with `latency`, feed a steady trickle and time each document separately.
- CPU is the increase in Agent container CPU time divided by elapsed time, expressed as a percentage of one core. We read the CPU counter after each count, so the measurement intervals differ slightly. For RSS we summed `VmRSS` across container processes at each poll and kept the maximum. Shared pages can count twice and peaks between samples can escape detection.
- The `throughput` preset had the highest mean CPU utilization and peak sampled RSS in both runs. For 16,000 events, [container CPU time](https://docs.kernel.org/admin-guide/cgroup-v2.html) was 399.024 / 363.814 ms for `throughput` versus 420.825 / 380.311 ms for `balanced`. Dividing the first run’s CPU times by 16,000 gives about 24.94 and 26.30 µs per event respectively. A preset changes several settings together. Two runs cannot establish long-term cost or isolate the effect of any one setting.

We sent synthetic logs of the same size and count through Logstash 9.5.5 with a 512 MiB test heap and two workers. Time to the first full count was 6.59 / 3.70 seconds with a memory queue and 4.78 / 3.79 seconds with a [persistent queue](https://www.elastic.co/docs/reference/logstash/persistent-queues). We observed a full count earlier with the persistent queue only in the first run. In the second run we cannot tell which batch became searchable first. The transition occurred between 3.2600 and 3.7025 seconds for the memory queue and between 3.3213 and 3.7918 seconds for the persistent queue. Those intervals overlap. The 0.09-second gap is between the first polls that found all events.

Each queue type started with a fresh JVM. Worker count and checkpoint settings stayed fixed. These comparisons cannot isolate disk write costs, throughput per core or the cost of checkpointing every write. Measure sustained capacity with a production-sized queue.

[Environment and settings](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation) · [Raw samples](https://github.com/Munsik/engineering-notes/tree/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/samples) · [Calculations](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/field-validation/report.py)

In each of the eight direct runs and four Logstash runs, we waited three seconds after the first count of 16,000, refreshed the index and reconciled the sequence numbers. Each check found 16,000 distinct numbers with no omissions or duplicates. Later retries and application response times were outside the observation window.

[Key takeaway](#key-takeaway)

## Measuring throughput yourself

Before settling on a node count, check how quickly the queue grows during an outage and how quickly it drains after recovery.

1. Prepare one Logstash node with the same hardware, pipelines, PQ settings and JVM heap as production.
2. Generate synthetic events matching the expected sizes and field distribution. Record raw bytes and event counts for normal and peak loads separately.
3. Use an isolated Elasticsearch target comparable to production. Repeat with a discard output in the test environment. If the rates differ materially, inspect output latency and retries.
4. Change `pipeline.workers` and `pipeline.batch.size` one at a time, and record flow metrics (`input_throughput`, `worker_utilization`, `queue_backpressure`), CPU and heap.
5. Raise the input rate in steps. Find the rate that meets the latency target without sustained queue growth. Workers may be busy waiting for output even with spare CPU. Scale the test setup to the proposed node count. Repeat the peak load with one node unavailable and verify that the backlog drains within the recovery target.

On a representative test host, compare CPU, memory and application latency under the same load for several days with and without the Agent integrations.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**CPU time per event can fall even when average CPU utilization rises.**

Compare CPU time for equal event counts before reverting a preset. For both 16,000-event batches, `throughput` had higher average CPU utilization and used less total CPU time than `balanced`. The first run used 399.024 ms and 420.825 ms respectively. We did not measure application response time. Check application latency and memory on the same input and hold off on the change if either exceeds its limit.

For an output outage, multiply the bytes that accumulate in the queue per second by the required outage duration in seconds. At a fixed event rate, larger queued events fill the disk sooner. Revisit capacity if the disk would fill before the required time.

</aside>

| Component | Starting point | How to adjust |
| --- | --- | --- |
| Agent | Use the reference test to start with `balanced` or `scale` | Compare CPU time and application latency on the same input |
| Logstash | Heap of 4 to 8 GB, workers based on processors available to the JVM, at least 2 nodes for high availability | Test failover capacity with representative samples |
| Logstash PQ | Outage seconds × raw bytes per second × serialization factor | Verify the factor with representative events |
| Fleet Server | Check minimum resources and redundancy | Verify Agent health after a policy change at the intended scale |

## References

- [Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output settings: Performance tuning](https://www.elastic.co/docs/reference/fleet/es-output-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
