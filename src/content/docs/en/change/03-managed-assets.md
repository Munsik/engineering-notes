---
title: "Preserving custom settings across Elastic integration upgrades"
description: "Integration upgrades can replace managed templates and pipelines. Keep overrides in supported @custom components or pipelines and test them after the upgrade."
translatedFrom: 11e6224a991fde10736cfcce855fb9a8d7472e69
sidebar:
  label: 03. Managed assets
  order: 3
---

A few days after an upgrade, you notice that logs with 90-day retention are no longer being deleted and keep piling up. The shard settings put directly into the integration's template, and the delete phase added to the built-in ILM policy, went back to their original values during the upgrade. Sometimes a personal data masking processor added to a pipeline is gone too.
The cause is always the same: someone edited managed assets that Elastic installs and updates. This article covers how to recognize managed assets, and where to put settings so your changes survive upgrades.

:::note[Scope]
- Elasticsearch, Kibana and Fleet 9.5.x. The official documentation was rechecked in November 2026, and the structure of built-in templates was checked in the Elasticsearch source code (`x-pack/plugin/core/template-resources`).
- Features arrived in different versions. Package-level `@custom` component templates are GA from 9.1, and namespace index templates from 9.5.
- The commands are in [`labs/change/managed-assets.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/managed-assets.console).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. Because the lab is shared, `logs@custom` and the data stream `@custom` pipeline were created under other names to check that the requests are accepted and that the pipeline works (`_simulate`).
- The 9.6.0 switch of metrics data streams to data stream lifecycle was checked on December 14, 2026, with a separate time series data stream on an Elastic Cloud Hosted 9.6.0 lab. The requests are in [`labs/change/metrics-lifecycle-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/change/metrics-lifecycle-96.console).
- Follow-up on Elasticsearch 9.6.0 (local) covered mappings across rollovers with and without logs@custom.
:::

