---
title: "Choosing between Query DSL, ES|QL, KQL and other Elastic query languages"
description: "Choose a language the target API or UI supports. Compare matching IDs over the same time window to catch differences between word searches and whole-value comparisons."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 01. Choosing a query language
  order: 1
tags: [search]
measuredVersions: ["9.5.7", "9.6.0"]
lastReviewed: '2026-12-28'
---

Discover shows two payment errors. The application also shows two errors. You open yesterday’s and today’s logs and find an order error from yesterday in place of today’s payment error. Where would you look if the document IDs also matched?

If the application needs sorting and highlighting, you can keep the Kibana Query Language (KQL) filter from Discover inside a Query DSL request to `_search`. For a table of error counts by service, apply the filter in ES|QL before you aggregate. In either case, use the source logs to decide which documents need attention and compare that list with the results before aggregation.

:::note[Scope]
- The examples use Elasticsearch and Kibana 9.5.x. We identify results from [Elastic Stack 9.6.0](https://www.elastic.co/docs/release-notes) separately. We checked the documentation and subscription tables on December 25, 2026.
- The [counts for seven expressions](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/query-languages) come from one run on a local Elasticsearch 9.5.7 node (1 vCPU, 1 GB JVM heap, Basic, security disabled). Two separate 9.6.0 runs recorded sequence numbers for the same filters.
- Load the sample data into `lab-logs` before running the [Dev Tools examples](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console/01-query-languages.console).
- Before switching queries, identify the target documents in the source and decide how often each should appear. We use results from self-managed 9.6.0 to illustrate this check. The [self-managed subscription table](https://www.elastic.co/subscriptions) includes the SQL API in Basic and lists JDBC and ODBC clients separately under paid tiers.
:::

[Key takeaway](#key-takeaway)

## Seven languages

The official documentation lists seven query languages ([Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)).

| Language | Where it runs | Result | Good at | Cannot do, or awkward |
| --- | --- | --- | --- | --- |
| Query DSL | `_search` API | Documents (hits) and aggregations | Relevance scoring, highlighting, pagination, aggregations, hybrid search combined with retrievers | JSON gets long, and reshaping results or joining another index is hard |
| ES\|QL | `_query` API, many Kibana screens | Table (columns and rows) | Filtering, computing, aggregating, `LOOKUP JOIN` and parsing in one piped query. Also has search functions and `_score` | For ordinary `FROM` queries, the defaults are 1,000 rows without `LIMIT` and a 10,000-row cap ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)) |
| PromQL | [PROMQL command](https://www.elastic.co/docs/reference/query-languages/esql/commands/promql) in ES\|QL | Table | Query metrics using Prometheus syntax | Requires time series indices and supports a subset of PromQL |
| EQL | `_eql/search` API | Events and sequences | Event order and missing events. The [timestamp field](https://www.elastic.co/docs/api/elasticsearch/operation/operation-eql-search) defaults to `@timestamp` | Aggregation and transformation |
| Elasticsearch SQL | `_sql` API, JDBC/ODBC | Table | Connect BI tools and inspect the generated Query DSL with `_sql/translate` | Check driver licensing |
| KQL | Kibana search bar, Query DSL `kql` query, ES\|QL `KQL()` | Filter | Writing field conditions briefly | Filters only. No aggregation, transformation or sorting ([KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql)) |
| Lucene query syntax | Kibana search bar, `query_string` query | Filter and score | Regular expressions, fuzzy, wildcards | [Lucene syntax in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax) cannot search `nested` objects or scripted fields |

To reuse a KQL expression in `_search`, pass it to the Query DSL [`kql` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query). In ES|QL, use [`KQL()`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/kql). Both features are generally available in Elastic Stack 9.1 and later. Passing options such as `case_insensitive` to the ES|QL `KQL()` function requires 9.3.0 or later. Start with the same indices, time range and additional filters you used in Discover.

For example, a bare `payment` in the DSL `kql` query can match other fields depending on the default search fields. Specify `service.name: "payment"` to restrict the search to that service. Both interfaces default to `case_insensitive: false`. With the option enabled, the DSL reference describes case-insensitive matching for field names and for terms in `keyword` and `text` fields. The ES|QL function reference specifies this behavior for `keyword` fields. Compare IDs before assuming the same behavior for field names or analyzed text.

In Discover, use the language menu next to the search bar to switch between KQL and [Lucene](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax). In [ES|QL mode](https://www.elastic.co/docs/explore-analyze/discover/try-esql), name the source in `FROM`. Check that it covers the same indices as the original data view.

## Choosing a language

Decide whether you need individual documents, a table of aggregates or a sequence of events.

```mermaid
flowchart TD
  A["Who uses the result?"] --> B{"A person narrowing down<br/>results in Kibana"}
  B -->|"Field conditions only"| KQL["KQL"]
  B -->|"Computing, aggregating, joining, parsing"| ESQL1["ES|QL"]
  A --> C{"An application search box<br/>relevance order, highlighting, pages"}
  C --> DSL["Query DSL and retrievers"]
  A --> D{"Event order or<br/>missing events"}
  D --> EQL["EQL"]
  A --> E{"Tabular analysis results<br/>dashboards, alerts, agent tools"}
  E --> ESQL2["ES|QL"]
  A --> F{"A BI tool connects<br/>over JDBC or ODBC"}
  F --> SQL["SQL"]
  A --> G{"Querying Prometheus metrics"}
  G --> PROMQL["PromQL (inside ES|QL)"]
```

- For an application that ranks documents by relevance, start with Query DSL. The `_search` request supports highlighting and `search_after` pagination.
- Consider ES|QL to calculate values from logs or security events, join other data and return a table.
- Start with KQL to narrow down documents in Kibana. If you need aggregates, use `WHERE KQL(...)` followed by `STATS` in ES|QL.
- Use Lucene syntax only when you really need regular expressions or fuzzy matching. A leading wildcard such as `*error` can require scanning many terms ([Operations 06](../../operations/06-expensive-queries/#risky-query-types)).
- If your BI tool requires a SQL driver, check the supported version and subscription.

Conditions about order are hard to write in other languages. "A WARN followed by an ERROR for the same user within 30 seconds" is a single EQL `sequence`. Events with the same value in the `by` field are grouped, and the sequence breaks once `maxspan` is exceeded ([EQL syntax](https://www.elastic.co/docs/reference/query-languages/eql/eql-syntax)).

```console
GET lab-logs/_eql/search
{
  "query": """
    sequence by user.name with maxspan=30s
      [any where log.level == "WARN"]
      [any where log.level == "ERROR"]
  """,
  "size": 3,
  "fields": ["user.name", "log.level", "service.name"]
}
```

## Measured: the same condition in each language

We searched 1 million synthetic logs on 9.5.7 for ERROR or WARN events from the `payment` service with a status code of at least 500. The seven expressions returned equal counts in [one recorded run](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/query-languages/results/result.json). The table establishes the counts for this input only.

| Method | Condition | Count |
| --- | --- | --- |
| Query DSL `bool.filter` | `term`, `terms`, `range` | 677 |
| Query DSL `kql` | `service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500` | 677 |
| Query DSL `query_string` | `service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500` | 677 |
| ES\|QL `WHERE` | `service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500` | 677 |
| ES\|QL `KQL()`, `QSTR()` | The KQL and Lucene strings above, unchanged | 677, 677 |
| SQL | `WHERE "service.name" = 'payment' AND ...` | 677 |

The table covers three Query DSL expressions, three ES|QL expressions and one SQL query. It does not test all seven languages. This record contains no document IDs. The `_sql/translate` example below converted the service name predicate alone to a `term` query. We did not verify the translation of all three conditions together.

In the EQL example above, `service.name` is a field to return. A WARN from the cart service followed by an ERROR from the payment service can qualify if both events belong to the same user and fall within 30 seconds. To restrict the sequence to payments, add `service.name == "payment"` to both event conditions. The recorded run used no service filter and requested only the username and log level. It requested up to 3 sequences and returned 3, leaving the total unknown.

In Dev Tools it looks like this. Note that the same KQL string goes into the `kql` query and into `KQL()` unchanged. Inside an ES|QL string, quotes are written as `\"`.

```console
# Query DSL bool.filter
GET lab-logs/_count
{
  "query": {
    "bool": {
      "filter": [
        { "term": { "service.name": "payment" } },
        { "terms": { "log.level": ["ERROR", "WARN"] } },
        { "range": { "http.response.status_code": { "gte": 500 } } }
      ]
    }
  }
}

# Query DSL kql
GET lab-logs/_count
{
  "query": {
    "kql": {
      "query": "service.name: \"payment\" and log.level: (\"ERROR\" or \"WARN\") and http.response.status_code >= 500"
    }
  }
}

# ES|QL WHERE
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500
    | STATS c = COUNT(*)
  """
}

# ES|QL KQL()
POST _query?format=txt
{
  "query": """
    FROM lab-logs
    | WHERE KQL("service.name: \"payment\" and log.level: (\"ERROR\" or \"WARN\") and http.response.status_code >= 500")
    | STATS c = COUNT(*)
  """
}

# See the Query DSL that SQL generates
POST _sql/translate
{
  "query": "SELECT \"host.name\" FROM \"lab-logs\" WHERE \"service.name\" = 'payment' LIMIT 5"
}
```

For a word search on a `text` field, check the operator first.
- Check which tokens the analyzer produces for that field.
- In ES|QL, `==` compares the entire string and is case sensitive. `LIKE` checks the full value against a pattern ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).

Test an existing KQL expression with `KQL()`. For a Query DSL `match` query, use [`MATCH(field, query)`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/match). The functions take different inputs. Check for missing and unexpected IDs as in [Search 03](../03-esql/#how-text-fields-behave).

Removing `http.response.status_code >= 500` from the `KQL()` example can admit payment WARN and ERROR events with lower status codes. Keep all three conditions in Discover and check the matching documents before applying `STATS`.

## Which language each feature accepts

Check where you plan to enter the condition. Even within an Elasticsearch query rule, the language you choose determines which inputs the rule accepts.

| Feature | Accepted languages | Source |
| --- | --- | --- |
| Discover | KQL, Lucene, ES\|QL | [KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql), [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Dashboard | Search bar: KQL by default. Panels: data view based or ES\|QL | [KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql), [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Elasticsearch query rule | Query DSL, ES\|QL, KQL, Lucene. Query DSL uses only `query`, `fields`, `_source` and `runtime_mappings` | [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) |
| Security detection rule | Custom query, threshold, indicator match and new terms take KQL or Lucene. Sequences use EQL rules, aggregation and transformation use ES\|QL rules | [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type), [Threshold](https://www.elastic.co/docs/solutions/security/detect-and-alert/threshold), [Indicator match](https://www.elastic.co/docs/solutions/security/detect-and-alert/indicator-match), [New terms](https://www.elastic.co/docs/solutions/security/detect-and-alert/new-terms) |
| Maps | ES\|QL layer | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Agent Builder | ES\|QL tools (queries with parameters) and index search tools (the agent decides how to search) | [ES\|QL tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/esql-tools), [Index search tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools) |
| Security Timeline | The main query bar takes KQL, the Correlation tab EQL, the ES\|QL tab ES\|QL | [Timeline](https://www.elastic.co/docs/solutions/security/investigate/timeline) |
| SLO (custom query and others) | The query filter that selects documents is KQL. The custom query examples for good and total queries also use KQL syntax | [Create an SLO](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-slo) |
| Workflows | `elasticsearch.search` (Query DSL), `elasticsearch.esql.query` (ES\|QL) | [Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch), [Step types](https://www.elastic.co/docs/explore-analyze/workflows/reference/step-types) |
| Transform | Query DSL in `source.query` | [Create transform API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-transform-put-transform) |
| ML anomaly detection datafeed | Query DSL | [Create datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) |
| Watcher | Query DSL in the search input. Unavailable on Serverless | [Watcher](https://www.elastic.co/docs/explore-analyze/alerting/watcher) |

Inspect saved dashboard and rule queries separately. An Elasticsearch query rule reads only the four DSL fields listed above. Pasting an entire `_search` request into the rule leaves `size` and `sort` unused.

The [self-managed subscription matrix](https://www.elastic.co/subscriptions) lists single-cluster ES|QL and the SQL API under Basic. Check where you plan to run the query. Basic excludes Watcher. The matrix lists SLOs and anomaly detection jobs under Platinum and Enterprise. Self-managed Platinum is for existing customers only. Elastic Workflows is listed under Enterprise. For Elastic Cloud Hosted, check your plan in the [cloud subscription matrix](https://www.elastic.co/subscriptions/cloud). Even if your ES|QL query runs on Basic, using it as a tool in [Agent Builder](https://www.elastic.co/docs/api/kibana/group/endpoint-agent-builder) on the Elastic Stack requires an Enterprise subscription.

Both Agent Builder tools in the table are generally available as of Elastic Stack 9.3. The Workflows step types reference lists general availability as of 9.4. Check the version for each step you use. After saving a rule, check that the [API key it uses for background tasks](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) can read the target indices.

In an [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query), the query type affects what triggers an alert. For KQL, Lucene or Query DSL, check the time window, threshold and number of documents sent to actions. For ES|QL, check whether the rule creates one alert for all matches or one per result row. One aggregated row can represent many documents.

## What changes when you move a condition

- **Row limits.** For an ordinary `FROM` query, the [defaults](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) are 1,000 rows without `LIMIT` and a cap of 10,000 with an explicit limit. The two settings can change independently. [Discover](https://www.elastic.co/docs/explore-analyze/discover/esql-results) displays query results and has separate export limits. Time-series aggregations have their own limits. In [two Elasticsearch 9.6.0 API runs](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md), `STATS total = COUNT(*) | LIMIT 5` counted all 10,003 input rows. Moving `LIMIT 5` before `STATS` reduced the count to 5. Both queries returned one row.
- **Scores.** Unless you request `METADATA _score`, ES|QL runs even `MATCH` as a plain filter. When you need relevance order, use `METADATA _score` together with `SORT _score DESC` ([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).
- **Time zone.** Check [Kibana’s `dateFormat:tz`](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana#esql-kibana-timezone) in Discover, dashboards and Maps. [Elasticsearch query rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query#rule-type-es-query-esql-timezone) ignore that setting. `SET time_zone` takes precedence. Otherwise the rule uses `esql.query.settings.time_zone` on Elastic Stack 9.6 and later clusters that have it configured, falling back to UTC. The example counts errors from 09:00 inclusive to 18:00 exclusive in Seoul. The lower bound is 15 minutes ago. There is no upper bound, so future timestamps can qualify.

  ```console
  POST _query?format=txt
  {
    "query": """
      SET time_zone = "Asia/Seoul";
      FROM lab-logs
      | WHERE @timestamp >= NOW() - 15 minutes AND log.level == "ERROR"
      | EVAL hour = DATE_EXTRACT("hour_of_day", @timestamp)
      | WHERE hour >= 9 AND hour < 18
      | STATS errors = COUNT(*) BY service.name
    """
  }
  ```

- **KQL and Lucene syntax.** To match status codes of 500 or higher, write `http.response.status_code >= 500` in [KQL](https://www.elastic.co/docs/reference/query-languages/kql) and `http.response.status_code:>=500` in [Query DSL’s `query_string`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-query-string-query). When combining `AND` and `OR` in `query_string`, use parentheses as in the log level filter above. For nested documents, use a Query DSL `nested` query.

<span id="do-equal-counts-mean-equal-documents"></span>

## Comparing document IDs at equal counts

We generated a million logs with seed 42 and added a source sequence field `seq` on local 9.6.0. We ran each of seven expressions twice on one index for payment WARN or ERROR events with status codes of at least 500. All three DSL queries, three ES|QL expressions and SQL returned 677 documents each time. The available records contain no advance criteria for this seven-expression comparison.

Each result contained 677 distinct `seq` values. The number of IDs present on just one side was zero throughout. We used 5,000 for `_search` size and ES|QL `LIMIT`. The SQL request set `fetch_size` to 5,000. The [script](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/language.py) checked that the SQL response had no cursor and saved sorted sequence numbers for each search. Those lists cannot tell us whether the original responses were partial or in what order the results arrived. Evaluate latency and ranking separately.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay) · [Shared lab guide](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [language1.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/language1.json) · [language2.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/language2.json)

All seven expressions could miss the same event. To check for that, we ran the [log generator](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/_datagen/loggen.py) twice with the same settings and selected qualifying IDs directly from the generated records. Each run yielded 455 events with status 500 and 222 with status 503. Those 677 IDs matched every saved list across both runs of the seven expressions. We did not query the original index again.

In a copy, we replaced the last ID, `998609`, with the first, `689`. The list still had 677 rows. Acting once per row would skip one event and process another twice. Check separately for missing and repeated IDs.

What gets lost when you save only IDs? The [comparison function](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/replay/language.py) keeps only the IDs from each response. It doesn't check for timeouts, shard failures or partial ES|QL results, and it stops before saving only when a SQL response includes a cursor. We can’t tell whether any of these conditions occurred in the original runs.

When you repeat the comparison, save the JSON responses alongside the IDs.

- For the [search API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), stop if `timed_out` is true or `_shards.failed` exceeds 0. Set `allow_partial_search_results=false` to fail the request on shard timeouts or failures.
- For the [ES|QL API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-esql-query), check `is_partial`. The [default behavior](https://www.elastic.co/docs/release-notes/elasticsearch/breaking-changes) allows results even if some shards fail. Use `POST /_query?allow_partial_results=false` for the comparison.
- If the [SQL response](https://www.elastic.co/docs/reference/query-languages/sql/sql-pagination) contains a `cursor`, use it to fetch the next page. Collect all rows until the response omits the cursor.

Even when every shard responds, `size` or `LIMIT` can leave IDs out. Hold off on switching until you have both full lists.

A refresh between `_search` requests can reorder hits across pages. For [pagination](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results), open a point in time (PIT) to preserve the index state and use absolute timestamps for both ends of the window. On each subsequent request, keep `query` and `sort` unchanged and use the latest PIT ID. Pass the last hit’s entire `sort` array to `search_after`, including the `_shard_doc` tiebreaker. Close the PIT with the latest ID when you finish. Check separately whether an ES|QL or SQL query saw the same data.

### When two daily indices reuse an ID

Consider the payment errors from the opening example. Suppose two fixed indices in one cluster use default routing. Each payment error document needs one investigation. Here are four sample records.

| Source index | Payment error `_id` | Order error `_id` to exclude |
| --- | --- | --- |
| Yesterday, `logs-23` | `a` | `b` |
| Today, `logs-24` | `b` | `c` |

Filtering both days for payment errors gives you `a` and `b`. Taking every error from yesterday also gives you `a` and `b`. The second list misses today’s `b` in `logs-24`. **Reject the second query even though the counts and IDs agree.**

In ES|QL, request [the index name and document ID](https://www.elastic.co/docs/reference/query-languages/esql/esql-metadata-fields) together. Suppose all four records are errors and `service.name` is a single-valued `keyword`. [Group by both fields](https://www.elastic.co/docs/reference/query-languages/esql/commands/stats-by) to count the rows for each document.

```esql
FROM logs-23, logs-24 METADATA _index, _id
| WHERE service.name == "payment"
| STATS occurrences = COUNT(*) BY _index, _id
```

Expect one occurrence each of `(logs-23, a)` and `(logs-24, b)`. Reversing their order leaves the investigation list unchanged. If the response is partial, retrieve the full results again even if you see both pairs.

We checked the source of each returned document using the [archived test records](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/README.md) ([Korean](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/README.ko.md)). Two fresh runs on self-managed Elasticsearch 9.6.0 Trial used the same four documents and changed only the ES|QL `WHERE` condition. Both responses had `is_partial` set to `false` in [run 1](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/run1.json) and [run 2](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/identity-and-restart/run2.json).

| Condition | Index and ID pairs returned once each | Compared with the target list |
| --- | --- | --- |
| `service.name == "payment"` | `(logs-23, a)`, `(logs-24, b)` | Both target documents |
| `_index == "logs-23"` | `(logs-23, a)`, `(logs-23, b)` | Misses today’s payment error and includes yesterday’s order error |

Using the second result would omit today’s payment error from the investigation. The synthetic documents contained only a service name. This test checked which documents the queries returned. It did not measure failures in a real service or completed investigations.

With [custom routing](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/mapping-routing-field), different shards of the same index can contain the same `_id`. In that case, use an event identifier you have verified is unique in the source. If several logs describe one payment and you investigate each payment once, group by payment ID.

We [stored two events on different shards of one index](https://github.com/Munsik/engineering-notes/tree/1aaa3fcef55c5059624b7f1fbbebec734dd389d3/labs/editorial-103/targets-and-routing). With `b` as the `_id` of both documents, Query DSL returned two hits, but ES|QL returned one row after `STATS BY _id`. A comparison index with IDs `b` and `c` yielded two rows. Grouping by the source event key preserved one row each for E1 and E2 in both indices. Both runs on self-managed Elasticsearch 9.6.0 Trial gave the same results.

If you want to exclude only tickets confirmed closed, what should happen to tickets with no status? We mapped `status` as a single-valued `keyword` without a `null_value` setting. Ticket a was `open`, b was `closed`, c had an explicit `null`, and d had no status field.

In [two runs on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/2b9ce1a90bc9a3abf7245aca332b30ca12f1b7fa/labs/editorial-103/drop-and-null), a Query DSL `must_not` clause excluding `closed` tickets kept a, c and d. In ES|QL, `WHERE status != "closed"` kept only a. Adding [`OR status IS NULL`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/operators) returned a, c and d in both runs. Include that condition if tickets with unknown status also need investigation. [Key takeaway](#key-takeaway)

## A document with two tags

An investigation needs every document with at least one red tag. The `keyword` field `tag` contains red for a, both red and blue for b, and only blue for c. Document d has no tag field. Which IDs should survive the filter?

We ran the [isolated test](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope) on two fresh installations of self-managed Elasticsearch 9.6.0 Basic. A Query DSL `term` query for red returned a and b both times. This ES|QL query returned only a. The [test plan](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/search-scope/plan.ko.md) identified both a and b as targets in advance. Switching to this query would miss b.

```esql
FROM items METADATA _id
| WHERE tag == "red"
| KEEP _id
| LIMIT 10
```

The comparison returns null for b because its field has [multiple values](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields). Adding [`MV_EXPAND tag`](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand) just before `WHERE` produced one row per value and returned a and b in both runs. Removing that step left only a again. If several values match, one document can contribute several rows. Record row counts and distinct document counts separately.

Now suppose both searches cover only documents with a single tag. If both return just a, the lists of IDs agree. Compare each list with the investigation targets, a and b, and you can see that both missed b. Using the old search as your answer key would hide that omission.

What if two tags on one document match? In a [separate test](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck), we replaced blue with rose on b and looked for tags starting with r. In both runs the Query DSL `prefix` query returned a and b once each. In ES|QL, `MV_EXPAND tag | WHERE tag LIKE "r*"` produced two rows for b. Since document IDs were unique in this test, adding `STATS BY _id` after the filter left one row each for a and b. Keep both rows for b if each matching tag needs its own action.

[Key takeaway](#key-takeaway)

## Decision guide

On two documents with a `keyword` field, Query DSL with an explicit match requirement and ES|QL both returned only ID `a` for team A. The comparison excludes analyzed text and KQL. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold off on switching queries if all you have is a matching count. Both searches can return two errors even when one misses today’s payment failure.**

As the search owner, first list the targets and required actions per target from the source logs. For one investigation per document in a single cluster with default routing, record the index and document ID together. If yesterday’s order error `(logs-23, b)` replaces today’s payment error `(logs-24, b)`, one record is missing and another is out of scope. Both IDs read `b`. With custom routing, use an event ID you’ve verified is unique in the source.

Keep the data and time window fixed. Compare each query’s results against the source list. If either result is incomplete, defer the switch and retrieve the full results. Treat the queries as equivalent for this investigation only if both match the expected targets and action counts. If only the old query fails, review the change separately as a fix.

</aside>

| Situation | Recommendation |
| --- | --- |
| A service with a search box (products, documents, customer support) | Query DSL. You need highlighting, pagination and retrievers |
| Analyzing logs or security events as tables | ES\|QL |
| Narrowing down quickly in Kibana | KQL. Reuse the same string in Query DSL `kql` and ES\|QL `KQL()` |
| Event order, missing events | EQL |
| Alerts that compute or aggregate | An Elasticsearch query rule with ES\|QL, or a Security ES\|QL rule. Check the time zone |
| Transform, datafeed, Watcher | Use Query DSL for the search condition |
| BI tool connections | SQL over JDBC/ODBC |
| Moving KQL to ES\|QL | Test `KQL()` and compare IDs with `MATCH` for word searches |

## References

- [Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)
- [KQL syntax reference](https://www.elastic.co/docs/reference/query-languages/kql)
- [KQL query (Query DSL)](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)
- [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type)
