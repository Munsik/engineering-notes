---
title: "Finding and limiting expensive Elasticsearch queries"
description: "Inspect long-running search tasks. Choose limits and alternatives according to the cause, such as large aggregations, deep pagination or leading wildcards."
translatedFrom: 62b60de10ee5ed1d8078839bbea592cba687e8e4
sidebar:
  label: 06. Heavy queries
  order: 6
---

Search slows down both on the last page of results and during a large aggregation. A blanket limit could block legitimate work. Match running tasks to requests to see where each one incurs its cost.

:::note[Correction · December 19, 2026]
The old example passed only a timestamp to the next page. This can skip documents with the same timestamp. Omit `search_after` on the first request and copy the last hit’s entire `sort` array thereafter.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.x. The official documentation was rechecked in November 2026. Where features went GA in different versions, the text says so.
- Most of the cluster settings below cannot be changed on Serverless. This article is written for self-managed and Elastic Cloud Hosted.
- The commands are in [`labs/operations/expensive-queries.console`](https://github.com/Munsik/engineering-notes/blob/298c2df12ec24f16d9a7b8139bcf38ac887b3c1b/labs/operations/expensive-queries.console).
- The commands were run on an Elastic Cloud Hosted 9.5.5 lab on November 30, 2026. Because the lab is shared, the protection settings were sent with `null` instead of a value, to check only that the setting names are accepted.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## Risky query types

| Type | Why it is heavy | Alternative |
| --- | --- | --- |
| terms aggregations on high-cardinality fields, a large `size` | Each bucket uses heap, and keyword fields build global ordinals | Page through with a composite aggregation, shorten the time range |
| Deep pagination (large `from` + `size`) | Each shard collects and sorts `from + size` hits | `search_after` with PIT |
| Leading wildcards (`*error`), long regexps | Scans the whole term dictionary | The `wildcard` field type, a different search design |
| `script` queries, `script_score` | Runs a script for every document | Compute the value at index time |
| Searching or aggregating on runtime fields | Computes the value for every document | Make it an indexed field if it is used often |
| Aggregating on text fields (`fielddata: true`) | Loads fielddata into heap | A keyword multi-field |
| Wide time range plus many indices | Work grows with the number of target shards | Limit the time range, data views per data tier |

These are the queries Elasticsearch classifies as "expensive" and can block all at once ([Limit expensive queries](https://www.elastic.co/docs/reference/query-languages/querydsl#query-dsl-allow-expensive-queries)).

- Queries that need a linear scan: `script` queries, and searches on numeric, date, keyword and similar fields that are not indexed and only have doc values
- Queries with a high up-front cost: `fuzzy`, `regexp`, `prefix`, `wildcard` (all except on the `wildcard` field type), and `range` on text and keyword fields
- Joining queries (`nested`, `has_child` and so on), runtime field searches
- Queries with a high per-document cost: `script_score`, `percolate`

terms aggregations and deep pagination are not on this list. They are limited by the count limits below.

A search on a keyword field that is not indexed and only has doc values is also an expensive query. The `logsdb_columnar` index mode (tech preview in 9.5 and 9.6) does not index non-text fields by default, so turning on `search.allow_expensive_queries: false` on a cluster that uses this mode also blocks keyword term searches ([Query DSL](https://www.elastic.co/docs/reference/query-languages/querydsl#query-dsl-allow-expensive-queries), [Data 03](../../data/03-storage-footprint/#four-structures-that-take-up-space)).

## Protection settings

| Setting | Default | What it limits | Dynamic |
| --- | --- | --- | --- |
| `search.max_buckets` | 65,536 | Aggregation buckets in one response | Yes |
| `search.allow_expensive_queries` | `true` | All of the expensive queries above | Yes |
| `search.default_search_timeout` | None (`-1`) | Default timeout when a request has none. The task is canceled when it is exceeded | Yes |
| `index.max_result_window` | 10,000 | `from + size` | Index setting |
| `index.max_inner_result_window` | 100 | `from + size` for inner hits and the top hits aggregation | Index setting |
| `index.max_terms_count` | 65,536 | Number of terms in a terms query | Index setting |
| `index.max_regex_length` | 1,000 | Length of the value in regexp and prefix queries | Index setting |
| `search.max_open_scroll_context` | 500 | Concurrently open scrolls | Yes |
| [`esql.query.result_truncation_max_size`](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) | 10,000 | Upper limit for ordinary ES\|QL `FROM` queries. [Raising it alone](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md) leaves the implicit limit unchanged. | Yes |

Sources: [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings), [Index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules), [The search API](https://www.elastic.co/docs/solutions/search/the-search-api#search-timeout), [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations).

This is the combination the official high JVM memory pressure page uses as an example.

```console
PUT _cluster/settings
{
  "persistent": {
    "search.max_buckets": 20000,
    "search.allow_expensive_queries": false,
    "search.default_search_timeout": "1m"
  }
}
```

What each setting does in practice:

- With `search.allow_expensive_queries: false`, those queries do not run and return an error that names the setting. Kibana screens that use wildcard searches or runtime fields can be blocked too, so tell users first.
- `search.default_search_timeout` applies only when the request has no `timeout`, and when the time is exceeded it cancels the request through the task cancellation API. Its resolution follows `thread_pool.estimated_time_interval` (200ms by default), so values shorter than 200ms mean nothing ([The search API](https://www.elastic.co/docs/solutions/search/the-search-api#search-timeout)).
- `timeout` in the request body applies to the query phase on each shard and returns partial results when exceeded. It does not end the request as a whole (same page).
- `LIMIT` and the result cap in ES|QL only limit the rows returned. `WHERE` and `STATS` still run over all the target data. A cap does not make a heavy ES|QL query light ([ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)).
- Do not raise `index.max_result_window` to allow deep pagination. The official documentation also says to use `search_after` instead of raising it.

Aggregations with many buckets often hit the request circuit breaker before `search.max_buckets`. How to narrow down a 429 `[request]` breaker error is in [03](../03-node-failure-triage/#circuit-breaker-429).

I indexed three distinct values on one shard and lowered `search.max_buckets` to 2. A terms aggregation requesting two buckets succeeded. Requesting three returned HTTP 400 with `too_many_buckets_exception` in both runs. The limit of 2 was chosen for [this isolated test](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries).

**Which searches break?** On a separate local 9.6.0 cluster I indexed 100 documents for each of eight keyword values and set `search.allow_expensive_queries` to true, false and then null twice. The exact term `service-1` returned 100 all six times. The [wildcard](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-wildcard-query) `*-1` returned 100, then HTTP 400, then 100 each time. While restricted, success was 2/2 for term and 0/2 for wildcard. Treating the rejection as zero matches hides a failure. Replay dashboard traffic first and switch to exact terms where semantics permit. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-restart.json) · [Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)

## Limits on the Kibana side

Check the current space in [Advanced Settings](https://www.elastic.co/docs/reference/kibana/advanced-settings). On December 19, 2026, [Search Timeout](https://www.elastic.co/docs/reference/kibana/advanced-settings#search-timeout) displayed 1,200,000 ms in the default space on ECH 9.6.0. We read the setting without running a 20-minute query.

| Setting | Default | What it does |
| --- | --- | --- |
| `search:timeout` | 600,000 ms (10 minutes) in Stack 9.0–9.5 and 1,200,000 ms (20 minutes) in 9.6 | Maximum timeout for Kibana searches. Zero disables this limit only. |
| `histogram:maxBars` | 1,000 | Maximum bars in date and number histograms. The interval widens beyond that |
| `discover:sampleSize` | 500 | Maximum documents loaded into the Discover document table |
| `data_views:fields_excluded_data_tiers` | None | Tiers to skip when reading the field list (for example `data_cold,data_frozen`) |

Keep `histogram:maxBars` below `search.max_buckets` divided by the largest number of aggregations in one visualization (same page). A short default time range on dashboards also helps a lot. A dashboard that opens on a 30-day range aggregates 30 days of data every time it opens.

## Finding and canceling running queries

### Kibana Query activity

From Stack 9.4, as a preview, the Query activity screen in Kibana shows running ES|QL, Query DSL, EQL, SQL, multi-search and async search requests in one place. You can see run time, origin (Discover, Dashboard and so on) and the query body, and cancel right there. By default it shows only queries that have run for more than 100ms. Change the value with `query_activity:minRunningTime` ([Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)).

| Action | Elasticsearch privilege | Kibana privilege |
| --- | --- | --- |
| View the list | `monitor` | Query activity read |
| Cancel | `manage` | Query activity all |

### Task management API

On versions without Query activity, use the task management API ([Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)).

```console
GET _tasks?detailed=true&human=true&group_by=parents&actions=indices:data/read/search*,indices:data/read/esql*,indices:data/read/eql*,indices:data/read/sql*,indices:data/read/msearch*,indices:data/read/async_search*

POST _tasks/<node_id>:<task_id>/_cancel
```

1. Pick the tasks with a long `running_time`. With `group_by=parents`, the per-shard child tasks are grouped under their parent.
2. Use the query body in `description` and `X-Opaque-Id` in `headers` to see who sent the request.
3. Check that `cancellable` is `true`, and cancel the parent task, not a child. One query creates several tasks.
4. `cancelled: true` only means the cancel request was received. Query again until the task disappears from the list. If it does not, use hot threads to see what is stuck.

The task list is a snapshot of what is running right now. Queries that already finished do not appear, so find heavy queries that keep coming back with [query logging or the slow log in 05](../05-slow-cluster/#recording-slow-requests).

## Lighter ways to get the same result

**For the full list of values in a high-cardinality field**, page through with a composite aggregation. It returns a fixed number of buckets at a time, and you request the next batch with `after_key`.

```console
GET logs-app-*/_search
{
  "size": 0,
  "query": { "range": { "@timestamp": { "gte": "now-1d" } } },
  "aggs": {
    "by_user": {
      "composite": {
        "size": 1000,
        "sources": [ { "user": { "terms": { "field": "user.name" } } } ]
      }
    }
  }
}
```

**Zero count error still left five services out.** On ECH 9.6.0 I indexed 25,000 documents per service for eight services. In both runs [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) with `size: 3` returned three keys. The error bound on returned counts was zero, yet `sum_other_doc_count` was 125,000. Coverage was 3 distinct keys out of 8 known services, or 37.5%.

[Composite](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation) returned 3, 3, 2 and then 0 buckets on each pass. Coverage was 8/8 both times. Use terms for the leaders. For an inventory, page with the returned `after_key`. This small test measures completeness only. It cannot establish heap or latency savings at high cardinality. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-aggregation.json)

Start with the [general recommendations](https://www.elastic.co/docs/deploy-manage/production-guidance/general-recommendations) and decide how many results a reader needs. If a page displays 20 hits and discards thousands, reduce `size` first. For very large documents, consider splitting content into units users can search and read independently.

**For deep pagination**, use a point in time (PIT) with `search_after`. The official documentation no longer recommends scroll for deep pagination ([Paginate search results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)).

```console
POST logs-app-*/_pit?keep_alive=1m

GET _search
{
  "size": 1000,
  "pit": { "id": "<pit_id>", "keep_alive": "1m" },
  "sort": [ { "@timestamp": "asc" } ]
}

GET _search
{
  "size": 1000,
  "pit": { "id": "<latest_pit_id>", "keep_alive": "1m" },
  "sort": [ { "@timestamp": "asc" } ],
  "search_after": [ 1764000000000, 0 ]
}

DELETE _pit
{
  "id": "<latest_pit_id>"
}
```

The numbers in the second request are examples. With a PIT, Elasticsearch adds a `_shard_doc` tiebreaker. Use the most recent `pit_id` returned for the next request and when closing the PIT.

On a single 9.6.0 node I fetched three records with identical timestamps, one per page. The first hit had `[1764000000000, 0]` as its sort values. Sending just the timestamp returned HTTP 200 and an empty page. Both values together returned the second document in [both runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/contracts).

**For fields that often need substring search**, map them as the `wildcard` field type. wildcard, regexp, fuzzy and prefix queries on this type are not on the expensive query list.

**For long-running analysis**, send it as an async search so it does not hold a connection. Background search in Kibana also runs as async search and appears in Query activity as Async search.

## Decision guide

With a result window of 1, requesting one hit succeeded and requesting two returned HTTP 400. This checks enforcement only. It cannot size a production limit or estimate aggregation cost. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Check deep pagination and large aggregations separately before imposing a common limit.**

Match running tasks to the original requests. Change pagination and aggregation one at a time. Verify equivalent results and look for another bottleneck if latency persists.

</aside>

| Situation | Recommendation |
| --- | --- |
| Starting a new production cluster | `search.default_search_timeout` between 1 and 5 minutes, keep the default `search.max_buckets` |
| A log cluster with many users | Short default time ranges on Kibana dashboards, keep the default `histogram:maxBars` |
| The same user keeps running heavy queries | Find them with query logging and suggest an alternative. If it continues, `search.allow_expensive_queries: false` |
| A leading wildcard is really needed | Make only that field the `wildcard` type |
| The cluster is slow right now | Find and cancel with Query activity or the tasks API, then fix the query that caused it |
| Someone suggests raising breaker limits | Do not. Fix the query, or start with the heap causes in [03](../03-node-failure-triage/) |

## References

- [Limit expensive queries](https://www.elastic.co/docs/reference/query-languages/querydsl)
- [Search settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings)
- [Index settings](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [Kibana advanced settings](https://www.elastic.co/docs/reference/kibana/advanced-settings)
- [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity)
- [Find and cancel long-running queries](https://www.elastic.co/docs/reference/query-languages/query-task-management)
- [Paginate search results](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results)
