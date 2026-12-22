---
title: "Choosing between Query DSL, ES|QL, KQL and other Elastic query languages"
description: "Choose a language the target API or UI supports. Compare matching IDs over the same time window to catch differences between word searches and whole-value comparisons."
translatedFrom: a796ec80d73d7aabc4b6227ecb89ad65fc902aef
sidebar:
  label: 01. Choosing a query language
  order: 1
---

A payment error appears in Discover but disappears in the application. Should you reuse the Kibana Query Language (KQL) filter or rebuild the search in Query DSL to control sorting and highlighting? Start by listing the log IDs that both searches must find.

:::note[Scope]
- The examples target Elasticsearch and Kibana 9.5.x. We label the 9.6.0 results separately. We checked the documentation on December 21, 2026, and revisited row limits and multivalued fields on December 22.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1 GB JVM heap, Basic license, security off). Test code and results are in [`labs/search/query-languages/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-languages).
- Load the sample data into `lab-logs` before running the [Dev Tools examples](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/01-query-languages.console).
- On self-managed 9.6.0, we compared IDs for seven expressions in two runs. The [self-managed subscription table](https://www.elastic.co/subscriptions) includes the SQL API in Basic and lists JDBC and ODBC clients separately under paid tiers.
:::

[Key takeaway](#key-takeaway)

## Seven languages

The official documentation lists seven query languages ([Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)).

| Language | Where it runs | Result | Good at | Cannot do, or awkward |
| --- | --- | --- | --- | --- |
| Query DSL | `_search` API | Documents (hits) and aggregations | Relevance scoring, highlighting, pagination, aggregations, hybrid search combined with retrievers | JSON gets long, and reshaping results or joining another index is hard |
| ES\|QL | `_query` API, many Kibana screens | Table (columns and rows) | Filtering, computing, aggregating, `LOOKUP JOIN` and parsing in one piped query. Also has search functions and `_score` | For ordinary `FROM` queries, the defaults are 1,000 rows without `LIMIT` and a 10,000-row cap ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)) |
| PromQL | [PROMQL command](https://www.elastic.co/docs/reference/query-languages/esql/commands/promql) in ES\|QL | Table | Query metrics using Prometheus syntax | Requires time series indices |
| EQL | `_eql/search` API | Events and sequences | Event order and missing events. The [timestamp field](https://www.elastic.co/docs/api/elasticsearch/operation/operation-eql-search) defaults to `@timestamp` | Aggregation and transformation |
| Elasticsearch SQL | `_sql` API, JDBC/ODBC | Table | Connect BI tools and inspect the generated Query DSL with `_sql/translate` | Check driver licensing |
| KQL | Kibana search bar, Query DSL `kql` query, ES\|QL `KQL()` | Filter | Writing field conditions briefly | Filters only. No aggregation, transformation or sorting ([KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql)) |
| Lucene query syntax | Kibana search bar, `query_string` query | Filter and score | Regular expressions, fuzzy, wildcards | Cannot search nested objects or scripted fields ([Lucene query syntax](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax)). Syntax errors are easy to make |

To reuse KQL in `_search`, pass the expression to the Query DSL [`kql` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query). Its `case_insensitive` option defaults to `false`. Omitting a field name can broaden the search. In ES|QL, pass the expression to [`KQL()`](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions/kql). In both cases, match the original time range and any additional filters in the UI.

![The language menu in the Discover search bar. KQL and Lucene are picked on the same screen, and "Query in ES|QL" at the top right switches to the ES|QL editor.](../../../../assets/search/discover-language-switch.jpg)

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

- For a service where users type a search term and see results in relevance order, Query DSL is the default. Highlighting, `search_after` pagination, search templates and retriever combinations all live in `_search`.
- Analyzing logs and security events as tables, or passing results to dashboards, alerts or Agent Builder tools, starts with ES|QL. Filtering, computing, aggregating and joining run in one query, and the result is a table that is easy to hand to the next step.
- Keep KQL for narrowing down results on screen. When a saved, long-lived condition needs computation or aggregation, move it to ES|QL.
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

We searched 1 million synthetic logs on 9.5.7 for ERROR or WARN events from the `payment` service with a status code of at least 500. The seven expressions returned equal counts in [one recorded run](https://github.com/Munsik/engineering-notes/blob/main/labs/search/query-languages/results/result.json).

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

![Using the KQL function in Discover’s ES|QL editor](../../../../assets/search/discover-esql-kql-function.jpg)

## Which language each feature accepts

To reuse one condition across features, you need to know which language each feature accepts.

| Feature | Accepted languages | Source |
| --- | --- | --- |
| Discover | KQL, Lucene, ES\|QL | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Dashboard | Search bar: KQL, Lucene. Panels: data view based or ES\|QL | Same page |
| Elasticsearch query rule | Query DSL, ES\|QL, KQL, Lucene. Query DSL uses only `query`, `fields`, `_source` and `runtime_mappings` | [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) |
| Security detection rule | Custom query, threshold, indicator match and new terms take KQL or Lucene. Sequences use EQL rules, aggregation and transformation use ES\|QL rules | [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type) |
| Maps | ES\|QL layer | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Agent Builder | ES\|QL tools (queries with parameters) and index search tools (the agent decides how to search) | [ES\|QL tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/esql-tools), [Index search tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools) |
| Security Timeline | The main query bar takes KQL, the Correlation tab EQL, the ES\|QL tab ES\|QL | [Timeline](https://www.elastic.co/docs/solutions/security/investigate/timeline) |
| SLO (custom query and others) | Good events, total events and the target documents are KQL filters | [Create an SLO](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-slo) |
| Workflows | `elasticsearch.search` (Query DSL), `elasticsearch.esql.query` (ES\|QL) | [Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch), [Step types](https://www.elastic.co/docs/explore-analyze/workflows/reference/step-types) |
| Transform | Query DSL in `source.query` | [Create transform API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-transform-put-transform) |
| ML anomaly detection datafeed | Query DSL | [Create datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) |
| Watcher | Query DSL in the search input | [Watcher](https://www.elastic.co/docs/explore-analyze/alerting/watcher) |

When changing a condition, inspect the queries saved in dashboard panels and rules separately. The rule editor below asks you to choose the query type first. Check licensing and execution privileges for each feature.

![Creating an Elasticsearch query rule. One rule type offers KQL or Lucene, Query DSL and ES|QL.](../../../../assets/search/es-query-rule-query-type.jpg)

## What changes when you move a condition

- **Row limits.** For an ordinary `FROM` query, the [defaults](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) are 1,000 rows without `LIMIT` and a cap of 10,000 with an explicit limit. The two settings can change independently. [Discover](https://www.elastic.co/docs/explore-analyze/discover/esql-results) displays query results and has separate export limits. Time-series aggregations have their own limits. In [two Elasticsearch 9.6.0 API runs](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md), `STATS total = COUNT(*) | LIMIT 5` counted all 10,003 input rows. Moving `LIMIT 5` before `STATS` reduced the count to 5. Both queries returned one row.
- **Scores**: Unless you request `METADATA _score`, ES|QL runs even `MATCH` as a plain filter. When you need relevance order, use `METADATA _score` together with `SORT _score DESC` ([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).
- **Time zone.** Check [Kibana’s `dateFormat:tz`](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana#esql-kibana-timezone) in Discover, dashboards and Maps. [Elasticsearch query rules](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query#rule-type-es-query-esql-timezone) ignore that setting. `SET time_zone` takes precedence. Otherwise the rule uses `esql.query.settings.time_zone` on clusters that support it and have it configured, falling back to UTC. The example counts errors from 09:00 inclusive to 18:00 exclusive in Seoul. The lower bound is 15 minutes ago. There is no upper bound, so future timestamps can qualify.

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

- **KQL versus Lucene**: KQL has no regular expressions or fuzzy matching. Lucene cannot search nested objects. The operators are written differently too (`and` versus `AND`, range syntax), so do not paste one string into the other.

<span id="do-equal-counts-mean-equal-documents"></span>

## Comparing document IDs at equal counts

We generated a million logs with seed 42 and added a source sequence field `seq` on local 9.6.0. We ran each of seven expressions twice on one index for payment WARN or ERROR events with status codes of at least 500. All three DSL queries, three ES|QL expressions and SQL returned 677 documents each time.

Each result contained 677 distinct `seq` values. The number of IDs present on just one side was zero throughout. We used 5,000 for `_search` size and ES|QL `LIMIT`. The SQL request set `fetch_size` to 5,000, and the script checked that no cursor remained. The saved sequence lists omit the original response status. Defer comparison if either result is incomplete. Evaluate latency and ranking separately.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [language1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language1.json) · [language2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language2.json)

## A document with two tags

An investigation needs every document with at least one red tag. The `keyword` field `tag` contains red for a, both red and blue for b, and only blue for c. Document d has no tag field. Which IDs should survive the filter?

We ran the [isolated test](https://github.com/Munsik/engineering-notes/tree/fb3b79906c12560bd44ba22a1a14af49544f25f7/labs/editorial-103/search-scope) on two fresh installations of self-managed Elasticsearch 9.6.0 Basic. A Query DSL `term` query for red returned a and b both times. This ES|QL query returned only a.

```esql
FROM items METADATA _id
| WHERE tag == "red"
| KEEP _id
| LIMIT 10
```

The comparison returns null for b because its field has [multiple values](https://www.elastic.co/docs/reference/query-languages/esql/esql-multivalued-fields). Adding [`MV_EXPAND tag`](https://www.elastic.co/docs/reference/query-languages/esql/commands/mv_expand) just before `WHERE` produced one row per value and returned a and b in both runs. Removing that step left only a again. If several values match, one document can contribute several rows. Record row counts and distinct document counts separately.

Now suppose both searches cover only documents with a single tag. If both return just a, the lists of IDs agree. Compare each list with the investigation targets, a and b, and you can see that both missed b. Using the old search as your answer key would hide that omission.

What if two tags on one document match? In a [separate test](https://github.com/Munsik/engineering-notes/tree/a495ad4ba0ed833170e3c48f9845d7dab68f02e5/labs/editorial-103/scope-recheck), we replaced blue with rose on b and looked for tags starting with r. In both runs the Query DSL `prefix` query returned a and b once each. In ES|QL, `MV_EXPAND tag | WHERE tag LIKE "r*"` produced two rows for b. For one action per document in this single index, adding `STATS BY _id` after the filter left one row each for a and b. Keep both rows for b if each matching tag needs its own action.

[Key takeaway](#key-takeaway)

## Decision guide

On two documents with a `keyword` field, Query DSL with an explicit match requirement and ES|QL both returned only ID `a` for team A. The comparison excludes analyzed text and KQL. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Hold off on replacing a query if all you know is that the counts match.**

As the search owner, identify the required IDs in the source logs first. Hold the indices and time range fixed and compare each full result with that list. Document b had a red tag but appeared in the ES|QL results only after expansion. Investigate any truncation, missing IDs or unexpected IDs. Switch to the new query for the same task only when both results match the expected list.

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
