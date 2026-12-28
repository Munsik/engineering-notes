---
title: Operations
description: The problems you actually run into in production, step by step. Everyday checks, red and yellow health, node failures, full disks, slow clusters, heavy queries, unstable clusters, recoverability, checks on air-gapped networks and the first 30 minutes of an incident.
translatedFrom: d715fd5148e4d64c4ddf8991040154e611c9ee75
sidebar:
  label: Overview
  order: 0
---

On a production cluster, the time usually goes to the same few places. A node restarts out of nowhere, a disk fills and writes stop, search gets slower one day, or nodes keep dropping out of the cluster and rejoining.
This collection is ordered so you can follow it as those things happen: everyday checks, early signs, response by type, recoverability design and incident response.

:::note[Scope]
- Elasticsearch 9.x on Linux, self-managed. Assume a procedure is unverified on Elastic Cloud Hosted unless the article says otherwise.
- Sources are the official troubleshooting documentation, production guidance, the Elasticsearch source and release notes. Judgments and recommendations without a source come from my field experience, and anything not verified in the official documentation is marked "(unverified)".
- The diagnostic commands are in [`labs/operations/`](https://github.com/Munsik/engineering-notes/tree/main/labs/operations) in the repository.
:::

## Contents by stage

| Stage | Article | Covers |
| --- | --- | --- |
| Everyday | [01. Daily checks](01-daily-checks/) | Health report, metrics and thresholds to watch, daily and weekly checklists |
| Early signs | [02. Red and yellow](02-red-yellow/) | Reading health, finding why shards are unassigned, when no copy is left |
| Failure | [03. Node failures](03-node-failure-triage/) | Heap, circuit breakers, OOM, the OS killing the process, OS settings |
| Failure | [04. Disk full](04-disk-full/) | Watermarks, clearing read-only, disk that grows for no clear reason |
| Failure | [05. Slow cluster](05-slow-cluster/) | CPU, thread pools, task backlogs, hot spotting on some nodes |
| Prevention | [06. Heavy queries](06-expensive-queries/) | Risky query types, protection settings, canceling running queries |
| Failure | [07. Unstable cluster](07-unstable-cluster/) | Repeated node-left, master changes, a large cluster state |
| Recoverability | [08. Recoverability](08-recoverability/) | Replicas, zones, snapshots, rolling restarts |
| Checks | [09. Offline diagnostics](09-offline-diagnostics/) | Setting export boundaries and finding gaps in collected evidence |
| Incident response | [10. First 30 minutes](10-incident-runbook/) | Saving evidence before restart, mitigating impact and checking document IDs |

## Find by symptom

| Symptom | Read first |
| --- | --- |
| Health is red or yellow | [02](02-red-yellow/) |
| 429 `circuit_breaking_exception` | [03](03-node-failure-triage/#circuit-breaker-429) |
| A node restarted suddenly | [03](03-node-failure-triage/#first-find-out-how-the-node-stopped) |
| `index has read-only-allow-delete block` | [04](04-disk-full/#clearing-read-only) |
| `disk.used` is much larger than `disk.indices` | [04](04-disk-full/#when-disk-grows-for-no-clear-reason) |
| 429 `es_rejected_execution_exception`, slow search or indexing | [05](05-slow-cluster/) |
| Only a few nodes have high CPU or disk | [05](05-slow-cluster/#when-only-some-nodes-are-slow-hot-spotting) |
| Client connection errors only at quiet times | [05](05-slow-cluster/#when-the-cluster-is-healthy-but-clients-are-slow) |
| One user's dashboards or queries slow everything down | [06](06-expensive-queries/) |
| `node-left` keeps appearing in the logs | [07](07-unstable-cluster/#three-reasons-a-node-leaves) |
| 503 `master_not_discovered_exception`, the master changes often | [07](07-unstable-cluster/#when-the-master-changes-often) |
| `put-mapping` piling up in pending tasks | [07](07-unstable-cluster/#when-the-cluster-state-is-large) |
| Rolling restarts take a long time | [08](08-recoverability/#rolling-restart) |
| Diagnostics files cannot leave the site | [09](09-offline-diagnostics/) |
| Every diagnostic request succeeded but a replica is missing | [09](09-offline-diagnostics/#a-higher-http-success-rate-with-a-missing-replica) |
| Health returned to green but a document is missing | [10](10-incident-runbook/#why-only-one-document-appeared-after-health-returned-to-green) |
| An outage is happening and you do not know where to start | [10](10-incident-runbook/) |
| Nobody can log in, APIs return 401 | [10](10-incident-runbook/#when-nobody-can-log-in) |
