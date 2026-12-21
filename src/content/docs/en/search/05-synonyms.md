---
title: "Updating Elasticsearch synonyms at search time without reindexing"
description: "Search-time synonyms add alternative terms without rewriting indexed tokens. Test the rules with Nori and check cached results before rolling out changes."
translatedFrom: 38e5d6a28996bb9f76e8169753fceeaaf5426fa4
sidebar:
  label: 05. Synonyms API
  order: 5
---

A product indexed as 노트북 should also match 랩탑. Do you need to reindex? If the [Korean tokens](../04-korean-analysis/) are correct, try expanding synonyms at search time and check the original terms as well.

:::note[Scope]
- Elasticsearch 9.5.x with the analysis-nori plugin. We checked the documentation again on December 21, 2026. Multiple synonym sets in one filter and the rule count setting are available from 9.5.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 ([Basic](https://www.elastic.co/subscriptions), 1 vCPU, 1GB JVM heap, security off). Test code and results are in [`labs/search/synonyms/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/synonyms). Follow-up measurements (experiment H) used the same steps on Elastic Cloud Hosted 9.5.5 and are marked "ECH 9.5.5" in the text.
- The [`05-synonyms.console`](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/05-synonyms.console) exercise on ECH 9.5.5 uses the `lab-syn-` prefix and one production set. The two-set example below is separate. Use a fresh test environment.
- The analyzer is the [recommended setup from 04](../04-korean-analysis/#recommended-setup), with synonyms added only to the search analyzer.
- Two local trials on Elasticsearch 9.6.0 covered batch updates of 20 rules. On December 20, 2026 we ran two separate trials with a cache bypass control.
- The [self-managed subscription matrix](https://www.elastic.co/subscriptions) includes synonym management and dynamic updates in Basic. We did not verify the ECH subscription tier.
:::

[Key takeaway](#key-takeaway)

## Dictionary versus synonyms

The two fix different things and take effect in different ways.

| | User dictionary | Synonyms |
| --- | --- | --- |
| Fixes | Wrongly split morphemes (오픈서치 split into 오픈 and 서치) | The same word written differently (노트북 and 랩탑 for laptop, 갤럭시 and galaxy), typos |
| Applies in | The tokenizer, at both index and search time | A token filter in the search analyzer |
| Takes effect | Reindex to change stored tokens in existing documents | Reload the search analyzer and check cached and live results |
| Cadence | Scheduled batches (aligned with the reindex schedule) | Any time |

When a search term returns nothing, this is the order I use to sort it out.

```mermaid
flowchart TD
  A["Search term with no results or wrong results"] --> B["Compare current analysis with indexing records"]
  B --> C{"Word split wrongly?"}
  C -->|"Yes"| D["User dictionary candidate<br/>apply at the next reindex"]
  C -->|"No"| E{"Same meaning, different spelling?"}
  E -->|"Yes"| F["Synonym rule<br/>apply right after validation"]
  E -->|"No"| G{"Typo or spelling variant?"}
  G -->|"A few frequent ones"| H["One-way synonym<br/>(겔럭시 => 갤럭시)"]
  G -->|"Many unpredictable ones"| I["fuzziness, semantic search<br/>(search quality stage)"]
```

You can temporarily compensate for a missing dictionary entry with a synonym and move it into the dictionary at the next reindex. In that case, check after the dictionary change whether the synonym rule is still needed. A dictionary change also changes how synonym rules are analyzed.

## Search-time synonyms and the Synonyms API

The official documentation recommends search-time synonyms in most cases. Index-time synonyms need a reindex for every rule change and affect storage and scoring statistics ([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time)).

There are four places to keep rules.

| Method | How changes apply | Use |
| --- | --- | --- |
| Synonyms API (`synonyms_set`) | By default, changing a rule reloads search analyzers using the set | The default for production. Search analyzer only |
| Kibana Synonyms UI | Manages the same set on screen, reloads automatically | When operators manage rules themselves |
| File (`synonyms_path`) | Deploy to every node. Reload only updatable search analyzers | Can also be used at index time. Reindex to change existing tokens |
| Inline (`synonyms`) | Change the index settings | Testing. Grows the cluster state as rules increase |

![The Kibana Synonyms page (Elasticsearch, Relevance, Synonyms). Rules from a set created through the API appear here, and editing them here changes the same set.](../../../../assets/search/synonyms-ui-set.jpg)

Sets created with the Synonyms API or the Kibana UI are for search time only. If you need index-time synonyms, put file or inline rules in a `synonym` filter ([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-store-synonyms)). In the test, adding a filter with `synonyms_set` and `updateable: true` to an index analyzer failed at mapping time with `analyzer [a] contains filters [s] that are not allowed to run in index time mode`.

### Setup

```console
PUT _synonyms/ko-domain
{
  "synonyms_set": [
    { "id": "laptop", "synonyms": "노트북, 랩탑" },
    { "id": "typo-galaxy", "synonyms": "겔럭시 => 갤럭시" }
  ]
}

PUT _synonyms/ko-brand
{
  "synonyms_set": [
    { "id": "galaxy", "synonyms": "갤럭시, galaxy" }
  ]
}

PUT catalog-v2
{
  "settings": {
    "analysis": {
      "tokenizer": {
        "ko_tok": { "type": "nori_tokenizer", "decompound_mode": "discard",
                    "user_dictionary_rules": ["오픈서치", "비급여", "비정상"] }
      },
      "filter": {
        "ko_pos": { "type": "nori_part_of_speech" },
        "ko_syn": { "type": "synonym_graph", "synonyms_set": ["ko-domain", "ko-brand"], "updateable": true }
      },
      "analyzer": {
        "ko_index":  { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] },
        "ko_search": { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase", "ko_syn"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "title": { "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search" }
    }
  }
}
```

- Use `synonym_graph`. It handles multi-word synonyms correctly and is for search analyzers only ([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)).
- With `updateable: true`, the filter becomes search-analyzer only, and the analyzer reloads by default when rules in the set change.
- A `synonyms_set` array (several sets) is available from 9.5, up to 100 per filter. The official documentation advises against chaining several `synonym_graph` filters. On 9.4 and earlier, keep the rules in one set.
- Each set holds 100,000 rules by default. From 9.5, change it with `synonyms.max_synonym_rules`.
- The set has to exist before the index. If you create an index that references a missing set, the index ends up half-created and unusable.
- Managing sets requires the `manage_search_synonyms` cluster privilege. Manual reload and cache clearing ([Clear the cache](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache)) require `manage` on the target index.
- Check the result with `_validate/query?explain`. With the same analyzer chain as above, "겔럭시" became `title:갤럭시` and "galaxy" became `Synonym(title:galaxy title:갤럭시)` (measured on ECH 9.5.5).

![The result of `_validate/query?explain`. With the rule applied, the search term galaxy becomes `Synonym(title:galaxy title:갤럭시)`.](../../../../assets/search/validate-query-synonym.jpg)

### Rule formats

| Format | Example | Behavior |
| --- | --- | --- |
| Equivalent (both ways) | `노트북, 랩탑` | Searching either word finds both (`expand: true` is the default) |
| One-way | `겔럭시 => 갤럭시` | Replaces the left side with the right side. Used for typo correction |
| Multi-word | `무선 이어폰, 블루투스 이어폰` | `synonym_graph` handles it as a graph |

![The format choice when adding a rule in the Synonyms page. Equivalent is a two-way rule, Explicit is a one-way `=>` rule.](../../../../assets/search/synonyms-ui-rule-type.jpg)

A set-level [PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym) replaces the entire set by default. A set [GET](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym) returns only ten rules by default. Restoring just the first page drops the rest. Keep the full previous version and include the rule ID to edit a single rule. Starting in Stack 9.5, a set PUT with `append=true` keeps existing rules but overwrites matching IDs. The default is `false`. Stack 9.1 and later support `refresh=false` to defer the reload.

```console
# List of sets and the rule count for each
GET _synonyms

# First page of rules and a single rule
GET _synonyms/ko-domain
GET _synonyms/ko-domain/laptop

# Change one rule only
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑, 랩톱" }

# Restore the previous laptop rule
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑" }

```

Rules pass through the Nori tokenizer, `ko_pos`, `nori_readingform` and `lowercase`. Test `title` with [`match`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query). It treats multi-token synonyms as phrases by default and skips fuzzy expansion for terms with synonyms. A [`term`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-term-query) query bypasses search analysis and these rules.

## Changes without reindexing

I added one rule to an index holding three documents (laptop, Galaxy, Bluetooth earphones).

```console
PUT _synonyms/lab-syn-b/r2
{ "synonyms": "갤럭시, galaxy" }
```

In [experiment B](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_b.json) the response confirmed that `ko_search` reloaded. Yet `_count` for `galaxy` returned 0 both before and after the update. To understand why the count stayed the same, we varied how we queried the index.

<span id="right-after-a-change-the-same-request-returns-old-results"></span>

### When adding a synonym leaves the count unchanged

In [experiment H](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_h.json) on ECH 9.5.5, repeating the previous `_count` immediately after the update returned 0 while a `size: 10` search found 1 document. Cache hits rose from 1 to 2 and misses stayed at 1. After clearing the request cache, `_count` returned 1 too.

What happens if we bypass the cache? We [ran two more trials on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/synonym-cache). Each fresh container held one primary and one document containing `laptop`. We searched for `notebook`. We disabled periodic refreshes and refreshed only on insert. The standard tokenizer kept Nori out of the test. We ran these requests in order immediately after adding `laptop, notebook`.

| Request | Run 1 | Run 2 |
| --- | ---: | ---: |
| Repeat `_count` | 0 | 0 |
| Repeat `_search` with `size: 0` | 0 | 0 |
| Same `size: 0` search with `request_cache=false` | 1 | 1 |
| `_search` with `size: 10` | 1 | 1 |
| Repeat `_count` and `size: 0` after clearing the request cache | 1 each | 1 each |

In both trials, the first two requests raised the hit counter from 2 to 3 and then 4. Bypassing the cache found the match while the counter stayed at 4. The cache retained the old result in this setup. We did not measure how long it would persist.

By [default](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache), `size: 0` searches can be cached. Most queries that use `now` cannot. Compare the same query with caching disabled. Follow the [analyzer reload guidance](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers) to clear the affected index’s request cache, then retry the original request.

```console
POST catalog-v2/_cache/clear?request=true
```

## When rules drop out with Nori

A synonym map cannot take stacked positions (two tokens in the same position). If a word in a rule creates a gap or a stacked position, the rule cannot be built ([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#analysis-synonym-graph-token-order)). With Nori I found three cases.

| Cause | Example | `lenient: true` (tested configuration) | `lenient: false` |
| --- | --- | --- | --- |
| `decompound_mode: mixed` in the search analyzer | `노트북, 랩탑` (노트북 is a compound noun split into 노트 and 북) | Rule drops out silently | `term: 노트북 analyzed to a token (노트) with position increment != 1 (got: 0)` |
| The part-of-speech filter removes the whole word | `그리고, 그러나` (conjunctive adverbs), `의, 에서` (particles) | Rule drops out silently | `term: 그리고 was completely eliminated by analyzer` |
| The part-of-speech filter removes the middle of a word | `검증용규칙` (the suffix "용" is removed) | Rule drops out silently | `term: 검증용규칙 analyzed to a token (규칙) with position increment != 1 (got: 2)` |

These are the results with the same set on each `decompound_mode`.

| Search term | `discard` | `mixed` | `none` |
| --- | --- | --- | --- |
| 노트북 (laptop) | 랩탑, 노트, 북 | 노트북, 노트, 북 (**rule dropped**) | 랩탑, 노트북 |
| 핸드폰 (cell phone) | 휴대, 스마트, 핸드, 폰 ... | 핸드폰, 핸드, 폰 (**rule dropped**) | 휴대폰, 스마트폰, 핸드폰 |
| 갤럭시 (Galaxy) | galaxy, 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 |

With `mixed`, only rules containing compound nouns dropped out, and rules for words that do not split, such as "갤럭시", still worked. Because some rules work and some do not, the cause is harder to find.
`lenient` inherits `updateable`. I set `updateable: true` here. Rules the analyzer could not parse were missing even though the response showed no failure.

The [synonym map breaker](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#synonym-graph-tokenizer-circuit-breaker) checks heap usage while building the map. The [parent limit](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) defaults to 95% of heap with `indices.breaker.total.use_real_memory: true` and 70% with `false`. If the breaker trips, `lenient: true` leaves an empty map and logs the error. With `false`, the affected index turns red.

## The time bomb in lenient: false

With `lenient: false`, failures at least become visible. In the test, though, a different problem appeared.

| Step | Result |
| --- | --- |
| 1. `lenient: false` index, rule `노트북, 랩탑` | green, search for "노트북" returns 1 |
| 2. PUT a rule the analyzer cannot handle (`그리고, 그러나`) | **200, `"result": "created"`**. One failure in `reload_analyzers_details`. The rule is saved in the set |
| 3. Search as is | 1. Repeating `_count` alone cannot rule out a cache hit |
| 4. Close and open the index | **RED**. Search fails |
| 5. Delete the bad rule | Still RED |
| 6. Close and open again | green, 1 |

Experiment [C](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_c.json) recorded `result: created` alongside `reload_analyzers_details._shards.failed: 1`. The set still contained the bad rule. We did not test restarts or shard relocation. Restore the rule to its last working state and check the allocation failure before considering a reopen. A closed index cannot serve searches.

Both settings carry risk.
- With `lenient: true`, the index can stay available with a missing synonym. Check a query that needs that rule.
- With `lenient: false`, the invalid rule remained in the set in this test. The index failed to reopen.

If availability comes first, validate with `lenient: false` in isolation, then deploy with `true`. If losing a required synonym is unacceptable, hold the change until every required query passes against the candidate set. Restore the last working set if those queries fail after rollout.

## A safe change procedure

Create the isolated `syn-validate` set with the valid rule `노트북, 랩탑`. Copy the `catalog-v2` settings to `syn-validator`, setting `"synonyms_set": "syn-validate"` and `"lenient": false` in `ko_syn`. Set replicas to zero for green health in a single-node lab.

In the rule [PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym-rule) response, require `reload_analyzers_details._shards.failed` to be zero. Check `reload_details` for the expected index, `ko_search` and reloaded nodes. Reloads run per node holding shards. For a shared set, check every affected index and node.

```mermaid
 flowchart TD
  A["Test the candidate in isolation"] --> B{"Reload and search checks passed?"}
  B -->|"No"| C["Remove candidate and fix cause"]
  C --> A
  B -->|"Yes"| D["Remove candidate and verify cleanup"]
  D --> E["Deploy, check reload and clear request cache"]
  E --> F{"Expected and excluded IDs correct?"}
  F -->|"No"| G["Restore previous version and retest"]
  F -->|"Yes"| H["Keep change"]
```

Index the test document in the validator only. Reserve unused IDs for `cand-1` and `cand-2`. Run one candidate at a time and inspect each response before proceeding.

```console
GET _cluster/health/syn-validator?wait_for_status=green&timeout=30s

PUT syn-validator/_doc/test-1?refresh=true
{ "title": "무선이어폰" }

PUT _synonyms/syn-validate/cand-1
{ "synonyms": "그리고, 그러나" }

DELETE _synonyms/syn-validate/cand-1

GET syn-validator/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

PUT _synonyms/syn-validate/cand-2
{ "synonyms": "무선이어폰, 블루투스이어폰" }

GET syn-validator/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

DELETE _synonyms/syn-validate/cand-2
```

Reject `cand-1` because the part-of-speech filter removes the terms. Both phrases contain 이어폰, so use `operator: "and"`. Require `test-1` to be absent before adding `cand-2` and present afterward. Check reload after deletion too. If interrupted, inspect and clean up any remaining candidate. [`_validate/query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) does not run the search. Before rollout, test required queries and false positives against a copy of the full production configuration.

[Two local runs with 9.6.0 Basic and Nori](https://github.com/Munsik/engineering-notes/tree/a54395b11aa69391d732864e7b221d9389ece86d/labs/editorial-103/rule-check) tested the candidates on the validation index. Both saved `cand-1` with HTTP 201 and reported one failed analyzer reload. After removing that rule, we got zero hits before adding `cand-2`, one hit (`test-1`) with it and zero after deleting it. We did not run the rollout example below.

Apply only a tested rule. Stop and restore the previous version if reload fails.

```console
PUT _synonyms/ko-domain/earphone
{ "synonyms": "무선이어폰, 블루투스이어폰" }

POST catalog-v2/_cache/clear?request=true

GET catalog-v2/_validate/query?explain
{ "query": { "match": { "title": "블루투스이어폰" } } }

GET catalog-v2/_search?request_cache=false
{ "query": { "match": { "title": "블루투스이어폰" } } }
```

An empty `catalog-v2` returns zero hits. Compare results on an index containing both expected and excluded documents before the change. [Experiment E](https://github.com/Munsik/engineering-notes/blob/main/labs/search/synonyms/results/exp_e.json) checked analyzer compatibility only.

| Rule | Validation result | Production set |
| --- | --- | --- |
| `갤럭시, galaxy` | Passed | Added |
| `그리고, 그러나` | `term: 그리고 was completely eliminated by analyzer` | Excluded |
| `무선이어폰, 블루투스이어폰` | Passed | Added |
| `의, 에서` | `term: 에서 was completely eliminated by analyzer` | Excluded |

If an invalid rule remains in the validation set, the validator itself may fail to reopen.

Other rules I follow in production:

- Keep the source of truth for rules in a repository. Do not type rules into the Synonyms API by hand. Validate the rule file from the repository in CI, then apply it through the API. Change history and rollback become easier ([Change management 01](../../change/01-change-map/)).
- Give rule IDs meaning. IDs such as `laptop` or `typo-galaxy` make it easy to change or delete one rule at a time.
- Reload once for bulk changes. Add each rule with `?refresh=false` and call the reload API at the end. In the test, rules added with `refresh=false` did not apply until the reload, and applied after `POST <index>/_reload_search_analyzers`.

```console
PUT _synonyms/ko-brand/model3?refresh=false
{ "synonyms": "모델3, model3" }

# Add each rule the same way with refresh=false

POST catalog-v2/_reload_search_analyzers
POST catalog-v2/_cache/clear?request=true
```

Sending `match: model3` to `_validate/query?explain` before and after the reload shows the difference. Before the reload it was `title:model title:3`; after, `(title:"모델 3" title:"model 3")` (ECH 9.5.5).

- Write rules in the form the analyzer leaves behind. Avoid forms with particles or suffixes attached and use the base noun. For words in the dictionary, use the dictionary form.
- Revalidate the whole set after a dictionary change. Rules are analyzed by the same chain, so existing rules can drop out after a dictionary change.

<span id="did-batching-still-win-after-reload"></span>

## Batch timing including reload

On local 9.6.0 each condition started with a fresh index and the same initial dictionary. We added the same twenty rules, reversing condition order in run two. Summed PUT round trips with `refresh=false` took 486.400 / 448.752 ms and final reload took 14.171 / 6.057 ms. Totals of 500.571 / 454.809 ms beat per-update refresh at 582.975 / 536.212 ms in both runs.

For `모델3` the `model` token was absent before the batch reload. Favor individual refreshes when visibility cannot wait. For long update cycles try batching and verify tokens afterward. Two trials cannot predict production savings. Totals sum API round trips and exclude analysis probes and end-user search latency.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [syn1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn1.json) · [syn2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn2.json)

## Keeping the original rule

One document, `a`, had the title `laptop`. The initial rule was `notebook => laptop`. To match `portable` as well, what would you send when replacing the entire set?

[Two local runs on Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/313d9851bc8b56ac38c3492eb34ae4cd3abbce5a/labs/editorial-103/keep-matches) used the standard tokenizer, lowercase filtering and a search-time `synonym_graph`. We queried `notebook` and `portable` in that order with the request cache off.

| Change | Hits for `notebook` | Hits for `portable` |
| --- | --- | --- |
| Original rule only | 1 | 0 |
| Replace the set with just the new rule | 0 | 1 |
| Restore both rules together | 1 | 1 |
| Reset to the original rule, then add a rule under a separate ID | 1 | 1 |

Every hit in both runs was document `a`. The total stayed at 1 across the first replacement, but the query that worked changed. Test Korean analysis separately. [Decide whether to roll out the change](#key-takeaway)

## Decision guide

One English document isolated the rule change. Replacing `notebook` with `portable` as a synonym of `laptop` added the new match and lost the old one without reindexing. The original term still matched. Korean tokenization needs a separate test. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Stop the synonym rollout if an existing query loses a required document.**

With just the new rule, `portable` found document `a` and `notebook` missed it. The search owner should inspect the full set and analyzer reload results, then repeat the queries with the request cache off. Restore any missing rule. If only uncached results are correct, clear that index’s request cache. Resume only after normal searches for both terms return the expected IDs and exclude unwanted ones.

</aside>

| Situation | Recommendation |
| --- | --- |
| Word split wrongly | User dictionary, applied on the reindex schedule |
| Same meaning, different spelling | Search-time `synonym_graph` with the Synonyms API |
| A few frequent typos | One-way rule (`typo => correct`) |
| Unpredictable typos, words with similar meaning | fuzziness, semantic search. Measure in the search quality stage |
| `decompound_mode` in the search analyzer | `discard` or `none`. With `mixed`, compound-noun rules drop out |
| `lenient` | Validate with `false`. If serving with `true`, check required queries after reload |
| Right after applying rules | Verify reload targets and failure count, clear the request cache and compare actual hit IDs |
| Thousands of rules or more | Check heap use and the parent breaker limit. Split sets by domain, and on 9.5 or later use several sets in one filter |
| Bulk changes | Add with `refresh=false` and reload once |
| 9.4 or earlier | Keep rules in one set. Do not chain filters |

## References

- [Configure synonyms in Elasticsearch](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms)
- [Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)
- [Create or update synonym set API examples](https://www.elastic.co/docs/solutions/search/full-text/create-update-synonyms-api-example)
- [Create or update a synonym set API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)
- [Reload search analyzers API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- Search Labs: [Update your synonyms in Elasticsearch: Introducing the synonyms API](https://www.elastic.co/search-labs/blog/update-synonyms-elasticsearch-introducing-synonyms-api)
- Search Labs: [Phrase synonyms like a boss with the Elasticsearch synonyms API](https://www.elastic.co/search-labs/blog/phrase-synonyms-api)
