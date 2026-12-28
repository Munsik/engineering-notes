---
title: "Tracing data access with Elasticsearch and Kibana audit logs"
description: "Distinguish permission to search from evidence that a document was returned. Check who requested a permission change, what it targeted and whether to log sensitive request bodies."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. Audit logs
  order: 3
tags: [audit, access]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

An auditor wants to know who saw a particular document. You have a sign-in event and a search request. Can you establish that the response included the document? That distinction determines what to log and how long to keep it.

:::note[Correction · December 19, 2026]
The previous example could hide reads as well as writes. The revision tests a write action filter and identifies the event needed to capture an authenticated request body.
:::

:::note[Correction · December 19, 2026]
The earlier query labeled expanded rows as events. It now reports matching rows and rows without a request ID separately. I also excluded missing request IDs from actor attribution and removed historical account shares and failure counts that could not be checked against raw events.
:::

:::note[Scope]
- We checked the documentation against the archived results on December 28, 2026. Audit logging is generally available for Elasticsearch and Kibana 9.6 on self-managed deployments and Elastic Cloud Hosted (ECH). The default is `false` in both [Elasticsearch](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings) and [Kibana](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings). Enable each separately.
- [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) for performance analysis is in preview from Stack 9.4 and unavailable on Serverless. The experiments here use audit events.
- The Elastic Cloud Hosted 9.5.5 lab enabled Elasticsearch auditing only. We no longer have its raw events to verify counts or proportions. The 9.6.0 audit records and aggregations over synthetic events below come from separate tests. The [archived queries](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/03-audit-log.console) use the ECH collection path.

