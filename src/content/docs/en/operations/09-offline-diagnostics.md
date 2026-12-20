---
title: "Collecting Elasticsearch diagnostics in an air-gapped network"
description: "Identify what can leave the network. When diagnostics must stay on site, collect the relevant API responses locally and compare them with the incident timeline."
translatedFrom: d715fd5148e4d64c4ddf8991040154e611c9ee75
sidebar:
  label: 09. Offline diagnostics
  order: 9
---

An isolated site cannot export diagnostics during an incident. Which records must stay on site, and what approved summary can explain the timeline and impact to a support team?

:::note[Scope and assumptions]
- This guide covers self-managed Elasticsearch 9.x on Linux. I checked the documentation on December 20, 2026. Each [local trial](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) used a fresh 9.6.0 Basic node. The tests did not cover Hosted permissions or an actual export review.
- The [collection script](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/offline-collect.sh) issues 37 GET requests. Elastic describes the [task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) as beta. Check the response on your version before automating it.
:::

[Key takeaway](#key-takeaway)

## What the support diagnostic tool collects

[Support Diagnostic](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) archives statistics and settings at the time of collection. It makes read-only calls to Elasticsearch. Requests such as `_stats` can take longer on clusters with many indices. During an incident, save the time and response of a representative failed request first, then decide how much to collect.

| Mode | Data collected | Access needed |
| --- | --- | --- |
| `local` (default) | API responses, OS information, Elasticsearch and GC logs | Run on the node and read its logs |
| `remote` | The same items as `local` over SSH | SSH access to the remote host |
| `api` | API responses only | Access to Elasticsearch. Collect OS information and logs separately |

Prepare a Java runtime and the tool distribution before entering an air-gapped environment. The [`--bypassDiagVerify` option](https://github.com/elastic/support-diagnostics) skips the version check on GitHub. Server certificate verification is a separate setting. Check `diagnostic.log` for failures after the run.

## If you can send them out, mask first

Under your export policy, confirm the permitted fields and recipients with the data owner and security team. Keep the originals on site and review a copy. If the scope of approval is unclear, hold back the summary as well.

The [sanitization utility](https://github.com/elastic/support-diagnostics#file-sanitization-utility) masks node IDs and names, IPv4 and IPv6 addresses, and MAC addresses by default. Within a run, the same IP gets the same replacement across files. A later run can assign a different value to that IP. Match nodes internally before comparing two archives.

Add literal strings or regular expressions to `config/scrub.yml` under the installation directory. This example processes an Elasticsearch diagnostic archive.

```bash
./scrub.sh -i /path/to/local-diagnostics-20261127-101500.zip
```

Open the output archive whose name starts with `scrubbed-`. Identifying details can survive automated masking. Keep diagnostic files off public forums.

| Check for | Where to look |
| --- | --- |
| Names that identify a customer or business process | Cluster, index, alias and field names |
| Account and system identifiers | Roles, certificates and hostnames |
| Business data and request contents | Logs, pipeline definitions and running task descriptions |
| Evidence needed to reconstruct the incident | Timestamps, time zones, consistent node aliases and error types |

<span id="if-you-cannot-send-them-out-collect-the-same-information-yourself"></span>

## Collect only what you need on site

If you can bring in the tool, you can analyze its output on site. Otherwise, select the requests you need below. The full script collects additional information, including potentially sensitive mappings and pipelines. Check the account’s [privileges](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) and the storage location first.

| Purpose | Example requests |
| --- | --- |
| Health and unassigned shard count | [`_health_report`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report), [`_cluster/health`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) |
| Cluster and node settings | [`_cluster/settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings), [`_nodes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info) |
| Running tasks and pending cluster state updates | `_tasks?detailed=true`, [`_cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) |
| CPU activity and rejections | [`_nodes/hot_threads`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads), [`_cat/thread_pool`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) |
| Shard placement | `_cat/shards`, [`_cluster/allocation/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) |
| JVM and memory protection | `jvm`, `breakers` and `indexing_pressure` in [`_nodes/stats`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats) |

Replace the example address with a node address that matches the certificate. Specify a trusted CA file and a diagnostic account. The script prompts for a password. If `ES_API_KEY` is set, it takes precedence.

```bash
ES_URL=https://es01.example.org:9200 CURL_CA_BUNDLE=/path/to/ca.pem \
  ES_USER=diagnostics ./offline-collect.sh
```

Compare the HTTP codes in `_status.txt` with the response files in the new output directory. The contents of `os.txt` describe the environment running the script. If you ran it elsewhere, collect OS information and logs on the node separately. For authentication failures, see [Operations 10](../10-incident-runbook/#when-nobody-can-log-in).

## Reading order

If nodes keep leaving, start by matching `node-left` and `node-join` timestamps in the [elected master’s logs](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster). A single snapshot can miss a departure between samples.

```mermaid
flowchart TD
    A["Incident time and failed request"] --> B{"Nodes keep leaving?"}
    B -->|Yes| C["Match departures and returns in master logs"]
    B -->|No| D["Check health, allocation and running tasks"]
    C --> E["Record gaps and evidence still needed"]
    D --> E
```

| File | First check | Next step |
| --- | --- | --- |
| `health_report`, `cluster_health` | Symptoms by indicator and unassigned shard count | Check for [allocation problems](../02-red-yellow/) |
| `cluster_settings` | Explicit `persistent` and `transient` values | Look up the actor and time in deployment and change records |
| `allocation_explain` | Target index, primary flag, `can_allocate` and reason for denial | [Fixes by cause](../02-red-yellow/#fixes-by-cause) |
| `cat_thread_pool` | `queue` is the current backlog. `rejected` is [cumulative](https://www.elastic.co/docs/troubleshoot/elasticsearch/rejected-requests) | [Compare the same node and pool over time](../05-slow-cluster/#thread-pools-and-rejections) |
| `tasks`, `cluster_pending_tasks` | Distinguish running requests from pending cluster state updates | Check [expensive requests](../06-expensive-queries/) or [cluster task delays](../05-slow-cluster/#when-cluster-tasks-pile-up) |
| `nodes_stats` | Increases in GC counts and `breakers.*.tripped` | Check for [memory pressure](../03-node-failure-triage/#circuit-breaker-429) |

With `include_defaults=true`, the [cluster settings API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) includes configuration and defaults from one node. Compare with `GET _nodes/settings` if nodes might differ. Subtract cumulative counts only across samples from the same running process. If a value falls, check [node uptime](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) first.

## A complete file count can hide missing evidence

I checked the [earlier collection code](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py) and [records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/offline.json) from one node in a three-node 9.6.0 cluster on December 18. Both runs produced 37/37 nonempty bodies and 36/37 HTTP 200 responses (97.3%). The `allocation_explain` request returned 400. Both `swap` and `dmesg` had zero lines. The records lack the error body and individual command exit codes. Empty sections leave swap usage and memory exhaustion unresolved.

## A higher HTTP success rate with a missing replica

On December 20, I ran [two single-node trials](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence). Each started with one primary in a synthetic index. I collected the responses, requested one replica and repeated the collection in the same order. HTTP success here is the fraction of the script’s 37 GETs that returned 200.

| State | Run 1 | Run 2 | Allocation explanation without a target |
| --- | --- | --- | --- |
| Green, no unassigned shards | 36/37 (97.3%) | 36/37 (97.3%) | 400, no unassigned shard to explain |
| Yellow, one unassigned replica | 37/37 (100%) | 37/37 (100%) | 200, `same_shard` denied placement on the same node |

The run-to-run difference was zero percentage points in both states. The explanation request returned 200 because there was now a problem to explain. Check `_cluster/health` and the target shard’s placement to see whether the replica is active. Read the body of any other 400 before assuming the same cause.

All 37 collection requests succeeded while one replica was still unassigned. The 37 requests excluded user searches. Whether all user searches succeeded or some failed remains unknown. Check application responses from the same period.

[Return to the key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Agree on export boundaries before diagnosing an isolated cluster.**

If records must stay on site, match response bodies and logs to the incident time there. All 37 requests succeeded even with an unassigned replica. Check the affected shard’s placement. If records for that interval are missing, leave the cause open and list what to collect next.

</aside>

| Situation | First action |
| --- | --- |
| Export scope is unclear | Keep the data on site and verify the approved fields and recipients |
| Every collection request succeeded | Compare the affected shard with the time of the error |
| Symptoms persist | If the cluster can handle it, collect again and compare counter changes on the same node |
| APIs are unavailable | Start with node and master logs and host records |
