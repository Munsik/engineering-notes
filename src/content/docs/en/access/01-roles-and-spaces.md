---
title: "Elasticsearch roles and Kibana spaces for multi-team access"
description: "Check access after a team transfer. Review Kibana space privileges separately from the documents and fields visible under all assigned roles."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Roles and spaces
  order: 1
tags: [access, audit]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

An employee moves from HR to the payments team. The old dashboard disappears from Kibana. Can the employee still query the former team’s logs directly? Check how job duties and data access combine across roles.

:::note[Scope]
On December 28, 2026, we checked the documentation and archived test results for self-managed Stack 9.6 and Elastic Cloud Hosted (ECH). [Role management](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/kibana-role-management) and [Kibana spaces](https://www.elastic.co/docs/deploy-manage/manage-spaces) are generally available, starting at [Basic for self-managed deployments](https://www.elastic.co/subscriptions) and [Standard for ECH](https://www.elastic.co/subscriptions/cloud). Both matrices list SAML single sign-on and document- and field-level security under Platinum and Enterprise.

The [local 9.6.0 Trial ticket study](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) and the two other comparisons below used separate sets of synthetic data. None tested external authentication or the browser interface.

For new self-managed customers, Platinum is no longer available. Existing subscribers can renew or expand their subscriptions.
:::

[Key takeaway](#key-takeaway)

## Three layers of privileges

```mermaid
flowchart TB
  U["User"] --> R["All assigned roles"]
  R --> C["Cluster privileges<br/>monitor, manage_ilm, monitor_inference ..."]
  R --> I["Index privileges<br/>Read or write by index pattern<br/>DLS and FLS for read-only access"]
  R --> K["Kibana privileges<br/>features per space: Discover, Dashboards, Alerting ..."]
  I --> D[("Data")]
  K --> S[("Saved objects<br/>dashboards, rules, data views")]
```

[Cluster privileges](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) govern operations such as checking cluster health. Index privileges govern access to data. Kibana privileges determine which features a user can use in each space. One role can grant all three. Keeping a role for a job function can therefore preserve access to the former team’s data.

<span id="a-space-is-not-a-data-boundary"></span>

## Space access and index privileges

Hiding a menu in [space settings](https://www.elastic.co/docs/deploy-manage/manage-spaces) leaves the user's privileges intact. Revoking access to the HR space removes access to the dashboard in that space. A user who can reach Elasticsearch directly and still has unrestricted `read` on `logs-*` through another role can search `logs-hr-*`. Hiding Dev Tools leaves that path open.

[Creating a data view](https://www.elastic.co/docs/explore-analyze/find-and-organize/data-views/create-data-view) requires Data View Management in Kibana and `view_index_metadata` in Elasticsearch. A user who cannot create a data view may still have search access.

## How to split roles

Four departments with the same three jobs would need twelve roles if each combination had its own role. If the grants are independent, three job roles and four data roles suffice. For example, `job-analyst` grants Discover access in the relevant space and `data-payment-logs-read` grants read access to payment logs. Even if the job stays the same, check that the spaces still match the new assignment.

The [built-in roles](https://www.elastic.co/docs/reference/elasticsearch/roles) `viewer` and `editor` also grant read access to local indices whose names do not start with a dot. The `kibana_admin` role grants access to Kibana features across all spaces. Use a custom role if those grants are too broad.

### Map SSO groups to roles

First confirm that the SAML realm receives the identity provider’s groups. In this [role mapping](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/mapping-users-groups-to-roles) example, both the realm and group under `all` must match before the user receives the two existing roles. The [mapping API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-put-role-mapping) takes either a fixed list in `roles` or dynamically generated role names in `role_templates`. After a transfer, compare the user's groups at the next sign-in with the roles actually assigned.

```text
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

For [read grants on the same index](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level), document-level security (DLS) combines queries with OR. Field-level security (FLS) takes the union of allowed fields. This loses the pairing between each department and its fields. A field allowed by one role can appear on documents readable through another. Use DLS and FLS with read-only accounts. If departments need different field restrictions, consider separate indices and check for roles that can read both.

## Checking privileges

[Check the caller’s privileges](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-has-privileges) for each index and space separately. The example asks about read access to payment and HR logs and Discover access in the payment space. `payment` is the space ID. Renaming the space leaves that ID unchanged. Check the application and privilege names for your deployment. Compare the privilege check with search results to see which documents and fields are visible.

```text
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

When you specify roles for an [API key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-create-api-key), the key combines the requested grants with the owner’s privileges at creation, allowing only their intersection. [Updating a key](https://www.elastic.co/docs/api/elasticsearch/operation/operation-security-update-api-key) refreshes that snapshot even if you change only the metadata. A key whose issuer lacks access to the former team’s data can hide a grant the employee still has. Before relying on a test account, compare its full set of roles with the employee’s roles after a fresh sign-in.

## Combining roles on the same index

In each of two local 9.6.0 Trial runs on December 18, 2026, we used two documents per department. We compared the same search under two API keys with different role combinations. The total counts every field returned in `_source` once per document.

| Read grants per key | Documents, runs 1 / 2 | Total fields, runs 1 / 2 |
| --- | --- | --- |
| `public` for department 0 only | 2 / 2 | 2 / 2 |
| Separate roles for `public` in department 0 and `extra` in department 1 | 4 / 4 | 8 / 8 |

With both roles, even department 0’s documents exposed `extra`. Each of the four documents returned both `public` and `extra`, giving eight fields in total. Both counts matched across runs. If policy hides `extra` in department 0, review the mappings that grant both roles together.

The two keys gave identical results on the space checks, yet one returned two documents and the other returned four. With both Discover privilege names granted together, both checks returned true in the assigned space and false in the default space. This does not establish whether one name implies the other or whether a menu was visible.

[Setup and code](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/replay) · [Run one](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access1.json) · [Run two](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/replay/results/access2.json)

The [separate ticket study](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) on December 20 used a fresh key for each combination of grants. Both runs gave the same results. With document and field restrictions, only the department and ticket number were visible on two tickets from A. With an additional unrestricted read grant on the same index, contact details appeared on all four tickets across A and B. The earlier 9.5.5 department totals lack individual responses and are excluded here.

[Key takeaway](#key-takeaway)

## Decision guide

On December 19, [two local 9.6.0 runs compared two test accounts](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103). The restricted account could read one of two documents. The other account also had unrestricted read access to the same index and could read both. Both runs compared index privileges only. They involved no space change or employee sign-in.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**The employee may still be able to read the former team’s logs. Don’t sign off on the transfer just because the dashboard is gone.**

Use a test account with all the roles held after the transfer. In the ticket study, an additional read grant exposed contact details on all four tickets. Check one known test document per team. The new team’s document and required fields should be visible and the former team’s document should be hidden. If you see the former team’s document or cannot see the new document or a required field, keep the transfer open and review roles and mappings. An incomplete search also leaves the decision open.

</aside>

| Decision | Guide |
| --- | --- |
| Role design | Keep feature grants in job roles and index grants in data roles. |
| Team data | Use index privileges for separate indices or DLS to restrict reads within a shared index. |
| Spaces | Separate dashboards and rules. Check data access independently. |
| User assignments | Compare SSO group mappings with the roles actually granted. |
| Built-in roles | Consider custom roles if the grants cover extra spaces or indices. |
| DLS and FLS | Check other roles for broader grants on the same index. |
