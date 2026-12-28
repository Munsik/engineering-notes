---
title: "Tracing UDP syslog drops and tuning receive buffers"
description: "UDP gives the sender no delivery confirmation. Compare sender counts, kernel drops and Elastic Agent input metrics over the same interval to locate loss."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 04. UDP syslog
  order: 4
tags: [ingest, performance]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

A device sends logs over UDP port 514. At peak times, fewer events reach storage even though the receiver reports zero drops. Should you increase the receive buffer or first find out where events went missing?

:::note[Corrections · December 19 and 21, 2026]
The December 19 revision removed loss rates and the proposed explanation for the drops because the original send and receive records were unavailable. The revised comparison uses recorded sequence numbers.

The December 21, 2026 revision used the original counts to correct the difference between the two stop trials from 18.03 to 18.04 percentage points. The correction does not change what we can conclude about the location of the loss.
:::

:::note[Scope]
- The receiver runs Linux. As of December 25, 2026, [Custom UDP Logs 2.5.1](https://www.elastic.co/docs/reference/integrations/udp) is available with a Basic subscription and requires Kibana 9.4.0 or later. The tests below did not measure this package’s performance.
- The [receiver examples](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/syslog-udp) include relay and load balancing options. The local socket and Filebeat tests did not validate those options.
- Two local runs compared paths and send rates on Elasticsearch 9.6.0, Filebeat 9.5.5 and Logstash 9.5.5.
:::

[Key takeaway](#key-takeaway)

## What can still go wrong over UDP?

[A successful UDP send does not confirm delivery](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash). Even if you place a receiver near the device and forward over TCP from there, logs can still go missing if that first receiver stops or its buffer fills. Keep records at the sender and the first receiver.

Separate transport from parsing. Elastic deprecated the [Filebeat syslog input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-syslog) in 8.14.0. You can parse messages from the UDP input with the [syslog processor](https://www.elastic.co/docs/reference/beats/filebeat/syslog).

<span id="four-places-udp-loss-happens"></span>

## Four checks along the UDP receive path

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
| ② Kernel socket receive buffer | The buffer fills before the application reads it | [`/proc/net/snmp`](https://codebrowser.dev/linux/linux/net/ipv4/proc.c.html#165) (IPv4), [`/proc/net/snmp6`](https://codebrowser.dev/linux/linux/net/ipv6/proc.c.html#106) (IPv6) |
| ③ UDP input read | The input drains the buffer more slowly than data arrives | Agent UDP input metrics `receive_queue_length`, `system_packet_drops` |
| ④ Output delay | A slow output can fill the [memory queue](https://www.elastic.co/docs/reference/beats/filebeat/configuring-internal-queue), leaving new events waiting. If socket reads also fall behind, ② can overflow. | Agent queue utilization and output errors |

If drops increase after a processing change, check ④. [Filebeat has read and published UDP messages separately since 9.2.0](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp). At a fixed send rate, check whether the output queue fills before the socket starts dropping packets. Timing alone cannot establish the cause. Repeat the comparison with only the added processing removed.

## Instrumentation

### Kernel counters

```bash
# Cumulative values. Read twice a few minutes apart and compare
grep '^Udp:' /proc/net/snmp
grep '^Udp6RcvbufErrors' /proc/net/snmp6
```

Run these commands in the receiver’s network namespace. The first command shows `RcvbufErrors` for IPv4. It can stay flat while the receiver drops IPv6 packets. For IPv6, check the change in `Udp6RcvbufErrors` over the same interval. Each counter covers all UDP sockets for its IP version. Check the [socket counters for the listening port](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/controlled/kernel.py) before attributing drops to a particular receiver.

### Agent UDP input metrics

The [HTTP monitoring endpoint](https://www.elastic.co/docs/reference/beats/filebeat/http-endpoint) in standalone Filebeat is in technical preview and disabled by default. If it’s enabled, check the `device` field under `/inputs` on the receiver for the [UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) address and port.

| Metric | Meaning |
| --- | --- |
| `udp_read_buffer_length_gauge` | UDP socket buffer size (bytes) |
| `receive_queue_length` | Sum of system receive queue sizes (IPv4, IPv6). Linux only |
| `system_packet_drops` | Sum of system packet drops (IPv4, IPv6). Linux only |

`system_packet_drops` is a gauge that reports an aggregate at collection time. A zero sample cannot rule out drops on the listening socket. Compare it with the [change in that socket’s drop count](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/controlled/kernel.py) over the same interval.

If you enabled [Agent monitoring](https://www.elastic.co/docs/reference/integrations/elastic_agent) in Fleet, first locate the data stream that holds the input metrics. If its name matches this example, run `GET metrics-elastic_agent.filebeat_input-*/_mapping` to inspect the [stored field mapping](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping).

This example targets Elastic Stack 9.4 or later, where `TS` and `INCREASE` are generally available. Use this query only when the [time series data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/time-series-data-stream-tsds) maps `filebeat_input.system_packet_drops` with `time_series_metric` set to `counter`. [TS](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) skips non-time-series indices even when the wildcard matches them. [INCREASE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/time-series-aggregation-functions/increase) calculates the increase for each series. Skip the query if the field is missing or mapped as a `gauge`. Even if the mapping says `counter`, verify that the collected values are cumulative. Treat an empty result as unknown, never as zero drops.

```sql
TS metrics-elastic_agent.filebeat_input-*
| WHERE @timestamp >= NOW() - 6 hours AND filebeat_input.input == "udp"
| STATS drops = SUM(INCREASE(filebeat_input.system_packet_drops)) BY t = TBUCKET(5 minutes), agent.name
| SORT t
```

Can you report the increase as the number of lost packets? [On self-managed Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/ec7ed0cbb70c20b4269c04e19328614ac64eb23f/labs/editorial-103/counters-and-partitions), we queried a single receiver from 00:00 up to but excluding 00:05. With cumulative readings of 3, 5 and 9 at minutes 1, 2 and 3, the last reading minus the first was 6. The query returned 8. Moving the same readings to 00:00:00, 00:02:00 and 00:04:59.999 gave about 6.00002. Both runs of each test agreed.

Mapping the field as a `gauge` instead of a `counter` caused all four queries to fail with HTTP 400. These tests used synthetic time series indices. To check actual drops, record the query boundaries and raw sample times and compare the readings with the socket counters.

When adding a panel to the [flow dashboard](../06-flow-dashboard/), match the receiver and time window to the sender’s records.

![Discover shows UDP receipts and drops by minute. Receipts rise sharply around 23:26 on November 26.](../../../../assets/ingest/ingest-udp-input-metrics.jpg)

This November 26, 2026 capture comes from a separate observation. Without the original sender IDs for that period, we cannot calculate a loss rate from the chart.

<span id="inputs-that-share-a-component-affect-each-other"></span>

### Testing whether one input slows another

When several inputs appear under one `component.id`, the aggregate can hide delays on individual devices. A shared label in the [flow metrics](../06-flow-dashboard/) does not establish that the inputs use the same queue.

To test whether parsing one device’s events delays the others, replay the same inputs through shared and separate components. Hold the send rate per device constant and compare receive lag and missing sequence IDs. If separation makes no difference, check the shared output path.

Consider a separate Agent and policy if only the isolated setup reduces delays and gaps. [Each Agent can enroll in one policy](https://www.elastic.co/docs/reference/fleet/agent-policy). See [policy design](../08-fleet-at-scale/#policy-design).

## Tuning receive buffers

Set the requested socket buffer with `read_buffer_size` in [Custom UDP Logs](https://www.elastic.co/docs/reference/integrations/udp) or `read_buffer` in [standalone Filebeat](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp).

If every sequence ID arrives but the ends of log messages are missing, check the size of each message. The [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) defaults to 10 KiB for `max_message_size`. [Custom UDP Logs 2.5.1](https://www.elastic.co/docs/reference/integrations/udp) also defaults to 10 KiB for **Max Message Size** and truncates messages above that limit. Check the value in the active policy. Keep the socket buffer fixed and send two test messages, one just below the limit and one just above it. Put the sequence ID first and a marker at the end. Compare the raw messages before parsing. If even the shorter message loses its marker, the size limit alone cannot explain the loss.

In [two Linux loopback tests](https://github.com/Munsik/engineering-notes/tree/c230d7dda3e3ad494ca220bfab5011669dbc700b/labs/editorial-103/payload-and-expiry), we sent one datagram each of 10,239, 10,240, and 10,241 bytes. With a 10,240-byte limit per `recvmsg` call, we received all three IDs but lost the last byte of the longest message. When we raised the read limit to 10,241 bytes and resent the same messages, all three matched the originals. We used sockets directly, without Elastic Agent or Filebeat.

In the [Linux network settings](https://docs.kernel.org/admin-guide/sysctl/net.html), `rmem_max` caps ordinary socket buffer requests and `rmem_default` sets the default. The packet backlog has a separate limit, `netdev_max_backlog`. The values below are examples. Change one at a time to isolate its effect.

```bash
# /etc/sysctl.d/90-udp-syslog.conf
net.core.rmem_max = 33554432
net.core.rmem_default = 33554432
net.core.netdev_max_backlog = 50000
```

```yaml
# Example package variables for Custom UDP Logs 2.5.1
read_buffer_size: 32MiB
max_message_size: 64KiB
```

The example requests a 32 MiB socket buffer and sets a 64 KiB read limit per message. Verify whether the System integration’s syslog input exposes the same variables before using them there. Record the generated input settings and the socket’s reported buffer size separately.

[Linux doubles SO_RCVBUF](https://man7.org/linux/man-pages/man7/socket.7.html) to allow for bookkeeping. Only part of the reported size holds payload data. If the queue keeps growing after a buffer increase, compare the arrival rate with the drain rate.

## Architecture patterns

| Pattern | What it does | Remaining risk |
| --- | --- | --- |
| A. Switch to TCP at a syslog relay | rsyslog close to the devices receives UDP, holds it in a disk-assisted queue and forwards it over TCP to Agent or Logstash | Restarts and outages of the relay itself |
| B. UDP load balancing | Several receivers behind a VIP. Route traffic away from unavailable receivers | Loss during VIP failover, load balancer performance |
| C. Dual sending | The device sends the same logs to two receivers | Requires deduplication at storage, extra load on the device |

### A. rsyslog relay

A forwarding action in the [default ruleset](https://docs.rsyslog.com/doc/concepts/multi_ruleset.html) can also forward local logs that use the same rules. This example binds only the UDP 514 listener to `forward_udp514` with the [`imudp` ruleset parameter](https://docs.rsyslog.com/doc/reference/parameters/imudp-ruleset.html). The default rules no longer apply to that listener.

Create the [queue directory](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html) first and check that rsyslog can write to it. Give each forwarding action a unique `queue.filename`.

```text
# /etc/rsyslog.d/10-relay.conf
global(workDirectory="/var/spool/rsyslog")
module(load="imudp")

ruleset(name="forward_udp514") {
    action(type="omfwd" target="10.0.0.100" port="6514" protocol="tcp"
           action.resumeRetryCount="-1"
           queue.type="LinkedList"
           queue.filename="fwd_elastic"
           queue.maxDiskSpace="20g"
           queue.saveOnShutdown="on")
}

input(type="imudp" port="514" ruleset="forward_udp514")
```

Omitting [`rcvbufSize`](https://docs.rsyslog.com/doc/reference/parameters/imudp-rcvbufsize.html) leaves the receive buffer size up to the operating system. If you set it explicitly, compare the actual socket buffer size and drop count before and after the change.

- This example uses plain TCP. Port 6514 alone does not enable encryption. For a TLS listener, configure [TLS in omfwd](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html) and verify the certificate and connection. During an outage, the relay can retry while it has queue space.
- The [disk-assisted queue](https://docs.rsyslog.com/doc/concepts/queues.html) starts writing to disk when the queue reaches `queue.highWatermark`. On orderly shutdown, `queue.saveOnShutdown` saves the messages still in memory. A crash or power failure can still destroy messages held in memory.
- A TCP connection cannot tell you whether the peer processed a message. The [omfwd documentation](https://docs.rsyslog.com/doc/configuration/modules/omfwd.html) recommends [RELP](https://docs.rsyslog.com/doc/configuration/modules/omrelp.html) when you need acknowledgments. Check that both ends support it. Verify final storage separately.
- Parse and transform downstream so that changing a rule rarely requires restarting the relay.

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

- [Passive health checks](https://docs.nginx.com/nginx/admin-guide/load-balancer/udp-health-check/) rely on errors observed while forwarding traffic. Active checks require NGINX Plus.
- [`proxy_responses 0`](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html) tells nginx to expect no reply. A healthy UDP syslog receiver and a stopped one can both be silent. Stop one receiver in a test. Verify that the other receives new IDs and that the load balancer stops sending traffic to the unavailable receiver.

- HAProxy supports [UDP syslog forwarding from 2.3](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/syslog-forwarding/) and [syslog load balancing from 2.9](https://www.haproxy.com/documentation/haproxy-configuration-tutorials/protocol-support/syslog/). Use a separate TCP or agent check because a health check cannot test the UDP syslog service directly. The [general UDP module](https://www.haproxy.com/documentation/haproxy-enterprise/enterprise-modules/udp-load-balancing/installation/) requires HAProxy Enterprise 2.8r1 or later.
- If you use the source IP to identify devices, compare the sender’s IP with the address the receiver recorded for the same sequence ID. If they differ, check the privileges and routing required by nginx’s [`proxy_bind` with `transparent`](https://nginx.org/en/docs/stream/ngx_stream_proxy_module.html).

### C. Dual sending

If a device supports two syslog targets, send the same logs to two receivers. If one stops, the other can still receive messages. When both receive the same event, you risk counting it twice. Building a fingerprint from the message content, device and time and using it as `_id` is covered in [05](../05-count-reconciliation/#finding-and-preventing-duplicates). This does not work for devices that legitimately log the same content several times within the same second.

## Measuring it yourself

1. Send syslog with sequence numbers from a sender at a fixed rate. You can use the script in [`labs/ingest/_sender/`](https://github.com/Munsik/engineering-notes/tree/main/labs/ingest/_sender).
2. Before and after sending, record `RcvbufErrors` for IPv4 or `Udp6RcvbufErrors` for IPv6 along with the Agent's `system_packet_drops`. Mark unavailable readings as unknown.
3. Aggregate the sequence numbers in Elasticsearch to find the missing ranges ([05](../05-count-reconciliation/#finding-loss-with-sequence-numbers)).
4. Raise the rate step by step to find where drops start, then vary the buffer size and the number of receivers one at a time. Repeat each test at least twice with the same input.
5. At the same rate, restart a receiving Agent to see the difference between direct reception and going through a relay.

In a [Linux loopback test](https://github.com/Munsik/engineering-notes/tree/444a7dc04a41dfe78dd3145d1c6007d0b15bfefa/labs/editorial-103/udp), the receiver waited until the sender had sent all 64 four-byte sequence numbers on the same host. We used a fresh socket each time and varied only the requested receive buffer. Both runs gave the same counts.

| Requested buffer | Socket readback | Successful sends | IDs received | Missing | Increase in RcvbufErrors |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4 KiB | 8 KiB | 64 | 9 | 55 | 55 |
| 128 KiB | 256 KiB | 64 | 64 | 0 | 0 |

## What the lab showed

With the small buffer all sends succeeded, yet 55 IDs were missing and the kernel receive buffer error count rose by 55. Other UDP traffic in the same network namespace can affect this counter. Check drops on the receiving socket as well when several inputs are active.

This was a short burst. To size a buffer, repeat with a continuously reading receiver and include the output path. In the following measurements, even runs with identical buffers had different loss rates.

<span id="how-many-ids-went-missing-on-each-path"></span>

## Four sends and four stored documents

The stored sequence numbers for one device and one run are 1, 2, 2 and 3. If the device successfully sent IDs 1 through 4, ID 4 is missing. The extra copy of ID 2 hides a 25% gap. If the device successfully sent only IDs 1 through 3, the very same records show 0% missing.

In the first case, the missing share dropped to 0% when ID 4 arrived late. The extra copy remained. Both runs agreed. Record when you reconciled the IDs so the next operator can interpret the result. We grouped synthetic documents by sequence number in Elasticsearch 9.6.0 and compared them with sender records in Python. The next test covers actual UDP traffic.

[Inputs and responses for both runs](https://github.com/Munsik/engineering-notes/tree/c35de1f71f6539e941513ad238ddea80c027bb9e/labs/editorial-103/receipt-and-silence)

If a device restarts its sequence at 1, record a sender run ID as well. In [two runs on Elasticsearch 9.6.0 with a trial license](https://github.com/Munsik/engineering-notes/tree/e0fa29f9a35e1881437fb5ded15e7da89109c349/labs/editorial-103/window-and-restart), we queried synthetic documents for a device that sent numbers 1 and 2 before a restart and again afterward. Each number appeared twice. Grouping by run ID as well showed that both copies of number 2 came from before the restart. Adding the late document for number 2 from the second run accounted for all four sends and left one extra copy. This comparison involved no UDP traffic.

## Missing IDs by delivery path

We sent 256-byte UDP datagrams in groups of ten over a local bridge for eight seconds. Standalone Filebeat 9.5.5 used a 256 KiB read buffer and a 3,200-event memory queue with Logstash 9.5.5 and Elasticsearch 9.6.0. The sender sent each ID once and reported no errors. Every stored ID appeared in the sender’s list, so we subtracted the number of distinct stored IDs from the number sent and divided by the number sent. All 4,000 IDs arrived in each of the six trials at 500 events per second (EPS). In the second stop trial, [4,130 stored documents](https://github.com/Munsik/engineering-notes/blob/7f1a678057224575c8d19ce1936b1246b50a519b/labs/replay/results/udp-2-stop-500.json) included 130 extra copies. Dividing sends by elapsed sender time and rounding gave 501 and 8,001 EPS at the two target rates.

| 8,000 EPS × 8 s | 1 | 2 |
| --- | ---: | ---: |
| Filebeat → ES | 0% | 0% |
| Filebeat → LS × 2 → ES | 24.53% | 16.45% |
| LS × 2 → 1 | 39.81% | 21.78% |

At a target of 8,000 EPS with one Logstash instance stopped, 25,480 of 64,000 IDs were missing on the first run and 13,937 on the second. Using the original counts, the difference was (25,480 − 13,937) ÷ 64,000 × 100 = 18.0359375 percentage points, or 18.04 rounded to two decimal places. Sender errors and sampled `system_packet_drops` stayed at zero. This trial did not record drops on the receiving socket. All the missing IDs in the first run could have been lost at the receiving socket. The records also allow for losses elsewhere on the path. The short runs on a shared VM cannot establish product capacity.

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

In all eight trials, socket drops and kernel receive buffer errors each matched the missing count. Every sample of the [Filebeat input metric](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp) `system_packet_drops` was zero. The output acknowledgment count matched Filebeat’s read count. In the second stop trial, 51,706 distinct IDs and 1,600 extra copies accounted for 53,306 documents.

The spread at 64 KiB was 27,128 missing IDs. Raising the buffer to 256 KiB cut loss on the first run but increased it on the second. We located the drops at the receiving socket. We could not separate downstream delays from shared VM effects. Observe queue pressure and the socket together under a longer sustained load before choosing a buffer.

In a [separate socket test](https://github.com/Munsik/engineering-notes/tree/7718abae8c1f2081a7f6dd7d3ae8150034641787/labs/editorial-103/udp-and-cutover), the sender sent 64 UDP datagrams of 512 bytes each before the receiver began reading. In both runs the receiver read 7 with an effective buffer of 8,192 bytes and all 64 with 425,984 bytes. The earlier loopback test sent four-byte messages. Keep those results separate. Neither burst establishes a production buffer size.

[Setup and verification](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled) · [UDP × 8](https://github.com/Munsik/engineering-notes/tree/main/labs/controlled/results) · [Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**You can’t calculate the end-to-end UDP loss rate from receiver counts alone. If sender records are missing, report the rate as unknown and leave the buffer unchanged. Once you have those records, roll out a change only if varying just the buffer at the same load consistently reduces the missing count.**

Have the ingest operator compare the IDs of successful sends with the distinct IDs in storage for the same interval. The loss rate is the fraction of those sent IDs missing from storage. Count extra copies separately.

In the second stop trial with socket monitoring, 12,294 of 64,000 sent IDs were missing. Every sample of the input drop metric was zero, yet the socket drop count rose by 12,294. If the missing count and the increase in socket drops differ, check each stage of the path first. Even if they match, a larger buffer may not help.

</aside>

| Situation | Recommendation |
| --- | --- |
| The device supports TCP | Switch to TCP and use the L4 load balancing from article 03 |
| UDP only, and the collection layer changes often | rsyslog relay close to the devices (disk-assisted queue) → TCP → collection layer |
| UDP only, and no relay is possible | UDP load balancing + two or more receiving Agents. Change buffers only if repeated before-and-after drop comparisons under the same load show a consistent improvement |
| Strict audit requirements | Reconcile sender records with stored IDs. Flag unknown intervals and check whether deduplication merges distinct events. |
| Counts drop only at peak times | Compare sender IDs, socket drops and input and output queues over the same interval. Vary one condition at a time and retest |
| One device slows down collection from other devices | Test whether moving it to another Agent reduces delays before splitting the deployment |

## References

- [Filebeat UDP input](https://www.elastic.co/docs/reference/beats/filebeat/filebeat-input-udp)
- [Filebeat syslog processor](https://www.elastic.co/docs/reference/beats/filebeat/syslog)
- [Deploying and scaling Logstash: TCP, UDP, and HTTP protocols, Centralized syslog servers](https://www.elastic.co/docs/reference/logstash/deploying-scaling-logstash)
- [rsyslog: Reliable forwarding of syslog messages](https://docs.rsyslog.com/doc/tutorials/reliable_forwarding.html)
- [nginx: TCP and UDP load balancing](https://docs.nginx.com/nginx/admin-guide/load-balancer/tcp-udp-load-balancer/)
