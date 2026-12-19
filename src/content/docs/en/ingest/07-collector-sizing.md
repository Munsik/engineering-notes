---
title: "Sizing CPU and memory for Elastic Agent, Logstash and Fleet Server"
description: "Measure throughput, event size, CPU and memory on representative input. Size disk buffers for the outage duration the pipeline must absorb."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 07. Collector sizing
  order: 7
---

Resources for the collection layer often get a rough guess, buried inside Elasticsearch sizing.
The result: Agent uses more CPU on business servers than expected, Logstash runs short on heap and loses throughput to GC, or the PQ disk fills up and input stops.
Logstash throughput varies so much with hardware, pipelines and data that numbers from another environment cannot be used as is. Start from the official figures, then adjust by measuring with your own production data.

:::note[Scope]
- Elastic Agent, Fleet Server and Logstash 9.x. The official documentation was rechecked in November 2026.
- The published reference test and the local file test below used different hardware and monitoring settings.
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
- These measurements are for "read as fast as possible". On a typical business server where logs accumulate slowly, usage is much lower.

### Output performance presets

The Elasticsearch output changes related settings all at once with `preset`. The default is `balanced` ([Elasticsearch output settings](https://www.elastic.co/docs/reference/fleet/es-output-settings)).

| Setting | balanced | throughput | scale | latency |
| --- | --- | --- | --- | --- |
| `bulk_max_size` | 1600 | 1600 | 1600 | 50 |
| `worker` | 1 | 4 | 1 | 1 |
| `queue.mem.events` | 6400 | 25600 | 6400 | 4100 |
| `queue.mem.flush.min_events` | 1600 | 1600 | 1600 | 2050 |
| `queue.mem.flush.timeout` | 10 | 5 | 20 | 1 |
| `idle_connection_timeout` | 3 | 15 | 1 | 60 |

- These values apply from Stack 9.5.2. From 8.12 to 9.5.1, `queue.mem.events` was 3200 for balanced and scale and 12800 for throughput (same page).
- The documentation says that compared with balanced, throughput gives about 4 times the EPS, scale about the same, and latency about 20% less.
- A larger `queue.mem.events` lets Agent hold more events while the output is briefly blocked, but uses that much more memory. Agent cannot use a disk queue, so this value is all the buffering there is on the Agent side ([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)).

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
- Do not exceed physical memory. Usually stay within 50% to 75% of physical memory.
- Set `Xms` and `Xmx` to the same value.

With the PQ, queue data lives on disk and in the OS page cache, so leave memory for the OS page cache separately from the JVM heap.

### Pipeline settings

| Setting | Default | When to adjust |
| --- | --- | --- |
| `pipeline.workers` | Number of CPU cores | Increase it if events back up while filters and outputs are not using all the CPU. If outputs spend a lot of time waiting on I/O, it can be higher than the core count |
| `pipeline.batch.size` | 125 | Larger is more efficient but increases memory and latency |
| In-flight events | `workers` x `batch.size` | Factor into heap sizing |

These come from [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash). The same page recommends using flow metrics as the basis for tuning. A `worker_utilization` that stays near 100 means every worker is tied up in filter and output processing.

### Persistent queue disk

The sizing example from the official documentation: for a Logstash node receiving 1,000 events per second at 1KB each to avoid pushing back on sources while the back end is down for 12 hours, set `queue.max_bytes` to about 50GB (about 3.6GB per hour x 12 hours x 10% headroom) ([Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)).

```text
queue.max_bytes ≈ events per second x event size x seconds to hold out x 1.1
```

- The value applies per pipeline. The sum of `queue.max_bytes` across all pipelines must be smaller than the disk (same page).
- Make the disk redundant (RAID on premises) ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- Set "time to hold out" from your target response time for Elasticsearch outages. If it has to last through a weekend, that is tens of hours.

### Node count

This is the calculation I use.

```text
nodes needed = ceil(peak EPS / EPS one node handles reliably) + 1
```

- Measure "EPS one node handles reliably" yourself, with production data and production pipelines, using the procedure below. Do not use numbers from other environments.
- The `+1` is headroom so the rest can handle the peak while one node is being upgraded or is lost. A minimum of two nodes is also the official recommendation.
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
- The same page gives two separate recommendations for self-managed setups. Keep Agent policies to 1,000 per Fleet; more than that can slow down the UI. With 10,000 or more Agents, every check-in authenticates an API key, so set Elasticsearch's `xpack.security.authc.api_key.cache.max_keys` to twice the maximum number of Agents.
- For availability, run several Fleet Servers behind a load balancer ([03](../03-no-gap-ingest/#fleet-server)).

## syslog relays and Kafka

- An rsyslog relay only receives and forwards, so its CPU load is small. Disk is set by `queue.maxDiskSpace` of the disk-assisted queue, calculated the same way as the PQ (time to hold out x incoming volume).
- Kafka needs disk for the incoming volume over the retention period multiplied by the replication factor. For details, follow Kafka operations guidance.

## What does each preset cost for the same file?

On December 18, 2026, Agent 9.5.5 and Elasticsearch 9.6.0 shared a Rancher Desktop Linux VM (arm64, 2 vCPUs, 5.79 GiB). Each run started a fresh Agent with self-monitoring off and read 16,000 lines of 512 bytes each through `filestream`. Each cell shows the two direct runs without an outage.

| [Preset](https://www.elastic.co/docs/reference/fleet/es-output-settings) | Searchable EPS, runs 1 / 2 | Mean Agent CPU (%) | Peak sampled RSS (MiB) |
| --- | --- | --- | --- |
| balanced | 4,270 / 6,956 | 11.2 / 16.5 | 467 / 470 |
| throughput | 11,626 / 11,616 | 29.0 / 26.4 | 524 / 525 |
| scale | 6,844 / 6,838 | 16.6 / 16.1 | 480 / 460 |
| latency | 5,734 / 4,285 | 25.2 / 21.1 | 451 / 457 |

- Divide 16,000 by the seconds from making the file visible until every document was searchable. The `balanced` runs differed by 2,686 EPS. Refresh timing and polling roughly every 0.45 seconds affect short batches disproportionately. To test per-event delay with `latency`, feed a steady trickle and time each document separately.
- CPU is the increase in Agent container CPU time divided by elapsed time, expressed as a percentage of one core. For RSS we summed `VmRSS` across container processes at each poll and kept the maximum. Shared pages can count twice and peaks between samples can escape detection.
- `throughput` finished first in both runs and used the most CPU and RSS. On a busy host, start with `scale`. If backlog grows, check output latency alongside CPU. Low CPU can mean the Agent is waiting for the output.

With Logstash 9.5.5 (512 MiB heap, two workers), completion took **6.59 / 3.70 seconds** with a memory queue and **4.78 / 3.79 seconds** with a [persistent queue](https://www.elastic.co/docs/reference/logstash/persistent-queues). The persistent queue finished first in run one and trailed by 0.09 seconds in run two, less than one poll. Each queue started with a fresh JVM, so these runs cannot isolate the cost of disk writes. Measure sustained capacity with a production-sized queue under load.

[Environment and settings](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Raw samples](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Calculations](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/report.py)

## Measuring throughput yourself

These are the steps I use.

1. Prepare one Logstash node with the same specs as production. Keep the pipelines, PQ settings and JVM heap the same as production too.
2. Prepare a sample of production data (at least several hours' worth) as files and use it as input. Data characteristics change the results a lot, so do not use synthetic data.
3. Point the output at production Elasticsearch (or the same specs). If the output is the bottleneck, you end up measuring Elasticsearch rather than Logstash, so also run once with an output that discards events, for comparison.
4. Change `pipeline.workers` and `pipeline.batch.size` one at a time, and record flow metrics (`input_throughput`, `worker_utilization`, `queue_backpressure`), CPU and heap.
5. Treat the EPS where `worker_utilization` sticks near 100 and CPU saturates as the limit, and use about 70% of it as "EPS one node handles reliably".

Size Agent the same way: turn on the integrations on a production server and watch CPU and memory for a few days.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Size sustained processing and outage storage separately.**

The same event rate can represent very different byte volumes. Simulate the target outage and resize if the buffer fills or the backlog persists after recovery.

</aside>

| Component | Starting point | How to adjust |
| --- | --- | --- |
| Agent | Official measurements, preset balanced or scale | Watch production servers for a few days |
| Logstash | 4GB to 8GB heap, workers equal to core count, at least two nodes | Decide the node count by measuring with production data |
| Logstash PQ | Time to hold out x incoming volume x 1.1 | From the target response time for Elasticsearch outages |
| Fleet Server | Official scalability table, two or more | Grow with the number of Agents |

## References

- [Install Elastic Agents: Resource requirements](https://www.elastic.co/docs/reference/fleet/install-elastic-agents#elastic-agent-installation-resource-requirements)
- [Elasticsearch output settings: Performance tuning](https://www.elastic.co/docs/reference/fleet/es-output-settings)
- [Logstash JVM settings](https://www.elastic.co/docs/reference/logstash/jvm-settings)
- [Tuning and profiling Logstash performance](https://www.elastic.co/docs/reference/logstash/tuning-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Fleet Server scalability](https://www.elastic.co/docs/reference/fleet/fleet-server-scalability)