[Key takeaway](#key-takeaway)

## Who overwrites managed assets, and when

Managed assets are created and updated from three places.

| Source | Examples | When they are overwritten |
| --- | --- | --- |
| Elasticsearch built-in | The `logs`, `metrics`, `synthetics` and `traces` index templates, component templates such as `logs@settings` and `logs@mappings`, `logs@default-pipeline`, ILM policies such as `logs@lifecycle` | Templates and pipelines: when an Elasticsearch upgrade raises the version of the built-in definition. ILM policies: created only when missing, never overwritten |
| Fleet integrations | Integration index templates, `@package` component templates, integration ingest pipelines, integration ILM policies, Kibana dashboards | Integration upgrades (including automatic ones), asset reinstalls, and at other times without notice |
| Kibana apps | Integration dashboards, prebuilt detection rules | Integration upgrades, prebuilt rule updates |

The Fleet documentation clearly says not to modify managed assets. If you edit integration index templates, `@package` component templates or ingest pipelines that come with an integration, they are overwritten when the integration is upgraded, and they can also be overwritten at other times without notice ([Best practices for integration assets](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices#assets-restrictions-editing-assets)). ILM policies are the same. Built-in policies can be overwritten by Elasticsearch or integration updates, so the documentation says to copy them ([Customize built-in ILM policies](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies)).

Built-in assets are updated during upgrades because of the `version` in their definition. In `logs@template.json` in the Elasticsearch source, `version` is filled with the stack template version variable and `_meta.managed` is `true`. A new Elasticsearch version rewrites a definition with the built-in one if the cluster's definition has no `version` or a lower one (per `IndexTemplateRegistry.java` in the Elasticsearch source; index templates, component templates and ingest pipelines work this way). Anything a user changed is lost at that point.
Two more things to know:

- The version is the registry version, not the Elasticsearch version. The stack template registry version in 9.5.5 is 22 (`REGISTRY_VERSION` in `StackTemplateRegistry.java`). An upgrade that does not raise this value leaves your changes in place.
- ILM policies do not follow this rule. The registry creates a policy only when it is missing and does not overwrite an existing one (`isUpgradeRequired` defaults to `false`, and the stack registry does not change it). If you edited a built-in policy directly, the edit survives upgrades. Do not raise `version` on purpose to avoid being overwritten, because that also blocks improvements and fixes to the built-in definition.

Watch out for automatic upgrades too. Integrations installed by default during Fleet setup, such as System, upgrade automatically when a new version comes out. Integrations tied to the Stack version, such as Elastic APM, upgrade automatically even when there are deprecations ([Upgrade an integration](https://www.elastic.co/docs/reference/fleet/upgrade-integration), [Deprecated integrations](https://www.elastic.co/docs/reference/fleet/deprecated-integrations)). In other words, managed assets can change without anyone pressing an upgrade button.

## Recognizing managed assets

On the Elasticsearch side, use `_meta`. Built-in assets have `_meta.managed: true`, and Fleet assets also have `_meta.managed_by: fleet` and `_meta.package.name`.

```console
# Index templates with the managed flag
GET _index_template?filter_path=index_templates.name,index_templates.index_template._meta,index_templates.index_template.priority

# _meta of component templates
GET _component_template?filter_path=component_templates.name,component_templates.component_template._meta

# _meta of ingest pipelines
GET _ingest/pipeline?filter_path=*._meta

# _meta of ILM policies
GET _ilm/policy?filter_path=*.policy._meta
```

![The Index Templates list. The built-in `logs` template and integration templates have a Managed badge, and user-created ones such as the sample data templates do not.](../../../../assets/change/index-templates-managed.jpg)

In the results, anything with `managed: true` is not to be edited, and anything whose name ends in `@custom` is what you edit. To see which template and policy a data stream uses:

```console
GET _data_stream/logs-nginx.access-default?filter_path=data_streams.template,data_streams.ilm_policy,data_streams.next_generation_managed_by

# Which component templates that template is made of
GET _index_template/logs-nginx.access?filter_path=index_templates.index_template.composed_of,index_templates.index_template.priority
```

On the Kibana side, it shows in the UI. Dashboards installed by an integration have a **Managed** badge and cannot be edited directly ([Edit a dashboard](https://www.elastic.co/docs/explore-analyze/dashboards/open-dashboard)). Prebuilt detection rules are marked as Elastic rules in the Rules table, and from 9.1 modified rules get a **Modified** badge.

![The Managed badge on an integration dashboard. There is no Edit button, and clicking the badge suggests duplicating the dashboard with Duplicate and editing the copy.](../../../../assets/change/managed-dashboard-badge.jpg)

## Where to make each change

| What you want to change | Do not edit | Edit here |
| --- | --- | --- |
| Mappings and settings (shard count, refresh and so on) of an integration data stream | `@package` component templates, integration index templates | The `<data stream>@custom` component template (for example `logs-nginx.access@custom`) |
| Settings for every data stream of one integration | Same as above | `<package>@custom` (for example `nginx@custom`). From 9.1 |
| Common settings for all logs | `logs@settings`, `logs@mappings` | `logs@custom` |
| Per-namespace settings (for example, longer retention for production only) | A cloned integration index template | Namespace index templates and `<namespace>@custom`. From 9.5 |
| Processing logic | Integration ingest pipelines, `logs@default-pipeline` | The `global@custom`, `logs@custom`, `logs-nginx.integration@custom` and `logs-nginx.access@custom` pipelines |
| Retention and rollover conditions | `logs@lifecycle`, integration ILM policies | Create a new ILM policy and reference it with `index.lifecycle.name` in a `@custom` component template |
| Integration dashboards | The managed dashboard | A duplicated dashboard |
| Prebuilt detection rules | The original rule, below Enterprise | A duplicated rule, exceptions |

### The `@custom` layers of component templates

When Fleet installs an integration, it sets up editable `@custom` component templates. The types and their precedence ([Fleet data streams](https://www.elastic.co/docs/reference/fleet/data-streams)):

| Name | Scope | Precedence |
| --- | --- | --- |
| `<data stream>@custom` | One data stream | Highest |
| `<namespace>@custom` | Every data stream in a namespace (from 9.5, with namespace index templates turned on) | Second |
| `<package>@custom` | Every data stream of an integration (from 9.1) | Third |
| `<type>@custom` | A whole type (for example `logs@custom`) | Lowest |

Component templates later in the `composed_of` list override earlier ones. If the same setting is at several levels, the data stream level wins.

![Details of the `logs-nginx.access` index template. The priority is 200, and the component templates come after `@package` in the order `logs@custom`, `nginx@custom`, `logs-nginx.access@custom`, with later ones overriding earlier ones.](../../../../assets/change/integration-template-composed-of.jpg)

Application logs sent directly under `logs-<dataset>-<namespace>` names without Fleet get the built-in `logs` template. According to the Elasticsearch source, this template is composed of `logs@mappings`, `logs@settings`, `logs@custom` and `ecs@mappings` in that order, and `logs@custom` is in `ignore_missing_component_templates` so the template works without it. In this case, `logs@custom` is the only place a user can edit.

For example, here is how to change retention for all integration logs. First create a new policy. According to the Elasticsearch source, the built-in `logs@lifecycle` only has a hot phase rollover (50GB, 30 days) and no delete phase. Left as is, logs are never deleted.

```console
PUT _ilm/policy/logs-90d
{
  "policy": {
    "_meta": { "owner": "platform-team", "based_on": "logs@lifecycle" },
    "phases": {
      "hot": {
        "actions": {
          "rollover": { "max_primary_shard_size": "50gb", "max_age": "30d" }
        }
      },
      "delete": {
        "min_age": "90d",
        "actions": { "delete": {} }
      }
    }
  }
}
```

Next, reference it from `@custom`. `PUT` replaces the whole existing definition, so if `logs@custom` already exists, read it first and merge in its contents.

```console
GET _component_template/logs@custom

PUT _component_template/logs@custom
{
  "_meta": { "owner": "platform-team", "change": "PR-512 logs retention 90d" },
  "template": {
    "settings": {
      "index.lifecycle.name": "logs-90d"
    }
  }
}
```

![Details of the `logs-nginx.access-default` data stream after rollover. The Successful ingest lifecycle has changed to `logs-90d` and is shown as Inherited.](../../../../assets/change/data-stream-ilm-after-custom.jpg)

The new setting applies from the backing index created at the next rollover. To check right away, roll over the target data stream. Existing backing indices stay on the old policy, so to apply the new policy to them too, change `index.lifecycle.name` separately with `PUT <index>/_settings`. In that case the current phase finishes under the old definition, and the new policy applies from the next phase ([ILM in 04](../04-data-definitions/#ilm-policy-changes)).

:::caution[A type-wide `@custom` also replaces integration-specific ILM policies]
In integration templates `logs@custom` comes after `@package`, so it also overrides the ILM policy an integration sets in its `@package`. On a November 2026 lab (Elastic Cloud Hosted 9.5.5), after this setting was in place, the next backing indices of the `logs-ti_abusech.*` data streams got `logs-90d` instead of their integration-specific policies (`logs-ti_abusech.url-default_policy` and so on). Before setting it type-wide, check whether any integration uses its own policy, and if one does, narrow the scope to a data stream or package level `@custom`.

```console
GET _component_template/*@package?filter_path=component_templates.name,component_templates.component_template.template.settings.index.lifecycle
```
:::

### The `@custom` layers of pipelines

From 8.4, integrations' default pipelines are built to call `@custom` pipelines that do not exist yet, and from 8.12 they are split by scope ([Fleet data streams](https://www.elastic.co/docs/reference/fleet/data-streams#data-streams-pipelines)).

| Pipeline name | Scope |
| --- | --- |
| `global@custom` | Every event |
| `logs@custom`, `metrics@custom` | A whole type |
| `logs-nginx.integration@custom` | Every log event of one integration |
| `logs-nginx.access@custom` | One data stream |

```console
PUT _ingest/pipeline/logs-nginx.access@custom
{
  "version": 3,
  "_meta": { "owner": "web-team", "change": "PR-530 drop query string" },
  "processors": [
    {
      "script": {
        "description": "Remove the query string from the URL",
        "if": "ctx.url?.original != null",
        "source": "int i = ctx.url.original.indexOf('?'); if (i > 0) { ctx.url.original = ctx.url.original.substring(0, i); }"
      }
    }
  ]
}
```

This naming convention has a catch. If you name your own pipeline in the same format, another integration can end up calling it. The official documentation also warns to avoid this naming convention for your own pipelines. Shared processing logic is easier to manage as a pipeline whose name does not overlap with the convention, such as `team-pii-masking`, called from the `@custom` pipeline with a `pipeline` processor.

For `logs-*-*` data sent directly without Fleet, `logs@default-pipeline` also calls the `logs@custom` pipeline (per the Elasticsearch source). Here too, do not edit `logs@default-pipeline`. Put your logic in `logs@custom`.

### Per-namespace settings

When people wanted longer retention only for the production namespace, the common approach used to be cloning the integration index template, narrowing its index pattern to the namespace and raising its priority. This is risky. The clone is frozen in the structure it had when it was made, so new mappings and index modes are not picked up when the integration upgrades. The official documentation warns that this can break indexing or lose data ([Cloning the index template](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices#assets-restrictions-cloning-index-template)).

From 9.5, use namespace index templates. When you specify a namespace in the integration settings, Fleet creates a template such as `logs-nginx.access@namespace.production` with priority 250, and that template includes `<namespace>@custom` ([Namespace index templates](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom)). On 9.4 and earlier, cloning is the only option if you really need per-namespace settings, so add a step to bring the clone back in line every time the integration is upgraded.

## `@custom` has risks too

Being the officially supported place to make changes does not mean anything goes in `@custom`. These are the examples the official documentation gives ([Creating custom component templates](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices#assets-restrictions-custom-component-templates)):

- If an integration's `@package` changes from a regular data stream to TSDS or LogsDB, settings or mappings in `@custom` may not fit that index mode.
- Changing an ECS field from `keyword` to `text` breaks the built-in dashboards that aggregate on that field.

So it is safer to put mostly settings unrelated to the integration's data structure in `@custom`, such as shard count, ILM policy name and refresh interval, and to limit mapping changes to adding new fields. Before upgrading an integration, check its release notes for index mode changes, and install the new version in the test environment with your `@custom` applied first.

## Template priority conflicts

Index templates are not merged with each other. If several templates match a new index name, only the one with the highest priority is used, and component templates are merged only within that template's `composed_of` ([Template conflicts](https://www.elastic.co/docs/reference/fleet/data-streams-template-conflicts)).

| Priority | Used by |
| --- | --- |
| 100 | Elasticsearch built-in (`logs-*-*`, `metrics-*-*`, `synthetics-*-*` and so on) |
| 150, 200 | Fleet integration templates (150 for `dataset_is_prefix` data streams) |
| 200, 250 | Fleet namespace index templates (50 higher than the default template) |
| Above 500 | The recommended value when you do not use Fleet and want to override the built-ins |

If you use Fleet or Agent, the official documentation recommends keeping templates you create below 100. If you do not use Fleet and want a template with a broad pattern such as `logs-*`, put it above 500 ([Index templates](https://www.elastic.co/docs/manage-data/data-store/templates)). An incident I see often in the field is a user template with a `logs-*` pattern created in a Fleet environment with a priority like 300, which pushes the integration templates out entirely. Indices are then created without the integration's mappings and pipeline settings, dashboards are empty, and nothing is parsed.

Templates with the same priority and overlapping patterns cannot be created. And if you change the priority of a namespace index template, Fleet resets it to the default on reinstall or resync. It is safer not to compete with Fleet on priority.

Before creating a new index, check which template wins.

```console
POST _index_template/_simulate_index/logs-nginx.access-production
```

## When upgrades change definitions

In 9.3, the built-in ILM policy names changed. The old `logs`, `metrics` and `synthetics` policies were replaced by `logs@lifecycle`, `metrics@lifecycle` and `synthetics@lifecycle`. If neither policy was modified, Fleet moves the component template references automatically. If either was modified, it does not, so you have to recreate your changes as a new policy and reference it from `{type}@custom` yourself ([Customize built-in ILM policies](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies)).

In 9.6.0, default lifecycle management for metrics data streams moved from ILM to data stream lifecycle ([Breaking changes 9.6.0](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes)). The scope is narrow. Data stream lifecycle takes over a new backing index only when all of the following are true ([ILM no longer manages new indices that use the deprecated metrics policy](https://www.elastic.co/docs/troubleshoot/elasticsearch/metrics-policy-not-managed-by-ilm)):

- It is a backing index of a time series data stream (TSDS). Other data streams and standalone indices are not affected.
- The template points to the old `metrics` policy, and that policy has not been modified (version 1, `managed: true`, and a hot phase with only a rollover at 50GB or 30 days).
- Nothing in the template, the data stream settings or the create index request sets `index.lifecycle.prefer_ilm`.
- The cluster setting `data_streams.lifecycle.prefer_by_default.metrics_enabled` is `true`.

Existing backing indices stay on ILM. The switch happens from the first index created by a rollover after the upgrade. If the data stream has its own lifecycle, that lifecycle manages the index. Otherwise the minimum lifecycle does. The unmodified `metrics` policy only rolled over, so deletion and downsampling do not change. What changes is that data stream lifecycle takes over rollover and tail merging starts. To stay on ILM, pick the option that matches the scope.

| Scope | How |
| --- | --- |
| All new backing indices in the cluster | Set the cluster setting `data_streams.lifecycle.prefer_by_default.metrics_enabled` to `false`. Backing indices that already have `prefer_ilm: false` do not change |
| New backing indices of specific data streams | Set `index.lifecycle.prefer_ilm: true` in a component or index template |
| Backing indices that already switched | Set `index.lifecycle.prefer_ilm: true` with `PUT _data_stream/<name>/_settings` |

This is what I saw on an Elastic Cloud Hosted 9.6.0 lab on December 14, 2026. `metrics_enabled` was `true` by default, and the built-in `metrics` policy was unmodified (version 1). A new TSDS created from a template with this policy had its backing index managed by data stream lifecycle. A TSDS from the same template with `index.lifecycle.prefer_ilm: true` was managed by ILM. Every data stream that existed before the upgrade stayed on ILM. `metrics-apm.*` is not in time series mode, and `metrics-system.*` is a TSDS but uses the `metrics@lifecycle` policy rather than the old `metrics` policy.

I also ran the third option on the same lab. Sending `index.lifecycle.prefer_ilm: true` with `PUT _data_stream/<name>/_settings` to a TSDS that had moved to data stream lifecycle returned 200, and the response listed the setting under `applied_to_data_stream_and_backing_indices`. The existing backing index (`000001`) switched to `managed_by: Index Lifecycle Management` right away, without waiting for a rollover. The `000002` index created by a manual `_rollover` was also managed by ILM, and `_ilm/explain` showed both indices in the hot phase of the `metrics` policy.

Changes like this appear in release notes and breaking changes. When planning an upgrade, it helps to make a habit of searching every release note up to the target version for the words template, pipeline and ILM ([08](../08-major-upgrade/)).

## Managed assets in Kibana

### Integration dashboards

Managed dashboards cannot be edited directly. Duplicate them and edit the copy. You can duplicate from the Managed badge ([Duplicate dashboards](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards)). The copy does not change when the integration upgrades. The other side of this is that improvements the integration makes to the dashboard do not reach the copy either, so add a step to compare the original and the copy after integration upgrades. Manage the copies in Git ([06](../06-dashboards-as-code/)).

### Prebuilt detection rules

How you can change prebuilt rules depends on your subscription tier ([Customize prebuilt rules](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)).

| Tier | Direct edits | On update |
| --- | --- | --- |
| Stack Enterprise, Serverless Security Complete | Allowed (except Author and License) | Your edited fields are merged with Elastic's changes. Overlaps are marked Review required or Action required and you resolve them yourself |
| Other tiers | Not allowed. Only duplicates, exceptions and action settings | The update changes the rule to Elastic's version. Any earlier edits are overwritten |

On tiers without direct edits, run a duplicate of the rule and turn the original off. Even on tiers with direct edits, the more you edit, the more it costs to resolve conflicts on update. If an exception solves it, use an exception. From 9.1 you can revert a modified rule to Elastic's version, and from 9.5 you can view the change history and restore a previous revision ([Update prebuilt rules](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules)).

![A prebuilt rule with one tag added. It has a Modified Elastic rule badge, and clicking the badge shows the differences between Elastic's original and the current rule, field by field.](../../../../assets/change/prebuilt-rule-modified.jpg)

## Environments where managed assets were already edited

When you review an existing environment, managed assets have often already been modified. Clean them up in this order.

```mermaid
flowchart TB
  A["1. Export current definitions<br/>all managed assets"] --> B["2. Compare with reference definitions<br/>from a fresh install of the same version in a test environment"]
  B --> C["3. Sort the differences<br/>needed changes, mistakes, old temporary fixes"]
  C --> D["4. Move needed changes to @custom"]
  D --> E["5. Reinstall assets<br/>Reinstall in Fleet"]
  E --> F["6. Roll over and verify<br/>settings and mapping of the new backing index"]
```

1. Save the current definitions of all managed assets. Keep the responses of `GET _index_template/<name>`, `GET _component_template/<name>`, `GET _ingest/pipeline/<name>` and `GET _ilm/policy/<name>` as files.
2. Install the same versions of Elasticsearch and the integrations fresh in a test environment to get the reference definitions, and compare them with production. The content can differ even when `_meta` and `version` match, so compare the bodies.
3. Sort the differences. They are a mix of changes still needed, changes made by mistake, and temporary changes made during an incident and forgotten.
4. Move only the needed changes into `@custom` component templates, `@custom` pipelines and new ILM policies.
5. Reinstall the assets from the integration settings in Fleet to return the managed assets to their reference definitions. For built-in templates and pipelines, `PUT` the same name with the definition minus `version`, and the registry rewrites the built-in definition within seconds. In the 9.5.5 lab, changing only `_meta` of `logs@settings` and keeping `version` left the change in place; sending it again without `version` restored the original. A GET response sent back as is gets rejected because `created_date_millis` and `modified_date_millis` are system-managed properties, so remove those two fields first. The registry does not rewrite built-in ILM policies, so restore those by hand from the reference definition you got in the test environment.

![The integration Settings tab. Reinstall installs the Kibana and Elasticsearch assets again. On 9.5 this tab also has namespace index templates and Rollback, which returns to the previous version.](../../../../assets/change/fleet-reinstall-assets.jpg)

6. Roll over the target data streams and check the new backing index's settings and mapping, and the pipeline and ILM policy applied. Also check that documents are not piling up in the failure store.

## Checks before upgrading

For both [08. Major upgrades](../08-major-upgrade/) and minor upgrades, check the following.

- Have any managed assets been modified? If so, clean them up with the procedure above first
- Do any user templates override `logs-*` or `metrics-*` with a higher priority than the Fleet templates?
- Are there cloned integration templates? If so, they have to be brought in line with the new version's structure
- Do the release notes up to the target version mention changes to built-in templates, ILM policy names or integration index modes?
- Which integrations upgrade automatically?
- Do your own pipeline names overlap with the `@custom` convention?
- If you modified prebuilt rules, what survives an update at your subscription tier?

## Which mappings survive a rollback?

We started with the built-in logs template and no `logs@custom` on isolated 9.6.0. We added `proof_marker`, rolled over, removed the component and rolled over again. In two distinct streams the three generations showed the same sequence of **absent → present → absent**. Earlier generations kept their mappings.

One of three backing indices still had the field in each run. If no generation may retain it, check reindexing or expiry of older indices before declaring the rollback complete. We did not upgrade an integration package here.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [custom1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom1.json) · [custom2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/custom2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Put persistent transformations in a supported customization hook.**

Package upgrades can replace managed pipelines. Replay the same event before and after an upgrade. If a field disappears, check how the pipeline calls `@custom`.

</aside>

| Decision | Guide |
| --- | --- |
| Managed assets | Do not edit them. Upgrades and reinstalls overwrite them |
| Where to change things | Settings and mappings in an `@custom` component template, processing in an `@custom` pipeline, retention in a new ILM policy referenced from `@custom` |
| `@custom` scope | The narrowest level that does the job. A type-wide `logs@custom` also overrides integration-specific ILM policies |
| What goes into `@custom` | Settings unrelated to the data structure, such as shard count, ILM policy name and refresh interval. Mapping changes limited to new fields |
| Per-namespace settings | Namespace index templates from 9.5. Avoid cloning integration templates |
| User template priority | Below 100 with Fleet. Above 500 to override broad patterns without Fleet |
| Private pipeline names | Do not match the `@custom` naming pattern. Call them from an `@custom` pipeline |
| Dashboards, prebuilt rules | Duplicate and edit the copy. For rules, use an exception when that solves it |
| Environments already edited | Save the current definitions, compare them with reference definitions, move only the needed changes to `@custom`, then reinstall |

## References

- [Best practices for integration assets](https://www.elastic.co/docs/reference/fleet/integrations-assets-best-practices)
- [Fleet data streams](https://www.elastic.co/docs/reference/fleet/data-streams)
- [Namespace index templates](https://www.elastic.co/docs/reference/fleet/data-streams-namespace-custom)
- [Resolve overlapping index templates](https://www.elastic.co/docs/reference/fleet/data-streams-template-conflicts)
- [Index templates](https://www.elastic.co/docs/manage-data/data-store/templates)
- [Customize built-in ILM policies](https://www.elastic.co/docs/manage-data/lifecycle/index-lifecycle-management/tutorial-customize-built-in-policies)
- [Upgrade an integration](https://www.elastic.co/docs/reference/fleet/upgrade-integration)
- [Duplicate dashboards](https://www.elastic.co/docs/explore-analyze/dashboards/duplicate-dashboards)
- [Customize prebuilt rules](https://www.elastic.co/docs/solutions/security/detect-and-alert/customize-prebuilt-rules)
- [Update prebuilt rules](https://www.elastic.co/docs/solutions/security/detect-and-alert/update-prebuilt-rules)
