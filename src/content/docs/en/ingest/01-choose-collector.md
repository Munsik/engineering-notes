---
title: "Choosing Elastic Agent, Logstash and Kafka for log ingestion"
description: "Which events can you recover if a log file disappears during an outage? Compare direct delivery from Elastic Agent, Logstash queues and Kafka using sender records and replay options."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Choosing a collector
  order: 1
tags: [ingest]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Elasticsearch has been down for an hour. The server team wants to delete a rotated log file because the collector reached the end. Meanwhile, a firewall sent each event just once over UDP. If you replace the collector now, who can resend the events from each source?

:::note[Scope]
- We reviewed the Elastic Stack 9.x documentation on December 25, 2026. This guide covers self-managed deployments and Elastic Cloud Hosted with collectors you operate.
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

Logstash defaults to `queue.type: memory`. Set it to `persisted` to enable the generally available [PQ](https://www.elastic.co/docs/reference/logstash/persistent-queues). A crash can cost you writes since the last checkpoint. The PQ has no replica on another node. If the disk fails, you’ll need another copy to recover pending events. Lowering `queue.checkpoint.writes` from the default of 1024 to 1 forces a checkpoint per event and can reduce throughput. Elastic [recommends at least 2 nodes for high availability](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash). Stop one and check whether the others can handle incoming traffic.

The [Collector built into Agent](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector) became generally available (GA) in Stack 9.2. In 9.2, Agent uses it by default for self-monitoring with the Elasticsearch output. [OpenTelemetry input packages](https://www.elastic.co/docs/reference/fleet/otel-integrations) are in preview starting with Stack 9.2. They work with Fleet-managed Agent or standalone Agent using `elastic-agent.yml`. An [Agent configured as an OTel Collector](https://www.elastic.co/docs/reference/edot-collector) cannot use these packages or [enroll in Fleet](https://www.elastic.co/docs/reference/fleet/elastic-agent-as-otel-collector#collector-comparison). [Agent 9.6.0](https://www.elastic.co/docs/release-notes/elastic-agent) added the syslog receiver for Agent configured as an OTel Collector.

## Choosing a path

Use [Elastic’s ingest architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures) to narrow the choices.

| Path | When to choose it |
| --- | --- |
| Agent → Elasticsearch | An integration covers your source and an ingest pipeline handles the processing. |
| Agent → Logstash → Elasticsearch | You need external lookups, routing by event, copies of the same event or a local PQ. |
| Agent → proxy → Elasticsearch | Network policy blocks direct connections. |
| Agent → Kafka → processing layer → Elasticsearch | Kafka is your middleware message queue, or you need independent consumers or replay. Consider Logstash or a Kafka Elasticsearch sink connector. Compare the [Kafka setup in 03](../03-no-gap-ingest/#pattern-3-separating-receiving-and-processing-with-kafka). |
| Logstash → Elasticsearch | A Logstash input can read a source that Agent cannot. |
| Air-gapped environment | To keep using Fleet, plan how to serve packages and upgrade artifacts internally. |

For separate security and general log destinations, check [integration-level outputs in Fleet](https://www.elastic.co/docs/reference/fleet/integration-level-outputs) (GA). The integration policy takes precedence over the Agent policy. If neither specifies an output, Fleet uses its default. Destination clusters must share the same subscription level. To copy each event to both destinations, consider multiple Logstash outputs.

With the [Agent Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output), preserve the document structure and field values for the integration’s ingest pipeline. Check the [self-managed subscription table](https://www.elastic.co/subscriptions) for two separate entitlements, integration-level outputs and [centralized Logstash pipeline management](https://www.elastic.co/docs/reference/logstash/logstash-centralized-pipeline-management) in Kibana. The table lists integration-level outputs under Enterprise and centralized pipeline management under Enterprise and the Platinum and Gold tiers, which are no longer sold to new customers. The [Elastic Cloud Hosted table](https://www.elastic.co/subscriptions/cloud) lists integration-level outputs under Enterprise and centralized pipeline management in every tier.

## Recommended paths per data source

| Source | Start with | Evidence to check |
| --- | --- | --- |
| Server files | Agent on the host with [Custom Logs (Filestream)](https://www.elastic.co/docs/reference/integrations/filestream) | Rotated file deletion time, last read position and stored sequence IDs |
| Windows events | Agent on the host | Time left before Windows overwrites events |
| Device syslog | Relay near the device | Sequence numbers at sender and relay, UDP drops |
| Cloud queue | Integration for the source | Retention, acknowledgment timing and work distribution across collectors |
| API polling | Dedicated integration or [CEL](https://www.elastic.co/docs/reference/integrations/cel) | Last cursor and available history |
| HTTP POST | [Custom HTTP Endpoint](https://www.elastic.co/docs/reference/integrations/http_endpoint) | Whether the sender retries the same ID after a timeout |
| OpenTelemetry traces | Existing Collector or the one built into Agent | Receiver and exporter configuration, failed sends |
| Existing Kafka topic | [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log) | Offsets by consumer group and the oldest record in the topic |

The four packages linked above list the Basic subscription. For Kibana 9.x, Filestream 2.5.1 requires at least 9.4.0. HTTP Endpoint 2.5.1 and Kafka Log Consumer 2.1.3 require at least 9.0.0. CEL 1.21.1 lists two minimum versions, 9.3.6 for the 9.3 series and 9.4.2 for the 9.4 series.

For server logs, check [how Filestream identifies files and handles migration](https://www.elastic.co/docs/reference/integrations/filestream). By default, it waits until the file reaches 1,024 bytes. If the application closes a file after writing a single 512-byte line including the newline, the event may never reach the queue. Check how often the application rotates small files. Changing `Fingerprint length` also changes how Filestream identifies files.

In the [standalone Filebeat 9.5.5 test](https://github.com/Munsik/engineering-notes/tree/f72ed2c811cf76d6b420bf588a6972df3c677563/labs/editorial-103/rules-and-short-files), we kept the default file identity and a one-second scan interval. We wrote three 512-byte lines, including newlines, to one file and checked the console about six seconds after each write. At 512, 1,024 and 1,536 bytes we expected cumulative counts of 0, 2 and 3. We saw 0, 2 and 2 in the first run and 0, 1 and 1 in the second. Reaching the file size threshold gives you no safe time to delete the file.

Both follow-up runs showed 0, 1 and 1 at the same checkpoints and all three lines about 18 seconds after the last write. We stopped the first two runs before that checkpoint. The console samples cannot explain the delay or confirm storage. Check the sequence numbers at the destination before deleting the file.

When you migrate from Custom Logs (Deprecated), the read position does not carry over, so Filestream may reread files. Removing the old input and adding the new one in a single policy change can also leave a gap. Keep the originals and reconcile sent and stored sequence numbers on both sides of the switch.

Two Kafka consumers with the same `group_id` split partitions. If both need the entire history, use separate groups and check [where each group starts reading](https://www.elastic.co/docs/reference/integrations/kafka_log) against the oldest record available in each partition. With [Agent’s Kafka output](https://www.elastic.co/docs/reference/fleet/kafka-output), a delayed event can already be outside the retention window on arrival if retention uses the event creation time. Test replay with the oldest pending event.

## Recovery requirements

```mermaid
flowchart TD
    A{"Can you replay the original or a copy during recovery?"} -->|No| B{"Can you accept loss before the first write?"}
    B -->|No| D["Design sender retention and acknowledgments first"]
    B -->|Yes| E["Consider a queue near the device"]
    E --> C
    A -->|Yes| C{"Need independent consumers or repeated replay?"}
    C -->|Yes| F["Test Kafka retention and consumption"]
    C -->|No| G{"Need lookups, copies, a proxy or a PQ?"}
    G -->|Yes| H["Consider Logstash or a dedicated proxy for network restrictions"]
    G -->|No| I["Test direct delivery from the chosen collector"]
```

Suppose an hour offline leaves a backlog that takes 20 minutes to drain. A file created at the start and deleted after 70 minutes disappears with 10 minutes to go. If every event in that file reached the destination, the backlog may consist entirely of other files. If you’ve read the whole file but some events exist only in the memory of the collector you’re about to replace, keep the original.

Check [Filebeat’s limits on rotation and deletion](https://www.elastic.co/docs/reference/beats/filebeat/how-filebeat-works) and review file and queue retention in [outage recovery](../03-no-gap-ingest/). For devices, see [UDP syslog](../04-syslog-udp/) for loss before the first receiver.

## Three checks before switching collectors

- **Retiring the old queue once the second receiver takes traffic.** The first node’s PQ may still hold pending events. Check queue depth and stored IDs before replacing it.
- **Copying an API polling policy.** Two Agents independently reading the same range can produce duplicates. Split the ranges or keep one poller active.
- **Treating an HTTP response or TCP connection as proof of storage.** Find the stage that acknowledges receipt and [compare sent and stored IDs](../05-count-reconciliation/).

## Sending 16,000 events down four paths

On December 18, 2026, Agent 9.5.5 read 16,000 synthetic 512-byte lines and sent them to a single Elasticsearch 9.6.0 node with a trial license on Rancher Desktop (arm64, 2 vCPUs, 5.79 GiB). We ran each path twice under normal conditions and twice with a pause. Logstash ran without transformation filters. We varied the queue in Logstash 9.5.5 and then added Kafka 3.9.1 upstream. Each file totaled 8,192,000 bytes including newlines. The lines contained repeated characters apart from the run label and sequence number.

Each path had two normal runs and two runs with the destination paused, giving 16 records. Once `_count` returned 16,000, we waited three seconds, called `_refresh` and reconciled the documents. **At that check all 16 runs had 16,000 documents and 16,000 distinct sequence numbers.** None were missing from 0 through 15,999, none fell outside that range and total minus distinct was zero. The archive holds sampled counts and reconciliation summaries. It cannot establish the contents of individual documents or the outcome of later retries.

The table uses archived polls. The normal column measures time from file publication to the first `_count` response showing 16,000. In the pause condition we published the file while the local Elasticsearch container was paused. The resume command returned 10.25 to 10.52 seconds after publication. The final column subtracts that interval from the total elapsed time.

| Path from Agent | Normal polls (s), runs 1 / 2 | Absolute difference (s) | After resume (s), runs 1 / 2 |
| --- | --- | --- | --- |
| Direct (balanced) | 3.75 / 2.30 | 1.45 | 1.43 / 1.39 |
| Logstash memory queue | 6.59 / 3.70 | 2.89 | 3.40 / 2.36 |
| Logstash persistent queue | 4.78 / 3.79 | 0.98 | 2.30 / 2.37 |
| Kafka → Logstash memory queue | 5.34 / 3.35 | 1.99 | 3.36 / 2.44 |

We calculated the difference between normal runs before rounding. The PQ readings were 4.7758 and 3.7918 seconds, a difference of 0.9840 seconds shown as 0.98. In the first paused run for direct delivery the full count appeared 1.43 seconds after resume and 11.85 seconds after file publication. The collector could read and buffer events during the pause.

Can a poll tell us when the documents were stored? In the second normal run, the last two polls came at 2.8861 and 3.3520 seconds for Kafka and at 3.2600 and 3.7025 seconds for the memory queue. The intervals overlap. We cannot see what happened between polls. The runs also followed a fixed order. Adding Kafka with one broker, one partition and a replication factor of one changed the Logstash input plugin as well. These records cannot establish throughput by path or isolate the effect of Kafka.

We kept the source file available and paused only the destination. We did not test recovery after killing the collector or deleting the file. Decide whether you need replay or independent consumers, then test [storage capacity](../07-collector-sizing/) and drain rate for the longest expected outage.

[Environment and procedure](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Routing settings](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/collect.py) · [Samples](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation/samples) · [Logstash persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)

## Two receipts and a missing event

The sender recorded `a` and `b` once each. Would you delete the originals if a search returned two documents?

The [test plan and records](https://github.com/Munsik/engineering-notes/tree/08533d5c0f0d2a8265ca08b7af59df57b747bae3/labs/editorial-103/record-sets) use the sender’s list as the reference. Each ID must appear once. Each of two runs used a fresh self-managed Elasticsearch 9.6.0 Basic node and a regular index with one shard and no replicas. `_id` identified the document and `event` held the sender’s ID. After creating both documents, we used the [index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) to change and then restore only `_id=2`. This API cannot update an existing data stream document that way. We expected the missing and duplicate counts each to go from zero to one and back to zero.

| Test action | Retrieved `event` values (documents 1 / 2) | Compared with the sender’s list |
| --- | --- | --- |
| Create both documents | a / b | Each ID appears once |
| Write a to document 2 | a / a | One missing b and one extra a |
| Write the retained b to document 2 | a / b | Each ID appears once again |

Every search in both runs returned two documents. Counts by sender ID matched the table. If even one response is partial or a count differs from the expected value, withhold approval to delete the originals. We created the middle state by overwriting a document. This test cannot identify the cause of duplicates in a collector or queue.

In production, get the sender’s list for the same interval first. If no record identifies the expected IDs, keep the originals and leave collection unverified. If the list is available but `b` is still queued, defer replay and check again after the queue drains. Resending `b` after it arrives could create a duplicate.

### What should you resend after a partial failure?

At the end of the collection path, the [Bulk API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) reports item results in submission order. In [a synthetic test sent directly to Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/e7320d60df96327346a7ef111ca4080bf46b5932/labs/editorial-103/source-and-retry), the expected quantities for business keys a and b were 1 and 2. Elasticsearch generated the document IDs. We sent `bad` for b’s integer quantity. The request returned HTTP 200 with `errors` set to `true`. The item statuses were 201 for a and 400 for b. After correcting b’s quantity to 2, should you resend both?

Each run used a fresh node. We reproduced the same initial failure in two indices and changed only which items we resent. Both runs matched the prediction. Resending everything left two copies of a and one of b. Retrying b alone left one a with quantity 1 and one b with quantity 2. Keep each item response with its input. If you cannot confirm the first success or match the response order to your records, defer selective replay and check stored business keys and values first. We did not test automatic retries by a collector.

If you assign document IDs, can you discard the source after a conflict?

[In two runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/447e1fb856800d1734a1dd6a976f91a98b73efa0/labs/editorial-103/conflicts-and-exclusions), we sent three single-item Bulk API `create` requests to the same regular index using default routing. Each used ID `b`, with quantities of 1, 1 and 2 in order. All three HTTP responses were 200. The item statuses were 201, 409 and 409. A GET after each write attempt returned a quantity of 1. Only the last conflict involved a different quantity. A 409 [confirms that the ID already exists](https://www.elastic.co/docs/api/elasticsearch/operation/operation-create). It cannot tell you how many units actually shipped. Keep the source. Compare the sender’s record with the stored value and verify which is correct before making a correction.

Can you delete the source once you see `errors: false`? The [two archived runs on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/2b9ce1a90bc9a3abf7245aca332b30ca12f1b7fa/labs/editorial-103/drop-and-null) required keeping order a and probe b. The pipeline contained just a [`drop` processor](https://www.elastic.co/docs/reference/ingest-processor/drop-processor) for probes. Both runs returned 201 `created` for a and 200 `noop` for b, and only a appeared in search. After resending just b without the pipeline, we found one copy of each. These records cannot establish automatic retries by a collector. Check the drop policy first. If the discard was authorized, do not replay the event.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before choosing a collection path, identify who can replay each event after a failure and where they’ll get a copy.**

Test direct delivery from Agent first if you can reread the source, connect directly and use the built-in processing.

A larger downstream buffer cannot recover UDP events lost before they reached the receiver. If the device sends each event once and keeps no copy, there’s nothing to replay. If you can’t tolerate that loss, first check whether the sender can retain events until it receives an acknowledgment and resend them if needed.

Keep the file if any pending events exist only in the memory of the collector you plan to replace, even if it reached the end of the file. Have the ingestion team compare the IDs you need to retain with the IDs stored for the same interval. If IDs conflict, check the values too. Exclude events approved for disposal from replay. If you find `a, a` instead of `a, b`, keep the originals. If `b` is still missing after delayed deliveries and retries finish, recover it from a retained copy, resolve the duplicate `a` and check again. Record the loss if no copy remains. If you can’t establish the expected IDs, leave completeness unverified.

</aside>

| Question | Guide |
| --- | --- |
| Add Logstash? | Specify the job (lookups, copying events, proxying or a PQ) and how much downtime you can tolerate. |
| Add Kafka? | Identify the consumers that need independent replay and the oldest record they need to retain. |
| Where should the relay go? | Choose a location where you can measure loss between the device and the first receiver. |
| Who manages configuration? | Decide whether Fleet manages policies and upgrades or your team deploys YAML and binaries. |

For each path, record when the source expires, who can replay it and which IDs to verify. Once you’ve chosen a path, decide [where to parse](../02-where-to-parse/). During recovery, use [ingestion lag](../06-flow-dashboard/) to schedule the next check.

## References

- [Ingest reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Elastic Agent: OpenTelemetry](https://www.elastic.co/docs/reference/edot-collector)
