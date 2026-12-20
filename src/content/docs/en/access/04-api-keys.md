---
title: "Elasticsearch API key expiry and rotation when owners change"
description: "Track the owner, expiry and consumers of each key. When ownership changes, verify that services and rules run with the replacement before invalidating the old key."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 04. API key lifecycle
  order: 4
---

An engineer transfers teams. Which ingestion jobs and scheduled rules would stop if you invalidated that engineer’s API keys today? Trace each key to its workload and test the replacement with the same task.

:::note[Correction · December 19, 2026]
I previously described expiry and invalidation as instantaneous. The probes showed rejection after expiry and 27 ms after invalidation. The request after expiry was recorded only to the second. The default seven-day retention period determines eligibility for deletion, not the exact time a record disappears.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.x. Official documentation rechecked in November 2026.
- Measured on Elastic Cloud Hosted 9.5.5. The lab is shared by several people for demos, so read the key statistics as an example of a long-lived environment.
- Test code and results are in [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access).
- Follow-up on Elasticsearch 9.6.0 (local) covered account deletion and API key invalidation.
:::

[Key takeaway](#key-takeaway)

## Three kinds of keys

| Kind | Created by | Example | How to manage |
| --- | --- | --- | --- |
| Personal | A user, in Kibana or through the API | Scripts, notebooks, external tools | Short expiration, purpose and owner in the name |
| Service | An operator, as a dedicated service user | Ingest pipelines, batch jobs, external applications | Owned by a dedicated service user, rotated on a schedule |
| Kibana-managed | Kibana, automatically | Alerting rules, workflows, agent runs | Privileges of whoever saved the rule or workflow. Saving again replaces it. On 9.6+, a workflow with `run_as` uses that service account's privileges |

Personal keys created from the Kibana help menu (Connection details) on ECH expire after 90 days by default. Keys created through the API or the API keys page do not expire by default ([Elasticsearch API keys](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys)).

A dedicated service user here means an ordinary user created for a service to use. It is not an Elasticsearch service account. From Stack 9.6 you can create user-managed service accounts (`kibana/<name>`) on the Kibana **Service accounts** page (GA). When you set one as a workflow's `settings.run_as`, Kibana manages the credential itself, so no key gets copied around. After creating an account, you change its roles or deactivate it through the Elasticsearch API, not the Kibana UI, and deleting the account does not invalidate API keys it owns ([Create and manage service accounts in Kibana](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana)). The replay below checks account deletion and key invalidation separately through the Elasticsearch API.

### Keys in a shared lab

I counted every key in the lab.

| Group | Total | Active | Active without expiration |
| --- | --- | --- | --- |
| All | 2,247 | 2,227 | 2,224 |
| `Alerting: <rule type>/<rule name>` | 2,167 | 2,164 | 2,164 |
| `TaskManager: workflow:...` | 9 | 2 | 2 |
| `TaskManager: agent-builder:...` | 6 | 0 | |

96% of the keys belonged to alerting rules. Every time a rule is saved, Kibana creates a key with the saver's privileges and runs the rule with it. Enabling the demo Security rules in bulk produced one key per rule.
Keys for manual workflow runs and for resuming wait steps (`workflow:run`, `workflow:resume`) had been invalidated within a few hours of the run. The scheduled workflow key (`workflow:scheduled`) stays as long as the workflow is enabled.

<span id="when-do-expiration-and-invalidation-take-effect"></span>

## Expiration and invalidation timing

I checked with a key that expires in one minute and a key I invalidated right away.

| Case | Result |
| --- | --- |
| [Expiry](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json) at 11:38:00.634 UTC, request logged at 11:38:03 UTC | 401 `unable to authenticate with provided credentials` |
| First request after invalidation (27 ms later) | 401, same message |
| Key info for the expired key | `invalidated: false`, just past its expiration |

Both probes returned the same error. There were no intervening requests to establish when rejection began. From client logs alone you cannot tell whether a key expired or was invalidated by someone. Make services that use keys alert on 401, and look up the cause with the get API key API.

```json
GET _security/api_key?name=svc-report-batch*&active_only=false
```

Expired or invalidated keys become eligible for deletion after the [retention period](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period), seven days by default. By default, deletion jobs on a given node run at least 24 hours apart. The time a key disappears from the list does not establish when authentication stopped working.

## Creating a key with a key

One idea is to give an automation tool a key with `manage_own_api_key` and let it create the keys it needs. In the lab that was rejected.

```text
creating derived api keys requires an explicit role descriptor that is empty (has no privileges)
```

A key created with a key (a derived key) must have no privileges. This prevents a key from spreading access by creating keys broader than, or different from, itself. If a service has to issue keys, authenticate as a dedicated service user to create them, or have an operator create them on its behalf with the `grant` API.

A key's effective privileges are the intersection of the role descriptors on the key and the creator's privileges. Writing broader privileges than the creator has does not widen them. Conversely, if the creator's privileges grow later, the key still uses the privileges from when it was created.

## When the owner changes

When someone leaves or moves teams, their own keys are not the only thing to check. Rules and workflows they last saved also run with their privileges.

| Target | How to find | Action |
| --- | --- | --- |
| Personal keys | `GET _security/api_key?username=<user>&active_only=true` | Check the purpose and invalidate. Reissue under a dedicated service user if needed |
| Alerting rules | Author on the Rules page, or `updated_by` in the rule API | Save the rule again with the owning account to replace the key |
| Workflows | Created By on the Workflows page (last saver) | Save again with the owning account, or turn Enabled off and on |
| Agents | Agent Builder runs as the user in the conversation | Nothing to do |

The official documentation says deactivating a user or changing their role does not update the key stored for a workflow ([Workflow authorization](https://www.elastic.co/docs/explore-analyze/workflows/authorization)). On the other hand, invalidating the key first makes those rules and workflows start failing. In [Search 09](../../search/09-agents-in-production/#when-a-scheduled-workflow-silently-stops), invalidating a scheduled workflow's key made the next runs fail with `security_exception`, while the workflow list kept showing it as enabled. So the order matters.

1. List the rules and workflows that person saved.
2. Save them again with the owning account (an operations account, not a personal one).
3. Then deactivate the person's account and invalidate their personal keys.
4. A day later, check for rule execution failures and workflow failures. The watchdog rule for rule execution failures is in [Detection and alerting 01](../../detection/01-trustworthy-alerting/#rule-execution-failures).

## Naming and metadata

Set rules so the key list itself works as a register.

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

- Name: show the purpose and the rotation period (`svc-<service>-<period>`)
- Expiration: 30 to 90 days for personal keys, a year or less for service keys if you have a rotation procedure
- Metadata: owning team, purpose, change ticket. `_security/_query/api_key` can search on metadata

![The Kibana API keys page filtered by lab-. All 12 lab keys are Personal. lab-ak-short, created with a one-minute expiration, shows Expired; the rest show Expires in a day or Expires in 20 hours.](../../../../assets/access/api-keys-lab.jpg)

## Periodic review

Once a quarter, look at the following.

```json
POST _security/_query/api_key
{
  "size": 100,
  "query": {
    "bool": {
      "must": [ { "term": { "invalidated": false } } ],
      "must_not": [
        { "exists": { "field": "expiration" } },
        { "prefix": { "name": "Alerting:" } },
        { "prefix": { "name": "TaskManager:" } }
      ]
    }
  },
  "sort": [ { "creation": "asc" } ]
}
```

- Personal and service keys without expiration (the query above)
- Keys whose owner has left or been deactivated
- Keys unused for more than 90 days. The key info in 9.5.5 has no last-used time (only fields such as `id`, `name`, `creation`, `expiration`, `invalidated`, `username` and `metadata`), so find them through `authentication.api_key.id` in the audit log ([03](../03-audit-log/))

<span id="can-the-key-still-search-after-account-deletion"></span>

## Search access after account deletion

On 9.6.0 Trial a user-managed service account with read and `manage_own_api_key` issued a five-minute key. In both runs deletion failed with 400 while a token existed. After deleting the token and then the account, the key still returned 200 on search, just as before deletion. Only explicit key invalidation produced 401. Verify that no retired key still succeeds.

Separately we polled a four-second key about every 0.5 seconds. The first 401 came 3.079 / 3.099 seconds after the creation response. The server issuance and client clock origins differ, so this cannot quantify expiry error. Kibana-managed credential rotation was outside this path.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**During routine rotation, verify the scheduled job with the new key before invalidating the old one.**

A manual query can succeed while the scheduled job still relies on the old key. Verify a full cycle under the replacement, then confirm the retired key fails after invalidation.

</aside>

| Decision | Guide |
| --- | --- |
| Personal keys | Expire in 30 to 90 days, purpose in the name |
| Service keys | Owned by a dedicated service user, with expiration and a rotation procedure |
| Rules and workflows | Saved with an operations account, not a personal one. On 9.6+, set a service account as the workflow's `run_as` |
| Owner changes | Save rules and workflows again, then deactivate the account |
| Automating key issuance | Derived keys have no privileges, so use a dedicated service user or the grant API |
| Review | Keys without expiration, without an owner, and unused |
