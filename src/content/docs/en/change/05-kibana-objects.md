---
title: "Moving Kibana saved objects and rules between environments"
description: "Check version compatibility and referenced IDs before import. Run each rule with its target credentials and connector to verify delivery."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 05. Kibana objects
  order: 5
---

The imported dashboard opens, but the rule shipped with it sends no notifications. Before importing again, check which references, execution privileges and connector settings made it to the target space. For versioning the dashboard itself, see [comparing deployed definitions](../06-dashboards-as-code/).

:::note[Scope]
- Kibana 9.5.x. The official documentation and Kibana API reference were rechecked in November 2026.
- The [Dashboards API](https://www.elastic.co/docs/api/kibana/group/endpoint-dashboards) and [Visualizations API](https://www.elastic.co/docs/api/kibana/group/endpoint-visualizations) were experimental in 9.4. Both became generally available with breaking changes in 9.5. Validate 9.4 payloads on the target version before deployment.
- Commands and export scripts are in [`labs/change/kibana-objects/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change/kibana-objects).
- Creating a data view, copying between spaces, and the export and import requests were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. The shell scripts were checked by calling the same APIs from the browser. At that time only syntax was checked. The 9.6.0 replay below runs the scripts directly.
- Follow-up on Kibana 9.6.0 (local) covered Data View export and repeated imports.
:::

[Key takeaway](#key-takeaway)

## How to manage each object type

| Object | How to keep it as code | Moving between environments | Notes |
| --- | --- | --- | --- |
| Dashboards | Dashboards API JSON (GA in 9.5), Terraform (tech preview) | Dashboards API `PUT` | [06](../06-dashboards-as-code/) |
| Library visualizations | Visualizations API JSON (GA in 9.5) | Visualizations API `PUT` | No need to manage separately if kept by value inside the dashboard |
| Data views | Data views API, Terraform | Create with a specified `id` | A custom data view ID can also be set in the UI |
| Discover sessions, tags, maps and so on | Saved objects export (NDJSON) | Saved objects import | Mind the version rules |
| Alerting rules | Alerting API, Terraform | Recreate through the API | An API key is attached to the rule |
| Connectors | Connectors API, Terraform, preconfigured connectors in `kibana.yml` | API or settings file | Secrets are encrypted with the encryption key |
| Detection rules, exceptions | Detection engine API (`rule_id`), the detection-rules repository, Terraform | Import by `rule_id` | Prebuilt rules are in [03](../03-managed-assets/#prebuilt-detection-rules) |
| SLOs | SLO API, Terraform | Recreate through the API | |
| Synthetic monitors | Synthetics projects (`push`), Terraform | `push` the project to each environment | |
| ML anomaly detection jobs | Elasticsearch ML API, job export and import in Kibana | API | Together with their datafeeds |
| Spaces | Spaces API, Terraform | API | |
| Kibana roles | Elasticsearch role API (including Kibana privileges), Terraform | API | |
| Fleet agent policies, integration policies, outputs | Fleet API, Terraform, Fleet preconfiguration in `kibana.yml` | API or settings file | |

Pick only one tool per object. If Terraform and an API script both manage the same rule, they overwrite each other's changes.

## Saved objects NDJSON rules

Objects without a dedicated as-code API move with saved objects export and import. There are rules to follow ([Import saved objects](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import), [Export saved objects](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export)).

- Import only works into the same version, a newer minor of the same major, or the next major. You cannot import into an older Kibana. If development runs a newer version than production, objects made in development cannot go into production.
- The official documentation says to treat export output as opaque data. Editing it by hand can cause unknown errors or data loss.
- Do not remove `coreMigrationVersion` and `typeMigrationVersion` from the export. If you strip these fields to shrink diffs when saving to Git, import can break in the next version.
- How many objects you can export at once is limited by `savedObjects.maxImportExportSize`.

There are three import options, and some combinations cannot be used together.

| Option | Behavior | When to use it |
| --- | --- | --- |
| `overwrite=true` | Overwrites when the same ID exists | Bringing a Discover session edited in a development space into production. The ID is the same, so production dashboards keep their references |
| `createNewCopies=true` | Generates new IDs and resets the origin | Giving each team a shared template dashboard to adapt for itself. When you need independent copies with no link to the original. Cannot be used with `overwrite` or `compatibilityMode` |
| `compatibilityMode=true` | Adjustments for compatibility between versions | Only when something goes wrong, for example objects do not open after importing a file exported from an earlier minor |
| No options | Conflict error when the same ID exists | When you want to check first whether the same objects already exist in the target. Look at the conflict list and handle each object with `_resolve_import_errors` |

![The saved objects Import options. To keep IDs, choose Check for existing objects with overwrite. To get new IDs, choose Create new objects with random IDs.](../../../../assets/change/saved-objects-import-options.jpg)

`POST /api/spaces/_copy_saved_objects`, which copies between spaces, defaults `createNewCopies` to `true` ([Copy saved objects between spaces](https://www.elastic.co/docs/api/kibana/operation/operation-post-spaces-copy-saved-objects)). Copying with the default creates new IDs and breaks any plan to manage objects by the same ID. To keep IDs, set `createNewCopies: false` and `overwrite: true` explicitly. This only holds between different Kibana instances, though. On a November 2026 lab (Kibana 9.5.5), copying to another space in the same Kibana with these options put the object in the target space under a new ID (`destinationId`), with the original ID kept as `originId`. Import behaved the same, and sending `PUT /api/dashboards/{id}` with the same ID to another space returned 409 conflict. If you split development, staging and production into spaces of one Kibana, track objects by `originId` or use different IDs per environment. Copying again with the same options does not add another object; it overwrites the first `destinationId`.

```bash
# Export specific types per space, including related objects
curl -s -X POST "$KIBANA_URL/s/$SPACE/api/saved_objects/_export" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" -H 'kbn-xsrf: true' -H 'Content-Type: application/json' \
  -d '{"type": ["search", "tag", "map"], "includeReferencesDeep": true, "excludeExportDetails": true}' \
  > export.ndjson

# Import while keeping IDs
curl -s -X POST "$KIBANA_URL/s/$SPACE/api/saved_objects/_import?overwrite=true" \
  -H "Authorization: ApiKey $KIBANA_API_KEY" -H 'kbn-xsrf: true' \
  -F file=@export.ndjson
```

If `success` in the import response is `false` or there are `errors`, treat the deployment as failed. If a referenced object does not exist in the target environment, you get a `missing_references` error.

## ID strategy

Dashboards reference data views and library visualizations by ID. A panel can be empty even when the destination has a data view with the same name but a different ID. If you [deploy just the dashboard definition](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code#dashboards-as-code-portability), check the IDs in the destination. If you migrate [saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects) together, check whether the import resolved those references.

| Approach | What it means |
| --- | --- |
| Remove references | ES\|QL panels name the index directly in the query, so they have no data view reference. For panels where ES\|QL does not fit, keep them by value and use ad hoc data views |
| Create with chosen IDs | Create dashboards and visualizations with `PUT /api/dashboards/{id}` and `PUT /api/visualizations/{id}`. For data views, include `id` in the Data views API `POST`, or set a custom data view ID in the UI |
| Leave it to Terraform | The provider tracks which ID corresponds to what in each environment |

Use readable names for IDs. A data view ID such as `logs-web-prod` or a dashboard ID such as `web-logs-overview` is recognizable at a glance in logs and diffs. Pick the target space by adding `/s/<space_id>` to the request URL. As shown above, one Kibana does not accept the same ID again in another space, so if you split environments into spaces, put the environment name in the ID.

```console
POST kbn:/api/data_views/data_view
{
  "data_view": {
    "id": "logs-web-prod",
    "name": "Web logs",
    "title": "logs-nginx.access-*",
    "timeFieldName": "@timestamp"
  }
}
```

![The data view creation screen with advanced settings expanded. Put the same ID in Custom data view ID in every environment.](../../../../assets/change/data-view-custom-id.jpg)

## Rules and API keys

Kibana alerting rules and detection rules use an API key when they run. The key is created with the privileges of the user who created or last edited the rule, and attached to the rule. The detection rule API documentation calls this out as a warning. When you edit a rule with an API key, that key is attached to the rule. If the key is deleted or the user is deactivated, the rule stops, and editing with a key that has different privileges can change how the rule behaves ([Patch a detection rule](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)).

Check two things even after the import succeeds.

- Rules created with an owner's account all stop after that person leaves or their account is deactivated. The error appears only in the rule's execution status, and since no alerts arrive, people assume nothing is wrong.
- If someone edits a rule created by automation once in the production UI, the key changes to that person's. The next deployment switches it back to the automation key, and results differ in between because of the difference in privileges.

![A rule after its API key was invalidated. The status changes to Error, and the failure in History records an authentication error. Without a connected notification, nobody knows until they open this screen.](../../../../assets/change/rule-execution-error.jpg)

The fix is the same as in [designing CI/CD accounts in 01](../01-change-map/#designing-cicd-accounts). Create and edit rules only with a dedicated account. If some rules already carry a person's key, save them again with the dedicated account to replace the key. Then add a separate alert that watches for rule execution failures. No alerts may mean the rule has stopped.

## Encryption key

Kibana encrypts sensitive values such as connector passwords and tokens and rule API keys with `xpack.encryptedSavedObjects.encryptionKey` before storing them. If it is not set, Kibana generates a random key at startup, and some features cannot be used until you set the key explicitly ([Security settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)).

Why this key matters for change management:

- Across self-managed Kibana instances in the same deployment, match the saved object key and decryption keys, session and authentication settings, and reporting key. Mismatches can invalidate sessions or prevent decryption when requests change instances. Give each file appender a distinct target. In ECH, ECE and ECK the orchestrator handles these settings within a deployment ([Kibana high availability](https://www.elastic.co/docs/deploy-manage/production-guidance/kibana-load-balance-traffic)).
- Losing the old key prevents decryption of values it protected. Check available keys and backups before re-entering unrecoverable secrets and testing each connection.
- To change the key, put the new key in `encryptionKey` and keep the old key in `xpack.encryptedSavedObjects.keyRotation.decryptionOnlyKeys`. Kibana does not use the old key for encryption, only for reading existing objects.

Keep the key in a secrets management tool, and when `kibana.yml` is in Git, make it reference an environment variable or the keystore instead of the value. On ECH, users do not set this.

## What you can pin in kibana.yml

You can also pin things in a file so they cannot be changed in the UI. This suits settings that must not change in production.

| Setting | What it pins |
| --- | --- |
| `xpack.actions.preconfigured` | Connectors. Connectors defined in the file cannot be edited or deleted in the UI |
| `xpack.fleet.packages` | Integrations to install, and their versions |
| `xpack.fleet.agentPolicies` | Agent policies and the integration policies in them |
| `xpack.encryptedSavedObjects.*` | The encryption key from the previous section |

```yaml
# kibana.yml
xpack.actions.preconfigured:
  ops-webhook:
    name: "Ops webhook"
    actionTypeId: .webhook
    config:
      url: "https://hooks.example.internal/elastic"
      method: post
    secrets:
      user: "${OPS_WEBHOOK_USER}"
      password: "${OPS_WEBHOOK_PASSWORD}"
```

A preconfigured connector has a fixed ID, so rules can reference the same connector ID regardless of environment. With only the URL differing per environment, you can move rule definitions between environments without changing them. The setting reference is in [Alerting and action settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/alerting-settings) and [Fleet settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/fleet-settings).

## Kibana upgrades and saved object migration

During an upgrade, Kibana converts saved objects to the new version's format. The conditions the official documentation requires ([Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)):

- Always upgrade Kibana after Elasticsearch, to the same version.
- Rolling upgrades are not supported. Stop every old-version instance, then start the new version. Upgrading while an old instance is still running can cause data loss or failures.
- Match the Kibana version and plugins across the deployment. Share authentication settings, session settings and encryption keys. If you log to files, give each instance its own file.
- You need free disk of at least twice the size of the `.kibana` and `.kibana_task_manager` indices, enough heap, and green health.
- To go back to the previous version after a failure, you need the `kibana` feature state from a snapshot taken before the upgrade.

For large environments with more than 10 instances and more than 10,000 saved objects, the official documentation says you can shorten downtime by starting one instance first, letting the migration finish, and then starting the rest. Cleaning up unused saved objects before the upgrade reduces both migration time and the chance of failure.

The rollback procedure is in [08](../08-major-upgrade/#rolling-back-kibana).

## Production space privileges and change tracking

- Keep the number of people with write access to dashboards, rules and data views in the production space to a minimum. Split it with feature privileges in Kibana roles.
- Dashboards in 9.x have a setting that lets the owner block edits by other users (`write_restricted` in `access_control.access_mode`). Using it on dashboards managed by automation reduces accidental edits ([Export and share dashboards](https://www.elastic.co/docs/explore-analyze/dashboards/sharing#manage-dashboard-access)).

![Permissions in a dashboard's Share screen. Changing the space users' permission to Can view means nobody except the owner can edit it.](../../../../assets/change/dashboard-access-mode.jpg)

- The Saved Objects Management privilege lets someone manage objects from every other app as well. Give it only to administrators ([Saved objects](https://www.elastic.co/docs/explore-analyze/find-and-organize/saved-objects)).
- Find changes made outside Git with the `saved_object_update` and `saved_object_delete` events in the Kibana audit log ([01](../01-change-map/#recording-who-changed-what)).

## Managing Fleet as code

When managing Fleet objects with Terraform, check the following in the proposed changes.

- If someone upgrades an integration in the UI first, it no longer matches the integration policy definition in code. Upgrade only by changing the version in code. The request shown on the integration policy screen in the UI (Preview API request) gives you the definition to move into code.
- An agent policy with agents enrolled cannot be deleted. If the code replaces a policy (delete, then create), `apply` fails. Write the code to modify policies rather than replace them, and if a policy really has to change, move the agents to the new policy first.
- If agents are left enrolled in a policy created in the UI as a trial, the same problem comes up when you later clean it up in code. Run trials in the test environment.

<span id="what-survives-a-second-import"></span>

## Objects retained after a second import

In two fresh pairs of Kibana 9.6.0 spaces we exported a single Data View and imported the same NDJSON twice per pair. Initial imports took 932.08 / 929.18 ms. All four calls returned `successCount=1` and each destination still listed one `replay-events-*`. The count describes a request. If the destination count grows, inspect IDs and overwrite options.

In the pilot, export reported zero and import reported one. A file without a trailing newline fools `wc -l`. The script now counts JSON objects. This test covers neither a dashboard dependency graph nor connector secrets.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [objects1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects1.json) · [objects2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects2.json) · [objects-pilot.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/objects-pilot.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the migration open until the on-call engineer receives the test notification.**

Match the action result and connector ID in the execution log to the intended on-call destination. After the fix, repeat the test and verify receipt.

</aside>

| Decision | Guide |
| --- | --- |
| Management tool | One per object. Never let two tools manage the same object |
| Saved objects NDJSON | Treat it as opaque. Keep `coreMigrationVersion` and `typeMigrationVersion`. Import only into the same or a newer version |
| Import options | `overwrite=true` to apply changes while keeping IDs, `createNewCopies=true` for independent copies |
| IDs | Remove references (ES\|QL, by value) or create objects with chosen IDs. The same ID cannot be used in another space of the same Kibana |
| Rule API keys | Create and edit rules with a dedicated account. Add an alert for rule execution failures |
| Encryption key | The same value on every Kibana instance, kept in a secrets manager. On rotation, keep the old key in `decryptionOnlyKeys` |
| Settings that must not change | Preconfigured connectors and Fleet preconfiguration in `kibana.yml` |
| Kibana upgrades | After Elasticsearch, with every instance stopped. Take a snapshot with the `kibana` feature state first |

## References

- [Import saved objects](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-import)
- [Export saved objects](https://www.elastic.co/docs/api/kibana/operation/operation-post-saved-objects-export)
- [Copy saved objects between spaces](https://www.elastic.co/docs/api/kibana/operation/operation-post-spaces-copy-saved-objects)
- [Manage dashboards as code](https://www.elastic.co/docs/explore-analyze/dashboards/manage-dashboards-as-code)
- [Patch a detection rule](https://www.elastic.co/docs/api/kibana/operation/operation-patchrule)
- [Kibana security settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings)
- [Alerting and action settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/alerting-settings)
- [Fleet settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/fleet-settings)
- [Upgrade Kibana](https://www.elastic.co/docs/deploy-manage/upgrade/deployment-or-cluster/kibana)
