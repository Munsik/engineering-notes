---
title: "Tracing data access with Elasticsearch and Kibana audit logs"
description: "Run a test search and a permission change, then compare both audit logs. Check what sensitive data a request body could expose before logging it."
translatedFrom: ebac77da799bb90fdce7ebb44f359500f8942c31
sidebar:
  label: 03. Audit logs
  order: 3
---

An auditor wants to know who saw a particular document. You have a sign-in event and a search request. Can you establish that the response included the document? That distinction determines what to log and how long to keep it.

:::note[Correction · December 19, 2026]
The previous example could hide reads as well as writes. The revision tests a write action filter and identifies the event needed to capture an authenticated request body.
:::

:::note[Correction · December 19, 2026]
The earlier query labeled expanded rows as events. It now reports matching rows and rows without a request ID separately. I also excluded missing request IDs from actor attribution and removed historical account shares and failure counts that could not be checked against raw events.
:::

:::note[Scope]
- Checked December 20, 2026. Audit logging is generally available for Elasticsearch and Kibana 9.6 on self-managed deployments and Elastic Cloud Hosted (ECH). The default is `false` in both [Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings) and [Kibana](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings). Enable each separately.
- [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) for performance analysis is in preview from Stack 9.4 and unavailable on Serverless. The experiments here use audit events.
- The 9.5.5 ECH lab used Elasticsearch auditing only. The original raw events are unavailable, so the examples below cannot establish volumes or proportions. I tested the revised aggregations with synthetic events on 9.6.0. The [current queries](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/03-audit-log.console) use the ECH collection path.

