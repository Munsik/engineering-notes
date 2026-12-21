---
title: "Choosing Elastic Agent, Logstash and Kafka for log ingestion"
description: "Check whether the source retries and where you need transformation or buffering. Use those constraints to compare direct delivery with Logstash and Kafka paths."
translatedFrom: ba7175780552c61e0027f5f84ddb80940ef5c76e
sidebar:
  label: 01. Choosing a collector
  order: 1
---

Elasticsearch goes offline for an hour. A server rotates its logs during the outage. A firewall sends each event once over UDP. Where would you look for the old file and the first firewall event during recovery? Trace each path separately, even if both use the same collector.

:::note[Scope]
- We checked the Elastic Stack 9.x documentation on December 21, 2026. This guide covers self-managed deployments and Elastic Cloud Hosted with collectors you operate.
- The [collection lab](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) used synthetic files. The hour-long outage and UDP traffic are design examples.
:::

[Key takeaway](#key-takeaway)

## What each component does and cannot do

| Component | Role | What to check |
| --- | --- | --- |
| Fleet-managed Elastic Agent | Fleet manages collection policies and upgrades. | Check whether the integration supports your output. Elastic Defend and APM Server have separate support matrices. |
| Standalone Elastic Agent | Your team deploys policies in YAML. | Your team also handles binary upgrades. |
| Filebeat | Reads files and can queue pending events on disk. | A disk queue adds reads and writes. |
| Logstash | Supports external lookups, conditional routing, copies to multiple destinations and a persistent queue (PQ). | Another node cannot automatically take over the local PQ. |
| Kafka | Consumer groups read retained records independently. | Check that the records you want to replay still exist. |
| Syslog relay | You can configure a relay near the device to receive, queue and forward UDP messages. | It cannot recover packets lost before arrival. |
| OpenTelemetry Collector built into Agent | Collects on a host or acts as a gateway for other collectors. | The configuration determines whether you can enroll in Fleet and use input packages. |

The Internal queues row in the [Agent and Beats comparison](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison) lists only the internal memory queue as user-configurable in both Agent deployments. If you need to keep pending events on the host’s disk, consider the [Filebeat disk queue](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue).

Logstash defaults to `queue.type: memory`. Set it to `persisted` to enable the [PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues). A crash can lose writes since the last checkpoint. Lowering `queue.checkpoint.writes` from the default of 1024 to 1 forces a checkpoint per event and can reduce throughput. Elastic [recommends at least 2 nodes for high availability](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash). Stop one and check whether the others can handle incoming traffic.

[Since 9.2](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector), Agent has used the embedded Collector for self-monitoring by default. [OpenTelemetry input packages](https://www.elastic.co/docs/reference/fleet/otel-integrations) work with Fleet-managed Agent or standalone Agent using `elastic-agent.yml`. An [Agent configured as an OTel Collector](https://www.elastic.co/docs/reference/edot-collector) cannot use these packages or [enroll in Fleet](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison). Check GA status for each package you need.

## Official reference architectures

Use [Elastic’s ingest architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures) to narrow the choices.

| Path | When to choose it |
| --- | --- |
| Agent → Elasticsearch | An integration covers your source and an ingest pipeline handles the processing. |
| Agent → Logstash → Elasticsearch | You need external lookups, routing by event, copies of the same event or a local PQ. |
| Agent → proxy → Elasticsearch | Network policy blocks direct connections. |
| Agent → Kafka → processing layer → Elasticsearch | You need independent consumers or replay. Consider Logstash or a Kafka Elasticsearch sink connector. Compare the [Kafka setup in 03](../03-no-gap-ingest/#pattern-3-separating-receiving-and-processing-with-kafka). |
| Logstash → Elasticsearch | A Logstash input can read a source that Agent cannot. |
| Air-gapped environment | To keep using Fleet, plan how to serve packages and upgrade artifacts internally. |

To send security logs and general logs to separate clusters, check [integration-level outputs in Fleet](https://www.elastic.co/docs/reference/fleet/integration-level-outputs). The [self-managed subscription table](https://www.elastic.co/subscriptions) lists this feature under Enterprise. Destination clusters must have the same subscription level. This setting selects one output per integration policy. To send a copy of each event to both destinations, consider multiple Logstash outputs.

When using the [Agent Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), preserve the fields the integration’s ingest pipeline needs. The self-managed table lists Platinum and Enterprise for [centralized Logstash pipeline management](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management) in Kibana. It also lists the discontinued Gold tier, so check any existing agreement.

## Recommended paths per data source

| Source | Start with | Evidence to check |
| --- | --- | --- |
| Server files | Agent on the host with [Custom Logs](https://www.elastic.co/docs/reference/integrations/filestream) | Deletion time of the rotated file and last read position |
| Windows events | Agent on the host | Time left before Windows overwrites events |
| Device syslog | Relay near the device | Sequence numbers at sender and relay, UDP drops |
| Cloud queue | Integration for the source | Retention, acknowledgment timing and work distribution across collectors |
| API polling | Dedicated integration or [CEL](https://www.elastic.co/docs/reference/integrations/cel) | Last cursor and available history |
| HTTP POST | [Custom HTTP Endpoint](https://www.elastic.co/docs/reference/integrations/http_endpoint) | Whether the sender retries the same ID after a timeout |
| OpenTelemetry traces | Existing Collector or the one built into Agent | Receiver and exporter configuration, failed sends |
| Existing Kafka topic | [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log) | Offsets by consumer group and the oldest record in the topic |

## Decision tree

```mermaid
flowchart TD
    A{"Can you reread the source through recovery?"} -->|No| B["Check sender storage or a nearby receiving queue"]
    A -->|Yes| C{"Need independent consumers or repeated replay?"}
    B --> D{"Can you accept loss before the first write?"}
    D -->|No| E["Revisit sender retention and acknowledgments"]
    D -->|Yes| C
    C -->|Yes| F["Test Kafka retention and consumption"]
    C -->|No| G{"Need external lookups, copies or a PQ?"}
    G -->|Yes| H["Consider Logstash"]
    G -->|No| I["Test direct delivery"]
```

Suppose the backlog takes 20 minutes to drain after an hour offline. A file created at the start of the outage and deleted after 70 minutes disappears 10 minutes before recovery ends. Check whether the collector read that file before deletion. See [outage recovery](../03-no-gap-ingest/) for files and queues and [UDP syslog](../04-syslog-udp/) for loss before receipt.

## Common bad combinations

- **Retiring the old queue once the second receiver takes traffic.** The first node’s PQ may still hold pending events. Check queue depth and stored IDs before replacing it.
- **Copying an API polling policy.** Two Agents independently reading the same range can produce duplicates. Split the ranges or keep one poller active.
- **Treating an HTTP response or TCP connection as proof of storage.** Find the stage that acknowledges receipt and [compare sent and stored IDs](../05-count-reconciliation/).

## Sending 16,000 events down four paths

On December 18, 2026, Agent 9.5.5 read 16,000 synthetic 512-byte lines and sent them to a single Elasticsearch 9.6.0 node with a trial license on Rancher Desktop (arm64, 2 vCPUs, 5.79 GiB). We ran each condition twice without transformation filters. We varied the queue in Logstash 9.5.5 and then added Kafka 3.9.1 upstream.

| Path from Agent | Normal completion in seconds, runs 1 / 2 | Absolute difference (s) | Seconds after Elasticsearch resumed, runs 1 / 2 |
| --- | --- | --- | --- |
| Direct (balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash memory queue | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash persistent queue | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash memory queue | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

We calculated absolute differences before rounding. For the PQ, 4.7758 and 3.7918 seconds differ by 0.9840 seconds. Normal completion runs from file publication to the first `_count` of 16,000. In separate outage runs we paused the local Elasticsearch container, published the file and resumed it 10.25–10.52 seconds later. The last column subtracts time to resume from total elapsed time. Reading and buffering can continue during the pause, so the remaining time can be shorter than normal completion. We ran the paths in a fixed order.

Three seconds after observing completion, we reread every document. All 16 runs had zero missing sequence numbers and zero duplicates. Missing counts expected numbers absent from the result. Duplicates equal total hits minus distinct sequence numbers. The check excludes later retries. The source file remained available and no process was killed. These runs cannot establish memory queue durability after a crash.

Direct delivery was the first path where we observed the full count in both runs. We also observed it earlier with Kafka than with the memory queue alone. In run two, the last two polls came at 2.8861 and 3.3520 seconds for Kafka and at 3.2600 and 3.7025 seconds for the memory queue. The intervals overlap. Either path could have made the full batch searchable first.

The Kafka test used one broker, one partition and a replication factor of one. Input plugins and batching also differed. Decide whether you need replay or independent consumers, then test retention capacity and drain rate for the longest expected outage.

[Environment and procedure](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Routing settings](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [Samples](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## Two receipts and a missing event

The sender logged a and b once each. Is it safe to delete the originals when a search returns two documents?

In a [separate test](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets) on self-managed Elasticsearch 9.6.0 Basic, we stored two receipts in a regular index. Document IDs 1 and 2 identified the storage slots. The `event` field held the sender’s sequence ID. We used the [index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) to replace only the second document.

Both environments returned a and b, then a and a, then a and b again. The count stayed at two. In the middle state, b was missing and a appeared twice. We restored b from a retained copy. We deliberately changed the receipts, so this test cannot locate a transport fault.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Recovery of an event lost at the sender requires the original or a copy you can replay.**

An intermediate buffer can store only what reaches it. If it received a twice and never received b, more buffer space cannot bring b back. The ingestion operator should compare sent and stored sequence IDs for the same interval. Replay b and resolve the duplicate a before marking collection complete. If no copy survives, record the loss and revisit source retention and buffer placement.

</aside>

| Question | Guide |
| --- | --- |
| Add Logstash? | Specify the job (lookups, copying events, proxying or a PQ) and how much downtime you can tolerate. |
| Add Kafka? | Identify the consumers that need independent replay and the oldest record they need to retain. |
| Where should the relay go? | Choose a location where you can measure loss between the device and the first receiver. |
| Who manages configuration? | Decide whether Fleet manages policies and upgrades or your team deploys YAML and binaries. |

## References

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
