---
title: "Preserving custom settings across Elastic integration upgrades"
description: "After an integration upgrade, check that events still reach your custom pipeline. Verify settings on the new write index separately."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Managed assets
  order: 3
tags: [changes, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

After a logging integration upgrade, a test event exposes a value that should have been masked. The masking pipeline is still there. Should you recreate it or wait for a new write index?

:::note[Scope]
We checked the archived Elastic Stack 9.6.0 results against the documentation on December 28, 2026. The [isolated lab](https://github.com/Munsik/engineering-notes/tree/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary) used the generally available [component template API](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template) and [pipeline simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) on self-managed Elasticsearch Basic. The Fleet and Kibana guidance draws on documentation. The lab did not upgrade a package or exercise paid features.
:::

[Key takeaway](#key-takeaway)

## Who overwrites managed assets, and when

If Kibana marks `logs` or an integration template as **Managed**, first identify what installed it. Upgrading an integration overwrites direct edits to its [Fleet-managed index templates, `@package` components and bundled ingest pipelines](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices). Fleet can also replace those edits without warning between upgrades.

Record the package and integration policy versions separately. Fleet automatically updates the System package it installs by default. Check whether policy updates are enabled too. [Some integrations](https://www.elastic.co/docs/reference/fleet/upgrade-integration), including Elastic APM, always upgrade the policy on an automatic package upgrade.

## Where to make each change

| Change | Where to edit | What to verify |
| --- | --- | --- |
| Transform Nginx access logs only | [Dataset pipeline](https://www.elastic.co/docs/reference/fleet/data-streams) `logs-nginx.access@custom` | Whether the entry pipeline calls it for the same event |
| Replica count for that data stream | [Component template](https://www.elastic.co/docs/reference/fleet/data-streams) with the same name | Settings on the new write index |
| Retention under index lifecycle management (ILM) | [Copy the built-in policy](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies) and set `index.lifecycle.name` in a custom component of the right scope | The policy managing each old and new generation |

The two objects can share a name. A pipeline processes events and a component template configures new indices. [Pipeline changes](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-put-pipeline) apply the next time that pipeline runs. [Component changes](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template) leave existing indices alone. To check masking, send a synthetic event through the actual entry pipeline in a test environment first. With security enabled, [pipeline simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) requires the `read_pipeline` cluster privilege and [template simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template) requires `manage_index_templates`.

### Which field disappears when the call is removed?

In the [runner](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/run.py), the test entry pipeline `demo-entry` uses [`set`](https://www.elastic.co/docs/reference/enrich-processor/set-processor) to add `parsed`. A [pipeline processor](https://www.elastic.co/docs/reference/enrich-processor/pipeline-processor) calls `logs-demo.access@custom`, which adds `reviewed`. We removed only that call in the second stage and restored it in the third. Each input was one event, `{"message":"sample"}`.

| [Simulation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-ingest-simulate) stage | `parsed` present | `reviewed` present |
| --- | --- | --- |
| Connected | 2/2 | 2/2 |
| Call removed | 2/2 | 0/2 |
| Reconnected | 2/2 | 2/2 |

Each cell counts the runs in which the field appeared. [Run one](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl) each used a fresh node and went through the three stages in sequence. All 17 requests per run returned HTTP 200, including the built-in settings test below. The custom pipeline lookup succeeded in 2/2 runs at every stage, yet neither output contained `reviewed` when the call was removed. The [checker](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/check.py) compares the recorded request order, inputs and output fields.

The markers show how removing the call changed the simulated output in this example. They cannot establish that an actual package upgrade removed a call or that masking worked in a stored document.

[Key takeaway](#key-takeaway)

## Why a template change can give a different result

Run [`_simulate_index`](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-simulate-index-template) with the actual stream name. The [highest-priority matching index template](https://www.elastic.co/docs/manage-data/data-store/templates) wins. Within that template, later components in `composed_of` override earlier settings. Settings on the index template itself take precedence over component settings.

In the Nginx example, the custom components for `logs`, `nginx` and `logs-nginx.access` appear in that order. If several components set the same key, compare the last value with the final simulation result.

Stack supports [package-level components](https://www.elastic.co/docs/reference/fleet/data-streams) from 9.1 and [namespace index templates](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom) from 9.5, both generally available. If you enable namespace templates for the integration and create `production@custom`, it sits after the package component and before the data stream component for that namespace. Avoid a broad change to `logs@custom` for one dataset. [Changing a default field type](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices) can break dashboard aggregations.

<span id="which-mappings-survive-a-rollback"></span>

## Mappings retained after rollback

A separate 9.6.0 test added `proof_marker` via `logs@custom` in the built-in `logs` template and [rolled over](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-indices-rollover). After removing the component and rolling over again, only the middle index retained the mapping in each stream. The fraction of indices with the mapping was **1/3** in each final record. Check older indices if the field must be absent everywhere. The mapping records do not tell us how many documents contain a value for the field.

[Environment](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [Procedure](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/replay/controls.py) · [custom1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom1.json) · [custom2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom2.json)

## When upgrades change definitions

From Stack 9.3, Fleet migrates references for the old `logs`, `metrics` and `synthetics` policies when both the old policy and its `{type}@lifecycle` replacement are unmodified. If either changed, [migrate your settings manually](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies). A policy name such as `logs-90d` on an older log stream tells you neither which feature manages the index today nor when data will be deleted.

After the [9.6 upgrade](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes), `index.lifecycle.prefer_ilm` defaults to `false` for new backing indices of a time series data stream when [all these conditions hold](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm).

- The template selects the original `metrics` policy, still at version 1 with `managed: true` and only a hot phase with rollover at 50GB or 30 days.
- Neither the template, the data stream settings nor the create index request sets `index.lifecycle.prefer_ilm`.
- `data_streams.lifecycle.prefer_by_default.metrics_enabled` is `true`.

Older indices remain under ILM. Data stream lifecycle takes over new ones even if the policy name remains attached. Compare the two [Explain results](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm). To keep future indices of that stream under ILM, set `index.lifecycle.prefer_ilm: true` in the template. See the [upgrade case study](../11-upgrade-95-96/) for other configurations.

## Managed assets in Kibana

### Integration dashboards

With the Kibana **All** privilege for Dashboard, select [Duplicate](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards) from the **Managed** badge on an integration dashboard such as Nginx. Edit the copy. After an update, compare it with the original for changes you want to carry over.

### Prebuilt detection rules

The [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables distinguish using prebuilt detection rules from editing the originals. [Direct editing](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules) requires Stack Enterprise or Serverless Security Analytics Complete and excludes Author and License. On Stack Basic through Platinum and Serverless Essentials, you can add exceptions, configure actions or edit a duplicate.

For example, if you added a tag, compare the rule with the original and record the difference before upgrading. If a [rule update](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules) changes the rule type, the update overwrites your customizations. Duplicate the rule first to preserve your changes. Check that the exceptions and actions retained on the original rule still work as intended with the new type. Assign someone to compare future versions because the [duplicate](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules) receives no upstream updates.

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

**Fleet packages.** In a test environment, open the installed integration and use **Settings → Reinstall** to [reinstall Kibana and Elasticsearch assets](https://www.elastic.co/docs/reference/fleet/install-uninstall-integration-assets). In Nginx settings, **Uninstall** is a separate removal action. Inventory affected assets first because reinstalling can undo other direct edits.

**Built-in Elasticsearch component.** On an isolated node we saved three values from the [response](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-get-component-template) for `logs@settings`, namely `template`, `_meta` and `version`. We kept all three values unchanged except for the [refresh interval](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), using `37s` as a marker. In [run one](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run1.jsonl) and [run two](https://github.com/Munsik/engineering-notes/blob/7fd48caf68204b02ed412174462770015f235cb3/labs/change/custom-boundary/raw/run2.jsonl), the setting changed while the version stayed at 24. Immediately after [writing the saved values back](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-cluster-put-component-template), all three matched the baseline in each run.

In both runs the initial response included `deprecated: false`. The final response omitted it and had a different `modified_date_millis`. The three saved values matched, but the full responses differed. Comparing versions alone would also have missed the intermediate change.

The [Hosted 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/a3a757a845a4ef35a20b71ac80127d0ccc59be05/labs/change/README.md) cannot establish that omitting the version triggers automatic repair. In the isolated test we explicitly wrote the three values back. We did not test automatic recovery of built-in policies or other pipelines either. If the baseline is missing or the differences are unexplained, do not overwrite production assets.

## Checks before upgrading

1. On a [test Agent](https://www.elastic.co/docs/reference/fleet/upgrade-integration), record the package version, integration policy and actual entry pipeline. Send the same synthetic event before and after the change.
2. Put a distinctive synthetic value where masking is required. If the custom pipeline alone gives a different result from the full path, inspect the call condition and subsequent processors. Where masking is mandatory, hold the rollout until you have checked the target field and any copies of the original message in the stored test document for exposure.
3. If you also changed index settings, compare the [new write index](https://www.elastic.co/docs/reference/fleet/data-streams) with older generations. See [data definition changes](../04-data-definitions/) for when each change takes effect.

If the entry pipeline skipped the call, verify which hook the package supports and which events it covers. If the call ran but the synthetic value survived, compare the custom pipeline output with the results of subsequent processors. A marker alone cannot establish that masking worked.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If required masking disappears after an upgrade, pause the rollout and first check whether the entry pipeline calls `@custom`.**

Keep persistent transformations in a supported customization hook. Send the same synthetic event through the entry pipeline. Check the call condition and the output of later processors. The original value can still be exposed even if you can retrieve the pipeline or see a test marker. Resume only after confirming that the value is masked in the target field and in any copies of the original message in the stored test document.

</aside>
