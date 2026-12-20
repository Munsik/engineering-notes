---
title: "Preserving custom settings across Elastic integration upgrades"
description: "Integration upgrades can replace managed templates and pipelines. Keep overrides in supported @custom components or pipelines and test them after the upgrade."
translatedFrom: d0f7a8f5ad27194cbc9ec8e8c3f3eb0651f87fe6
sidebar:
  label: 03. Managed assets
  order: 3
---

After a logging integration upgrade, a test event exposes a value that should have been masked. The masking pipeline is still there. Should you recreate it or wait for a new write index?

:::note[Scope and prerequisites]
Reviewed on December 21, 2026 for Elastic Stack 9.6.0. The [isolated lab](https://github.com/Munsik/engineering-notes/tree/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary) uses the generally available [component template API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template) and [pipeline simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) on self-managed Elasticsearch Basic. The Fleet and Kibana guidance draws on documentation and earlier screenshots. The lab did not upgrade a package or exercise paid features.
:::

[Key takeaway](#key-takeaway)

## Who overwrites managed assets, and when

When you see **Managed** in Kibana, find out what installed the asset. Upgrading an integration overwrites direct edits to its [Fleet-managed index templates, `@package` components and bundled ingest pipelines](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices). Fleet can also replace those edits without warning between upgrades.

![Managed badges beside logs and several integration templates](../../../../assets/change/index-templates-managed.jpg)

Record the package and integration policy versions separately. Fleet automatically updates the System package it installs by default. Check whether policy updates are enabled too. [Some integrations](https://www.elastic.co/docs/reference/fleet/upgrade-integration), including Elastic APM, always upgrade the policy on an automatic package upgrade.

## Where to make each change

| Change | Where to edit | What to verify |
| --- | --- | --- |
| Transform Nginx access logs only | [Dataset pipeline](https://www.elastic.co/docs/reference/fleet/data-streams) `logs-nginx.access@custom` | Whether the entry pipeline calls it for the same event |
| Replica count for that data stream | [Component template](https://www.elastic.co/docs/reference/fleet/data-streams) with the same name | Settings on the new write index |
| Retention under index lifecycle management (ILM) | [Copy the built-in policy](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies) and set `index.lifecycle.name` in a custom component of the right scope | The policy managing each old and new generation |

These objects can share a name. A pipeline processes events and a template configures new indices. [Pipeline changes](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-put-pipeline) take effect immediately. [Component changes](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template) leave existing indices alone. To check masking, start by sending a synthetic event through the entry pipeline. With security enabled, [pipeline simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) requires the `read_pipeline` cluster privilege and [template simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template) requires `manage_index_templates`.

### Which field disappears when the call is removed?

In the [runner](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/run.py), the entry pipeline `demo-entry` uses [`set`](https://www.elastic.co/docs/reference/enrich-processor/set-processor) to add `parsed`. A [pipeline processor](https://www.elastic.co/docs/reference/enrich-processor/pipeline-processor) calls `logs-demo.access@custom`, which adds `reviewed`. We removed only that call in the second stage and restored it in the third. Each input was one event, `{"message":"sample"}`.

| [Simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) stage | Custom pipeline found | `parsed` present | `reviewed` present |
| --- | --- | --- | --- |
| Connected | 2/2 | 2/2 | 2/2 |
| Call removed | 2/2 | 2/2 | 0/2 |
| Reconnected | 2/2 | 2/2 | 2/2 |

Each cell counts how many of two independent runs met the condition. [Run one](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl) agreed at every stage. The [checker](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/check.py) compares request order, inputs and output fields. These markers test the call path only. We collected simulation responses only. Whether sensitive values were masked in stored documents remains unknown because we never inspected those documents.

[What the result means](#key-takeaway)

## Why a template change can give a different result

Run [`_simulate_index`](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template) with the actual stream name. The [highest-priority matching index template](https://www.elastic.co/docs/manage-data/data-store/templates) wins. Within that template, later components in `composed_of` override earlier settings. Settings on the index template itself take precedence over component settings.

![The Nginx example lists custom components for logs, nginx and logs-nginx.access in that order](../../../../assets/change/integration-template-composed-of.jpg)

Stack supports [package-level components](https://www.elastic.co/docs/reference/fleet/data-streams) from 9.1 and [namespace index templates](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom) from 9.5, both generally available. If you enable namespace templates for the integration and create `production@custom`, it sits after the package component and before the data stream component for that namespace. Avoid a broad change to `logs@custom` for one dataset. [Changing a default field type](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices) can break dashboard aggregations.

<span id="which-mappings-survive-a-rollback"></span>

## Mappings retained after rollback

In the [earlier 9.6.0 lab](https://github.com/Munsik/engineering-notes/tree/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay), the built-in `logs` template was the starting point. The test added `proof_marker` through `logs@custom` and [rolled over](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-rollover), then removed the component and rolled over again. The [procedure](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/controls.py) and final records for [stream A](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/results/custom1.json) and [stream B](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/results/custom2.json) show the mapping on only the middle index out of three in each stream. The counts differed by zero. Check older indices if the field must be absent everywhere.

## When upgrades change definitions

From Stack 9.3, Fleet migrates component references for the old `logs`, `metrics` and `synthetics` policies when both the old policy and its `{type}@lifecycle` replacement are unmodified. If either changed, [migrate your settings manually](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies). The policy name alone does not identify the active lifecycle manager.

![An earlier environment showing the example logs-90d policy for successfully ingested logs](../../../../assets/change/data-stream-ilm-after-custom.jpg)

After the [9.6 upgrade](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes), `index.lifecycle.prefer_ilm` defaults to `false` for new backing indices of a time series data stream when [all these conditions hold](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm).

- The template selects the original `metrics` policy, still at version 1 with `managed: true` and only a hot phase with rollover at 50GB or 30 days.
- Neither the template, the data stream settings nor the create index request sets `index.lifecycle.prefer_ilm`.
- `data_streams.lifecycle.prefer_by_default.metrics_enabled` is `true`.

Older indices remain under ILM. Data stream lifecycle takes over new ones even if the policy name remains attached. Compare the two [Explain results](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm). To keep future indices of that stream under ILM, set `index.lifecycle.prefer_ilm: true` in the template. See the [upgrade case study](../11-upgrade-95-96/) for other configurations.

## Managed assets in Kibana

### Integration dashboards

With the Kibana **All** privilege for Dashboard, select [Duplicate](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards) from the **Managed** badge and edit the copy. After an update, compare it with the original for changes you want to carry over.

![The Managed badge on the Nginx dashboard offers Duplicate](../../../../assets/change/managed-dashboard-badge.jpg)

### Prebuilt detection rules

The [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables distinguish using prebuilt detection rules from editing the originals. [Direct editing](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules) requires Stack Enterprise or Serverless Security Analytics Complete and excludes Author and License. On Stack Basic through Platinum and Serverless Essentials, you can add exceptions, configure actions or edit a duplicate.

![An added tag compared with the original prebuilt rule](../../../../assets/change/prebuilt-rule-modified.jpg)

If a [rule update](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules) changes the rule type, you cannot edit the incoming update. Duplicate the rule first to preserve your changes. Assign someone to compare future versions because the [duplicate](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules) receives no upstream updates.

## Recovering an edited managed asset

Pause the upgrade and compare the live definition with a clean installation of the same version. Move the changes you need into your own configuration. Choose the recovery path by owner.

```mermaid
flowchart TD
  A{"Known owner and baseline?"} -->|Fleet| B["Review package reinstallation"]
  A -->|Elasticsearch| C["Compare the built-in definition for this version"]
  A -->|Unknown| D["Pause changes"]
  B --> E["Recheck definitions and test event"]
  C --> E
```

**Fleet packages.** In a test environment, open the installed integration and use **Settings → Reinstall** to [reinstall Kibana and Elasticsearch assets](https://www.elastic.co/docs/reference/fleet/install-uninstall-integration-assets). Inventory the affected assets first because this can undo other direct edits.

![Nginx settings show separate Reinstall and Uninstall actions](../../../../assets/change/fleet-reinstall-assets.jpg)

**Built-in Elasticsearch component.** We [read](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-get-component-template) and saved `template`, `_meta` and `version` from `logs@settings` on an isolated node. We changed only the [refresh interval](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), using `37s` as a marker. In [run one](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl), the setting changed while the version stayed at 24. Immediately after [writing the saved values back](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template), all three matched the baseline in each run.

The [Hosted 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/change/README.md) cannot establish that omitting the version triggers automatic repair. The new test did not verify automatic recovery of built-in policies or other pipelines either. If the baseline is missing or the differences are unexplained, do not overwrite production assets.

## Checks before upgrading

1. On a [test Agent](https://www.elastic.co/docs/reference/fleet/upgrade-integration), record the package version, integration policy and actual entry pipeline. Send the same synthetic event before and after the change.
2. If the custom pipeline alone gives a different result from the full path, inspect the call condition and subsequent processors. If masking is mandatory, hold the rollout until the stored test document shows no exposure.
3. If you also changed index settings, compare the [new write index](https://www.elastic.co/docs/reference/fleet/data-streams) with older generations. See [data definition changes](../04-data-definitions/) for when each change takes effect.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Put persistent transformations in a supported customization hook.**

Package upgrades can replace managed pipelines. Replay the same event before and after an upgrade. If a field disappears, check how the pipeline calls `@custom`.

</aside>
