---
title: "Finding and limiting expensive Elasticsearch queries"
description: "Inspect long-running search tasks. Choose limits and alternatives according to the cause, such as large aggregations, deep pagination or leading wildcards."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 06. Heavy queries
  order: 6
tags: [performance, incidents]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-28'
---

You need logs from every service whose name ends in `-1`. Replacing `*-1` with the exact name `service-1` drops `api-1` from the results. Before you tune the query, decide what must be preserved. Do you need one exact name, every suffix match or a complete list of services?

:::note[Correction · December 19, 2026]
The old example passed only a timestamp to the next page. This can skip documents with the same timestamp. Omit `search_after` on the first request and copy the last hit’s entire `sort` array thereafter.
:::

:::note[Scope]
We [ran two trials](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard) on self-managed Elasticsearch 9.6.0 Basic on December 20, 2026. The [subscription matrix](https://www.elastic.co/subscriptions) includes Query DSL and the wildcard field type in Basic. You cannot configure `search.allow_expensive_queries` on [Serverless](https://www.elastic.co/docs/reference/query-languages/querydsl).

Kibana Query activity is in preview. The API references mark [task listing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) and [cancellation](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel) as experimental. We tested search behavior on isolated nodes with security disabled. The Kibana UI and role-specific cancellation permissions were outside the test.
:::

[Key takeaway](#key-takeaway)

## Risky query types

| Clue in the request | Cost and alternatives |
| --- | --- |
| Large `size` in a [terms aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) on a high-cardinality field | Check whether the user only needs the top values. For every key, page through a [composite aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation). |
| [Deep pagination](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) | Each shard may hold hits for earlier pages in memory. Consider a PIT and `search_after` for sequential access. |
| [Leading wildcards](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-wildcard-query) or [complex regular expressions](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-regexp-query) | The query may examine many terms or spend time processing the expression. Narrow the scope and test the actual mapping. |
| [Script or runtime field queries](https://www.elastic.co/docs/reference/query-languages/querydsl) | If the query repeatedly computes a value for each document, compare computing it at index time. |
| [Fielddata on text fields](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/text) | This can increase heap usage. Consider a keyword subfield to aggregate by the original value. |

## Protection settings

The [example requests](https://github.com/Munsik/engineering-notes/blob/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/expensive-queries.console) use the test index `guard` and its field names. Substitute your own. Start by checking cluster settings and active search tasks.

```console
GET _cluster/settings?include_defaults=true&filter_path=*.search.max_buckets,*.search.allow_expensive_queries,*.search.default_search_timeout
GET _tasks?detailed=true&human=true&group_by=parents&actions=indices:data/read/search*,indices:data/read/msearch*
```

| Setting | Default on the 9.6.0 test node | Scope |
| --- | --- | --- |
| [`search.allow_expensive_queries`](https://www.elastic.co/docs/reference/query-languages/querydsl) | `true` | Setting this to `false` restricts specific query types across the cluster. |
| [`search.max_buckets`](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/search-settings) | 65,536 | Maximum aggregation buckets in one response. |
| [`index.max_result_window`](https://www.elastic.co/docs/reference/elasticsearch/index-settings/index-modules) | 10,000 | Per-index limit on `from + size`. |
| [`search.default_search_timeout`](https://www.elastic.co/docs/solutions/search/the-search-api) | `-1` | Fallback when the request omits the timeout. This value leaves the default timeout disabled. |

[A request timeout](https://www.elastic.co/docs/solutions/search/the-search-api) applies to the query phase on each shard. It cannot guarantee when the response reaches the screen. If omissions are unacceptable, consider [`allow_partial_search_results=false`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) and check `timed_out` and `_shards.failed` in the response.

The [request circuit breaker](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) limits the memory needed for operations such as aggregations. A request can stay within the bucket limit and still exceed its memory budget. For a `circuit_breaking_exception`, start with [memory diagnostics](../03-node-failure-triage/).

### Why the same query behaves differently across fields

In the [new trials](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard), we started a fresh node for each run and indexed `service-1`, `api-1` and `service-2` on a single primary shard. We stored each name three ways. Numbers below are hit counts. HTTP 400 means the request was rejected.

| Query and field | Allowed | Restricted | Restored |
| --- | --- | --- | --- |
| `term: service-1` on indexed keyword | 1 | 1 | 1 |
| `term: service-1` on keyword with doc values only | 1 | HTTP 400 | 1 |
| `wildcard: *-1` on indexed keyword | 2 | HTTP 400 | 2 |
| `wildcard: *-1` on a wildcard field | 2 | 2 | 2 |

We set `search.allow_expensive_queries` to `true`, then `false`, then `null` to clear the override. Hit counts and status codes were identical across both runs for all 12 cases. There is insufficient information to tell which query was faster. Heap usage was not measured, so whether it rose, fell or stayed the same under the restriction is unknown.

The wildcard field still matched both documents under the restriction. Switching to the exact name kept only one. [Choose the field type](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) based on cardinality, value length and common patterns. Another exception is a [prefix query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-prefix-query) on a text field when the prefix length is supported by `index_prefixes`.

In the [earlier local trial](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/local-restart.json), each of eight keyword values appeared in 100 documents. In both runs, `term` returned 100 throughout and `wildcard` returned 100, HTTP 400 and then 100. The successful queries matched the same number of documents in that [dataset](https://github.com/Munsik/engineering-notes/tree/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96). In the new trial a second service shares the suffix, so the counts differ.

## Limits on the Kibana side

Check `search:timeout` in milliseconds in the current space’s [Kibana advanced settings](https://www.elastic.co/docs/reference/kibana/advanced-settings). Zero disables only that Kibana timeout. For a crowded histogram, check `histogram:maxBars` and the time range. The bar count can differ from the total number of buckets in a response.

## Finding and canceling running queries

### Kibana Query activity

[Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) has been in preview since Stack 9.4. Where available, the page shows requests running for more than 100 milliseconds by default. Viewing requires Elasticsearch `monitor` and Kibana Query activity read access. Cancellation requires `manage` and Query activity all access. Our Basic trials used only Elasticsearch APIs.

### Task management API

1. [Listing tasks](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-list) requires the `monitor` cluster privilege. The example above filters for search and multi-search. [Other query types](https://www.elastic.co/docs/reference/query-languages/query-task-management) have different action filters.
2. Check the running time and `description`. If the client supplied [`X-Opaque-Id`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/api-conventions), correlate it with request logs. The identifier alone cannot establish who sent the request.
3. Confirm that interrupting the request is acceptable and find its parent task with `cancellable: true`. Target only that task with the [cancel API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-tasks-cancel) using `POST _tasks/<node_id>:<task_id>/_cancel`. The [cluster privilege list](https://www.elastic.co/docs/reference/elasticsearch/security-privileges) and task guide describe `cancel_task`, while the API reference lists `manage`. Test a dedicated role on your version before expanding production privileges.
4. [`cancelled: true`](https://www.elastic.co/docs/reference/query-languages/query-task-management) means the cancellation request was received. Check again to confirm the task has stopped. [Use logs](../05-slow-cluster/) for completed requests.

## Lighter ways to get the same result

**Complete key lists**. The [earlier Hosted responses](https://github.com/Munsik/engineering-notes/blob/8261b4abce6278db30227b168e53723195e7247f/labs/repeat-96/ech-aggregation.json) covered eight services with 25,000 documents each. In both runs [terms](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) with `size: 3` returned only three services. The document count error bound was zero, yet omitted buckets accounted for 125,000 documents (`sum_other_doc_count`). Coverage was 3/8, or 37.5%.

[Composite aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-composite-aggregation) returned 3, 3, 2 and 0 keys, covering all eight in both runs. The old requests used predetermined keys. In the new trials we copied each response’s `after_key` directly into the next request’s `after`. With a two-bucket limit, asking for three terms buckets at once returned HTTP 400 in both runs. Composite returned 2, 1 and 0 keys, covering all three. This does not establish completeness while data changes.

**Documents with equal timestamps**. A [point in time (PIT)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results) preserves a view of the index and adds `_shard_doc` to the sort. Copy the latest PIT ID and the last hit’s full sort array. The numbers below are examples.

```console
POST guard/_pit?keep_alive=1m
GET _search
{
  "size": 1, "pit": { "id": "<pit_id>", "keep_alive": "1m" },
  "sort": [ { "stamp": "asc" } ]
}

GET _search
{
  "size": 1, "pit": { "id": "<latest_pit_id>", "keep_alive": "1m" },
  "sort": [ { "stamp": "asc" } ],
  "search_after": [ 1764000000000, 0 ]
}

DELETE _pit
{ "id": "<latest_pit_id>" }
```

In [both runs](https://github.com/Munsik/engineering-notes/tree/1d2b9244e6ca22235fe61aa27c79d137972f3bf8/labs/operations/query-guard) we read three documents with identical timestamps, one hit at a time. Passing just the first hit’s timestamp returned HTTP 200 and an empty page. Passing the complete sort array let us read all three IDs. Compare IDs across pages even when the first response succeeds.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Identify the bottleneck in each request before blocking deep pagination and large aggregations across the board.**

Match running tasks to the original requests. Change how you paginate and aggregate one at a time. Check that the results are equivalent and measure whether latency falls. If latency stays the same, look for another bottleneck.

</aside>
