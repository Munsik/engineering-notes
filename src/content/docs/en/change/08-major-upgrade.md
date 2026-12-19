---
title: "Planning recovery for an Elasticsearch 8.x to 9.x upgrade"
description: "Elasticsearch does not support downgrades. Keep a dedicated pre-upgrade snapshot and rehearse restoring it to a compatible cluster."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 08. Major upgrades
  order: 8
---

"If something goes wrong, can we go back to the previous version?" This question comes up in almost every upgrade approval meeting. The honest answer is "not as it stands." So the rollback plan has to be "move the service to a new cluster on the previous version," not "revert to the previous version," and it also has to decide what to do with the data that arrived in between.
The procedure below starts from that assumption. Most of it applies to minor upgrades as well.

:::note[Scope]
- A self-managed upgrade from 8.19.x to 9.5.x. The official documentation was rechecked in November 2026. Only the differences are noted for ECH, ECE and ECK.
- The check commands are in [`labs/change/upgrade-precheck.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/upgrade-precheck.console).
- The check commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. The pre-upgrade snapshot was limited to a lab data stream plus feature states, and the Kibana feature state restore was not run because it would overwrite the shared Kibana's saved objects.
- The [known issues in 9.x](#known-issues-in-9x) were checked against the known issues page and the release notes in December 2026. Of these, the `simple_pattern` tokenizer was checked on an Elastic Cloud Hosted 9.6.0 lab on December 14, 2026 ([`labs/change/simple-pattern-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/simple-pattern-96.console)). I did not reproduce an upgrade from 8.x.
- Follow-up on Elasticsearch 9.6.0 (local) covered restoring an 8.19.10 snapshot before a major upgrade.
:::

