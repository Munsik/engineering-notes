---
title: "Collecting Elasticsearch diagnostics in an air-gapped network"
description: "Agree on export limits and recipients before collecting diagnostics. Match responses to incident logs on site and verify service recovery separately from collection success."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 09. Offline diagnostics
  order: 9
tags: [incidents, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

An isolated site cannot export diagnostics during an incident. Which records must stay on site, and what approved summary can explain the timeline and impact to a support team?

:::note[Scope and assumptions]
- This guide covers self-managed Elasticsearch 9.x on Linux. The documentation review was on December 28, 2026. Each [December 20 collection run](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) used a fresh 9.6.0 Basic node. We did not test Hosted permissions, an actual export review or the effectiveness of masking.
- The [collection script](https://github.com/Munsik/engineering-notes/blob/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/offline-collect.sh) below sends 37 GET requests. The [task management API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) is experimental. The response format may change. Check the response on your version before automating it.
:::

[Key takeaway](#key-takeaway)

## What the support diagnostic tool collects

[Support Diagnostic](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic) archives statistics and settings from the time of collection. It makes read-only requests to Elasticsearch, but calls such as `_stats` can take time on clusters with many indices. During an incident, first save the timestamp and response of a representative failed request on site. Consider the current load when choosing what else to collect.

| Mode | Data collected | Access needed |
| --- | --- | --- |
| `local` (default) | API responses, OS information, Elasticsearch and GC logs | Run on the node and read its logs |
| `remote` | The same items as `local` over SSH | SSH access to the remote host |
| `api` | API responses only | Access to Elasticsearch. Collect OS information and logs separately |

Check the Java requirements for the tool version you plan to bring on site and prepare the runtime in advance. The [`--bypassDiagVerify` option](https://github.com/elastic/support-diagnostics) skips the version check on GitHub. Server certificate verification is separate. Check the tool’s log for failed or missing items after collection. The log filename can vary by version.

## If you can send them out, mask first

Before collecting anything, confirm permitted fields and recipients with the data owner and security team. Keep the originals on site and mask a copy for review. If only a summary is permitted, include approved details such as timestamps, affected services, error types and gaps in coverage. Withhold even the summary if approval is unclear.

The [sanitization utility](https://github.com/elastic/support-diagnostics#file-sanitization-utility) masks node IDs and names, IPv4 and IPv6 addresses, and MAC addresses by default. Within a run, the same IP gets the same replacement across files. A later run can assign a different value to that IP. Match nodes internally before comparing two archives.

Add literal strings or regular expressions to `config/scrub.yml` under the installation directory. This example processes an Elasticsearch diagnostic archive.

```bash
./scrub.sh -i /path/to/local-diagnostics-20261127-101500.zip
```

Open the output archive whose name starts with `scrubbed-` and review the items below. Automated masking may leave identifiers behind or remove details needed to match a node to an event. Review the copy again if it falls outside the approved scope. Keep diagnostic files off public forums.

| Check for | Where to look |
| --- | --- |
| Names that identify a customer or business process | Cluster, index, alias and field names |
| Account and system identifiers | Roles, certificates and hostnames |
| Business data and request contents | Logs, pipeline definitions and running task descriptions |
| Evidence needed to reconstruct the incident | Timestamps, time zones, consistent node aliases and error types |

<span id="if-you-cannot-send-them-out-collect-the-same-information-yourself"></span>

## Collect only what you need on site

If the tool is available on site, you can analyze its output there. Otherwise, select only the approved requests below. The full script also retrieves mappings and pipeline definitions, which can contain sensitive information. Check the storage location and the account’s [privileges](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) first.

The cluster `monitor` privilege alone does not cover all 37 requests. For example, check index `monitor` for [CAT shards](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-shards), `view_index_metadata` for [mappings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) and cluster `read_pipeline` for ingest pipelines. Check template and snapshot lifecycle management (SLM) privileges for each request as well. Avoid broadening access just to complete the collection.

| Purpose | Example requests |
| --- | --- |
| Health and unassigned shard count | [`_health_report`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-health-report), [`_cluster/health`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) |
| Cluster and node settings | [`_cluster/settings`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings), [`_nodes`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-info) |
| Running tasks and pending cluster state updates | `_tasks?detailed=true`, [`_cluster/pending_tasks`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-pending-tasks) |
| CPU activity and rejections | [`_nodes/hot_threads`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-hot-threads), [`_cat/thread_pool`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-thread-pool) |
| Shard placement | `_cat/shards`, [`_cluster/allocation/explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-allocation-explain) |
| JVM and memory protection | `jvm`, `breakers` and `indexing_pressure` in [`_nodes/stats`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-nodes-stats) |

The script sends all 37 requests in sequence and has no selection option. [`_cat/circuit_breaker`](https://www.elastic.co/docs/troubleshoot/elasticsearch/circuit-breaker-errors) is available from 9.3. The full list, including `_nodes/shutdown`, belongs to the isolated lab. In production, run individual requests that your version supports and your team has approved.

This example assumes permission to run the full set in a lab and collect data from the host. Supply a node address that matches the certificate, a trusted CA file and a diagnostic account. If `ES_API_KEY` is set, the script uses it. Otherwise, it prompts for the diagnostic user’s password.

```bash
ES_URL=https://es01.example.org:9200 CURL_CA_BUNDLE=/path/to/ca.pem \
  ES_USER=diagnostics ./offline-collect.sh
```

Record the request times, time zone, targets, transport errors and gaps separately. Compare the HTTP codes in `_status.txt` with the response files in the new output directory. The contents of `os.txt` describe the environment running the script. If you ran it elsewhere, collect OS information and logs on the node separately. For authentication failures, see [Operations 10](../10-incident-runbook/#when-nobody-can-log-in).

## Reading order

If nodes keep leaving, match `node-left` and `node-join` timestamps in the [elected master’s logs](https://www.elastic.co/docs/troubleshoot/elasticsearch/troubleshooting-unstable-cluster) to the incident timeline. A node that left and rejoined between samples can look healthy when you collect the data.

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

With `include_defaults=true`, the [cluster settings API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) includes configuration and defaults from one node. Compare with `GET _nodes/settings` to check for differences across nodes. Calculate counter changes only within the same running process. If a value falls, check [node uptime](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cat-nodes) first.

## A complete file count can hide missing evidence

On December 18, 2026, we collected data from one node in a three-node 9.6.0 cluster. The [original code](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/diagnostics.py) and [records](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/ops-checks/results/offline.json) show 37 nonempty response files in each run but only 36/37 HTTP 200 responses (97.3%). The `allocation_explain` request returned 400. Both `swap` and `dmesg` had zero lines. Without the error body or individual command exit codes, the reasons for the 400 and the empty sections remain unknown. Empty output cannot establish zero swap use or rule out memory pressure.

<span id="a-higher-http-success-rate-with-a-missing-replica"></span>

## Why all 37 requests succeeded with an unassigned replica

The [December 20 test](https://github.com/Munsik/engineering-notes/tree/e4fb20e661837915ab3fb14114cda35c74e481cc/labs/operations/incident-evidence) used a fresh node for each of two runs. We collected data with one primary and no replicas on a synthetic index, requested one replica, then repeated the collection in the same order. For each state the denominator is the script’s 37 GET requests.

| State | HTTP 200 in runs 1 and 2 | Allocation explanation without a target |
| --- | --- | --- |
| Green, no unassigned shards | 36/37 and 36/37 (97.3% each) | 400, no unassigned shard to explain |
| Yellow, one unassigned replica | 37/37 and 37/37 (100% each) | 200, `same_shard` denied placement on the same node |

The HTTP success rates matched across runs in each state. The extra 200 on yellow came from the allocation explanation API. It found an unassigned replica and explained why placement failed. In both runs the replica of shard 0 in the `evidence` index was unassigned. Read the error body before attributing any other 400 to the same cause.

On yellow, the cluster had two active primaries in the first run and one in the second. We limited the comparison to the target shard and the counts by HTTP status. None of the 37 requests was a user search, so we cannot tell from these records whether users’ searches succeeded. Check `_cluster/health` and shard placement for an active replica. Check application responses from the same interval to determine whether user searches succeeded.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Before gathering diagnostics, agree on what can leave the site and who can receive it.** If approval is unclear, withhold even the summary.

If records must stay on site, match application responses to node logs at the time of the incident. Check where the affected shard was allocated.

All 37 diagnostic requests can succeed while a replica remains unassigned. To tell whether users’ searches succeeded, check their actual responses. If the records for that interval are missing, leave the cause open and list what to collect next time.

</aside>

| Situation | First action |
| --- | --- |
| Export scope is unclear | Keep the data on site and verify the approved fields and recipients |
| Every collection request succeeded | Compare shard placement with actual user responses at the time of the incident |
| Symptoms persist | If the cluster can handle it, collect again and compare counter changes on the same node |
| APIs are unavailable | Start with node and master logs and host records |
