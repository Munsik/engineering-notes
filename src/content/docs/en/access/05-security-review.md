---
title: "Evidence for an Elastic Stack security review"
description: "Pair each review question with a configuration and a record showing how it works. For external AI services, document what data leaves and where it is processed."
translatedFrom: 3c4b9f8f74f915c796355a2d3bd8fe81b0130b78
sidebar:
  label: 05. Security review
  order: 5
---

A reviewer asks which fields reach an external AI service. You brought a screenshot of the authentication settings. Which questions can it answer, and which require a record of the outgoing request?

:::note[Scope]
Checked December 20, 2026 for self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). The tables illustrate a review process. Check the service and period covered by [assurance reports](https://www.elastic.co/trust). Technical tests alone cannot establish compliance or contractual commitments on processing locations.

Role-based access control and Kibana spaces start at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list SAML single sign-on and document- and field-level security under Platinum and Enterprise, and Elastic Inference Service (EIS) under Enterprise. The [9.6.0 trial replay](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) covers local access controls only.

For new self-managed customers, Platinum is no longer available. Existing subscribers can renew or expand their subscriptions. Both tables flag additional usage charges for EIS.
:::

[Key takeaway](#key-takeaway)

## How a review goes

```mermaid
flowchart LR
  A["Architecture and data flow<br/>what goes where"] --> B["Answers by item<br/>the tables below"]
  B --> C["Evidence<br/>setting screens, API output, documents"]
  C --> D["Remediation and schedule<br/>what is not in place yet"]
```

Trace data from ingestion to storage, user access and outbound transfers. For each step, pair the action under review with its setting and a record of the same action being tested. Assign an owner and a date to revisit any gap.

## Authentication and accounts

| Question | Setting | Supporting record |
| --- | --- | --- |
| Can you identify individuals? | [Authentication realms](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/authentication-realms) and [group mappings](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) | Compare personal sign-ins and assigned roles after a transfer |
| Who manages shared accounts and dormant keys? | Account inventory and expiry policy | Emergency account history and [rejection of a retired key](../04-api-keys/) |
| When does a session end? | `idleTimeout` and `lifespan` in [Kibana session settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings) | Separate reauthentication tests for idle time and total lifetime |

## Authorization

Review administrators, group grants and exceptions when checking [roles and spaces](../01-roles-and-spaces/). A user who loses access to a dashboard may retain read access through another role. Attach separate [document and field checks](../02-dls-fls/) for the same identity.

## Encryption

| Path | Settings and evidence |
| --- | --- |
| In transit | Check [who manages TLS](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications). Compare certificates and settings separately for client and inter-node connections. Elastic manages communication security on ECH. |
| Storage and backups | [ECH data and snapshots](https://www.elastic.co/docs/deploy-manage/security/data-security) are encrypted by default. On self-managed deployments, verify storage and backup repository settings separately. |
| Customer-managed keys | [ECH Enterprise](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key) supports adding a key to a new or existing deployment. Review key policy and recovery first. Once set, the key cannot be changed or removed from the deployment. |

## Auditing

[Audit logging](../03-audit-log/) defaults to off in both products. Self-managed Basic excludes it. Check the actual ECH subscription. For one change, compare the original and ingested records to identify the actor and target. Document retention, deletion privileges and a restore test before expiry. A search grant alone cannot identify returned documents.

## Data location

List locations for primary data, backups and each external integration. Collect deployment settings, repository settings and support access terms separately. For disconnected networks, include update import records and evidence of outbound restrictions.

## External AI services

The [routing documentation](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting) describes how ECH requests normally go to the nearest EIS region, with EU deployments routed within the EU. Self-managed deployments using Cloud Connect default to Northern Virginia in the US. Region preferences constrain EIS routing to allowed locations. A third-party provider may participate in processing depending on the model.

- Use approved synthetic input. Compare the allowed fields with the actual outbound payload at the point of transmission. Redact personal data and credentials from the evidence.
- Pair the model, endpoint and regional policy with processing location evidence for that same request. Leave the item open if only the policy is available.
- Check [model-specific information](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models) and contract terms for retention and training use. Test [retrieval privileges](../../search/07-context-assembly/) as the actual caller. We did not send requests to external models for this article.

## Patching and support

Match installed versions to the [security advisory review](../../change/09-security-advisory/). Include affected configurations, interim measures, deployment dates and verification after the change.

## One search under four sets of permissions

Suppose department A may read its own tickets but must never see contact details. On December 18, 2026, we used a single Elasticsearch 9.6.0 trial node in Rancher Desktop. Each department had two synthetic tickets with `department`, `ticket` and `contact` fields. We searched all documents twice per configuration, using a fresh API key with only `read` each time.

| [Access controls](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | Hits, runs 1 / 2 | B tickets returned | Hits exposing contact details |
| --- | --- | --- | --- |
| Read only | 4 / 4 | 2 / 2 | 4 / 4 |
| DLS for A only | 2 / 2 | 0 / 0 | 2 / 2 |
| FLS for department and ticket only | 4 / 4 | 2 / 2 | 0 / 0 |
| Both | 2 / 2 | 0 / 0 | 0 / 0 |

Every count repeated exactly. DLS alone returned the expected two tickets, yet both exposed contact details. Divide B hits by the two B tickets in the fixture to measure cross-department exposure. Divide hits containing `contact` by all hits for field exposure. Both rates must be 0% and both A tickets must be present. If either rate rises, check the department filter or field grants respectively, then look for broader permissions from other roles.

All eight keys returned 200 for search, 403 for a create attempt and 401 when retrying the search immediately after [invalidation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key). Grouping audit records by `X-Opaque-Id` yielded 32 events. Each allowed search left two entries, one for the search and one for the shard query. Counting the 16 grants as searches would double the total. We reused an identifier per key and checked the action as well.

This isolated HTTP lab covered access controls and auditing. TLS, SSO, long-term audit retention and compliance require separate evidence. [Environment](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation) · [Privileges and requests](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.py) · [Search results and audit fields](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.json)

In a [separate test](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) we added a salary field and applied both restrictions. Granting unrestricted read access through a second role increased the proportion of B tickets exposed from 0/2 to 2/2 and contact exposure from 0/2 to 4/4 in each run. The fixtures differ, so we kept the results separate.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Pair each review answer with evidence from the running system.**

A successful login says nothing about fields sent to an external AI service. Leave that item open until the integration owner can document the payload and processing location.

</aside>

| Area | Main evidence |
| --- | --- |
| Authentication | SSO realms and role mappings |
| Authorization | Duty roles, data roles, DLS and FLS result comparisons |
| Encryption | TLS in transit, storage-layer encryption at rest |
| Auditing | Audit log settings, separate retention, permission change records |
| Data location | Region, snapshot location, air-gapped or not |
| External AI | Processing region, data retention, searching as the user |
| Patching | Notice channel, upgrade plan |
