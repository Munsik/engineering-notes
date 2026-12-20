---
title: "Moving Kibana saved objects and rules between environments"
description: "Check version compatibility and referenced IDs before import. Run each rule with its target credentials and connector to verify delivery."
translatedFrom: 629662bd0b586f6068ad899627f2aff9e7dc7238
sidebar:
  label: 05. Kibana objects
  order: 5
---

The dashboard opens in the production space, but a test order brings no notification to the on-call engineer. The deployment log says “import successful.” Will importing the file again update the existing object? Where can you check whether the rule read the data and sent a notification?

:::note[Scope]
- On 2026-12-21 we tested [saved object](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) imports in an [isolated](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/README.md) self-managed Elasticsearch and Kibana 9.6.0 Basic deployment. Spaces organize objects within a Kibana deployment.
- [Managing dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) is generally available from Stack 9.5. This test uses the existing data views API and saved object export and import. Elastic recommends the v2 API for [complete data view definitions as code](https://www.elastic.co/docs/api/kibana/group/endpoint-data-views). Rule execution and external delivery are pre-cutover checks outside this test.
:::

[Key takeaway](#key-takeaway)

## Why a matching name can leave a broken reference

A data view specifies which indices to query. In the example below, `Web logs` is the name and `logs-web-prod` is the ID. When a dashboard references a saved data view, look up the **referenced ID** in the destination. An [inline ES|QL panel](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) that names indices directly can query them without that data view. The [next article](../06-dashboards-as-code/) covers deploying the dashboard definition.

![The custom data view ID in advanced settings is logs-web-prod.](../../../../assets/change/data-view-custom-id.jpg)

| What moves | What to prepare and verify |
| --- | --- |
| Saved objects | [Export](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) individual `objects` or select by `type`. To follow references, change `includeReferencesDeep` from its default of `false` to `true`. |
| Custom Elastic Security detection rules | A [rule export](https://www.elastic.co/docs/api/kibana/operation/operation-exportrules) carries only the ID of a referenced data view. [Share that view](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules) across spaces or provision a matching ID in a separate deployment. You can also select the destination view in the rule after import. |

Both files use newline-delimited JSON (NDJSON), one JSON object per line. Use the corresponding import API for each. Keep the saved object file intact, including `coreMigrationVersion` and `typeMigrationVersion`. [Supported destinations](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) are the same version, a newer minor within the same major, or the next major. You cannot import into an older version to roll back.

## How Kibana chooses the overwrite target

When [checking for existing objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects), Kibana looks in the destination for a matching ID first, then a shared `origin`. If neither matches and another space holds the ID, Kibana assigns a fresh ID and preserves the origin. Otherwise it uses the original ID. Open any links pasted into dashboard text because an ID change can break them.

![Check for existing objects and Automatically overwrite conflicts are selected.](../../../../assets/change/saved-objects-import-options.jpg)

- [File import](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) defaults both `overwrite` and `createNewCopies` to `false`. Use `overwrite=true` to update an existing destination or `createNewCopies=true` for independent copies. The latter regenerates IDs and resets the origin. It cannot be combined with `overwrite` or `compatibilityMode`.
- [Copying between spaces](https://www.elastic.co/docs/api/kibana/operation/operation-post-spaces-copy-saved-objects) requires the `copySavedObjectsToSpaces` privilege and defaults `createNewCopies` to `true`. The [update example](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/kibana-objects/kibana-objects.console) sets it to `false` and enables `overwrite`. Check the actual destination ID before reusing a source link.

Stop the deployment if the [import response](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) shows `success: false` or errors. Investigate missing objects on `missing_references`. On success, compare `destinationId` in `successResults` (or the object ID when absent) with the [data views in the destination](https://www.elastic.co/docs/api/kibana/operation/operation-getalldataviewsdefault). Omitting `/s/{space_id}` queries the default space.

<span id="what-survives-a-second-import"></span>

## Objects retained after a second import

The [Hosted 9.5.5 notes](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/README.md) retain only a summary of a new ID on a cross-space copy. A separate 9.6.0 shell test imported `replay-events-*` twice in each of two fresh space pairs. The first imports took 932.08 / 929.18 ms (absolute difference 2.90 ms) and the second took 923.04 / 969.59 ms (46.55 ms). All four reads found one matching title, but the logs omitted the destination IDs. These timings cover the entire script, so we drew no conclusions about server speed.

The pilot reported 0 objects exported and 1 imported. With no final newline, `wc -l` returns 0 even for a single record. The [revised script](https://github.com/Munsik/engineering-notes/tree/main/labs/change/kibana-objects) counts JSON objects.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json)

### Does importing the same file twice preserve the ID?

In [two new isolated trials](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/run.py) we created the `order-view` data view in the source space. In each trial we imported [the same file from the first trial](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/sample.ndjson) twice into each of two empty destination spaces and listed all destination IDs after each import. All eight requests returned `successCount=1`. This counts **successes in that request**. The table shows how many data views remained in each space after the first and second imports.

| Import option | [Trial 1](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run1.jsonl) object count | [Trial 2](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run2.jsonl) object count | Second destination ID |
| --- | --- | --- | --- |
| `overwrite=true` | 1 view → 1 view | 1 view → 1 view | Reused the first destination ID |
| `createNewCopies=true` | 1 view → 2 views | 1 view → 2 views | Kept both copies under distinct IDs |

The second independent copy added one more data view, bringing the total to two. With both options, the first destination ID differed from the source ID `order-view`. Overwrite preserved the first **destination** ID. The final count differed by zero between trials for each option. The [ID check](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/check.py) distinguishes copies with identical titles. We ran no rules and sent no notifications in this experiment.

[Go to the key takeaway](#key-takeaway)

## Rules and API keys

A data view can exist even when the rule lacks access to the data. When you create or edit a [Kibana alerting rule](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/alerting-setup), its API key captures your privileges at that point. If results change after a production edit, check who made it and whether they can read the target indices.

For [Elastic Security detection rules](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule), distinguish the stable `rule_id` you can assign at creation from the generated `id`. When an [API-key-authenticated import](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) creates or updates a rule, it assigns the caller’s key. Deleting that key or deactivating the user can stop the affected rule.

**Will re-importing the file replace the execution key?** When [overwriting detection rules with a matching `rule_id`](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules), Stack 9.5.0 through 9.5.5 updated every match. Since 9.5.6, an unchanged rule, including its enabled state, counts as a successful import but keeps its key and owner. In 9.6.0, use the rule’s API key update action under an account with the intended privileges, then inspect the execution history.

![The rule history shows an authentication failure and no triggered actions.](../../../../assets/change/rule-execution-error.jpg)

## Connectors and encryption keys

A connector identifies the service that receives a notification. A [detection rule export](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) includes actions and connectors but omits connector credentials. Supply missing credentials at the destination. Transfer value lists used by exceptions separately.

| Destination check | Decision |
| --- | --- |
| [Privileges](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) | Importing a detection rule with actions requires at least Read for Actions and Connectors. Adding or overwriting connectors requires All. |
| [Self-managed Basic](https://www.elastic.co/subscriptions) and [Hosted Standard](https://www.elastic.co/subscriptions/cloud) | Both include Spaces and the Server Log and Index connectors. Neither includes the [webhook](https://www.elastic.co/docs/reference/kibana/connectors-kibana/webhook-action-type) listed under Connectors (Actions). Check the destination subscription. |
| [Test destination](https://www.elastic.co/docs/reference/kibana/connectors-kibana/index-action-type) | With the Index connector, check for a document in a test index. Verify delivery to the on-call engineer separately at the intended destination. |

For file-managed connectors on self-managed Kibana, define the connector ID and type-specific settings under [`xpack.actions.preconfigured` in `kibana.yml`](https://www.elastic.co/docs/reference/kibana/configuration-reference/alerting-settings) and keep credentials in the Kibana keystore. Before deployment, check that the ID points to the intended destination.

On self-managed deployments, distinguish the [saved object encryption key](https://www.elastic.co/docs/deploy-manage/security/secure-saved-objects) from the API key used to run a rule. Match `xpack.encryptedSavedObjects.encryptionKey` and the old key list across [Kibana instances](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-load-balance-traffic) in the same deployment. During rotation, retain the previous key in `xpack.encryptedSavedObjects.keyRotation.decryptionOnlyKeys`. Re-encrypt existing objects and check whether any still need that key before removing it. Keep key material out of Git.

## Tracing a missing on-call notification

1. Record the test order’s timestamp and ID. Check the space, data view and time window the rule searched. If [execution failed](https://www.elastic.co/docs/troubleshoot/kibana/alerts), start with `alerting` entries and authentication errors in the Kibana log.
2. If an alert fired but no action ran, check the [action conditions and frequency](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/create-manage-rules). For a failed action, look for the connector ID and error in the `actions` log. The isolated test had no external network access, so we could not test delivery.

[Can view on the dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/sharing) restricts editing and deletion by space users. They can still duplicate it, and the owner or a Kibana administrator can change the setting. It tells you nothing about the rule’s execution privileges.

![Dashboard sharing set to Can view for users in the default space.](../../../../assets/change/dashboard-access-mode.jpg)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the migration open until the on-call engineer receives the test notification.**

Match the action result and connector ID in the execution log to the intended on-call destination. After the fix, repeat the test and verify receipt.

</aside>