The [self-managed matrix](https://www.elastic.co/subscriptions) excludes both Elasticsearch and Kibana audit logging from Basic. The [ECH matrix](https://www.elastic.co/subscriptions/cloud) does not name a minimum tier for these two features. Verify eligibility for your deployment using the [deployment steps](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs) and your subscription.
:::

[Key takeaway](#key-takeaway)

## Elasticsearch audit and Kibana audit

Use the event lists below to choose which actions to collect. Some events require explicit configuration.

| | Elasticsearch audit | Kibana audit |
| --- | --- | --- |
| Records | Authentication success and failure, allowed and denied index and API access, changes to users, roles and API keys | Kibana logins, reads and changes of saved objects (dashboards, rules, cases and so on), space access |
| Location | `<clustername>_audit.json` on each node | An audit log file per Kibana instance |
| Setting | `xpack.security.audit.enabled` | `xpack.security.audit.enabled` (kibana.yml) |
| Event list | [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

Elasticsearch records `access_granted` when the user has permission to attempt the action. A Kibana saved object read can identify a dashboard, but neither event lists the documents returned by a search. To establish that a particular document was returned, match its ID to the response for that request. Even that does not establish that a person read it.

### Why the request ID matters

In a [local 9.6.0 trial](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation), we indexed seven documents on one shard on a single node. We sent two different searches and reversed their order for the second run.

| Lab request | Grants, runs 1 / 2 | Response, runs 1 / 2 |
| --- | --- | --- |
| Search for an existing document | 2 / 2 | One hit with ID 0 in each run |
| Search for an absent document | 2 / 2 | No hits in either run |

Both requests produced the same number of grants. If two grants are all you have for a search under investigation, either result is possible. The document ID in the example belongs only to that lab response. Use the request ID to locate the response you are investigating. Without it, which documents came back remains unknown.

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

On ECH, add `xpack.security.audit.enabled: true` to the Elasticsearch and Kibana user settings on the deployment edit page of the Cloud console. A plan change runs, and audit logs go to the monitoring deployment you set as the deployment's logging destination ([Enable audit logging](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs)). Prepare the monitoring deployment and configure log shipping before enabling auditing.

In the ECH 9.5.5 lab I used the same deployment as the logging destination. In production, consider a separate monitoring deployment with independent deletion privileges. If no events arrive, check auditing and log shipping separately, then look for `event.dataset: elasticsearch.audit` at the destination.

Before excluding the Kibana service account `elastic/kibana`, compare volumes by account over the same interval. Check whether you could still investigate work performed under Kibana's own privileges.

## What to record

The default events are `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted` and `security_config_change` ([Auditing settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings)).

A single request can produce multiple `access_granted` events. Count requests and events separately over the same interval before choosing exclusions.

| Method | Setting | Use when |
| --- | --- | --- |
| By event type | `xpack.security.audit.logfile.events.exclude` | You do not need a whole event type |
| By principal and target | `xpack.security.audit.logfile.events.ignore_filters.<policy>.users`, `.realms`, `.roles`, `.indices`, `.actions` | Dropping high-volume principals that are not audit targets, such as ingest and monitoring accounts |

```json
PUT _cluster/settings
{
  "persistent": {
    "xpack.security.audit.logfile.events.ignore_filters.ingest.users": ["svc-fleet-output", "svc-logstash"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.indices": ["logs-*", "metrics-*"],
    "xpack.security.audit.logfile.events.ignore_filters.ingest.actions": ["indices:data/write/*"]
  }
}
```

An event must match every condition in a policy. Omitting `actions` here could hide reads by the same accounts on the same indices. An ignore policy cannot suppress `security_config_change`.

In [two single-node 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/audit), a synthetic user wrote a document to each of two indices and read each document back. Every search returned one hit. Filtering by user and index alone removed the matching `access_granted` events for the target read. The control read still had them. Adding the write action filter restored the grants for both reads. Each target write still produced one `indices:data/write/bulk` grant without an index attribute. Check individual requests before rolling out an exclusion. These observations cover local Elasticsearch Docker output only.

### Request bodies

The Elasticsearch setting `xpack.security.audit.logfile.events.emit_request_body` defaults to `false`.

To capture the body of an authenticated REST request, follow the [HTTP request body audit procedure](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/auditing-http-request-bodies). Add `authentication_success` to the existing include list and set `xpack.security.audit.logfile.events.emit_request_body: true`. The event is absent from the default list. The body does not show which documents came back.

- The search terms themselves may be personal data. The official documentation warns that sensitive data can be recorded in plain text in request bodies. Restrict access to the audit log as tightly as to the data itself.
- Test exposure and added storage with synthetic requests. An index and action filter cannot protect a sensitive payload if those fields are absent from the authentication event.

## Where to keep it and for how long

| Item | Recommended setup |
| --- | --- |
| Location | A separate monitoring cluster or SIEM, not the production cluster, so production admins cannot delete their own trail |
| Collection | Use the Elasticsearch integration in Elastic Agent on self-managed nodes. For ECH, enable shipping and verify delivery at the destination. |
| Retention | Set a retention period with the audit team. Test retrieval and expiry on a sample before relying on the policy. |
| Access | Read only for the auditor role. Not for operator roles |
| Integrity | Snapshots in a separate repository, and no delete privilege on the audit indices even for auditors |

## Audit questions as queries

The examples assume the Elasticsearch integration in Elastic Agent. Compare one collected document from your installed package with the field mappings in the [audit event pipeline](https://github.com/elastic/integrations/blob/main/packages/elasticsearch/data_stream/audit/elasticsearch/ingest_pipeline/pipeline-json.yml).
If your ECH logs use the collection path below, replace the first line of each query with these two lines.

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
| Details under `put` | Object removed | Check the ingested `message` or the retained source for the original record. |

```sql
// Estimate distinct IDs in grant events for matching indices over seven days, including writes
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

[Starting in 9.6](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events), `xpack.security.audit.logfile.events.emit_security_config_change_actor` controls actor attribution. In [both 9.6.0 trials](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) the raw `put_role` event omitted `user.name` under the default and explicit `false`. Only `true` recorded the acting account. All three conditions identified the target in `put.role.name`.

The query below assumes attribution is off and the pipeline maps a user change target to `user.name`. Compare a raw record with its ingested copy to locate the actor and target. Look for the acting account in `access_granted` with the same `request.id`. A missing ID or several candidates leaves attribution unresolved.

```sql
// Permission changes and who made them (grouped by request.id)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days
  AND elasticsearch.audit.request.id IS NOT NULL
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

In [two tests on 9.6.0](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping), an unrelated access event and a change with no request ID grouped together and falsely implicated another user. Excluding missing IDs left only the pair with a shared ID. The table illustrates how to read the fields for different changes.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (empty) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (empty) | `elastic` |
| `put_role` | (empty) | `elastic` |

An `access_granted` event shows authorization. Look for the corresponding `security_config_change` event before attributing a recorded change.

For requests routed through Kibana, Elasticsearch may see an intermediary in `source.ip`. Compare `client.ip` in [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) with proxy records.

```sql
// Users with many authentication failures
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 1 day AND event.action == "authentication_failed"
| EVAL via_kibana_login = elasticsearch.audit.opaque_id LIKE "*kibana:application:security_login*"
| STATS failures = COUNT(*), sources = COUNT_DISTINCT(source.ip), kibana_login = COUNT(CASE(via_kibana_login, 1, null))
    BY user.name
| WHERE failures > 10
```

The threshold of ten is illustrative. We split [eleven synthetic failure events](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping) for one user across two addresses. In both runs, grouping by address as well gave six and five events, so neither group crossed the threshold. Grouping by user alone returned eleven events, eight with our simulated login marker. Check your raw events for that marker before relying on it.

This query counts only `authentication_failed`. Review `anonymous_access_denied` separately. That event alone cannot identify the credential type.

Turn this query into a rule. How to keep alerting rules from failing quietly is covered in [Detection and alerting 01](../../detection/01-trustworthy-alerting/).

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Two search grants cannot tell you how many documents were returned. Check the response to that search.**

A search returning no hits and one returning a single document each generated two grants. Finding the document ID among the hits in that same response adds evidence beyond the grant. It establishes that the result included the document. It cannot show whether the user read it. If the response is unavailable, leave the return unconfirmed. For permission changes, join by request ID and keep records with missing IDs separate.

</aside>

| Decision | Guide |
| --- | --- |
| Scope | Both Elasticsearch and Kibana |
| Default events | Check volume by account. Test that exclusions preserve the records needed for investigations. |
| Request bodies | Only when you must audit search terms. If on, restrict access to the audit log as tightly as to the data |
| Location | Separate from the production cluster |
| Retention | Set a retention period with the audit team. Test retrieval and expiry on a sample before relying on the policy. |
| Audit questions | Accessors, permission changes and authentication failures prepared as queries and rules |
