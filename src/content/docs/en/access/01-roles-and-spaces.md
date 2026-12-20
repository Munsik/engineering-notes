---
title: "Elasticsearch roles and Kibana spaces for multi-team access"
description: "Use spaces to separate Kibana objects and roles to restrict index access. Test with all the roles a user holds because their grants add up."
translatedFrom: ebac77da799bb90fdce7ebb44f359500f8942c31
sidebar:
  label: 01. Roles and spaces
  order: 1
---

An employee changes teams. The old dashboard disappears from Kibana. Can the employee still query the former team’s logs directly? Check how job duties and data access combine across roles.

:::note[Scope]
Checked December 20, 2026 for self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). [Role management](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-role-management) and [Kibana spaces](https://www.elastic.co/docs/deploy-manage/manage-spaces) are generally available, starting at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list SAML single sign-on and document- and field-level security under Platinum and Enterprise.

The [local 9.6.0 trial](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) did not cover external authentication or the browser interface.

For new self-managed customers, Platinum is no longer available. Existing subscribers can renew or expand their subscriptions.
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

[Cluster privileges](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) govern operations such as checking cluster health. Index privileges govern access to data. Kibana privileges determine which features a user can use in each space. One role can specify all three.

## A space is not a data boundary

Hiding a menu in [space settings](https://www.elastic.co/docs/deploy-manage/manage-spaces) leaves the user's privileges intact. Revoking access to the HR space removes access to the dashboard in that space. A user who can reach Elasticsearch directly and still has unrestricted `read` on `logs-*` through another role can search `logs-hr-*`. Hiding Dev Tools leaves that path open.

[Creating a data view](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view) requires Data View Management in Kibana and `view_index_metadata` in Elasticsearch. A user who cannot create a data view may still have search access.

## How to split roles

Suppose four departments each have the same three jobs. One role per combination would take twelve roles. If job and data grants are independent, three job roles and four data roles suffice. For example, grant `job-analyst` access to Discover in the relevant space and put read access to payment logs in `data-payment-logs-read`.

The [built-in roles](https://www.elastic.co/docs/reference/elasticsearch/roles) `viewer` and `editor` also grant read access to indices whose names do not start with a dot. The `kibana_admin` role grants access to Kibana features across all spaces. Use a custom role if those grants are too broad.

### Map SSO groups to roles

In this [role mapping](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) example, both the realm and group under `all` must match before the user receives the two existing roles. The [mapping API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-put-role-mapping) takes either a fixed list in `roles` or dynamically generated role names in `role_templates`. After a transfer, compare the user's groups at the next sign-in with the roles actually assigned.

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

## When several roles combine

For [read grants on the same index](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level), document-level security (DLS) combines queries with OR. Field-level security (FLS) combines the sets of allowed fields. A field allowed for one department can therefore become visible on another department's records. Consider separate indices if different departments need different field restrictions.

## Checking privileges

[Check the caller's privileges](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-has-privileges) and run an actual search. Replace the example application, privilege and space names with the values in your deployment.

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

When you specify roles for an [API key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key), the effective privileges are the intersection of the requested grants and the issuer's privileges. A key issued by someone who cannot read the old department's documents may hide an access problem. Test both departments using an account with all the employee's roles after the transfer.

## Combining roles on the same index

On a local 9.6.0 trial, we indexed two documents per department and repeated the same search in two separate runs. To measure exposure, sum the number of fields returned in `_source` across all hits.

| Read grants on the API key | Documents, runs 1 / 2 | Total fields, runs 1 / 2 |
| --- | --- | --- |
| `public` for department 0 | 2 / 2 | 2 / 2 |
| Add a role granting `extra` for department 1 | 4 / 4 | 8 / 8 |

The second grant exposed `extra` even on department 0's documents. Counts agreed across runs. If the result exceeds policy, inspect mappings that assign both roles. With both Discover privilege names granted together, the privilege checks returned true in the assigned space and false in the default space. We did not test whether either name implied the other or whether menus were visible.

[Setup and code](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay) · [Run one](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [Run two](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

In the [separate ticket test](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review), adding unrestricted read access to a key that could see only two tickets from A exposed the contacts on all four tickets. The earlier 9.5.5 department totals lack individual responses and are excluded here.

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
