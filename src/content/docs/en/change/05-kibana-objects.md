---
title: "Moving Kibana saved objects and rules between environments"
description: "Check destination IDs and copy counts after a Kibana import. For on-call alerts, match the rule execution and action result to a test notification received at the intended destination."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Kibana objects
  order: 5
tags: [changes, access]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

The dashboard opens in the production space, but a test order brings no notification to the on-call engineer. The deployment log says “import successful.” Will importing the file again update the existing object? Where can you check whether the rule read the data and sent a notification?

:::note[Scope]
- On December 21, 2026, we tested [saved object](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) imports in an [isolated](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/README.md) self-managed Elasticsearch and Kibana 9.6.0 Basic environment. Spaces organize objects within one deployment. The object we moved was a single data view.
- On December 28, 2026, we checked the documentation against the archived results. [Managing dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) with the [dashboard API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards) is generally available from Stack 9.5. This test uses the existing data views API and saved object export and import. Elastic recommends the v2 API for [complete data view definitions as code](https://www.elastic.co/docs/api/kibana/group/endpoint-data-views). Rule execution and external delivery are pre-cutover checks outside this test.
:::

[Key takeaway](#key-takeaway)

## Why a matching name can leave a broken reference

A dashboard can open even when a rule cannot read its data. A data view specifies which indices to query. For example, a data view named `Web logs` can have the ID `logs-web-prod`. If a dashboard and a rule reference saved data views, check the **referenced ID** for each in the destination. An [inline ES|QL panel](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code) that names indices directly can work without the view. The [next article](../06-dashboards-as-code/) covers deploying dashboard definitions.

| What moves | What to prepare and verify |
| --- | --- |
| Saved objects | [Export](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export) individual `objects` or select by `type`. To follow references, change `includeReferencesDeep` from its default of `false` to `true`. |
| Custom Elastic Security detection rules | A [rule export](https://www.elastic.co/docs/api/kibana/operation/operation-exportrules) carries only the ID of a referenced data view. [Share the view](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules) across spaces in the same deployment or provision a matching ID in a separate deployment. You can also select the destination view in the rule after import. |

Both files use newline-delimited JSON (NDJSON), one object per line. Each has its own import API. Keep the saved object file intact, including `coreMigrationVersion` and `typeMigrationVersion`. [Supported destinations for saved objects](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) are the same version, a newer minor within the same major, or the next major. You cannot use the file to roll back to an older version.

## How Kibana chooses the overwrite target

When [checking for existing objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects), Kibana looks in the destination for a matching ID first, then a shared `origin`. If neither matches and another space holds the ID, Kibana assigns a fresh ID and preserves the origin. Otherwise it uses the original ID. Open any links pasted into dashboard text because an ID change can break them.

- [File import](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) defaults both `overwrite` and `createNewCopies` to `false`. Use `overwrite=true` to update an existing destination or `createNewCopies=true` for independent copies. The latter regenerates IDs and resets the origin. It cannot be combined with `overwrite` or `compatibilityMode`.
- [Copying between spaces](https://www.elastic.co/docs/api/kibana/operation/operation-post-spaces-copy-saved-objects) requires the `copySavedObjectsToSpaces` privilege and defaults `createNewCopies` to `true`. The [update example](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/kibana-objects/kibana-objects.console) sets it to `false` and enables `overwrite`. Check the actual destination ID before reusing a source link.

Pause deployment if the [import response](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import) shows `success: false` or errors. For `missing_references`, identify the missing objects. After a successful data view import, find its entry in `successResults`. Use its `destinationId` if present, otherwise its `id`. Confirm that ID appears among the [data views in the destination](https://www.elastic.co/docs/api/kibana/operation/operation-getalldataviewsdefault). Omitting `/s/{space_id}` queries the default space.

<span id="what-survives-a-second-import"></span>

## Objects retained after a second import

The [Hosted 9.5.5 record](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/README.md) from November 30 preserves only a summary of a new ID on a cross-space copy. A separate 9.6.0 shell test on December 18 imported `replay-events-*` twice in each of two fresh space pairs. Each of the four checks found one matching title. The records lack destination IDs, so the title cannot establish whether the first destination ID survived.

The first imports took 932.08 and 929.18 ms across the two runs (absolute difference 2.90 ms). The second imports took 923.04 and 969.59 ms (46.55 ms). These are whole-script times. They cannot establish server processing time or which import option is faster.

The pilot reported zero objects exported and one imported. A single record without a final newline can give `wc -l` a count of zero. Without the original pilot file we cannot confirm the cause. The [revised script](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/change/kibana-objects) counts JSON objects.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/replay/results/objects-pilot.json)

<span id="does-importing-the-same-file-twice-preserve-the-id"></span>

### Destination IDs after two imports of the same file

Each of the [two trials](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/run.py) on December 21 started with a fresh deployment. We created `order-view` in the source space without any indices or documents matching `orders-*`. Within each deployment we assigned one option to each of two empty destination spaces. In both trials we imported [the first trial’s export](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/sample.ndjson) twice into each space and listed every destination ID after each import.

All eight imports returned `successCount=1`. This counts **successes in that request**. The table shows how many data views remained in each destination after the first and second imports.

| Import option | [Trial 1](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run1.jsonl) object count | [Trial 2](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/raw/run2.jsonl) object count |
| --- | --- | --- |
| `overwrite=true` | 1 view → 1 view | 1 view → 1 view |
| `createNewCopies=true` | 1 view → 2 views | 1 view → 2 views |

For both options the first destination ID differed from `order-view`, which was already in use in the source space. The second overwrite reused the **first destination ID**. Importing a second independent copy left the first view in place and added another with a different ID. The two views had the same title. Final counts for each option matched across trials. The [ID comparison](https://github.com/Munsik/engineering-notes/blob/63574a4edfe8f6c0699cd9761e4ad517510ca99c/labs/change/import-identity/check.py) found each returned destination ID in the corresponding space’s list of views.

If the goal was to update one object but two views have the same title, pause deployment and check which ID the rule references. Authentication was disabled and the network isolated in this test. We did not test whether a rule could read the orders or whether the on-call engineer received a test notification.

[Key takeaway](#key-takeaway)

## Rules and API keys

A data view can exist even when the rule lacks access to the data. Identify the rule type before you investigate a permissions change.

- When you use the Stack UI to create or edit a [Kibana Classic Alerting rule](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/alerting-setup), its API key captures your privileges at that point. Check who last saved the rule and what they could read then.
- Editing a [Universal Alerting rule](https://www.elastic.co/docs/explore-analyze/alerting/esql/manage/authorization) leaves its key in place. Check who created the rule, last enabled it or last rotated its key. The last editor may be a different person.

For [Elastic Security detection rules](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule), distinguish the stable `rule_id` you can assign at creation from the generated `id`. When an [API-key-authenticated import](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) creates or updates a rule, it assigns the caller’s key. Deleting that key or deactivating the user can stop the affected rule.

The detection rule import response includes skipped rules in `success_count`. This field differs from `successCount` in the saved object example above. Check `created`, `updated` and `skipped` separately in `rules_summary`. When [overwriting detection rules with a matching `rule_id`](https://www.elastic.co/docs/solutions/security/detect-and-alert/manage-detection-rules), Stack 9.5.0 through 9.5.5 updated every match. Since 9.5.6, an unchanged rule, including its enabled state, counts as a successful import but keeps its key and owner. In 9.6.0, use the rule’s API key update action under an account with the intended privileges, then inspect the execution history.

If a rule failed authentication and no action ran, compare the failure time with the history of the associated key. Authentication failure alone cannot establish that the key was retired.

## Connectors and encryption keys

A connector identifies the service that receives a notification. A [detection rule export](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) includes actions and connectors but omits connector credentials. Supply missing credentials at the destination. Transfer value lists used by exceptions separately.

| Destination check | Decision |
| --- | --- |
| [Privileges](https://www.elastic.co/docs/api/kibana/operation/operation-importrules) | Importing a detection rule with actions requires at least Read for Actions and Connectors. Adding or overwriting connectors requires All. |
| [Self-managed Basic](https://www.elastic.co/subscriptions) and [Hosted Standard](https://www.elastic.co/subscriptions/cloud) | Both include Spaces and the Server Log and Index connectors. Neither includes the [webhook](https://www.elastic.co/docs/reference/kibana/connectors-kibana/webhook-action-type) listed under Connectors (Actions). Check the destination subscription. |
| [Test destination](https://www.elastic.co/docs/reference/kibana/connectors-kibana/index-action-type) | If the goal is an index write, check the document written by the Index connector. If the goal is to notify the on-call engineer, also verify receipt at the intended destination. |

For file-managed connectors on self-managed Kibana, define the connector ID and type-specific settings under [`xpack.actions.preconfigured` in `kibana.yml`](https://www.elastic.co/docs/reference/kibana/configuration-reference/alerting-settings) and keep credentials in the Kibana keystore. [Preconfigured connectors](https://www.elastic.co/docs/reference/kibana/connectors-kibana/pre-configured-connectors) are managed separately from saved objects. Kibana skips a preconfigured connector if a stored connector already has its ID. Check IDs and destinations before deployment. ECH does not allow additional preconfigured connectors.

On self-managed deployments, distinguish the [saved object encryption key](https://www.elastic.co/docs/deploy-manage/security/secure-saved-objects) from the API key used to run a rule. Match `xpack.encryptedSavedObjects.encryptionKey` and the old key list across [Kibana instances](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-load-balance-traffic) in the same deployment. During rotation, retain the previous key in `xpack.encryptedSavedObjects.keyRotation.decryptionOnlyKeys`. Re-encrypt existing objects and check whether any still need that key before removing it. Keep key material out of Git.

## Tracing a missing on-call notification

1. Use the test order’s time and ID to find the corresponding rule execution. Check the destination space, data view and search window for that order. If [rule execution failed](https://www.elastic.co/docs/troubleshoot/kibana/alerts), start with `alerting` entries and authentication errors in the Kibana log.
2. If an alert fired but no action ran, check for a maintenance window and review the [action conditions and frequency](https://www.elastic.co/docs/explore-analyze/alerts-cases/alerts/create-manage-rules). For a failed action, look for the connector ID and error in the `actions` log.
3. If the action succeeded, match its connector ID and destination to the receipt for the same test notification. Without a matching receipt, keep the migration open and check the delivery path.

[Can view on the dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/sharing) restricts editing and deletion by space users. They can still duplicate it, and the owner or a Kibana administrator can change the setting. It tells you nothing about the rule’s execution privileges.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the migration open until you can verify that the on-call engineer received the test notification.**

A successful import cannot tell you whether the rule ran. Find the run that read the test order. Check the action result, connector ID and configured destination for that alert.

An action can succeed without a confirmed receipt. Trace the delivery, correct any problem and use a fresh test order that meets the notification conditions. Match that alert to a receipt at the intended destination before signing off.

</aside>
