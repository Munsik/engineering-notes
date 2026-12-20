---
title: "Speeding up ES|QL searches with Lucene pushdown"
description: "Equivalent filters can leave different amounts of work for ES|QL. Check which predicates run in Lucene, then compare execution times on the same data."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 03. ES|QL
  order: 3
---

Two ES|QL queries look for the same incidents. One finishes sooner after a filter on a computed column moves earlier. Did any rows disappear? Compare IDs and missing values before timing the alternatives.

:::note[Correction · December 19, 2026]
The two conditional aggregates disagree on empty input. The timing data also do not isolate the cause of the parsing difference.
:::

:::note[Scope]
- Elasticsearch and Kibana 9.5.x. The official documentation was rechecked in November 2026. Commands went GA in different versions, so the table lists them.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1GB JVM heap, security off). With one node and small data, comparisons mean more than absolute values. Each measurement was repeated twice and the tables show the median of the two runs. Test code and results are in [`labs/search/esql/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/esql). Follow-up measurements (experiment H) used the same steps on Elastic Cloud Hosted 9.5.5 and are marked "ECH 9.5.5" in the text.
- Data: 1 million synthetic log documents (`lab-logs`, explicit mapping, `message` as `match_only_text`) and 300,000 documents (`lab-map-dynamic`, default dynamic mapping, `message` as `text`). The generator is [`labs/_datagen/loggen.py`](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen).
- The Dev Tools requests in this article are collected in [`labs/search/console/03-esql.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). I ran all of them on ECH 9.5.5.
- The 9.6 behavior of runtime search was rechecked on Elastic Cloud Hosted 9.6.0 on December 14, 2026. The table uses the December 18 rerun. Options and analyzers were checked separately with a single document.

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## Main commands

These are the commonly used commands and the 9.x version in which each went GA. Commands without a version have been GA since 8.x ([ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)).

| Group | Command | Use | 9.x status |
| --- | --- | --- | --- |
| Data source | `FROM` | Read from an index, data stream or alias. `METADATA _score, _index` also reads metadata fields | GA |
| | `TS` | Source command for time series data streams. Uses `RATE` and `TBUCKET` | GA in 9.4 (preview in 9.2, 9.3) |
| | `PROMQL` | Time series queries in Prometheus syntax | GA in 9.5 (preview in 9.4) |
| Filtering and selecting | `WHERE`, `KEEP`, `DROP`, `RENAME`, `LIMIT`, `SORT` | Reduce rows and columns, sort | GA |
| Computing | `EVAL` | Compute new columns | GA |
| Aggregating | `STATS ... BY` | Grouped aggregation. Each aggregation can take its own `WHERE` | GA |
| | `INLINE STATS` | Adds grouped aggregate values while keeping rows | GA in 9.3 (preview in 9.2) |
| Parsing | `DISSECT`, `GROK` | Extract fields from strings | GA |
| Enriching | `ENRICH` | Add values with an enrich policy | GA |
| | `LOOKUP JOIN` | Join with a `lookup` mode index | GA in 9.1 (preview in 9.0) |
| Multi-value | `MV_EXPAND` | Expand arrays into rows | GA |
| Working with search results | `FORK` | Run several branches on the same input | GA in 9.4 |
| | `FUSE` | Merge branch results with RRF and similar methods | GA in 9.5 |
| | `RERANK` | Rerank with an inference endpoint | GA in 9.4 |
| | `COMPLETION` | Call an LLM | GA in 9.3 |
| Analysis | `CHANGE_POINT` | Find change points | GA in 9.2 |
| | `SAMPLE` | Random sample | GA in 9.5 |

### Common functions

