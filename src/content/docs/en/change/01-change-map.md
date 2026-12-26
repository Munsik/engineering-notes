---
title: "Planning Elastic Stack changes and rollback options"
description: "Identify the authoritative copy and recovery method for each layer, from the platform to Kibana objects. Test recovery before making irreversible changes."
translatedFrom: 2538d28b5288e247e25ab2fecf13a8849f77b16e
sidebar:
  label: 01. What changes
  order: 1
---

The order team switches to numeric codes. An engineer edits the index template in Git and the dashboard in production Kibana. Some panels go blank after a new index appears. Will redeploying yesterday’s commit restore both today’s index and the dashboard?

:::note[Scope and prerequisites]
Documentation checked December 21, 2026. The [new trials](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift) ran on self-managed Elasticsearch and Kibana 9.6.0 with a Basic license. Only a [summary](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/README.md) remains for the [earlier requests](https://github.com/Munsik/engineering-notes/blob/2ff7df14d84892cbf2714122cc04971ad44b6a99/labs/change/change-map.console) on Elastic Cloud Hosted 9.5.5. We cannot verify those response bodies or establish recovery from that record.
:::

[Key takeaway](#key-takeaway)

## Deciding the source of truth

Record where each approved definition lives and who will restore it. The person deploying the order template may not be the last person to edit the dashboard. Here is an example checklist for the two owners to complete together.

| Change | What to keep | What to verify after recovery |
| --- | --- | --- |
| Platform | Deployment versions and a [pre-upgrade snapshot](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) | Can a compatible environment read the required data and feature states? |
| Cluster configuration | Node configuration files and [dynamic settings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) | Does the effective value match the intended setting? |
| Data definitions | [Index template](https://www.elastic.co/docs/manage-data/data-store/templates) and its component templates | Are the [mappings](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-mapping) correct for indices created before and after the edit? |
| Kibana objects | Space and [export of the dashboard and data view](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) | Do the expected orders appear with the same time range and filters? |

If Git holds the approved copy, choose one deployment path per template, for example an [API request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) or the [Terraform index template resource](https://github.com/elastic/terraform-provider-elasticstack/blob/1c522ba18c0324ed3ec78fa7dc41cde911c122dd/docs/resources/elasticsearch_index_template.md). Reconcile emergency UI edits with the approved copy before the next release. For assets installed by Fleet, first check [who updates them and which customizations are supported](../03-managed-assets/). A template override technique may not apply to a dashboard.

## Checking for drift

Drift is a difference between the approved definition and the deployed one. Two comparisons can mislead you. Matching version labels can hide a changed definition, and a restored definition can still have a new modification time.

### When the version matches but the field type differs

The [template version](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template) is managed externally. Elasticsearch does not increment it for you. We kept `version` at 12 and `_meta.owner` at `lab`. We varied only the type of the order field `code` and [created one index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-create) at each step. [Run one](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl) produced the same results.

| Step | Index created | Type at creation | Type on that index after template restoration |
| --- | --- | --- | --- |
| Initial deployment | `review-start` | `keyword` | `keyword` |
| Edit | `review-edit` | `long` | `long` |
| Reapply original | `review-restore` | `keyword` | `keyword` |

In both runs, checking only version and owner missed the edit. Comparing the full [template responses](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) before the edit and after restoration showed one difference, `modified_date_millis`. Keep that timestamp for investigation. Decide whether the deployment matches by comparing managed fields such as index patterns and mappings.

The field on `review-edit` remained `long` both times. [Template updates do not affect existing indices](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template). If users need orders from that interval, include that index in your test query and plan a separate [migration of existing data](../04-data-definitions/) if necessary.

### Requests to compare in production

Replace the lab names below with your own. The [cluster settings API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-get-settings) omits defaults unless requested. `flat_settings=true` changes the presentation. [Transient settings take precedence over persistent settings, then elasticsearch.yml, then defaults](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-put-settings). A missing key does not mean the feature is off.

```console
GET _cluster/settings?flat_settings=true
GET _index_template/review
GET review-*/_mapping
```

The [template response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-get-index-template) wraps the name and definition in an `index_templates` array. To restore an earlier version, reapply the reviewed [PUT request body](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-put-index-template). Do not send the entire GET response back.

## How to check dashboard recovery

The [Saved Objects UI](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) includes associated data views by default when you export a dashboard. In the [export API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export), `includeReferencesDeep` defaults to `false`. Set it to `true` in automation to move referenced objects too. Keep the exported NDJSON intact.

### When an import returns 200 but fails

In the [isolated test](https://github.com/Munsik/engineering-notes/tree/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift), one dashboard referenced one data view. We varied only the export option and imported each file into a separate empty space. Every import returned HTTP 200 in [run one](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7e1aafe8c5001afbaaf66c930547f091596145d6/labs/change/definition-drift/raw/run2.jsonl).

| Export API option | Objects exported | Objects imported | Import result |
| --- | ---: | ---: | --- |
| Omit `includeReferencesDeep` | 1 | 0 | `success: false`, `missing_references` |
| `includeReferencesDeep: true` | 2 | 2 | `success: true` |

Omitting the option left out the data view and caused both imports to fail. Including references brought in both objects on both runs. The export count excludes the final summary line. The import count is `successCount` from the [import API](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import). For each option, the counts were identical across runs.

Even the default exports reported `missingRefCount` of zero both times. That number cannot establish whether references will resolve in the destination. Read `success` and `errors` in the import response. The fixture had no panels, so it did not establish whether order amounts displayed correctly.

### Before resuming the change

Check [import compatibility](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) first. You cannot import an export from a newer Kibana into an older version. In a test space, check the indices and time field selected by the data view. With the intended user’s permissions, compare order counts and totals against the source using the same time range and filters.

## Exceptions to check before rollback

| Change | Conditions and actions |
| --- | --- |
| [Self-managed Elasticsearch upgrade](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/elasticsearch) | Once a node runs the target release, do not downgrade its binaries. Mixed versions are supported only during a rolling upgrade. Rehearse [snapshot recovery](https://www.elastic.co/docs/deploy-manage/tools/snapshot-and-restore) on a separate compatible cluster beforehand and plan how to replay later writes. |
| [Failed self-managed Kibana migration](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana-roll-back) | Check compatibility between the earlier Kibana and the current Elasticsearch. Restore the `kibana` feature state from a pre-upgrade snapshot. Later changes may be lost. |
| [Fleet integration upgrade](https://www.elastic.co/docs/reference/fleet/roll-back-integration) | Rollback covers the previous package, related policies, configuration and assets. Verify recovery of previously processed orders separately. |

[Integration rollback](https://www.elastic.co/docs/reference/fleet/roll-back-integration) is generally available from Stack 9.3. In self-managed Kibana 9.6.0, the [rollback button](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/public/applications/integrations/sections/epm/screens/detail/settings/rollback_button.tsx) and [license check](https://github.com/elastic/kibana/blob/v9.6.0/x-pack/platform/plugins/shared/fleet/common/services/license.ts) require an active Enterprise entitlement. Access to Fleet alone is insufficient. The default window is seven days after the upgrade. Self-managed and Elastic Cloud Hosted deployments can change it with `xpack.fleet.integrationRollbackTTL`. You need access to every policy for that integration across all spaces.

[A missing previous version or installation outside the Elastic Package Registry](https://www.elastic.co/docs/reference/fleet/roll-back-integration) can disable the button. After rollback, automatic upgrades remain disabled until the next manual upgrade. The Basic lab did not exercise paid integration rollback or recovery from a version upgrade.

## Recording who changed what

The [self-managed subscription matrix](https://www.elastic.co/subscriptions) lists Elasticsearch and Kibana audit logging under Enterprise, legacy Platinum and discontinued Gold, outside Basic. The [two products have separate audit settings](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs). Before changing anything, verify that the relevant nodes and products are sending events to your log destination.

Group [Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) events by `request.id`. In [Kibana](https://www.elastic.co/docs/reference/kibana/kibana-audit-events), `saved_object_update` can have an `unknown` outcome. Authorization or an attempted save alone cannot establish that a change persisted. Match the timestamp, identity and object ID to the approved change, then read the deployed definition again.

## Designing CI/CD accounts

Give deployment automation a dedicated identity and separate privileges by task. For example, [`manage_index_templates`](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) covers index template management across the cluster. It does not restrict the caller to one template. Limit deployment targets through the release manifest and approval process too.

When you authenticate to the [detection rule patch API](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule) with an API key, the rule takes that key. Deleting the key or deactivating its user stops execution. Different privileges can also change behavior. Before retiring the old key, update a test rule with the new one and check that its next run finds the expected event.

## Summary

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Cluster settings alone cannot restore a Kibana dashboard.**

Export the dashboard and its data view as [Kibana saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects). Defer the change until a test import displays the expected data.

</aside>

Next, define the [change sequence and stop conditions](../02-change-process/).
