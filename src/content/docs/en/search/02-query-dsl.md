---
title: "Query DSL: cutting search cost with bool clauses and mappings"
description: When to use query context and filter context and the bool clauses must, should, filter and must_not, the minimum_should_match default trap, when the query cache and the request cache actually apply, how default dynamic mapping, explicit mapping and the logs data stream mapping change search results and cost, and how to cut cost at index time and at request time, based on the official documentation and measurements on Elasticsearch 9.5.7.
translatedFrom: 0ed8d314f874d05255aed37ee5125c9505de6725
sidebar:
  label: 02. Query DSL
  order: 2
---

In Query DSL, where you put a condition changes its cost even when the result is the same.
It is common to put conditions that need no score in `must`, or to mix `filter` and `should` without noticing that `should` is ignored.
The bigger difference comes from the mapping, not the query. In an index loaded without a mapping, a `term` query returns nothing, and the same data takes 24% more disk (measured).

:::note[Scope]
- Elasticsearch 9.5.x. The official documentation was rechecked in November 2026.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1GB JVM heap, security off). The data is 1 million synthetic log documents (`lab-logs`, one primary, one segment after force merge) and 300,000 documents from the same generator. On a single node, cache statistics and result counts mean more than absolute times. Test code and results are in [`labs/search/query-dsl/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-dsl).
- Expensive query types (large terms aggregations, deep pagination, leading wildcards, scripts) and protection settings are covered in [Operations 06](../../operations/06-expensive-queries/).
:::

## Query context and filter context

The same condition runs in one of two ways depending on where it sits ([Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)).

| | query context | filter context |
| --- | --- | --- |
| Asks | How well does it match? (computes `_score`) | Does it match or not? |
| Where | `query`, `bool.must`, `bool.should` | `bool.filter`, `bool.must_not`, `constant_score.filter`, `filter` aggregation |
| Cache | No | Query cache candidate |
| Use for | Conditions that should affect ranking, such as search terms | Yes-or-no conditions such as time range, status, category, permissions |

The official documentation recommends putting only conditions that should affect the score in query context, and everything else in filter context.

### When the query cache actually applies

Being in filter context does not mean a query gets cached ([Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)).

- `term` queries are not cached. They are already fast enough.
- Only queries used several times are cached. Elasticsearch decides from usage history.
- Caching is per segment. Only segments with at least 10,000 documents and at least 3% of the shard's documents qualify. A merge can invalidate the cache.
- The default size is 10% of heap, up to 10,000 queries.

I put the same three conditions (one `term`, one `terms`, one `range`) in `must` and in `filter`, and sent each 40 times.

| Placement | `max_score` | New query cache entries | Hits |
| --- | --- | --- | --- |
| `must` | 4.08 | 1 | 42 |
| `filter` | 0.0 | 3 | 84 |
| A single `term` in `filter` | 0.0 | 0 | 0 |

The `filter` version cached `terms`, `range` and the conjunction of the two. The single `term` was never cached, as documented. One entry also went into the cache in the `must` version. The documentation says queries outside filter context are not cached, so I could not tell which clause it was (unverified). On 1 million documents in one segment, both versions ran within a few milliseconds, so the time difference was not meaningful. The difference from scoring and caching grows with document count and concurrent requests.

![Search Profiler. Conditions in `must` show up in the Lucene query with `+`, conditions in `filter` with `#`. A `#` clause is not scored.](../../../../assets/search/search-profiler-must-filter.jpg)

## The four bool clauses

| Clause | Meaning | Score | Use for |
| --- | --- | --- | --- |
| `must` | All must match (AND) | Adds | Search terms |
| `filter` | All must match (AND) | 0 | Time range, status, permissions, category |
| `should` | Better if one or more match (OR) | Adds | Conditions that raise ranking, or OR conditions together with `minimum_should_match` |
| `must_not` | Excludes matches (NOT) | 0 | Exclusions |

([Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query))

### should and minimum_should_match

What `should` does depends on what else is in the same `bool`.

- With `should` alone, `minimum_should_match` defaults to 1. It behaves like an OR condition.
- With `must` or `filter` present, the default is 0. `should` only raises the score and does not narrow the results.

These are the counts for queries meant to return "payment service, and either ERROR or 503".

| Query | Count |
| --- | --- |
| `filter: [service=payment]` | 125,063 |
| `filter: [service=payment]`, `should: [level=ERROR, status=503]` | 125,063 |
| Same as above with `"minimum_should_match": 1` | 8,652 |
| `filter: [service=payment, {bool: {should: [level=ERROR, status=503]}}]` | 8,652 |

In the second query, `should` did nothing and every payment document came back. To make it an OR condition, set `minimum_should_match: 1`, or put a `bool` holding only `should` inside `filter`, as in the last row. The second approach keeps the OR condition in filter context too, so nothing is scored.

```console
GET lab-logs/_search
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "service.name": "payment" } },
        { "bool": { "should": [
          { "term": { "log.level": "ERROR" } },
          { "term": { "http.response.status_code": 503 } }
        ] } }
      ]
    }
  }
}
```

### Rules I follow

- Put only search-term conditions in `must`, and everything else in `filter`.
- Exclusions go in `must_not`. A `bool` with only `must_not` gives every document a score of 0.
- Keep `bool` nesting shallow. The official documentation also notes that deep nesting can slow queries down.
- To see which condition matched, add `_name`. The name appears in `matched_queries` in the response.

## Common queries

| Query | Field types | Use for | Watch out |
| --- | --- | --- | --- |
| `term`, `terms` | `keyword`, numbers, `date`, `ip` | Exact values | On a `text` field the analyzer is skipped, so it usually returns nothing |
| `range` | Numbers, `date`, `ip` | Ranges | `now` in a date range makes caching hard (below) |
| `exists` | Any type | Whether a value exists | |
| `match` | `text` | Word search. `operator`, `minimum_should_match`, `fuzziness` | On `keyword` it behaves like `term` |
| `match_phrase` | `text` | Phrases in order | Slow on `match_only_text` because it reads `_source` |
| `multi_match` | Several `text` fields | Search across fields | Slower with more fields. Reduce them with `copy_to` |
| `query_string` | Several fields | Lucene syntax | User input causes syntax errors. Use `simple_query_string` for user input |
| `prefix`, `wildcard`, `regexp`, `fuzzy` | `keyword`, `text` | Partial strings | Expensive queries. If used often, consider the `wildcard` type or `index_prefixes` |
| `kql` | Several fields | Takes a KQL string as is (GA in 9.1) | |

## Where the mapping changes search

I loaded the same 300,000 log documents three ways.

- Into a regular index with no mapping (default dynamic mapping)
- With an explicit mapping (`keyword`, `ip`, `long`, and `match_only_text` for `message`)
- Into the `logs-lab-default` data stream (the built-in `logs-*-*` template)

| Item | Default dynamic | Explicit mapping | Logs data stream default |
| --- | --- | --- | --- |
| Index mode | standard | standard | logsdb |
| `host.name` | `text` + `.keyword` | `keyword` | `keyword` |
| `host.ip` | `text` + `.keyword` | `ip` | `ip` |
| `message` | `text` + `.keyword` | `match_only_text` | `match_only_text` |
| Field count (field caps) | 55 | 38 | 45 |
| Store size (after force merge) | 128MB | 103MB | 60MB |
| `term host.name: host-00007` | 0 | 1,499 | 1,499 |
| `term host.ip: 10.0.0.0/24` | 0 | 300,000 | 300,000 |
| `match_phrase message`, 10 hits returned | 6ms | 358ms | 322ms |

![The Mappings tab of an index loaded without a mapping. `host.name` became Text plus a keyword multi-field, and `host.ip` became Text instead of ip.](../../../../assets/search/index-mapping-dynamic-host.jpg)

The table shows three things.

1. **Default dynamic mapping turns every string into two fields.** `text` and `.keyword` (`ignore_above` 256) ([Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)). The same value is indexed twice, so the index was 24% larger than with the explicit mapping.
   - A `term` on `host.name` returns nothing. The standard analyzer stored it as `host` and `00007`. You have to use `host.name.keyword`.
   - IPs are not mapped as `ip`, so CIDR lookups do not work.
   - Values longer than 256 characters do not go into `.keyword`, so exact-match searches miss them.
2. **The logs data stream differs from default dynamic mapping.** The built-in `ecs@mappings` maps `message` to `match_only_text` and unknown strings to `keyword` (`ignore_above` 1024). `logs@mappings` turns off `date_detection` (Elasticsearch source, `ecs@mappings.json` and `logs@mappings.json` under `x-pack/plugin/core/template-resources/src/main/resources/`, checked on the main branch). Since 9.0, new logs data streams use the logsdb index mode by default ([Logs data streams](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream)), so it was also the smallest.
3. **Phrase search on `match_only_text` is slow.** It stores no positions, so `match_phrase` reads `_source` to verify. Every score is 1.0 ([match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)). In the test it was more than 50 times slower than `text`. If logs are mostly searched by word, this is not a problem. If people often run phrase searches with `"..."`, consider switching just that field to `text`.

### Mapping choices for search

| Kind of value | Type | Why |
| --- | --- | --- |
| Status values, codes, host names, user IDs | `keyword` | `term`, aggregations, sorting |
| Numeric IDs such as order numbers | `keyword` (add a numeric multi-field if you need range search) | The official documentation says `keyword` is usually faster for `term` lookups |
| Human-readable text (titles, body) | `text` with a language analyzer | Word search, phrase search, scoring |
| Log messages | `match_only_text` (`text` if phrase search is common) | Storage |
| Values often searched by substring (URLs, command lines) | `wildcard` | Leading patterns are no longer expensive queries |
| Fields with one value per index | `constant_keyword` | Non-matching indices are skipped before the query runs. Same effect in ES\|QL |
| Values used only for aggregation and sorting, never searched | `index: false` (doc values kept) | Saves disk. ES\|QL also reads doc values |

For numeric IDs, I loaded the same 1 million values as `long` and as `keyword` and ran 300 `term` lookups. The median query phase in profile was 43µs for `long` and 43 to 52µs for `keyword`, so there was no difference at this size. On disk, `keyword` took 16.5MB and `long` 10.2MB. This test did not show at what scale or under what conditions the official recommendation (IDs as `keyword`) pays off (unverified).

## Work to do at index time

These are the items in the official tuning guide that help Query DSL ([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)).

- **Search fewer fields.** `multi_match` and `query_string` slow down as fields increase. Gather several fields into one with `copy_to` and search that field.
- **Turn common ranges into values.** Instead of running a price range aggregation every time, index a `keyword` field such as `price_range` and use a `terms` aggregation.
- **Avoid joins.** `nested` can make queries several times slower, and parent-child hundreds of times slower. If denormalization solves it, prefer that.
- **`index_phrases`, `index_prefixes`**: Use them on `text` fields with many phrase or prefix searches. `index_prefixes` helps only Query DSL; ES|QL and EQL do not use it. `index_phrases` also helps ES|QL `MATCH_PHRASE`.
- **Index sorting**: If certain conditions are often combined (AND), sorting the index on those fields speeds them up, at some cost to indexing speed. ES|QL also stops reading a segment early when its `SORT` matches the index sort.
- **Eager global ordinals**: Use on `keyword` fields with frequent `terms` aggregations. They use more heap and can slow refresh. They do not help ES|QL `STATS BY`.
- **Force merge indices that no longer receive writes**: Only indices that are done being written, such as time-based indices ([Data design 02](../../data/02-merge-and-force-merge/)).

## Savings at request time

### Round dates and know the two caches

Elasticsearch has two search caches.

| | Query cache | Shard request cache |
| --- | --- | --- |
| Holds | Matching document sets for filter context conditions (per segment) | The whole per-shard response (aggregations, `hits.total`) |
| Applies to | Cacheable queries in filter context | Only `size: 0` requests by default |
| Key | The query | A hash of the whole request JSON |
| Invalidated | When segments change, for example by merging | When a refresh changes the content |

([Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache))

A range with `now` changes every moment, which makes it hard to cache. Rounding to the minute (`now-1h/m`) lets requests within the same minute share the query cache. These are the results of sending the same request 20 times.

| Range | Query cache hits | Misses | Request cache hits (`size: 0`) |
| --- | --- | --- | --- |
| `now-1h` to `now` | 19 | 24 | 0 |
| `now-1h/m` to `now/m` | 36 | 7 | 0 |
| Absolute times (what Kibana sends) | | | 19 |

Rounding almost doubled query cache hits. The request cache, however, got no hits even with rounding. The official documentation also says most queries that use `now` are not cached in the request cache.
There was one exception. When the range covered all of the shard's data and Elasticsearch could drop the range condition (`now-4h/m` covering the whole data set), the request went into the request cache.
Applications that repeat the same aggregation, such as dashboards, have to compute absolute times and send those to use the request cache.

### Don't count every hit

`track_total_hits` defaults to 10,000. It counts exactly up to 10,000 hits and returns `"relation": "gte"` beyond that ([The search API](https://www.elastic.co/docs/solutions/search/the-search-api)).

Sorting by `@timestamp` descending with a condition that matches 90% of documents, the default took 14ms, `true` 14ms and `false` 8ms. Under this condition the difference between the default and `true` was within measurement noise, and `false`, which counts nothing, was fastest. If "10,000 or more" is enough on screen, keep the default. For APIs that need no count, use `false`.

### Other request-side settings

- Return only the fields you need (`_source` includes, `fields`).
- For deep pagination, use PIT and `search_after` instead of `from` ([Operations 06](../../operations/06-expensive-queries/#lighter-ways-to-get-the-same-result)).
- For consecutive requests from the same user, pass a session value in `preference` so they go to the same shard copy and share node-level caches.
- There is no default search timeout. Set `search.default_search_timeout`.

## How to check

- The [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile) shows time per query and aggregation phase. Profiling itself is costly, so use it for relative comparisons rather than absolute times.
- Search Profiler in Kibana Dev Tools shows the same result as a chart.
- Check `hit_count`, `miss_count` and `cache_count` in `GET <index>/_stats/query_cache,request_cache` to see whether the caches are actually used.
- `_validate/query?explain` shows how the query is rewritten in Lucene. This is also where you see analyzers and synonyms applied.

## Decision guide

| Situation | Recommendation |
| --- | --- |
| Time range, status, permission conditions | `filter` |
| Search terms | `match` in `must` |
| `filter` plus an OR condition | Put a `bool` with only `should` inside `filter`, or set `minimum_should_match: 1` |
| A `term` on a `text` field | For exact values use `keyword` (`.keyword`); for word search use `match` |
| Loading without a mapping | Map explicitly by kind of string. For logs, use the default `logs-*-*` data stream template |
| Frequent phrase search on logs | Switch only that field to `text`; keep the rest as `match_only_text` |
| Relative time (`now`) conditions | Round to the minute. For repeated aggregations, send absolute times to use the request cache |
| No need for an exact total | Keep the `track_total_hits` default; use `false` if no count is needed at all |
| Search across many fields | Reduce the field count with `copy_to` |
| Finding why a query is slow | Profile API, Search Profiler, cache statistics |

## References

- [Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)
- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)
- [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
- [Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