These are the functions used inside commands that come up most in search and aggregation. The full list is in [Functions and operators](https://www.elastic.co/docs/reference/query-languages/esql/esql-functions-operators).

| Group | Functions | Use |
| --- | --- | --- |
| Search | `MATCH` (`:`), `MATCH_PHRASE`, `QSTR`, `KQL` | Search through the analyzer. Covered in the next section |
| Time | `NOW()`, `DATE_TRUNC`, `TRANGE` (GA in 9.3) | Time ranges and time buckets. `WHERE TRANGE(1h)` writes a range briefly |
| Grouping | `BUCKET`, `CATEGORIZE` (GA in 9.1) | Group by time or numeric interval, group similar log messages |
| Aggregation | `COUNT`, `COUNT_DISTINCT`, `SUM`, `AVG`, `PERCENTILE`, `VALUES`, `TOP` | Used in `STATS`. `COUNT_DISTINCT` is approximate |
| Conditions | `CASE`, `COALESCE` | Pick a value by condition, replace nulls |
| Strings | `CONCAT`, `SUBSTRING`, `TO_LOWER`, `STARTS_WITH` | Shape values. In conditions, check pushdown with profile |
| Type conversion | `TO_STRING`, `TO_LONG`, `TO_DATETIME`, `TO_IP` | Align fields whose type differs across indices |
| IP and multi-value | `CIDR_MATCH`, `MV_COUNT`, `MV_FIRST` | Network range conditions, array fields |

**Choose the unit before counting.** Three documents in 9.6.0 had tags `["a","b","c"]`, `["a"]` or no `tag`. In [both runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), `COUNT(*)` returned 3 and `COUNT(tag)` returned 4. An `exists` query matched two documents. [COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count) with a field argument can count multiple values from one document. For ingestion checks, first decide which ID represents one event.

## Filtering is not searching

ES|QL has two ways to find documents ([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).

- **Filters**: comparisons such as `==`, `IN`, `<`, `LIKE` and `CIDR_MATCH`. They only decide match or no match.
- **Search functions**: `MATCH` (operator `:`), `MATCH_PHRASE`, `QSTR`, `KQL`. They use the field's analyzer and synonyms and can compute a score. `MATCH`, `QSTR` and `KQL` went GA in 9.1 ([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)).

| Function | Query DSL equivalent | Use |
| --- | --- | --- |
| `MATCH(field, "q", {options})`, `field : "q"` | `match` | Word search. Options such as `operator`, `fuzziness`, `minimum_should_match` |
| `MATCH_PHRASE(field, "q")` | `match_phrase` | Phrase search in order |
| `QSTR("...")` | `query_string` | Lucene syntax |
| `KQL("...")` | `kql` | KQL syntax. For moving a condition from the Kibana search bar as is |

### Scores are computed only when requested

Without `METADATA _score`, even `MATCH` runs only as a filter. When you need relevance order, add `METADATA _score` and sort with `SORT _score DESC`.

```sql
FROM lab-logs METADATA _score
| WHERE MATCH(message, "connection pool exhausted")
| SORT _score DESC
| KEEP _score, message
| LIMIT 10
```

In the test, the same condition without `METADATA _score` returned documents with no score column, and with it `_score` came back as 3.0. `match_only_text` has a constant score, so every document gets the same value.

### Put search functions early

Search functions have to sit in the `WHERE` right after `FROM`, or close to it. Further down, they fail validation ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position)).
In the test, `MATCH` after `EVAL` passed, and `MATCH` after `STATS` failed with `[MATCH] function cannot be used after STATS`. It failed the same way after `LIMIT`.

Runtime search, which uses `MATCH` on values that are not indexed (columns computed with `EVAL`, `STATS` results), is preview in 9.5 and GA in 9.6 ([Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)). When you use it, check the column type first. String functions such as `CONCAT` return `keyword`, so `MATCH` on that column only matches when the whole value is equal. To search for a single word, convert the column to `text` with `TO_TEXT`.

On December 18, 2026 I reran all six conditions and added a prefilter on ECH 9.6.0. The 200,000 synthetic documents all say `request handled`, with 25,000 per service across eight services. Each query ends with `STATS c = COUNT(*)`. I changed the order across four runs on one index and kept the first run.

