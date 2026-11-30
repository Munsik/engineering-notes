---
title: "How many resources the collection layer needs"
description: Sizing CPU, memory and disk for per-host Elastic Agents, Logstash and Fleet Server from official figures and formulas, when to adjust output performance presets and Logstash settings, and how to measure throughput yourself with production data.
translatedFrom: a8cc0adc61414f28cb08e501093bd38cba9eb865
sidebar:
  label: 07. Collector sizing
  order: 7
---

Resources for the collection layer often get a rough guess, buried inside Elasticsearch sizing.
The result: Agent uses more CPU on business servers than expected, Logstash runs short on heap and loses throughput to GC, or the PQ disk fills up and input stops.
Logstash throughput varies so much with hardware, pipelines and data that numbers from another environment cannot be used as is. Start from the official figures, then adjust by measuring with your own production data.

:::note[Scope]
- Elastic Agent, Fleet Server and Logstash 9.x. The official documentation was rechecked in November 2026.
- Every number in this article is a measurement or example from the official documentation. No throughput I measured myself is included.
:::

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
- Turning on the PQ lowers throughput and uses more CPU, so measure with the PQ on.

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

## Measuring throughput yourself

These are the steps I use.

1. Prepare one Logstash node with the same specs as production. Keep the pipelines, PQ settings and JVM heap the same as production too.
2. Prepare a sample of production data (at least several hours' worth) as files and use it as input. Data characteristics change the results a lot, so do not use synthetic data.
3. Point the output at production Elasticsearch (or the same specs). If the output is the bottleneck, you end up measuring Elasticsearch rather than Logstash, so also run once with an output that discards events, for comparison.
4. Change `pipeline.workers` and `pipeline.batch.size` one at a time, and record flow metrics (`input_throughput`, `worker_utilization`, `queue_backpressure`), CPU and heap.
5. Treat the EPS where `worker_utilization` sticks near 100 and CPU saturates as the limit, and use about 70% of it as "EPS one node handles reliably".

Size Agent the same way: turn on the integrations on a production server and watch CPU and memory for a few days.

## Decision guide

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
