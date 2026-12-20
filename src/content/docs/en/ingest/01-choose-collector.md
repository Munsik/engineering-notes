---
title: "Choosing Elastic Agent, Logstash and Kafka for log ingestion"
description: "Check whether the source retries and where you need transformation or buffering. Use those constraints to compare direct delivery with Logstash and Kafka paths."
translatedFrom: 0484fa5a28e211443bfeef835eb7a6b6492b36a7
sidebar:
  label: 01. Choosing a collector
  order: 1
---

Suppose the destination stops for an hour. A server can reread a file, while a network device sends an event once. Would you use the same collection path for both? Locate the first point where replay is possible before adding Logstash or a broker.

:::note[Scope]
- Elastic Agent, Fleet and Logstash 9.x. The official documentation was rechecked in November 2026.
- The OpenTelemetry Collector built into Agent is GA as part of Agent from Stack 9.5. Before that, it was a separate product called the EDOT Collector ([Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)).
- A local lab below compares direct delivery and intermediate queues. Articles 03 through 07 cover specific failure modes.

[Collection test environment](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## What each component does and cannot do

| Component | What it does | What it cannot do |
| --- | --- | --- |
| Elastic Agent (Fleet-managed) | Collects host logs, metrics and security events. Integrations install parsing, mappings and dashboards together. Centrally managed through policies in Fleet | Users cannot configure a disk queue (memory queue only). No clustering between Agents |
| Elastic Agent (standalone) | The same collection without Fleet, configured in YAML. Common in air-gapped networks and Kubernetes | No central management or remote upgrades. Otherwise the same constraints as above |
| Logstash | Complex transformations, splitting to multiple outputs, enrichment through external lookups, disk buffering with the persistent queue (PQ) | No clustering. The PQ lives only on that node's disk, and no other node can take it over |
| Kafka | Separates receiving from processing. Replays data within its retention period. Consumer groups make it easy to add or remove processing nodes | It is a cluster you have to run in its own right. It does no parsing |
| syslog relay (rsyslog, syslog-ng) | Receives UDP close to network devices, holds it in a disk-assisted queue and forwards it over TCP | Parsing and mapping are the next layer's job. It cannot prevent loss on the UDP segment itself |
| OpenTelemetry Collector built into Agent | Receives OTLP and collects with OpenTelemetry receivers. OpenTelemetry input packages can go into a Fleet policy alongside ECS integrations | Input packages work only with Agent 9.2 and later in the default mode. A standalone Agent started in otel mode cannot enroll in Fleet |

The constraints in the table come from the official documentation.

- Whether Fleet-managed or standalone, Agent lets users configure only the memory queue, not a disk queue ([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)).
- Logstash scales horizontally by running the same pipeline on several nodes, and recommends at least two nodes for high availability. The documentation notes that TCP and UDP inputs have no application-level acknowledgment, so connection problems can lose data ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- The PQ is stored on the node's disk, so the documentation also recommends disk redundancy (RAID on premises) (same page).
- From 9.2, Agent uses the OpenTelemetry Collector as its built-in runtime. Existing integrations move to Beat receivers step by step and produce the same ECS data. Agent self-monitoring uses them by default from 9.2, some metrics inputs from 9.3, and all metrics inputs from 9.4. The documentation does not yet say when log inputs such as filestream switch. Data received through OpenTelemetry receivers skips ingest pipelines and is stored in OpenTelemetry-specific data streams ([Elastic Agent as an OpenTelemetry Collector](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector)).
- To manage OpenTelemetry receivers in Fleet, use OpenTelemetry input packages. They are preview from Stack 9.2 and work only when Agent 9.2 or later runs in the default mode, not with an Agent started in otel mode ([Collect OpenTelemetry data with Elastic Agent integrations](https://www.elastic.co/docs/reference/fleet/otel-integrations)). Central Fleet management for standalone Agents in otel mode and for the upstream Collector is still planned (same [comparison table](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison)).

## Official reference architectures

These are the ingest architectures Elastic has published ([Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)).

| Architecture | When to choose it |
| --- | --- |
| Agent → Elasticsearch | The default. When there is an integration and ingest pipelines are enough for transformation |
| Agent → Logstash → Elasticsearch | When you need transformations only Logstash can do, multiple outputs or a PQ buffer |
| Agent → Logstash (PQ) → Elasticsearch | When you must ride out a short Elasticsearch outage without pushing back on the sources |
| Agent → Kafka → Agent → Elasticsearch | When Kafka already exists, or you need to separate receiving from processing and replay data. Manage both sides with Fleet, and use Logstash on the consuming side only for transformations ingest pipelines cannot do ([03](../03-no-gap-ingest/#pattern-3-separating-receiving-and-processing-with-kafka)) |
| Logstash receives directly → Elasticsearch | Sources without an Agent integration, special protocols |
| Air-gapped architecture | When the package registry and artifacts must be served internally without internet access |

## Recommended paths per data source

The table below is my guide, based on the facts above.

| Source | First choice | Change it when |
| --- | --- | --- |
| Server file logs (Linux, Windows) | Agent on each host, with an integration | If transformation is heavy or there are several outputs, Agent → two or more Logstash nodes |
| Windows event logs | Agent on each host | With thousands of hosts, apply the policy split rules from article 08 first |
| syslog from network and security devices | A syslog relay or two or more dedicated receiving Agents close to the devices, TCP preferred | For devices that only send UDP, use the instrumentation and relay setup in article 04 |
| Cloud service logs (S3, Pub/Sub, Event Hub) | Agent integrations pull from the queue or bucket | For high throughput, add collecting Agents, but check that they split the same queue between them |
| API polling (SaaS audit logs and similar) | The relevant Agent integration or the CEL input | Put it in a dedicated policy so that several Agents do not poll the same API at once |
| Application traces, OpenTelemetry instrumentation | The OpenTelemetry Collector built into Agent | If an upstream OpenTelemetry Collector already exists, use Agent as the gateway |
| Kafka topics already running | The Agent Kafka Log Consumer integration | Several Agents with the same group_id. Use the Logstash Kafka input only when you need transformations ingest pipelines cannot do |

If you apply the same policy to several Agents for a polling source, they fetch the same data several times, because Agents do not know about each other. Put polling inputs in a dedicated Agent policy and limit how many Agents are in it.

## Decision tree

```mermaid
flowchart TD
    A["What is the source?"] --> B{"Is there an<br/>Agent integration?"}
    B -- No --> L1["Logstash input or<br/>generic Agent input (CEL, HTTP, custom logs)"]
    B -- Yes --> C{"Do you need transformations only Logstash<br/>can do, or multiple outputs?"}
    C -- Yes --> L2["Agent → two or more Logstash nodes<br/>(see 03)"]
    C -- No --> D{"Can the source resend?<br/>(files, queues, polling)"}
    D -- Yes --> E["Agent → Elasticsearch"]
    D -- "No<br/>(TCP, UDP, HTTP push)" --> F{"Do you need a buffer while<br/>the collection layer is down?"}
    F -- Yes --> G["Relay or Kafka in front,<br/>or two or more Logstash nodes with PQ"]
    F -- No --> H["Two or more receiving Agents +<br/>L4 load balancing"]
    E --> I{"Is Kafka already there, or<br/>do you need replay?"}
    I -- Yes --> K["Agent → Kafka → processing layer"]
    I -- No --> E2["Leave it as is"]
```

The most important branch in this tree is whether the source can resend. When the source keeps the data, as files, cloud queues and APIs do, a collector that stops for a while can simply read again. Sources that push data over TCP, UDP or HTTP give you no way to get back what arrived while the collector was down, so you need a buffer in front or redundant receivers. The detailed setups are in [03](../03-no-gap-ingest/) and [04](../04-syslog-udp/).

## Common bad combinations

- **A single Logstash node with no transformation.** Without transformation, Logstash has nothing to do, and as a single node it only adds a point of failure. Switch to Agent → Elasticsearch, or add a second node.
- **Assuming the PQ means no downtime.** Data in the PQ is processed only when that node comes back. While the node is down, other nodes must receive the new data.
- **Copying a polling policy to several Agents.** The same data comes in several times.
- **A single UDP receiver behind a load balancer.** Even with a redundant load balancer, one receiver means there is nowhere to send data while it restarts.
- **Adding Kafka only as a buffer with short retention.** If the processing layer is down longer than the retention period, data is lost.

## Sending 16,000 events down four paths

On December 18, 2026, Agent 9.5.5 read 16,000 synthetic 512-byte lines and sent them to Elasticsearch 9.6.0 on Rancher Desktop (arm64, 2 vCPUs, 5.79 GiB). We ran each condition twice without transformation filters. We varied the queue in Logstash 9.5.5 and then added Kafka 3.9.1 upstream.

| Path from Agent | Normal completion in seconds, runs 1 / 2 | Absolute difference (s) | Seconds after Elasticsearch resumed, runs 1 / 2 |
| --- | --- | --- | --- |
| Direct (balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash memory queue | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash persistent queue | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash memory queue | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

Normal completion runs from file publication to the first `_count` of 16,000. In separate outage runs we paused the local Elasticsearch container, published the file and resumed it 10.25–10.52 seconds later. The last column subtracts time to resume from total elapsed time. Reading and buffering can continue during the pause, so the remaining time can be shorter than normal completion. For slow recovery, check output retries and queue depth together.

Three seconds after observing completion, we reread every document. All 16 runs had zero missing sequence numbers and zero duplicates. Missing counts expected numbers absent from the result. Duplicates equal total hits minus distinct sequence numbers. The source file remained available and no process was killed. These runs cannot establish memory queue durability after a crash.

Direct delivery was the first path where we observed the full count in both runs. We also observed it earlier with Kafka than with the memory queue alone. In run two, the last two polls came at 2.8861 and 3.3520 seconds for Kafka and at 3.2600 and 3.7025 seconds for the memory queue. The intervals overlap. Either path could have made the full batch searchable first.

The Kafka test used one broker, one partition and a replication factor of one. Input plugins and batching also differed. Decide whether you need replay or independent consumers, then test retention capacity and drain rate for the longest expected outage.

[Environment and procedure](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Routing settings](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [Samples](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**To recover events lost before the buffer, check whether the sender can replay them.**

Simulate an output outage and recovery. If sequence gaps remain, revisit buffer placement and replay coverage.

</aside>

| Question | Guide |
| --- | --- |
| Add Logstash? | Only if you need at least one of: transformations only Logstash can do, multiple outputs, or a PQ buffer. If you add it, start with two or more nodes |
| Add Kafka? | When it is already running, when you need to separate receiving from processing so the processing layer can restart freely, or when you need replay |
| Add a syslog relay? | When many devices send only UDP and the collection layer changes often |
| Fleet-managed or standalone? | Fleet by default. For air-gapped networks, or Kubernetes where configuration is managed with GitOps, consider standalone too |

## References

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
