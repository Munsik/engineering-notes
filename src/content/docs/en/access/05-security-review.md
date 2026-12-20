---
title: "Evidence for an Elastic Stack security review"
description: "Pair each review question with a configuration and a record showing how it works. For external AI services, document what data leaves and where it is processed."
translatedFrom: f2bc2f118e6424d46fcb7e84dc95345973c52f3e
sidebar:
  label: 05. Security review
  order: 5
---

A reviewer asks which fields reach an external AI service. You brought a screenshot of the authentication settings. Which questions can it answer, and which require a record of the outgoing request?

:::note[Scope]
- Elasticsearch and Kibana 9.x, self-managed and Elastic Cloud Hosted (ECH). Official documentation rechecked in November 2026.
- For the current list of certifications and compliance attestations (ISO 27001, SOC 2 and others), check Elastic's [Trust Center](https://www.elastic.co/trust). This article covers technical settings only.
- "Evidence" in the tables means settings and screens the customer can check directly. Items that need contract or legal review are marked as such.

[Test environment for privilege and request checks](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation)
:::

[Key takeaway](#key-takeaway)

## How a review goes

```mermaid
flowchart LR
  A["Architecture and data flow<br/>what goes where"] --> B["Answers by item<br/>the tables below"]
  B --> C["Evidence<br/>setting screens, API output, documents"]
  C --> D["Remediation and schedule<br/>what is not in place yet"]
```

The first thing to submit is the architecture and data flow: data sources, ingest path (Agent, Kafka, Logstash), storage location, user access path, and every outbound connection (EIS, external LLMs, alert webhooks) on one page. Half the review questions come from that diagram.

## Authentication and accounts

| Question | Answer | Evidence |
| --- | --- | --- |
| Does it integrate with corporate SSO? | SAML, OIDC, LDAP, Active Directory and Kerberos realms are supported | Realm settings, login page |
| Are accounts personal, or are there shared accounts? | Users log in with personal SSO accounts. The built-in `elastic` admin account is for emergencies only, with its password kept in a vault | Role mapping list, records of built-in account use (audit) |
| Password policy | With SSO, the corporate policy applies as is. For native realm users only some settings, such as minimum length, are available | Realm settings |
| Handling dormant accounts | Follows account cleanup on the SSO side. API keys have expiration and periodic review | [04](../04-api-keys/) |
| Session timeout | Kibana `xpack.security.session.idleTimeout` and `lifespan` | kibana.yml or ECH user settings |

## Authorization

| Question | Answer | Evidence |
| --- | --- | --- |
| Is access scoped by duty? | Duty roles and data roles, mapped to SSO groups | Role list, role mappings ([01](../01-roles-and-spaces/)) |
| Is data hidden by team within one store? | Split indices or DLS, and FLS for sensitive fields | Role definitions, search results compared by role ([02](../02-dls-fls/)) |
| Who has admin privileges? | The list of accounts with `superuser` | `GET _security/user`, role mappings |
| History of permission changes | `security_config_change` in the audit log. Cannot be dropped by ignore policies. Up to 9.5 the event does not name who made the change, so show it together with the `access_granted` event of the same request | [03](../03-audit-log/#audit-questions-as-queries) |
| Control at the menu level | Kibana feature privileges per space | Kibana privileges in the role |

## Encryption

| Question | Answer | Evidence |
| --- | --- | --- |
| Encryption in transit | HTTPS between clients and Elasticsearch and Kibana. Transport TLS between nodes. [Elastic manages TLS certificates on ECH](https://www.elastic.co/docs/deploy-manage/security/secure-cluster-communications) | Check the endpoint and certificate chain on ECH. For self-managed deployments also check `xpack.security.http.ssl` and `xpack.security.transport.ssl` |
| Encryption at rest | ECH: the cloud provider's disk encryption. Self-managed: at the OS or storage layer (LUKS, storage encryption) | ECH security documentation, server configuration |
| Encryption key management | On ECH with an Enterprise subscription, a customer-managed key (AWS KMS, Azure Key Vault, Google Cloud KMS) can encrypt deployment data and Elastic-managed snapshots. It works for new and existing deployments, and once set it cannot be changed or removed ([Use a customer-managed encryption key](https://www.elastic.co/docs/deploy-manage/security/encrypt-deployment-with-customer-managed-encryption-key)). Self-managed: storage-layer key management | Security page of the ECH deployment, KMS key policy |
| Snapshot encryption | Server-side encryption of the snapshot repository (S3, GCS and others) | Repository settings |

## Auditing

| Question | Answer | Evidence |
| --- | --- | --- |
| Is user access recorded? | Turn on Elasticsearch and Kibana audit logs. Off by default | Settings, sample audit index ([03](../03-audit-log/)) |
| Audit retention and tamper protection | ILM for the required period in a separate cluster, no delete privilege for operators | ILM policy, role definitions |
| Are search terms recorded? | Possible with `emit_request_body`. If on, the audit log itself becomes sensitive | Settings, access privileges |
| Detecting unusual access | Rules that alert on authentication failures and bulk queries | Rule list ([Detection and alerting 01](../../detection/01-trustworthy-alerting/)) |

## Data location

| Question | Answer | Evidence |
| --- | --- | --- |
| Where is data stored? | Self-managed: the customer's data center. ECH: the region the customer chose (for example, AWS Seoul) | Deployment settings |
| Access by the operator (Elastic staff) | On ECH, according to defined procedures such as support requests (contract and legal review) | Contract, Trust Center |
| Where are backups? | The region of the snapshot repository | Repository settings |
| Air-gapped operation | Self-managed runs without internet access. Updates and integration packages come in through the customer's file import procedure | Configuration documents |

## External AI services

Using semantic search, RAG or Agent Builder adds these items. They take the longest in a review.

| Question | Answer | Evidence |
| --- | --- | --- |
| Do documents and questions leave the environment? | With EIS, embedding, rerank and LLM requests go to GPUs operated by Elastic. With ML nodes or an internal LLM, nothing leaves | Architecture diagram, inference endpoint list |
| In which region are they processed? | ECH uses the nearest EIS region. The Seoul deployment went to Tokyo. Region preference sets allowed regions, and requests are not sent outside them (Stack GA 9.5) | Endpoint metadata, region settings ([Search 06](../../search/06-retrieval-layer/#what-else-to-settle-with-eis)) |
| Is request data retained or used for training? | The Jina models are marked zero-day retention and not used for training. This differs by model, so check each model you use | EIS model documentation |
| Can unauthorized documents end up in answers? | Search runs as the user with DLS. Agent tools also run as the user | Measured in [Search 07](../../search/07-context-assembly/#permissions) |
| Can AI features be turned off? | Do not create inference endpoints and connectors, or set AI features to none in Kibana feature privileges | Role definitions |

## Patching and support

| Question | Answer | Evidence |
| --- | --- | --- |
| Vulnerability notices and patch cycle | Announced as Elastic Security Advisories. On ECH the operator patches the platform, and the customer schedules version upgrades | Security announcements, upgrade plan |
| Supported versions | End-of-life (EOL) schedule per version | Elastic Product EOL page |
| Vulnerabilities in open source components | Check SBOM and vulnerability notices per version | Announcements |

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

This isolated HTTP lab covered access controls and auditing. TLS, SSO, long-term audit retention and compliance require separate evidence. [Environment](https://github.com/Munsik/engineering-notes/tree/main/labs/field-validation) · [Privileges and requests](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/access.py) · [Search results and audit fields](https://github.com/Munsik/engineering-notes/blob/main/labs/field-validation/access.json)

## What to prepare in advance

These get missed when prepared in a rush just before the review.

- One page of architecture and data flow, with every outbound connection (EIS, LLMs, webhooks, email)
- Exports of the role list and role mappings (`GET _security/role`, `GET _security/role_mapping`)
- A few sample audit log records, with personal data masked
- Screenshots comparing search results by privilege: the same search with two roles giving different results
- The API key list and expiration policy
- What is not in place yet, with a remediation schedule. Showing a schedule gets you approved faster than hiding the gap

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