The [self-managed matrix](https://www.elastic.co/subscriptions) excludes both Elasticsearch and Kibana audit logging from Basic. The [ECH matrix](https://www.elastic.co/subscriptions/cloud) does not name a minimum tier for these two features. Verify eligibility for your deployment using the [deployment steps](https://www.elastic.co/docs/deploy-manage/security/logging-configuration/enabling-audit-logs) and your subscription.
:::

[Key takeaway](#key-takeaway)

## Elasticsearch audit and Kibana audit

Use the event lists below to choose which actions to collect. Some events require explicit configuration.

| Item | Elasticsearch audit log | Kibana audit log |
| --- | --- | --- |
| Events available | Authentication success or failure, grants and denials for indices and APIs, changes to users, roles and API keys | Logins, reads and changes of saved objects such as dashboards, rules and cases, and access to spaces |
| Self-managed default output | A `<clustername>_audit.json` file per node | A file per instance. Check the audit appender and forwarding settings for the actual destination. |
| Setting | `xpack.security.audit.enabled` | `xpack.security.audit.enabled` (kibana.yml) |
| Event lists | [Elasticsearch audit events](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events) | [Kibana audit events](https://www.elastic.co/docs/reference/kibana/kibana-audit-events) |

Elasticsearch records `access_granted` when an action is authorized. Even with a Kibana dashboard read, these events cannot tell you which documents came back. Match both `_index` and `_id` on each hit in the response to the same search. Different indices can contain the same ID.

If the investigation concerns a field such as salary, verify that the response actually included it. Evidence of a search hit, delivery of its contents to the client and a person reading those contents are separate questions.

### Why the request ID matters

Each of the two [local 9.6.0 Trial runs](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation) used a fresh node with seven synthetic documents on one primary and no replicas. We searched once for an existing ID and once for an absent ID with `_source: false`, reversing the order in run two. Each run preserved 23 request and response pairs and 10 audit events linked to five tagged requests. The table compares just the two searches in each run.

| Lab request | Grant events, run 1 / run 2 | Hits, run 1 / run 2 |
| --- | --- | --- |
| Search for an existing ID | 2 / 2 | One hit with ID 0 / one hit with ID 0 |
| Search for an absent ID | 2 / 2 | 0 / 0 |

Each search generated two grants, one for the search action and one for the query phase. The one-hit response identified ID 0 in `notes-correlation` without returning the document body. The grant and hit counts for each search were the same in both runs. Neither the example ID nor the number of grants predicts the outcome of another search.

We matched audit events by a tag on each request and checked the response captured with that request. Do not assume the audit log’s `request.id` automatically appears in the search response. If you cannot distinguish retries or background searches, or the relevant response is missing, leave the returned documents unconfirmed.

[Key takeaway](#key-takeaway)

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

The example above applies to Elasticsearch 9.5 and later. Record the current settings and destination before testing. Preserve the events required by the existing audit policy. Afterward, restore the settings you changed to their prior values and check delivery again.

On ECH, prepare the monitoring deployment and configure log and metric shipping first. Follow the [audit logging procedure](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/enabling-audit-logs) to edit the deployment in the Cloud console and add `xpack.security.audit.enabled: true` to the user settings of both Elasticsearch and Kibana. After the plan change completes, check that the monitoring deployment receives audit logs from both products.

In the ECH 9.5.5 lab I used the same deployment as the logging destination. In production, consider a separate monitoring deployment with independent deletion privileges. If no events arrive, check auditing and log shipping separately, then look for `event.dataset: elasticsearch.audit` at the destination.

Before excluding the Kibana service account `elastic/kibana`, compare volumes by account over the same interval. Check whether you could still investigate work performed under Kibana's own privileges.

## What to record

Elasticsearch includes `access_denied`, `access_granted`, `anonymous_access_denied`, `authentication_failed`, `connection_denied`, `tampered_request`, `run_as_denied`, `run_as_granted` and `security_config_change` by default. Check the active include and exclude lists in the [audit settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/auding-settings).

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

Within one policy an event must match every condition to be excluded. Omitting `actions` here can hide reads by the same accounts on the target indices. These ignore policies do not apply to `security_config_change`.

In a [separate single-node 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/audit), a synthetic account wrote a document to each of two indices and read each one back. We examined 22 responses and 34 grant events in each of two runs. Each search returned one hit. Filtering by account and index alone removed the grants for the target read and left those for the control read. Adding the write action condition restored the grants for both reads.

Even then, each run retained one `indices:data/write/bulk` grant without an index attribute for the target write. These observations cover local Elasticsearch container output only. Before and after applying an exclusion, verify that required reads are still logged and separately confirm delivery to the collection destination.

### Request bodies

The Elasticsearch setting `xpack.security.audit.logfile.events.emit_request_body` defaults to `false`.

If you need the body of an authenticated REST request, follow the [HTTP request body audit procedure](https://www.elastic.co/docs/deploy-manage/monitor/stack-audit-logging/auditing-http-request-bodies). The coordinating node’s REST layer emits `authentication_success`, which is absent from the default list. Add it to the existing include list and set `xpack.security.audit.logfile.events.emit_request_body: true`. This captures what the caller submitted. It cannot tell you which documents came back.

- The search terms themselves may be personal data. The official documentation warns that sensitive data can be recorded in plain text in request bodies. Restrict access to the audit log as tightly as to the data itself.
- Test exposure and added storage with synthetic requests. An index and action filter cannot protect a sensitive payload if those fields are absent from the authentication event.

## Where to keep it and for how long

| Item | Recommended setup |
| --- | --- |
| Location | Consider a separate monitoring cluster or SIEM where production administrators cannot delete their own audit trail. |
| Collection | For self-managed deployments, check the Elasticsearch integration in Elastic Agent. For ECH, verify log shipping and receipt at the destination. |
| Retention | Agree on a period with the audit team. Test retrieval before expiry and handling after expiry on a sample. |
| Read access | Restrict reads to the roles that need them for audits. Keep routine operations access separate. |
| Integrity | Store snapshots in a separate repository and withhold audit index deletion privileges even from auditors. |

## Audit questions as queries

The examples assume the Elasticsearch integration in Elastic Agent. The [audit event pipeline](https://github.com/elastic/integrations/blob/main/packages/elasticsearch/data_stream/audit/elasticsearch/ingest_pipeline/pipeline-json.yml) can vary by version. First compare a raw event with the document produced by your installed integration. If a field is missing or processing failed, do not rely on an aggregation that needs that field.
If your ECH logs use the collection path below and the fields match, replace the first line of each query with these two lines.

```sql
FROM elastic-cloud-logs-*
| WHERE event.dataset == "elasticsearch.audit"
```

The table shows which fields to check with explicit change attribution turned off.

| Original audit event | Document collected by the integration | Note |
| --- | --- | --- |
| `event.type` (`transport`, `rest`, `security_config_change`, and so on) | `elasticsearch.audit.layer` | `event.type` holds a different value |
| `event.action` (`access_granted`, `put_role`, and so on) | `event.action` | |
| `action` (transport action name) | `elasticsearch.audit.action` | For example `cluster:admin/xpack/security/role/put` |
| `request.id` | `elasticsearch.audit.request.id` | Correlate events for one request within the same source. |
| User being changed (`put.user.name`, `change.disable.user.name` and similar fields) | `user.name` | This path identifies the target. Distinguish it from the account making the change. |
| Details under `put` | Object removed | Check whether `message` retained the original or consult a separately preserved raw event. |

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

One event matching two indices contributes twice to `matched_rows`. In [two runs with four synthetic events on 9.6.0](https://github.com/Munsik/engineering-notes/tree/a20f199b7ceb5ad15bfe1b7b6d373e23b530c830/labs/editorial-103/counting), expansion produced five matching rows each time. One lacked a request ID. The other four covered two distinct IDs. These figures differ in meaning from the original event count and from search hits. The filter also includes write grants.

The default precision threshold for [COUNT_DISTINCT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) is 3,000. Counts below it can still be approximate. For a full audit, reconcile against the original request IDs. `missing_rows` counts only expanded rows with null IDs. Check separately for empty or whitespace-only values. Leave rows with no reliable link to a request unassigned.

```sql
// Permission changes (users, roles, role mappings, API keys)
FROM logs-elasticsearch.audit-*
| WHERE @timestamp > NOW() - 30 days AND elasticsearch.audit.layer == "security_config_change"
| KEEP @timestamp, event.action, user.name, elasticsearch.audit.request.id, message
| SORT @timestamp DESC
```

[Starting in 9.6](https://www.elastic.co/docs/reference/elasticsearch/elasticsearch-audit-events), `xpack.security.audit.logfile.events.emit_security_config_change_actor` controls actor attribution. In [both 9.6.0 runs](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/correlation), the raw `put_role` event omitted `user.name` under the default and explicit `false`. Only `true` recorded the acting account there. All three conditions identified the target role in `put.role.name`. This test did not establish whether the integration preserved that distinction after processing.

The next example assumes explicit actor attribution is off and a user change target maps to `user.name` after collection. With attribution on, the pipeline may try to put both the actor and the target into that field. Compare both values and any processing errors in the raw and ingested records before using this query for attribution.

Restrict the input to one cluster and collection path. Check that request IDs are single-valued. `IS NOT NULL` does not remove empty strings or whitespace. Separate those rows and any reused IDs for review against the original events. A user from an `access_granted` event with a matching ID is only a candidate.

**The next query reports the earliest selected event for each request as `changed_at`.** If the grant came first, the column shows the time of the grant.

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

To find when the change event was recorded, read `@timestamp` on the `security_config_change` event in the preceding detail query. When `VALUES` returns several targets and actors, their positions do not tell you which ones belong together.

In [two synthetic tests on 9.6.0](https://github.com/Munsik/engineering-notes/tree/43d1a953f5bdc0e423e124a169bb03e4b81204f9/labs/editorial-103/grouping), grouping a change with an unrelated grant when both lacked request IDs implicated the wrong user. Removing null IDs left only the pair with a matching ID. The test had no timestamp field. The table illustrates how to interpret the fields.

| `change` | `target` | `actor` |
| --- | --- | --- |
| `create_apikey` | (empty) | `elastic` |
| `change_enable_user` | `audit_test_user` | `elastic` |
| `change_disable_user` | `audit_test_user` | `elastic` |
| `put_role_mapping` | (empty) | `elastic` |
| `put_role` | (empty) | `elastic` |

An `access_granted` event establishes authorization. Check the original `security_config_change` event for the change request, then compare the response with the resulting settings to verify the outcome. For delegated work, distinguish the original caller from the executing account. Leave attribution unresolved if the link is uncertain or several candidates remain.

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

Before using this query in an alerting rule, check the collection path and compare the threshold with normal failure volumes. [Detection and alerting 01](../../detection/01-trustworthy-alerting/) covers how to identify rule execution failures.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Two search grants do not prove that two documents were returned.**

In the test, both searches generated two grants each. One returned no hits and the other returned the ID of one document. Match `_index` and `_id` in the response to the same request. Without that response, which documents came back remains unknown.

A hit with an ID cannot establish that the body was delivered or that a person read it. For permission changes, never attribute a change by grouping events that lack request IDs.

</aside>

| Decision | Guide |
| --- | --- |
| Scope | Both Elasticsearch and Kibana |
| Default events | Check volume by account. Test that exclusions preserve the records needed for investigations. |
| Request bodies | Capture only when search terms must be audited. Restrict access as tightly as for the original data. |
| Location | Separate audit storage from production and verify delivery. |
| Retention | Confirm that the original records can be retrieved throughout the agreed period. |
| Audit questions | Review queries and rules separately for grants, permission changes and failed authentication. |
