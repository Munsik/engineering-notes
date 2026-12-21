---
title: Ingest
description: How to collect data reliably, in practical order from choosing a collector to gap-free architectures, UDP syslog, count reconciliation, flow dashboards, sizing and running Fleet at scale.
translatedFrom: da22bbc7f203e52a4b9a6dc21c16995be9f679e9
sidebar:
  label: Overview
  order: 0
---

Every rollout project asks the same three questions. What do we collect with? How do we keep logs flowing when a collector stops? How do we prove we received everything?
None of them can be answered with a single product feature. Logstash and Elastic Agent have no clustering, UDP never confirms receipt, and the stored count alone cannot tell you where data went missing.

So this series covers how to solve them with architecture and operations rather than features.

After a collector restarts, when can you sign off on yesterday’s logs? Pick one route and [compare sent and stored IDs](05-count-reconciliation/) over the same interval. Finish with a handoff that lists gaps, duplicates, late arrivals and unknowns, along with [when to count again](06-flow-dashboard/) and who will do it.

:::note[Scope]
- Elastic Agent, Fleet, Logstash, Elasticsearch and Kibana 9.x. Each article states its own version at the top.
- Written for self-managed and Elastic Cloud Hosted. Differences on Serverless are noted in the text.
- Statements taken from the official documentation link to their source. Judgments and recommendations without a source come from my field experience, and anything not yet verified is marked "(unverified)". Statements checked against source code name that evidence.
- Configuration examples are in [`labs/ingest/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest) in the repository.
:::

## Contents

| # | Article | Covers |
| --- | --- | --- |
| 01 | [Choosing a collector](01-choose-collector/) | The roles of Agent, Logstash, Kafka, syslog relays and the OpenTelemetry Collector built into Agent, and a decision tree |
| 02 | [Where to parse](02-where-to-parse/) | Dividing work between integrations, `@custom` pipelines and Logstash, failure store and DLQ, reprocessing failed documents, integration upgrades |
| 03 | [Gap-free ingest](03-no-gap-ingest/) | Patterns for making collectors without clustering redundant, replacing outputs and re-collection, filestream file identity, persistent queues, rolling upgrades |
| 04 | [UDP syslog](04-syslog-udp/) | Where UDP loss happens and how to measure it, buffers, relays, load balancing |
| 05 | [Count reconciliation](05-count-reconciliation/) | Comparing counters by stage, finding loss and duplicates, counting documents that were not stored |
| 06 | [Flow dashboard](06-flow-dashboard/) | Built-in screens, a flow dashboard built with ES\|QL (including Dashboards API JSON), alerting on gaps |
| 07 | [Collector sizing](07-collector-sizing/) | CPU, memory and disk for Agent, Logstash and Fleet Server |
| 08 | [Fleet at scale](08-fleet-at-scale/) | Compare sent and stored sequences and check each canary’s policy before expanding a rollout. Plan certificate rotation. |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| Do we really need Logstash? | Consider it for a proxy, external lookups, multiple copies of an event or a persistent queue. For high availability, use at least two nodes. | [01](01-choose-collector/) |
| Can Logstash or Agent be clustered? | No. Build it with sender-side load balancing, L4 load balancing or Kafka. | [03](03-no-gap-ingest/) |
| If Agent's output is switched to Logstash, do logs come in again? | Check whether you edited the address of an existing output for the same cluster or assigned a new output. A new assignment can cause the agent to reread retained logs. | [03](03-no-gap-ingest/#when-changing-outputs-editing-and-replacing-are-different) |
| Old logs came in again after Agent restarted | filestream identifies files by a hash of their first bytes. Changing fingerprint settings or the input `id` makes it read from the beginning. | [03](03-no-gap-ingest/#pattern-4-using-source-retention-as-a-buffer) |
| Can documents in the failure store be reprocessed? | After fixing the cause, put them back with a pipeline that extracts the original and `_reindex`. In the lab, all 60 were restored. | [02](02-where-to-parse/#reprocessing-failed-documents) |
| Can UDP syslog loss be brought to zero? | Not while any UDP segment remains. Switch to TCP close to the devices and measure drops on the remaining segment. | [04](04-syslog-udp/) |
| How do we prove we received everything? | Compare sent and stored IDs for the same interval. Count gaps and duplicates separately. Leave completeness unverified if only the totals match or the sender’s records are unavailable. | [05](05-count-reconciliation/) |
| Where do documents that failed and were not stored go? | Check the [failure store](https://www.elastic.co/docs/manage-data/data-store/data-streams/failure-store) for ingest pipeline and mapping errors on data streams where it is enabled. Look for version conflicts and authorization errors in the write response. | [02](02-where-to-parse/), [05](05-count-reconciliation/) |
| Can open source nginx or HAProxy be used for UDP load balancing? | Both healthy and stopped UDP syslog receivers can be silent. Check where new IDs arrive when you stop one receiver. Forwarding errors in nginx and separate TCP or agent checks in HAProxy alone cannot confirm delivery. | [04](04-syslog-udp/) |
| How many resources does one Logstash node need? | Start with a 4GB to 8GB heap, and measure throughput yourself with production data. | [07](07-collector-sizing/) |

## Reading order

Reading 01 first shows where the other articles fit. 03, 04 and 05 share the same measurement method (sequence-based loss and duplicate counting), so I recommend reading them in a row.