| Query | Count | Four runs (ms) | Median (ms) |
| --- | ---: | --- | ---: |
| `WHERE service.name == "payment"` | 25,000 | 27, 9, 9, 8 | 9 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "payment")` | 0 | 879, 390, 382, 603 | 496.5 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "request handled payment")` | 25,000 | 737, 402, 392, 391 | 397 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment")` | 25,000 | 967, 872, 592, 598 | 735 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH_PHRASE(m, "handled payment")` | 25,000 | 710, 536, 527, 522 | 531.5 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment cart", {"operator": "OR"})` | 50,000 | 3079, 2048, 1596, 1368 | 1822 |
| `WHERE service.name == "payment"` then row 4 | 25,000 | 371, 167, 136, 139 | 153 |

Start with the count. Row 2 returned **zero** every time. A faster query that misses the target is of no use. Rows 4 and 7 both returned 25,000. Filtering by service first reduced `documents_found` from 200,000 to 25,000. Median server time fell from **735 to 153 ms**. In this sample only the service name contains “payment”. If the message can mention other services, this filter changes the question. For a service lookup alone use row 1.

`took` is the server-reported time, excluding the client round trip. The median averages the two middle values after sorting. Row 4 ranged from 592 to 967 ms. Row 6 varied from 1,368 to 3,079 ms. Results were complete and counts never changed. Data nodes numbered three before and four after the series, with two shards relocating at the end. Cache state and background load were uncontrolled. Repeat on a stable cluster before sizing. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-runtime.json)

The 0 comes back without an error, so it is easy to miss. Keep the 9.5 limits from the documentation in mind as well. Only `MATCH` and `:` work, not `MATCH_PHRASE`. The position restriction is the same as for indexed fields, options are not accepted, text is always analyzed with the standard analyzer, and the search does not contribute to `_score`.

9.6 lifts these limits. `MATCH_PHRASE` also runs as runtime search, it can appear after `STATS`, `LIMIT` and `FORK`, and options such as `operator` and `fuzziness` behave as on an indexed field. You set the analyzer for the values with the `analyzer` option of `TO_TEXT` where the column is created (standard by default). There are no index statistics, so the score is not BM25. Each matching query term adds its `boost` (1.0 by default) to `_score`. The `MATCH_PHRASE` and `operator` rows in the table above only work in 9.6.

I checked the position restriction, options and analyzer on ECH 9.6.0 on December 14 with a single document. `message` (`text`) is `connection pool exhausted` and `svc` (`keyword`) is `a`. The requests are in [`labs/search/console/03-esql-runtime-search-96.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql-runtime-search-96.console).

| Query | Result |
| --- | --- |
| `STATS c = COUNT(*) BY message \| WHERE MATCH(message, "pool")` | Error. A match on an indexed field cannot come after `STATS` |
| `STATS c = COUNT(*) BY svc, m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 row |
| `LIMIT 5 \| WHERE MATCH(message, "pool")` | Error |
| `LIMIT 5 \| EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 |
| `EVAL m = CONCAT(message, " ", svc) \| WHERE MATCH(m, "pool")` | 0 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 |

On the same `m = TO_TEXT(CONCAT(message, " ", svc))`, `MATCH_PHRASE(m, "pool exhausted")` matched and `"exhausted pool"` did not. `MATCH(m, "pool missing")` matched, but not with `operator: AND`, and `MATCH(m, "pol", {"fuzziness": 1})` matched. The `_score` of `MATCH(m, "pool exhausted pool")` was 3.0. With `{"analyzer": "english"}` on `TO_TEXT`, a value containing `Pools` matched `MATCH(..., "pool")`. Using `TO_TEXT(message, {"analyzer": "english"})` directly on a mapped field returns a 400 error saying the option is not supported.

On 9.6, a `MATCH` on an indexed field still has to come before `STATS` and `LIMIT`. To search after them, use a column built with `TO_TEXT`. A column built only with `CONCAT` is still `keyword`, so it returns 0 rows without an error. Also, `MATCH` and `MATCH_PHRASE` work only in `WHERE` and `STATS` (or inside [`SCORE()`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/score) in `EVAL`, preview since 9.3). Trying to turn a match into a column, as in `EVAL p = MATCH_PHRASE(m, "pool exhausted")`, returned a 400 error on 9.6.0.

If you search the same combination often, index it with `copy_to` or a multi-field instead; that is faster.

## Finding text: LIKE versus search functions

I searched for the same words three ways. All three returned the same count.

| Field type | `LIKE "*pool exhausted*"` | `MATCH(..., {"operator":"AND"})` | `MATCH_PHRASE` |
| --- | --- | --- | --- |
| `match_only_text` (1 million documents) | 6,218ms | 25ms | 3,507ms |
| `text` (300,000 documents) | 597ms | 14ms | 10ms |

