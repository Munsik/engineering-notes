---
title: Search
description: How to choose a query language, keep Query DSL and ES|QL queries light, set up the Korean analyzer (Nori) and user dictionaries, and run the Synonyms API, in the order you need them to find the right data fast.
translatedFrom: 504be0810db7e932bee14d06e818aaf59df321f7
sidebar:
  label: Overview
  order: 0
---

When someone reports that search is slow or the results look wrong, the cause is usually in one of three places.
How the query is written, how the fields are mapped, or how the text is split into tokens.
This collection goes through those three in order. It starts with search efficiency (01 to 05), and articles on measuring and improving search quality will follow.

Korean search is the default scenario. The same principles apply to searching logs and security events, so the examples mix a product catalog with synthetic logs.

:::note[Scope]
- Elasticsearch and Kibana 9.5.x. Each article states its version and test environment at the top.
- Deployment types covered are self-managed and Elastic Cloud Hosted (ECH).
- Facts checked against the official documentation link to their source. Judgments and recommendations without a source come from my own field experience, and anything not yet verified is marked "(unverified)". Facts checked against source code or my own runs say so next to them.
- Test code and results are in [`labs/search/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search) in the repository. For each article, the Dev Tools requests in the text are collected as `.console` files in [`labs/search/console/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). Paste one into Dev Tools and run it from the top.
:::

## Contents

| # | Topic | What it covers |
| --- | --- | --- |
| 01 | [Choosing a query language](01-query-languages/) | Where each of the seven languages runs and what it is good at, how to choose, which language each Kibana and Elastic feature accepts, what changes when you move a condition between languages |
| 02 | [Query DSL](02-query-dsl/) | Query context and filter context, when to use `must`, `should`, `filter` and `must_not`, the `minimum_should_match` trap, the query cache and the request cache, how default dynamic mapping and explicit mapping change search, work to do at index time |
| 03 | [ES\|QL](03-esql/) | Main commands and their GA versions, filtering versus search functions, Lucene pushdown, how `text` fields behave, official anti-patterns measured |
| 04 | [Korean analyzer](04-korean-analysis/) | How an analyzer is built, Nori's `decompound_mode` and part-of-speech filter, the default stoptags trap, why a user dictionary change needs a reindex and how to roll it out, a recommended setup |
| 05 | [Synonyms API](05-synonyms/) | Splitting work between the dictionary and synonyms, search-time `synonym_graph`, when rules silently drop out or an index goes RED with Nori, a change procedure that goes through a validation index |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| I moved a KQL condition to ES\|QL and the count went down | ES\|QL `==` and `LIKE` treat a `text` field like `keyword`. Wrap the condition in `KQL()` or `MATCH()` to use the analyzer. | [01](01-query-languages/#measured-the-same-condition-in-each-language), [03](03-esql/#how-text-fields-behave) |
| I used `filter` and `should` together and `should` is ignored | With `must` or `filter` present, `minimum_should_match` defaults to 0. Set it to 1 to make `should` a condition. | [02](02-query-dsl/#should-and-minimum_should_match) |
| Where do conditions that need no score go? | In `filter`. They are not scored, and conditions such as `range` and `terms` go into the query cache. A single `term` is not cached. | [02](02-query-dsl/#query-context-and-filter-context) |
| What goes wrong if I index without a mapping? | Every string becomes two fields, `text` and `.keyword`. A `term` query returns nothing and the index grows. | [02](02-query-dsl/#where-the-mapping-changes-search) |
| Can I use `LIKE "*word*"` in ES\|QL? | For word search, use `MATCH` or `MATCH_PHRASE`. They use the inverted index. | [03](03-esql/#finding-text-like-versus-search-functions) |
| Does the default analyzer work for Korean? | The standard analyzer splits on spaces only. "엘라스틱서치를" (Elasticsearch plus an object particle) stays one token, so a search for "엘라스틱서치" finds nothing. | [04](04-korean-analysis/#one-sentence-five-ways) |
| A search for "정상 종료" (normal shutdown) returns "비정상 종료" (abnormal shutdown) | Nori's default part-of-speech filter removes the prefix "비" (non-). Add the word to the user dictionary or adjust stoptags. | [04](04-korean-analysis/#the-part-of-speech-filter-and-default-stoptags) |
| Does a new user dictionary word apply right away? | The index has to be closed and reopened, and existing documents have to be reindexed. Until then, searches can find less than before. | [04](04-korean-analysis/#what-happens-when-the-user-dictionary-changes) |
| Do I have to reindex every time synonyms change? | Not if you manage search-time synonyms with the Synonyms API. Changes apply right away. | [05](05-synonyms/#changes-without-reindexing) |
| I added a synonym and it does not apply | With Nori `decompound_mode: mixed` in the search analyzer, rules that contain compound words drop out silently. | [05](05-synonyms/#when-rules-drop-out-with-nori) |
| After adding a synonym rule and restarting, the index is RED | With `lenient: false`, a rule the analyzer cannot handle was saved in the set. Filter rules through a validation index before they go into the production set. | [05](05-synonyms/#the-time-bomb-in-lenient-false) |

## Reading order

Start with 01. 02 and 03 cover only Query DSL and only ES|QL, so it helps to decide first which language goes where.
Read 04 and 05 together. The synonym behavior in 05 assumes the analyzer setup from 04.
Expensive query types and protection settings are in [Operations 06](../operations/06-expensive-queries/), and the cost of field count is in [Data design 06](../data/06-mappings-and-fields/).
