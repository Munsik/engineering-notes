---
title: "Speeding up ES|QL searches with Lucene pushdown"
description: "Equivalent filters can leave different amounts of work for ES|QL. Check which predicates run in Lucene, then compare execution times on the same data."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 03. ES|QL
  order: 3
tags: [search]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

An ES|QL query searched for `payment` in a column combining the message and the service name. In a test, the query ran faster when we first restricted it to logs from the `payment` service. Would you deploy the change if you also need to find `payment failed` in logs from `cart`?

:::note[Correction · December 21, 2026]
Equal counts can hide different matches. The revised comparisons account for empty inputs and explain what the parser timings, scores and top ten results actually show.
:::

:::note[Scope]
- The examples target Elasticsearch and Kibana 9.5.x on self-managed deployments and Elastic Cloud Hosted (ECH). Measurements on 9.6.0 are labeled separately. Stack feature status and limitations were checked against the documentation on December 21, 2026. The checks on document identity across indices and routing were updated on December 23, 2026.
- [Earlier experiments A–G](https://github.com/Munsik/engineering-notes/tree/main/labs/search/esql) used one local 9.5.7 node (Basic, one vCPU, 1 GB heap, security disabled). We have the [script](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/run.py) and summaries of two consecutive rounds on that node. F has one observation per condition. The [timer](https://github.com/Munsik/engineering-notes/blob/main/labs/search/common.py) uses round-trip time when an ES|QL response lacks `took`. The archive omits individual timings, any use of that fallback and the exact time windows in C, D, E and G. We leave those timings out of the comparison.
- The earlier [generator](https://github.com/Munsik/engineering-notes/tree/main/labs/_datagen) supplied one million synthetic logs in `lab-logs` (`message` as `match_only_text`) and 300,000 in `lab-map-dynamic` (`text`). The small comparisons below use separate inputs.
- [Experiment H](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_h.json) records one run on ECH 9.5.5. The [Dev Tools examples](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql.console) differ in some time windows, row limits and sample owners. Run create and delete requests only in an isolated environment with unused names.
- The table for 200,000 documents uses ECH 9.6.0 timings from December 18, 2026. The December 14 option and analyzer checks used one document.
- **Local checks on December 27** used two fresh single-node Basic clusters per version, 9.5.7 and 9.6.0. Each had one CPU, 2,600 MiB of memory and a 1 GiB heap. The four runs agreed unless noted. We ran each condition once per node without warming up or clearing caches. These checks compare documents and aggregate values. [Plan in Korean](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/PLAN.ko.md) · [Plan in English](https://github.com/Munsik/engineering-notes/blob/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/PLAN.md) · [Requests and responses](https://github.com/Munsik/engineering-notes/tree/f7e90db8004f37d71ee72f38fe299e55235bef20/labs/search/esql/confirm154/captures)

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
:::

[Key takeaway](#key-takeaway)

## Main commands

These [commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands) are grouped by task. Version numbers mark general availability (GA) on the Stack. The [search reference](https://www.elastic.co/docs/solutions/search/esql-for-search) also lists earlier releases that introduced some features in preview.

| Group | Command | Use | 9.x status |
| --- | --- | --- | --- |
| Data source | `FROM` | Read from an index, data stream or alias. `METADATA _score, _index` also reads metadata fields | GA |
| | [`TS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/ts) | Use time series aggregation functions on time series indices | GA in 9.4 (preview in 9.2, 9.3) |
| | [`PROMQL`](https://www.elastic.co/docs/reference/query-languages/esql/commands/promql) | Time series queries in Prometheus syntax | GA in 9.5 (preview in 9.4) |
| Filtering and selecting | `WHERE`, `KEEP`, `DROP`, `RENAME`, `LIMIT`, `SORT` | Reduce rows and columns, sort | GA |
| Computing | `EVAL` | Compute new columns | GA |
| Aggregating | `STATS ... BY` | Grouped aggregation. Each aggregation can take its own `WHERE` | GA |
| | [`INLINE STATS`](https://www.elastic.co/docs/reference/query-languages/esql/commands/inlinestats-by) | Adds grouped aggregate values while keeping rows | GA in 9.3 (preview in 9.2) |
| Parsing | `DISSECT`, `GROK` | Extract fields from strings | GA |
| Enriching | `ENRICH` | Add values with an enrich policy | GA |
| | [`LOOKUP JOIN`](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join) | Join with a `lookup` mode index | GA in 9.1 (preview in 9.0) |
| Multi-value | `MV_EXPAND` | Expand arrays into rows | GA |
| Working with search results | [`FORK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fork) | Run several branches on the same input | GA in 9.4 |
| | [`FUSE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fuse) | Merge and score results from multiple branches | GA in 9.5 |
| | [`RERANK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/rerank) | Rerank with an inference endpoint | GA in 9.4 |
| | [`COMPLETION`](https://www.elastic.co/docs/reference/query-languages/esql/commands/completion) | Call an LLM | GA in 9.3 |
| Analysis | `CHANGE_POINT` | Detect change points (requires Platinum) | GA in 9.2 |
| | [`SAMPLE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/sample) | Random sample | GA in 9.5 |

As of December 27, 2026, the subscription tables list ES|QL under self-managed Basic and ECH Standard. [CHANGE_POINT](https://www.elastic.co/docs/reference/query-languages/esql/commands/change-point) and [CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize) require a Platinum license. GA describes release status. The tests did not run `RERANK` or `COMPLETION`. Check the selected inference service and its charges for [self-managed deployments](https://www.elastic.co/subscriptions) or [ECH](https://www.elastic.co/subscriptions/cloud).

### Common functions

These are the functions used inside commands that come up most in search and aggregation. The full list is in [Functions and operators](https://www.elastic.co/docs/reference/query-languages/esql/esql-functions-operators).

| Group | Functions | Use |
| --- | --- | --- |
| Search | `MATCH` (`:`), `MATCH_PHRASE`, `QSTR`, `KQL` | Search for terms or whole values, depending on type and analyzer |
| Time | `NOW()`, `DATE_TRUNC`, [`TRANGE`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/date-time-functions/trange) (GA in 9.3) | Time ranges and time buckets. `WHERE TRANGE(1h)` selects the past hour |
| Grouping | `BUCKET`, `CATEGORIZE` (GA in 9.1, requires Platinum) | Group by time, numeric interval or message pattern |
| Aggregation | `COUNT`, `COUNT_DISTINCT`, `SUM`, `AVG`, `PERCENTILE`, `VALUES`, `TOP` | Used in `STATS`. [`COUNT_DISTINCT`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count_distinct) is approximate |
| Conditions | `CASE`, `COALESCE` | Pick a value by condition, replace nulls |
| Strings | `CONCAT`, `SUBSTRING`, `TO_LOWER`, `STARTS_WITH` | Transform strings. Inspect the plan for pushdown |
| Type conversion | `TO_STRING`, `TO_LONG`, `TO_DATETIME`, `TO_IP` | Align fields whose type differs across indices |
| IP and multi-value | `CIDR_MATCH`, `MV_COUNT`, `MV_FIRST` | Network range conditions, array fields |

**Choose the unit before counting.** Three documents in 9.6.0 had tags `["a","b","c"]`, `["a"]` or no `tag`. In [both runs](https://github.com/Munsik/engineering-notes/tree/467ce033e1b897274413319211a114fd6ede762d/labs/editorial-103/boundaries), `COUNT(*)` returned 3 and `COUNT(tag)` returned 4. An `exists` query matched two documents. [COUNT](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/count) with a field argument can count multiple values from one document. For ingestion checks, first decide which ID represents one event.

## Filtering is not searching

For an [ES|QL search](https://www.elastic.co/docs/solutions/search/esql-for-search), decide whether you need an exact value or a match on analyzed terms.

- **Filters**: comparisons such as `==`, `IN`, `<`, `LIKE` and `CIDR_MATCH`. They only decide match or no match.
- **Search functions**: `MATCH` (operator `:`), `MATCH_PHRASE`, `QSTR`, `KQL`. These can use configured analyzers and synonyms and contribute to scoring. `MATCH`, `QSTR` and `KQL` went GA in 9.1 ([query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)).

| Function | Query DSL equivalent | Use |
| --- | --- | --- |
| `MATCH(field, "q", {options})`, `field : "q"` | `match` | Word search. Options such as `operator`, `fuzziness`, `minimum_should_match` |
| `MATCH_PHRASE(field, "q")` | `match_phrase` | Phrase search in order |
| `QSTR("...")` | `query_string` | Lucene syntax |
| `KQL("...")` | `kql` | Reuse KQL conditions from Kibana. Check field names and results after moving them |

### Sorting by relevance

To rank the results of `WHERE MATCH(...)` by relevance, request `METADATA _score` and sort with `SORT _score DESC`.

```sql
FROM lab-logs METADATA _score
| WHERE MATCH(message, "connection pool exhausted")
| SORT _score DESC
| KEEP _score, message
| LIMIT 10
```

[Earlier experiment F](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_f.json) changed the search terms when requesting scores. On December 27 we searched for `pool` in the six documents from the string comparison below. For both `text` and `match_only_text`, documents a through e matched with and without `METADATA _score`. All five had positive scores when requested. This leaves scoring cost and ranking quality open.

### Put search functions early

For an indexed field, put the search in a `WHERE` near `FROM`. The [position restrictions](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-position) depend on which commands come between them.
In the local checks, `MATCH(message, "pool")` after `EVAL x = 1` still searched the original `message` field and matched a through e under both mappings. With `match_only_text`, the same search after grouping by `message` with `STATS` returned HTTP 400. In a separate one-document check for H, `MATCH` on the indexed `message` field failed after `STATS` and after `LIMIT`.

Runtime search, which uses `MATCH` on values that are not indexed (columns computed with `EVAL`, `STATS` results), is preview in 9.5 and GA in 9.6 ([Runtime search](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search)). When you use it, check the column type first. String functions such as `CONCAT` return `keyword`, so `MATCH` on that column only matches when the whole value is equal. To search for a single word, convert the column to `text` with `TO_TEXT`.

On December 18, 2026, the ECH 9.6.0 test used 200,000 synthetic logs, with 25,000 per service across eight services. Every `message` reads `request handled`. Each query ends with `STATS c = COUNT(*)`. The test varied the order on the same index and retained all four runs, including the first. Which documents would a service filter exclude from row 4?

| Query | Count | Four runs (ms) | Median (ms) |
| --- | ---: | --- | ---: |
| `WHERE service.name == "payment"` | 25,000 | 27, 9, 9, 8 | 9 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "payment")` | 0 | 879, 390, 382, 603 | 496.5 |
| `EVAL m = CONCAT(message, " ", service.name) \| WHERE MATCH(m, "request handled payment")` | 25,000 | 737, 402, 392, 391 | 397 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment")` | 25,000 | 967, 872, 592, 598 | 735 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH_PHRASE(m, "handled payment")` | 25,000 | 710, 536, 527, 522 | 531.5 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", service.name)) \| WHERE MATCH(m, "payment cart", {"operator": "OR"})` | 50,000 | 3079, 2048, 1596, 1368 | 1822 |
| `WHERE service.name == "payment"` then row 4 | 25,000 | 371, 167, 136, 139 | 153 |

Row 2 counted zero in every run. Rows 4 and 7 each returned one row with a count of 25,000. Only the service name can contain `payment` in these inputs, so we expect both queries to count the same documents. With the prefilter, `documents_found` fell from 200,000 to 25,000 and median time fell from 735 to 153 ms. The archived results lack IDs for a direct comparison of the two sets.

`took` is the server-reported time, excluding the client round trip. The median averages the two middle values after sorting. Row 4 ranged from 592 to 967 ms. Row 6 varied from 1,368 to 3,079 ms. Results were complete and counts never changed. Data nodes numbered three before and four after the series, with two shards relocating at the end. Cache state and background load were uncontrolled. Repeat on a stable cluster before sizing. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/ech-runtime.json)

Suppose a `cart` message says `payment failed`. Row 4 finds it, but row 7 misses it. Row 7 adds a filter to row 4, so it can’t introduce new matches on the same input. For the service name alone, use row 1.

**Replacing** a condition can swap one document for another and leave the count unchanged. In [two runs on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/d0e4e16af9b91b70e506a4bf4f7f6635423d29db/labs/editorial-103/membership-and-score), we indexed these three synthetic documents in a single index. The `service.name` field is a `keyword`, and `message` is a `text` field with the standard analyzer.

| `_id` | `service.name` | `message` |
| --- | --- | --- |
| A | payment | request handled |
| B | cart | payment failed |
| C | payment | payment failed |

In both runs, `WHERE MATCH(message, "payment")` found B and C. **Replacing** it with `WHERE service.name == "payment"` returned A and C. The count stayed at two. A routine request (A) replaced the failure logged by `cart` (B). If you want every log from the payment service, A and C are correct.

What if you **add** the service filter? In the December 27 local checks we indexed the same three documents and requested the IDs and count separately at each step. Replacing the condition again changed B and C to A and C. Restoring it brought back B and C.

- **Search the message.** B and C matched. Adding the service filter left only C. Removing it brought back B and C.
- **Search the combined column as in row 4 of the timing table.** All three matched because A includes `payment` in the service name. Filtering by service first, as in row 7, left A and C. Removing the filter restored all three.

When you [search multiple indices](https://www.elastic.co/docs/reference/query-languages/esql/commands/from), even matching IDs can hide a change in results. We indexed two documents on one cluster with default routing, mapping `message` as `text` and `service.name` as `keyword`. Both have `_id` set to `42`.

- In `logs-a`, the `cart` service logged `payment failed`.
- In `logs-b`, the `payment` service logged `request handled`.

Which document do you expect each query to return? Keep the [index name and document ID](https://www.elastic.co/docs/reference/query-languages/esql/esql-metadata-fields) before aggregating. Compare the following query with a second one that changes only the filter to `WHERE service.name == "payment"`.

```sql
FROM logs-a,logs-b METADATA _index, _id
| WHERE MATCH(message, "payment")
| KEEP _index, _id
```

[We ran the queries on two independent Elasticsearch 9.6.0 Trial nodes](https://github.com/Munsik/engineering-notes/tree/e1a0c2ebab12df489f5a86caf045e8208e8ce30e/labs/editorial-103/index-and-filter). Each query returned `42` once in both runs. Switching back to the original query brought back `logs-a` each time. The service filter drops `(logs-a, 42)` and adds `(logs-b, 42)`. Keep the message search if you need payment failures logged by other services. If you only need logs from the payment service, `(logs-b, 42)` is the correct result. With [custom routing](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field), different shards of the same index can hold documents with the same ID. Check that IDs are unique within each index before relying on the pair.

The [ES|QL REST API](https://www.elastic.co/docs/reference/query-languages/esql/esql-rest) describes `documents_found` as a rough measure of effort. Row 1 in the timing table reports 1 while counting 25,000. Check for [partial responses](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query) and [row limits](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) separately. Even when `is_partial` is `false`, a query without `LIMIT` returns at most 1,000 rows by default.

Of the 560 local HTTP records from December 27, 380 are ES|QL requests. All set `allow_partial_results=false`. The 368 successes reported `is_partial=false`. The other 12 were expected HTTP 400 responses for command placement. The default 1,000-row limit triggered warnings on 160 responses, including 156 single-row aggregates and four of those rejections. The warning alone cannot establish truncation.

Freeze the input and time window. Stop if either response is partial. If either document list reaches the limit, split the time window into nonoverlapping intervals small enough for both queries to stay below the limit. Comparing just the two results will miss any required document absent from both. For each interval, check both results against the expected list. Record missing and extra rows per document and flag documents with missing field values. Return to the [key takeaway](#key-takeaway).

The zero count in row 2 comes from 9.6.0. [`CONCAT` returns a `keyword`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/string-functions/concat), and the full value `request handled payment` differs from `payment`.

**Why the search returned zero on ECH 9.5.5 remains unverified**

In [experiment H on ECH 9.5.5](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/results/exp_h.json), `pool` matched one document on `message` and none on `m = CONCAT(message, " ", svc)`. The archive lacks the full-value and `TO_TEXT` checks in the [script](https://github.com/Munsik/engineering-notes/blob/e2c89ed66e631149f5878e0abb0ee487c9487f3d/labs/search/esql/run.py#L166-L180).

On local 9.5.7 and 9.6.0 we used one document with `connection pool exhausted` in `message` and `a` in `svc`. Searching for `pool` matched the indexed message and missed the combined `keyword`. The full value `connection pool exhausted a` matched. After we converted the combined column with `TO_TEXT`, `pool` matched and `absent` missed. Searching the combined `keyword` for `pool` again gave zero. These checks cannot recover the two missing ECH results.

[Runtime search in 9.5](https://www.elastic.co/docs/reference/query-languages/esql/esql-runtime-search) supports only `MATCH` and `:`. Indexed field position restrictions apply. Runtime search accepts no options, uses the standard analyzer for `text` and contributes nothing to `_score`.

In 9.6, `MATCH_PHRASE` and `MATCH` can search computed columns. On a `text` expression, `MATCH` accepts options such as `operator` and `fuzziness`. You can search an expression after `STATS`, `LIMIT` or `FORK`. Search after `FUSE` is unsupported. `TO_TEXT` defaults to the `standard` analyzer.

With `METADATA _score`, runtime `MATCH` on a `text` expression adds `boost` (default 1.0) for each matching query term, including repetitions. `MATCH_PHRASE` adds the boost once per matching row. After `FORK` or a `FROM` with subqueries, a runtime search only filters rows unless it can run inside the branches.

Only comments on the [console requests](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/03-esql-runtime-search-96.console) record the December 14 ECH 9.6.0 results. In a [separate local rerun](https://github.com/Munsik/engineering-notes/tree/6ae484a397009ebaa9c7ce9e75d103f4b0e76d14/labs/search/esql/rerun-local) on December 27 we ran the 17 requests twice on each of two fresh 9.6.0 nodes. Each round had 13 successes and four HTTP 400 responses. The local results below matched the comments. The document held `connection pool exhausted` in `message` (`text`) and `a` in `svc` (`keyword`). The license records for this rerun are empty.

| Query | Result |
| --- | --- |
| `STATS c = COUNT(*) BY message \| WHERE MATCH(message, "pool")` | Error. A match on an indexed field cannot come after `STATS` |
| `STATS c = COUNT(*) BY svc, m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 row |
| `LIMIT 5 \| WHERE MATCH(message, "pool")` | Error |
| `LIMIT 5 \| EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 |
| `EVAL m = CONCAT(message, " ", svc) \| WHERE MATCH(m, "pool")` | 0 |
| `EVAL m = TO_TEXT(CONCAT(message, " ", svc)) \| WHERE MATCH(m, "pool")` | 1 |

On the computed `text` column, `MATCH_PHRASE` matched `pool exhausted` but missed the reversed phrase. `MATCH` found `pool missing` with the default OR and missed it with AND. A search for `pol` matched with `fuzziness: 1`. The score for `pool exhausted pool` was 3.0.

The console example for `english` appends `Pools` to a message that already contains `pool`, which can mask the effect of stemming. Applying `TO_TEXT(message, {"analyzer":"english"})` to the original `text` field returned HTTP 400. In a separate check on the literal `Pools`, searching for `pool` gave zero with both `standard` and `english` in both rounds on each node.

In the December 27 Basic checks, **only the two 9.6.0 nodes** received a document with `Pools` in `title` and `available` in `description`. For `Pools` the [Analyze API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze) returned `pools` with `standard` and `pool` with `english`. We set the analyzer on `TO_TEXT` for each expression, then searched the converted column with `MATCH` separately for the singular and plural.

| Input to `TO_TEXT` | Matches for `pool` / `pools` with `standard` | Matches for `pool` / `pools` with `english` |
| --- | --- | --- |
| `"Pools"` | 0 / 1 | 0 / 1 |
| `CONCAT(title, " ", description)` | 0 / 1 | 1 / 1 |
| `CONCAT(title, "")` | 0 / 1 | 1 / 1 |

The first and third expressions produced the same string, yet the singular search differed with `english`. Test the expression you plan to use. A literal or token list alone cannot predict the result for a field expression. The internal cause remains open.

Grouping by the indexed `message` field keeps its identity. So does applying `TO_TEXT` to a field already mapped as `text`. Position restrictions still apply. To calculate a score in `EVAL`, see [SCORE()](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/score) (preview since 9.3).

For frequent searches on the same combination, test a separate field populated at ingest. Compare indexing cost, latency and matches.

## Finding text: LIKE versus search functions

The three conditions in [earlier experiment A](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_a.json) gave equal counts within each index, but the indices differed in size. On December 27 we indexed the same six messages under both mappings. They were a `connection pool exhausted`, b `exhausted pool`, c `POOL exhausted now`, d `pool almost exhausted`, e `pool healthy` and f `request handled`.

| `message` mapping | `LIKE "*pool exhausted*"` | `MATCH` with both terms (AND) | `MATCH_PHRASE` | Restored `LIKE` |
| --- | --- | --- | --- | --- |
| `match_only_text` | a | a b c d | a c | a |
| `text` | a | a b c d | a c | a |

- `LIKE` tests a string pattern, `MATCH` with AND requires both terms, and `MATCH_PHRASE` checks a phrase. With standard analysis, only AND would match `exhausted pool` here. [Since 8.18 and 9.0](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance), Lucene can handle `LIKE`, though leading wildcards can still be costly.
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text) lacks positions, so phrase verification reads `_source`. The table shows matching IDs. Measure costs separately for the two mappings. See [02](../02-query-dsl/#where-the-mapping-changes-search) for mapping comparisons.

## Lucene pushdown

With [Lucene pushdown](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#filter-early-with-where), Lucene applies supported `WHERE` predicates during search, reducing the rows passed to later operators. Pushdown changes where an existing condition runs. Row 7 of the timing table adds a new condition that narrows the scope of the search.

Compare plans with `profile: true`. Even when `LuceneSourceOperator` appears, a separate `FilterOperator` can still evaluate some conditions after reading rows.

```console
# Compare the original field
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

[Earlier experiment B](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_b.json) preserved part of each plan. On December 27 a separate set of documents a through e had service names `payment`, `Payment`, `payroll`, `cart` and `payment` in that order. We fetched IDs separately. The table shows selected entries from `profile.drivers[].operators[].operator` for counts using the same conditions. Counts with and without profiling matched the number of IDs.

| Condition | Selected operators for the count | Matching IDs |
| --- | --- | --- |
| `service.name == "payment"` | `LuceneCountOperator` | a e |
| `log.level IN ("ERROR", "WARN")` | `LuceneCountOperator` | a c d |
| `http.response.status_code >= 500` | `LuceneCountOperator` | a c |
| `CIDR_MATCH(host.ip, "10.0.0.0/25")` | `LuceneCountOperator` | a b |
| `service.name LIKE "pay*"` | `LuceneCountOperator` | a c e |
| `TO_LOWER(service.name) == "payment"` | `LuceneCountOperator` | a b e |
| `EVAL s = CONCAT(service.name, "") \| WHERE s == "payment"` | `LuceneSourceOperator` + `ValuesSourceReaderOperator` + `EvalOperator` + `FilterOperator` | a e |

Treat the document count in Discover as a clue. If it differs sharply from the aggregate, inspect the plan for a later filter.

A smaller document count alone cannot establish which query is faster. In the local counts, switching to `CONCAT` kept IDs a and e but exposed calculation and filtering steps. Restoring direct equality brought back `LuceneCountOperator` with the same IDs. Check the actual plan on your data and version.
`TO_LOWER` also showed `LuceneCountOperator`. Removing the function drops b, whose service is `Payment`. The shared operator name alone cannot justify that change.

## How text fields behave

Without search functions, a `text` field behaves like `keyword`. Comparisons are case sensitive and need the whole string to match ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).
The December 27 check for F used the six messages above. Default dynamic mapping gave both `message` and `host.name` the type `text` with a `.keyword` subfield. Document a had the host name `host-00007`.

| Condition | Matching IDs |
| --- | --- |
| `message == "pool exhausted"` | None |
| `message == "connection pool exhausted"` | a |
| `MATCH(message, "pool exhausted", {"operator":"AND"})` | a b c d |
| `host.name == "HOST-00007"` | None |
| `host.name == "host-00007"` | a |

The [planner](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#prefer-fields-backed-by-doc-values) can use doc values from a subfield that preserves the original value. [Default dynamic mapping](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/keyword) sets `ignore_above: 256` on `.keyword`. Reading the original `text` value then requires `_source`. Querying `.keyword` directly can miss values longer than 256 characters. See [04](../04-korean-analysis/#nori-fields-in-esql) for Korean analysis.

## Official anti-patterns, measured

The [performance guide](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance#common-anti-patterns) identifies broad time ranges, missing filters and unnecessary columns as common sources of latency.

### KEEP and LIMIT

The December 27 checks for C, D and E used 87 synthetic documents. On November 29, 2026, the window from 10:00 UTC up to but excluding 14:00 held 85 documents, including 81 errors. Two more errors fell 1 ms before the start and exactly at the end. C sorted errors in the window by `@timestamp` descending, then `row_key` ascending. Each version column gives JSON bytes for the two runs.

| Selection | Columns | Rows | 9.5.7 | 9.6.0 |
| --- | --- | --- | --- | --- |
| All, `LIMIT 10` | 6 | 10 | 1,402 / 1,402 | 1,449 / 1,449 |
| `KEEP`, `LIMIT 10` | 4 | 10 | 1,030 / 1,030 | 1,076 / 1,075 |
| `KEEP`, `LIMIT 5` | 4 | 5 | 748 / 748 | 793 / 795 |
| `KEEP`, restored `LIMIT 10` | 4 | 10 | 1,029 / 1,030 | 1,076 / 1,075 |

As in [earlier experiment C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_c.json), we counted UTF-8 bytes after Python’s `json.dumps` reserialized the entire response, including metadata. Wire size remains unknown. For the first two selections and the restored limit, row keys `h13-11` through `h13-02` had identical timestamps, hosts and log levels. Compare the first two as equivalent work only if the caller needs just those four columns. A limit of five stops at `h13-07`. Stop the comparison if the view needs ten rows.

For ordinary `FROM` queries, the [default result size and upper limit](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) are 1,000 and 10,000 rows. `TS` and `PROMQL` have separate settings. [Two isolated runs on 9.6.0](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md) ([Korean procedure](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.ko.md)) each returned 10,000 of 10,003 requested rows in sorted order. Raising only the upper limit to 10,003 returned all 10,003 when explicitly requested. Omitting `LIMIT` still returned 1,000.

On the same input, `LIMIT 5 | STATS total = COUNT(*)` and `STATS total = COUNT(*) | LIMIT 5` each returned one row. The first counted 5 and the second counted 10,003 in both runs. **Stop the timing comparison if the aggregate differs, even when the row counts agree.** Production latency remains unknown.

### Conditional aggregation: CASE versus per-aggregation WHERE

```sql
FROM lab-logs
| WHERE @timestamp > NOW() - 4 hours
| STATS total = COUNT(*),
        errors = COUNT(*) WHERE log.level == "ERROR",
        warns = COUNT(*) WHERE log.level == "WARN"
  BY service.name
```

[Earlier experiment D](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_d.json) on 9.5.7 recorded the median server time (`took`) for ten calls per variant in each of two rounds. The medians were 193 / 121 ms for `CASE` with `SUM` and 111.5 / 84 ms for per-aggregation `WHERE`. Only the `auth` group was saved. Both variants counted 125,099 events, 7,589 errors and 15,078 warnings in that group. The timings alone cannot establish that all groups matched.

On December 27 we replaced the relative time above with the fixed window from C and checked all 85 IDs. We compared `CASE` with `SUM`, per-aggregation `WHERE` and the original combination again. The totals, errors and warnings agreed for every service. They were 2, 0 and 0 for `auth`, 38, 37 and 1 for `cart`, and 45, 44 and 1 for `payment`.

[Two single-node 9.6.0 trial runs](https://github.com/Munsik/engineering-notes/tree/7a268fe8be8a352391ad1cf95bbfe08c18ed358a/labs/editorial-103/reconciliation) used codes 500, 503 and 200 plus one document without a code. Without grouping, both expressions counted two codes at or above 500. Both gave zero when only 200 remained or only the document without a code remained. Filtering for 404 left no input. Then `SUM(CASE(...))` returned `null` and conditional `COUNT(*)` returned zero.

Show total rows and rows with a code on the alert. If a service disappears from a grouped result, check the expected service list and last ingestion time.

### DISSECT versus GROK

[Earlier experiment G](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_g.json) on 9.5.7 recorded eight calls per parser in each of two rounds. Median `took` was 1,764 / 1,714.5 ms for `DISSECT` and 1,891.5 / 2,141 ms for `GROK`. These times include field access. Each saved count was 12,536 rows with a non-null status. The counts cannot tell us whether the extracted values matched.

On December 27 we used four separate `payment` logs in the same window. For two messages, `DISSECT` and `GROK` both extracted the method, path, status, duration in milliseconds and user as `GET /p 200 31 uma` and `POST /cart 503 7 jin`.

When only the first status changed to `BAD`, `DISSECT` kept the string. Our `GROK` pattern required a numeric status, so all five fields were `null`. For the fourth message, outside both patterns, all five fields were `null` in both cases. Counts of rows with a status were three, two and three for `DISSECT`, `GROK` and `DISSECT` again. Check the formats and values you need before choosing.

### Comparing the top ten groups with Query DSL

[Earlier experiment E](https://github.com/Munsik/engineering-notes/blob/main/labs/search/esql/results/exp_e.json) kept only first place. DSL used `gte` at the start and ES|QL used `>`. On December 27 we compared all error IDs and the top ten host groups on a single shard. Both queries sorted by count descending and broke ties by host name ascending. DSL and ES|QL agreed on the IDs, hosts and counts at every rank for each window.

| Time window | All errors | Tenth place | Errors outside top ten |
| --- | --- | --- | --- |
| Include start, exclude end | 81 | `h03` with 3 | 6 |
| Exclude both | 80 | `h04` with 3 | 5 |
| Include both | 82 | `h03` with 3 | 7 |
| Restore inclusive start, exclusive end | 81 | `h03` with 3 | 6 |

Excluding `h03-00` at the start broke the tie for tenth place. Including the event at the end changed the input set while leaving the entire top ten unchanged. [Terms counts](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) can be approximate across shards. Only the DSL requests here specified `request_cache=false`. Align the [request cache](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/shard-request-cache) conditions before comparing timings.

### Other official recommendations

- A broad pattern such as `FROM *` spends a long time just resolving mappings. Use only the patterns you need.
- Grouping by a high-cardinality field can consume enough memory to trip a circuit breaker. Group timestamps with `DATE_TRUNC` or `BUCKET`.
- Filter before `LOOKUP JOIN`, and keep the lookup index small.
- Use `TS` for time series aggregation functions on time series indices (GA in 9.4).
- Consider [approximate STATS](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-approximation) for exploratory dashboards that tolerate error (preview in 9.4, GA in 9.5). Self-managed and ECH deployments need an Enterprise subscription for it. Use exact counts for alerts that require them.

## Log analysis queries

These are shapes that come up again and again in log analysis. Each puts the time range and `WHERE` first and keeps only the columns it needs. In the Discover ES|QL editor, paste only what is inside `query`.

### Error rate per service

If the 15-minute window closes at 10:15, include 10:00 and leave 10:15 for the next window. A lower bound alone would also count an error stamped 10:16 by a server whose clock runs fast. All six examples below exclude the end time. To compare two queries, replace every `NOW()` with the same fixed timestamp and check late arrivals separately.

In [two runs with synthetic logs](https://github.com/Munsik/engineering-notes/tree/7d1aadec8d643ef0941cca76a15b4ff3a19f7264/labs/editorial-103/partial-results) on Elasticsearch 9.6.0 Trial, we fixed the window at 00:00 UTC up to but excluding 00:15 and counted all rows together. The one INFO row failed to index, leaving one error in one row with the exclusive upper bound and three errors in three rows with a lower bound alone. After we restored the INFO row, a lower bound alone counted three errors in four rows, including errors at 00:15:00 and 00:15:01. The exclusive upper bound gave one error in two rows.

For each service, the query reports the percentage of log rows marked `ERROR` in the last 15 minutes. Suppose the two rows in the window after recovery came from the same service. Applying the filter only to the `errors` count gives 1/2. Moving that filter before `STATS` also removes the INFO row from the denominator, giving 1/1.

The two rows could belong to one request or two. To calculate the request failure rate, determine the final outcome for each request ID and divide the number of failed requests by the total number of requests.

```console
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE @timestamp >= NOW() - 15 minutes AND @timestamp < NOW()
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
| WHERE @timestamp >= NOW() - 3 hours AND @timestamp < NOW() AND log.level == "ERROR"
| STATS errors = COUNT(*) BY bucket = BUCKET(@timestamp, 5 minutes)
| SORT bucket
```

### Grouping similar messages

[CATEGORIZE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/grouping-functions/categorize) groups similarly formatted messages (GA in 9.1, requires Platinum). Use it only once and as the first grouping key.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
| STATS c = COUNT(*) BY pattern = CATEGORIZE(message)
| SORT c DESC
| LIMIT 10
```

For example, if `connection pool exhausted` recurs, inspect representative messages alongside the group counts. Different causes can produce the same message pattern.

### Adding a group value while keeping rows

The percentage divides each host’s error rows by all error rows for its service. `INLINE STATS` (GA in 9.3) adds the service total to each row. Check request volume before treating a high share as a fault.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
| STATS host_errors = COUNT(*) BY service.name, host.name
| INLINE STATS service_errors = SUM(host_errors) BY service.name
| EVAL share = ROUND(host_errors * 100.0 / service_errors, 1)
| SORT share DESC
| LIMIT 10
```

### Extracting a value from the message and computing percentiles

Filter with `MATCH` before parsing. [PERCENTILE](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/aggregation-functions/percentile) gives the 50th and 95th percentiles of parsed durations in milliseconds by HTTP method. A rising p95 warrants a look at slow paths. These percentiles are estimates.

In each group, `n` counts rows that passed `MATCH`. Compare it with the number that yielded a numeric duration (`parsed`). If only slow requests switch to a format the parser misses, p95 can fall. When the counts differ, inspect the original messages for the missing durations first. Even if the counts agree, check the messages before filtering. A log that no longer contains `completed` can disappear from both counts.

```sql
FROM lab-logs
| WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND service.name == "payment" AND MATCH(message, "completed")
| DISSECT message "%{verb} %{path} completed status=%{status} duration=%{duration}ms user=%{user}"
| EVAL duration_ms = TO_LONG(duration)
| STATS p50 = PERCENTILE(duration_ms, 50), p95 = PERCENTILE(duration_ms, 95), n = COUNT(*), parsed = COUNT(duration_ms) BY verb
```

### Adding the owning team

[LOOKUP JOIN](https://www.elastic.co/docs/reference/query-languages/esql/commands/lookup-join) (GA in 9.1) adds columns from an index with `index.mode: lookup`. Here the join follows aggregation by service. Run the load request once in a clean lab.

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
    | WHERE @timestamp >= NOW() - 1 hour AND @timestamp < NOW() AND log.level == "ERROR"
    | STATS errors = COUNT(*) BY service.name
    | LOOKUP JOIN lab-service-owners ON service.name
    | SORT errors DESC
    | KEEP service.name, team, oncall, errors
  """
}
```

An unmatched service keeps its row with `null` in `team` and `oncall`. Check for missing or multivalued keys before assuming the service has no owner. Two matches repeat the error count on two rows and can inflate a later sum.

## Finding slow queries

| Tool | Status and reference | Use |
| --- | --- | --- |
| Inspect in Discover and dashboards | [Performance guide](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance) | Check the submitted query and server `took`. Do not infer rendering time from the displayed request time. |
| `profile: true` | Unstable response format | Inspect operator times and filter placement |
| [Query activity](https://www.elastic.co/docs/deploy-manage/monitor/query-activity) | Preview since 9.4 | Viewing requires cluster `monitor` and Kibana Query activity read access. Requesting cancellation requires cluster `manage` and Query activity all access. |
| [Query logging](https://www.elastic.co/docs/deploy-manage/monitor/logging-configuration/query-logs) | Preview in 9.4, GA in 9.6 | Off by default. When enabled, it writes requests that meet the duration threshold to `*_querylog.json` on the coordinating node. Configure shipping to a data stream separately. The earlier [ES\|QL file log](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-log) went GA in 9.1. |

Query logging supersedes the earlier log. Asynchronous logging can drop entries under load. Check the expected request count against a separate record.

For a slow request, save the query, time range, number of documents processed, server `took` and Kibana request duration together. If a query is still running, identify its owner and purpose in Query activity before deciding whether to cancel it.

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If a faster query returns fewer rows, reject it as a speedup for the same task.**

If you need payment failures logged by other services, keep those services in scope. Searching messages for `payment` finds failures B from `cart` and C from `payment`. Adding a filter for the `payment` service drops B and leaves only C. Replacing the message search with that filter returns routine request A and failure C. The count is still two, yet a required failure is missing.

List the logs to include and exclude. Freeze the input and time window. On a single cluster with default routing, compare counts for each `(_index, _id)` with that list before aggregating. Stop if either response is partial or either list reaches the row limit. Compare plans and timings only when both results match the expected list and agree on returned rows and aggregates.

</aside>

| Situation | Recommendation |
| --- | --- |
| Finding words in text | Use `MATCH` for terms and `MATCH_PHRASE` for a phrase |
| Relevance order needed | `FROM ... METADATA _score` with `SORT _score DESC` |
| Comparing a `text` field with `==` | Check `.keyword` length limits for exact values. Use `MATCH` for terms |
| Filtering a computed column | Use an earlier filter on the original field only if the same documents match the same number of times |
| Conditional aggregation | For a zero on empty input, consider conditional `COUNT(*)` and show total rows too |
| Results returned to Kibana or an API | Only the columns you need with `KEEP`, and only as many rows as you need with `LIMIT` |
| Repeated top N requests | Compare time boundaries, ties, group counts and cache eligibility |
| Not sure whether a query is slow | Check where `FilterOperator` and `ValuesSourceReaderOperator` appear in `profile: true` |

Record both queries, the fixed time window, missing and extra rows per document, aggregates, round times and any reason to defer the change. If results agree and latency persists, [check search load and node health](../../operations/05-slow-cluster/).

## References

- [Optimize ES|QL query performance](https://www.elastic.co/docs/reference/query-languages/esql/esql-query-performance)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [ES|QL commands](https://www.elastic.co/docs/reference/query-languages/esql/esql-commands)
- [match_only_text](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/match-only-text)
- [Tune for search speed](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
