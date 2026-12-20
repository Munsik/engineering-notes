---
title: "Elasticsearch roles and Kibana spaces for multi-team access"
description: "Use spaces to separate Kibana objects and roles to restrict index access. Test with all the roles a user holds because their grants add up."
translatedFrom: cd1784674ac185275bc8f7840d7675ceff5e34ad
sidebar:
  label: 01. Roles and spaces
  order: 1
---

An employee changes teams. The old dashboard disappears from Kibana. Can the employee still query the former team’s logs directly? Check how job duties and data access combine across roles.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Official documentation rechecked in November 2026.
- How combined roles behave and the Discover privilege names were checked on Elastic Cloud Hosted 9.5.5 with API key role descriptors. Test code is in [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access).
- Follow-up on Elasticsearch 9.6.0 (local) covered document and field visibility with combined roles.

Basic includes role-based access control and Kibana Spaces. For SAML group mapping, also check the single sign-on entry under Platinum or Enterprise. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Three layers of privileges

```mermaid
flowchart TB
  U["User, API key"] --> R["Role"]
  R --> C["Cluster privileges<br/>monitor, manage_ilm, monitor_inference ..."]
  R --> I["Index privileges<br/>read, write ... per index pattern<br/>+ DLS, FLS"]
  R --> K["Kibana privileges<br/>features per space: Discover, Dashboards, Alerting ..."]
  I --> D[("Data")]
  K --> S[("Saved objects<br/>dashboards, rules, data views")]
```

| Layer | What it controls | Example |
| --- | --- | --- |
| Cluster privileges | Cluster-level APIs | `monitor` (read status), `manage_ilm`, `monitor_inference` (semantic search) |
| Index privileges | Which indices can be read or written, and which documents and fields within them | `read` on `logs-payment-*`, with DLS limited to documents whose `org.id` is the user's team |
| Kibana privileges | Which features can be used in which space | In the `payment` space, read on Discover and Dashboards, none on Alerting |

Kibana privileges live inside the Elasticsearch role as application privileges (`kibana-.kibana`). One role holds all three layers.

## A space is not a data boundary

Kibana spaces separate saved objects such as dashboards, data views and rules. They do not separate data.
A user with privileges only in the `payment` space can still create their own data view, or use Dev Tools and the API, and read every log if their role has `read` on `logs-*`. Keeping a single data view in the space tidies the screen; it is not access control.

| What you want to stop | Use |
| --- | --- |
| Seeing or editing another team's dashboards and rules | Spaces and per-space Kibana privileges |
| Reading another team's data | Index privileges (if you can split indices), DLS (if data is mixed in one index) |
| Seeing specific fields (national ID, salary) | FLS |
| Working around it with Dev Tools | Set the Dev Tools feature to none. But with index privileges the API still works, so index privileges remain the real boundary |

## How to split roles

### Separate duty roles from data roles

Putting duty and data boundary in one role produces "teams × duties" roles. Split them and give users both, and you get "teams + duties".

| Kind | Contains | Example |
| --- | --- | --- |
| Duty role | Cluster privileges, Kibana feature privileges | `job-analyst` (read on Discover and Dashboards), `job-operator` (all on Alerting and Cases), `job-admin` |
| Data role | Index privileges, DLS, FLS | `data-payment-logs`, `data-hr-restricted` |

This split runs straight into the trap in "When several roles combine" below. If a data role has DLS or FLS, another role on the same index can lift that restriction. As a rule, duty roles carry no index privileges.

### Naming

Name roles so the name says what they do. In an audit, the role list itself works as documentation.

```text
job-<duty>                job-analyst, job-operator
data-<data>-<scope>       data-payment-logs-read, data-hr-restricted-read
svc-<service>             svc-fleet-output, svc-report-batch
```

Give built-in roles such as `superuser` and `kibana_admin` to a few operators only, and give regular users roles you defined instead of built-in roles such as `viewer` and `editor`. Built-in roles often cover all indices and cannot hold a data boundary.

### Map SSO groups to roles

With SAML, OIDC or LDAP, do not assign roles to people directly; connect groups through role mappings. Joiners, leavers and team moves are then handled by group changes in the HR system.

```json
PUT _security/role_mapping/payment-analysts
{
  "enabled": true,
  "roles": ["job-analyst", "data-payment-logs-read"],
  "rules": {
    "all": [
      { "field": { "realm.name": "corp-saml" } },
      { "field": { "groups": "elastic-payment-analyst" } }
    ]
  }
}
```

