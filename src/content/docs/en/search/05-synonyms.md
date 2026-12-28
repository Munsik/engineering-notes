---
title: "Updating Elasticsearch synonyms at search time without reindexing"
description: "Search-time synonyms add alternative terms without rewriting indexed tokens. Test the rules with Nori and check cached results before rolling out changes."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 05. Synonyms API
  order: 5
tags: [korean, search, changes]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-27'
---

A shopper should be able to find a product listed as 노트북 by typing 랩탑. Both terms mean laptop. Compare the [tokens at indexing time and today](../04-korean-analysis/). If the tokens look right, try a search-time synonym. Suppose the change breaks an existing query and you roll back. Has the rollback failed if the new query now misses the product?

:::note[Scope]
- These examples use [Nori](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori) on self-managed Elasticsearch 9.5.x and Elastic Cloud Hosted (ECH) 9.5.5. The [latest release](https://www.elastic.co/downloads/elasticsearch) as of December 25, 2026, is 9.6.0.
- [Synonym management and the Kibana UI](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms) and [`synonym_graph`](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter) are generally available in Elastic Stack and Serverless Elasticsearch projects. [Serverless](https://www.elastic.co/docs/deploy-manage/deploy/elastic-cloud/differences-from-other-elasticsearch-offerings) does not support synonym files, changing the [per-set rule limit](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter), or closing and reopening an index.
- The [original tests](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms) ran once each. A–G used a single local Elasticsearch 9.5.7 node ([Basic](https://www.elastic.co/subscriptions), 1 vCPU, 1 GB JVM heap, security disabled). H used ECH 9.5.5. The results retain selected response fields, and only the README describes the 9.5.7 environment.
- On December 27, 2026, [two local runs of A–H](https://github.com/Munsik/engineering-notes/tree/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local) used the same code, each on a fresh Elasticsearch 9.6.0 node with Basic and Nori on the same host. Both runs [matched the earlier results](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/compare.json) on the [preselected fields](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/PLAN.md). The comparison excluded elapsed time and cache memory use. Requests and responses for [run 1](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/env1/calls.jsonl) and [run 2](https://github.com/Munsik/engineering-notes/blob/a04697ab63f219ea527d1c0ea99246befbf53a1f/labs/search/synonyms/rerun-local/results/env2/calls.jsonl) are available.
- The [`05-synonyms.console`](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/console/05-synonyms.console) exercise on ECH 9.5.5 uses the `lab-syn-` prefix and one production set. Its responses were not retained. The two-set example below is separate. Use a fresh test environment.
- The analyzer is the [recommended setup from 04](../04-korean-analysis/#recommended-setup), with synonyms added only to the search analyzer.
- Two local trials on one Elasticsearch 9.6.0 node covered batch updates of 20 rules. On December 20, 2026 we ran two separate trials with a cache bypass control.
- Check Dynamically updateable synonyms and Synonym management separately in the [self-managed](https://www.elastic.co/subscriptions) and [Hosted](https://www.elastic.co/subscriptions/cloud) subscription tables. Basic and Trial describe test environments. As of December 25, 2026, both features are listed starting at Basic for self-managed deployments and Standard for Hosted. The self-managed Gold tier, no longer sold to new customers, lists only dynamic updates.
:::

[Key takeaway](#key-takeaway)

## Dictionary versus synonyms

A tokenizer can split 노트북 (laptop) in the wrong place. Even with the right tokens, a shopper who types 랩탑 (another word for laptop) may still miss the product.

| | User dictionary | Synonyms |
| --- | --- | --- |
| Fixes | Wrongly split morphemes (오픈서치 split into 오픈 and 서치) | The same word written differently (노트북 and 랩탑 for laptop, 갤럭시 and galaxy), typos |
| Applies in | The tokenizer at index and search time | A token filter in the search analyzer in this example |
| Takes effect | Reindex to change stored tokens in existing documents | Reload the search analyzer and check cached and live results |
| Cadence | Scheduled batches (aligned with the reindex schedule) | Any time |

If a query returns no hits or the wrong documents, compare the tokens you get today with the ones recorded at indexing time.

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

A synonym may bridge a gap until the next reindex. After updating the dictionary, check whether you still need that rule. The new dictionary may also change how the analyzer parses the rule.

## Search-time synonyms and the Synonyms API

The official documentation recommends search-time synonyms in most cases. Expanding terms at index time affects storage and scoring statistics. To apply an updated rule to existing tokens, reindex the documents ([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time)).

Decide where to manage the rules. Kibana and the API work with the same set.

| Method | How changes apply | Use |
| --- | --- | --- |
| Synonyms API (`synonyms_set`) | By default, changing a rule reloads search analyzers using the set | Frequent changes at search time |
| Kibana Synonyms UI | Manages the same set on screen, reloads automatically | When operators manage rules themselves |
| File (`synonyms_path`) | Deploy to every node. Reload only updatable search analyzers | Can also be used at index time. Reindex to change existing tokens |
| Inline (`synonyms`) | Change the index settings | Testing. Grows the cluster state as rules increase |

Check the set name and rule IDs.

- In [experiment E](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_e.json), `lab-syn-prod` held the original rule plus `갤럭시, galaxy` (`r2`) and `무선이어폰, 블루투스이어폰` (`r4`).
- In [experiment F](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/run.py#L162-L169), `lab-syn-brand` started with one rule, `갤럭시, galaxy` (`b1`). The `ko_search` analyzer on `lab-syn-multi` used that set together with `lab-syn-domain`. [Analyzing `갤럭시`](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_f.json) produced `galaxy` and `갤럭시`.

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
- Starting in Stack 9.5, a `synonyms_set` array can reference up to 100 sets in one filter. Avoid chaining multiple `synonym_graph` filters. On 9.4 and earlier, keep the rules in one set.
- [Stack 9.5](https://www.elastic.co/docs/release-notes/elasticsearch) raised the default limit from 10,000 to 100,000 rules per set. You can adjust the limit with `synonyms.max_synonym_rules`.
- Create the set first. If the set is missing, Elasticsearch can leave the index partially created and unusable.
- Managing sets requires the `manage_search_synonyms` cluster privilege. Manual reload and cache clearing ([Clear the cache](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-clear-cache)) require `manage` on the target index.
- Use [`_validate/query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) to check how a query is interpreted. This API does not run the search.

In both local 9.6.0 runs of experiment H, `_validate/query?explain=true` returned `valid: true` for both queries on `lab-syn-h-live`. The [ECH 9.5.5 summary](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_h.json) also records the two explanations below.

| Search term for `title` | Query explanation |
| --- | --- |
| `galaxy` | `Synonym(title:galaxy title:갤럭시)` |
| `겔럭시` | `title:갤럭시` |

The explanation for the typo `겔럭시` contains no English term. If that typo must also find English titles, index a document titled `galaxy`, search for `겔럭시` and check for that document’s ID.

### Rule formats

| Format | Example | Behavior |
| --- | --- | --- |
| Equivalent (both ways) | `노트북, 랩탑` | With the default `expand: true`, either input expands to both expressions |
| One-way | `겔럭시 => 갤럭시` | Replaces the left side with the right side. Used for typo correction |
| Multi-word | `무선 이어폰, 블루투스 이어폰` | `synonym_graph` handles it as a graph |

Before choosing a [rule type](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms), decide whether the terms should match in both directions. In [experiment H](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/run.py#L197-L222), the Equivalent rule `갤럭시, galaxy` links both spellings. The Explicit rule `겔럭시 => 갤럭시` corrects the typo in one direction only.

Product a is titled `sofa` and b is titled `couch`. You want `sofa` to find both products and `couch` to find only b. Will `sofa => couch` keep a in the results?

In [two runs on self-managed 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/c49414adecd1342cb7a145c587493da91423ca7a/labs/editorial-103/ownership-and-expansion), we used the `standard` tokenizer and a search-time `synonym_graph` filter and bypassed the request cache. Both queries initially returned only b. With `sofa => sofa, couch`, searching for `sofa` returned a and b, while `couch` still returned only b. Reverting the rule dropped a again. To keep the original term in a one-way expansion, include it on the right and test both queries.

What if you group the terms as `sofa, couch`? In [two runs on self-managed 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/64bca689a76b09db6bde3cb919f59162239f684b/labs/editorial-103/calendar-retry-and-direction), `sofa` found a and b with both the one-way rule `sofa => sofa, couch` and the equivalent rule. Only the reverse query exposed the change. Searching for `couch` returned b with the one-way expansion, a and b with the equivalent rule, and only b again after rollback.

[Key takeaway](#key-takeaway)

A set-level [PUT](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym) replaces the entire set by default. A set [GET](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-get-synonym) returns only ten rules by default. Restoring just the first page drops the rest. Pause edits while you back up all pages. Include the rule ID to edit a single rule. Starting in Stack 9.5, a set PUT with `append=true` keeps existing rules but overwrites matching IDs. The default is `false`. Stack 9.1 and later support `refresh=false` to defer the reload.

Does the backup contain every rule? In [two restore tests on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/editorial-103/restore-and-scope), we paused edits to a set of 11 rules. The default GET reported a `count` of 11 but returned only 10 entries in `synonyms_set`. Copying that array to a fresh set lost `r10` in both runs. Including the next page (`from=10&size=10`) restored every ID and rule.

Suppose a backup changes the text of `r10` from `pc10, computer10` to `pc10, computer1`. The count and all 11 IDs still match. Restoring with `append=true` leaves newly added IDs in place. Replace the entire set with the previous version, then compare each rule by ID and text against the backup. Hold the rollout if any rule differs. Check actual searches separately after the restore.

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

We added a rule to an index with three documents (laptop, Galaxy and Bluetooth earphones).

```console
PUT _synonyms/lab-syn-b/r2
{ "synonyms": "갤럭시, galaxy" }
```

In [experiment B](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_b.json) the response confirmed that `ko_search` reloaded. Yet `_count` for `galaxy` returned 0 both before and after the update. To understand why the count stayed the same, we varied how we queried the index.

<span id="right-after-a-change-the-same-request-returns-old-results"></span>

### When adding a synonym leaves the count unchanged

In [experiment H](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_h.json) on ECH 9.5.5, repeating the previous `_count` immediately after the update returned 0 while a `size: 10` search found 1 document. Cache hits rose from 1 to 2 and misses stayed at 1. After clearing the request cache, `_count` returned 1 too. Both local 9.6.0 runs returned the same counts and recorded the same cache hits and misses.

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

Elasticsearch analyzes the terms in each synonym rule. If tokens overlap at one position, the rule can fail to load ([Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#analysis-synonym-graph-token-order)). In experiment H on ECH 9.5.5 and in the local 9.6.0 reruns, a gap in positions also made a rule fail. We saw three cases with Nori.

| Cause | Example | `lenient: true` (tested configuration) | `lenient: false` |
| --- | --- | --- | --- |
| `decompound_mode: mixed` in the search analyzer | `노트북, 랩탑` (노트북 is a compound noun split into 노트 and 북) | Rule drops out silently | Index red right after creation (9.5.7 error text not retained; in the 9.6.0 reruns the allocation failure cause was `term: 노트북 analyzed to a token (노트) with position increment != 1 (got: 0)`) |
| The part-of-speech filter removes the whole word | `그리고, 그러나` (conjunctive adverbs), `의, 에서` (particles) | Zero reload failures. In both local 9.6.0 runs, `그리고` and `에서` each produced no tokens | `term: 그리고 was completely eliminated by analyzer` |
| The part-of-speech filter removes the middle of a word | `검증용규칙` (the suffix "용" is removed) | Zero reload failures in both local 9.6.0 runs. Searches relying on this rule were not tested | `term: 검증용규칙 analyzed to a token (규칙) with position increment != 1 (got: 2)` |

We held the set constant and varied `decompound_mode`.

| Search term | `discard` | `mixed` | `none` |
| --- | --- | --- | --- |
| 노트북 (laptop) | 랩탑, 노트, 북 | 노트북, 노트, 북 (**rule dropped**) | 랩탑, 노트북 |
| 핸드폰 (cell phone) | 휴대, 스마트, 핸드, 폰 ... | 핸드폰, 핸드, 폰 (**rule dropped**) | 휴대폰, 스마트폰, 핸드폰 |
| 갤럭시 (Galaxy) | galaxy, 갤럭시 | galaxy, 갤럭시 | galaxy, 갤럭시 |

In this test, `mixed` dropped rules with compound nouns. A query for a word that stayed intact, such as 갤럭시, still worked. Testing only those queries would miss the problem.
`lenient` inherits `updateable`. With `updateable: true`, some rules dropped out without a reported failure. If a filter removes only some terms from an equivalent rule, the remaining terms can still expand to one another. We did not test this case.

The [synonym map breaker](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter#synonym-graph-tokenizer-circuit-breaker) has been generally available since Stack 9.4. It checks heap usage while building the map. The [parent limit](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/circuit-breaker-settings) defaults to 95% of heap with `indices.breaker.total.use_real_memory: true` and 70% with `false`. If the breaker trips, `lenient: true` leaves an empty map and logs the error. With `false`, the affected index turns red.

<span id="the-time-bomb-in-lenient-false"></span>

<span id="when-an-index-fails-to-reopen"></span>

## When a reopened index cannot serve searches

With `lenient: false`, saving an invalid rule caused a reload failure, yet the existing query still returned one hit. The same query failed after we closed and reopened the index.

| Step | Result |
| --- | --- |
| 1. `lenient: false` index, rule `노트북, 랩탑` | green, search for "노트북" returns 1 |
| 2. Save a rule the analyzer cannot parse (`그리고, 그러나`) | `result: created`. The set retained the rule, but `reload_analyzers_details` reported one failure |
| 3. Search as is | 1. Repeating `_count` alone cannot rule out a cache hit |
| 4. Close and reopen the index | **Red**. In both local 9.6.0 runs, `_open?wait_for_active_shards=0` returned HTTP 200. After a three-second wait, there were no active primary shards and `_count` returned HTTP 503 |
| 5. Delete the bad rule | Still red at the single check two seconds later |
| 6. Close and open again | green, 1 |

Experiment [C](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_c.json) recorded `result: created` alongside `reload_analyzers_details._shards.failed: 1`. The set still contained the bad rule. We did not test restarts or shard relocation. Restore the rule to its last working state and check the allocation failure before considering a reopen. A closed index cannot serve searches.

What you check next depends on the setting.
- With `lenient` at its default (`true` here), the same rule caused no reload failures in either local 9.6.0 run. The reopened index was green and `노트북` returned one hit. That query uses only the old rule. Test a query that needs the new rule as well.
- With `lenient: false`, inspect the update response immediately to identify failed reloads. Even if the [open request](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-open) succeeds, check [index health](https://www.elastic.co/docs/api/elasticsearch/operation/operation-cluster-health) for active primary shards and verify that searches work.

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

When you first create a set, `reload_details` can be empty because no index uses it yet. If an index already using the set is missing from the list, pause the rollout and check the set name and analyzer settings.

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

Reject `cand-1` because the part-of-speech filter removes the terms. With the default `match` operator, `or`, the shared term 이어폰 (earphones) could match `test-1` even without a synonym. Use `operator: "and"` throughout this check. Expect no `test-1` before adding `cand-2` and a hit afterward. After deleting the rule, verify the reload and repeat the search to check that `test-1` disappears again. If interrupted, inspect and clean up any remaining candidate. [`_validate/query`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-validate-query) does not run the search. Before rollout, test required queries and false positives against a copy of the full production configuration.

[Two local runs with 9.6.0 Basic and Nori](https://github.com/Munsik/engineering-notes/tree/a54395b11aa69391d732864e7b221d9389ece86d/labs/editorial-103/rule-check) tested the candidates on the validation index. Both saved `cand-1` with HTTP 201 and reported one failed analyzer reload. After removing that rule, we got zero hits before adding `cand-2`, one hit (`test-1`) with it and zero after deleting it. We did not run the rollout example below.

[In two Elasticsearch 9.6.0 Trial runs](https://github.com/Munsik/engineering-notes/tree/bffb67a8d01fb3ef9878284f891d0e7e215d41bf/labs/editorial-103/tier-and-synonym), we searched for `blue case` against two titles, `navy case` (a) and `red case` (b). The default query matched both products on `case` before we added `blue => navy`, while it was active and after we removed it. With `and`, only a matched while the rule was active. Neither product matched before or after. This test used the `standard` tokenizer. As in the Nori test above, `and` isolates the effect of the rule. Also test the query settings you use in production.

Run all three GET requests below before the change and record the results. Apply the tested rule. This example assumes the ID `earphone` is unused. If the reload fails, stop the rollout and restore the previous version. If it succeeds, bypass the request cache for the first search, clear the cache, then repeat the search normally.

```console
PUT _synonyms/ko-domain/earphone
{ "synonyms": "무선이어폰, 블루투스이어폰" }

GET catalog-v2/_validate/query?explain
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

GET catalog-v2/_search?request_cache=false
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }

POST catalog-v2/_cache/clear?request=true

GET catalog-v2/_search
{ "query": { "match": { "title": { "query": "블루투스이어폰", "operator": "and" } } } }
```

An empty `catalog-v2` returns zero hits. Compare results on an index containing both expected and excluded documents before the change. [Experiment E](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/search/synonyms/results/exp_e.json) tested four candidates and added the two that passed to the test set `lab-syn-prod`. The checks covered analyzer reloads and set contents. This experiment did not test product searches.

| Rule | Validation result | Test set |
| --- | --- | --- |
| `갤럭시, galaxy` | Passed | Added |
| `그리고, 그러나` | `term: 그리고 was completely eliminated by analyzer` | Excluded |
| `무선이어폰, 블루투스이어폰` | Passed | Added |
| `의, 에서` | `term: 에서 was completely eliminated by analyzer` | Excluded |

If an invalid rule remains in the validation set, the validator itself may fail to reopen.

### Frequent rule changes

- Keep the rule file in version control. Validate it in CI and use the API to apply that version. The [change history](../../change/01-change-map/) gives you a version to restore.
- Give each rule a descriptive ID, such as `laptop` or `typo-galaxy`, so you can edit or delete it individually.
- To apply several rules together, use `?refresh=false` for each write and reload the search analyzers on the affected indices at the end. In the test, tokenization changed only after `POST <index>/_reload_search_analyzers`.

```console
PUT _synonyms/ko-brand/model3?refresh=false
{ "synonyms": "모델3, model3" }

# Add each rule the same way with refresh=false

POST catalog-v2/_reload_search_analyzers
POST catalog-v2/_cache/clear?request=true
```

Send `match: model3` to `_validate/query?explain` before and after the reload to see the difference. In two local 9.6.0 runs with the same rule, `모델3` analyzed to `모델`, `3` before the reload and to `model`, `모델`, `3`, `3` after it.

- In this Korean example, use the base noun without particles or suffixes. Match the spelling of any entries in the user dictionary.
- Revalidate the full set after changing the dictionary. The new tokens may prevent existing rules from loading.

<span id="did-batching-still-win-after-reload"></span>

## Batch timing including reload

This comparison included the final analyzer reload, which the batch timer in experiment F omitted. On one local 9.6.0 node, each condition started with a fresh index and the same initial synonym set. We added the same twenty rules, reversing condition order in run two. Summed PUT round trips with `refresh=false` took 486.400 / 448.752 ms and final reload took 14.171 / 6.057 ms. The batches took 500.571 and 454.809 ms in total. Refreshing after each update took 582.975 and 536.212 ms, respectively.

For `모델3` the `model` token was absent before the batch reload. Favor individual refreshes when visibility cannot wait. For long update cycles try batching and verify tokens afterward. Two trials cannot predict production savings. Totals sum API round trips and exclude analysis probes and end-user search latency.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [Archived code](https://github.com/Munsik/engineering-notes/tree/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay) · [syn1.json](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay/results/syn1.json) · [syn2.json](https://github.com/Munsik/engineering-notes/blob/19588ce0ab68f0f2a7700c61dfce04e1e1add90d/labs/replay/results/syn2.json)

## Keeping the original rule

Product `a` has the title `laptop`. The existing rule, `old`, maps `notebook => laptop`. You want to add `new`, which maps `portable => laptop`. Before reading the results, write down which queries should find `a` after a rollback and which should find it after a successful rollout.

[Two local runs on Elasticsearch 9.6.0 Basic](https://github.com/Munsik/engineering-notes/tree/313d9851bc8b56ac38c3492eb34ae4cd3abbce5a/labs/editorial-103/keep-matches) used the `standard` tokenizer, lowercase filtering and a search-time `synonym_graph`. Each step included one search per term with the request cache disabled. Both runs returned the same document IDs.

| Changes in order | `notebook` | `portable` |
| --- | --- | --- |
| 1. Start with the original rule | `a` | None |
| 2. Replace the set with only the new rule | None | `a` |
| 3. Replace the set with both rules | `a` | `a` |
| 4. Restore the original rule alone | `a` | None |
| 5. Add the new rule under a separate ID | `a` | `a` |

In step 2, the `lookup` analyzer on `titles` reloaded and the two queries still returned one hit in total. Reading the set revealed the missing rule. Searching for `notebook` revealed the missing product. Compare steps 4 and 5 to [decide whether to resume the rollout](#key-takeaway).

This test had no second product to check for false positives and no searches with normal cache settings. For each version, record the queries, required and excluded IDs, and how many results to inspect. Defer the decision if the [search response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search) shows `timed_out: true` or `_shards.failed` above zero. A product missing from the first page may appear on a later page.

## Decision guide

Retest Korean product names with your Nori settings. If documents are still missing after you account for spelling differences, review [how you retrieve candidates](../06-retrieval-layer/).

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**If an existing query loses a required product, pause the synonym rollout.** The two queries still returned one hit in total, but only `portable` found product `a`. The original query, `notebook`, had stopped working.

To check the rollback, compare the stored rule IDs and definitions with the previous version and restore that version. In this example, only `notebook` should find `a`. Zero hits for `portable` are expected. Keep the new rollout on hold.

To resume the rollout, test both rules together. Both queries must find `a`. After each rollback or update, verify that the affected analyzers reloaded. Bypass the request cache, clear it, and repeat the searches normally. On the new version, both searches for each query must return every required ID and no excluded IDs. A reload failure, search timeout, or shard failure blocks the rollout.

</aside>

| Situation | Recommendation |
| --- | --- |
| Word split wrongly | User dictionary, applied on the reindex schedule |
| Same meaning, different spelling | Search-time `synonym_graph` with the Synonyms API |
| A few frequent typos | One-way rule (`typo => correct`) |
| Unpredictable typos, words with similar meaning | fuzziness, semantic search. Measure in the search quality stage |
| `decompound_mode` in the search analyzer | Consider `discard` or `none`. In this test, `mixed` dropped rules with compound nouns |
| `lenient` | Validate with `false`. If serving with `true`, check required queries after reload |
| Right after applying rules | Verify reload targets and failure count, clear the request cache and compare actual hit IDs |
| Large rule sets | Check heap usage and the parent breaker limit. Split sets by domain and use multiple sets per filter on 9.5 and later |
| Bulk changes | Add with `refresh=false` and reload once |
| 9.4 or earlier | Keep rules in one set. Do not chain filters |

## References

- [Configure synonyms in Elasticsearch](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms)
- [Synonym graph token filter](https://www.elastic.co/docs/reference/text-analysis/analysis-synonym-graph-tokenfilter)
- [Create or update synonyms set API examples](https://www.elastic.co/docs/solutions/search/full-text/create-update-synonyms-api-example)
- [Create or update a synonym set API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-synonyms-put-synonym)
- [Reload search analyzers API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
- [Shard request cache](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache)
- Search Labs: [Update your synonyms in Elasticsearch: Introducing the synonyms API](https://www.elastic.co/search-labs/blog/update-synonyms-elasticsearch-introducing-synonyms-api)
- Search Labs: [Elasticsearch synonyms: Phrase synonyms using the synonyms API](https://www.elastic.co/search-labs/blog/phrase-synonyms-api)
