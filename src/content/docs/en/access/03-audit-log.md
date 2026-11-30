---
title: "Designing audit logs: what to record, where to keep it, and how to find it"
description: Elasticsearch and Kibana audit log design for answering who queried which data when and who changed permissions. The events recorded by default and which to add or drop, the change in how to enable it in 9.5, the setup that makes audit logs visible on Elastic Cloud Hosted, retention and search, and what to watch for when recording request bodies.
translatedFrom: 1c1adcc89ed88e4f6c2290836c411a77f33f5c9e
sidebar:
  label: 03. Audit logs
  order: 3
---

"Who looked at this data?" is a question asked after an incident. Without audit logs there is no way to answer it, and audit logs are off by default.
Turning them on is not the end either. The volume is large, so you choose what to record, and you decide together where to keep it, for how long, and how auditors will find what they need.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Official documentation rechecked in November 2026. How to enable it changed in 9.5, so both are described.
- Written from the official documentation. Audit logging is off in the lab (Elastic Cloud Hosted 9.5.5) and I have no permission to change the deployment settings, so I did not record real events. The only thing I checked in the lab is the ignore filter that is preset there.
:::

## Elasticsearch audit and Kibana audit

The two are enabled separately and recorded separately.

| | Elasticsearch audit | Kibana audit |
| --- | --- | --- |
| Records | Authentication success and failure, allowed and denied index and API access, changes to users, roles and API keys | Kibana logins, reads and changes of saved objects (dashboards, rules, cases and so on), space access |
| Location | `<clustername>_audit.json` on each node | An audit log file per Kibana instance |
| Setting | `xpack.security.audit.enabled` | `xpack.security.audit.enabled` (kibana.yml) |
| Event list | [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

When someone queries data in Discover, Kibana sends the search to Elasticsearch on the user's behalf. The data access is recorded in the Elasticsearch audit as `access_granted` under that user's name. The Kibana audit records which dashboard was opened. To answer "who saw what", turn both on.

## How to enable it

| Version | Elasticsearch | Kibana |
| --- | --- | --- |
| 9.4 and earlier | Set in `elasticsearch.yml` and restart the nodes | Set in `kibana.yml` and restart |
| 9.5 and later | Turn on and off with the cluster update settings API, no restart | Same as 9.4 and earlier |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.enabled": true
  }
}
```

On ECH, add `xpack.security.audit.enabled: true` to the Elasticsearch and Kibana user settings on the deployment edit page of the Cloud console. A plan change runs, and audit logs go to the monitoring deployment you set as the deployment's logging destination ([Enable audit logging](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)). On an ECH deployment without logging configured, turning audit on leaves nothing anywhere users can see. The order is: prepare the monitoring deployment, configure logs and metrics shipping, then turn on audit.

In the lab node settings, audit was off but ignore filters were already in place. They drop events from Cloud internal accounts (`found-internal-*`, `cloud-internal-*`, `autoops-agent` and others). They look like they are there so the log is not flooded with internal events the moment you turn it on.

## What to record

The default events are `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted` and `security_config_change` ([Auditing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)).

`access_granted` is most of the volume, because one request produces several events across several nodes. There are two ways to reduce it.

| Method | Setting | Use when |
| --- | --- | --- |
| By event type | `xpack.security.audit.logfile.events.exclude` | You do not need a whole event type |
| By principal and target | `xpack.security.audit.logfile.events.ignore_filters.<policy>.users`, `.realms`, `.roles`, `.indices`, `.actions` | Dropping high-volume principals that are not audit targets, such as ingest and monitoring accounts |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.logfile.events.ignore_filters.ingest.users": ["svc-fleet-output", "svc-logstash"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.indices": ["logs-*", "metrics-*"]
  }
}
```

An ignore policy drops only events that match all of its conditions. The setting above drops only "ingest accounts writing to logs and metrics", and still records those accounts touching any other index. `security_config_change` (changes to users, roles and API keys) cannot be dropped by an ignore policy, so permission changes are always recorded.

### Request bodies

With `xpack.security.audit.logfile.events.emit_request_body: true`, REST request bodies are added to events. That lets you record what was searched, but keep two things in mind.

- The search terms themselves may be personal data. The official documentation warns that sensitive data can be recorded in plain text in request bodies (passwords in security APIs are filtered). Restrict access to the audit log as tightly as to the data itself.
- Volume goes up a lot. Bulk indexing request bodies are recorded too, so drop ingest accounts with an ignore policy first.

## Where to keep it and for how long

| Item | Recommended setup |
| --- | --- |
| Location | A separate monitoring cluster or SIEM, not the production cluster, so production admins cannot delete their own trail |
| Collection | Self-managed: collect the audit log files with the Elasticsearch integration in Elastic Agent. ECH: sent automatically to the logging destination deployment |
| Retention | ILM matching internal rules and legal requirements (for example, how long access records must be kept). Older records move to the frozen tier with searchable snapshots, cheaper and still searchable |
| Access | Read only for the auditor role. Not for operator roles |
| Integrity | Snapshots in a separate repository, and no delete privilege on the audit indices even for auditors |

## Audit questions as queries

Prepare the questions auditors ask most often as queries. The queries below assume audit logs collected with the Elasticsearch integration in Elastic Agent. I could not turn on audit in the lab, so the field names were not checked against a real index (unverified). They are based on values in the audit event documents such as `event.action` and `user.name`; adjust them to the mapping of the index you collect into.

```sql
// Users who accessed an index and how often (last 7 days)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days
  AND event.action == "access_granted"
  AND elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT(*) BY user.name
| SORT requests DESC
```

```sql
// Permission changes (roles, API keys, role mappings)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND event.action == "security_config_change"
| KEEP @timestamp, user.name, elasticsearch.audit.put, elasticsearch.audit.delete, elasticsearch.audit.create, elasticsearch.audit.invalidate
| SORT @timestamp DESC
```

```sql
// Users and sources with many authentication failures
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| STATS failures = COUNT(*) BY user.name, source.ip
| WHERE failures > 10
```

Turn the last query into a rule. How to keep alerting rules from failing quietly is covered in [Detection and alerting 01](../../detection/01-trustworthy-alerting/).

## Decision guide

| Decision | Guide |
| --- | --- |
| Scope | Both Elasticsearch and Kibana |
| Default events | Keep. Reduce `access_granted` volume by dropping ingest and monitoring accounts with an ignore policy |
| Request bodies | Only when you must audit search terms. If on, restrict access to the audit log as tightly as to the data |
| Location | Separate from the production cluster |
| Retention | ILM for the required period, frozen tier for older data |
| Audit questions | Accessors, permission changes and authentication failures prepared as queries and rules |
