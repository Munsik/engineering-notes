---
title: "Elasticsearch bool queries and minimum_should_match defaults"
description: "Use filter for conditions that need no score. When a bool query has must or filter, should defaults to zero required matches. Set minimum_should_match when needed."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 02. Query DSL
  order: 2
tags: [search, performance]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

You search for ERROR or 503, add a filter for the payment service and suddenly see an INFO log with status 200. Should the view show only suspected failures, or keep all payment logs and boost likely failures? Here a log qualifies as a suspected failure if its level is ERROR or its HTTP status is 503.

:::note[Correction · December 19, 2026]
The current entry count is `cache_size`. We previously confused it with cumulative insertions, `cache_count`. We also separated the 300 ordinary ID lookups from the 101 profiled lookups and reported each round’s median.
:::

:::note[Scope]
- The subscription tables we checked on December 25, 2026, list Query DSL starting with Basic for [self-managed deployments](https://www.elastic.co/subscriptions) and Standard for [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud). We did not test Serverless. The 9.6.0 ID comparisons below identify which runs used Basic or Trial.
- The [earlier A–G lab](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl) README describes one local 9.5.7 Basic node with 1 vCPU, a 1 GB heap and security off. A–D and G used one million synthetic logs (`lab-logs`, one primary, one segment after force merge). E used one million numeric IDs. F used 300,000 logs from the same generator. We kept summaries of consecutive runs on that node. The version response and individual timings are unavailable.
- I and J are summaries from Elastic Cloud Hosted (ECH) 9.5.5. We did not retain the ECH scripts. The repository’s `exp_i` is a local comparison.
- On December 27, 2026, we ran a separate test twice on 9.5.7 and twice on 9.6.0. Each run used a fresh local Basic node with 1 CPU and a 1 GiB heap. Compare the new synthetic inputs in the [English plan](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/PLAN.md) or [Korean plan](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/PLAN.ko.md) with the [recorded requests and responses](https://github.com/Munsik/engineering-notes/tree/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/query-dsl/confirm154/captures). Unless noted, the follow-up results below held in both runs on each version.
- Expensive query types (large terms aggregations, deep pagination, leading wildcards, scripts) and protection settings are covered in [Operations 06](../../operations/06-expensive-queries/).
- Run the [Dev Tools examples](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/console/02-query-dsl.console) in a dedicated lab. The first search adds a time filter, so its count can differ from the all-time counts below.
:::

[Key takeaway](#key-takeaway)

## Query context and filter context

The same condition runs in one of two ways depending on where it sits ([Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)).

| | query context | filter context |
| --- | --- | --- |
| Asks | How well does it match? (computes `_score`) | Does it match or not? |
| Where | `query`, `bool.must`, `bool.should` | `bool.filter`, `bool.must_not`, `constant_score.filter`, `filter` aggregation |
| Node query cache | Scored results are ineligible | Eligible filters may be cached |
| Use for | Conditions that should affect ranking, such as search terms | Yes-or-no conditions such as time range, status and category |

Both views require the payment service. The first view includes only logs that match the failure criteria. The second gives those logs a score boost. Write down each condition’s role before choosing a clause.

### When the query cache actually applies

Being in filter context does not mean a query gets cached ([Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)).

- `term` queries are not cached. Check hits from other clauses separately.
- Elasticsearch uses query history to decide which results to cache.
- Caching is per segment. Only segments with at least 10,000 documents and at least 3% of the shard's documents qualify. A merge can invalidate the cache.
- The self-managed node settings reference sets the defaults at up to 10% of the heap and 10,000 queries.

[Experiment A](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_a.json) moved three conditions together. They selected the payment service (`term`), ERROR or WARN (`terms`), and status codes of at least 500 (`range`). Both placements matched 677 documents in each round. The last row tests the service alone. Both rounds reported `value: 10000` with `relation: gte`. This gives a lower bound of 10,000 matches. The exact count is unknown from these responses.

Here `max_score` is the highest relevance score among matching documents. With filters alone, every match scores zero. Check the count and IDs to see what matched. The last two columns show increases in the cumulative counters for insertions and cache hits.

| Placement | `max_score` | New query cache entries | Hits |
| --- | --- | --- | --- |
| `must` | 4.08 | 1 | 42 |
| `filter` | 0.0 | 3 | 84 |
| A single `term` in `filter` | 0.0 | 0 | 0 |

Cache counters for each row include three warmup requests and 40 measured requests. In each round, the three filters recorded 84 hits and 48 misses. A request can trigger several lookups. The cache hit rate was 84/132 (63.6%) per lookup. These counters cannot tell us how many requests ran faster.

A high hit rate means frequent reuse of cached results. If the rate is low, check how often the same conditions recur and whether the segments qualify. With zero lookups, the rate is undefined.

[`took`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) measures the time from when the coordinating node receives a request until it’s ready to send the response. A lower median under the same conditions means a faster typical request, but a few slow requests can go unnoticed. Inspect individual timings to investigate those delays.

Excluding warmup, median `took` over 40 requests was 7 ms for `must` and 1 ms for `filter` in round one, then 1 ms each in round two. We did not vary concurrency.

Which clause tracked the change? In the [ECH 9.5.5 test](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_i_ech-9.5.5.json), we ran a single round of 40 searches per `must` combination over 200,001 documents in one segment.

| Conditions in `must` | New query cache entries |
| --- | --- |
| `term`, `range`, `term` + `range` | 0 |
| `terms`, `term` + `terms`, `terms` + `range`, all three | 1 |

In the earlier ECH summary, only combinations containing `terms` increased the insertion count. The counters do not identify the cached entry.

The follow-up used 16,384 synthetic documents in one segment with the request cache off. We cleared the caches before each block of 40 searches and sent no separate warmup requests. Exactly four of the seven `must` combinations added one entry each. All four contained `terms`.

With all three conditions, `must` and `filter` each matched 2,048 documents. The filter recorded 74 hits and 50 misses, a hit rate of 59.7% over 124 cache lookups. We checked the ten hits returned by each request for membership. We did not compare the full ID lists or rank the queries by speed.

In Search Profiler, check whether a clause contributes to the score. Compare the matching IDs first. If ranking matters, compare scores for those same IDs before moving a clause from `must` to `filter`.

## The four bool clauses

| Clause | Meaning | Score | Use for |
| --- | --- | --- | --- |
| `must` | All must match (AND) | Adds | Search terms |
| `filter` | All must match (AND) | 0 | Time range, status, category |
| `should` | Meet the minimum number of matches | Adds when scored | Required alternatives or ranking |
| `must_not` | Excludes matches (NOT) | 0 | Exclusions |

([Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query))

### should and minimum_should_match

What `should` does depends on what else is in the same `bool`.

- If there is at least one `should` and neither `must` nor `filter`, `minimum_should_match` defaults to 1. Adding only `must_not` leaves that default unchanged.
- With a `must` or `filter`, the default is 0. A document can qualify without matching any `should` clause.

[Experiment D](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_d.json) ran each `_count` request once across the full dataset. Searching for ERROR or 503 across all services matched 69,434 documents.

| Query | Count |
| --- | --- |
| `filter: [service=payment]` | 125,063 |
| `filter: [service=payment]`, `should: [level=ERROR, status=503]` | 125,063 |
| Same as above with `"minimum_should_match": 1` | 8,652 |
| `filter: [service=payment, {bool: {should: [level=ERROR, status=503]}}]` | 8,652 |

The second row keeps every payment log. To require a failure and use it for scoring, set the minimum to 1 as in the third row. If failures only determine eligibility, nest a separate `bool` inside `filter` as below. The outer service filter leaves the inner default unchanged.

Experiment D did not retain the IDs for the last two rows. Did the same documents match and receive the same scores?

In the follow-up, we indexed seven separate records. Payment logs were a (ERROR 200), b (INFO 503), c (INFO 200), e (ERROR 503) and g (WARN 500). Cart logs were d (ERROR 503) and f (INFO 200). We kept the payment filter fixed across three searches.

| Failure criteria | Returned IDs | IDs scoring above zero |
| --- | --- | --- |
| `should` in the same `bool`, default minimum | a, b, c, e, g | a, b, e |
| `minimum_should_match: 1` in the same `bool` | a, b, e | a, b, e |
| A separate `bool` with only `should` inside the filter | a, b, e | None |

Both runs on each version agreed. Restoring the default brought c and g back. For a view that needs only suspected failures and no score boost, use the filter below.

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

### Two values in one clause

You need requests that passed at least two of three checks, x, y, and z. The `passed` field is a `keyword` array. Request a passed x, b passed x and y, c passed all three, and d has no such field. Keep the environment filter and `minimum_should_match: 2`. Will b still qualify if you combine x and y in [one `terms` clause](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-terms-query)?

In [two runs on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/14c5a442af25f8572ab140f865be5282ad7e9b09/labs/editorial-103/scope-and-clauses), three separate `term` clauses under `should` kept b and c. Grouping x and y and leaving z in its own clause kept only c. Request b matched two values but just one clause. Switching back to three clauses restored both b and c. Keep the clauses separate when each check should count on its own.

[Key takeaway](#key-takeaway)

### Rules I follow

- For required conditions, use `must` when the match contributes to ranking and `filter` when it only determines eligibility.
- `must_not` excludes matches. If it is the only clause, the remaining hits score zero.
- Keep `bool` nesting shallow. The official documentation also notes that deep nesting can slow queries down.
- To see which condition matched, add `_name`. The name appears in `matched_queries` in the response.

In this example, `must` requires a match on the search terms and `should` adds a score boost. Use `filter` to set the scope and `must_not` to exclude documents.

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

If `boost_error` is absent from a hit’s `matched_queries`, the hit gets no boost from that clause. Other clauses can still affect its rank.

## Common queries

| Query | Field types | Use for | Watch out |
| --- | --- | --- | --- |
| `term`, `terms` | `keyword`, numbers, `date`, `ip` | Exact values | On `text`, the input must match an indexed token without analysis |
| `range` | Numbers, `date`, `ip` | Ranges | `now` in a date range makes caching hard (below) |
| [`exists`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-exists-query) | Various types | Check for an indexed value | With default mapping, `null` and empty arrays do not match |
| `match` | `text` | Word search. `operator`, `minimum_should_match`, `fuzziness` | Use `term` for exact values on a default `keyword` mapping |
| `match_phrase` | `text` | Phrases in order | Slow on `match_only_text` because it reads `_source` |
| `multi_match` | Several `text` fields | Search across fields | Compare matches and timings before and after using `copy_to` |
| `query_string` | Several fields | Lucene syntax | Consider `simple_query_string` to tolerate invalid syntax |
| `prefix`, `wildcard`, `regexp`, `fuzzy` | `keyword`, `text` | Prefixes, patterns, edit distance | Check term expansion and execution cost |
| [`kql`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query) | Several fields | KQL expression | Generally available in Elastic Stack 9.1 and later. Pass a string in `query` |

## Where the mapping changes search

Experiment F indexed the same 300,000 log documents three ways.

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

On experiment F’s 300,000 documents, the first request returned zero matches and the second returned 1,499. Use the third response to inspect the type and subfields of `host.ip`.

| Item | Default dynamic | Explicit mapping | Logs data stream default |
| --- | --- | --- | --- |
| Index mode | standard | standard | logsdb |
| `host.name` | `text` + `.keyword` | `keyword` | `keyword` |
| `host.ip` | `text` + `.keyword` | `ip` | `ip` |
| `message` (field caps) | `text` | `text` | `text` |
| Field count (field caps) | 55 | 38 | 45 |
| Store size (after force merge) | 128MB | 103MB | 60MB |
| `term host.name: host-00007` | 0 | 1,499 | 1,499 |
| `term host.ip: 10.0.0.0/24` | 0 | 300,000 | 300,000 |
| `match_phrase message`, `size: 10` | 6ms | 357.5ms | 322.5ms |

If a host or subnet disappears from the results, inspect the mapping of the target index. For an exact host name, find the `keyword` field. For a CIDR query, confirm that `host.ip` is mapped as `ip`.

We divided primary store bytes (`store_bytes`) by 1,000,000 and rounded to the nearest MB. The field counts exclude names starting with an underscore. All three `_field_caps` responses report `text` for `message`. Check the actual mapping with `GET <index>/_mapping/field/message`.

1. With default dynamic mapping, strings that pass neither date nor numeric detection get two fields. `text` and `.keyword` (`ignore_above` 256) ([Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping), [keyword](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword)). In one 9.5.7 measurement, the dynamic index used 24.4% more storage than the explicit one. The difference was 25,171,202 bytes against a baseline of 103,213,820 bytes. Several field types also changed, so the comparison cannot isolate the cost of multi-fields.
   - A `term` on `host.name` returns nothing. The standard analyzer stored it as `host` and `00007`. You have to use `host.name.keyword`.
   - IPs are not mapped as `ip`, so CIDR lookups do not work.
   - Values longer than 256 characters do not go into `.keyword`, so exact-match searches miss them.
2. Our [logs data stream](https://www.elastic.co/docs/manage-data/data-store/data-streams/logs-data-stream) used `logsdb` and mapped `host.ip` as `ip`. Check the backing index mode and mapping before assuming the same from a stream name.
3. [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text) checks the source for phrase positions. Requesting up to ten hits gave the times above. [Counting the same phrase](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_f.json) with no hits returned took 0.5 ms, 1 ms and 1.5 ms in table order. After three warmup requests per condition, the medians cover 20 requests at `size: 10` and 10 for the exact count. We have one batch per condition, so we cannot compare variation across batches. Retest with the result size and sort used by your application.

   The requests differed in both result size and `track_total_hits`. The count test left request caching enabled after three warmup requests. Without cache counters, the timings cannot isolate the cost of checking the source.

In the follow-up, we indexed the same two documents in fresh indices, changing one field mapping at a time. Document x contained `host-00007`, `10.0.0.7` and `connection pool exhausted`. Document y used a different name and subnet and reversed the last two words. Dynamic mapping split `host-00007` into `host` and `00007`. Only a `term` on `host.name.keyword` found x. After we mapped the name as `keyword`, a `term` on `host.name` found x. A lookup for `10.0.0.0/24` found x only after we mapped `host.ip` as `ip`. Changing the message from `text` to `match_only_text` still returned only x with its words in the right order.

### Mapping choices for search

| Kind of value | Type | Why |
| --- | --- | --- |
| Status values, codes, host names, user IDs | `keyword` | `term`, aggregations, sorting |
| Numeric IDs such as order numbers | `keyword` (add a numeric multi-field if you need range search) | The official documentation says `keyword` is usually faster for `term` lookups |
| Human-readable text (titles, body) | `text` with a language analyzer | Word search, phrase search, scoring |
| Log messages | `match_only_text` (`text` if phrase search is common) | Storage |
| Frequent patterns over long, high-cardinality log values | Consider `wildcard` | Test both patterns and exact lookups |
| One value throughout an index | `constant_keyword` | A constant can simplify filters |
| A `keyword` used only for sorting and aggregation | `index: false` with doc values enabled | Weigh storage savings against future lookup costs |

This template for a regular log index maps known fields explicitly and uses `keyword` for other strings. In a fresh lab, index one document and check the CIDR, numeric range and user filters together.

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

# Expected: one hit, with CIDR, a numeric range and a term on a string that was not in the mapping (user) all matching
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

In the follow-up, the three filters together returned only the ID assigned at ingestion. Changing the CIDR, lower bound or user one at a time to miss the document returned zero hits each time. Restoring the original filters brought the same ID back.

In the earlier lab, we indexed one million numeric IDs as both `long` and `keyword`. In [experiment E](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_e.json), the median `took` across 300 filtered lookups per field was 0 ms in both rounds. Millisecond resolution could not distinguish them. We separately profiled a `term` query for the first 101 IDs. The median query node times were 43.8 µs and 42.2 µs for `long`, then 51.7 µs and 43.2 µs for `keyword`. Estimated disk use was 10.2 MB and 16.5 MB respectively.

[Experiment J on ECH 9.5.5](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_j_numeric_id_ech-9.5.5.json) used two million unique IDs in one segment. Each cell reports median profiled query time over 20 requests with `size: 0`, `track_total_hits: true` and the request cache disabled. Only the 1,000-ID case appears in both rounds.

| IDs in `terms` | `long` | `keyword` |
| --- | --- | --- |
| 1 (`term`) | 0.05ms | 0.04ms |
| 10 | 0.15ms | 0.16ms |
| 100 | 1.0ms | 0.18ms |
| 1,000 | 8.0ms, 8.6ms (2 runs) | 0.83ms, 0.83ms (2 runs) |

In round one, 100 account IDs matched 99,457 documents. The medians were 10.9 ms for `long` and 12.0 ms for `keyword`. The 100 unique IDs in the table were tested only in round two and matched 100 documents. The faster field changed, but both the round and the match count changed too. We cannot isolate the cause. When [mapping numeric identifiers](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/number), first decide whether you need range searches. Then reproduce both the list length and the number of documents per ID.

**Should `0007` and `7` be distinct?** In the follow-up, three documents stored the strings `0007`, `7` and `8` alongside the numbers 7, 7 and 8. The string `7` matched one document and the number 7 matched two. Keep the original string as `keyword` if leading zeros matter.

On a separate index, we tested the `index_terms` option for `long` documented in the [9.6.0 release notes](https://www.elastic.co/docs/release-notes/elasticsearch). We changed only that option to `true`. Both 9.5.7 runs rejected the mapping (HTTP 400). Both runs on 9.6.0 accepted it. Single-value, list and range searches on 9.6.0 returned the same IDs as the default mapping. This test cannot explain the timings in experiment J.

## Work to do at index time

Test these options from the tuning guide with your own queries ([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)).

- If `multi_match` or `query_string` runs slowly across multiple fields, try collecting the values in one field with `copy_to`. Repeat the search and compare the matching documents and timings. In the example below, index documents with `title` and `description` after the `PUT` and before searching.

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

  `all_text` is not stored in `_source`. It exists only in the index. If you need per-field weights, keep using `^` in `multi_match`.
- Turn common ranges into values. Instead of running a price range aggregation every time, index a `keyword` field such as `price_range` and use a `terms` aggregation.
- If conditions must match the same object, check for false matches across objects before removing `nested`.
- For frequent phrase or prefix searches on `text`, compare storage and search time with `index_phrases` or `index_prefixes`, respectively.
- For frequently combined filters, measure both search latency and indexing throughput with and without index sorting.
- For frequent `terms` aggregations on `keyword`, test `eager_global_ordinals` and monitor refresh time and heap use.
- **Force merge indices that no longer receive writes**: Only indices that are done being written, such as time-based indices ([Data design 02](../../data/02-merge-and-force-merge/)).

## Savings at request time

### Round dates and know the two caches

Elasticsearch has two search caches.

| | Query cache | Shard request cache |
| --- | --- | --- |
| Holds | Matching document sets for filter context conditions (per segment) | The whole per-shard response (aggregations, `hits.total`) |
| Applies to | Cacheable queries in filter context | Only `size: 0` requests by default |
| Key | The query | A hash of the whole request JSON |
| Invalidated | When a merge replaces segments | When a refresh picks up document changes or a mapping changes |

([Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache))

[Experiment B](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_b.json) ran each case 20 times per round. Each pair shows counter increases in rounds one and two. The request cache recorded no misses in any case either, so it was never consulted. Both searches aggregated by service. One also requested up to ten hits. The other requested no hits.

| Range (`gte`, `lte`) | Query cache hits (`size: 10`) | Misses (`size: 10`) | Request cache hits (`size: 0`) |
| --- | --- | --- | --- |
| `now-1h` to `now` | 19, 19 | 24, 24 | 0, 0 |
| `now-1h/m` to `now/m` | 34, 38 | 9, 5 | 0, 0 |


[Rounding dates](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) can change the result. Of the seven payment and cart logs in the follow-up, only b and c fell between 09:15:30 and 10:15:30 UTC inclusive on November 29, 2026. Adding `||/m` to both fixed dates widened the interval to 09:15:00.000 through 10:15:59.999 and brought in a, d and g. Restoring the original bounds returned only b and c. Keep the original bounds for an exact one-hour lookback.

[Experiment G](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_g.json) used `size: 0` and compared a relative range intended to cover the dataset (`now-4h/m` through `now/m`) with the absolute timestamps of the first and last documents. Both recorded 19 request cache hits in 20 requests in each round. We lack the request timestamps and aggregation results, so we cannot tell whether both ranges covered the same documents or which clauses Elasticsearch rewrote.

For repeated aggregations over a fixed interval, adjust the example dates to match your data and keep the request body identical. With security enabled, [clearing caches](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache) requires the `manage` index privilege and [reading statistics](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-stats) requires `monitor`. Clear caches only on the lab index. The `primaries` counters below omit searches served by replicas. To include them, change both occurrences of `primaries` to `total`.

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

The follow-up grouped 16,384 documents by service using the same `size: 0` request body four times per setting. The request cache recorded zero hits and zero misses when disabled, then three hits and one miss when enabled. Both services returned 8,192 documents each time. This request used no relative time filter.

### Don't count every hit

The [default threshold](https://www.elastic.co/docs/solutions/search/the-search-api) for `track_total_hits` is 10,000. For larger sets, check `relation` in the response. `gte` gives a lower bound and `eq` gives the exact count.

[Experiment C](https://github.com/Munsik/engineering-notes/blob/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/search/query-dsl/results/exp_c.json) matched 900,108 documents sorted by descending `@timestamp`. Each round used 30 requests per setting. The two medians were 14 ms and 14.5 ms with the default, 13 ms and 15.5 ms with `true`, and 8 ms both times with `false`. The default and `true` traded places. Use the default for a lower bound, `true` for an exact count and `false` if you do not display a count. The test filtered on `labels.env=prod`.

Of the 16,384 documents in the follow-up, 12,288 were production logs. The search returned 10,000 (`gte`) by default and 12,288 (`eq`) with `true`. With `false`, the total field was absent. The latest ten IDs stayed in the same order. The ERROR listing below is a separate example.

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
- Reuse a session’s `preference` value to favor the same shard copies while cluster state and shard allocation remain stable.
- Check `timed_out` and `_shards.failed`. Withhold conclusions about the full count after a timeout or shard failure.

## How to check

- The [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile) shows time per query and aggregation phase. It excludes network latency, queue time and the time the coordinating node spends merging shard responses. Profiling adds overhead, so measure user wait time separately at the client with profiling off.
- Search Profiler in Kibana Dev Tools shows the same result as a chart.
- Compare changes in `hit_count` and `miss_count` for both caches. For the query cache, distinguish `cache_count` from `cache_size`.
- [`_validate/query?explain`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) checks the query on one random shard per index by default without running the search. Add `all_shards=true` to check every shard. Even if you get `valid: true`, run the search to see which documents qualify.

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

Check the search terms and service condition in the first response’s `explanation`. A `+` marks a required clause and a `#` marks a filter that contributes no score. For the second request, look at `profile.shards[].searches[].query` in the response for the time spent on each clause.

## Which two documents matched?

We need production documents for team A. The three synthetic documents have IDs, teams and environments `a` (A, prod), `b` (A, dev) and `c` (B, prod). Only `a` should qualify.

A lone `should` for team A returns `a` and `b`. Adding a prod filter to the same `bool` keeps the count at two but replaces `b` with `c`. Setting `minimum_should_match: 1` leaves only `a`. Putting a separate `bool` containing just the team A `should` inside the filter also returns only `a`. Restoring the prod filter with the optional team clause brings back `a` and `c`.

Both self-managed Elasticsearch 9.6.0 Basic environments returned the same IDs for all five requests. We did not compare ranking or latency.

If at most one of five clauses can be missing, which value should you use? Under the [rounding rules](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-minimum-should-match), `75%` rounds 3.75 down to three required matches. With `-25%`, the number of allowed misses rounds down from 1.25 to one. In both [synthetic runs on 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/2ec3a6280cf06df1390dd62508e5f6706cc7ff9e/labs/editorial-103/query-and-rollout), we kept the production filter and got `three` and `four` with `75%`. Only `four` qualified with `-25%`.

[Queries and responses](https://github.com/Munsik/engineering-notes/tree/229c76ac9cc0e83ec75ea5fe7003db6050172921/labs/editorial-103/series-and-filters)

### Which attempt returned 503?

Each request has a payment attempt and a cart attempt in a `nested` array. Request a returned 503 for payment and 200 for the cart. Request b returned 200 for payment and 503 for the cart. Both attempts in c returned 200. Which requests pass if an outer `bool.filter` requires two separate [`nested` queries](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-nested-query), one for payment and one for 503?

[Both runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/307b7ae28c110a10a0292dbf62b3c0e5ff2a3859/labs/editorial-103/pairs-and-values) returned a and b. Each query can match a different attempt and still return the same parent request. To find payments that returned 503, require both conditions inside one `nested` query. Only a remained. Splitting the queries again brought b back.

Now exclude any request with a recorded 503, regardless of service. Add d with an empty array of attempts and e with one payment attempt but no status code. Where should `must_not` go?

[In two separate runs on self-managed 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/447e1fb856800d1734a1dd6a976f91a98b73efa0/labs/editorial-103/conflicts-and-exclusions), excluding 503 inside `nested` kept a, b, c and e. Both a and b have an attempt with status 200, and the attempt in e doesn’t match 503 either. Putting the entire `nested` query for 503 in the outer `bool.must_not` kept c, d and e. Mark d and e as unknown because d has no attempts and e lacks a status. We required at least one attempt with an indexed status in the outer `bool.filter` and excluded requests with any 503 or any missing status. Only c remained. That still doesn’t tell us whether the payment succeeded.

[Key takeaway](#key-takeaway)

## Decision guide

In a separate test with two synthetic documents, a `should` clause for team A returned ID `a`. Adding an `exists` filter that both documents passed returned `a` and `b`. Setting `minimum_should_match: 1` restored the original match. [Two local runs on 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

In our three-document test, filtering for production kept the count at two. Team B’s production document `c` replaced team A’s development document `b`. If the view should include only team A’s production documents, set `minimum_should_match: 1` and check that the response contains only ID `a`. If the view covers all teams and team A just gets a score boost, leave the minimum at 0 so `c` stays in the results.

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a hit matches none of your `should` clauses, check for a `filter` or `must` clause and inspect `minimum_should_match` in the same `bool` query.**

With only `should` clauses, at least one must match by default. Adding a `filter` or `must` clause changes that default to 0. A payment log with INFO and status 200 can then pass without matching either ERROR or 503.

To find suspected payment failures, put ERROR and 503 in separate `should` clauses alongside the payment service filter and set `minimum_should_match: 1`. Before deployment, the search engineer should check the IDs against the same set of logs. Hold the change unless ERROR 200 and INFO 503 are both present and INFO 200 is absent.

</aside>

| Situation | Recommendation |
| --- | --- |
| Time range, status and category | `filter` |
| Search terms | `match` in `must` |
| `filter` plus an OR condition | Put a `bool` with only `should` inside `filter`, or set `minimum_should_match: 1` |
| A `term` on a `text` field | For exact values use `keyword` (`.keyword`). For word search use `match` |
| Loading without a mapping | Map explicitly by kind of string. For logs, use the default `logs-*-*` data stream template |
| Frequent phrase search on logs | Switch only that field to `text`. Keep the rest as `match_only_text` |
| Relative time (`now`) | Round only if the boundaries can shift. Test absolute dates for a fixed reporting interval |
| No need for an exact total | Keep the `track_total_hits` default. Use `false` if no count is needed at all |
| Search across many fields | Compare matching documents and timings with and without `copy_to` |
| Finding why a query is slow | Profile API, Search Profiler, cache statistics |

## References

- [Query and filter context](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-filter-context)
- [Boolean query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-bool-query)
- [Node query cache settings](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/node-query-cache-settings)
- [Shard request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
- [Dynamic field mapping](https://www.elastic.co/docs/manage-data/data-store/mapping/dynamic-field-mapping)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [The search API](https://www.elastic.co/docs/solutions/search/the-search-api)
- [Profile API](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-profile)
