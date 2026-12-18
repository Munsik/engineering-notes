---
title: Elastic Stack
description: Design and operating decisions for building and running Search, Observability and Security on the Elastic Stack, organized into series by business problem.
translatedFrom: ace4fadbb9f2bf790c24078f42587d637fbb8745
---

Elastic delivers Search, Observability and Security on top of a single engine, Elasticsearch ([Elastic](https://www.elastic.co/)). The use cases differ, but all of them collect, store and search data, so most operating problems are shared: shard design, ingest architecture, incident response, change management.
These pages cover those problems, one business problem per series. For what each feature does, the official documentation is the place to go. These pages cover the settings and procedures you have to work out yourself when you build and run the platform.

None of this replaces Elastic's official documentation or support. It is what I checked and decided myself, so it may differ from Elastic's official position. For features and settings, the official documentation is the reference.

:::note[Scope]
- Elastic Stack 9.x. The official documentation was rechecked in November 2026, and what changed in 9.6 was checked again in December after 9.6.0 was released. Each series and article states the version it covers and the GA status of each feature.
- Differences between deployment types (self-managed, Elastic Cloud Hosted and others) are noted in each article.
:::

## Components covered

The Elastic Stack is a set of products for collecting, storing, searching and visualizing data. Every deployment includes Elasticsearch and Kibana, and ingest products such as Elastic Agent and Logstash are added depending on the use case ([The Elastic Stack](https://www.elastic.co/docs/get-started/the-stack)).

| Component | What it does | Main series |
| --- | --- | --- |
| Elasticsearch | Stores, searches and analyzes data. Runs as a cluster of nodes and stores each index as shards | [Data design](../data/), [Operations](../operations/), [Search](../search/), [Security and access control](../access/) |
| Kibana | UI, dashboards, alerting rules, Agent Builder and Workflows, Stack management | [Change management](../change/), [Alerting design](../detection/), [Anomaly Detection in Production](../ml/anomaly-detection/), [Search](../search/), [Security detection engineering](../security-detection/) |
| Elastic Agent and Fleet | An agent that collects logs, metrics and security data from hosts, and the tool that manages agents centrally | [Ingest](../ingest/), [Change management](../change/) |
| Logstash | Transforms and relays data | [Ingest](../ingest/) |
| Elastic Inference Service (EIS) | An Elastic Cloud service for embeddings, reranking and LLMs without ML nodes | [Search](../search/) |

## Components and series

The components are laid out in the order data flows through them, with the main series in parentheses. Change management and access control apply to every component.

```mermaid
flowchart LR
  S["Sources<br/>servers, devices, applications"] --> C
  subgraph X["Change management, access control: every component"]
    direction LR
    C["Elastic Agent, Fleet, Logstash<br/>(Ingest)"] --> E["Elasticsearch<br/>(Data design, Operations, Search)"]
    E --> K["Kibana<br/>(Alerting design, Anomaly Detection,<br/>Agent Builder and Workflows)"]
  end
```

## Series

| Series | Problems covered |
| --- | --- |
| [Data design](../data/) | Shard internals, storage footprint, shard count and bulk, data tiers and retention, mappings and field count, metrics (TSDS) |
| [Ingest](../ingest/) | Choosing a collector, where to parse, ingest without gaps, UDP syslog, count reconciliation, flow dashboards, sizing the ingest layer, Fleet at scale |
| [Operations](../operations/) | Routine checks, RED and YELLOW, node failures, full disks, slow clusters, heavy queries, recoverability, checks in air-gapped networks, the first 30 minutes of an incident |
| [Change management](../change/) | Making upgrades, configuration changes, templates and pipelines, and Kibana objects reversible, and managing them as code; default behavior that changes when upgrading from 9.5 to 9.6 |
| [Anomaly Detection in Production](../ml/anomaly-detection/) | Job design, reading results, handling noise, the operating loop and running many jobs for ML anomaly detection |
| [Alerting design](../detection/) | Rules you can trust when they stay quiet: no-data handling, late data, and monitoring rule execution and notification paths; what behaves differently when moving from Classic to Universal Alerting |
| [Security detection engineering](../security-detection/) | Choose SIEM use cases, triage alerts and compare rule conditions on the same 20 cases |
| [Search](../search/) | Choosing a query language, Query DSL and ES\|QL, Korean analysis (Nori) and the Synonyms API, the retrieval layer for semantic search and RAG, context assembly, model dependency, running Agent Builder and Workflows |
| [Security and access control](../access/) | Role and space design, DLS and FLS, audit logs, API key lifecycle, answering security review questions |

## Reading order

This is the order I recommend.

- If you are building a new cluster, read [Data design](../data/), [Ingest](../ingest/) and [Operations](../operations/) in that order. The shard and tier decisions in the first series feed into ingest sizing and operating thresholds.
- If several departments will share the cluster or a security review is coming, read [Security and access control](../access/) early in the build. Roles and permission fields are hard to change later.
- If you have just inherited a running cluster, start with [routine checks](../operations/01-daily-checks/) and [the first 30 minutes of an incident](../operations/10-incident-runbook/) in Operations.
- If you are putting alerts into production, start with [Alerting design](../detection/). If you also run anomaly detection jobs, continue with [Anomaly Detection in Production](../ml/anomaly-detection/). If you plan to move to Universal Alerting in 9.6, read [02](../detection/02-universal-alerting/) first.
- If an upgrade or a large change is coming up, start with [01 in Change management](../change/01-change-map/). If you are upgrading from 9.5 to 9.6, read [11](../change/11-upgrade-95-96/) first.
- If searches are slow or Korean search results look wrong, start with 01 in [Search](../search/). For RAG or agents, start with 06.
