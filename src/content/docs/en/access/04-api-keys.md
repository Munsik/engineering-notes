---
title: "Elasticsearch API key expiry and rotation when owners change"
description: "Track the owner, expiry and consumers of each key. When ownership changes, verify that services and rules run with the replacement before invalidating the old key."
translatedFrom: f74745bf711cb6a45badfd7096e38c4917b37d46
sidebar:
  label: 04. API key lifecycle
  order: 4
---

An engineer transfers teams. Which ingestion jobs and scheduled rules would stop if you invalidated that engineer’s API keys today? Trace each key to its workload and test the replacement with the same task.

:::note[Scope]
Checked December 20, 2026 for Elasticsearch API keys on self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). API key management starts at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list Elastic Workflows under Enterprise. The [two 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) used an Elasticsearch client. They did not cover an actual scheduler or Cloud management keys.
:::

[Key takeaway](#key-takeaway)

## Three ways applications use keys

Group the inventory by use in personal scripts, service applications and Kibana-managed jobs. These are handover categories. An owner's name alone cannot tell you whose privileges the next run will use.

| Path | Whose privileges apply | Evidence after rotation |
| --- | --- | --- |
| Personal or service [Elasticsearch key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | When roles are specified, the intersection of the requested grants and the issuer's privileges | Key ID actually used by the application and the request result |
| [Kibana Classic Alerting rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup) | Privileges captured when a user creates or updates the rule | Result and errors from a subsequent execution |
| [Workflow](https://www.elastic.co/docs/explore-analyze/workflows/authorization) | By default, the person starting a manual run, the last workflow editor for a scheduled run, or the last rule editor for a rule trigger | Trigger, execution identity, scheduled time and outcome |

[User-managed service accounts](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana) are generally available in Stack 9.6. A workflow with `settings.run_as` uses the assigned account's privileges. If the account is missing or lacks access, the run fails. Distinguish this mechanism from a regular user dedicated to a service.

<span id="when-do-expiration-and-invalidation-take-effect"></span>

## Expiration and invalidation timing

[Personal keys created from Connection details on ECH](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys) default to 90 days. Keys created on the API Keys management page or through the [create API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) have no expiry by default. The 90 days in the example below are an explicit choice.

An earlier version claimed immediate rejection. The [9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json) lacks a continuous request history and cannot establish the first instant of rejection. In the [new experiment](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review), a four-second key succeeded on its first search. After a six-second wait the same request returned 401 in both runs, with `invalidated: false`. A valid control key returned 200. A 401 alone cannot distinguish expiration from invalidation.

[Look up the key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key) and check both `expiration` and `invalidated`. Expired and invalidated keys become eligible for deletion after the [default retention period](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period) of seven days. By default, deletion jobs on a node run at least 24 hours apart. Disappearance from the inventory cannot establish when access ended.

## Creating a key with a key

The [create API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) requires an explicitly empty privilege descriptor for a child key created with another API key. If the replacement needs read privileges, use an authorized issuer with those privileges.

## When the owner changes

1. Map each key ID to its jobs and next run time. The [active key filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key) `active_only=true` checks validity. For recent usage, consult job history.
2. For routine rotation, deploy the replacement and verify that a scheduled cycle succeeded with it. For workflows, first check for an assigned service account.
3. [Invalidate the old key](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key). Repeat the same request with both keys. Keep the handover open if the old key still succeeds or the replacement fails.
4. If you suspect exposure, follow the incident procedure to contain access immediately and restore affected jobs.

We [ran a simulated job twice against four tickets](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review). A manual request with the new key returned 200. After invalidation, the job still using the old key returned 401. Changing only the configured key restored 200. Status codes agreed in both runs. This isolates key selection. Verify actual scheduled executions separately.

## Naming and metadata

The example grants a batch job read access. Record the key ID, responsible team, purpose and change ticket. Keep the secret out of the inventory.

```json
POST _security/api_key
{
  "name": "svc-report-batch-2026q4",
  "expiration": "90d",
  "metadata": {
    "owner_team": "platform",
    "purpose": "daily report export",
    "ticket": "CHG-2026-1130"
  },
  "role_descriptors": {
    "report-read": {
      "indices": [ { "names": ["reports-*"], "privileges": ["read"] } ]
    }
  }
}
```

![An earlier Kibana lab showing personal keys with different expiry states](../../../../assets/access/api-keys-lab.jpg)

<span id="can-the-key-still-search-after-account-deletion"></span>

## Search access after account deletion

On 9.6.0 Trial a user-managed service account with read and `manage_own_api_key` issued a five-minute key. In both runs deletion failed with 400 while a token existed. After deleting the token and then the account, the key still returned 200 on search, just as before deletion. Only explicit key invalidation produced 401. Verify that no retired key still succeeds.

Separately we polled a four-second key about every 0.5 seconds. The first 401 came 3.079 / 3.099 seconds after the creation response. The server issuance and client clock origins differ, so this cannot quantify expiry error. Kibana-managed credential rotation was outside this path.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**During routine rotation, verify the scheduled job with the new key before invalidating the old one.**

A manual query can succeed while the scheduled job still relies on the old key. Verify a full cycle under the replacement, then confirm the retired key fails after invalidation.

</aside>

| Situation | What to verify |
| --- | --- |
| Routine rotation | Successful run on the replacement and rejection of the old key |
| Handover | Effective identity and next execution |
| Suspected expiry | Expiration time and invalidation state |
| Suspected exposure | Containment time and recovery of affected jobs |