On ECH, add the SAML or OIDC realm in the deployment settings, and create role mappings with the API above or on the Kibana Role Mappings page.

## When several roles combine

A user with several roles gets the union of their privileges. On the same index, DLS queries are combined with OR and FLS fields are combined as a union ([Controlling access at the document and field level](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)). If any one role has no restriction, the restriction is gone.

I checked this in the lab on a 2-million-document index (`lab-acl`) with API keys that carry two role descriptors.

| Combination | Documents visible | Fields visible |
| --- | --- | --- |
| DLS (`dept: d3`) + FLS (excluding `salary`, `ssn_masked`) alone | 100,101 | Neither field |
| The role above + `read` on `lab-*` (no restriction) | 2,000,000 | Both fields visible |
| `dept: d3` (no FLS) + `dept: d4` (FLS excluding `salary`) | 200,390 | `salary` visible on d4 documents too |

The third one is easy to miss. FLS combines per index, not per document, so the d3 role's "all fields" applied to the d4 documents as well. The average `salary` came back as 6,496 for d3 and 6,497 for d4.
If you need different DLS and FLS per document in the same index, look at splitting the index first. The official documentation gives the same advice.

## Checking privileges

Check from the user's point of view that the roles do what you designed.

```json
GET _security/user/_privileges

POST _security/user/_has_privileges
{
  "index": [
    { "names": ["logs-payment-*", "logs-hr-*"], "privileges": ["read"] }
  ],
  "application": [
    { "application": "kibana-.kibana", "resources": ["space:payment"], "privileges": ["feature_discover_v2.read"] }
  ]
}
```

In Kibana 9.x the Discover feature ID is `discover_v2`. Roles created in the 9.x UI store `feature_discover_v2.*` privileges, so check with the same name. This is what I saw on ECH 9.5.5:

| Privilege stored in the role | Check `feature_discover_v2.read` | Check `feature_discover.read` | Discover in the menu |
| --- | --- | --- | --- |
| `feature_discover_v2.read` (created with the 9.5 Kibana role API) | `true` | `false` | Shown |
| `feature_discover.read` (created directly with the old name) | `true` | `true` | Shown |

Checking a new role with the old name returns `false`. The user can use Discover, but the check says they cannot. Checking with the new name returns `true` for both old and new roles, so write check scripts with the new name. For other features, look up the current names with `GET _security/privilege/kibana-.kibana` first. On 9.5.5, both `feature_discover.*` and `feature_discover_v2.*` were registered.

`_has_privileges` answers for the caller. To check as another user, log in as that user, or create a short-lived API key with the same role descriptors and call it with that key. That is how the measurements in this article and in [02](../02-dls-fls/) were made.

As a quarterly review, look at:

- The role list and each role's index patterns. Roles with `*` or overly broad patterns
- Roles assigned to people directly (outside role mappings), and whether the reason for the exception is recorded
- The number of accounts with `superuser`
- Users who hold a role with DLS and a role without it on the same index

## Combining roles on the same index

On local 9.6.0 Trial we indexed two documents per department. An API key limited to `public` in department 0 saw one field in each of two documents in both runs. Adding a role granting only `extra` in department 1 exposed **both fields on all four documents**, including `extra` in department 0.

Visible document-field pairs rose from two to eight. If that exceeds your intended scope, separate the principals and repeat the search. Both Discover privilege names passed `_has_privileges` in the assigned space and failed in default. Test data visibility separately from UI access. We did not log into the browser with these keys.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [access1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access1.json) · [access2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/access2.json)

## Decision guide

With the limited role, the account read one of two documents. Adding unrestricted read access to the same index exposed both. This test varied index privileges only. It did not change Kibana spaces. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Use a test account with the same effective permissions as the user.**

Another role can grant index access even when a dashboard is hidden in a space. Have the access administrator query an allowed document and an excluded one. If both appear, revisit the role mappings.

</aside>

| Decision | Guide |
| --- | --- |
| Role unit | Duty roles and data roles. No index privileges in duty roles |
| Separating team data | Index privileges if you can split indices, DLS if the data is mixed |
| Spaces | For separating dashboards and rules. Not for data access control |
| Connecting users | SSO groups through role mappings |
| Built-in roles | For operators only. Regular users get roles you defined |
| Indices with DLS or FLS | Check that no unrestricted role on that index is attached as well |
