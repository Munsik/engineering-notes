---
title: "Elasticsearch bool queries and minimum_should_match defaults"
description: "Use filter for conditions that need no score. When a bool query has must or filter, should defaults to zero required matches. Set minimum_should_match when needed."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 02. Query DSL
  order: 2
---

You add a team filter to narrow a search and get more hits. Does the existing `should` clause still have to match, or does it only affect ranking?

:::note[Correction · December 19, 2026]
The current entry count is `cache_size`. We previously confused it with cumulative insertions, `cache_count`. We also separated the 300 ordinary ID lookups from the 101 profiled lookups and reported each round’s median.
:::

:::note[Scope]
- Elasticsearch 9.5.x. The official documentation was rechecked in November 2026.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1GB JVM heap, security off). The data is 1 million synthetic log documents (`lab-logs`, one primary, one segment after force merge) and 300,000 documents from the same generator. On a single node, cache statistics and result counts mean more than absolute times. Test code and results are in [`labs/search/query-dsl/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-dsl).
- Expensive query types (large terms aggregations, deep pagination, leading wildcards, scripts) and protection settings are covered in [Operations 06](../../operations/06-expensive-queries/).
- The Dev Tools requests in this article are collected in [`labs/search/console/02-query-dsl.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). I ran all of them on ECH 9.5.5.
:::

