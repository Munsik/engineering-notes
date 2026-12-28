---
title: "Elasticsearch API key expiry and rotation when owners change"
description: "For routine API key rotation, verify actual workload completion before invalidating the old key. If exposure is suspected, contain it first and restore affected jobs."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 04. API key lifecycle
  order: 4
tags: [access, automation]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

An engineer transfers teams. Which ingestion jobs and scheduled rules would stop if you invalidated that engineer’s API keys today? Trace each key to its workload and test the replacement with the same task.

:::note[Scope]
On December 28, 2026, we checked the documentation and archived test results for Elasticsearch API keys on self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). API key management starts at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list Elastic Workflows under Enterprise. The [two simulated job runs on local 9.6.0 Trial nodes](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) used an Elasticsearch client. They covered neither a real scheduler nor Cloud management keys.
:::

[Key takeaway](#key-takeaway)

## Three ways applications use keys

An owner’s name alone cannot tell you whose privileges the next run will use. Inventory personal scripts, service applications and Kibana-managed jobs separately. Changing an application’s key tells you nothing about the identity a Kibana rule or workflow will use.

| Path | Whose privileges apply | Evidence after rotation |
| --- | --- | --- |
| Personal or service [Elasticsearch key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) | When roles are specified, the intersection of the requested grants and the owner’s privileges at creation or update | Key ID used, request outcome and job completion |
| [Kibana Classic Alerting rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/alerting-setup) | Privileges captured when a user creates or updates the rule in the UI | Result and errors from a subsequent execution |
| [Workflow](https://www.elastic.co/docs/explore-analyze/workflows/authorization) | By default, the person starting a manual run, the last workflow editor for a scheduled run, or the last rule editor for a rule trigger | Trigger, execution identity, scheduled time and outcome |

Even a metadata-only [update to a REST API key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key) refreshes the snapshot of the owner’s privileges. When you disable and re-enable a Classic rule, it reuses its associated key if one exists. A workflow without a service account refreshes its stored key when you save it again or disable and re-enable it. Without a service account, a manual run uses the privileges of the person who starts it.

[User-managed service accounts](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/manage-service-accounts-in-kibana) are generally available in Stack 9.6. An account created only through the Elasticsearch API cannot be assigned to a Kibana workload. Assign an account created in Kibana through `settings.run_as` to run a workflow with that account’s privileges. If the account is missing or lacks access, the run fails. Distinguish this mechanism from a regular user dedicated to a service.

<span id="when-do-expiration-and-invalidation-take-effect"></span>

## Expiration and invalidation timing

[Personal keys created from Connection details on ECH](https://www.elastic.co/docs/deploy-manage/api-keys/elasticsearch-api-keys) default to 90 days. Keys created with the advanced options on the API Keys page or through the [create API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) have no expiry by default. The 90 days in the example below are an explicit choice.

The [earlier 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json) lacks a continuous request history, so we withdraw the claim of immediate rejection. In a [separate study on December 20](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review), a key with a four-second lifetime succeeded on its first search. After a six-second wait, both runs returned 401 on search and showed `invalidated: false` in the key metadata. A valid control key returned 200 in both runs. The exact onset of rejection is unknown.

A 401 alone cannot distinguish expiration from invalidation. [Check the key’s metadata](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key) for both `expiration` and `invalidated`. Expired and invalidated keys become eligible for deletion after the [default retention period](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/security-settings#api-key-service-settings-delete-retention-period) of seven days. By default, deletion jobs on a node run at least 24 hours apart. Disappearance from the inventory cannot establish when access ended.

## Creating a key with a key

The [create API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) requires an explicitly empty privilege descriptor for a child key created with another API key. If the replacement needs read privileges, use an authorized issuer with those privileges.

## When the owner changes

1. Map each key ID to its jobs and their next run times. The [active key filter](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-get-api-key) `active_only=true` selects valid keys. Use execution history to determine which jobs used them recently.
2. For routine rotation, deploy the replacement. Verify that each scheduled job completed a full cycle with it and produced the expected output. For workflows, check the assigned service account and trigger to identify whose privileges applied.
3. After you [invalidate the old key](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key), confirm that the same safe read fails with the old key and succeeds with the replacement. Do not repeat writes or external notifications. Keep the handover open if the old key still works, the new key fails or expected results are missing.
4. If you suspect exposure, skip the wait for a scheduled cycle. Follow the incident procedure to contain access immediately and restore affected jobs.

On December 20 we compared a [simulated job using four synthetic tickets](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) in two runs, each on a fresh node. Searches succeeded with both keys, but the job was still configured to use the old one.

| Request in order | Key used | HTTP status, runs 1 / 2 |
| --- | --- | --- |
| Search before rotation | Old | 200 / 200 |
| Manual search | New | 200 / 200 |
| Job after invalidation of the old key | Old | 401 / 401 |
| Job after changing only the configured key | New | 200 / 200 |

In each run, the last search returned the same two tickets as the manual search. This comparison shows how key selection affected the client’s search. Use scheduler history and job output to establish whether an actual scheduled run started on time and completed.

[Key takeaway](#key-takeaway)

## Naming and metadata

The example grants a batch job read access. Record the key ID, team, purpose, expiration time and change ticket. Keep the secret out of the inventory. Match the ID to the execution log to find the last job that used the key.

```text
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

<span id="can-the-key-still-search-after-account-deletion"></span>

## Search access after account deletion

A separate local 9.6.0 Trial comparison on December 18 covered a user-managed service account with read and `manage_own_api_key` privileges and a five-minute key. In both runs, account deletion returned 400 while a token remained. After deletion of the token and then the account, a search with the existing key still returned 200, as it had before deletion. After key invalidation, search returned 401. Account deletion alone is insufficient evidence that access through the old key has ended.

That day a separate comparison sampled a four-second key about every half second. The first six of seven requests in each run returned 200. Measured from the creation response, the last 200 came at 2.569 seconds in run one and 2.587 seconds in run two. The first 401 came at 3.079 and 3.099 seconds respectively. The client’s measurement started after server issuance, so these times cannot establish expiry error. This comparison did not cover Kibana’s automatic credential management.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**During routine rotation, keep the old key until you have verified every scheduled job.**

In the simulation, a manual search with the new key succeeded. Invalidating the old key too early made the job fail with a 401.

1. Check the new key ID in each job’s execution log and verify the expected output for a full cycle. If a job still uses the old key, update its configuration and check the next run.
2. Once all jobs pass, invalidate the old key.
3. After invalidation, send the same safe read with each key. Sign off only if the old key is denied and the new one succeeds. Keep the handover open for every other outcome, including two successes or two failures.

If you suspect exposure, block the affected key immediately without waiting for a scheduled run.

</aside>

| Situation | What to verify |
| --- | --- |
| Routine rotation | Completion and output of each job using the replacement, plus rejection of the invalidated key |
| Handover | Effective identity and next execution |
| Suspected expiry | Expiration time and invalidation state |
| Suspected exposure | Containment time and recovery of affected jobs |
