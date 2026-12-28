---
title: "Reducing log loss during Elastic Agent and Logstash restarts"
description: "Identify which stages retries and buffers protect. Stop one collector at a time and check failover, then verify that the backlog drains after restart."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Gap-free ingest
  order: 3
tags: [ingest, changes]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

You stop one collector and new logs arrive through another. What happened to the events queued on the stopped collector? Reconcile the handoff and check again after the original collector recovers and drains its queue.

:::note[Scope]
- On December 25, 2026, we checked the Elastic Stack 9.x guidance on output changes, persistent queues, and retries. The tests cover only the paths identified below.
- The [Fleet configuration test](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/no-gap) used one Elastic Agent 9.5.5 enrolled in Elastic Cloud Hosted 9.5.5 to check when it rereads files.
- On December 20, 2026, I tested graceful stops and delayed acknowledgments separately with UDP, Filebeat 9.5.5, two Logstash 9.5.5 instances, and Elasticsearch 9.6.0. The sender targeted 500 synthetic events per second (EPS). These tests used no persistent queue and did not verify recovery after a restart.
:::

[Key takeaway](#key-takeaway)

## Where gaps happen

What happens to data when a collector stops depends more on the source than on the collector.

| Kind of source | Examples | When the collector stops |
| --- | --- | --- |
| The source retains the data | Files, S3 and SQS, API polling, Kafka | Check that the checkpoint survives and the reader can catch up before the data expires |
| The sender waits for acknowledgment | Agent → Logstash, Agent → Elasticsearch | An unacknowledged event can be retried while the sender still has the data |
| The source discards events after sending | TCP or UDP syslog without buffering or retries | Identify a replay source for events missed while the receiver was unavailable |

On top of that, there are events queued inside the collector. Events in a memory queue disappear when the process dies, and unless the previous stage resends them, they are lost.

The basis:

- Beats send at-least-once to outputs that support acknowledgments (Elasticsearch, Logstash, Kafka and others). If the output received an event but could not return an ack, the same event is sent again and a duplicate can occur ([Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)). Agent's [Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output) keeps events in memory until it receives an acknowledgment, but the same page says events are typically dropped after `max_retries` attempts (default 3). We could not confirm from the docs whether the same guarantee applies to every Agent output.
- Logstash [TCP and UDP inputs](https://www.elastic.co/docs/reference/logstash/persistent-queues) lack event acknowledgments. The [HTTP input](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-http) can return 429. Retry with backoff and jitter on 429. Processing can continue after a client timeout, so reconcile writes when resending the event.
- Users cannot configure a disk queue on Agent ([Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)). When Agent's memory queue is full, a file input stops reading and waits, but a UDP input has nowhere to put the packets it receives. That difference is the starting point of [04](../04-syslog-udp/).

```mermaid
flowchart LR
    subgraph R["Sources"]
        F["Files, queues, APIs"]
        P["TCP, UDP, HTTP push"]
    end
    subgraph C["Collection layer"]
        A["Agent<br/>memory queue"]
        L["Logstash<br/>memory queue or PQ"]
    end
    ES["Elasticsearch"]
    F -- "can be read again" --> A
    P -- "depends on sender retry policy" --> L
    A -- "ack-based resend" --> L
    L -- "Bulk API" --> ES
```

## Patterns

| Pattern | Suits | When one node stops | Cost |
| --- | --- | --- | --- |
| 1. Sender-side load balancing | Agent → Logstash | Agent resends to another Logstash node. Duplicates possible | Two or more Logstash nodes |
| 2. L4 load balancing | TCP, HTTP push | The load balancer removes the node through health checks and sends new connections elsewhere. Unsent data on broken connections depends on how the source reconnects | Redundant load balancers (VIP) |
| 3. Separate with Kafka | Push sources, environments where the processing layer changes often | The processing layer can restart freely. The receiving layer is made redundant with pattern 2 | Running Kafka |
| 4. Use source retention | Files, queues | Picks up where it left off after a restart | Log rotation and queue retention longer than the collector's downtime |

### When changing outputs: editing and replacing are different

Patterns 1 and 3 start by changing Agent's output from Elasticsearch to Logstash or Kafka. The result differs a lot depending on whether you edit the existing output or assign a newly registered output to the policy.

Before switching, check the [subscription matrix](https://www.elastic.co/subscriptions) separately for [per-policy](https://www.elastic.co/docs/reference/fleet/agent-policy) and [per-integration](https://www.elastic.co/docs/reference/fleet/integration-level-outputs) output assignment. For per-integration routing, the destination clusters must also have the same subscription level.

| Action | Example | Result |
| --- | --- | --- |
| Keep the output assigned to the policy and only edit its settings | Adding a host that points to the same cluster, or changing a fixed IP to a load balancer address in front of the same cluster | No re-collection |
| Register a new output and assign it to the policy | Creating a new Logstash output in Fleet Settings and switching the policy's Output for integrations to it | Collected logs are likely to be sent again from the beginning |

The official documentation explains it like this ([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)).

- When a new output is assigned to a policy, Agent removes and recreates all integrations attached to that output. The new output gets a new UUID.
- Because the UUID changes, a new registry that tracks collection positions is created. So Agent resends the events and logs it is configured to collect.
- If you need to change an output, editing the existing output is better than creating a new one. As an example, the documentation says that switching from a fixed IP to a global load balancer pointing to the same cluster causes re-collection if done with a new output, and does not if done by editing the existing output.

Even with 30 days of logs on disk, the input paths, modification times, and exclusion rules determine which files qualify for another read. Several Agents may start reading them around the same time as a [policy change](../08-fleet-at-scale/#fleet-structure-policies-revisions-check-in) reaches them. Compare source sequences with stored document IDs to identify duplicate writes.

So the decision splits like this:

- **If the destination cluster is the same**, do not create a new output. Adding hosts, switching the address to a load balancer, and adjusting TLS or presets are all edits to the existing output.
- **If you need to assign a new output**, check how much data might be read again. One example is switching from direct Elasticsearch delivery to Logstash or Kafka.

1. Change a canary policy with the same integration setup first, and count how much came in again with the method in [05](../05-count-reconciliation/).
2. Before using [filestream’s `ignore_older`](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream), check for unread lines in older files. The filter uses file modification time, so it can skip unread data. Set `ignore_older` longer than `close.on_state_change.inactive`. The migration documented for [Custom Filestream logs](https://www.elastic.co/docs/reference/integrations/filestream) differs from the output change tested below.
3. Split large policies into several and switch them one policy at a time.
4. Block the remaining duplicates with fingerprint `_id` values ([05](../05-count-reconciliation/#finding-and-preventing-duplicates)). This only helps if the fingerprint was already on before the switch. If earlier documents were stored with auto-generated IDs, the same event comes back in with a different `_id`. The same `_id` in a different backing index is not blocked either.

The [recorded Fleet test](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/results/fleet-output-change.csv) used one Agent and one 1,000-line file. The table shows cumulative document counts in one data stream. In the [test script](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/fleet-output-change.js), [`COUNT_DISTINCT(message, 40000)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) returned 1,000 at every step. This estimate cannot confirm that every line matched. This was one sequence of changes. Repeatability under other conditions remains unverified.

| Step | Change | Documents | Read again |
| --- | --- | --- | --- |
| 1 | First collection (output `default`) | 1,000 | |
| 2 | Policy output changed to another already-registered Elasticsearch output (same cluster) | 2,000 | Yes |
| 3 | That output's preset changed from `balanced` to `throughput` | 2,000 | No |
| 4 | Policy output changed back to the original `default` | 3,000 | Yes |
| 5 | Only a tag added to the integration | 3,000 | No |
| 6 | Integration deleted and added again with the same settings | 4,000 | Yes |
| 7 | `ignore_older: 5m` added, then the policy output changed again (the file had not changed for more than 5 minutes) | 4,000 | No |

- Even when both outputs point to the same cluster, changing the output assigned to the policy made the Agent read from the beginning again. Switching back to an output it used before did not resume from the old position either.
- Editing the output itself did not trigger a re-read. As the official documentation recommends, edit the existing output when the destination stays the same.
- In the last step the file had been unchanged for over five minutes, and its document count stayed flat. This test did not cover a file that was still being written.

### Pattern 1: Agent to several Logstash nodes

Put several hosts in Agent's Logstash output. With `loadbalance` off, Agent picks one at random, and if it cannot reach that host, it picks another at random ([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)). With `loadbalance` on, it spreads events across the hosts.

Before using the [Logstash output](https://www.elastic.co/docs/reference/fleet/ls-output-settings), install the assets for every integration in the policy on the destination cluster. Policies used by Fleet Server or APM cannot send integration data or Agent monitoring data to Logstash.

In the Logstash output settings in Fleet, add several hosts and put the following in the advanced YAML.

```yaml
loadbalance: true
```

- Another Logstash instance may process a retry after an acknowledgment fails to arrive. If both writes succeed with auto-generated Elasticsearch IDs, two documents represent the same event. See [05](../05-count-reconciliation/#finding-and-preventing-duplicates) for choosing a stable key.
- The official documentation says Beats load-balance across a group of Logstash nodes, and recommends at least two Logstash nodes for high availability ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).

![Logstash output settings in Fleet. Two hosts are listed under Logstash hosts, and loadbalance is enabled in Advanced YAML configuration.](../../../../assets/ingest/ingest-fleet-logstash-output.jpg)

Until this output is assigned to a policy, Agent keeps sending to the existing output. The output is chosen under Output for integrations in the Agent policy. Switching from the existing Elasticsearch output to this one can re-collect file logs, so read [the section above](#when-changing-outputs-editing-and-replacing-are-different) before switching.

The Logstash pipeline follows the example in the official documentation ([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)).

```ruby
input {
  elastic_agent {
    port => 5044
    enrich => none
    ssl_enabled => true
    ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    ssl_certificate => "/etc/logstash/certs/logstash.crt"
    ssl_key => "/etc/logstash/certs/logstash.pkcs8.key"
    ssl_client_authentication => "required"
  }
}
output {
  if [@metadata][_id] {
    elasticsearch {
      hosts => ["https://es01:9200", "https://es02:9200"]
      api_key => "${ES_API_KEY}"
      data_stream => true
      document_id => "%{[@metadata][_id]}"
      manage_template => false
      ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    }
  } else {
    elasticsearch {
      hosts => ["https://es01:9200", "https://es02:9200"]
      api_key => "${ES_API_KEY}"
      data_stream => true
      manage_template => false
      ssl_certificate_authorities => ["/etc/logstash/certs/ca.crt"]
    }
  }
}
```

The example uses port `9200` for self-managed Elasticsearch. For [Elasticsearch Serverless](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch), set `hosts` in both branches to the project endpoint with explicit port `443` and authenticate with an API key.

- `enrich => none` keeps the input from adding fields to events. The same documentation recommends not changing the structure of documents sent by Agent in the pipeline. If the structure changes, the integration's ingest pipeline may not work as expected.
- With [client authentication](https://www.elastic.co/docs/reference/logstash/plugins/plugins-inputs-elastic_agent) set to `required`, the example requires a client certificate signed by a trusted authority. Check separately that the sender is authorized.
- The `[@metadata][_id]` branch passes the document ID that Agent set with a fingerprint through to Elasticsearch. Without this branch, the deduplication done on the Agent side is lost on the way through Logstash ([05](../05-count-reconciliation/#finding-and-preventing-duplicates)).

If the stored volume per minute stays flat after stopping a node, did failover work? The [earlier exercise](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/compose) preserves the stop sequence but lacks the original per-interval counters and sent IDs. Approximate throughput alone cannot establish where a loss occurred or rule out duplicates.

How many documents reached Elasticsearch when Filebeat reported an output `total` of 4,130? Check [UDP reception](../04-syslog-udp/#what-the-lab-showed) for gaps first. The tests below show how the same output count led to different stored counts.

### Pattern 2: L4 load balancing in front of TCP and HTTP sources

When the source pushes data and cannot be given several receiver addresses, put a load balancer in front. The official documentation also recommends spreading data across a group of Logstash nodes with a load balancer such as HAProxy (same page).

```text
frontend syslog_tcp
    mode tcp
    bind *:6514
    default_backend logstash_syslog

backend logstash_syslog
    mode tcp
    balance leastconn
    option tcp-check
    server ls1 10.0.0.11:6514 check inter 2s fall 2 rise 3
    server ls2 10.0.0.12:6514 check inter 2s fall 2 rise 3
```

Things to watch with a load balancer:

- Load is split per connection. Sources that keep one TCP connection open for a long time, such as firewalls, stay on the node they first connected to. With few sources, load is not spread evenly.
- Drain connections before removing a node. Put the node in drain state on the load balancer, confirm that the sources have reconnected to other nodes, and only then stop it. Stopping it right away can lose data in the send buffers of connections attached to that node.
- Make the load balancer redundant too. Without a VIP setup such as keepalived, the point of failure just moves from Logstash to the load balancer.

### Pattern 3: Separating receiving and processing with Kafka

With Kafka between the receiving layer and Elasticsearch, Kafka holds the data while the layers behind it are stopped or changed. The receiving layer only writes to Kafka, and the consuming layer reads from Kafka and sends to Elasticsearch.

Both the front and back ends are Fleet-managed Elastic Agents. The front-end Agents write with the Kafka output ([Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)), and the back-end Agents read with the Kafka Log Consumer integration ([Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)). Configuration rollout, upgrades and health checks for both layers then go through the same Fleet policy workflow. With Logstash, you would have to manage pipeline files and deployment separately for each layer.

[Elastic’s Kafka reference architectures](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es) use Logstash before Kafka and either Logstash or a Kafka ES sink afterward. The design below uses Agents on both sides instead.

```mermaid
flowchart LR
    S["Devices, applications"] --> LB["L4 LB (VIP)"]
    LB --> R1["Receiving Agent 1<br/>(Kafka output)"]
    LB --> R2["Receiving Agent 2<br/>(Kafka output)"]
    R1 --> K["Kafka"]
    R2 --> K
    K --> C1["Consuming Agent 1<br/>(Kafka Log Consumer)"]
    K --> C2["Consuming Agent 2<br/>(same group_id)"]
    C1 --> ES["Elasticsearch"]
    C2 --> ES
```

#### Front end: receiving Agents

Keep the receiving integrations (syslog, TCP, device-specific integrations) as they are and change only the output to Kafka. If file inputs are in the same policy, replacing the output may re-collect them ([the section above](#when-changing-outputs-editing-and-replacing-are-different)). The output is chosen in the Agent policy, and if your subscription supports it, each integration can have its own output ([Fleet settings](https://www.elastic.co/docs/reference/fleet/fleet-settings)). Events go into Kafka as JSON with the same structure Agent would send directly to Elasticsearch, including the `data_stream.*` fields. The back end uses these fields to find the original data stream.

Three Kafka output settings affect loss:

- Set ACK reliability to Wait for all replicas to commit instead of the default Wait for local commit. The default is `required_acks: 1` in the [Agent Kafka output](https://www.elastic.co/docs/reference/fleet/kafka-output). The [Kafka documentation](https://kafka.apache.org/41/configuration/producer-configs/) says that with `acks=1`, a record is lost if the leader fails before followers replicate it. Do not wait can lose events silently on errors.
- Start with a single Default topic. If sources differ a lot in retention or throughput, split by `data_stream.dataset`. When you split topics, add them to the Topics list of the back-end integration too.
- Set Kafka's `log.message.timestamp.type` to LogAppendTime instead of the default CreateTime. Agent puts the event's original time in the Kafka message timestamp, so events older than the retention period (backlogged file logs, for example) are deleted as soon as they reach Kafka. From Kafka 3.6, if `log.message.timestamp.before.max.ms` or `after.max.ms` is set on the broker or topic, messages with a large time difference may be rejected. The check runs only with CreateTime, not with LogAppendTime.

The ACK reliability and timestamp behavior come from [Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings). The timestamp is a Kafka broker or topic setting, not an Agent setting, so decide it together with the team that runs Kafka.

#### Back end: consuming Agents

Add the Kafka Log Consumer integration with the same Group ID to several consuming Agents. Within one group, each partition is read by only one Agent, so when one Agent stops, the remaining Agents take over its partitions. This is not Agent clustering; the Kafka consumer group does the splitting. If there are fewer partitions than consuming Agents, the extra Agents have no partition to read ([Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)).

This integration writes the Kafka message into the `message` field of the `logs-kafka_log.generic` data stream. Left as is, the data skips the front-end integration's mappings and ingest pipeline. So set the pipeline below in the integration's Ingest Pipeline setting. It unpacks the JSON to restore the original fields and sends the document to its original data stream with `reroute`.

```json
PUT _ingest/pipeline/kafka-agent-unwrap
{
  "description": "Unpacks Elastic Agent events received through Kafka and sends them to their original data stream",
  "processors": [
    {
      "json": {
        "field": "message",
        "add_to_root": true
      }
    },
    {
      "set": {
        "if": "ctx['@metadata']?._id != null",
        "field": "_id",
        "copy_from": "@metadata._id"
      }
    },
    {
      "remove": {
        "field": "@metadata",
        "ignore_missing": true
      }
    },
    {
      "reroute": {
        "if": "ctx.data_stream?.type == 'logs' && ctx.data_stream?.dataset != null && ctx.data_stream.dataset != 'kafka_log.generic'"
      }
    }
  ],
  "on_failure": [
    {
      "set": {
        "field": "error.message",
        "value": "kafka-agent-unwrap: {{{_ingest.on_failure_message}}}"
      }
    }
  ]
}
```

- `add_to_root` in `json` overwrites overlapping top-level fields with the original event's values (default `replace`). `message`, `@timestamp`, `agent` and `host` go back to the front-end Agent's values. `kafka.topic`, `kafka.partition` and `kafka.offset`, added by Kafka Log Consumer, are not in the original event, so they stay and help trace which offset a document came from ([JSON processor](https://www.elastic.co/docs/reference/ingest-processor/json-processor)).
- This example copies `@metadata._id` to the document ID when present, then removes `@metadata`. The [9.5.5 lab notes](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/ingest/no-gap/kafka-agent-unwrap.console) report status 409 for the second `create` with the same key. The original response is unavailable, so the result remains unverified. Check that the producer includes the key.
- `@metadata.pipeline` is not executed; it is removed. If you were specifying an ingest pipeline directly in the integration's input settings, it does not apply on the Kafka path, so move that processing into a `@custom` pipeline ([02](../02-where-to-parse/#filling-gaps-with-a-custom-pipeline)).
- Without `dataset` and `namespace`, `reroute` uses the document's `data_stream.dataset` and `data_stream.namespace`. Once moved, the ingest pipeline of that data stream runs, so the integration's parsing and `@custom` pipelines behave the same as when sending directly to Elasticsearch ([Reroute processor](https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)).
- `reroute` cannot change a data stream's type. Send only logs through this path; metrics are simpler to send directly with the Elasticsearch output.
- The integration needs permission to write to the target data stream. From 1.3.0, Kafka Log Consumer has permission to reroute to `logs-*-*` (integration changelog).
- A JSON parsing failure triggers [`on_failure`](https://www.elastic.co/docs/manage-data/ingest/transform-enrich/ingest-pipelines), which sets `error.message`. Valid JSON without a target dataset can simply skip `reroute` without raising an error. Check the documents left in `logs-kafka_log.generic`, including those with no error field.

This example differs from the [reference architecture](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es). Compare a valid event, an event missing the target dataset, and malformed JSON using synthetic inputs with `POST _ingest/pipeline/kafka-agent-unwrap/_simulate`. Check the actual destination and indexing errors in a separate test environment.

#### When you need Logstash

Use Logstash as the consuming layer only when you need one of the following. The division of roles is covered in [02](../02-where-to-parse/).

- Transformations ingest pipelines cannot do, such as enrichment by querying external systems
- Sending the same data somewhere other than Elasticsearch

In that case, turn off `ecs_compatibility` in both the Logstash Kafka input and the `json` codec. If Logstash changes the document structure Agent created, the fields no longer match what the integration data stream expects ([Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)).

```ruby
input {
  kafka {
    bootstrap_servers => "kafka1:9092,kafka2:9092"
    topics => ["logs-ingest"]
    group_id => "logstash-consumer"
    ecs_compatibility => "disabled"
    codec => json { ecs_compatibility => "disabled" }
  }
}
```

The official documentation also recommends turning on the PQ for Logstash nodes that read from Kafka ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).

Either way, set Kafka retention longer than the longest time the consuming layer could be down.

### Pattern 4: Using source retention as a buffer

File logs stay on disk while the collector is stopped, and Agent reads from its recorded position when it restarts. In this case, the condition for "no gaps" is the log rotation policy, not the collector. If rotation deletes a file while the collector is stopped, that part is lost. Keep logs longer than the longest time the collector could be stopped by an upgrade or failure.

The "recorded position" depends on how files are identified (file identity). In 9.x, filestream identifies files by default with a hash of their first 1024 bytes (fingerprint), so that a reused inode is not mistaken for the same file ([filestream input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream)). Know the behavior this causes.

| Situation | Behavior | Basis and what to do |
| --- | --- | --- |
| Files smaller than 1024 bytes | Before 9.5, not read until the file reaches that size. From 9.5, the default growing fingerprint tracks small files too | [Rolling Filebeat back from 9.5 or later to a pre-9.5 version](https://www.elastic.co/docs/reference/beats/filebeat/file-identity) can cause a small file already read to be read again when it reaches the threshold |
| copytruncate rotation | From 9.5, detected without extra settings when fingerprint defaults are used | The separate `rotation.external.strategy.copytruncate` option is in technical preview. The current default `fingerprint` ignores it |
| Changing fingerprint settings (offset, length) | Every file matching the paths is read again from the beginning | Do not change them in production |
| Changing the filestream input `id` | Filestream cannot track file state, so [data can be duplicated](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream) | In the single Fleet test above, removing and re-adding the integration caused a full re-read (step 6). The record notes that the stream `id` changed but keeps neither value. Editing only the integration settings (step 5) did not trigger a re-read |
| Changing `file_identity` to another method | Only switching from `native` or `path` to `fingerprint` migrates the state. Other changes can create duplicates | Same page |
| Migrating from Custom Logs (`log` input) to filestream | [Switching Custom Logs packages in Fleet](https://www.elastic.co/docs/reference/integrations/filestream) does not transfer read positions. Check for unread data before using `Ignore Older` or `Exclude Files` to limit replay | When [migrating Filebeat inputs directly](https://www.elastic.co/docs/reference/beats/filebeat/migrate-to-filestream), stop the old input before applying `take_over` to matching paths. The [filestream input reference](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-filestream) marks `take_over` as beta, while the migration guide labels its syntax examples GA, so the two pages disagree on the release stage. The `log` input is disabled by default from 9.0 |

RFC 3164 syslog files that are read again have no year, so the current year is attached again ([02](../02-where-to-parse/#common-breaking-points)). Past events are stored as if they were recent, and detection rules can fire again.

## Logstash persistent queue

A [persistent queue (PQ)](https://www.elastic.co/docs/reference/logstash/persistent-queues) stores events on disk between Logstash inputs and filters. An input can acknowledge an event to the sender once it writes the event to the queue. The queue marks the event as processed after all filters and outputs finish. The sender’s acknowledgment (ACK) alone cannot confirm storage in Elasticsearch.

| Setting | Default | Meaning |
| --- | --- | --- |
| `queue.type` | `memory` | Must be changed to `persisted` to turn on the PQ |
| `queue.max_bytes` | 1024mb | Queue size per pipeline. The sum across pipelines must be smaller than the disk |
| `queue.checkpoint.writes` | 1024 | Checkpoint after this many writes. 1 means a checkpoint per event (maximum durability, more disk writes) |
| `queue.drain` | `false` | With `true`, the queue is emptied before shutdown |

```yaml
# logstash.yml
queue.type: persisted
queue.max_bytes: 50gb
queue.checkpoint.writes: 1
```

Things to watch with the PQ:

- On restart the node resumes processing queued events. A crash before a checkpoint is committed can lose events. Work interrupted in progress can also run again. Other nodes have no replica of this queue.
- For at-least-once, use `queue.checkpoint.writes: 1`. This is the value the official documentation recommends, and it increases disk writes ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- Make the disk redundant. RAID on premises, replicated volumes in the cloud (same page).
- Compare throughput, CPU use, and disk write latency under the same load before and after the change. The trial did not measure the cost of these settings.
- Separate pipelines and queues let other outputs continue while the stalled output has space in its queue. In the [output isolator pattern](https://www.elastic.co/docs/reference/logstash/pipeline-to-pipeline), filling either downstream queue stalls both outputs.

PQ sizing is covered in [07](../07-collector-sizing/#persistent-queue-disk).

## Rolling upgrade procedure

Before taking a receiver offline, verify that another path can accept its traffic and that the remaining nodes have capacity.

### Logstash nodes

1. Pick the node to upgrade. If there is a load balancer in front, put the node in drain state. If only the Agents balance the load, redirect new requests away from the node under maintenance.
2. Run `GET _node/stats/pipelines` twice on that node. Check that `events.in` stopped rising for the same pipeline while the other path continued to receive events.
3. If you might roll back to a version that cannot read [compressed PQ entries](https://www.elastic.co/docs/reference/logstash/persistent-queues), drain any compressed events with `queue.drain: true` on the current version before shutting down. Pause the rollout if a blocked output prevents the queue from draining.
4. Upgrade and restart the node. Once the pipeline is ready, route traffic back to it.
5. Once input and output counts start rising again and the backlog clears, select a fixed range of sent sequences. Wait for a [refresh](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-refresh) to make the last writes searchable, then reconcile stored records against that range. Wait to upgrade the next node until you resolve gaps and unexplained duplicates.

If sequences are still missing, check the Logstash Elasticsearch output logs. [A bulk request can return HTTP 200](https://www.elastic.co/docs/reference/logstash/dead-letter-queues) even when individual writes fail. For item errors 400 and 404, the [output plugin](https://www.elastic.co/docs/reference/logstash/plugins/plugins-outputs-elasticsearch) sends the failed event to the dead letter queue (DLQ). If the DLQ is disabled, the plugin logs the error and drops the event. Locate a copy of each missing event before replaying it.

### Agent

- On Stack 9.1 or later, if your subscription supports automatic upgrades and a Fleet policy targets 10 or more Agents for an automatic minor or patch upgrade, a rollout period is added automatically and the upgrade proceeds in batches. The period is the larger of 10 minutes or `number of Agents x 0.03` seconds. You can also set a maintenance window for a manual rolling upgrade. Check eligibility separately for scheduling a specific start time ([Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)).
- Agent restarts during the upgrade. File inputs continue where they left off, but TCP and UDP reception on that Agent stops in the meantime. Run two or more dedicated receiving Agents and upgrade them one at a time.
- For [manual rollback in Fleet](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent), both the previous and current versions must be 9.3.0 or later. Roll back within 7 days of upgrading, with an eligible subscription and the previous installation files on disk. DEB and RPM installations are ineligible. Check for replay afterward.

### Fleet Server

[Elastic Cloud Serverless](https://www.elastic.co/docs/reference/fleet/fleet-server) automatically configures hosted Fleet Server for Observability and Security projects. On-premises Fleet Server is unavailable in Serverless. If you manage Fleet Server yourself, run several instances behind a load balancer. Increase the load balancer timeout to match Agents' long-polling connections, and use `GET /api/status` for health checks ([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
[Fleet Server](https://www.elastic.co/docs/reference/fleet/fleet-server) is the control plane for policy updates, status collection, and coordinating Agent actions, so stopping it halts management tasks such as policy changes and upgrades. We did not test whether Agents keep sending data meanwhile.

## Operations

- Gaps in the collection layer usually show up first as falling counts. Watch the last received time per source and throughput per stage with the dashboard in [06](../06-flow-dashboard/).
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates) (Stack 9.2 or later) require an eligible subscription or trial before installation or upgrade. Enable the rules, which are off by default, and review each Agent ID and component ID. High pipeline queue fires when peak queue utilization exceeds 90%. Dropped events fires when dropped events reach at least 5% of acknowledged events. If no events were acknowledged, leave the ratio undefined.
- [`queue_backpressure`](https://www.elastic.co/docs/reference/logstash/tuning-logstash) reflects the time inputs spend trying to push events into the queue. Compare the same pipeline over time. If the metric rises, check filters and outputs separately for delays.

## Gaps and duplicates during a stop

Does a graceful stop alone store the same log twice? I sent one message per sequence from 0 through 3,999 at a target of 500 events per second for eight seconds. Each trial used a fresh index. The **sequence in a message** identifies a send. The **Elasticsearch document ID** identifies a document within an index. Both earlier runs retained the stored sequences, so we could count occurrences of each one.

In the [earlier stop trials](https://github.com/Munsik/engineering-notes/tree/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results), Filebeat recorded 4,000 acknowledgments in each run. Compare the [Filebeat output metrics](https://www.elastic.co/docs/reference/beats/filebeat/understand-filebeat-logs) with the stored documents.

| Stop trial at 500 EPS | Output `total` / `failed` | Documents / distinct sequences | Sequences stored twice |
| --- | ---: | ---: | ---: |
| [Run 1](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-1-stop-500.json) | 4,130 / 130 | 4,000 / 4,000 | 0 |
| [Run 2](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-2-stop-500.json) | 4,260 / 260 | 4,130 / 4,000 | 130 |

Sequences 1,950–2,079 each appeared twice in the second run. The records lack the original document IDs and per-path acknowledgment times. They leave two questions unanswered. Did a retry cause the duplicates? If so, when did it start? The 260 failures measure neither missing IDs nor duplicates.

A separate follow-up stored 4,000 documents from 4,000 messages in each of four controls and 10 graceful stops. Stop requests were scheduled 2.00 to 2.16 seconds after the start signal. All 10 stops recorded 4,130 for output `total` and 130 for `failed`, with no repeated sequences in storage. Eight stops have sender and storage ledgers. Only the original summaries remain for the other two.

**If Filebeat records 4,000 acknowledgments but a search finds 3,900, should you resend 100?** In the [first follow-up stop](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/stop-1.json), the sample at 9.069 seconds showed Filebeat output `acked` at 4,000 and `active` at zero. Elasticsearch returned 3,900 for `_count`. The next sample, at 10.086 seconds, returned 4,000. In a [control with both receivers running](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/pair-1.json), the count rose from 3,510 to 4,000 in consecutive samples with the same output readings.

The [sampling code](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/capture.py#L48-L52) queried Filebeat and then Elasticsearch. These samples cannot distinguish indexing still in progress from a delay before indexed documents became searchable. For the [final check in the lab](https://github.com/Munsik/engineering-notes/blob/3050eb70fd68a64714204843bab5cec3c2a54d2f/labs/editorial-103/delivery/capture.py#L97-L123), the script requested a refresh after the readings stabilized. In production, wait for a periodic refresh when possible and check again. Replaying the apparent shortfall immediately can duplicate events already stored.

When can one sequence leave two documents? In a separate test, both receivers stayed up. I delayed only the acknowledgment of the first 130 events by five seconds. For this test, I set Filebeat's response timeout to three seconds. The first connection went to A and the next to B. Each condition ran twice, reversing order the second time.

| Condition | Processed by A / B | Documents / distinct sequences | Sequences stored twice |
| --- | ---: | ---: | ---: |
| Normal reply, automatic IDs | 4,000 / 0 | 4,000 / 4,000 | 0 |
| Delayed reply, automatic IDs | 130 / 4,000 | 4,130 / 4,000 | 130 |
| Delayed reply, stable IDs | 130 / 4,000 | 4,000 / 4,000 | 0 |

In both delayed trials with automatic IDs, sequences 0–129 appeared once on each path. The two documents for each sequence had identical Filebeat timestamps and payloads but different receivers and document IDs. With the same delay and stable IDs, the receivers still processed 4,130 events. Writing again with the `index` action in the same regular index left 4,000 documents. This comparison explains only the trials with an intentional delay.

Gaps and repeats can coexist. Suppose you send 1, 2 and 3 once each, then find 1, 1 and 1 in storage. The totals match. Two sequences are missing (2 and 3), one sequence repeats (1), and it has two extra copies. Set aside any sequences outside the sender manifest for that run.

The stable key here was the entire 256-byte synthetic message, including its sequence. In production, include source and run boundaries so legitimate repetitions stay distinct. A data stream uses `create`, which can return a conflict for the same ID in the same target. After rollover the same ID can exist in different backing indices. [Delivery records and checks](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/delivery) · [Filebeat deduplication](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) · [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)

The older 8,000 EPS trials were separate. Of 64,000 sequences, 48,298 / 53,475 arrived with both targets up and 38,520 / 50,063 during a stop. The 40,120 / 51,663 stored documents in the stop trials included 1,600 sequences seen twice in each run. These results cannot establish behavior during a crash or persistent queue durability.

In a [separate test](https://github.com/Munsik/engineering-notes/tree/a0e8a8ed20427cb310ad9aeb232ea1996137bbb5/labs/editorial-103/receipt-and-analysis), we sent sequence 42 twice to the same ordinary index in Elasticsearch 9.6.0. Generated IDs left two documents. With a fixed ID, the second write updated the first document. The results matched on a fresh node. These writes bypassed the collectors, so they cannot explain the earlier duplicates.

### When sequence numbers restart

In a [self-managed Elasticsearch 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/5c5ffec1949a5d381d1f446d4ae4f1127a0808ad/labs/editorial-103/retries-and-revisions), a single source used sequence 42 in runs a and b for two separate events. We wrote a, then b, then retried b in the same ordinary index. Using `42` as the document ID left only b. Using `a-42` and `b-42` left one copy of each event. Repeating the synthetic input on a fresh node gave the same results.

If the sender can reuse sequence numbers, include the run ID in the document ID. Keep the original run ID on retries. These writes bypassed the collectors, so the test cannot explain the duplicates in the earlier stop tests.

For a [data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams), check the write index as well. In [two tests on self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/07f4f57c2e2744aea50cc2f1294e35722654b701/labs/editorial-103/visibility-and-rollover), we stored one event as `a-42` and resent the same payload. The [bulk `create` item](https://www.elastic.co/docs/api/elasticsearch/operation/operation-bulk) returned 201 on the first write and 409 on retry. After rollover changed the write index, another retry returned 201 and left one copy in each of two indices. An item status of 409 alone doesn’t tell you whether the payloads match. Have the ingest operator record the index name and ID from the response, search the entire stream and compare each copy with the original event.

Even matching totals can hide a gap. In [two tests on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/e67fbe457b3685ec73444ee441538ada60b309d6/labs/editorial-103/identity-and-receipts), one synthetic source sent sequence 42 once in run a and once in run b. We indexed one copy from each run in one index and two copies from a in another. Both searches returned two records for 42. Grouping by run exposed a missing b and an extra a in the second index. Recover only sequence 42 from b and investigate the duplicate from a separately.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results) · [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Reconcile missing sequences before stopping the next collector. The ingest owner should compare the sender’s list with the stored records.**

These stop tests cannot tell you how often duplicates occur during normal operation. In the second stop test at 500 events per second, all 4,000 sequence numbers reached storage, but 130 appeared twice. Ten subsequent graceful stops produced no duplicates.

Once the backlog clears and the last writes are searchable, count missing sequence numbers and extra copies separately for the same interval. If sources or runs reuse numbers, reconcile each source and run separately. Recover missing events from the originals and verify them again. Investigate duplicates using acknowledgment times for each path and document IDs.

Postpone the next stop if you lack the sender’s list, any events are still missing, or you can’t explain a discrepancy.

</aside>

| Situation | Recommended setup |
| --- | --- |
| File logs, Agent → Elasticsearch | Verify that both the source logs and the read position survive until the backlog clears after restart |
| Agent → Logstash | Two or more Logstash nodes + several hosts in the Agent output. [Reconcile duplicates](../05-count-reconciliation/) before choosing how to handle them |
| Agent's output must change | For the same cluster, edit the existing output. If the destination changes and a new output must be assigned, plan for re-collection with a canary, `ignore_older` and a policy-by-policy rollout |
| TCP syslog, HTTP push | L4 load balancing (VIP) + two or more receivers. Drain nodes before stopping them |
| The processing layer must stop and change freely | Receiving Agents → Kafka → consuming Agents, all managed by Fleet. Logstash only for transformations ingest pipelines cannot do |
| The collection layer must ride out Elasticsearch outages | Logstash PQ, sized by how long it must hold out |
| Sources that only support UDP | The setup in [04](../04-syslog-udp/) |

## References

- [Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)
- [Logstash output for Elastic Agent](https://www.elastic.co/docs/reference/fleet/logstash-output)
- [Beats and Elastic Agent capabilities](https://www.elastic.co/docs/reference/fleet/beats-agent-comparison)
- [Kafka output settings](https://www.elastic.co/docs/reference/fleet/kafka-output-settings)
- [Kafka Log Consumer](https://www.elastic.co/docs/reference/integrations/kafka_log)
- [Elastic Agent to Elasticsearch with Kafka as middleware message queue](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)
- [Reroute processor](https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)
- [JSON processor](https://www.elastic.co/docs/reference/ingest-processor/json-processor)
- [Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)
- [Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)
- [Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)
- [Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)
- [Reference architecture: Agent to Logstash PQ](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/lspq)
