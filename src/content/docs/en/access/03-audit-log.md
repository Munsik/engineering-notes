---
title: "Tracing data access with Elasticsearch and Kibana audit logs"
description: "Run a test search and a permission change, then compare both audit logs. Check what sensitive data a request body could expose before logging it."
translatedFrom: 0d1ed05460ad09c3765a2ffe49b615dc9310c153
sidebar:
  label: 03. Audit logs
  order: 3
---

An auditor wants to know who saw a particular document. You have a sign-in event and a search request. Can you establish that the response included the document? That distinction determines what to log and how long to keep it.

:::note[Correction · December 19, 2026]
The earlier query labeled expanded rows as events. It now reports matching rows and rows without a request ID separately.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.x. Official documentation rechecked in November 2026. How to enable it changed in 9.5, so both are described.
- I turned on Elasticsearch audit in an Elastic Cloud Hosted 9.5.5 lab and checked it against real events. I enabled audit with `PUT _cluster/settings` and set the deployment itself as the Logs and metrics destination. The original four queries ran against those events. The revised aggregation below was tested separately with synthetic fields on 9.6.0. I produced the authentication failures by entering wrong passwords on the Kibana login page. Kibana audit was not turned on. The current examples are in [`labs/access/03-audit-log.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/access/03-audit-log.console).

The [self-managed matrix](https://www.elastic.co/subscriptions) excludes both Elasticsearch and Kibana audit logging from Basic. For ECH, check the [deployment steps](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs) and your subscription.
:::

[Key takeaway](#key-takeaway)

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

On ECH, add `xpack.security.audit.enabled: true` to the Elasticsearch and Kibana user settings on the deployment edit page of the Cloud console. A plan change runs, and audit logs go to the monitoring deployment you set as the deployment's logging destination ([Enable audit logging](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)). The order is: prepare the monitoring deployment, configure logs and metrics shipping, then turn on audit.

This is what happened when I tried it in the ECH 9.5.5 lab:

- The `PUT _cluster/settings` call above also turned on Elasticsearch audit. Nothing restarted.
- Before logs and metrics shipping was on, turning on audit left nothing in the cluster. Users cannot open the audit file on the nodes.
- Once the destination was set to the same deployment, an `elastic-cloud-logs-9` data stream appeared and audit events arrived within a minute as `event.dataset: elasticsearch.audit`. They are collected by the Filebeat Elasticsearch module (`fileset.name: audit`), so the field names are the same as with the Elastic Agent integration.
- In production, ship to a separate monitoring deployment. If you ship to the same deployment, the production cluster admins can delete their own trail.

In the lab node settings, audit was off but ignore filters were already in place. They drop events from Cloud internal accounts (`found-internal-*`, `cloud-internal-*`, `autoops-agent` and others). They look like they are there so the log is not flooded with internal events the moment you turn it on.

Volume was still high. Of the roughly 22,000 events recorded in the first few minutes, about 70% came from Kibana's service account `elastic/kibana`. The default ignore list only has the older Kibana account name (`found-internal-kibana4-server`), not this one. Dropping this account with an ignore policy cuts volume a lot, but you also lose the work Kibana does with its own privileges (task manager, saved objects, field list lookups). Data a user queries through Kibana is recorded separately under that user's name. In the lab, ES|QL queries were recorded under the name of the user logged in through SAML. I keep the account at first, watch the volume for about a month, and then decide.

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

An ignore policy drops only events that match all of its conditions. The setting above drops only "ingest accounts writing to logs and metrics", and still records those accounts touching any other index. `security_config_change` (changes to users, roles and API keys) cannot be dropped by an ignore policy. It can still disappear if the whole event type is removed with `events.exclude` ([Logfile audit events ignore policies](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/logfile-audit-events-ignore-policies)), so add "this event is not in the exclude list" to your checks.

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

Prepare the questions auditors ask most often as queries. The queries below assume audit logs collected with the Elasticsearch integration in Elastic Agent. I checked the field names against the integration's ingest pipeline and field definitions (the `elasticsearch` package in elastic/integrations, `data_stream/audit`, main branch in December 2026).
On ECH, change only the `FROM` line. The field names are the same, and this is how I ran them in the ECH 9.5.5 lab:

```sql
FROM elastic-cloud-logs-*
| WHERE event.dataset == "elasticsearch.audit"
```

The integration changes the fields of the original audit event like this:

| Original audit event | Document collected by the integration | Note |
| --- | --- | --- |
| `event.type` (`transport`, `rest`, `security_config_change`, and so on) | `elasticsearch.audit.layer` | `event.type` holds a different value |
| `event.action` (`access_granted`, `put_role`, and so on) | `event.action` | |
| `action` (transport action name) | `elasticsearch.audit.action` | For example `cluster:admin/xpack/security/role/put` |
| `request.id` | `elasticsearch.audit.request.id` | Ties events from the same request together |
| The user being changed (`put.user.name`, `change.disable.user.name`, and so on) | `user.name` | Not the person who made the change |
| The change details under `put` | Removed | The raw event stays in `message` |

```sql
// Users who accessed an index and how many requests (last 7 days)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 7 days AND event.action == "access_granted"
| MV_EXPAND elasticsearch.audit.indices
| WHERE elasticsearch.audit.indices LIKE "logs-hr-*"
| STATS requests = COUNT_DISTINCT(elasticsearch.audit.request.id), matched_rows = COUNT(*), missing_rows = COUNT(*) WHERE elasticsearch.audit.request.id IS NULL BY user.name
| SORT requests DESC
```

`elasticsearch.audit.indices` holds several values when one request touches several indices. ES|QL functions return `null` on multivalued fields unless documented otherwise ([Multivalued fields](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields)), so expand the field with `MV_EXPAND` before filtering.

One event matching two indices contributes twice to `matched_rows`. In [two runs with four synthetic events on 9.6.0](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting), each run returned five matching rows. One lacked a request ID. The other four covered two distinct IDs. The aggregation cannot tell us which request the unassigned row belongs to.

The default precision threshold for [COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) is 3,000. Counts below it can still be approximate. For a full audit, reconcile the IDs against the original request list and investigate events without IDs separately.

```sql
// Permission changes (users, roles, role mappings, API keys)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

`user.name` in this query is the user that was changed. Events for role, role mapping and API key changes have an empty `user.name`. The integration removes the content under `put`, so read the changed role name from the raw event in `message`. Up to 9.5, `security_config_change` events carry no field for the person who made the change. From 9.6, `xpack.security.audit.logfile.events.emit_security_config_change_actor` adds it, and it defaults to `false` ([Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events)). Find the person in the `access_granted` event with the same `request.id`. Group the two events by `request.id` and each row shows what changed and who changed it.

```sql
// Permission changes and who made them (grouped by request.id)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days
  AND (elasticsearch.audit.layer == "security_config_change"
       OR (event.action == "access_granted" AND elasticsearch.audit.action LIKE "cluster:admin/xpack/security/*"))
| EVAL change = CASE(elasticsearch.audit.layer == "security_config_change", event.action),
       target = CASE(elasticsearch.audit.layer == "security_config_change", user.name),
       actor = CASE(event.action == "access_granted", user.name)
| STATS changed_at = MIN(@timestamp), change = VALUES(change), target = VALUES(target), actor = VALUES(actor)
    BY elasticsearch.audit.request.id
| WHERE change IS NOT NULL
| SORT changed_at DESC
```

This is the result in the lab after creating a role and a role mapping, disabling and re-enabling a user, and creating an API key.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (empty) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (empty) | `elastic` |
| `put_role` | (empty) | `elastic` |

Do not look only at `access_granted` for `cluster:admin/xpack/security/*`. Kibana calls `has_privileges` and `authenticate` on almost every request, so filtering on that action alone returns little else. `VALUES` is GA from Stack 9.4.

For requests that came through Kibana, `source.ip` was an internal address on the Kibana side, not the user's machine. The user's address is in `client.ip` in the Kibana audit ([Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events)).

```sql
// Users with many authentication failures
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| EVAL via_kibana_login = elasticsearch.audit.opaque_id LIKE "*kibana:application:security_login*"
| STATS failures = COUNT(*), sources = COUNT_DISTINCT(source.ip), kibana_login = COUNT(CASE(via_kibana_login, 1, null))
    BY user.name
| WHERE failures > 10
```

I checked this in the lab after entering a wrong password five times for the `elastic` user on the Kibana login page. All five were recorded as `authentication_failed` with `user.name` set to `elastic`. `opaque_id` contained `kibana:application:security_login`, which tells you the attempt came from the Kibana login page. `source.ip` changed between four internal addresses over the five attempts. Kibana authenticates against Elasticsearch on the user's behalf, so `source.ip` is an address on the Kibana side, not the user's machine. Grouping by `user.name, source.ip`, as the first version of this query did, split the failures by address, and no group went above two. The query above groups by user name only and just counts how many addresses there were. The address of the machine that tried to log in is in `client.ip` in the Kibana audit.

A wrong API key is recorded differently. I sent 12 requests from the browser through Kibana with a wrong API key, and they were recorded as 12 `anonymous_access_denied` events without a user name, not as `authentication_failed`. To catch API key guessing, count `anonymous_access_denied` separately.

Turn this query into a rule. How to keep alerting rules from failing quietly is covered in [Detection and alerting 01](../../detection/01-trustworthy-alerting/).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test whether the audit trail answers the question.**

Run a read and a privilege change with a test account, then locate the actor and target across the Kibana and Elasticsearch logs. If you need query details, assess sensitive data exposure before logging request bodies.

</aside>

| Decision | Guide |
| --- | --- |
| Scope | Both Elasticsearch and Kibana |
| Default events | Keep. Reduce `access_granted` volume by dropping ingest and monitoring accounts with an ignore policy |
| Request bodies | Only when you must audit search terms. If on, restrict access to the audit log as tightly as to the data |
| Location | Separate from the production cluster |
| Retention | ILM for the required period, frozen tier for older data |
| Audit questions | Accessors, permission changes and authentication failures prepared as queries and rules |
