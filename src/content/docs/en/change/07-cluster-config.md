---
title: "Elasticsearch node changes and rolling restart checks"
description: "Before removing a node, check that the remaining nodes can elect a master and take the shards. Verify cluster health between steps."
translatedFrom: 1222f4e2c3bd55ba314660cd3523a21c44de091f
sidebar:
  label: 07. Cluster configuration
  order: 7
---

The first node rejoins after a certificate rotation. Can you stop the second one? Check whether the remaining nodes can elect a master and which shard copies will still be available.

:::note[Scope]
- Elasticsearch 9.5.x, self-managed. The official documentation was rechecked in November 2026.
- On ECH and ECE, the platform manages node replacement, restarts, certificates and the JDK. On ECK, the operator applies manifest changes in a rolling fashion.
- The commands are in [`labs/change/cluster-config.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/cluster-config.console).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. Because the lab is shared, requests that change cluster settings were sent with `null` instead of a value, to check only that the setting names are accepted. Voting configuration exclusions were not run.
:::

[Key takeaway](#key-takeaway)

## Impact by change

| Change | Restart needed | Risk | Section to read first |
| --- | --- | --- | --- |
| Static settings in `elasticsearch.yml` | Each node | Low to medium | [Rolling restart](#rolling-restart) |
| Adding nodes | Only the new nodes | Low. Load from moving shards | [Adding and removing nodes](#adding-and-removing-nodes) |
| Removing a data node | None | Medium. Disk on the remaining nodes | [Adding and removing nodes](#adding-and-removing-nodes) |
| Replacing master-eligible nodes | The replaced nodes | High. Keeping a majority | [Replacing master-eligible nodes](#replacing-master-eligible-nodes) |
| Changing node roles | That node | Medium | [Changing node roles](#changing-node-roles) |
| Replacing TLS certificates | Recommended | High. New TLS connections can fail | [Replacing TLS certificates](#replacing-tls-certificates) |
| Renewing the license | None | Features restricted at expiry | [Licenses](#licenses) |
| JDK, OS, kernel | Each node | Medium | [JDK and OS](#jdk-and-os) |
| Plugins | Each node | Nodes fail to start on a version mismatch | [Plugins](#plugins) |
| Dynamic cluster settings | None | Takes effect immediately | [Dynamic cluster settings](#dynamic-cluster-settings) |
| Roles, role mappings, API keys | None | Takes effect immediately. Access can be lost | [Security configuration](#security-configuration) |
| Replacing the snapshot repository | Depends on the settings | A gap in backups | [Replacing the snapshot repository](#replacing-the-snapshot-repository) |

## Rolling restart

For work that needs node restarts, such as settings changes and JDK and OS patches, follow the official rolling restart procedure. The procedure and recovery speed settings are in [rolling restart in Operations 08](../../operations/08-recoverability/#rolling-restart). In short: stop replica allocation during the restart to avoid unnecessary shard moves, turn allocation back on when the node returns, confirm green, and move to the next node.

```console
# Before the restart: allocate primaries only
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": "primaries" } }

# After the node restarts: back to the default
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.enable": null } }

GET _cluster/health?wait_for_status=green&timeout=30m
```

Forgetting to set `cluster.routing.allocation.enable` back is common. When the work is done, check with `GET _cluster/settings?flat_settings=true` that no temporary settings are left.

The node shutdown API (`PUT _nodes/<id>/shutdown`) is for orchestrators such as ECE, ECH and ECK. Its visibility in the Elasticsearch REST API spec is private, and it is not an API users call directly on self-managed clusters. On self-managed, use the procedure above and the allocation filtering below.

**Verify the rollback.** I applied the setting on local 9.6.0 after the earlier ECH check had only validated its name. When the second data node rejoined, one replica stayed unassigned under `primaries`. No override existed before the experiment. Clearing it with `null` restored green and zero unassigned copies in both runs. Restore the previous value if there was an override. Record the settings acknowledgement separately from [recovery](../../operations/08-recoverability/). [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

## Adding and removing nodes

When you add a node, Elasticsearch moves shards to it to balance the cluster. Moving a lot of data puts heavy load on the network and disks, so keep recovery speed settings low during business hours.

When removing a data node, empty its shards first.

```console
# 1. Tell the cluster to move shards off the target node
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": "data-hot-05" } }

# 2. Check until the target node has 0 shards
GET _cat/allocation/data-hot-05?v
GET _cat/shards?v&h=index,shard,prirep,state,node&s=node | grep data-hot-05

# 3. Stop the node, then clear the exclude
PUT _cluster/settings
{ "persistent": { "cluster.routing.allocation.exclude._name": null } }
```

Before removing a node, list eligible destinations for each shard by tier and zone. The [disk allocator](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/cluster-level-shard-allocation-routing-settings) defaults to a low watermark of 85% used with a cap on required free space. If one candidate exceeds the threshold, another can take the shard. If all exceed it, relocation stalls. Exclude destinations that would cross the high watermark after the move and [check capacity](../../operations/04-disk-full/) for replicas too.

## Replacing master-eligible nodes

Master-eligible nodes elect the master by majority. Losing two out of three at the same time means no master can be elected.

- Replace one at a time. Add the new node first, confirm it has joined the cluster, then remove the old one.
- If you need to remove half or more of the master-eligible nodes at once, exclude them from the voting configuration first with the voting configuration exclusions API. After the excluded nodes are actually gone, clear the exclusions.

```console
POST _cluster/voting_config_exclusions?node_names=master-01,master-02
# After removing the nodes
DELETE _cluster/voting_config_exclusions
```

Voting configuration exclusions are for cases like moving data centers and having to swap two of three master-eligible nodes for new hardware on the same day, or knowing in advance that two master-eligible nodes will be gone for good after a failure and taking them out of voting beforehand. A normal one-at-a-time replacement does not need them. Elasticsearch adjusts the voting configuration automatically.

See the current voting configuration with `GET _cluster/state?filter_path=metadata.cluster_coordination`. Master changes happen during the replacement, so also watch the signals in [Operations 07](../../operations/07-unstable-cluster/#when-the-master-changes-often).

## Changing node roles

`node.roles` lives in `elasticsearch.yml`, so a restart is needed to change it. The case to be careful with is removing the data role. A node without the data role will not start if shard data is still on it. Before removing the role, empty the shards the same way as in [removing nodes](#adding-and-removing-nodes), and if leftover data has to be cleaned up, use the `elasticsearch-node repurpose` tool.

When creating a new tier (for example, adding warm), add the nodes first and turn on the ILM phase that moves data to that tier afterward. In the reverse order, ILM has nowhere to move indices and they get stuck in the phase.

## Replacing TLS certificates

If a peer rejects an expired transport certificate, a node can fail to rejoin. An expired HTTP certificate can block new connections from Kibana, Elastic Agent or an application. [Replacing files in place](https://www.elastic.co/docs/deploy-manage/security/updating-certificates) leaves existing connections open. Test a fresh connection on each affected path before declaring success.

Check expiry dates in advance through the API. Putting `expiry` from the result into regular checks or an alert lets you know before they expire. The response is an array, so use plain field names in `filter_path` without `*.`. Writing `*.path` returns an empty response (9.5.5 lab run).

```console
GET _ssl/certificates?filter_path=path,subject_dn,expiry
```

![Part of the `GET _ssl/certificates` output. Each certificate has an `expiry`, so putting this value into regular checks tells you before a certificate expires.](../../../../assets/change/ssl-certificates-expiry.jpg)

The replacement procedure depends on whether you sign with the same CA or change the CA itself ([Updating certificates](https://www.elastic.co/docs/deploy-manage/security/updating-certificates)).

| Case | Procedure in short |
| --- | --- |
| Same CA | Replace the certificate and key files on each node under the same file names, and Elasticsearch reloads the files and uses the new certificate. A restart is not required, but restarting each node is recommended to force new TLS connections |
| The keystore password changes too | The password is in secure settings, so a rolling restart is needed. Give the new keystore a different file name so it is not reloaded before the restart |
| Changing the CA | First add the new CA to the trust list of every node and client, then replace the certificates, and finally remove the old CA from the trust list. Each step needs a rolling restart |

In our lab, two calls to [`GET _ssl/certificates`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates) reached different nodes. Where direct access is available, check each node against the identity you expect for that node. A keystore can include unused certificates. Certificates from the default Java SSL context can be absent. Check the certificate actually presented to the client as well. Follow the procedure for the [same CA](https://www.elastic.co/docs/deploy-manage/security/same-ca) or a [different CA](https://www.elastic.co/docs/deploy-manage/security/different-ca).

Looking only at Elasticsearch certificates is not enough. Kibana's Elasticsearch connection settings, Fleet Server and Agent, Logstash outputs, Beats and applications' trust settings are all affected by the same CA change. A CA change starts with a list of clients.

## Licenses

On a self-managed cluster, check `expiry_date` when present in [`GET _license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-get). We schedule a reminder about 30 days in advance. Before applying a renewal with [`PUT _license`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-license-post), compare the [features covered by each subscription](https://www.elastic.co/subscriptions). If the response asks you to acknowledge lost features, review the impact before resubmitting with `acknowledge=true`. Then verify `status` and `type` in `GET _license`.

## JDK and OS

Elasticsearch ships with a bundled OpenJDK, and the official documentation strongly recommends using this bundled JVM in every installation. The bundled JVM is treated like any other Elasticsearch dependency, so Elastic takes care of updates and security fixes ([Installing Elasticsearch](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)). With the bundled JVM, a JDK patch is the same job as an Elasticsearch patch upgrade. If you use a separate JDK through `ES_JAVA_HOME`, patching that JDK and checking compatibility is up to you.

After changing the OS or kernel, check that the OS settings Elasticsearch requires (`vm.max_map_count`, file handles, memory locking, swap) are still in place. In production mode, the bootstrap checks catch wrong settings and refuse to start the node ([Operations 03](../../operations/03-node-failure-triage/)).

## Plugins

Plugins must match the Elasticsearch version exactly. Even for a patch upgrade, the node only starts once the plugin is reinstalled at the same version. In environments that use plugins, keep plugin files per version and include replacing plugins in the upgrade procedure. If a plugin for the matching version is not out yet, that plugin is effectively blocking the upgrade, so check it first when planning the upgrade ([Prepare to upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/prepare-to-upgrade)).

## Dynamic cluster settings

Cluster settings changed through the API take effect immediately. For change management:

- Prefer `persistent` when changing dynamic settings through the [cluster settings API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings). A `transient` setting resets after a cluster restart and can also disappear unexpectedly during instability.
- To remove a value, set it to `null`. It goes back to the default.
- Settings take precedence in the order transient, persistent, `elasticsearch.yml`, default. If an edit to `elasticsearch.yml` does not take effect, check whether the same setting is set as persistent.
- See every value you changed with `GET _cluster/settings?flat_settings=true`, and add `include_defaults=true` to include defaults. `include_defaults` is for checking a setting's current value. For example, before deciding whether to change recovery speed, check whether the current `indices.recovery.max_bytes_per_sec` is the default or a value changed in `elasticsearch.yml`. The response is long, so pick the settings you need with `filter_path`.
- For settings changed during an incident (recovery speed, allocation limits and so on), record reverting them after the incident in the [incident response](../../operations/10-incident-runbook/) log.

Keep these settings in Git as request files too, and change them through PRs. Then [drift checks in 01](../01-change-map/#checking-for-drift) can compare the original with what is actually set.

## Security configuration

Roles, role mappings, API keys and service account tokens take effect as soon as they change. Get one wrong and users and collectors lose access right away.

- Before changing a role, find the users, role mappings and API keys that use it. A REST API key works with a point-in-time snapshot of its creator's privileges ([Create an API key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key)). Changing the creator's role does not change keys that already exist, so to narrow a key you have to create it again. The same applies to keys Kibana creates for rules and workflows ([Security and access control 04](../../access/04-api-keys/#when-the-owner-changes)).
- Check when API keys expire. Look for authentication failures in collector and deployment logs after rotation.

```console
GET _security/api_key?active_only=true&filter_path=api_keys.name,api_keys.expiration,api_keys.username
```

- When changing the settings or certificates of external authentication (SAML, OIDC, LDAP), keep a way in through the built-in `elastic` user or another realm. What to do when nobody can log in is in [Operations 10](../../operations/10-incident-runbook/#when-nobody-can-log-in).

## Replacing the snapshot repository

To move the repository to new storage:

1. Register the new repository and verify it with the repository analysis API. This API puts load on the repository to check that it behaves the way Elasticsearch requires (read consistency, concurrent writes and so on).
2. Point the SLM policy at the new repository and check that the first snapshot succeeds.
3. Register the old repository again with `readonly: true` and keep it for restores. Remove it once the retention period has passed.

```console
POST _snapshot/new-repo/_analyze?blob_count=100&max_blob_size=10mb&timeout=300s
```

Use repository analysis when using S3-compatible storage or a NAS as a snapshot repository for the first time, after changing storage firmware or gateways, and when snapshots occasionally fail for unknown reasons. The official documentation says some storage that claims S3 compatibility does not behave the way Elasticsearch requires. The analysis puts real read and write load on the repository, so avoid business hours, and for a production repository run it when no snapshots are running. Start with small `blob_count` and `max_blob_size` values and increase them.

Registering the same repository as writable on two clusters at the same time can corrupt it. If another cluster needs to read it, register it with `readonly: true`. For a repository used by searchable snapshots, deleting the old repository loses the frozen data ([Data 05](../../data/05-tiers-and-retention/)). Before replacing it, check which repository your searchable snapshot indices use.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Recheck election capacity and shard placement before taking the next node out of service.**

Shards may still be moving after a replacement. Pause if the remaining voters or disk capacity are insufficient and confirm recovery before resuming.

</aside>

| Decision | Guide |
| --- | --- |
| Static settings, patches | Rolling restart. Afterwards, check that no temporary settings (`allocation.enable` and so on) are left |
| Removing a data node | Drain shards first with allocation exclude. Check that the remaining nodes stay under the low watermark |
| Replacing master-eligible nodes | Add the new node first and replace one at a time. Use voting configuration exclusions only when removing half or more at once |
| Changing node roles | Drain shards before removing the data role. For a new tier, add the nodes first and enable the ILM phase later |
| TLS certificates | Check expiry regularly on every node with `_ssl/certificates`. A CA change starts with the list of clients |
| Dynamic cluster settings | `persistent` only. Remove with `null`. Keep request files in Git and change them through PRs |
| Security configuration | Takes effect immediately, so first find the users, role mappings and keys that use it. Recreate a key to narrow it |
| Replacing a snapshot repository | Check the new repository with repository analysis. Keep the old one registered as `readonly` |

## References

- [Rolling restart](https://www.elastic.co/docs/deploy-manage/maintenance/start-stop-services/full-cluster-restart-rolling-restart-procedures)
- [Updating certificates](https://www.elastic.co/docs/deploy-manage/security/updating-certificates)
- [Installing Elasticsearch (bundled JVM)](https://www.elastic.co/docs/deploy-manage/deploy/self-managed/installing-elasticsearch)
- [Voting configuration exclusions API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-post-voting-config-exclusions)
- [Repository analysis API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-snapshot-repository-analyze)
- [Get SSL certificates API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ssl-certificates)
