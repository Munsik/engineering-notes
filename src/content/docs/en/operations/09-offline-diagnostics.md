---
title: "Collecting Elasticsearch diagnostics in an air-gapped network"
description: "Identify what can leave the network. When diagnostics must stay on site, collect the relevant API responses locally and compare them with the incident timeline."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 09. Offline diagnostics
  order: 9
---

Many clusters in finance, manufacturing and the public sector run on air-gapped networks. Taking a diagnostics file out requires a transfer review, and in many places it cannot leave at all. The information needed to find the cause of an outage then stays only with the customer's own staff.
This article starts with what the support diagnostic tool collects, then covers how to gather and analyze the same information yourself when it cannot leave.

:::note[Scope]
- Elasticsearch 9.x, self-managed. The official documentation and the support-diagnostics repository were rechecked in November 2026.
- The collection script is in [`labs/operations/offline-collect.sh`](https://github.com/Munsik/engineering-notes/blob/main/labs/operations/offline-collect.sh). Every request is a GET.
- The 37 requests in the script were called on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. `_nodes/shutdown` returns 403 on ECH because it needs operator privileges, and `_cluster/allocation/explain` returns 400 when there are no unassigned shards. We ran the full script twice in a separate local lab on December 18.
:::

[Key takeaway](#key-takeaway)

## What the support diagnostic tool collects

Elastic's [Support Diagnostic](https://github.com/elastic/support-diagnostics) tool gathers most cluster stats and settings at one point in time into an archive. Every call is a read-only GET, and the official documentation says it is safe to run on production clusters. With a very large number of indices, a few calls such as `_cluster/state` and `_stats` can take a long time ([Capture diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)).

| Mode | What it collects | Where it runs |
| --- | --- | --- |
| `local` (default) | REST APIs, OS command output, Elasticsearch and GC logs, thread dumps | The host running Elasticsearch |
| `remote` | The same as `local`, over ssh | Another host |
| `api` | REST APIs only | Anywhere. Elastic Cloud Hosted, ECE and ECK also use this mode |

The repository's `elastic-rest.yml` defines more than 100 API calls per version for 9.x. They cover cluster state, node stats, shard placement, mappings and settings, ILM and SLM, ML and security settings. `local` mode adds the output of `top`, `ss`, `iostat`, `sysctl -a`, `dmesg`, `/proc/<pid>/limits` and `jstack` (per `diags.yml`).

```bash
./diagnostics.sh --type local --host localhost --port 9200 -u elastic -p --bypassDiagVerify --ssl --noVerify
```

`--bypassDiagVerify` skips the startup step that checks online for a newer version. Use it on air-gapped networks. The tool needs a Java runtime, so go through the import process for it together with the release zip ahead of time.

## If you can send them out: mask first

The tool has a separate `scrub` feature for masking output. Even without configuration, it replaces node IDs, node names, IPv4, IPv6 and MAC addresses with random values. The cluster name is not masked by default, so specify it as a token if you want it masked. The same value is replaced with the same substitute in every file, so you can still tell nodes apart, but the substitutes differ between runs ([support-diagnostics README: File Sanitization Utility](https://github.com/elastic/support-diagnostics#file-sanitization-utility)).

```yaml
# config/scrub.yml (must be under config in the tool's install directory)
tokens:
  - token: 'corp-[a-z0-9]+'       # host name pattern
  - token: 'logs-billing-.*'      # index name pattern
remove:
  - ".*.gz"                       # leave out compressed older logs
```

```bash
./scrub.sh -i /path/to/local-diagnostics-20261127-101500.zip
```

The output is an archive with `scrubbed-` prefixed to the original file name. Anything not masked automatically has to be specified as a token.

| What you may need to mask | Files it appears in |
| --- | --- |
| Index, data stream and alias names | Almost every file |
| Field names | `mapping`, `indices_stats`, `cluster_state` |
| User and role names | `security_users`, `security_roles`, `security_role_mappings` |
| Certificate details | `ssl_certs` |
| Values inside ingest pipelines | `pipelines` |
| Document content inside log messages | Elasticsearch logs, slow logs |

Submitting "which APIs were called (the read-only list) and what was masked (the scrub configuration)" with the transfer request often speeds up approval.

## If you cannot send them out: collect the same information yourself

If the tool cannot be brought in, or its output cannot leave, collect only the APIs you need and read them on site. The list below is a selection of the APIs support diagnostic collects that are most often useful for finding the cause of an outage. The collection script runs this list as is and writes the results to files.

| Purpose | API |
| --- | --- |
| Overall status and root cause diagnosis | `_health_report`, `_cluster/health` |
| Settings changed from the defaults | `_cluster/settings?flat_settings`, `_cluster/settings?include_defaults&flat_settings` |
| Node layout and resources | `_cat/nodes`, `_nodes`, `_nodes/stats` |
| What is running now | `_nodes/hot_threads`, `_tasks?detailed`, `_cat/thread_pool`, `_cluster/pending_tasks` |
| Shard placement and why shards are unassigned | `_cat/shards`, `_cat/allocation`, `_cluster/allocation/explain`, `_cat/recovery` |
| Memory protection | `_cat/circuit_breaker`, `breakers` and `indexing_pressure` in `_nodes/stats` |
| Data structure | `_cluster/stats`, `_cat/indices`, `_stats?level=shards`, `_mapping`, `_settings`, templates |
| Lifecycle and backups | `_ilm/status`, `*/_ilm/explain?only_errors=true`, `_slm/stats`, `_snapshot` |

```bash
ES_URL=https://localhost:9200 ES_API_KEY=<key> ./offline-collect.sh
# Output: one file per API under es-collect-<timestamp>/, plus _status.txt (HTTP codes) and os.txt
```

- Collecting once while things are bad can miss the cause. Collect two or three times, 5 to 10 minutes apart, while the symptom lasts. Then you can see how cumulative values (rejections, GC counts) grew and which hot threads keep showing up.
- `allocation_explain` returns 400 when there are no unassigned shards. In a healthy cluster, an error in this file is not a problem (checked on 9.5.5 locally).
- If APIs return 401, the `.security` index may be unavailable. Create a file realm user on each node and send requests to that node directly ([10](../10-incident-runbook/#when-nobody-can-log-in)). With 503 `master_not_discovered_exception`, there is no master and most APIs do not respond. The logs are then the only clue ([07](../07-unstable-cluster/#when-the-master-changes-often)).
- Logs cannot be collected through the API. On each node, copy `<cluster>.log` (or `_server.json`) and `gc.log` from before and after the outage. On an unstable cluster, the elected master's log matters most.

## Reading order

This is the order I use on site.

```mermaid
flowchart TD
    A["health_report<br/>indicators that are not green, and diagnosis"] --> B["cat_nodes<br/>node count, roles, uptime, heap, disk"]
    B --> C["cluster_settings<br/>what was changed from the defaults"]
    C --> D["cat_shards, allocation_explain<br/>unassigned shards and why"]
    D --> E["cat_thread_pool, tasks, pending_tasks<br/>where things are stuck"]
    E --> F["nodes_hot_threads<br/>what CPU is spent on"]
    F --> G["nodes_stats<br/>GC, breakers, indexing_pressure"]
    G --> H["cluster_stats, cat_indices<br/>shard count, field count, size"]
    H --> I["Logs<br/>starting with the elected master"]
```

| File | Look at first | Then go to |
| --- | --- | --- |
| `health_report` | `diagnosis` of indicators whose `status` is not green | The matching article |
| `cat_nodes` | The expected node count, short `uptime`, one node with unusually high heap or disk | [03](../03-node-failure-triage/), [04](../04-disk-full/) |
| `cluster_settings` | Whether `cluster.routing.allocation.enable`, watermarks, breakers or thread pools were changed | [02](../02-red-yellow/) |
| `allocation_explain` | `can_allocate` and the decider name | [Fixes by cause in 02](../02-red-yellow/#fixes-by-cause) |
| `cat_thread_pool` | Pools with non-zero `rejected`, a `queue` that stays high | [05](../05-slow-cluster/#thread-pools-and-rejections) |
| `tasks`, `cluster_pending_tasks` | Long-running tasks, piled-up `put-mapping` and `ilm-` | [05](../05-slow-cluster/#when-cluster-tasks-pile-up), [06](../06-expensive-queries/) |
| `nodes_stats` | `jvm.gc.collectors`, `breakers.*.tripped`, indexing_pressure rejection counts | [03](../03-node-failure-triage/#circuit-breaker-429) |
| `cluster_stats` | Total shard count, `mappings.total_field_count` | [When the cluster state is large in 07](../07-unstable-cluster/#when-the-cluster-state-is-large) |

`cluster_settings` is collected both without and with defaults. The first file shows straight away who changed what, so outages caused by a settings change are found quickly.

## A complete file count can hide missing evidence

On December 18, 2026, we copied `offline-collect.sh` into n1 of a three-node Elasticsearch 9.6.0 cluster on Rancher Desktop. We ran it twice with separate output directories.

| Metric | Run 1 | Run 2 |
| --- | --- | --- |
| Script elapsed time | 1.030 s | 0.846 s |
| HTTP 200 / requests | 36 / 37 | 36 / 37 |
| Nonempty response files | 37 / 37 | 37 / 37 |

Only `allocation_explain` returned 400, both times. There were no unassigned shards to explain. `_nodes/shutdown` returned 200 locally after returning 403 on ECH 9.5.5. Deployment and permissions differed, so the version effect cannot be isolated.

The 200 count divided by requests gives 97.3% success. Counting nonempty files gives 100%. When these diverge, use `_status.txt` to locate error bodies. Check OS sections separately. The image lacked `swapon` and `dmesg`, leaving both sections empty. That does not rule out swapping or OOM events. Collect those records on the host. The archive retains status codes, file sizes and section line counts while excluding identifying system details.

[Setup and calculations](https://github.com/Munsik/engineering-notes/tree/main/labs/ops-checks) · [diagnostics.py](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/diagnostics.py) · [offline.json](https://github.com/Munsik/engineering-notes/blob/main/labs/ops-checks/results/offline.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Agree on export boundaries before diagnosing an isolated cluster.**

Correlate API results with the incident timeline inside the environment when records must stay there. If the key interval is missing, document what to collect next and leave the cause open.

</aside>

| Situation | Recommendation |
| --- | --- |
| Can be sent out, review required | Support diagnostic in `local` mode plus `scrub`. Submit the call list and scrub configuration with the review |
| The tool can be brought in, output cannot leave | Collect with the tool and read it on site in the order above |
| The tool cannot be brought in either | A GET script such as `offline-collect.sh`, plus log copies |
| The outage is still going on | Collect before restarting anything. Two or three times, 5 to 10 minutes apart |
| APIs do not respond | Collect at least the logs and OS information. The elected master's log first |

## References

- [GitHub elastic/support-diagnostics](https://github.com/elastic/support-diagnostics)
- [Capture diagnostics](https://www.elastic.co/docs/troubleshoot/elasticsearch/diagnostic)
