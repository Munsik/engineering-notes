---
title: "Updating Elasticsearch synonyms at search time without reindexing"
description: "Search-time synonyms add alternative terms without rewriting indexed tokens. Test the rules with Nori and check cached results before rolling out changes."
translatedFrom: 0a4a480c0144763850ce18e7ea2931b819e48ebe
sidebar:
  label: 05. Synonyms API
  order: 5
---

A product indexed as 노트북 should also match 랩탑. Do you need to reindex? If the [Korean tokens](../04-korean-analysis/) are correct, try expanding synonyms at search time and check the original terms as well.

:::note[Scope]
- Elasticsearch 9.5.x with the analysis-nori plugin. The official documentation was rechecked in November 2026. Multiple synonym sets in one filter and the rule count setting are available from 9.5.
- Measurements were taken on a local single-node Elasticsearch 9.5.7 (1 vCPU, 1GB JVM heap, security off). Test code and results are in [`labs/search/synonyms/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/synonyms). Follow-up measurements (experiment H) used the same steps on Elastic Cloud Hosted 9.5.5 and are marked "ECH 9.5.5" in the text.
- The Dev Tools requests in this article are collected in [`labs/search/console/05-synonyms.console`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). I ran all of them on ECH 9.5.5.
- The analyzer is the [recommended setup from 04](../04-korean-analysis/#recommended-setup), with synonyms added only to the search analyzer.
- Two local trials on Elasticsearch 9.6.0 covered batch updates of 20 rules. On December 20, 2026 we ran two separate trials with a cache bypass control.
:::

[Key takeaway](#key-takeaway)

## Dictionary versus synonyms

The two fix different things and take effect in different ways.

| | User dictionary | Synonyms |
| --- | --- | --- |
| Fixes | Wrongly split morphemes (오픈서치 split into 오픈 and 서치) | The same word written differently (노트북 and 랩탑 for laptop, 갤럭시 and galaxy), typos |
| Applies in | The tokenizer, at both index and search time | A token filter in the search analyzer |
| Takes effect | After reopening the index and reindexing | Right away through the Synonyms API |
| Cadence | Scheduled batches (aligned with the reindex schedule) | Any time |

When a search term returns nothing, this is the order I use to sort it out.

```mermaid
flowchart TD
  A["Search term with no results or wrong results"] --> B["Compare search term and document tokens with _analyze"]
  B --> C{"Word split wrongly?"}
  C -->|"Yes"| D["User dictionary candidate<br/>apply at the next reindex"]
  C -->|"No"| E{"Same meaning, different spelling?"}
  E -->|"Yes"| F["Synonym rule<br/>apply right after validation"]
  E -->|"No"| G{"Typo or spelling variant?"}
  G -->|"A few frequent ones"| H["One-way synonym<br/>(겔럭시 => 갤럭시)"]
  G -->|"Many unpredictable ones"| I["fuzziness, semantic search<br/>(search quality stage)"]
```

You can also block a word that belongs in the dictionary with a synonym for now and move it into the dictionary at the next reindex. In that case, check after the dictionary change whether the synonym rule is still needed. A dictionary change also changes how synonym rules are analyzed.

## Search-time synonyms and the Synonyms API

The official documentation recommends search-time synonyms in most cases. Index-time synonyms need a reindex for every rule change and affect storage and scoring statistics ([Configure synonyms](https://www.elastic.co/docs/solutions/search/full-text/search-with-synonyms#synonyms-index-search-time)).

There are four places to keep rules.

| Method | How changes apply | Use |
| --- | --- | --- |
| Synonyms API (`synonyms_set`) | Analyzers using the set reload automatically when a rule changes | The default for production. Search analyzer only |
| Kibana Synonyms UI | Manages the same set on screen, reloads automatically | When operators manage rules themselves |
| File (`synonyms_path`) | Sync the file on every node, then call the reload API | Only when you really need index-time synonyms |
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
- With `updateable: true`, the filter becomes search-analyzer only, and the analyzer reloads when rules in the set change.
- A `synonyms_set` array (several sets) is available from 9.5, up to 100 per filter. The official documentation advises against chaining several `synonym_graph` filters. On 9.4 and earlier, keep the rules in one set.
- Each set holds 100,000 rules by default. From 9.5, change it with `synonyms.max_synonym_rules`.
- The set has to exist before the index. If you create an index that references a missing set, the index ends up half-created and unusable.
- Managing sets needs the `manage_search_synonyms` cluster privilege.
- Check the result with `_validate/query?explain`. With the same analyzer chain as above, "겔럭시" became `title:갤럭시` and "galaxy" became `Synonym(title:galaxy title:갤럭시)` (measured on ECH 9.5.5).

![The result of `_validate/query?explain`. With the rule applied, the search term galaxy becomes `Synonym(title:galaxy title:갤럭시)`.](../../../../assets/search/validate-query-synonym.jpg)

### Rule formats

| Format | Example | Behavior |
| --- | --- | --- |
| Equivalent (both ways) | `노트북, 랩탑` | Searching either word finds both (`expand: true` is the default) |
| One-way | `겔럭시 => 갤럭시` | Replaces the left side with the right side. Used for typo correction |
| Multi-word | `무선 이어폰, 블루투스 이어폰` | `synonym_graph` handles it as a graph |

![The format choice when adding a rule in the Synonyms page. Equivalent is a two-way rule, Explicit is a one-way `=>` rule.](../../../../assets/search/synonyms-ui-rule-type.jpg)

Use these requests to view and change sets and rules. Adding or deleting a single rule also reloads the analyzers that use the set.

```console
# List of sets and the rule count for each
GET _synonyms

# All rules in a set, and a single rule
GET _synonyms/ko-domain
GET _synonyms/ko-domain/laptop

# Change one rule only
PUT _synonyms/ko-domain/laptop
{ "synonyms": "노트북, 랩탑, 랩톱" }

# Delete one rule
DELETE _synonyms/ko-domain/laptop
```

Each word in a rule is also analyzed by the chain in front of the synonym filter (Nori tokenizer, part-of-speech filter, lowercase). So whether a rule works depends on how its words come out of the analyzer. Every trap below starts here.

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
POST catalog/_cache/clear?request=true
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
| 3. Search as is | 1. Keeps running on the previous analyzer |
| 4. Close and open the index (same as a restart or shard relocation) | **RED**. Search fails |
| 5. Delete the bad rule | Still RED |
| 6. Close and open again | green, 1 |

The bad rule stays saved in the set. Nothing happens at first, and then the index fails to open on the next node restart or shard relocation. The official documentation also says that with `lenient: false`, an invalid rule prevents the index from reopening. The API documentation's statement that invalid rules return an error seems to refer to rule format errors. A rule the analyzer could not handle was saved with a 200 (measured).

Both settings carry risk.
- With `lenient: true`, the index can stay available with a missing synonym. Check a query that needs that rule.
- With `lenient: false`, the invalid rule remained in the set in this test. The index failed to reopen.

If availability comes first, validate with `lenient: false` in isolation, then deploy with `true`. If losing a required synonym is unacceptable, hold the change until every required query passes against the candidate set. Restore the last working set if those queries fail after rollout.

## A safe change procedure

Keep a validation-only index and a validation-only set. The validation index has the same analyzer chain as production, differs only in `lenient: false`, and references only the validation set.

```mermaid
flowchart LR
  A["Candidate rule"] --> B["PUT to the validation set"]
  B --> C{"Reload failure on<br/>the validation index?"}
  C -->|"Yes"| D["Record the cause, fix the rule"]
  C -->|"No"| E["Delete from the validation set"]
  D --> E
  E --> F["PUT to the production set"]
  F --> G["Clear the request cache"]
  G --> H["Check the result with _validate/query"]
```

Walking through the same steps by hand in Dev Tools looks like this. The validation index `syn-validator` uses the same analysis settings as the production index, except that its `ko_syn` filter has `"synonyms_set": "syn-validate"` and `"lenient": false`.

```console
# 1. First check that the validation index is green
GET _cluster/health/syn-validator?wait_for_status=green&timeout=30s

# 2. Put the candidate into the validation set and look only at failures
PUT _synonyms/syn-validate/cand-1?filter_path=result,reload_analyzers_details._shards.failures
{ "synonyms": "그리고, 그러나" }

# 3. Delete it right away, pass or fail. If it stays, later candidates show its failure too, and the validation index goes RED on the next open
DELETE _synonyms/syn-validate/cand-1

# 4. Put only rules that passed into the production set
PUT _synonyms/ko-domain/earphone
{ "synonyms": "무선이어폰, 블루투스이어폰" }

# 5. Clear the request cache that holds old results, then check the result
POST catalog/_cache/clear?request=true

GET catalog/_validate/query?explain
{ "query": { "match": { "title": "블루투스이어폰" } } }
```

If the response to step 2 has a failure with `"index": "syn-validator"` and `failed to build synonyms`, the rule does not go into the production set. A rule that passes leaves only `{ "result": "created" }`. In step 5, "블루투스이어폰" became `(title:"무선 이어폰" title:"블루투스 이어폰")` (ECH 9.5.5).

This is the function I use to run the same steps from a script.

```python
def validate(rule_id, rule, val_set="syn-validate", val_index="syn-validator"):
    r = es.put(f"/_synonyms/{val_set}/{rule_id}", {"synonyms": rule})
    failures = [f for f in r["reload_analyzers_details"]["_shards"].get("failures", [])
                if f["index"] == val_index]
    es.delete(f"/_synonyms/{val_set}/{rule_id}")   # delete it whether it passed or failed
    return not failures, failures
```

I filtered four candidate rules through this procedure.

| Rule | Validation result | Production set |
| --- | --- | --- |
| `갤럭시, galaxy` | Passed | Added |
| `그리고, 그러나` | `term: 그리고 was completely eliminated by analyzer` | Excluded |
| `무선이어폰, 블루투스이어폰` | Passed | Added |
| `의, 에서` | `term: 에서 was completely eliminated by analyzer` | Excluded |

The validation rule is deleted right away, so the validation index does not go RED. The validation index itself, however, needs a valid seed rule when it is created. Once I used a word whose middle the part-of-speech filter removes as the seed, and the validation index failed to open. Check that the validation index is green first.

Other rules I follow in production:

- Keep the source of truth for rules in a repository. Do not type rules into the Synonyms API by hand. Validate the rule file from the repository in CI, then apply it through the API. Change history and rollback become easier ([Change management 01](../../change/01-change-map/)).
- Give rule IDs meaning. IDs such as `laptop` or `typo-galaxy` make it easy to change or delete one rule at a time.
- Reload once for bulk changes. Add each rule with `?refresh=false` and call the reload API at the end. In the test, rules added with `refresh=false` did not apply until the reload, and applied after `POST <index>/_reload_search_analyzers`.

```console
PUT _synonyms/ko-brand/model3?refresh=false
{ "synonyms": "모델3, model3" }

# Add each rule the same way with refresh=false

POST catalog/_reload_search_analyzers
```

Sending `match: model3` to `_validate/query?explain` before and after the reload shows the difference. Before the reload it was `title:model title:3`; after, `(title:"모델 3" title:"model 3")` (ECH 9.5.5).

- Write rules in the form the analyzer leaves behind. Avoid forms with particles or suffixes attached and use the base noun. For words in the dictionary, use the dictionary form.
- Revalidate the whole set after a dictionary change. Rules are analyzed by the same chain, so existing rules can drop out after a dictionary change.

<span id="did-batching-still-win-after-reload"></span>

## Batch timing including reload

On local 9.6.0 each condition started with a fresh index and the same initial dictionary. We added the same twenty rules, reversing condition order in run two. Summed PUT round trips with `refresh=false` took 486.400 / 448.752 ms and final reload took 14.171 / 6.057 ms. Totals of 500.571 / 454.809 ms beat per-update refresh at 582.975 / 536.212 ms in both runs.

For `모델3` the `model` token was absent before the batch reload. Favor individual refreshes when visibility cannot wait. For long update cycles try batching and verify tokens afterward. Totals sum API round trips and exclude analysis probes and end-user search latency.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [syn1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn1.json) · [syn2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/syn2.json)

## Decision guide

One English document isolated the rule change. Replacing `notebook` with `portable` as a synonym of `laptop` added the new match and lost the old one without reindexing. The original term still matched. Korean tokenization needs a separate test. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Test a new synonym alongside queries that should remain unchanged.**

After a rule replacement, the new expression matched but the previous one stopped matching. Check the Nori tokens, then repeat the same `size: 0` search with and without caching. If only the bypass gives the expected result, clear the index’s request cache and retest. Hold the release if a required query still fails.

</aside>

| Situation | Recommendation |
| --- | --- |
| Word split wrongly | User dictionary, applied on the reindex schedule |
| Same meaning, different spelling | Search-time `synonym_graph` with the Synonyms API |
| A few frequent typos | One-way rule (`typo => correct`) |
| Unpredictable typos, words with similar meaning | fuzziness, semantic search. Measure in the search quality stage |
| `decompound_mode` in the search analyzer | `discard` or `none`. With `mixed`, compound-noun rules drop out |
| `lenient` | Validate with `false`. If serving with `true`, check required queries after reload |
| Right after applying rules | `_cache/clear?request=true`, then check with `_validate/query?explain` |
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
