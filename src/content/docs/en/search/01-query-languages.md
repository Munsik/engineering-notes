---
title: "Choosing between Query DSL, ES|QL, KQL and other Elastic query languages"
description: "Check which languages the UI or API accepts. Compare counts on the same data after translating a query because field types and text analysis can change matches."
translatedFrom: 6a308f7f67c7dd4c18da1da7c317f051a94b12c2
sidebar:
  label: 01. Choosing a query language
  order: 1
---

An order appears in Discover but disappears in the application. When translating a KQL filter into Query DSL or ES|QL, which field and comparison will match the same order?

:::note[Scope]
- Elasticsearch and Kibana 9.5.x. The official documentation was rechecked in November 2026. Where features went GA in different versions, the text says so.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1GB JVM heap, security off). Test code and results are in [`labs/search/query-languages/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/query-languages).
- The Dev Tools requests in this article are collected in [`labs/search/console/01-query-languages.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). I ran all of them on ECH 9.5.5.
- Follow-up on Elasticsearch 9.6.0 (local) covered document IDs returned by seven query expressions.
:::

[Key takeaway](#key-takeaway)

## Seven languages

The official documentation lists seven query languages ([Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)).

| Language | Where it runs | Result | Good at | Cannot do, or awkward |
| --- | --- | --- | --- | --- |
| Query DSL | `_search` API | Documents (hits) and aggregations | Relevance scoring, highlighting, pagination, aggregations, hybrid search combined with retrievers | JSON gets long, and reshaping results or joining another index is hard |
| ES\|QL | `_query` API, many Kibana screens | Table (columns and rows) | Filtering, computing, aggregating, `LOOKUP JOIN` and parsing in one piped query. Also has search functions and `_score` | For ordinary `FROM` queries, the defaults are 1,000 rows without `LIMIT` and a 10,000-row cap ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)) |
| PromQL | Source command inside ES\|QL | Table | Time series queries in Prometheus syntax. GA in 9.5, preview in 9.4 | Time series data streams only |
| EQL | `_eql` API | Events and sequences | Order such as "A then B", and missing events. Needs `@timestamp` | Aggregation and transformation |
| Elasticsearch SQL | `_sql` API, JDBC/ODBC | Table | Connecting BI tools. `_sql/translate` shows the Query DSL | New analytics features land in ES\|QL first |
| KQL | Kibana search bar, Query DSL `kql` query, ES\|QL `KQL()` | Filter | Writing field conditions briefly | Filters only. No aggregation, transformation or sorting ([KQL](https://www.elastic.co/docs/explore-analyze/query-filter/languages/kql)) |
| Lucene query syntax | Kibana search bar, `query_string` query | Filter and score | Regular expressions, fuzzy, wildcards | Cannot search nested objects or scripted fields ([Lucene query syntax](https://www.elastic.co/docs/explore-analyze/query-filter/languages/lucene-query-syntax)). Syntax errors are easy to make |

KQL is often thought of as a Kibana-only language, but the Query DSL [`kql` query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query) has been GA since 9.1, so `_search` accepts it too (preview in 9.0). In ES|QL it is the `KQL()` function. The same KQL string therefore works unchanged in the Kibana search bar, in `_search` and in ES|QL.

![The language menu in the Discover search bar. KQL and Lucene are picked on the same screen, and "Query in ES|QL" at the top right switches to the ES|QL editor.](../../../../assets/search/discover-language-switch.jpg)

## Choosing a language

The first question is who uses the result, and in what form. This is the order I use when I pick a language with a customer.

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
  A --> G{"Moving Prometheus metric<br/>queries as they are"}
  G --> PROMQL["PromQL (inside ES|QL)"]
```

- For a service where users type a search term and see results in relevance order, Query DSL is the default. Highlighting, `search_after` pagination, search templates and retriever combinations all live in `_search`.
- Analyzing logs and security events as tables, or passing results to dashboards, alerts or Agent Builder tools, starts with ES|QL. Filtering, computing, aggregating and joining run in one query, and the result is a table that is easy to hand to the next step.
- Keep KQL for narrowing down results on screen. When a saved, long-lived condition needs computation or aggregation, move it to ES|QL.
- Use Lucene syntax only when you really need regular expressions or fuzzy matching. A leading wildcard such as `*error` scans the whole term dictionary ([Operations 06](../../operations/06-expensive-queries/#risky-query-types)).
- Keep SQL for BI tool connections. For new analytics, ES|QL gets features sooner.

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

On 1 million synthetic log documents, I wrote the condition "payment service, level ERROR or WARN, status code 500 or higher" in seven ways.

| Method | Condition | Count |
| --- | --- | --- |
| Query DSL `bool.filter` | `term`, `terms`, `range` | 677 |
| Query DSL `kql` | `service.name: "payment" and log.level: ("ERROR" or "WARN") and http.response.status_code >= 500` | 677 |
| Query DSL `query_string` | `service.name:payment AND log.level:(ERROR OR WARN) AND http.response.status_code:>=500` | 677 |
| ES\|QL `WHERE` | `service.name == "payment" AND log.level IN ("ERROR", "WARN") AND http.response.status_code >= 500` | 677 |
| ES\|QL `KQL()`, `QSTR()` | The KQL and Lucene strings above, unchanged | 677, 677 |
| SQL | `WHERE "service.name" = 'payment' AND ...` | 677 |

When the fields in the condition are `keyword` and numbers, every language returns the same result. Calling `_sql/translate` shows that the SQL `WHERE` became a `term` query.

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

# Query DSL kql (GA in 9.1). The Kibana search bar string as is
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

Results differ on `text` fields.
- KQL and the Query DSL `match` query use the analyzer of the `text` field.
- ES|QL `==` and `LIKE` treat a `text` field like `keyword`. They are case sensitive and need the whole string to match ([limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations#esql-limitations-full-text-search-keyword-fallback)).

So moving a KQL condition into an ES|QL `WHERE` can lower the count. Wrap it in `KQL()` or `MATCH()` when you move it and the result stays the same. Details are in [03](../03-esql/#how-text-fields-behave).

![An ES|QL query that wraps a KQL string in `KQL()`. It returns the same 1,325 documents as the same condition in the KQL search bar (ECH 9.5.5 lab).](../../../../assets/search/discover-esql-kql-function.jpg)

## Which language each feature accepts

To reuse one condition across features, you need to know which language each feature accepts.

| Feature | Accepted languages | Source |
| --- | --- | --- |
| Discover | KQL, Lucene, ES\|QL | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Dashboard | Search bar: KQL, Lucene. Panels: data view based or ES\|QL | Same page |
| Elasticsearch query rule | Query DSL, ES\|QL, KQL, Lucene. Query DSL uses only `query`, `fields`, `_source` and `runtime_mappings` | [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query) |
| Security detection rule | Custom query, threshold, indicator match and new terms take KQL or Lucene. Sequences use EQL rules, aggregation and transformation use ES\|QL rules | [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type) |
| Maps | ES\|QL layer (beta) | [ES\|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana) |
| Agent Builder | ES\|QL tools (queries with parameters) and index search tools (the agent decides how to search). GA in 9.3 | [ES\|QL tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/esql-tools), [Index search tools](https://www.elastic.co/docs/explore-analyze/ai-features/agent-builder/tools/index-search-tools) |
| Security Timeline | The main query bar takes KQL, the Correlation tab EQL, the ES\|QL tab ES\|QL | [Timeline](https://www.elastic.co/docs/solutions/security/investigate/timeline) |
| SLO (custom query and others) | Good events, total events and the target documents are KQL filters | [Create an SLO](https://www.elastic.co/docs/solutions/observability/incident-management/create-an-slo) |
| Workflows | `elasticsearch.search` (Query DSL), `elasticsearch.esql.query` (ES\|QL). GA in 9.4 | [Elasticsearch steps](https://www.elastic.co/docs/explore-analyze/workflows/steps/elasticsearch), [Step types](https://www.elastic.co/docs/explore-analyze/workflows/reference/step-types) |
| Transform | Query DSL in `source.query` | [Create transform API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-transform-put-transform) |
| ML anomaly detection datafeed | Query DSL | [Create datafeed API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-ml-put-datafeed) |
| Watcher | Query DSL in the search input | [Watcher](https://www.elastic.co/docs/explore-analyze/alerting/watcher) |

Query DSL is the common language of long-standing features such as Transform, datafeeds and Watcher. ES|QL is spreading through newer features such as dashboards, alerts, agents and workflows. KQL remains in screens that only set conditions, such as Security rules, Timeline and SLOs. In a running environment, the same condition is often scattered across all three languages, and changing it starts with finding which feature holds it in which language.

![Creating an Elasticsearch query rule. One rule type offers KQL or Lucene, Query DSL and ES|QL.](../../../../assets/search/es-query-rule-query-type.jpg)

## What changes when you move a condition

- **Row limits.** For an ordinary `FROM` query, the [defaults](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) are 1,000 rows without `LIMIT` and a cap of 10,000 with an explicit limit. The two settings can change independently. [Discover](https://www.elastic.co/docs/explore-analyze/discover/esql-results) displays query results and has separate export limits. Time-series aggregations have their own limits. In [two Elasticsearch 9.6.0 API runs](https://github.com/Munsik/engineering-notes/blob/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/esql-limits/README.md), `STATS total = COUNT(*) | LIMIT 5` counted all 10,003 input rows. Moving `LIMIT 5` before `STATS` reduced the count to 5. Both queries returned one row.
- **Scores**: Unless you request `METADATA _score`, ES|QL runs even `MATCH` as a plain filter. When you need relevance order, use `METADATA _score` together with `SORT _score DESC` ([ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)).
- **Time zone**: Since 9.4, ES|QL in Discover, dashboards and Maps follows the Kibana `dateFormat:tz` setting ([Timezone handling](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana#esql-kibana-timezone)). Rules do not use this setting. In 9.5, an Elasticsearch query rule with ES|QL runs in UTC unless the query starts with `SET time_zone` (GA in 9.4). From 9.6, a rule query with no explicit time zone uses the cluster’s `esql.query.settings.time_zone`. If neither sets a time zone, it uses UTC. When you move a business-hours condition into a rule, put `SET time_zone="Asia/Seoul";` in front of the query ([Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query#rule-type-es-query-esql-timezone)). Before putting it into a rule, run the same query in Dev Tools to check that hours are cut in Seoul time.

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

The symmetric difference between result ID sets contained zero IDs in every comparison. If it grows, check grouping, field types, analyzers and result limits first. Our cap was 5,000. This agreement concerns one predicate and says nothing about speed or ranking.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [language1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language1.json) · [language2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/language2.json)

## Decision guide

On two documents with a `keyword` field, Query DSL with an explicit match requirement and ES|QL both returned only ID `a` for team A. The comparison excludes analyzed text and KQL. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Compare matching document IDs on the same input when switching query languages.**

Valid syntax can still compare analyzed text and exact values differently. Inspect field types and analysis when the sets diverge.

</aside>

| Situation | Recommendation |
| --- | --- |
| A service with a search box (products, documents, customer support) | Query DSL. You need highlighting, pagination and retrievers |
| Analyzing logs or security events as tables | ES\|QL |
| Narrowing down quickly in Kibana | KQL. Reuse the same string in Query DSL `kql` and ES\|QL `KQL()` |
| Event order, missing events | EQL |
| Alerts that compute or aggregate | An Elasticsearch query rule with ES\|QL, or a Security ES\|QL rule. Check the time zone |
| Transform, datafeed, Watcher | Query DSL only |
| BI tool connections | SQL over JDBC/ODBC |
| Moving a KQL condition to ES\|QL | For `text` fields, use `KQL()` or `MATCH()` instead of `==` |

## References

- [Query languages](https://www.elastic.co/docs/explore-analyze/query-filter/languages)
- [KQL syntax reference](https://www.elastic.co/docs/reference/query-languages/kql)
- [KQL query (Query DSL)](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-kql-query)
- [ES|QL limitations](https://www.elastic.co/docs/reference/query-languages/esql/limitations)
- [ES|QL in Kibana](https://www.elastic.co/docs/explore-analyze/query-filter/languages/esql-kibana)
- [ES|QL for search](https://www.elastic.co/docs/solutions/search/esql-for-search)
- [Elasticsearch query rule](https://www.elastic.co/docs/explore-analyze/alerting/alerts/rule-type-es-query)
- [Choose the right rule type](https://www.elastic.co/docs/solutions/security/detect-and-alert/choose-the-right-rule-type)
