---
title: Change management
description: Version upgrades, cluster configuration changes, data definition changes such as templates and pipelines, and Kibana object changes such as dashboards and rules, split into what can and cannot be rolled back, with safe procedures for changing them and ways to manage them as code.
translatedFrom: 4fdbe1518316c0cffd4ad20244a2a75ef64f3518
sidebar:
  label: Overview
  order: 0
---

An Elastic environment is never finished after the first build. Versions go up, integrations update, someone edits a template, and someone else changes a dashboard directly in production Kibana.
The trouble is that these changes are recorded in different places, or not recorded at all. A pipeline someone edited by hand is reset by an upgrade, dashboards in development and production slowly drift apart, and when you go to roll back, the previous state is nowhere to be found.
This series splits what changes into four layers and covers, for each layer, where the source of truth lives and how to apply and roll back changes.

:::note[Scope]
- Elasticsearch and Kibana 9.5.x (9.5.7 is the latest as of November 2026). The official documentation was rechecked in November 2026. Where features went GA in different 9.x versions, the text says so.
- 9.6.0 was released in December 2026. What changes when you upgrade from 9.5 to 9.6 is in [11](11-upgrade-95-96/), where I upgraded a local 9.5.7 node myself. The 9.6 changes that affect this series are described in [03](03-managed-assets/#when-upgrades-change-definitions), [04](04-data-definitions/#pipeline-size-and-count-limits), [06](06-dashboards-as-code/) and [08](08-major-upgrade/#known-issues-in-9x). Some were rechecked on an Elastic Cloud Hosted 9.6.0 lab on December 14, 2026, and each article's scope note says how far.
- Written for self-managed. Each article notes where Elastic Cloud Hosted (ECH), ECE and ECK differ.
- Sources are the official documentation, the API reference and the Elasticsearch and Kibana source code. Judgments and recommendations without a source come from my field experience, and anything not verified in the official documentation is marked "(unverified)".
- Commands and scripts are in [`labs/change/`](https://github.com/Munsik/engineering-notes/tree/main/labs/change) in the repository.
:::

## Four layers of change

```mermaid
flowchart LR
  P["Platform<br/>versions, JDK, nodes, certificates, license"] --> C["Cluster configuration<br/>cluster settings, roles, SLM, repositories"]
  C --> D["Data definitions<br/>templates, mappings, pipelines, ILM"]
  D --> K["Kibana objects and settings<br/>dashboards, rules, spaces, kibana.yml"]
  M["Managed assets<br/>installed and updated by Elastic"] -.-> D
  M -.-> K
```

Changes in an upper layer affect the layers below. Upgrading the version updates the built-in templates, and a changed template changes the fields a dashboard expects. So even when planning a single change, look at the layers below it too.

## Contents

| Stage | Article | Covers |
| --- | --- | --- |
| Foundation | [01. What changes and how to manage it](01-change-map/) | Source of truth for the four layers, changes you can and cannot roll back, tools for managing as code, drift checks, tracking who changed what |
| Procedure | [02. Change procedure](02-change-process/) | Classifying changes, environments, change plans, alert suppression, post-change checks, rollback decisions, checking for performance regressions |
| Data definitions | [03. Managed assets](03-managed-assets/) | Templates, pipelines, ILM policies, dashboards and prebuilt rules that upgrades overwrite, and changing their settings with `@custom` |
| Data definitions | [04. Data definition changes](04-data-definitions/) | When template, mapping, pipeline and ILM changes take effect, the APIs for checking in advance, impact analysis |
| Kibana | [05. Kibana objects and settings](05-kibana-objects/) | Rules for moving saved objects, rules and API keys, encryption keys, settings to pin in kibana.yml |
| Kibana | [06. Dashboard CI/CD](06-dashboards-as-code/) | A pipeline that keeps dashboards in Git with the Dashboards API and deploys them per environment |
| Cluster | [07. Cluster configuration changes](07-cluster-config/) | Replacing nodes, rolling restarts, certificates, licenses, JDK and plugins, cluster settings |
| Platform | [08. Major upgrades](08-major-upgrade/) | Alternatives given that you cannot roll back, preparation, component order, watching after the upgrade |
| Platform | [09. Security advisories](09-security-advisory/) | Reading advisories, version inventory, choosing a patch version, a report template |
| Platform | [10. Data migration](10-data-migration/) | Reindex from remote, snapshots, Logstash, comparing with re-collection and validating, cutover order |
| Platform | [11. 9.6 upgrade](11-upgrade-95-96/) | Check retention at first rollover, pipeline redeployment and vector decoding before cutover, even with no warnings |

## FAQ

| Question | Read first |
| --- | --- |
| After an upgrade, the ILM policy or pipeline I edited is gone | [03](03-managed-assets/) |
| I want to change an integration's shard count or retention | [03](03-managed-assets/#where-to-make-each-change) |
| I changed a template, but the data does not reflect it | [04](04-data-definitions/#when-changes-take-effect) |
| I need to change a field's type | [04](04-data-definitions/#breaking-and-non-breaking-changes) |
| I want to move dashboards from development Kibana to production | [05](05-kibana-objects/), [06](06-dashboards-as-code/) |
| A rule stopped after its owner left the company | [05](05-kibana-objects/#rules-and-api-keys) |
| I want to manage dashboards in Git | [06](06-dashboards-as-code/) |
| A certificate is about to expire | [07](07-cluster-config/#replacing-tls-certificates) |
| The upgrade will not be approved without a rollback plan | [08](08-major-upgrade/#comparing-rollback-alternatives) |
| After upgrading to 9.6, old TSDS indices are no longer deleted | [11](11-upgrade-95-96/#tsds-lifecycle) |
| After upgrading to 9.6, pipeline deployment fails with 400 | [11](11-upgrade-95-96/#pipeline-size-and-count) |
| A security advisory came out and I do not know whether it affects us | [09](09-security-advisory/) |
| I want to move data from OpenSearch or an old Elasticsearch | [10](10-data-migration/) |

## Reading order

If this is your first time, get the overall picture from 01 and 02, then move to the article for the problem you have now. If an upgrade is coming up, I recommend reading 03, 08 and 09 in a row. If you are going from 9.5 to 9.6, start with 11. Record the pipeline inventory and the vector coordinates the client decoded before deciding whether to switch.
