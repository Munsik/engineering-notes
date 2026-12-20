---
title: "Reducing log loss during Elastic Agent and Logstash restarts"
description: "Identify which stages retries and buffers protect. Stop one collector at a time and check failover, then verify that the backlog drains after restart."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 03. Gap-free ingest
  order: 3
---

You stop one collector and new logs arrive through another. What happened to the events queued on the stopped collector? Reconcile the handoff and check again after the original collector recovers and drains its queue.

:::note[Scope]
- Elastic Agent, Fleet and Logstash 9.x. The official documentation was rechecked in November 2026.
- The [Fleet configuration test](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/no-gap) used one Elastic Agent 9.5.5 enrolled in Elastic Cloud Hosted 9.5.5 to check when it rereads files.
- On December 20, 2026, I tested failover and delayed acknowledgments separately with UDP, Filebeat 9.5.5, two Logstash 9.5.5 instances and Elasticsearch 9.6.0. The 500 EPS trials use synthetic input to trace delivery.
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

- Beats and Agent send at-least-once to outputs that support acknowledgments (Elasticsearch, Logstash, Kafka and others). If the output received an event but could not return an ack, the same event is sent again and a duplicate can occur ([Deduplicate data](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication)).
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
    P -- "not resent" --> L
    A -- "ack-based resend" --> L
    L -- "bulk retries" --> ES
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

| Action | Example | Result |
| --- | --- | --- |
| Keep the output assigned to the policy and only edit its settings | Adding a host that points to the same cluster, or changing a fixed IP to a load balancer address in front of the same cluster | No re-collection |
| Register a new output and assign it to the policy | Creating a new Logstash output in Fleet Settings and switching the policy's Output for integrations to it | Collected logs are likely to be sent again from the beginning |