[Key takeaway](#key-takeaway)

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

- `term` queries are not cached. Check hits from other clauses separately.
- Only queries used several times are cached. Elasticsearch decides from usage history.
- Caching is per segment. Only segments with at least 10,000 documents and at least 3% of the shard's documents qualify. A merge can invalidate the cache.
- The default size is 10% of heap, up to 10,000 queries.

I put the same three conditions (one `term`, one `terms`, one `range`) in `must` and in `filter`, and sent each 40 times.

| Placement | `max_score` | New query cache entries | Hits |
| --- | --- | --- | --- |
| `must` | 4.08 | 1 | 42 |
| `filter` | 0.0 | 3 | 84 |
| A single `term` in `filter` | 0.0 | 0 | 0 |

Both rounds recorded three cache insertions and 84 hits for `filter`. A request can hit several entries, so dividing 84 by the 40 requests would give a misleading hit rate. Median `took` for `must` and `filter` was 7 ms and 1 ms in round one, then 1 ms each in round two. We did not vary concurrency.

Which clause tracked the change? In the [ECH 9.5.5 test](https://github.com/Munsik/engineering-notes/blob/main/labs/search/query-dsl/results/exp_i_ech-9.5.5.json), we ran 40 searches per `must` combination over 200,001 documents in one segment.

| Conditions in `must` | New query cache entries |
| --- | --- |
| `term`, `range`, `term` + `range` | 0 |
| `terms`, `term` + `terms`, `terms` + `range`, all three | 1 |

Only combinations containing `terms` increased the insertion count. These counters do not identify the cached entry. When changing the field or list length, vary one condition at a time and compare insertions and hits separately.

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

In the second query, `should` could affect scores but left every payment document in the result set. To make it an OR condition, set `minimum_should_match: 1`, or put a `bool` holding only `should` inside `filter`, as in the last row. The second approach keeps the OR condition in filter context too, so nothing is scored.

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

With all four clauses it looks like this. Only the search terms go in `must`, the condition that raises the ranking goes in `should`, and the rest goes in `filter` and `must_not`.

```console
GET lab-logs/_search
{
  "size": 3,
  "_source": ["message"],
  "query": {
    "bool": {
      "must": [
        { "match": { "message": { "query": "connection pool", "operator": "and", "_name": "q_message" } } }
      ],
      "should": [
        { "term": { "log.level": { "value": "ERROR", "_name": "boost_error" } } }
      ],
      "filter": [
        { "terms": { "service.name": ["payment", "checkout"], "_name": "f_service" } }
      ],
      "must_not": [
        { "term": { "labels.env": { "value": "stage", "_name": "x_stage" } } }
      ]
    }
  }
}
```

Each hit carries the names of the clauses it matched, such as `"matched_queries": ["q_message", "boost_error", "f_service"]`. Documents that are not ERROR lack `boost_error` and only score lower.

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

Looking at `term` on the index loaded without a mapping shows the difference right away.

```console
GET lab-map-dynamic/_count
{ "query": { "term": { "host.name": "host-00007" } } }

GET lab-map-dynamic/_count
{ "query": { "term": { "host.name.keyword": "host-00007" } } }

# Which types were assigned
GET lab-map-dynamic/_mapping/field/host.*
```

The first request returns 0 hits and the second returns the matching count. The third response also shows that `host.ip` was mapped as `text` with a `keyword` subfield instead of `ip`.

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
| `match_phrase message`, 10 hits returned | 6ms | 357.5ms | 322.5ms |

![The Mappings tab of an index loaded without a mapping. `host.name` became Text plus a keyword multi-field, and `host.ip` became Text instead of ip.](../../../../assets/search/index-mapping-dynamic-host.jpg)

The table shows three things.

1. With default dynamic mapping, strings that pass neither date nor numeric detection get two fields. `text` and `.keyword` (`ignore_above` 256) ([Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)). The dynamic index used about 24% more storage than the explicit one. Several field types also changed, so the comparison cannot isolate the cost of multi-fields.
   - A `term` on `host.name` returns nothing. The standard analyzer stored it as `host` and `00007`. You have to use `host.name.keyword`.
   - IPs are not mapped as `ip`, so CIDR lookups do not work.
   - Values longer than 256 characters do not go into `.keyword`, so exact-match searches miss them.
2. Our [logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream) used `logsdb` and mapped `host.ip` as `ip`. Check the backing index mode and mapping before assuming the same from a stream name.
3. [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text) checks the source for phrase positions. Returning ten hits gave the large gap above. [Counting the same phrase](https://github.com/Munsik/engineering-notes/blob/main/labs/search/query-dsl/results/exp_f.json) with no hits returned took 0.5 ms, 1 ms and 1.5 ms in table order. The ten-hit medians cover 20 runs each and the exact counts cover 10 each. Retest with the result size and sort used by your application.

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

This is the template I start from when creating a new log index. Unknown strings become `keyword`, and only known fields get explicit types. It goes the same way as the logs data stream default mapping, for cases where you use a regular index.

```console
PUT _index_template/lab-app-logs
{
  "index_patterns": ["lab-app-logs-*"],
  "priority": 200,
  "template": {
    "settings": { "number_of_shards": 1 },
    "mappings": {
      "dynamic_templates": [
        { "strings_as_keyword": {
            "match_mapping_type": "string",
            "mapping": { "type": "keyword", "ignore_above": 1024 }
        } }
      ],
      "properties": {
        "@timestamp": { "type": "date" },
        "message":    { "type": "match_only_text" },
        "host":       { "properties": { "name": { "type": "keyword" }, "ip": { "type": "ip" } } },
        "order_id":   { "type": "keyword", "fields": { "num": { "type": "long" } } },
        "env":        { "type": "constant_keyword", "value": "prod" }
      }
    }
  }
}

POST lab-app-logs-2026.11/_doc?refresh=true
{ "@timestamp": "2026-11-29T01:00:00Z", "message": "order failed: payment timeout", "host": { "name": "host-00001", "ip": "10.0.0.1" }, "order_id": "1000123", "user": "user0001" }

# CIDR, a numeric range and a term on a string that was not in the mapping (user) all match
GET lab-app-logs-2026.11/_search
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "host.ip": "10.0.0.0/24" } },
        { "range": { "order_id.num": { "gte": 1000000 } } },
        { "term": { "user": "user0001" } }
      ]
    }
  }
}
```

We indexed one million numeric IDs as both `long` and `keyword`. In [experiment E](https://github.com/Munsik/engineering-notes/blob/main/labs/search/query-dsl/results/exp_e.json), the median `took` across 300 filtered lookups per field was 0 ms in both rounds. Millisecond resolution could not distinguish them. We separately profiled a `term` query for the first 101 IDs. The median query node times were 43.8 µs and 42.2 µs for `long`, then 51.7 µs and 43.2 µs for `keyword`. Estimated disk use was 10.2 MB and 16.5 MB respectively.

A separate ECH 9.5.5 test used two million unique IDs in one segment. The table gives median profiled query time over 20 requests per list length.

| IDs in `terms` | `long` | `keyword` |
| --- | --- | --- |
| 1 (`term`) | 0.05ms | 0.04ms |
| 10 | 0.15ms | 0.16ms |
| 100 | 1.0ms | 0.18ms |
| 1,000 | 8.0ms, 8.6ms (2 runs) | 0.83ms, 0.83ms (2 runs) |

`terms` on `long` runs as a `PointInSetQuery` in Lucene, which walks down the BKD tree for each value, so the cost grows with the number of values. `keyword` looks the values up in the terms dictionary. Screens that filter by a list of order numbers or user IDs, putting dozens of IDs or more into one request, are where the official recommendation pays off. Map IDs that never need range queries as `keyword`. When each value matches thousands of documents, as with 100 account IDs, the two types were close (about 100,000 matches, `long` 10.9ms, `keyword` 12.0ms).

## Work to do at index time

These are the items in the official tuning guide that help Query DSL ([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)).

- Search fewer fields. `multi_match` and `query_string` slow down as fields increase. Gather several fields into one with `copy_to` and search that field.

  ```console
  PUT lab-copyto
  {
    "mappings": {
      "properties": {
        "title":       { "type": "text", "copy_to": "all_text" },
        "description": { "type": "text", "copy_to": "all_text" },
        "brand":       { "type": "keyword", "copy_to": "all_text" },
        "all_text":    { "type": "text" }
      }
    }
  }

  GET lab-copyto/_search
  { "query": { "match": { "all_text": { "query": "nuri earphones", "operator": "and" } } } }
  ```

  `all_text` is not stored in `_source`; it exists only in the index. If you need per-field weights, keep using `^` in `multi_match`.
- Turn common ranges into values. Instead of running a price range aggregation every time, index a `keyword` field such as `price_range` and use a `terms` aggregation.
- Avoid joins. `nested` can make queries several times slower, and parent-child hundreds of times slower. If denormalization solves it, prefer that.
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

```console
# Clear the cache before measuring
POST lab-logs/_cache/clear

# A repeated aggregation: size 0, absolute times
GET lab-logs/_search?request_cache=true
{
  "size": 0,
  "query": {
    "bool": {
      "filter": [
        { "range": { "@timestamp": { "gte": "2026-11-29T00:00:00Z", "lt": "2026-11-29T06:00:00Z" } } },
        { "terms": { "log.level": ["ERROR", "WARN"] } }
      ]
    }
  },
  "aggs": { "by_service": { "terms": { "field": "service.name", "size": 10 } } }
}

# After sending the same request a few times, check the hit counts
GET lab-logs/_stats/query_cache,request_cache?filter_path=_all.primaries.query_cache,_all.primaries.request_cache
```

Compare `request_cache.hit_count` before and after the test with no competing requests. In [QueryCacheStats](https://github.com/elastic/elasticsearch/blob/v9.6.0/server/src/main/java/org/elasticsearch/index/cache/query/QueryCacheStats.java#L94-L112), `query_cache.cache_count` counts document ID sets added over time and `cache_size` counts those still held. After three insertions and one eviction from an initially empty cache, the values are 3 and 2 respectively.

### Don't count every hit

`track_total_hits` defaults to 10,000. It counts exactly up to 10,000 hits and returns `"relation": "gte"` beyond that ([The search API](https://www.elastic.co/docs/solutions/search/the-search-api)).

[Experiment C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/query-dsl/results/exp_c.json) matched 900,108 documents sorted by descending `@timestamp`. Each round used 30 requests per setting. The two medians were 14 ms and 14.5 ms with the default, 13 ms and 15.5 ms with `true`, and 8 ms both times with `false`. The default and `true` traded places. Use the default for a lower bound, `true` for an exact count and `false` if you do not display a count.

```console
GET lab-logs/_search
{
  "size": 20,
  "track_total_hits": false,
  "_source": false,
  "fields": ["@timestamp", "host.name", "message"],
  "sort": [{ "@timestamp": "desc" }],
  "query": { "bool": { "filter": [{ "term": { "log.level": "ERROR" } }] } }
}
```

The response has no `hits.total` at all. Check first that the screen does not use it.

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

```console
GET lab-logs/_validate/query?explain
{ "query": { "bool": { "must": [{ "match": { "message": "pool exhausted" } }], "filter": [{ "term": { "service.name": "payment" } }] } } }

GET lab-logs/_search
{
  "size": 0,
  "profile": true,
  "query": { "bool": { "must": [{ "term": { "service.name": "payment" } }], "filter": [{ "range": { "http.response.status_code": { "gte": 500 } } }] } }
}
```

The `explanation` for the first request was `+(ConstantScore(message:pool) ConstantScore(message:exhausted)) #service.name:payment` (ECH 9.5.5). `+` marks a required clause that adds to the score, and `#` a filter with no score. Because the field is `match_only_text`, each word got a `ConstantScore`. For the second request, look at `profile.shards[].searches[].query` in the response for the time spent on each clause.

## Decision guide

A `should` clause for team A returned ID `a`. Adding an `exists` filter that both documents passed returned `a` and `b`. Setting `minimum_should_match: 1` restored the original match. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If hits contain none of the optional terms, check `filter` and `minimum_should_match` in the same `bool`.**

Adding a filter in this test lowered the default number of required `should` matches to zero and admitted team B. If the team A clause is required, set `minimum_should_match: 1` and verify that B disappears. Leave it optional if it only boosts rank.

</aside>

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
