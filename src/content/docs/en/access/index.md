---
title: Security and access control
description: Access control for when several teams share Elastic or sensitive data goes in. Role and space design, hiding documents and fields with DLS and FLS, audit logs, API key lifecycle, and how to answer security review questions, with lab measurements.
translatedFrom: 7a06b3f8618c0137915c60f3f40e0dd6764e1606
sidebar:
  label: Overview
  order: 0
---

Most deployments start with a few admin accounts. Once more teams use it and personal data or security logs come in, the questions change: who can see which data, what you can show to prove it, and whether a leaver's key is still alive.
This collection covers the settings and operating practices that answer those questions. I picked the topics from what security reviews at large Korean enterprises and financial institutions actually ask.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Deployment types are self-managed and Elastic Cloud Hosted (ECH); differences are noted in the text.
- Each article states its version and test environment at the top. Test code and results are in [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access) in the repository.
- Setup steps for SSO (SAML, OIDC, LDAP) are well covered by the official documentation and not repeated here. This collection is about permissions and auditing after authentication.
:::

## Contents

| # | Topic | What it covers |
| --- | --- | --- |
| 01 | [Roles and spaces](01-roles-and-spaces/) | Splitting roles by duty and data boundary, Kibana spaces and feature privileges, role mapping, what happens when several roles combine |
| 02 | [DLS and FLS](02-dls-fls/) | Settings that hide documents and fields, performance measured on a 2-million-document index, what still leaks through aggregations and metadata, combined roles |
| 03 | [Audit logs](03-audit-log/) | What to record, Elasticsearch versus Kibana audit, enabling it on ECH, retention and search |
| 04 | [API key lifecycle](04-api-keys/) | Personal, service and Kibana-managed keys, expiration and invalidation, what to do when the owner changes |
| 05 | [Answering security review questions](05-security-review/) | Common review items and answers, and the settings and records to show as evidence |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| How do I let each team see only its own data? | Use index privileges if you can split the data by index, and DLS if it is mixed in one index. | [01](01-roles-and-spaces/), [02](02-dls-fls/) |
| Does DLS slow search down? | On a 2-million-document index the search time barely changed. The first request is slower while the bitset is built. | [02](02-dls-fls/#performance) |
| Can hidden documents still leak information? | Documents and field values are hidden, but index-level information such as scoring statistics and the field list remains. | [02](02-dls-fls/#what-still-leaks) |
| How do I record who queried what? | Turn on audit logging. It is off by default, and on ECH it has to be sent to a monitoring deployment before you can see it. | [03](03-audit-log/) |
| What about a leaver's API keys? | Deactivating the account does not stop the keys behind the rules and workflows that person saved. Save the rules and workflows again with an operations account first, then find and invalidate that person's keys. In the reverse order, the rules and workflows start failing. | [04](04-api-keys/) |

## Reading order

I recommend reading 01 and 02 first. The rest of the design depends on how roles are split and what is hidden inside a shared index. 02 builds on "When several roles combine" in 01.
04 covers keys used by people, services and Kibana. Read it alongside the roles you defined in 01.
03 covers audit logs, which record whether those settings behave as intended. 05 regroups 01 to 04 around security review questions, so read it last. If a review is coming up soon, start with 05 and jump to the articles it points to.
