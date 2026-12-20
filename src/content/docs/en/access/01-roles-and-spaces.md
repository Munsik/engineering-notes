---
title: "Elasticsearch roles and Kibana spaces for multi-team access"
description: "Use spaces to separate Kibana objects and roles to restrict index access. Test with all the roles a user holds because their grants add up."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 01. Roles and spaces
  order: 1
---

An employee changes teams. The old dashboard disappears from Kibana. Can the employee still query the former team’s logs directly? Check how job duties and data access combine across roles.

:::note[Scope]
- Elasticsearch and Kibana 9.x. Official documentation rechecked in November 2026.
- The [department counts and mean salaries](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json) come from API keys with different role descriptors on Elastic Cloud Hosted 9.5.5.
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
| Cluster privileges | Cluster-level APIs | [Elasticsearch privileges](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) include `monitor` (cluster health), `manage_ilm` and `monitor_inference` (read-only inference operations) |
| Index privileges | Which indices can be read or written, and which documents and fields within them | `read` on `logs-payment-*`, with DLS limited to documents whose `org.id` is the user's team |
| Kibana privileges | Which features can be used in which space | In the `payment` space, read on Discover and Dashboards, none on Alerting |

Kibana privileges live inside the Elasticsearch role as application privileges (`kibana-.kibana`). One role holds all three layers.

## A space is not a data boundary

Kibana spaces separate saved objects such as dashboards, data views and rules. They do not separate data.
An employee who sees only the `payment` space may still read other teams’ logs through the Elasticsearch API if they can reach it and have unrestricted `read` on `logs-*`. [Creating a data view](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view) also requires Data View Management in Kibana and `view_index_metadata` in Elasticsearch.

| What you want to stop | Use |
| --- | --- |
| Seeing or editing another team's dashboards and rules | Spaces and per-space Kibana privileges |
| Reading another team's data | Index privileges (if you can split indices), DLS (if data is mixed in one index) |
| Seeing specific fields (national ID, salary) | FLS |
| Working around it with Dev Tools | Set the Dev Tools feature to none. But with index privileges the API still works, so index privileges remain the real boundary |

## How to split roles

### Separate duty roles from data roles

Suppose four teams each perform the same three duties. A role for every combination takes 4 × 3 = 12 roles. If duties and data access can vary independently, four data roles and three duty roles cover the same combinations with seven roles.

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

Check the scope of each [built-in role](https://www.elastic.co/docs/reference/elasticsearch/roles). `kibana_admin` grants Kibana feature access in every space. Both `viewer` and `editor` grant read access to indices whose names do not start with a dot. Create a narrower role for a team that needs only specific spaces and indices.

### Map SSO groups to roles

With SAML, OIDC or LDAP, [map groups to roles](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles). After a transfer, compare the group information received at the next sign-in with the roles the employee actually received.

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

I queried [two million records on ECH 9.5.5](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json) with two role descriptors per API key. The 100,101 hits for d3 came from a separate DLS-only run. The archive lacks a standalone run that also hid salaries.

| Combination | Documents visible | Fields visible |
| --- | --- | --- |
| d3 only, salary hidden + `read` on `lab-*` (no restriction) | 2,000,000 | Both fields visible |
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

The example uses `feature_discover_v2.read`. Check the application, resource and privilege names stored in the role on your deployment. The 9.5.5 archive has no per-name responses or menu captures. The 9.6.0 test below granted both names together, so it cannot establish whether either one implies the other.

`_has_privileges` reports the caller’s privileges. To check a transfer, use a test account with the employee’s effective roles. This experiment and [02](../02-dls-fls/) used API keys. When you [create an API key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key) with role descriptors, the key gets the intersection of those grants and the creator’s permissions. A document may be absent simply because the creator cannot read it.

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

**Use a test account to check whether an employee who changed teams can still read the former team’s logs.**

A hidden dashboard does not revoke index access. Apply all the roles held after the move and query one record from each team. If the former team’s record is still visible, keep the transfer open and check the role mappings.

</aside>

| Decision | Guide |
| --- | --- |
| Role unit | Duty roles and data roles. No index privileges in duty roles |
| Separating team data | Index privileges if you can split indices, DLS if the data is mixed |
| Spaces | For separating dashboards and rules. Not for data access control |
| Connecting users | SSO groups through role mappings |
| Built-in roles | Create a custom role if the built-in grants cover extra spaces or indices |
| Indices with DLS or FLS | Check that no unrestricted role on that index is attached as well |
