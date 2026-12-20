---
title: "Elasticsearch DLS and FLS with multiple roles"
description: "DLS limits which documents a user can read. FLS limits the fields. Check whether another role grants unrestricted access to the same index."
translatedFrom: 3c4b9f8f74f915c796355a2d3bd8fe81b0130b78
sidebar:
  label: 02. DLS and FLS
  order: 2
---

Two departments share an index. Staff should see their own department’s records, with salaries hidden even there. What do document-level security (DLS) and field-level security (FLS) change in the results and in query latency?

:::note[Scope]
Checked December 20, 2026. [DLS and FLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) are generally available in Stack 9.6. Both [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) list them under Platinum and Enterprise. We recalculated the figures from [individual responses on a local 9.6.0 trial](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access).

For new self-managed customers, Platinum is no longer available. Existing subscribers can renew or expand their subscriptions.
:::

[Key takeaway](#key-takeaway)

## Settings

This example grants the payments team read access. It assumes `org.id` is a keyword. The document filter goes in `query` and the field restrictions in `field_security`. Exclude subfields of salary and identification numbers as well.

```json
POST _security/role/data-payment-logs-read
{
  "indices": [
    {
      "names": ["logs-app-*"],
      "privileges": ["read", "view_index_metadata"],
      "query": { "term": { "org.id": "payment" } },
      "field_security": {
        "grant": ["*"],
        "except": ["user.ssn", "user.ssn.*", "user.salary", "user.salary.*"]
      }
    }
  ]
}
```

Check the [documented restrictions](https://www.elastic.co/docs/deploy-manage/security/limitations) first. Design accounts with document or field restrictions for read-only use. Update operations, including those in bulk requests, are unsupported. The DLS role query cannot contain `has_child` or `has_parent`. This restriction does not apply to those queries in a search request.

## Performance

We indexed 20,000 synthetic documents on one primary with no replica. For a document number starting at zero, the department is the remainder after division by 20. The salary is 3,000 plus the remainder after division by 7,000. Each search requested an exact count, the mean salary and one hit.

`all` grants unrestricted read access. `department` limits results to department 3. `masked` hides salary only. `both` applies both restrictions. `both_plus_read` adds another role with unrestricted read access to the same index. We cleared both caches before each condition and ran 13 searches with the request cache off. The second node ran the conditions in reverse order.

[Search response time (`took`)](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) measures server processing time. Timings below are milliseconds, run one / run two. After setting aside the first request, we averaged the sixth and seventh sorted times of the remaining twelve. Counts and mean salaries agreed across runs.

| Grant | Hits | Mean salary | First | Median | Range |
| --- | --- | --- | --- | --- | --- |
| `all` | 20,000 | 6,349.5 | 43 / 2 | 2 / 1 | 1–8 / 1–2 |
| `department` | 1,000 | 6,343 | 15 / 9 | 2 / 1 | 1–6 / 1–7 |
| `masked` | 20,000 | null | 5 / 2 | 1 / 2 | 1–3 / 1–9 |
| `both` | 1,000 | null | 4 / 13 | 2 / 2 | 1–5 / 1–2 |
| `both_plus_read` | 20,000 | 6,349.5 | 1 / 38 | 1 / 2 | 1–3 / 1–5 |

In both runs, the first condition tested had the slowest initial request. Within a condition, the two medians differed by at most 1 ms. With salary hidden, the mean was null. A null mean does not imply zero pay, and a shorter time for a different result tells us little about efficiency. Check for equivalent business results before reversing the order and comparing the initial and repeated requests separately.

The [original 9.5.5 collector](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59) stored only the seventh value as `median` in the [summary](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json). The sixth value and individual responses are unavailable, so the comparison excludes those timings.

## What still leaks

The [security limitations](https://www.elastic.co/docs/deploy-manage/security/limitations) explain that DLS does not change the global index statistics used for scoring. Aggregations can reveal information about inaccessible documents. If even the size of another team's dataset is sensitive, consider separate indices and check access to each one.

## When several roles combine

We tested the [role combination rules](../01-roles-and-spaces/#when-several-roles-combine) [twice with four tickets](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review). Restricting access to A returned two tickets with mean salary 4,000. Hiding salary and contact details as well gave a null mean on those same tickets. Adding unrestricted read access exposed salaries and contacts on all four tickets across both teams, with a mean of 4,500. Counts and means agreed in both runs. This smaller test checked every field of every returned document.

## Operational checks

- Include a document with no department. Excluding one department and explicitly allowing another can give different results when the field is missing.
- The [request cache](https://www.elastic.co/docs/deploy-manage/security/limitations) is disabled for DLS queries templated with stored scripts and searches that mix local and remote indices. The separate [node query cache](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) does not cache `term` queries. We did not isolate the effect of each cache here.
- For applications that call a search tool, repeat the test with the credentials it actually uses. See [checking access before assembling context](../../search/07-context-assembly/).

## Decision guide

Each document contained `team` and `private`. The limited role exposed only `team` on team A’s document. An additional unrestricted read role exposed both fields on both teams’ documents. This comparison did not measure latency. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Pause approval if an employee can read a teammate’s salary despite a policy that hides it.**

A test that excludes other teams’ records can miss this exposure. In our test, adding unrestricted read access to the same index revealed salaries in both departments. Apply all the employee’s roles together. Approve only after the user sees the permitted documents and the salary field stays hidden.

</aside>

| Decision | Guide |
| --- | --- |
| Split index or DLS | Split if data volume or field names are sensitive too; DLS if only document content is |
| DLS query | `term` or `terms` on keyword fields. Compute complex conditions into a permission field at ingest |
| FLS | Put sensitive fields and their multi-fields in `except` together |
| Several roles | No unrestricted role on the same index. Split the index if teams need different FLS |
| Checking performance | Compare initial and repeated requests separately for equivalent results |
| Operational watch | Count documents missing the permission field |
