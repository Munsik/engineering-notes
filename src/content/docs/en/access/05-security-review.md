---
title: "Evidence for an Elastic Stack security review"
description: "Pair security settings with evidence of actual behavior. Identify the records needed to verify which fields reach an external AI service and where it processes them."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Security review
  order: 5
tags: [protection, audit, access]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

A reviewer asks which fields reach an external AI service. You brought a screenshot of the authentication settings. Which questions can it answer, and which require a record of the outgoing request?

:::note[Scope]
On December 28, 2026, we reviewed the documentation and archived results for self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). The tables illustrate a review process. Check the service and period covered by [assurance reports](https://www.elastic.co/trust). Technical tests alone cannot establish compliance or contractual commitments on processing locations.

Role-based access control and Kibana spaces start at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list deployment-level SAML single sign-on and document- and field-level security under Platinum and Enterprise, and Elastic Inference Service (EIS) under Enterprise. The [9.6.0 trial replay](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) covers local access controls only.

For new self-managed customers, Platinum is no longer available. Existing subscribers can renew or expand their subscriptions. Both tables flag additional usage charges for EIS. On self-managed clusters, [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) requires an Enterprise license or a free trial for EIS. EIS usage consumes Elastic Consumption Units (ECUs) even during a trial.
:::

[Key takeaway](#key-takeaway)

<span id="how-a-review-goes"></span>

## Steps in a security review

```mermaid
flowchart LR
  A["Architecture and data flow<br/>what goes where"] --> B["Answers by item<br/>the tables below"]
  B --> C["Evidence<br/>setting screens, API output, documents"]
  C --> D["Remediation and schedule<br/>what is not in place yet"]
```

An authentication screenshot can show how sign-in is configured. To establish which fields left the system, follow the data from ingestion through storage and retrieval to the outbound request. For each step, pair the action under review with its setting and a record of that action. Leave any unsupported item open and assign an owner and a review date.

## Authentication and accounts

| Question | Setting | Supporting record |
| --- | --- | --- |
| Can you identify individuals? | [Authentication realms](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/authentication-realms) and [group mappings](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) | Compare personal sign-ins and assigned roles after a transfer |
| Who manages shared accounts and dormant keys? | Account inventory and expiry policy | Emergency account history and [rejection of a retired key](../04-api-keys/) |
| When does a session end? | `idleTimeout` and `lifespan` in [Kibana session settings](https://www.elastic.co/docs/reference/kibana/configuration-reference/security-settings) | Separate reauthentication tests for idle time and total lifetime |

## Authorization

When reviewing [roles and spaces](../01-roles-and-spaces/), include administrative access, group grants and individual exceptions. A user who loses a dashboard may retain read access through another role. Check [document and field restrictions](../02-dls-fls/) under the caller’s full set of roles. Record whether required documents were visible and whether prohibited fields were hidden.

## Encryption

| Path | Settings and evidence |
| --- | --- |
| In transit | Check [who manages TLS](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications). Compare certificates and settings separately for client and inter-node connections. Elastic manages communication security on ECH. |
| Storage and backups | [ECH data and snapshots](https://www.elastic.co/docs/deploy-manage/security/data-security) are encrypted by default. On self-managed deployments, verify storage and backup repository settings separately. |
| Customer-managed keys | [ECH Enterprise](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key) supports adding a key to a new or existing deployment. Review key policy and recovery first. Once set, the key cannot be changed or removed from the deployment. Custom snapshot repositories do not use this key by default. |

## Auditing

[Audit logging](../03-audit-log/) defaults to off in Elasticsearch and Kibana. Self-managed Basic excludes it. For ECH, check your subscription and log forwarding settings. The [Cloud audit trail](https://www.elastic.co/docs/deploy-manage/monitor/cloud-audit-trail) records management activity. Use deployment audit logs to investigate searches. Compare the original and ingested records of one change to see whether they identify the actor and target. Document retention, deletion privileges and a restore test before expiration. A search grant alone cannot identify the documents returned or the fields later sent to an external service.

## Data location

List locations for primary data, backups and each external integration. Collect deployment settings, repository settings and support access terms separately. For disconnected networks, include update import records and evidence of outbound restrictions. If diagnostic files must stay on site, [collect only what you need locally](../../operations/09-offline-diagnostics/#collect-only-what-you-need-on-site).

## External AI services

The [routing documentation](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting) describes how ECH requests normally go to the nearest EIS region, with EU deployments routed within the EU. Self-managed deployments using Cloud Connect default to Northern Virginia in the US. Region preferences constrain EIS routing to allowed locations. Some models involve a third-party provider. A region policy alone cannot establish where a particular request was processed.

- Use approved synthetic input. For the same request, distinguish the fields retrieved from the fields present just before transmission. Compare the fields actually sent with the approved list. Keep personal data and credentials out of the evidence.
- Match the model, endpoint and regional policy to evidence of where that request was processed. Leave the processing location open if you have only the deployment region and routing policy.
- Check [model-specific information](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models) and contract terms for retention and training use. Test [retrieval privileges](../../search/07-context-assembly/) as the actual caller. Questions 10–12 in [Elastic’s AI FAQ](https://www.elastic.co/pdf/elastic-trust-center-product-ai-faq.pdf) distinguish the content processed by EIS from metering metadata. For an external service you connect directly, check the provider agreement covered in question 15. We did not send requests to external models for this article.

## Patching and support

Match installed versions to the [security advisory review](../../change/09-security-advisory/). Include affected configurations, interim measures, deployment dates and verification after the change.

<span id="one-search-under-four-sets-of-permissions"></span>

## Documents and fields returned under four sets of permissions

Suppose department A must see both of its own tickets, no tickets from B and no contact details. On December 18, 2026, we used a single Elasticsearch 9.6.0 Trial node in Rancher Desktop. Each department had two synthetic tickets with `department`, `ticket` and `contact` fields. We compared four read configurations twice on that node. Each search covered all documents and used a fresh API key with only `read`.

The table shows counts per search. Both repetitions gave the same counts in every cell.

| [Read access](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) | Hits (including B) | Hits exposing contacts |
| --- | --- | --- |
| Unrestricted read | 4 (2 from B) | 4 |
| Document-level security (DLS) for A | 2 (0 from B) | 2 |
| Field-level security (FLS) for department and ticket number | 4 (2 from B) | 0 |
| Both DLS and FLS | 2 (0 from B) | 0 |

DLS alone returned the expected two hits, yet both exposed contact details. FLS alone hid the contacts but returned both B tickets. Divide the B hits by the two B tickets in the input to measure cross-department exposure. Divide hits containing `contact` by all returned hits to measure contact exposure. This read check passes only if both A tickets are present and both exposure rates are zero.

If B tickets appear, check the department filter. If contacts appear, check the field grants. In either case, look for broader permissions from other roles. With no hits, contact exposure is undefined and the required tickets are missing.

Across all eight keys, search returned 200, a create attempt returned 403 and the first search after [invalidation](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-security-invalidate-api-key) returned 401. Of 32 selected audit events, 16 were grants. Each of eight searches produced one entry for the search and one for the shard query. We checked the action as well because several operations shared the same `X-Opaque-Id` per key. Counting each grant as one search would double the total.

The isolated HTTP lab covered access controls and audit records. TLS, SSO, long-term retention, transfers to an external AI service and compliance require separate evidence. [Environment](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation) · [Privileges and requests](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.py) · [Search results and audit fields](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/field-validation/access.json)

A [separate study](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) on December 20 added a salary field and used a fresh node for each of two runs. We compared a key with both restrictions against another that also had unrestricted read access to the same index. In both runs B exposure rose from 0/2 to 2/2 and contact exposure from 0/2 to 4/4. We kept the results separate because the inputs differed.

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the outbound AI data review open when the only evidence is a sign-in record.**

A sign-in record identifies the account that authenticated. It cannot tell you which fields the system sent to an external AI service or where the service processed them.

Ask the integration owner for the fields sent and the processing location for the same request. Check each against the approved scope. If the fields match the approved list but the location is unknown, record the field check. Leave the location open and agree with the owner on a date to verify it.

</aside>

| Review area | Records to compare with settings |
| --- | --- |
| Authentication | Realms, role mappings, individual sign-ins and roles after a transfer |
| Authorization | All roles, required documents returned and prohibited fields withheld |
| Encryption | TLS for each connection, storage and backup encryption |
| Auditing | Original and ingested privilege changes, separate retention and restore records |
| Data location | Deployment and snapshot locations, outbound controls on disconnected networks |
| External AI | Actual caller’s retrieval results, fields sent, processing location and retention terms |
| Patching | Affected versions, change dates and verification after deployment |
