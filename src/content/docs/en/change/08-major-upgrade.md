---
title: "Planning recovery for an Elasticsearch 8.x to 9.x upgrade"
description: "Elasticsearch does not support downgrades. Keep a dedicated pre-upgrade snapshot and rehearse restoring it to a compatible cluster."
translatedFrom: 143ec381e708e81fe0dca8c2254e879cd4d6d4a0
sidebar:
  label: 08. Major upgrades
  order: 8
---

You took a snapshot before the upgrade. How would you recover the next two hours of orders on the previous version? Budget time for a separate cluster and identify a source for replaying writes after the snapshot.

:::note[Scope]
- This recovery plan covers self-managed Elasticsearch upgrades from 8.19.x to 9.5.x or 9.6.0. The upgrade paths and snapshot restore requirements were checked on December 21, 2026, and the known issues again on December 26, 2026.
- The [November 30, 2026 test summary](https://github.com/Munsik/engineering-notes/blob/main/labs/change/README.md) for Elastic Cloud Hosted 9.5.5 records a narrower snapshot than the one in the [preflight commands](https://github.com/Munsik/engineering-notes/blob/main/labs/change/upgrade-precheck.console). It included a lab data stream and feature states. The restore was skipped to protect the shared Kibana saved objects. Individual responses were unavailable for review.
- The [Hosted 9.6.0 tokenizer check](#known-issues-in-9x) was separate from two local single-node runs. Each local run restored a snapshot on 8.19.10 and then upgraded to 9.6.0. Neither run tested recovery of orders received after the upgrade.
:::

[Key takeaway](#key-takeaway)

## Why it cannot be reverted

Check version and restore constraints before planning recovery ([Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch), [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)).

- Elasticsearch does not support downgrading to an earlier version.
- Once even one node is on the target version, the cluster can make changes that cannot be undone, so an upgrade you start has to be finished through the last node.
- If you have to stop partway, the existing cluster cannot go back to the old version. You have to build a new, empty cluster on the old version and restore from the pre-upgrade snapshot.
- Snapshots cannot be restored to an older version of Elasticsearch ([Snapshot compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#snapshot-restore-version-compatibility)). A snapshot taken on 9.x cannot be restored to an 8.x cluster.
- Kibana converts saved objects to a new format during the upgrade. Going back to the earlier Kibana version needs the `kibana` feature state from the pre-upgrade snapshot ([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

## Comparing rollback alternatives

Before approving the change, decide how to restore the previous environment and recover orders received in the meantime.

| Option | Procedure | Data that arrived after the upgrade | Cost |
| --- | --- | --- | --- |
| Restore the pre-upgrade snapshot | Restore into an empty cluster on the previous version | Recover changes absent from the snapshot separately | Temporary cluster and restore time |
| Replay from the source | Replay from a previously recorded position in each partition | Requires retained input and a way to handle retries, updates and cancellations | Replay and order reconciliation time |
| Parallel clusters (blue/green) | Write to both clusters and reconcile before switching | A write can fail on one side. Check both outcomes | Running both environments and repairing gaps |
| Copy with Logstash | Test reading from 9.x and writing to 8.19 | Reading only current documents misses deleted orders | Copy time and a separate check of change history |
| Keep an old-version follower with CCR | Not possible | | The follower must run the same or a later version than the leader, including the patch level ([CCR version compatibility](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication)) |
| Revert with a VM or disk snapshot | Not supported | | The official documentation states that snapshots are the only reliable and supported backup method, and that restoring from file system level copies is not supported. The same applies if you stop the node before copying or use atomic file system snapshots |

[Logstash 8.19.x is compatible with Elasticsearch 9.x](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade). Copying every change back to 8.19 through that pipeline remains unverified. Pin both plugin versions, test the older mapping with changed fields and reconcile updates, cancellations and deletions against the ledger.

[A snapshot can capture different shards at different times](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore). Suppose an order arrives after its shard has been copied but before the snapshot finishes. Starting replay at the offset recorded on completion can miss that order.

With Kafka, record the [replay position and retention deadline for each partition](../../ingest/03-no-gap-ingest/) before starting the snapshot. Verify that all earlier changes are reflected in the index. After restoring, reconcile the overlap by order ID and change sequence. Check whether replaying an older update could reopen a canceled order. If you cannot verify replay or parallel ingestion, plan to pause writes and drain pending changes before taking the snapshot. Postpone cutover if you must resume writes that you cannot recover during the rollback window.

### Which features will the recovery cluster have?

The [self-managed subscription matrix, page 3](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) includes the snapshot and restore APIs and SLM starting at Basic. The [current subscription page](https://www.elastic.co/subscriptions) lists CCR for Platinum and Enterprise, but a 9.x leader still cannot replicate orders to an 8.19 follower. Keep the source orders and replay positions available for recovery on the earlier version.

Check the [subscription requirements for remote searches](https://www.elastic.co/subscriptions) on self-managed clusters. Basic covers `_search` with the legacy certificate model. The advanced API key model and cross-cluster ES|QL require Enterprise. Only existing customers can renew or expand Platinum subscriptions.

[Self-managed licenses](https://www.elastic.co/docs/deploy-manage/license) apply per cluster. A [full restore including global cluster state](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot) also restores the license in effect when the snapshot was taken. After restoring, use an account with the `monitor` cluster privilege to check the recovery cluster’s license type and status with [`GET /_license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get). Compare any expiration date with the recovery deadline. Install a valid license if the restored one has expired. If a required feature is unavailable, postpone cutover until you have tested an alternative. For Hosted, check the subscription with your Elastic Cloud organization.

## A dedicated pre-upgrade snapshot

If the pre-upgrade snapshot expires before the rollback deadline, the recovery copy may be gone when you need it. Check its name, completion status, required feature states and retention deadline against the change plan.

This example creates a manual snapshot outside [SLM retention](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/create-snapshots). It selects three feature states. Add any others you need. The version numbers in the example name do not establish a supported upgrade path.

```console
# A manual snapshot that does not belong to an SLM policy. SLM retention does not delete it
PUT _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7?wait_for_completion=false
{
  "indices": "*",
  "include_global_state": true,
  "feature_states": ["kibana", "security", "fleet"],
  "metadata": { "reason": "pre-upgrade", "change": "CHG-2026-1130" }
}

# Confirm it succeeded
GET _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7?filter_path=snapshots.state,snapshots.indices,snapshots.data_streams,snapshots.feature_states,snapshots.shards,snapshots.failures
```

With [`wait_for_completion=false`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-create), the initial response acknowledges the request. [Check the snapshot](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-get) for `SUCCESS` and compare its indices, data streams and feature states with your inventory. Stop if the state is `PARTIAL` or required items are missing. Exclude the snapshot from cleanup scripts until the recovery window closes.

If the production cluster still has write access to the snapshot repository during the rehearsal, [register it as read-only](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot) on the recovery cluster. Concurrent writes from both clusters can corrupt the repository. After registration, verify that the recovery cluster can see the pre-upgrade snapshot.

## Preparation

### Upgrade path

- Moving from 8.x to 9.1 or later requires 8.19.x. The 8.18.x to 9.0.x path is an exception. Check [supported paths](https://www.elastic.co/docs/deploy-manage/upgrade) and rule out targets released before your current version. The [preparation guide](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) recommends starting from the latest 8.19 patch.
- Upgrading from a release candidate build is not supported.

### Upgrade Assistant and deprecations

Open [Upgrade Assistant](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade/upgrade-assistant) on the latest 8.19 patch and resolve every critical issue. On self-managed deployments, [Basic includes the app](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf). You need the `manage` cluster privilege to open it. The app works on air-gapped networks because it uses local Elasticsearch and Kibana APIs and Elasticsearch deprecation logs.

In 9.0, the app is available on self-managed deployments, ECE, ECK and Hosted. Starting in 9.1, it’s unavailable on Hosted and off by default on self-managed deployments, ECE and ECK. To enable the app where supported, set `xpack.upgrade_assistant.ui.enabled` to `true` in the Kibana configuration and restart Kibana.

- [Indices created in 7.x or earlier](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade) need attention. Reindex if writes must continue. For historical queries, check whether read-only access is sufficient. Consider deletion only after checking retention obligations and testing recovery. Transform destination indices have a separate procedure.
- [Archive access to old snapshots](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions) requires [Enterprise on self-managed clusters, page 3](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf). Even if a search succeeds, archive indices cannot serve a document lookup such as `GET /orders/_doc/42` or accept a cancellation update. If recovery depends on either operation, reindex before upgrading and test the same requests. If reindexing changes an index name, check alerts, transforms and code that reference it.
- Check the deprecation log for features applications use that are unsupported or behave differently on 9.x. Check the breaking changes of every 9.x release up to the target version.
- Use Upgrade Assistant in 8.19 to identify which system indices need migration and to migrate them. If the screen appears stuck, don’t send a POST to check progress. [`GET /_migration/system_features`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-get-feature-upgrade-status) reports the status of each feature. [`POST /_migration/system_features`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-post-feature-upgrade) starts the migration, which can make some features temporarily unavailable.
- The 8.19 technical preview API for reindexing a data stream’s legacy backing indices, [`POST /_migration/reindex`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-indices-migrate-reindex), supports only `upgrade` mode. The work runs in the background, so check for completion after you receive the response. To change mappings, follow [the procedure in 04](../04-data-definitions/#when-you-need-to-change-a-type).
- Remove archived settings left over from earlier upgrades ([Archived settings](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/archived-settings)).

Save both responses from Kibana Dev Tools to include Elasticsearch warnings and the [readiness check in Kibana 8.19 (technical preview)](https://www.elastic.co/docs/api/kibana/v8/operation/operation-get-upgrade-status) in the change request.

```console
# Elasticsearch deprecations. Resolve items with level critical before the upgrade
GET _migration/deprecations

# Even with HTTP 200, check Upgrade Assistant for unresolved issues if readyForUpgrade is false
GET kbn:/api/upgrade_assistant/status
```

In the [8.19 response to `GET _migration/deprecations`](https://www.elastic.co/docs/api/elasticsearch/v8/operation/operation-migration-deprecations), review the warnings under `cluster_settings`, `node_settings`, `index_settings`, `data_streams`, `templates`, `ilm_policies` and `ml_settings`. The Hosted 9.5.5 summary lacks the individual responses to both requests. It can’t tell you which warnings apply to your 8.19 cluster or whether it’s ready to upgrade.

### Clients

8.x Elasticsearch clients use REST API compatibility by default to talk to 9.x. It is a temporary compatibility mode for the upgrade period and does not guarantee the same behavior, so upgrade clients to 9.x after the upgrade too.

### Also check

If you use Enterprise Search on 8.x, postpone cutover until you’ve verified your business queries on a replacement. [Enterprise Search is unavailable starting with Elastic Stack 9.0.0](https://www.elastic.co/docs/deploy-manage/upgrade).

| Item | What to check |
| --- | --- |
| Plugins | Whether plugins exist for the target version ([07](../07-cluster-config/#plugins)) |
| Kibana memory | [Memory guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-configure-memory) recommends at least 2 GB per instance for Platinum and Enterprise. In ECH and ECE, resize the deployment and leave the Node.js heap override unset |
| Monitoring cluster | Upgrade it before the production cluster. It must be on the same or a newer version than the clusters it monitors |
| Remote clusters | Cross-cluster search: 9.x can only search the previous minor, the same version, or a newer minor of the same major. 8.19 can search any 9.x remote, but 9.x cannot search an 8.19 remote, so upgrade the remote clusters first and the cluster that runs the search last ([CCS supported configurations](https://www.elastic.co/docs/explore-analyze/cross-cluster-search#ccs-supported-configurations)). CCR: the follower must be on the same or a newer version |
| ML jobs | To reduce load during the upgrade, close them and reopen afterward (optional) |
| Managed assets | No modified managed templates, pipelines or ILM policies, and whether you are affected by the policy name change in 9.3 ([03](../03-managed-assets/#checks-before-upgrading)). If you are going to 9.6 or later, whether the lifecycle switch for metrics data streams applies ([03](../03-managed-assets/#when-upgrades-change-definitions)) |
| Integrations | Integrations that upgrade automatically, and index mode changes |
| Kibana disk | Free space of at least twice the size of `.kibana` and `.kibana_task_manager` |

Follow the [Kibana production guidance](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-in-production-environments) and avoid running mixed Kibana versions during a self-managed upgrade. The [self-managed subscription matrix, pages 25 and 38](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) lists PDF and PNG reports for existing Gold contracts, Platinum and Enterprise. If your workflow requires reports, open a dashboard and generate a report after the upgrade. [PDF and PNG reporting](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-reporting-production-considerations) runs Chromium on the server, so check OS dependencies and sandbox support.

### Known issues in 9.x

Use the [known issues for the target patch](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues) to plan recovery tests.

- **Snapshot repositories on 9.6.0.** If an `s3` repository uses third-party storage that is not fully compatible with Amazon S3, snapshot creation or repository analysis may fail after the upgrade. Test a new snapshot and restore on the target version.
- **`simple_pattern` tokenizer.** The 9.6.0 issue lists failures for `ab|ac` and a pattern combining two date formats. The [December 14 Hosted test notes](https://github.com/Munsik/engineering-notes/blob/main/labs/change/simple-pattern-96.console) report successful `_analyze` calls for both patterns. Only `ab|ac` has a record of creating and opening a new index. The discrepancy remains unexplained. Withhold a compatibility decision until you test the existing patterns on the target build and verify that the shards of the affected indices open.

  In [two separate local runs](https://github.com/Munsik/engineering-notes/tree/a0e8a8ed20427cb310ad9aeb232ea1996137bbb5/labs/editorial-103/receipt-and-analysis), each on a fresh Elasticsearch 9.6.0 node, both patterns returned the same tokens in standalone analysis and through their respective new indices. Both indices reached green. You still need to check whether the existing indices reopen after an upgrade.
- **`term` filter with an expensive clause**: in a bool query, when the value of a `term` filter is missing from a segment but sorts between values that are present, 9.x no longer skips the other required clauses for that segment. With an expensive sibling such as a `wildcard` with a leading wildcard or a `query_string`, searches can be much slower than on 8.19. A `terms` query with a single value skips the segment as 8.19 did. This defect also came with the Lucene 10 upgrade. When you compare representative query latency in the rehearsal, include queries of this shape.
- **Cluster state encryption password**: listed from 9.5.0 and fixed in 9.5.9 and 9.6.1. Once the encryption key exists, a node without the password (`cluster.state.encryption.active_password_id` and the matching `cluster.state.encryption.password.<id>`) cannot write cluster state to disk. Running `POST _nodes/reload_secure_settings` before every node's keystore has the password can cause it. The error message contains `cannot wrap PEK for disk`.

### Rehearsal

Run the upgrade through to the end in the test environment, on the same path. Record the time for each step, the warnings that came up and how they were resolved. That record becomes the steps and estimated times in the production change plan. Rollback alternatives also have to be run once in the rehearsal before you can really rely on them.

## Component order

This sequence applies when you replace nodes yourself in a self-managed deployment. On [Elastic Cloud Serverless](https://www.elastic.co/docs/deploy-manage/upgrade), Elastic updates the project components. Your team still needs to update any ingest components and clients it manages externally.

```mermaid
flowchart TB
  M["Monitoring cluster<br/>remote clusters"] --> E["Elasticsearch<br/>frozen, cold, warm, hot, other data,<br/>nodes that are neither data nor master, then master-eligible"]
  E --> K["Kibana<br/>stop all instances, then start them together"]
  K --> F["Agents running Fleet Server<br/>and APM, if used"]
  F --> G["Agent, Beats, Logstash"]
  G --> C["Application clients"]
```

Upgrade Elasticsearch nodes one at a time. Assign a node with multiple roles to the first group that applies. Data nodes first, in tier order (frozen, cold, warm, hot, other data), then nodes that are neither data nor master (ml, ingest, coordinating, transform, remote_cluster_client), and master-eligible nodes last. Nodes on the new version can join a cluster with an old-version master, but old-version nodes may not be able to join a cluster with a new-version master. If you break the order, various errors can continue until the upgrade is finished. Within a data tier, shard allocation errors such as `cannot allocate replica shard to a node with version [x] since this is older than the primary version [y]` can also appear until more nodes in that tier are upgraded ([Nodes upgrade order](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch#upgrade-order)).

Upgrade Kibana after Elasticsearch, to the same version. It does not support rolling upgrades, so stop every old-version instance and then start the new version ([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

Upgrade ingest components in the order Agent, Beats, Logstash, custom clients, and for Fleet-managed Agents, upgrade the Agents running Fleet Server first ([Upgrade ingest components](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)). 8.19 Agent, Beats and Logstash are compatible with every 9.x Elasticsearch, so the ingest layer can be upgraded later, at a comfortable pace after Elasticsearch.

## On the day

1. Decide [which notifications to suppress](../02-change-process/#suppressing-alerts) before starting. Creating a [maintenance window](https://www.elastic.co/docs/explore-analyze/alerting/alerts/maintenance-windows) requires the `All` privilege for Maintenance Windows in Kibana. [Platinum and Enterprise](https://www.elastic.co/pdf/subscriptions-2026-12-07.pdf) include this feature. If you have an existing Gold subscription, check your contract. If the feature is unavailable, brief the on-call team on which alerts to expect and which incidents require immediate action.
2. Run the pre-checks (green, no recoveries in progress, free disk).
3. If you use a queue, record replay positions by partition and verify all earlier changes have landed. Pause unrecoverable writes as planned.
4. Verify the dedicated snapshot succeeded and includes all required data. Retain the change history needed for recovery.
5. Upgrade each node with the [rolling restart](../07-cluster-config/#rolling-restart) procedure. Every time a node comes back, check the version with `GET _cat/nodes?v&h=name,version,node.role` and wait for green.
6. When every node is upgraded, upgrade Kibana and check in the Kibana log that the saved object migration finished.
7. Run the [post-change checks](../02-change-process/#post-change-checks).

A mixed-version cluster is only valid during the upgrade. Do not leave old and new versions mixed for days. Shards on new-version nodes are not replicated to old-version nodes.

## Rolling back Kibana

The official procedure when a Kibana upgrade ends in a migration failure and the cause cannot be fixed ([Roll back Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)):

1. Check that the Kibana version you are rolling back to is compatible with the current Elasticsearch. If not, Elasticsearch has to go back too, which means restoring from a snapshot into a new cluster.
2. Stop every Kibana so that no instance is running a migration.
3. Restore only the `kibana` feature state from the pre-upgrade snapshot.
4. Start the old version of Kibana.

```console
POST _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7/_restore
{
  "indices": "-*",
  "feature_states": ["kibana"]
}
```

A restore overwrites the existing data for that feature. Fleet may depend on the `fleet`, `kibana` and `security` states. [Restoring `security`](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot) also overwrites authentication indices. Verify an independent administrative access path for your deployment before restoring it.

Restoring an 8.x snapshot directly into a 9.x cluster is not a shortcut around the upgrade path. If the Kibana system indices were last written by a version older than 8.18.0, 9.x Kibana does not start the migration and reports an error. In that case, restore to an 8.19 cluster first, start Kibana there to finish the migration, then take a new snapshot and move it ([Kibana compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#kib-compatibility)).

## Watching after the upgrade

- Verify that infrequent jobs such as weekly batches or month-end reports finish correctly. Keep the recovery snapshot and replay inputs until you can check those results.
- Compare representative query latency, indexing throughput, merge time and heap usage patterns with the baseline from before the upgrade.
- Look for new mapping conflicts in the failure store and collector errors.
- Keep collecting the deprecation log for the next major. Fixing things now makes the next upgrade lighter.
- When the observation period ends, decide whether to keep the pre-upgrade snapshot, and record the results in the plan.

## Choosing a patch version

The default is the latest patch of the target minor. But if the latest patch has only just come out, check the known issues first. For example, the [known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues) give a temporary workaround for `s3` repository errors with storage not fully compatible with Amazon S3 after upgrading to 9.5.5: upgrade to at least 9.5.6 and change a client setting. The criteria for choosing a version are in [choosing a version in 09](../09-security-advisory/#choosing-which-version-to-go-to).

## ECH, ECE and ECK

| Deployment | Differences |
| --- | --- |
| [ECH](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-ech) | The console upgrades hosted components in one plan. If you have no recent successful snapshot, take one before starting. The platform attempts to take snapshots before and after a major upgrade. Expect a brief Kibana outage even across multiple availability zones. |
| [ECE](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-ece) | Check that ECE and Docker or Podman support the target Stack version. Upgrade the platform first if necessary, then add the target version’s stack pack before upgrading the deployment. |
| [ECK](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/upgrade-on-eck) | If your ECK version is compatible and you use resource manifests, update `spec.version` for both Elasticsearch and Kibana. The operator waits for the associated Elasticsearch cluster to finish upgrading before it upgrades Kibana. |

## Upgrading a restored 8.19.10 node to 9.6.0

The [test script](https://github.com/Munsik/engineering-notes/blob/1bcd54f87ec8da86243e94378eee06c1a1b1e7a8/labs/replay/major.py) set `include_global_state: false` when both taking and restoring the snapshot. Neither run tested restoration of global state or the license.

On each of two fresh volume pairs we snapshotted 12 documents and Kibana feature state. We deleted the Data View, stopped Kibana and deleted the index. The restore request on 8.19.10 took 0.50 / 0.61 s with 11/11 successful shards each time. After upgrading on the same data volume, the cluster UUID, sequence 0–11 and `fixture*` Data View matched.

Measured from the start of each 9.6.0 container, Elasticsearch passed its health check in 12.22 / 10.83 s. Kibana was available in 16.16 / 12.96 s. The [test notes](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/README.md) report a 45-second timeout while creating the index in a pilot. The pilot JSON contains only 8.19.10 startup data. We stopped competing experiments and raised the timeout to 120 seconds, so the cause remains uncertain. For gaps or delays inspect shard recovery and saved object migration logs. This single-node rehearsal with security disabled does not measure production downtime, rolling upgrades or a return to the old version after upgrading.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [major1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major1.json) · [major2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major2.json) · [major-timeout.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major-timeout.json)

### The count matches but a canceled order still appears

In a [separate test](https://github.com/Munsik/engineering-notes/tree/368e4b1be414ebf05c3e0bf93bbe98cba033243e/labs/editorial-103/routing-and-restore) on self-managed Elasticsearch 9.6.0 with a Trial license, we backed up orders A and B, deleted A and added C. Both same-version restores returned two orders in each run. The ledger at the cutoff contained B and C. The restored indices contained A and B.

Replaying only the insertion left A, B and C. Once we applied the missing deletion, we saw B and C, just as we did on the copy where we replayed both changes from the start. Keep reads on the original system until you verify deletions and new orders against the ledger at the cutoff. We modeled a cancellation as a deletion. If your system keeps canceled orders, compare each order’s status as well as its ID.

In [two same-version recovery tests](https://github.com/Munsik/engineering-notes/tree/bae74f4be812fa78e124ebe0a38acf9731c6423d/labs/editorial-103/recovery-and-arrays) on self-managed Elasticsearch 9.6.0 with a trial license, we restored revision 1 of order A into two indices. We wrote revisions 2 (paid) and 3 (canceled) to each copy with [ordinary PUT requests](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index). In order, the writes left A canceled. When 2 arrived after 3, A went back to paid. Storing the business revision in the document didn’t prevent the stale write. With other writes stopped on the test copy, reapplying the ledger’s latest revision, 3, restored the cancellation. Even if the order ID matches, postpone cutover if the revision or status differs from the ledger.

**Does a 409 prove the order matches the ledger?** In [two runs with fresh indices](https://github.com/Munsik/engineering-notes/tree/1b86ece444d19c4e161db9d00eccbaa5e3c7daa2/labs/editorial-103/replay-and-precision) on self-managed 9.6.0 Basic, we wrote canceled (3), paid (2), canceled (3) and paid (3) to order A. Ordinary PUT requests left the order paid. When we supplied the ledger revision as the [external version](https://www.elastic.co/docs/api/elasticsearch/operation/operation-index) on every write, the last three requests returned 409. None exceeded the stored version, so the order stayed canceled.

Hold the cutover if you mistakenly wrote paid at revision 3 and the cancellation at revision 3 returned 409. In both runs, GET still showed order A as paid, contrary to the ledger. We corrected the status to canceled by applying the new ledger entry at revision 4. Read each conflicting order back and verify both revision and status against the ledger.

[Use the rehearsal results to decide on cutover](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Postpone cutover until you can recover new orders on the previous version and run a representative business query successfully.**

Both runs restored 12 documents on 8.19.10 and upgraded to 9.6.0. Neither included orders received after cutover. Have the change owner restore the pre-upgrade snapshot in a separate environment and replay the gap. The latest status of each order must match the ledger, and a representative business query must succeed. If either check fails or recovery takes too long, postpone cutover and repeat the rehearsal.

</aside>

| Decision | Guide |
| --- | --- |
| Rollback plan | There is no downgrade. The default is a pre-upgrade snapshot restore plus reprocessing from the source. Without a queue, consider a parallel cluster or a Logstash copy |
| Upgrade snapshot | Check required data and feature states. Retain the snapshot through the recovery window |
| Path | Start from 8.19.x for 9.1 and later. Check release order and resolve critical Upgrade Assistant issues |
| Rehearsal | All the way through in staging, including one run of the rollback alternative |
| Order | Data nodes (by tier), other nodes, master-eligible nodes, Kibana (all instances stopped), ingest components |
| Mixed versions | Only while the upgrade is running |
| Observation | Check infrequent jobs and compare results with the pre-upgrade baseline |
| Patch version | The latest patch of the target minor. If it is brand new, read the known issues first |

## References

- [Plan your upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/plan-upgrade)
- [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)
- [Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch)
- [Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)
- [Roll back Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back)
- [Upgrade ingest components](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)
- [Snapshot and restore](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore)
- [Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)
