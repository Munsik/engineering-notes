---
title: "Elasticsearch DLS and FLS with multiple roles"
description: "DLS limits which documents a user can read. FLS limits the fields. Check whether another role grants unrestricted access to the same index."
translatedFrom: ee204b3b4f8a97f22de86dc621e1d4f5abddc6a1
sidebar:
  label: 02. DLS and FLS
  order: 2
---

Two departments share an index. Staff should see their own department’s records, with salaries hidden even there. What do document-level security (DLS) and field-level security (FLS) change in the results and in query latency?

:::note[Scope]
- Elasticsearch 9.x. Official documentation rechecked in November 2026 ([Controlling access at the document and field level](https://www.elastic.co/docs/deploy-manage/users-roles/cluster-or-deployment-auth/controlling-access-at-document-field-level)).
- Measured on Elastic Cloud Hosted 9.5.5. I reindexed 2 million syslog documents from the lab and added `dept` (20 teams), `grade` (5% `secret`), `owner`, `salary` and `ssn_masked` fields (`lab-acl`, 1 shard, 1 segment). I sent the same requests with API keys carrying different DLS and FLS settings.
- Test code and results are in [`labs/access/`](https://github.com/Munsik/engineering-notes/tree/main/labs/access).

Both matrices list field- and document-level security under Platinum and Enterprise. Granting ordinary role-based access does not apply these restrictions. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Settings

DLS is a query in the role's index privileges, and FLS is `field_security`.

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
        "except": ["user.ssn", "user.salary"]
      }
    }
  ]
}
```

- The DLS query uses the same syntax as a search query. The field that decides access per document (such as `org.id`) must be in the document at index time. Most of DLS design is making sure ingest fills that field every time.
- Templates that build the query from user attributes are common, for example inserting `{{_user.metadata.group_id}}`. For SSO users, check first with `GET _security/_authenticate` that the metadata the template uses is actually populated.
- Multi-fields must be hidden separately. Hiding `city` still shows `city.keyword`. Put both `city` and `city.*` in `except`.
- Users with DLS or FLS on an index are expected not to write to it. The update API and updates inside bulk requests are not supported.

## Performance

For each permission set and query, I cleared the query and request caches, recorded the first request separately and repeated it 12 times with the request cache off. The [original collector](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/access/run_in_kibana.js#L55-L59) saved the seventh sorted value as `median` in the [archive](https://github.com/Munsik/engineering-notes/blob/main/labs/access/results/ech-9.5.5.json). The sixth value is missing, so we cannot compute their average. Each repeat statistic below is the seventh value. Times are server-reported `took` in milliseconds.

| Privileges | Visible documents | Search (match, 10 hits) first / 7th | Aggregation (owner top 10 + avg salary) 7th | Count 7th |
| --- | --- | --- | --- | --- |
| No restriction | 2,000,000 | 0 / 0 ms | 128 ms | 1 ms |
| DLS one team (5%) | 100,101 | 4 / 1 ms | 60 ms | 0 ms |
| DLS ten teams (50%) | 1,001,022 | 4 / 2 ms | 104 ms | 1 ms |
| DLS bool (3 teams, excluding `secret`) | 260,324 | 13 / 2 ms | 69 ms | 1 ms |
| FLS (excluding `salary`, `ssn_masked`) | 2,000,000 | 8 / 2 ms | 78 ms | 1 ms |

With DLS, the first search took 4 to 13 ms and the seventh value among repeats was 1 to 2 ms. With FLS, the average salary was null. A faster aggregation returning different information does not establish a speedup. These records cannot isolate the effect of caching either.

In a [separate local 9.6.0 trial](https://github.com/Munsik/engineering-notes/tree/3d8a83328dbc1b5ed922994ec6f7f03a99588762/labs/access), I loaded 20,000 synthetic records on each of two fresh nodes and reversed the order of five permission sets. Limiting reads to department 3 and hiding salaries returned 1,000 hits and a null average in both runs. Adding unrestricted read access on the same index returned 20,000 hits and an average of 6,349.5 both times.

The unrestricted account’s first request took 43 ms when tested first and 2 ms when tested last. The combined roles ran in the opposite order and took 1 ms and 38 ms. In both runs the first permission set tested had the slowest initial request. Across the five sets, medians of the next 12 requests ranged from 1 to 2 ms. For a production comparison, vary the order and compare queries that return equivalent business results.

## What still leaks

### FLS

With a key that hides `salary` and `ssn_masked`, I tried several ways to get at them.

| Attempt | Result |
| --- | --- |
| `_source` | Neither field |
| `avg` aggregation | null |
| `range` query (`salary >= 9000`) | 0 hits. 284,634 as admin |
| `exists` query | 0 hits |
| `_field_caps` | Neither field in the list |

Fields hidden by FLS behaved as if they did not exist for that user. Counting matches on a value condition did not reveal anything either.

### DLS

With a key that sees only `dept: d3`:

| Attempt | Result | What leaks |
| --- | --- | --- |
| `terms` aggregation (`dept`) | Only d3, 100,101 | Nothing |
| `_field_caps` | All fields, including `salary` and `ssn_masked` | Field names |
| `bg_count` of `significant_terms` | 2,000,000 | Total documents in the index |
| BM25 statistics in `explain` | N = 2,000,000 | Total documents, term frequencies |
| `_terms_enum` | Empty list | Nothing |
| `profile: true` | Rejected: `A search request cannot be profiled if document level security is enabled` | Nothing |

DLS hides documents, but index-level information remains. The official documentation also says the index statistics used for scoring ignore the role query, and that aggregations can reveal terms or counts from documents the user cannot access.
Two cases matter in practice.

- The field names themselves are sensitive (a business or project name in a field name). DLS cannot hide them, so add FLS or split the index.
- The size of another team's data is sensitive (total transactions). Split the index.

## When several roles combine

When several roles apply to the same index, DLS queries combine with OR and FLS fields combine as a union. What I measured:

| Combination | Documents visible | `salary` |
| --- | --- | --- |
| d3 only, salary hidden + `read` on `lab-*` | 2,000,000 | Visible |
| d3 (no FLS) + d4 (FLS excluding `salary`) | 200,390 | Visible for d3 and d4 |

In the last combination the d4 role tried to hide `salary`, but the d3 role had no FLS, so "all fields" applied to the whole index. If teams need different fields hidden, split the index instead of solving it with DLS and FLS combinations. Role design is in [01](../01-roles-and-spaces/#when-several-roles-combine).

## Operational checks

- The example `term` query excludes documents without `org.id`. A query that only excludes one department with `must_not` can still match them. Test both cases with all the user’s roles. Count missing fields under an audit identity that can see the full set.

```sql
FROM logs-app-*
| WHERE @timestamp > NOW() - 1 day AND org.id IS NULL
| STATS missing = COUNT(*) BY data_stream.dataset
```

- Unsupported queries: DLS role queries cannot use `has_child`, `has_parent`, terms lookup or date math with `now`. Suggesters are ignored for users with DLS.
- Request cache: a role query templated with a stored script disables the request cache. For pages such as dashboards that repeat the same requests, use inline templates or fixed queries.
- RAG and agents: semantic search and agent tools that run with user privileges get DLS applied as is. [Search 07](../../search/07-context-assembly/#permissions) checked this the same way.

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
| Checking performance | Measure first and repeated requests separately on the production index |
| Operational watch | Count documents missing the permission field |
