---
title: Elastic Stack
description: Design and operating decisions for building and running Search, Observability and Security on the Elastic Stack, organized into collections by business problem.
translatedFrom: 2365bac78b831014792d3479ddccb63ea013aa6b
---

Elastic delivers Search, Observability and Security on top of a single engine, Elasticsearch ([Elastic](https://www.elastic.co/)). The use cases differ, but all of them collect, store and search data, so most operating problems are shared: shard design, ingest architecture, incident response, change management.
This area covers those problems, one business problem per collection. For what each feature does, the official documentation is the place to go. These pages cover the settings and procedures you have to work out yourself when you build and run the platform.

:::note[Scope]
- Elastic Stack 9.x. The official documentation was rechecked in November 2026. Each collection and article states the version it covers and the GA status of each feature.
- Differences between deployment types (self-managed, Elastic Cloud Hosted and others) are noted in each article.
:::

## Components covered

The Elastic Stack is a set of products for collecting, storing, searching and visualizing data. Every deployment includes Elasticsearch and Kibana, and ingest products such as Elastic Agent and Logstash are added depending on the use case ([The Elastic Stack](https://www.elastic.co/docs/get-started/the-stack)).

| Component | What it does | Main collections |
| --- | --- | --- |
| Elasticsearch | Stores, searches and analyzes data. Runs as a cluster of nodes and stores each index split into shards | [Data design](../data/), [Operations](../operations/), [Anomaly Detection in Production](../ml/anomaly-detection/), [Search](../search/) |
| Kibana | UI, dashboards, alerts, Stack management | [Change management](../change/), [Anomaly Detection in Production](../ml/anomaly-detection/), [Search](../search/) |
| Elastic Agent and Fleet | Collects logs, metrics and security data from hosts. Fleet manages the agents centrally | [Ingest](../ingest/), [Change management](../change/) |
| Logstash | Transforms and forwards data | [Ingest](../ingest/) |

## Components and collections

Components are shown in the order data flows through them, with the main collections in parentheses. Change management covers every component.

```mermaid
flowchart LR
  S["Sources<br/>servers, devices, applications"] --> C
  subgraph X["Change management: every component"]
    direction LR
    C["Elastic Agent, Fleet, Logstash<br/>(Ingest)"] --> E["Elasticsearch<br/>(Data design, Operations,<br/>Anomaly Detection, Search)"]
    E --> K["Kibana<br/>(Anomaly Detection)"]
  end
```

## Collections

| Collection | Problems covered |
| --- | --- |
| [Data design](../data/) | Inside a shard, storage footprint, shard count and bulk, data tiers and retention |
| [Ingest](../ingest/) | Choosing a collector, where to parse, ingest without gaps, UDP syslog, count reconciliation, sizing the ingest layer, running Fleet at scale |
| [Operations](../operations/) | Routine checks, RED and YELLOW, node failures, full disks, slowdowns, recoverability, diagnostics in air-gapped networks, the first 30 minutes of an incident |
| [Change management](../change/) | Keeping upgrades, configuration changes, templates, pipelines and Kibana objects reversible and managed as code |
| [Anomaly Detection in Production](../ml/anomaly-detection/) | Designing ML anomaly detection jobs, reading the results, handling noise, day-to-day operations |
| [Search](../search/) | Choosing a query language, keeping Query DSL and ES\|QL queries light, the Korean analyzer (Nori) and user dictionaries, running the Synonyms API |

## Reading order

This is the order I recommend.

- If you are building a new cluster, read [Data design](../data/), [Ingest](../ingest/) and [Operations](../operations/) in that order. The shard and tier decisions in the first collection feed into ingest sizing and operating thresholds.
- If you have just inherited a running cluster, start with [routine checks](../operations/01-daily-checks/) and [the first 30 minutes of an incident](../operations/10-incident-runbook/) in Operations.
- If an upgrade or a large change is coming up, start with [01 in Change management](../change/01-change-map/).
- If you are rolling out anomaly detection, read [Anomaly Detection in Production](../ml/anomaly-detection/) from the beginning.
- If searches are slow or Korean search results look wrong, start with 01 in [Search](../search/).