- Do not use `LIKE` for word search. Even on a `text` field it was more than 40 times slower than `MATCH`. Since 9.0, `LIKE` is also pushed down to Lucene, but a leading wildcard cannot use the inverted index efficiently (same page).
- `MATCH_PHRASE` on `match_only_text` has no positions to work with, so it reads `_source` to verify and is slow ([match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)). The default `message` field in logs data streams uses this type, so if phrase search on it is common, revisit the mapping as in [02](../02-query-dsl/#where-the-mapping-changes-search).

## Lucene pushdown

When a `WHERE` condition is rewritten into a Lucene query and pushed down, non-matching documents are never read. This applies to conditions on `keyword`, numeric, `date`, `ip` and geo types ([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#filter-early-with-where)).

Check the operator names in a `profile: true` response. If a query is attached to `LuceneSourceOperator` or `LuceneCountOperator`, the filtering happened in Lucene. If there is a separate `FilterOperator`, rows were read first and filtered afterwards.

```console
# Comparing the field as is: only LuceneCountOperator
POST _query
{
  "query": """FROM lab-logs | WHERE service.name == "payment" | STATS c = COUNT(*)""",
  "profile": true
}

# Condition on a computed column: LuceneSourceOperator, ValuesSourceReaderOperator and FilterOperator appear
POST _query
{
  "query": """FROM lab-logs | EVAL s = CONCAT(service.name, "") | WHERE s == "payment" | STATS c = COUNT(*)""",
  "profile": true
}
```

The operator names are in `profile.drivers[].operators[].operator` in the response. Both requests return the same count.

| Condition | Operator | took |
| --- | --- | --- |
| `service.name == "payment"` | `LuceneCountOperator` | 10ms |
| `log.level IN ("ERROR", "WARN")` | `LuceneCountOperator` | 11ms |
| `http.response.status_code >= 500` | `LuceneCountOperator` | 10ms |
| `CIDR_MATCH(host.ip, "10.0.0.0/25")` | `LuceneCountOperator` | 10ms |
| `service.name LIKE "pay*"` | `LuceneCountOperator` | 10ms |
| `TO_LOWER(service.name) == "payment"` | `LuceneCountOperator` | 10ms |
| `EVAL s = CONCAT(service.name, "") \| WHERE s == "payment"` | `LuceneSourceOperator` + `ValuesSourceReaderOperator` + `FilterOperator` | 113ms |

Even without opening the profile, Discover shows the number of documents processed below the ES|QL editor. If it is much larger than the number of matching documents, treat it as a query that was not pushed down.

![Documents processed, shown below the Discover ES|QL editor. The top query, with a condition on a computed column, read all 60,000 documents. The bottom query, which compares the field directly, finished after 1 (ECH 9.5.5 lab).](../../../../assets/search/esql-documents-processed.jpg)

In 9.5.7, the comparison wrapped in `TO_LOWER` was pushed down too. The planner improves with each version, so checking with profile is more reliable than memorizing which functions get pushed down.
A condition on a computed column was not pushed down. If you can compare the field value directly, filter before `EVAL`. If the condition really needs a computed value, create that field at index time.

## How text fields behave

Without search functions, a `text` field behaves like `keyword`. Comparisons are case sensitive and need the whole string to match ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).
I checked on an index loaded with default dynamic mapping (`text` + `.keyword`).

| Condition | Result |
| --- | --- |
| `message == "pool exhausted"` | 0 |
| `MATCH(message, "pool exhausted", {"operator":"AND"})` | 29,948 |
| `host.name == "HOST-00007"` | 0 |
| `host.name == "host-00007"` | 1,499 |

If there is a `keyword` subfield that holds the value unchanged, the planner reads that subfield instead, so `message` and `message.keyword` cost the same. If there is no subfield, or it has `ignore_above`, the planner cannot switch and reads `_source` ([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#prefer-fields-backed-by-doc-values)). The `.keyword` that default dynamic mapping creates has `ignore_above: 256`, so this case reads `_source`. If you compare the same values often, map a separate `keyword` field explicitly. The same behavior on a Korean Nori field is shown in [04](../04-korean-analysis/#nori-fields-in-esql).

## Official anti-patterns, measured

The official performance guide says time ranges, early `WHERE` and `KEEP` have the biggest effect ([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#common-anti-patterns)). I measured a few of them.

### KEEP and LIMIT

| Query | Columns | Rows | Response size | took |
| --- | --- | --- | --- | --- |
| No `KEEP`, `LIMIT 1000` | 22 | 1,000 | 428KB | 78ms |
| `KEEP` 4 columns, `LIMIT 1000` | 4 | 1,000 | 124KB | 57ms |
| `KEEP` 4 columns, `LIMIT 100` | 4 | 100 | 13KB | 23ms |

The response shrank from 428 KB to 124 KB when we kept four columns at the same row count. Check the columns the caller needs before increasing the row limit.

For an ordinary `FROM` query, [Elasticsearch 9.5.7](https://github.com/elastic/elasticsearch/blob/v9.5.7/x-pack/plugin/esql/src/main/java/org/elasticsearch/xpack/esql/analysis/AnalyzerSettings.java#L21-L51) sets separate defaults for the number returned without `LIMIT` (1,000) and the upper limit (10,000). In [two isolated 9.6.0 runs](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md) we requested 10,003 sorted rows. We got 10,000 in each run, then all 10,003 after raising only the upper limit. Omitting `LIMIT` still returned 1,000. Larger responses can add serialization cost. See [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) for the separate time-series settings.

### Conditional aggregation: CASE versus per-aggregation WHERE

```sql
FROM lab-logs
| WHERE @timestamp > NOW() - 4 hours
| STATS total = COUNT(*),
        errors = COUNT(*) WHERE log.level == "ERROR",
        warns = COUNT(*) WHERE log.level == "WARN"
  BY service.name
```

The [9.5.7 run medians](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_d.json) were 193 / 121 ms for `CASE` with `SUM` and 111.5 / 84 ms for per-aggregation `WHERE`. The latter was faster in both runs.

Decide how to handle empty input first. [Two single-node 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation) used status codes 500, 503, 200 and one document without a code. Both expressions counted two codes at or above 500. Keeping only 200 gave zero for both. Keeping only 404 left no rows. Without a grouping key, `SUM(CASE(...))` returned `null` and conditional `COUNT(*)` returned zero. Include total rows and rows with a code in the alert so a silent feed is distinguishable from zero errors.

### DISSECT versus GROK

[Median times by run](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_g.json) were 1,764 / 1,714.5 ms for `DISSECT` and 1,891.5 / 2,141 ms for `GROK`. The measurements combine field access and parsing. Compare missing fields on a mix of message formats before choosing a parser.

### The same aggregation in Query DSL

A top 10 aggregation counting ERROR by host over the last 4 hours took 4ms as a Query DSL `terms` aggregation and 19ms as ES|QL `STATS ... BY` (request cache off). For an application that calls a simple top N aggregation at short intervals, Query DSL is still lighter. Note that the `terms` aggregation uses global ordinals while ES|QL `STATS BY` uses a different grouping implementation, so eager global ordinals help only Query DSL ([Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed#_warm_up_global_ordinals)).

### Other official recommendations

- A broad pattern such as `FROM *` spends a long time just resolving mappings. Use only the patterns you need.
- `STATS BY` on a high-cardinality field (`url.full`, document IDs, raw dates) creates millions of buckets and trips the circuit breaker. Group time with `DATE_TRUNC` or `BUCKET`.
- Filter before `LOOKUP JOIN`, and keep the lookup index small.
- For time series data streams, use `TS` instead of `FROM` (GA in 9.4).
- For dashboard aggregations where approximate values are enough, consider approximate `STATS` (preview in 9.4).

## Queries I keep reusing

These are shapes that come up again and again in log analysis. Each puts the time range and `WHERE` first and keeps only the columns it needs. In the Discover ES|QL editor, paste only what is inside `query`.

### Error rate per service

Per-aggregation `WHERE` counts the total and the errors in one pass.

```console
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 15 minutes
    | STATS total = COUNT(*), errors = COUNT(*) WHERE log.level == "ERROR" BY service.name
    | EVAL error_rate = ROUND(errors * 100.0 / total, 2)
    | SORT error_rate DESC
    | LIMIT 10
  """
}
```

### Five-minute trend

Give `BUCKET` an interval and it groups timestamps by that interval. Do not group `BY` the raw timestamp, which has a huge number of distinct values.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 3 hours AND log.level == "ERROR"
| STATS errors = COUNT(*) BY bucket = BUCKET(@timestamp, 5 minutes)
| SORT bucket
```

### Grouping similar messages

`CATEGORIZE` (GA in 9.1) counts messages with the same shape as one group even when numbers and IDs differ. I use it to see what kind of errors I am looking at.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
| STATS c = COUNT(*) BY pattern = CATEGORIZE(message)
| SORT c DESC
| LIMIT 10
```

In the lab this returned patterns such as `.*?connection.+?pool.+?exhausted.+?for.+?datasource...` with their counts. Values that change every time, such as `active=447`, drop out of the pattern.

### Adding a group value while keeping rows

This computes each host's share of its service's errors. `INLINE STATS` (GA in 9.3) adds the group total as a column without reducing rows.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
| STATS host_errors = COUNT(*) BY service.name, host.name
| INLINE STATS service_errors = SUM(host_errors) BY service.name
| EVAL share = ROUND(host_errors * 100.0 / service_errors, 1)
| SORT share DESC
| LIMIT 10
```

### Extracting a value from the message and computing percentiles

Reduce rows with `MATCH` and `WHERE` before parsing. As shown above, the number of rows read sets the time.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND service.name == "payment" AND MATCH(message, "completed")
| DISSECT message "%{verb} %{path} completed status=%{status} duration=%{duration}ms user=%{user}"
| EVAL duration_ms = TO_LONG(duration)
| STATS p50 = PERCENTILE(duration_ms, 50), p95 = PERCENTILE(duration_ms, 95), n = COUNT(*) BY verb
```

### Adding the owning team

`LOOKUP JOIN` (GA in 9.1) joins an index with `index.mode: lookup`. As the official guidance says, keep the lookup index small and join after an aggregation has reduced the rows. That leaves fewer rows to join.

```console
PUT lab-service-owners
{
  "settings": { "index.mode": "lookup" },
  "mappings": { "properties": { "service.name": { "type": "keyword" }, "team": { "type": "keyword" }, "oncall": { "type": "keyword" } } }
}

POST lab-service-owners/_bulk?refresh=true
{ "index": {} }
{ "service.name": "payment", "team": "pay-platform", "oncall": "pay-oncall" }
{ "index": {} }
{ "service.name": "checkout", "team": "commerce", "oncall": "commerce-oncall" }

POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 1 hour AND log.level == "ERROR"
    | STATS errors = COUNT(*) BY service.name
    | LOOKUP JOIN lab-service-owners ON service.name
    | SORT errors DESC
    | KEEP service.name, team, oncall, errors
  """
}
```

Services missing from the lookup index were not dropped; their `team` and `oncall` came back as `null`. That also makes it a quick way to find services with no owner.

## Finding slow queries

| Tool | Status | Use |
| --- | --- | --- |
| Inspect in Discover and dashboards | GA | The query sent and `took`, separated from Kibana rendering time |
| `profile: true` | GA | Time per operator and whether pushdown happened. The format can change, so do not automate against it |
| Query activity | Preview in 9.4 | See and cancel running ES\|QL, DSL, EQL and SQL queries |
| Query logging | Preview in 9.4 | Writes queries over a time threshold to a data stream. Since 9.1 there is also an ES\|QL-only file log |

![The Statistics tab in Discover Inspect. It shows the number of documents processed and the time Elasticsearch spent on the query, separately from the time Kibana spent rendering.](../../../../assets/search/esql-inspect-statistics.jpg)

![The Query activity page. Running queries are listed regardless of language and can be canceled with the button on the right.](../../../../assets/search/query-activity.jpg)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Reject a faster ES|QL run as a benchmark if it returns fewer rows.**

A LIMIT before an aggregation can reduce the number of records counted. On the same input, compare filter placement and field types. Compare execution plans and timings only once the returned rows and aggregate values match.

</aside>

| Situation | Recommendation |
| --- | --- |
| Finding words in text | `MATCH` instead of `LIKE`; `MATCH_PHRASE` when order matters |
| Relevance order needed | `FROM ... METADATA _score` with `SORT _score DESC` |
| Comparing a `text` field with `==` | Switch to `MATCH` or `KQL()`, or name `.keyword` explicitly |
| Condition on a computed column | If the condition can use the original field, filter before `EVAL`. Otherwise create the field at index time |
| Conditional aggregation | For a zero on empty input, consider conditional `COUNT(*)` and show total rows too |
| Results returned to Kibana or an API | Only the columns you need with `KEEP`, and only as many rows as you need with `LIMIT` |
| An app that calls the same top N aggregation often | Look at a Query DSL `terms` aggregation with the request cache first |
| Not sure whether a query is slow | Check where `FilterOperator` and `ValuesSourceReaderOperator` appear in `profile: true` |

## References

- [Optimize ES|QL query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
