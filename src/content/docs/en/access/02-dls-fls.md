---
title: "Elasticsearch DLS and FLS with multiple roles"
description: "DLS limits which documents a user can read. FLS limits the fields. Check the documents and fields returned with all applicable read grants on the same index."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 02. DLS and FLS
  order: 2
tags: [access, protection]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Two departments share an index. Staff should see their own department’s records, but salaries must stay hidden even within the department. What do document-level security (DLS) and field-level security (FLS) change in the results and in query latency?

:::note[Scope]
We checked the documentation against the archived results on December 28, 2026. [DLS and FLS](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level) are generally available in Stack 9.6. Both [self-managed](https://www.elastic.co/subscriptions) and [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) list them under Platinum and Enterprise. The performance tables summarize [individual responses from local 9.6.0 Trial runs](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access).

New self-managed customers can no longer buy Platinum. Existing subscribers can renew or expand their subscriptions.
:::

[Key takeaway](#key-takeaway)

## Settings

This read-only role for the payments team assumes `org.id` is a `keyword` field. The `query` selects the department. The `field_security` rule excludes salary and identification numbers along with their subfields.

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

The `*` in `grant` can expose new fields that do not match an exclusion. If you know which fields people need, list those explicitly. Verify the result with all the user’s other read grants in effect.

Check the [documented restrictions](https://www.elastic.co/docs/deploy-manage/security/limitations) first. Design accounts with document or field restrictions for read-only use. Update operations, including those in bulk requests, are unsupported. The DLS role query cannot contain `has_child` or `has_parent`. This restriction does not apply to those queries in a search request.

## Performance

The measurement used the `sample` index, separate from `logs-app-*` in the configuration example. We indexed 20,000 synthetic documents on one primary with no replicas. For document numbers 0 through 19,999, the department is the remainder after division by 20. The salary is 3,000 plus the remainder after division by 7,000.

`all` grants unrestricted read access. `department` limits results to department 3. `masked` hides salary only. `both` applies both restrictions. `both_plus_read` adds unrestricted read access to the same index. We configured each case through role descriptors on an API key.

Each run used a fresh node and made 13 searches under each of five conditions. We reversed the order in the second run. Before each condition, we requested a reset of the query and request caches. We did not retain the reset responses. We disabled the request cache for every search. In all 130 responses, we checked the exact match count, the salary aggregation and the fields in the single hit returned. Counts and means agreed across runs.

[`took` in a search response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) measures server processing time. We did not measure end-to-end latency at the client.

| Grant | Matching documents | Mean salary |
| --- | ---: | ---: |
| `all` | 20,000 | 6,349.5 |
| `department` | 1,000 | 6,343 |
| `masked` | 20,000 | `null` |
| `both` | 1,000 | `null` |
| `both_plus_read` | 20,000 | 6,349.5 |

Compare the two cases that matched 1,000 documents from department 3. The mean salary was 6,343 for `department` and `null` for `both`. A null mean when salary is hidden does not mean zero pay. We sorted by `_doc` and requested one hit. Within each run and condition, all 13 responses returned the same document ID. That sample cannot establish field visibility across all 20,000 documents.

Timings below are in milliseconds. Each cell gives the first request, then the median and range for the next 12 requests. We sorted those 12 values and averaged the sixth and seventh to obtain the median.

| Grant | Run 1, first / median / range | Run 2, first / median / range |
| --- | --- | --- |
| `all` | 43 / 2 / 1–8 | 2 / 1 / 1–2 |
| `department` | 15 / 2 / 1–6 | 9 / 1 / 1–7 |
| `masked` | 5 / 1 / 1–3 | 2 / 2 / 1–9 |
| `both` | 4 / 2 / 1–5 | 13 / 2 / 1–2 |
| `both_plus_read` | 1 / 1 / 1–3 | 38 / 2 / 1–5 |

The slowest first request switched from `all` in run one to `both_plus_read` in run two. Each was the first condition on its node. For a given condition, the two medians differed by 0–1 ms. These runs cannot isolate the cost of the execution order or of a security setting. First establish that the workload returns equivalent documents, fields and aggregates, then compare initial and repeated requests separately.

The [original 9.5.5 collector](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59) stored only the seventh value as `median` in the [summary](https://github.com/Munsik/engineering-notes/blob/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/results/ech-9.5.5.json). The sixth value and individual responses are unavailable, so the comparison excludes those timings.

## What still leaks

The [security limitations](https://www.elastic.co/docs/deploy-manage/security/limitations) explain that DLS leaves the global index statistics used for scoring unchanged. Aggregations can reveal information about inaccessible documents. If even another team’s data volume or field names are sensitive, consider separate indices and check read access to each one. The salary test cannot establish that these other details stayed private.

## When several roles combine

For roles granting read access to the same index, [document filters combine with OR and the allowed fields form a union](../01-roles-and-spaces/#when-several-roles-combine). An unrestricted grant can remove a restriction imposed by another role.

In a [separate test](https://github.com/Munsik/engineering-notes/tree/800018e1018931cd3819d1c726dcea5fa9b478e3/labs/access/review) with four synthetic tickets, we checked every field on every returned hit in both runs. Access to department A alone returned IDs 0 and 2 with a mean salary of 4,000. Hiding salary and contact details left just the department and ticket number on those same two hits, with a null mean salary. Adding unrestricted read access exposed salaries and contact details on all four tickets across both departments. The mean for those four tickets was 4,500.

## Operational checks

- Include a document with no department. Excluding one department and explicitly allowing another can give different results when the field is missing.
- The [request cache](https://www.elastic.co/docs/deploy-manage/security/limitations) is disabled for DLS queries templated with stored scripts and searches that mix local and remote indices. The separate [node query cache](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings) does not cache `term` queries. We did not isolate the effect of each cache here.
- For applications that call a search tool, repeat the test with the credentials it actually uses. See [checking access before assembling context](../../search/07-context-assembly/).

## Decision guide

[Two other local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103) used two documents, each containing `team` and `private`. The limited role exposed only `team` on team A’s document. Adding unrestricted read access to the same index exposed both fields on both documents. This comparison did not measure latency.

[Key takeaway](#key-takeaway)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a team member can see a salary that policy keeps private, put approval on hold.**

Hiding other departments’ records can still leave salaries visible within a team. Check every read grant for the identity that runs the search. Correct excessive access, then confirm that no permitted documents are missing and no other documents appear. Verify that salaries stay hidden in both hits and aggregations.

</aside>

| Decision | Guide |
| --- | --- |
| Index boundaries and DLS | Consider separate indices if departments need different field access or even data volume is sensitive. |
| Document filter | Use `term` or `terms` on `keyword` fields. If you calculate access fields at ingest, account for later permission changes. |
| Field restrictions | Consider an explicit list of allowed fields. With `except`, check sensitive fields and their subfields together. |
| Multiple roles | Look for other roles granting unrestricted read access to the same index. |
| Performance | Separate first and repeated requests for equivalent results. |
| Monitoring | Track documents missing a field needed for access decisions. |