[Key takeaway](#key-takeaway)

## Why it cannot be reverted

The official documentation is clear about this ([Upgrade Elasticsearch](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch), [Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)).

- Elasticsearch does not support downgrading to an earlier version.
- Once even one node is on the target version, the cluster can make changes that cannot be undone, so an upgrade you start has to be finished through the last node.
- If you have to stop partway, the existing cluster cannot go back to the old version. You have to build a new, empty cluster on the old version and restore from the pre-upgrade snapshot.
- Snapshots cannot be restored to an older version of Elasticsearch ([Snapshot compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#snapshot-restore-version-compatibility)). A snapshot taken on 9.x cannot be restored to an 8.x cluster.
- Kibana converts saved objects to a new format during the upgrade. Going back to the earlier Kibana version needs the `kibana` feature state from the pre-upgrade snapshot.

## Comparing rollback alternatives

If regulations or internal policy require a rollback plan, a table of the options and what each costs helps get approval.

| Option | Procedure | Data that arrived after the upgrade | Cost |
| --- | --- | --- | --- |
| Restore the pre-upgrade snapshot | Build a new cluster on the old version and restore the snapshot | Lost. Has to be loaded again from the source | Service outage during the restore. Hardware for one more cluster (temporarily) |
| Reprocess from the source | After the restore above, rewind the offset of a message queue such as Kafka to the upgrade time and load again | Recovered, within the queue's retention | Requires a queue. Time to reload |
| Parallel cluster (blue/green) | Build a separate cluster on the new version and write to both from the ingest layer. Switch over after validation | Present in both | Twice the hardware, a dual-write setup |
| Copy new data to the old cluster with Logstash | After the upgrade, read the 9.x data with the Logstash `elasticsearch` input and write it to the 8.19 cluster with an output | Recovered. Requires `_source` | Copy time. The old cluster must be kept running |
| Keep an old-version follower with CCR | Not possible | | The follower cluster must be on the same or a newer version than the leader ([CCR version compatibility](https://www.elastic.co/docs/deploy-manage/tools/cross-cluster-replication)) |
| Revert with a VM or disk snapshot | Not supported | | The official documentation states that snapshots are the only reliable and supported backup method, and that restoring from file system level copies is not supported. The same applies if you stop the node before copying or use atomic file system snapshots |

The Logstash option relies on 8.19 Logstash being compatible with 9.x Elasticsearch. The official documentation says 8.19 Agent, Beats and Logstash are compatible with every 9.x Elasticsearch ([Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade#prepare-upgrade-from-8.x)). So a single 8.19 Logstash can read from 9.x and write to 8.19. This is not an official rollback procedure, though. It uses the compatibility range, so always test it in the rehearsal. The old cluster's templates and mappings have to be able to accept the new data, and fields or types new in 9.x may not be accepted on 8.19.

The combination that got rollback plans approved in the field was usually "restore the pre-upgrade snapshot plus reprocess from the source." If the ingest layer has Kafka, just recording the offset at upgrade time cuts the cost of a rollback a great deal ([Ingest 03](../../ingest/03-no-gap-ingest/)). If there is no queue and data after the upgrade must not be lost either, look at the parallel cluster or Logstash options.

## A dedicated pre-upgrade snapshot

A rollback rests on the snapshot taken right before the upgrade. This actually happened in the field. A Kibana upgrade failed and the team tried to follow the official rollback procedure, but the pre-upgrade snapshot had already been deleted by the SLM retention policy. They could not do the official rollback and had to recover by removing the write block on the Kibana system indices by hand.

So take the upgrade snapshot separately from SLM.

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
GET _snapshot/prod-repo/pre-upgrade-8.19.20-to-9.5.7?filter_path=snapshots.state,snapshots.feature_states,snapshots.failures
```

SLM retention only deletes snapshots that SLM created. Manual snapshots stay, but if other scripts clean up the repository, register an exception. Do not delete this snapshot until the observation period is over. With `include_global_state: true`, every feature state is included even without `feature_states`, but naming the ones a rollback needs makes them easier to check.

## Preparation

### Upgrade path

- To go to 9.x, first upgrade to 8.19.x. 8.19 is required to go to 9.1 or later, and even if you are already on 8.19, the official documentation recommends moving to the latest 8.19 patch first, because it contains the latest Upgrade Assistant and fixes that affect the upgrade.
- Upgrading from a release candidate build is not supported.

### Upgrade Assistant and deprecations

- Resolve every critical issue with Upgrade Assistant in 8.19 Kibana. If there are incompatible indices, 9.x nodes will not start. Upgrade Assistant gathers issues from three places, the Elasticsearch deprecation info API, the Elasticsearch deprecation log and the Kibana deprecations API, and it does not depend on outside services, so it works on air-gapped networks too ([Upgrade Assistant](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade/upgrade-assistant)).
- Before the upgrade, deal with indices created before 7.x by reindexing, deleting or archiving them (making them read-only). On 9.x, the archive feature can also read indices from 7.x and earlier in snapshots ([Reading indices from older versions](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/reading-indices-from-older-elasticsearch-versions)).
- Reindexing changes the index name, so the alerts, transforms and code that use that index have to change too.
- Check the deprecation log for features applications use that are unsupported or behave differently on 9.x. Check the breaking changes of every 9.x release up to the target version.
- System indices for features such as Kibana, ML and Security also have to be migrated for the new major. Upgrade Assistant's system index step checks status with `GET _migration/system_features` and migrates with `POST _migration/system_features`. If the Upgrade Assistant screen seems stuck, call this API directly to see which features are `MIGRATION_NEEDED`, `IN_PROGRESS` or `ERROR`.
- For data streams with backing indices created in 7.x, Upgrade Assistant uses the reindex data stream API (`POST _migration/reindex`). This API recreates indices on the new version with the same settings and mapping, so it is not for mapping changes ([04](../04-data-definitions/#when-you-need-to-change-a-type)).
- Remove archived settings left over from earlier upgrades ([Archived settings](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/archived-settings)).

For change requests and check scripts, get the same information through the API instead of the screen.

```console
# Elasticsearch deprecations. Resolve items with level critical before the upgrade
GET _migration/deprecations

# Readiness including Kibana. If readyForUpgrade is false, details shows how many issues remain
GET kbn:/api/upgrade_assistant/status
```

The `GET _migration/deprecations` response is split into `cluster_settings`, `node_settings`, `index_settings`, `data_streams`, `templates`, `ilm_policies` and `ml_settings`. The official documentation presents this API as the one Upgrade Assistant uses, and recommends the Upgrade Assistant screen for fixing issues ([Get deprecation information](https://www.elastic.co/docs/api/elasticsearch/operation/operation-migration-deprecations)). Use the API to record the state before and after the upgrade. Both requests were run on the 9.5.5 lab to check the response structure. The actual items on 8.19 were not checked.

### Clients

8.x Elasticsearch clients use REST API compatibility by default to talk to 9.x. It is a temporary compatibility mode for the upgrade period and does not guarantee the same behavior, so upgrade clients to 9.x after the upgrade too.

### Also check

| Item | What to check |
| --- | --- |
| Plugins | Whether plugins exist for the target version ([07](../07-cluster-config/#plugins)) |
| Kibana memory | For Platinum and Enterprise, give Kibana instances at least 2GB before 9.x. Without it, features such as detection rules, reporting, workflows and Agent Builder can stop |
| Monitoring cluster | Upgrade it before the production cluster. It must be on the same or a newer version than the clusters it monitors |
| Remote clusters | Cross-cluster search: 9.x can only search the previous minor, the same version, or a newer minor of the same major. 8.19 can search any 9.x remote, but 9.x cannot search an 8.19 remote, so upgrade the remote clusters first and the cluster that runs the search last ([CCS supported configurations](https://www.elastic.co/docs/explore-analyze/cross-cluster-search#ccs-supported-configurations)). CCR: the follower must be on the same or a newer version |
| ML jobs | To reduce load during the upgrade, close them and reopen afterward (optional) |
| Managed assets | No modified managed templates, pipelines or ILM policies, and whether you are affected by the policy name change in 9.3 ([03](../03-managed-assets/#checks-before-upgrading)). If you are going to 9.6 or later, whether the lifecycle switch for metrics data streams applies ([03](../03-managed-assets/#when-upgrades-change-definitions)) |
| Integrations | Integrations that upgrade automatically, and index mode changes |
| Kibana disk | Free space of at least twice the size of `.kibana` and `.kibana_task_manager` |

### Known issues in 9.x

Some entries on the known issues page are listed for many versions from 9.0.0 to 9.6.0. These three matter most when coming from 8.x ([Elasticsearch known issues](https://www.elastic.co/docs/release-notes/elasticsearch/known-issues)).

- **`simple_pattern` tokenizer**: if the regex does not compile to a DFA (Deterministic Finite Automaton), the tokenizer cannot be created on 9.x. Indices that use it cannot open their shards on 9.x nodes. During a rolling upgrade, their replicas do not allocate on upgraded nodes, and once every node is on 9.x the primaries cannot open either. Simple patterns such as `[a-z]+` and `foo|bar` are fine, while patterns such as `ab|ac` fail. `simple_pattern_split` is not affected. The defect came with the Lucene 10 upgrade in 9.0.0. The fix (#164859) is in the 9.5.7 release notes, and it is not in any 9.4.x release notes up to 9.4.10. The known issues page also lists the problem under 9.6.0 and names 9.5.7, 9.6.1 and 9.7.0 as the fixed versions. As of December 14, 2026, there are no 9.6.1 release notes yet. However, the source at the Elasticsearch v9.6.0 tag (`SimplePatternTokenizerFactory.java`) already has the same fix, which turns the pattern into a DFA itself, and on Elastic Cloud Hosted 9.6.0 both patterns from the documentation (`ab|ac` and the date pattern) worked with `_analyze` and with index creation. If you use this tokenizer on 9.5.x, target 9.5.7 or later. 9.6.0 works according to the source and my test, but the documentation does not list it as a fixed version, so if you upgrade to 9.6.0, run `_analyze` with your real patterns first. Before upgrading, find `simple_pattern` tokenizers and their patterns in the analysis section of your index settings.
- **`term` filter with an expensive clause**: in a bool query, when the value of a `term` filter is missing from a segment but sorts between values that are present, 9.x no longer skips the other required clauses for that segment. With an expensive sibling such as a `wildcard` with a leading wildcard or a `query_string`, searches can be much slower than on 8.19. A `terms` query with a single value skips the segment as 8.19 did. This defect also came with the Lucene 10 upgrade. When you compare representative query latency in the rehearsal, include queries of this shape.
- **Cluster state encryption password**: listed from 9.5.0. Once the encryption key exists, a node without the password (`cluster.state.encryption.active_password_id` and the matching `cluster.state.encryption.password.<id>`) cannot write cluster state to disk. Running `POST _nodes/reload_secure_settings` before every node's keystore has the password can cause it. The error message contains `cannot wrap PEK for disk`.

### Rehearsal

Run the upgrade through to the end in the test environment, on the same path. Record the time for each step, the warnings that came up and how they were resolved. That record becomes the steps and estimated times in the production change plan. Rollback alternatives also have to be run once in the rehearsal before you can really rely on them.

## Component order

```mermaid
flowchart TB
  M["Monitoring cluster<br/>remote clusters"] --> E["Elasticsearch<br/>frozen, cold, warm, hot, other data,<br/>nodes that are neither data nor master, then master-eligible"]
  E --> K["Kibana<br/>stop all instances, then start them together"]
  K --> A["APM"]
  A --> F["Agents running Fleet Server"]
  F --> G["Agent, Beats, Logstash"]
  G --> C["Application clients"]
```

Upgrade Elasticsearch nodes one at a time, in order of node role group. Data nodes first, in tier order (frozen, cold, warm, hot, other data), then nodes that are neither data nor master (ml, ingest, coordinating, transform, remote_cluster_client), and master-eligible nodes last. Nodes on the new version can join a cluster with an old-version master, but old-version nodes may not be able to join a cluster with a new-version master. If you break the order, errors such as `cannot allocate replica shard to a node with version [x] since this is older than the primary version [y]` can continue until the upgrade is finished ([Nodes upgrade order](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch#upgrade-order)).

Upgrade Kibana after Elasticsearch, to the same version. It does not support rolling upgrades, so stop every old-version instance and then start the new version ([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)).

Upgrade ingest components in the order Agent, Beats, Logstash, custom clients, and for Fleet-managed Agents, upgrade the Agents running Fleet Server first ([Upgrade ingest components](https://www.elastic.co/docs/deploy-manage/upgrade/ingest-components)). 8.19 Agent, Beats and Logstash are compatible with every 9.x Elasticsearch, so the ingest layer can be upgraded later, at a comfortable pace after Elasticsearch.

## On the day

1. Turn on a maintenance window before the work starts ([02](../02-change-process/#suppressing-alerts)).
2. Run the pre-checks (green, no recoveries in progress, free disk).
3. Take the dedicated pre-upgrade snapshot and confirm it succeeded.
4. If the ingest layer has a queue, record the offsets.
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

Everything changed in Kibana after the upgrade is lost by the rollback. To get the Fleet screens back to where they were too, you may also need the `fleet` and `security` feature states ([Restore a feature state](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore/restore-snapshot#restore-feature-state)).

Restoring an 8.x snapshot directly into a 9.x cluster is not a shortcut around the upgrade path. If the Kibana system indices were last written by a version older than 8.18.0, 9.x Kibana does not start the migration and reports an error. In that case, restore to an 8.19 cluster first, start Kibana there to finish the migration, then take a new snapshot and move it ([Kibana compatibility](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore#kib-compatibility)).

## Watching after the upgrade

- The observation period lasts until rare jobs such as weekly batches and month-end aggregation have run once, usually 1 to 2 weeks.
- Compare representative query latency, indexing throughput, merge time and heap usage patterns with the baseline from before the upgrade.
- Look for new mapping conflicts in the failure store and collector errors.
- Keep collecting the deprecation log for the next major. Fixing things now makes the next upgrade lighter.
- When the observation period ends, decide whether to keep the pre-upgrade snapshot, and record the results in the plan.

## Choosing a patch version

The default is the latest patch of the target minor. But if the latest patch has only just come out, check the known issues first. There have been real cases where a particular patch had a serious problem and the advice was to go straight to the next patch. The criteria for choosing a version are in [choosing a version in 09](../09-security-advisory/#choosing-which-version-to-go-to).

## ECH, ECE and ECK

| Deployment | Differences |
| --- | --- |
| ECH | Changing the version in the console or API makes the platform replace nodes in order. Take one more manual snapshot before the upgrade besides `cloud-snapshot-policy`. Upgrade Assistant and deprecation checks are needed just the same |
| ECE | Upgrading the platform itself (ECE) and upgrading deployments are separate. Check first that ECE supports the target Stack version |
| ECK | Changing `version` in the manifest makes the operator apply it in a rolling fashion. Check first that the operator version supports the target Stack version |

## Upgrading a restored 8.19.10 node to 9.6.0

On each of two fresh volume pairs we snapshotted 12 documents and Kibana feature state. We deleted the Data View, stopped Kibana and deleted the index. Restore on 8.19.10 took 0.50 / 0.61 s with 11/11 successful shards each time. After upgrading on the same data volume, the cluster UUID, sequence 0–11 and `fixture*` Data View matched.

From each 9.6.0 container launch, Elasticsearch reached the health check in 12.22 / 10.83 s and Kibana reached available in 16.16 / 12.96 s. A pilot create-index request exceeded 45 seconds. We stopped competing experiments and raised the timeout to 120 seconds, so the cause remains uncertain. For gaps or delays inspect shard recovery and saved object migration logs. This single-node rehearsal with security disabled does not measure production downtime, rolling upgrades or a return to the old version after upgrading.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [major1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major1.json) · [major2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major2.json) · [major-timeout.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/major-timeout.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Rehearse the return path before upgrading.**

Reinstalling an older binary is unsupported. Restore a pre-upgrade snapshot to a compatible cluster and postpone the cutover if a representative business query fails.

</aside>

| Decision | Guide |
| --- | --- |
| Rollback plan | There is no downgrade. The default is a pre-upgrade snapshot restore plus reprocessing from the source. Without a queue, consider a parallel cluster or a Logstash copy |
| Upgrade snapshot | Separate from SLM, including the `kibana`, `security` and `fleet` feature states. Keep it until the observation period ends |
| Path | Through the latest 8.19 patch to 9.x. Resolve every critical item in the Upgrade Assistant |
| Rehearsal | All the way through in staging, including one run of the rollback alternative |
| Order | Data nodes (by tier), other nodes, master-eligible nodes, Kibana (all instances stopped), ingest components |
| Mixed versions | Only while the upgrade is running |
| Observation | One to two weeks, until rare jobs have run once. Compare with the pre-upgrade baseline |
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