The official documentation explains it like this ([Considerations when changing outputs](https://www.elastic.co/docs/reference/fleet/fleet-settings-changing-outputs)).

- When a new output is assigned to a policy, Agent removes and recreates all integrations attached to that output. The new output gets a new UUID.
- Because the UUID changes, a new registry that tracks collection positions is created. So Agent resends the events and logs it is configured to collect.
- If you need to change an output, editing the existing output is better than creating a new one. As an example, the documentation says that switching from a fixed IP to a global load balancer pointing to the same cluster causes re-collection if done with a new output, and does not if done by editing the existing output.

How much is collected again equals how much is still on the source. If each host has 30 days of logs on disk, the Agents in the policy whose output changed resend those 30 days almost all at once, because a policy change spreads to that policy's Agents almost simultaneously ([08](../08-fleet-at-scale/#fleet-structure-policies-revisions-check-in)). Load piles onto the collection layer and Elasticsearch, and at the storage stage the data becomes duplicates.

So the decision splits like this:

- **If the destination cluster is the same**, do not create a new output. Adding hosts, switching the address to a load balancer, and adjusting TLS or presets are all edits to the existing output.
- If the destination really changes (from direct Elasticsearch to going through Logstash or Kafka, or to a different cluster), you have no choice but to assign a new output. Reduce the impact with the steps below.

These are the steps I use.

1. Change a canary policy with the same integration setup first, and count how much came in again with the method in [05](../05-count-reconciliation/).
2. Before switching, set `ignore_older` on file inputs so old files are skipped. The Filestream integration documentation recommends `ignore_older` and a temporary `ignore_inactive: since_first_start` to reduce duplicates when a new input reads files that Custom Logs already read ([Custom Filestream logs](https://www.elastic.co/docs/reference/integrations/filestream)). Replacing an output also creates a new registry, so the same method applies. It reduces duplicates but does not eliminate them.
3. Split large policies into several and switch them one policy at a time.
4. Block the remaining duplicates with fingerprint `_id` values ([05](../05-count-reconciliation/#finding-and-preventing-duplicates)). This only helps if the fingerprint was already on before the switch. If earlier documents were stored with auto-generated IDs, the same event comes back in with a different `_id`. The same `_id` in a different backing index is not blocked either.

Switching to another output that was already registered behaves the same way. With one Agent reading a single 1,000-line file, I changed the policy and outputs one step at a time and counted the documents in the data stream. Every step sent the same 1,000 lines.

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
- `ignore_older` worked. It is based on the file's last modification time, though, so a file that is still being written is read again from the beginning.

### Pattern 1: Agent to several Logstash nodes

Put several hosts in Agent's Logstash output. With `loadbalance` off, Agent picks one at random, and if it cannot reach that host, it picks another at random ([Logstash output](https://www.elastic.co/docs/reference/fleet/logstash-output)). With `loadbalance` on, it spreads events across the hosts.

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

- `enrich => none` keeps the input from adding fields to events. The same documentation recommends not changing the structure of documents sent by Agent in the pipeline. If the structure changes, the integration's ingest pipeline may not work as expected.
- `ssl_client_authentication => "required"` accepts only Agents with a certificate. Without it, anyone who can reach port 5044 can send events.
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

The official reference architecture describes a setup with Logstash on both sides of Kafka ([Elastic Agent to Elasticsearch with Kafka as middleware message queue](https://www.elastic.co/docs/manage-data/ingest/ingest-reference-architectures/agent-kafka-es)). When Logstash is really needed is covered at the end of this section.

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

- Set ACK reliability to Wait for all replicas to commit instead of the default Wait for local commit. The default acknowledges once the leader writes, so if the leader dies before replicating, the event can be lost. Do not wait loses events silently on errors.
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
- When Agent's Kafka output writes an event as JSON, it includes `@metadata` (`beat`, `type`, `version`, plus values Agent set such as `_id` and `pipeline`) (per the beats source, `libbeat/outputs/codec/json/event.go`). When `json` unpacks it in Elasticsearch, these values are stored as a regular field called `@metadata`, not as the document ID. So if `_id` is present it is moved to the document ID, and `@metadata` is removed. On a local Elasticsearch 9.5.5, a pipeline without `remove` left an `@metadata` object in the document, and with the pipeline above, sending a message with the same `_id` twice made the second one fail with 409 (measured).
- `@metadata.pipeline` is not executed; it is removed. If you were specifying an ingest pipeline directly in the integration's input settings, it does not apply on the Kafka path, so move that processing into a `@custom` pipeline ([02](../02-where-to-parse/#filling-gaps-with-a-custom-pipeline)).
- Without `dataset` and `namespace`, `reroute` uses the document's `data_stream.dataset` and `data_stream.namespace`. Once moved, the ingest pipeline of that data stream runs, so the integration's parsing and `@custom` pipelines behave the same as when sending directly to Elasticsearch ([Reroute processor](https://www.elastic.co/docs/reference/ingest-processor/reroute-processor)).
- `reroute` cannot change a data stream's type. Send only logs through this path; metrics are simpler to send directly with the Elasticsearch output.
- The integration needs permission to write to the target data stream. From 1.3.0, Kafka Log Consumer has permission to reroute to `logs-*-*` (integration changelog).
- Messages that are not JSON, or have no `data_stream` fields, stay in `logs-kafka_log.generic` with `error.message`. If the count in this data stream grows, look at the front-end setup.

This pipeline combines processor behavior from the official documentation. It is not part of the official reference architecture. Before applying it, send one real Kafka message to `POST _ingest/pipeline/kafka-agent-unwrap/_simulate` and check that the original data stream name and fields come out.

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
| Files smaller than 1024 bytes | Before 9.5, not read until the file reaches that size. From 9.5, read right away with growing fingerprint (GA, on by default) | If small files arrive late on Agents before 9.5, suspect this |
| copytruncate rotation | From 9.5, detected without extra settings when fingerprint defaults are used | Before 9.5, requires `rotation.external.strategy.copytruncate` |
| Changing fingerprint settings (offset, length) | Every file matching the paths is read again from the beginning | Do not change them in production |
| Changing the filestream input `id` | File state is lost and files are read again from the beginning | Removing and re-adding the integration does the same. The stream `id` Fleet generates contains the integration policy ID (`filestream-filestream.filestream-<policy ID>`), so re-adding it changes the `id` (checked in the lab). Editing only the integration settings keeps the `id`, so files are not read again |
| Changing `file_identity` to another method | Only switching from `native` or `path` to `fingerprint` migrates the state. Other changes can create duplicates | Same page |
| Migrating from Custom Logs (`log` input) to filestream | If both inputs read the same file, duplicates. The `log` input is off by default from 9.0 | Hand over state with `take_over`, or limit the range with `ignore_older` ([Migrate to filestream](https://www.elastic.co/docs/reference/beats/filebeat/migrate-to-filestream)) |

RFC 3164 syslog files that are read again have no year, so the current year is attached again ([02](../02-where-to-parse/#common-breaking-points)). Past events are stored as if they were recent, and detection rules can fire again.

## Logstash persistent queue

The PQ puts a disk queue between Logstash's inputs and filters. Even after an abnormal shutdown, events in the queue are processed on restart ([Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)).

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

- The PQ exists only on that node. When the node stops, the events in it are not processed until the node comes back. No other node can take them over. So the PQ is not redundancy. It keeps that node from losing data when it stops briefly and comes back.
- For at-least-once, use `queue.checkpoint.writes: 1`. This is the value the official documentation recommends, and it increases disk writes ([Deploying and scaling Logstash](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)).
- Make the disk redundant. RAID on premises, replicated volumes in the cloud (same page).
- The PQ lowers throughput and uses more CPU. How much depends on the environment, so measure it yourself. An official Elastic blog post describes making up for PQ performance with parallel pipelines.
- Splitting pipelines per output keeps other outputs flowing when one is blocked. The PQ example in the official documentation uses this setup ([Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)).

PQ sizing is covered in [07](../07-collector-sizing/#persistent-queue-disk).

## Rolling upgrade procedure

These are the steps I use.

### Logstash nodes

1. Pick the node to upgrade. If there is a load balancer in front, put the node in drain state. If the setup only uses Agent's sender-side load balancing, skip this step.
2. Check in that node's pipeline metrics that input has stopped (events `in` in `GET _node/stats/pipelines`).
3. If you use the PQ, either set `queue.drain: true` and shut down cleanly, or shut down with the PQ intact and let the new version continue processing it. If you may need to downgrade, drain before shutting down. Once PQ compression is on, you cannot downgrade without draining ([Persistent queues](https://www.elastic.co/docs/reference/logstash/persistent-queues)).
4. Upgrade and start it, then check that input and output events are rising again.
5. Put it back in the load balancer and move on to the next node.

### Agent

- When a Fleet upgrade targets 10 or more Agents, a rollout period is added automatically and the upgrade proceeds in batches. The period is the larger of 10 minutes or `number of Agents x 0.03` seconds. You can also set a maintenance window yourself ([Upgrade Elastic Agents](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent)).
- Agent restarts during the upgrade. File inputs continue where they left off, but TCP and UDP reception on that Agent stops in the meantime. Run two or more dedicated receiving Agents and upgrade them one at a time.
- From 9.3, [manual rollback](https://www.elastic.co/docs/reference/fleet/upgrade-elastic-agent) of a Fleet-managed Agent requires an eligible subscription and the previous installation artifacts on disk. Verify both on the affected host.

### Fleet Server

The recommendation is to run several Fleet Servers behind a load balancer. Increase the load balancer timeout to match Agents' long-polling connections, and use `GET /api/status` for health checks ([Deploy on-premises and self-managed Fleet Server](https://www.elastic.co/docs/reference/fleet/add-fleet-server-on-prem)).
If Fleet Server stops, Agents keep sending data. Only management tasks such as policy changes and upgrades stop.

## Operations

- Gaps in the collection layer usually show up first as falling counts. Watch the last received time per source and throughput per stage with the dashboard in [06](../06-flow-dashboard/).
- Turn on Agent's built-in alert rules "High pipeline queue" (queue usage over 90%) and "Dropped events" (drop rate of 5% or more). They are GA from 9.2 and available depending on subscription level ([Elastic Agent built-in alerts](https://www.elastic.co/docs/reference/fleet/alert-templates)).
- If PQ usage (`queue_backpressure`, queue size) keeps growing, the output side, usually Elasticsearch, is not accepting data fast enough.

## Gaps and duplicates during a stop

Does a graceful stop alone store the same log twice? I sent one message per sequence from 0 through 3,999 at a target of 500 events per second for eight seconds. Each trial used a fresh index. I counted **sequences in the messages** separately from **Elasticsearch document IDs**.

Four controls with both receivers up and ten graceful stops all produced **4,000 documents from 4,000 messages**. The stop requests came 2.00 to 2.16 seconds after the start. In all ten stops Filebeat reported 4,130 output events and 130 failures. Each sequence appeared once in storage. We rechecked the sender and storage ledgers for eight stops. Only the summaries recorded at the time remain for the other two.

When can one sequence leave two documents? In a separate test, both receivers stayed up. I delayed only the acknowledgment of the first 130 events by five seconds. Filebeat waited three seconds. The first connection went to A and the next to B. Each condition ran twice, reversing order the second time.

| Condition | Processed by A / B | Documents / distinct sequences | Sequences stored twice |
| --- | ---: | ---: | ---: |
| Normal reply, automatic IDs | 4,000 / 0 | 4,000 / 4,000 | 0 |
| Delayed reply, automatic IDs | 130 / 4,000 | 4,130 / 4,000 | 130 |
| Delayed reply, stable IDs | 130 / 4,000 | 4,000 / 4,000 | 0 |

In both delayed-acknowledgment runs, sequences 0–129 processed by A also reached B. With automatic IDs, each pair had identical Filebeat timestamps and payloads but different paths and document IDs. **The delayed acknowledgment triggered a retry, and each write got a new document ID.** Reusing a stable ID with the `index` action in the same regular index left one document per event. Both receivers still processed the retries.

Gaps and repeats can coexist. Suppose you send 1, 2 and 3 once each, then find 1, 1 and 1 in storage. The totals match. Two sequences are missing (2 and 3), one sequence repeats (1), and it has two extra copies. Set aside any sequences outside the sender manifest for that run.

The stable key here was the entire 256-byte synthetic message, including its sequence. In production, include source and run boundaries so legitimate repetitions stay distinct. A data stream uses `create`, which can return a conflict for the same ID in the same target. After rollover the same ID can exist in different backing indices. [Delivery records and checks](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/delivery) · [Filebeat deduplication](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-deduplication) · [Index API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index)

The older 8,000 EPS trials were separate. Of 64,000 sequences, 48,298 / 53,475 arrived with both targets up and 38,520 / 50,063 during a stop. The 40,120 / 51,663 stored documents in the stop trials included 1,600 sequences seen twice in each run. These results cannot establish behavior during a crash or persistent queue durability.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Reconcile the sender manifest with stored sequences before stopping the next collector.**

Ten graceful stops produced no repeated sequences. Delaying the first acknowledgment left two documents for each of 130 events with automatic IDs and one each with a stable key. After the queue drains, count sent sequence numbers missing from storage separately from those stored more than once. Pause the rollout and locate a replay source for gaps. For repeats alone, compare acknowledgment timing and document keys.

</aside>

| Situation | Recommended setup |
| --- | --- |
| File logs, Agent → Elasticsearch | No extra redundancy needed. Keep logs longer than the collector's longest downtime |
| Agent → Logstash | Two or more Logstash nodes + several hosts in the Agent output. Accept duplicates and remove them with 05 |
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
