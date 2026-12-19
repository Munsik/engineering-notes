---
title: "Tracing UDP syslog drops and tuning receive buffers"
description: "UDP gives the sender no delivery confirmation. Compare sender counts, kernel drops and Elastic Agent input metrics over the same interval to locate loss."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 04. UDP syslog
  order: 4
---

Many firewalls, switches and security appliances still send only to UDP 514. Yet the audit requirement is "no loss".
UDP never confirms receipt. So when the receiving side slows down or stops briefly, the sending device keeps sending without knowing, and the logs from that window are gone.
When counts drop only at peak times and nobody knows why, this is usually the cause. This article first looks at where loss happens and how to measure it, then covers architectures that reduce it.

:::note[Scope]
- Elastic Agent 9.x (Custom UDP Logs and integrations that receive syslog) on Linux receiving servers. The official documentation was rechecked in November 2026.
- Configuration examples are in [`labs/ingest/syslog-udp/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/syslog-udp). Measured numbers such as drop rates by send rate are not included because they vary a lot with hardware and network. Instead, the procedure for measuring them yourself is described.
- Follow-up on Elasticsearch 9.6.0 + Filebeat / Logstash 9.5.5 (local) covered UDP loss across paths and rates.
:::

[Key takeaway](#key-takeaway)

## Accept this first

As long as there is a UDP segment, zero loss cannot be guaranteed. There are three things you can do.

1. Make the UDP segment short. Receive as close to the device as possible and forward over TCP from there.
2. Instrument the remaining UDP segment so you know right away when drops happen.
3. Shorten the time receivers are down.

## Four places UDP loss happens

```mermaid
flowchart LR
    D["Sending device<br/>(send buffer)"] -- "① network" --> K["Receiving server kernel<br/>② socket receive buffer"]
    K --> A["Agent UDP input<br/>③ read speed"]
    A --> Q["Agent memory queue<br/>④ output delay"]
    Q --> ES["Elasticsearch"]
```

| Where | What overflows | How to see it |
| --- | --- | --- |
| ① Network | Buffers on devices along the path, link bandwidth | Network device statistics. Not visible from the receiving server |
| ② Kernel socket receive buffer | The buffer fills before the application reads it | `Udp: RcvbufErrors` in `/proc/net/snmp`, receive buffer errors in `netstat -su` |
| ③ UDP input read | The input drains the buffer more slowly than data arrives | Agent UDP input metrics `receive_queue_length`, `system_packet_drops` |
| ④ Output delay | Elasticsearch or Logstash is slow, so the memory queue fills. The input cannot drain the buffer and ② overflows | Agent pipeline queue usage, output errors |

④ is the easiest to miss. UDP has no way to tell the sender to slow down, so when the back end slows, the pressure eventually shows up as drops in the kernel receive buffer. If UDP drops rose after you added heavy processing to an ingest pipeline, this is the case.

## Instrumentation

### Kernel counters

```bash
# Cumulative values. Read twice a few minutes apart and compare
grep -A1 '^Udp:' /proc/net/snmp
netstat -su | grep -i -E 'receive buffer errors|packet receive errors'
```

If `RcvbufErrors` is rising, packets are being dropped at ②.

### Agent UDP input metrics

The UDP input produces these metrics ([Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)).

| Metric | Meaning |
| --- | --- |
| `udp_read_buffer_length_gauge` | UDP socket buffer size (bytes) |
| `receive_queue_length` | Sum of system receive queue sizes (IPv4, IPv6). Linux only |
| `system_packet_drops` | Sum of system packet drops (IPv4, IPv6). Linux only |

Fleet-managed Agents send these input metrics to the `metrics-elastic_agent.filebeat_input-*` data stream, with field names prefixed by `filebeat_input.`. This data stream is a time series data stream (TSDS), and `filebeat_input.system_packet_drops` is mapped as a `counter` (checked against the `filebeat_input_metrics` definition in the `elastic_agent` package in elastic/integrations and against field caps on lab 9.5.5). The other two metrics are mapped as gauges by naming convention (`*_length`, `*_gauge`).

ES|QL `MAX` and `MIN` cannot be used on counter fields (`verification_exception` in the lab). Count increases with the `TS` command and `INCREASE`. Both are GA from Stack 9.4 ([TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts), [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase)).

```sql
TS metrics-elastic_agent.filebeat_input-*
| WHERE @timestamp >= NOW() - 6 hours AND filebeat_input.input == "udp"
| STATS drops = SUM(INCREASE(filebeat_input.system_packet_drops)) BY t = TBUCKET(5 minutes), agent.name
| SORT t
```

These metrics also appear in the `[Elastic Agent] UDP Input Metrics` dashboard installed by the Elastic Agent package. To compare several stages on one screen, add this query as a panel to the flow dashboard in [06](../06-flow-dashboard/).

![UDP input metrics in Discover. During the high-rate period, received for lab-recv-02 climbs to nearly 400,000 per minute, but drops stay at 0 throughout.](../../../../assets/ingest/ingest-udp-input-metrics.jpg)

The screen shows the high-rate period from "What the lab showed" below. This metric being 0 did not mean there was no loss.

### Inputs that share a component affect each other

The `component.id` in Agent metrics is built from the input type and output name (such as `udp-default` or `tcp-default`). If one policy receives the same input type through several integrations and sends to the same output, they are grouped as one component in the metrics, and queue metrics are reported per component (observed in the lab in [06](../06-flow-dashboard/)). I take this to mean those inputs share the output-side queue.

In that case, if one device's logs take a long time to process, collection from other devices in the same component can fall behind too. In one field diagnosis, a single firewall sending malformed messages caused large processing delays, and collection from other devices on the same component fell behind as well. Once that firewall was moved to a separate Agent, the rest returned to normal.

Receive high-volume or unreliably formatted syslog sources on Agents in a separate policy. An Agent belongs to only one policy, so separation means separate Agents ([08](../08-fleet-at-scale/#policy-design)).

## Tuning receive buffers

The Custom UDP Logs integration lets you change `read_buffer_size` and `max_message_size` (10KiB by default) in its advanced settings (per the manifest of the `udp` package in elastic/integrations).
Even if the application asks for a large buffer, it cannot exceed the kernel limit, so raise the OS settings too.

```bash
# /etc/sysctl.d/90-udp-syslog.conf
net.core.rmem_max = 33554432
net.core.rmem_default = 33554432
net.core.netdev_max_backlog = 50000
```

```yaml
# Custom UDP Logs advanced settings
read_buffer_size: 32MiB
max_message_size: 64KiB
```

A larger buffer only buys more time to absorb short peaks. It does not fix an average receive rate that is higher than the processing rate. That needs more receivers or lighter processing downstream. The values are examples. Calculate how many seconds you need to absorb from the peak messages per second and message size.

## Architecture patterns

| Pattern | What it does | Remaining risk |
| --- | --- | --- |
| A. Switch to TCP at a syslog relay | rsyslog close to the devices receives UDP, holds it in a disk-assisted queue and forwards it over TCP to Agent or Logstash | Restarts and outages of the relay itself |
| B. UDP load balancing | Several receivers behind a VIP. If one stops, the rest keep receiving | Loss during VIP failover, load balancer performance |
| C. Dual sending | The device sends the same logs to two receivers | Requires deduplication at storage, extra load on the device |

### A. rsyslog relay

The reliable forwarding setup in the official rsyslog tutorial gives the action a LinkedList queue with `queue.filename` (disk assistance), `queue.saveOnShutdown` and `action.resumeRetryCount="-1"`, and sends over TCP ([rsyslog: Reliable forwarding](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html)).

```text
# /etc/rsyslog.d/10-relay.conf
global(workDirectory="/var/spool/rsyslog")
module(load="imudp")
input(type="imudp" port="514" rcvbufSize="32m")

action(type="omfwd" target="10.0.0.100" port="6514" protocol="tcp"
       action.resumeRetryCount="-1"
       queue.type="LinkedList"
       queue.filename="fwd_elastic"
       queue.maxDiskSpace="20g"
       queue.saveOnShutdown="on")
```

- When the back end (Agent, Logstash) stops, the relay holds data in memory and on disk and sends it later. It decouples a frequently upgraded collection layer from the devices.
- The same tutorial explains that a disk-assisted queue does not give the same guarantees as a pure disk queue after a forced process kill, OOM, system failure or power loss, and that `queue.saveOnShutdown` applies only to a clean shutdown.
- The same tutorial notes that plain TCP syslog is not fully reliable transport either, and recommends RELP when full reliability is required. If the receiver does not support RELP, TCP is the practical choice.
- Keep the relay configuration simple and change it rarely. Do parsing and transformation in the next layer.
- Point `target` at the L4 load balancing VIP from article 03 so the back end is redundant too.

### B. UDP load balancing

Put several receiving Agents behind a VIP. The nginx stream module supports UDP load balancing ([nginx: TCP and UDP load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/)).

```text
stream {
    upstream syslog_udp {
        server 10.0.0.21:514;
        server 10.0.0.22:514;
    }
    server {
        listen 514 udp;
        proxy_pass syslog_udp;
        proxy_responses 0;
    }
}
```

- Open source nginx only has passive UDP health checks. A failure is counted when the upstream returns an error or a response times out, and after `max_fails` (default 1) failures within `fail_timeout` (default 10 seconds), the server is removed for that period. Active health checks are an NGINX Plus feature ([UDP health checks](https://docs.nginx.com/nginx/admin-guide/load-balancer/udp-health-check/)).
- syslog sends no responses, so set `proxy_responses 0` as in the example. Then nginx has no response to wait for, and almost nothing to judge a failure by when a receiving Agent stops. Assume open source nginx alone cannot remove a dead receiver, and supplement it with a keepalived health check script that looks at the receiver process or Agent status and changes the upstream.
- LVS (keepalived) or the load balancing feature of network devices is another option. Because it runs in the kernel, it is easier to choose a setup that preserves the sender IP (DR mode).
- The open source edition of HAProxy does not do general-purpose UDP load balancing. It does have syslog-specific features. From 2.3, a `log-forward` section can receive UDP syslog with `dgram-bind` and forward it ([Syslog forwarding](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/syslog-forwarding/)), and from 2.9, a `mode log` backend can spread messages across several receivers. Health checks cannot be used on UDP syslog servers, though ([Load balance syslog messages](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/load-balancing/syslog/)). General-purpose UDP load balancing is handled by the UDP module in HAProxy Enterprise (2.8r1 and later) or ALOHA ([UDP load balancing](https://www.haproxy.com/documentation/haproxy-enterprise/enterprise-modules/udp/)).
- Going through a load balancer can change the sender IP the receiver sees. If you identify devices by `host.ip` or `log.source.address`, check a method that preserves the original address (DSR, transparent proxy).

### C. Dual sending

If a device supports two syslog targets, send the same logs to two receivers. If one stops, the other still receives. The downside is that every log normally arrives twice, so duplicates must be removed before storage. Building a fingerprint from the message content, device and time and using it as `_id` is covered in [05](../05-count-reconciliation/#finding-and-preventing-duplicates). This does not work for devices that legitimately log the same content several times within the same second.

## Measuring it yourself

1. Send syslog with sequence numbers from a sender at a fixed rate. You can use the script in [`labs/ingest/_sender/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender).
2. Record `RcvbufErrors` and the Agent's `system_packet_drops` before and after sending.
3. Aggregate the sequence numbers in Elasticsearch to find the missing ranges ([05](../05-count-reconciliation/#finding-loss-with-sequence-numbers)).
4. Raise the rate step by step to find where drops start, then change buffers and receiver count and measure again.
5. At the same rate, restart a receiving Agent to see the difference between direct reception and going through a relay.

You can first check that the sender and `check-drops.sh` work as intended on a single Linux machine. With the receive buffer cut to 4KB and a receiver that reads slowly on purpose, the sender sent 3,000 messages per second for 3 seconds (measured in a Linux container, using a loopback address).

| Item | Value |
| --- | --- |
| Messages the sender recorded as sent (`sent`) | 9,000 |
| Send errors (`send_errors`) | 0 |
| Messages the receiver read | 34 |
| Increase in `RcvbufErrors` over the same period | 8,966 |

The sending side had no errors at all, and the 8,966 dropped messages appeared only in `RcvbufErrors` on the receiving host. That is exactly the number sent minus the number read. It shows plainly that with UDP, the sender's records alone cannot tell you about loss.

## What the lab showed

These results come from two receiving Agents (9.5.4, Docker), two Logstash nodes and a sender container on the same Docker network on Rancher Desktop on a Mac (measured). The sent count is from the sender's records, and the received count is from sequence numbers counted in Elasticsearch.

| Test | Sent | Stored | Lost | Increase in Agent `system_packet_drops` |
| --- | --- | --- | --- | --- |
| 2,000 per second for 25 minutes (`cap-11`) | 3,000,000 | 2,608,967 | 391,033 (13.0%) | 0 |
| Maximum rate (about 27,000 per second) for 2 minutes (`cap-12`) | 3,280,000 | 843,545 | 2,436,455 (74.3%) | 0 |

- The sender's `send_errors` was 0 in both tests. There were no duplicates.
- The first 2 minutes of `cap-11` were with Agent sending directly to Elasticsearch, and loss per minute was 0.4% to 1.4%. After switching to the Logstash output, it moved between 9% and 21% per minute. Logstash worker utilization was 15% to 35% at that point, with room to spare.
- During `cap-12`, worker utilization on both Logstash nodes reached 99%, and `queue_backpressure` rose to around 0.9. The processing layer could not keep up.
- Throughout both tests, the Agent UDP input's `system_packet_drops` and `receive_queue_length` stayed at 0.

What I take from this:

- Agent's drop metric counts only what the kernel dropped on that socket. In this lab, loss happened outside it (probably on the virtual network between containers) and did not show up in the metric. I could not confirm exactly where. In production, too, loss at NICs, switches or load balancers does not appear in this metric.
- So do not conclude "no loss" from the drop metric alone. For acceptance tests, send sequence numbers and count at the end. In production, also watch kernel counters on the receiving host, such as `RcvbufErrors` and NIC drops.
- The loss rate changed a lot when the output path changed. Measure UDP receiving performance over the whole path including the output, not the receiver alone. When the processing layer changes, run the procedure above again.

## How many IDs went missing on each path?

We paced 256-byte UDP datagrams in groups of ten over a local bridge for eight seconds. Standalone Filebeat 9.5.5 used a 256 KiB read buffer and a 3,200-event memory queue with Logstash 9.5.5 and Elasticsearch 9.6.0. Missing fraction equals sends minus distinct indexed IDs, divided by sends. All six 500 EPS runs lost 0%. Sends divided by elapsed sender seconds rounded to 501 and 8,001 EPS respectively.

| 8,000 EPS × 8 s | 1 | 2 |
| --- | ---: | ---: |
| Filebeat → ES | 0% | 0% |
| Filebeat → LS × 2 → ES | 24.53% | 16.45% |
| LS × 2 → 1 | 39.81% | 21.78% |

At 8,000 EPS the stop case varied by 18.03 percentage points. Sender errors and sampled `system_packet_drops` stayed at zero. Those counters cannot locate the loss. When gaps grow, reconcile sender IDs with receiver counts before varying buffer size, input distribution or transport one at a time. These short shared-VM runs cannot establish product capacity.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [UDP × 12](https://github.com/Munsik/engineering-notes/tree/main/labs/replay/results)

## The larger buffer lost more packets on the second run

We repeated the bridge test at 8,000 EPS for 8 seconds, sending 64,000 datagrams per arm. We read Linux UDP counters and port 5514 socket drops in the Filebeat container before and after each arm. The number is the requested receive buffer in KiB. We compared direct Elasticsearch output, a pair of Logstash targets and stopping one target about 2 seconds into the run. The second run reversed the order.

Cells show **missing / increase in RcvbufErrors / extra copies**. Missing equals 64,000 minus distinct stored IDs. Extra copies equal stored documents minus distinct IDs.

| Path and buffer | Run 1 | Run 2 |
| --- | --- | --- |
| Direct 256 | 0 / 0 / 0 | 0 / 0 / 0 |
| Pair 64 | 30,483 / 30,483 / 0 | 3,355 / 3,355 / 0 |
| Pair 256 | 1,144 / 1,144 / 0 | 8,734 / 8,734 / 0 |
| Stop 256 | 294 / 294 / 0 | 12,294 / 12,294 / 1,600 |

Socket drops and kernel receive buffer errors each matched the missing count in all 8 arms. The sampled [Filebeat input metric](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) `system_packet_drops` stayed at zero, and every event read was acknowledged. Stopping one target produced extra copies only on the second run.

The spread at 64 KiB was 27,128 missing IDs. Raising the buffer to 256 KiB cut loss on the first run but increased it on the second. We located the drops at the receiving socket. We could not separate downstream delays from shared VM effects. Observe queue pressure and the socket together under a longer sustained load before choosing a buffer.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [UDP × 8](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled/results)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Align sender records to the same window when UDP volume falls.**

Receiver counts cannot reveal packets lost before arrival. Compare send volume, kernel drops and Agent input. Leave end-to-end loss unquantified when sender records are missing.

</aside>

| Situation | Recommendation |
| --- | --- |
| The device supports TCP | Switch to TCP and use the L4 load balancing from article 03 |
| UDP only, and the collection layer changes often | rsyslog relay close to the devices (disk-assisted queue) → TCP → collection layer |
| UDP only, and no relay is possible | UDP load balancing + two or more receiving Agents + buffer tuning |
| Strict audit requirements | Relay + dual sending + deduplication, alerts on drop metrics |
| Counts drop only at peak times | First use kernel counters and Agent metrics to find out whether it is ②, ③ or ④ |
| One device slows down collection from other devices | Move that device to an Agent in a separate policy |

## References

- [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)
- [Filebeat syslog processor](https://www.elastic.co/docs/reference/beats/filebeat/syslog)
- [Deploying and scaling Logstash: TCP, UDP, and HTTP protocols, Centralized syslog servers](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [rsyslog: Reliable forwarding of syslog messages](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html)
- [nginx: TCP and UDP load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/)
