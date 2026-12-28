---
title: "Korean search in Elasticsearch with Nori and user dictionaries"
description: "Use _analyze to inspect compounds and prefixes. After an index-time dictionary change, reindex existing documents to replace their stored tokens."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 04. Korean analyzer
  order: 4
tags: [korean, search]
measuredVersions: ["9.5.5", "9.5.7", "9.6.0"]
lastReviewed: '2026-12-28'
---

You changed only how the search analyzer splits Korean queries. A search for 폰 (phone) still returns the same number of products, but a phrase search for 휴대폰케이스 (phone case) now returns nothing. Compare the words and positions Nori produces for the indexed title and the query. If you also reindex the titles, check which products each phrase returns from the new index before moving the search alias.

:::note[Scope]
- The original tests used Elasticsearch 9.5.x with analysis-nori. We rechecked analysis and dictionary deployment requirements on December 25, 2026. For self-managed clusters, install the [plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori) version that matches Elasticsearch on every node and restart each node.
- The [original experiments](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis) ran once each. A–G used a local Elasticsearch 9.5.7 node (1 vCPU, 1 GB JVM heap, security disabled, Basic). H used Elastic Cloud Hosted (ECH) 9.5.5. The catalog contains 100,000 synthetic products with made-up brands.
- The [Dev Tools examples](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console) in `04-korean-analysis.console` create and delete test indices. Use an isolated environment, check for name collisions and stop after creating `lab-catalog-v2`. Follow the [checks below](#rolling-out-a-change) before switching.
- Morphological analysis follows the mecab-ko-dic dictionary that Nori uses. The tokens below come from this version, and some words may be analyzed differently in other versions.
- Two local 9.6.0 runs covered A, B, C and H. Results for D–G apply only to the original 9.5.7 run. For the decision to switch, we use separate 9.6.0 tests of phrase matches on the new index with Basic and alias targets with Trial.
:::

[Key takeaway](#key-takeaway)

## How an analyzer is built

An analyzer turns text into tokens in three stages ([Anatomy of an analyzer](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer)).

```mermaid
flowchart LR
  A["Original text"] --> B["char filter<br/>(character replacement, HTML stripping)"]
  B --> C["tokenizer<br/>(nori_tokenizer)"]
  C --> D["token filter<br/>(part of speech, Hanja reading, lowercase, synonyms)"]
  D --> E["token<br/>(stored in the inverted index or used for search)"]
```

- The same analyzer runs at index time (documents) and at search time (search terms). To change only the search side, set a separate `search_analyzer` ([Index and search analysis](https://www.elastic.co/docs/manage-data/data-store/text-analysis/index-search-analysis)).
- With the default [`match`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query) operator, one matching query token can be enough. For `match_phrase`, check token positions too.
- `keyword` fields use a `normalizer` (lowercasing and similar) instead of an analyzer.
- Check the result with the `_analyze` API. With `"explain": true` and `"attributes": ["posType", "leftPOS", "morphemes"]`, you also see the parts of speech Nori assigned ([nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)).

[On self-managed 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/5e814413bea8e9a95dfbc5060e506b846d96b1c6/labs/editorial-103/page-and-position), we indexed 도시 교통 and 도시 버스 교통 with the default Nori analyzer. 도시 was at position 0 in both titles. 교통 was at position 1 in the first and 2 in the second. When we increased the allowed position difference (`slop`) from 0 to 1 in a [phrase query](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query-phrase) for 도시 교통, the second title matched too. Setting it back to 0 left only the first title. A fresh node gave the same results. If the words must be adjacent, test a title with an intervening word.

```console
GET _analyze
{
  "tokenizer": "nori_tokenizer",
  "text": "로봇청소기와 공기청정기를 같이 샀어요",
  "attributes": ["posType", "leftPOS"],
  "explain": true
}
```

Run the request and inspect `leftPOS` (part of speech) and `posType` (morphological type) under `detail.tokenizer.tokens`. [Experiment A](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_a.json) preserves the token lists for that sentence. The `discard` tokenizer alone kept the particles 와 and 를. The default `nori` analyzer dropped both. The saved lists omit the individual tag values.

## One sentence, five ways

The `nori` analyzer combines `nori_tokenizer`, the part-of-speech filter (`nori_part_of_speech`), Hanja reading conversion (`nori_readingform`) and lowercasing ([nori analyzer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-analyzer)). The three `nori_tokenizer` columns in the table use the tokenizer alone, so particles and endings remain.

| Sentence | standard | `nori` analyzer | tokenizer `discard` (default) | tokenizer `mixed` | tokenizer `none` |
| --- | --- | --- | --- | --- | --- |
| 엘라스틱서치를 도입한 은행 | 엘라스틱서치를, 도입한, 은행 | 엘라스틱, 서치, 도입, 은행 | 엘라스틱, 서치, 를, 도입, 하, ᆫ, 은행 | 엘라스틱, 서치, 를, 도입, 한, 하, ᆫ, 은행 | 엘라스틱, 서치, 를, 도입, 한, 은행 |
| 삼성전자 갤럭시 휴대폰케이스 | 삼성전자, 갤럭시, 휴대폰케이스 | 삼성, 전자, 갤럭시, 휴대, 폰, 케이스 | 삼성, 전자, 갤럭시, 휴대, 폰, 케이스 | 삼성전자, 삼성, 전자, 갤럭시, 휴대폰, 휴대, 폰, 케이스 | 삼성전자, 갤럭시, 휴대폰, 케이스 |
| 로봇청소기와 공기청정기를 같이 샀어요 | 로봇청소기와, 공기청정기를, 같이, 샀어요 | 로봇, 청소, 기, 공기, 청정기, 사 | 로봇, 청소, 기, 와, 공기, 청정기, 를, 같이, 사, 았, 어요 | 로봇, 청소기, 청소, 기, 와, 공기, 청정기, 를, 같이, 샀어요, 사, 았, 어요 | 로봇, 청소기, 와, 공기, 청정기, 를, 같이, 샀어요 |
| 가곡역 근처 맛집 | 가곡역, 근처, 맛집 | 가곡, 역, 근처, 맛, 집 | 가곡, 역, 근처, 맛, 집 | 가곡역, 가곡, 역, 근처, 맛집, 맛, 집 | 가곡역, 근처, 맛집 |

The sentences mean "a bank that adopted Elasticsearch", "Samsung Electronics Galaxy phone case", "I bought a robot vacuum and an air purifier together" and "restaurants near Gagok station".

- The [standard analyzer](https://www.elastic.co/docs/reference/text-analysis/analysis-standard-analyzer) follows Unicode word boundaries. Here it keeps the particle attached, so the token 엘라스틱서치를 does not match 엘라스틱서치.
- `discard` splits words registered as compound nouns in the dictionary (삼성전자, 휴대폰, 가곡역) and drops the original form. `none` does not split, and `mixed` emits both the original and the parts.
- With the tokenizer alone and no part-of-speech filter, particles and endings such as "를", "와" and "았" remain as tokens. Check cases where a prefix changes the meaning before enabling the filter.

Compare the three modes on synthetic sentences you can share. These `_analyze` requests inspect tokens without creating an index.

```console
POST _analyze
{ "analyzer": "nori", "text": "엘라스틱서치를 도입한 은행" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "discard" }, "text": "삼성전자 갤럭시 휴대폰케이스" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "mixed" }, "text": "삼성전자 갤럭시 휴대폰케이스" }

POST _analyze
{ "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "none" }, "text": "삼성전자 갤럭시 휴대폰케이스" }
```

[In two local 9.6.0 Basic runs](https://github.com/Munsik/engineering-notes/tree/8a613d0c803ce6225110dd9a980a1715031deb5e/labs/editorial-103/field-visibility), we indexed three titles and ran a `match` query for 도시 (city). With `standard`, the query found 도시 and 도시,교통 but missed 도시를. The comma separated the words, while the particle 를 stayed attached. With `nori`, 도시를 yielded 도시, so all three titles matched. Decide which document IDs should match in your own catalog before choosing how to handle particles.

If only new documents match, see the [Key takeaway](#key-takeaway) for when to reindex.

## How decompound_mode changes search

[Experiment C](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_c.json) compared three Nori modes and the standard analyzer on 100,000 synthetic products. The expected counts reflect the chosen categories. For the query 폰 (phone), I counted smartphones (7,173) and phone cases (7,131). A substring test would also include wireless earphones (무선이어폰, 7,204). Matching the expected count alone does not prove that the same products matched.

The 폰 row uses the three same-mode controls in [experiment G](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_g.json). The standard analyzer was not recorded for this query.

| Search term | Expected count | standard | `discard` | `mixed` | `none` |
| --- | --- | --- | --- | --- | --- |
| 이어폰 (earphones) | 7,204 | 0 | 7,204 | 7,204 | 7,204 |
| 무선 이어폰 (wireless earphones) | 7,204 | 0 | 7,204 | 7,204 | 7,204 |
| 청소기 (vacuum) | 7,015 | 0 | 7,015 | 7,015 | 7,015 |
| 휴대폰 (mobile phone, `match`) | 7,131 | 0 | **14,304** | 7,131 | 7,131 |
| 휴대폰 (`match_phrase`) | 7,131 | 0 | 7,131 | 7,131 | 7,131 |
| 폰 (phone) | 14,304 | No record | 14,304 | 14,304 | **0** |

| Index size (inverted index) | standard | `discard` | `mixed` | `none` |
| --- | --- | --- | --- | --- |
| `title` | 0.50MB | 0.96MB | 1.08MB | 0.82MB |
| `description` | 1.64MB | 2.12MB | 2.64MB | 1.80MB |

- `discard` splits 휴대폰 into `휴대` and `폰`. The default OR query can also match 스마트폰 (smartphone) on `폰`. In the 100,000-product catalog, `match` returned 14,304 hits and `match_phrase` returned 7,131. [Experiment H](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_h.json) used 50 phone cases and 50 smartphones on ECH 9.5.5. The default `match` returned 100 hits. Requiring both tokens with either `operator: "and"` or `minimum_should_match: "100%"` returned 50 hits each. The phrase query also returned 50.
- With `none`, 휴대폰 matched 7,131 documents. The shorter query 폰 returned none.
- With `mixed`, both counts matched expectations. Its `description` inverted index used 2,635,837 bytes, about 24% more than the 2,118,536 bytes for `discard` (1 MB = 1,000,000 bytes). [Article 05](../05-synonyms/#when-rules-drop-out-with-nori) shows how a compound can make a rule disappear when the search analyzer uses `mixed` with `lenient: true`.

### Different modes for indexing and search

[Experiment G](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_g.json) held the index analyzer at `mixed` and compared `discard` with `none` at search time. The table shows counts from one 9.5.7 run. The record does not identify the missing products by ID.

| Search term | Index `mixed` / search `discard` | Index `mixed` / search `none` |
| --- | --- | --- |
| 휴대폰 (`match`) | 14,304 | 7,131 |
| 폰 | 14,304 | 14,304 |
| 휴대폰케이스 (phone case, `match_phrase`) | 7,131 | **0** |

With `mixed` at index time, switching the search analyzer from `discard` to `none` kept the 폰 count at 14,304 but took the phrase 휴대폰케이스 from 7,131 hits to zero. The tokenizer can emit the original word across multiple positions. [Indexing ignores its positionLength](https://www.elastic.co/docs/manage-data/data-store/text-analysis/token-graphs). Examine the positions of 휴대폰 and 케이스 on both sides. With `mixed` on both sides, the same phrase returned 7,131 hits. Test a partial word and a phrase before changing the search analyzer.

[ECH 9.6.0 token check](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103/nori). I analyzed 14 categories and two queries twice, reversing the analyzer order. All four token sequences repeated. For 휴대폰케이스, a separate check put 케이스 at position 2 with `mixed` and 1 with `none`. The standard analyzer kept 스마트폰 and 휴대폰케이스 whole. This check measured tokens. The number of hits for 폰 with the standard analyzer on 9.5.7 remains unknown.

## The part-of-speech filter and default stoptags

`nori_part_of_speech` removes tokens with the listed parts of speech. The official documentation warns that the default includes prefixes (`XPN`), so "비급여" (non-covered, as in medical billing) is analyzed as "급여" (covered) ([nori_part_of_speech](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)).

The same problem can reverse the meaning.

| Sentence | `nori` default | Word added to user dictionary | `XPN` removed from stoptags |
| --- | --- | --- | --- |
| 비급여 항목 안내 (guide to non-covered items) | 급여, 항목, 안내 | 비급여, 항목, 안내 | 비, 급여, 항목, 안내 |
| 비정상 종료와 재시작 (abnormal shutdown and restart) | 정상, 종료, 시작 | 비정상, 종료, 시작 | 비, 정상, 종료, 재, 시작 |

In [experiment B](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_b.json), default `nori` reduced 비정상 종료와 재시작 (abnormal shutdown and restart) to 정상 (normal), 종료 (shutdown) and 시작 (start). In [experiment H](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_h.json), adding 비정상 to the dictionary kept that word intact. The prefix 재 (re-) still disappeared from 재시작. If both distinctions matter, test 재시작 as a separate query too.

If a search for 정상 종료 (normal shutdown) also finds 비정상 종료 (abnormal shutdown), compare the two token streams above.

- Adding 비정상 as a single word to `user_dictionary_rules` kept it intact as one token.
- Removing the prefix tag `XPN` from `stoptags` retained 비 (non-), but 정상 and 종료 still followed it in sequence. A phrase query for 정상 종료 can still match.

When a status must equal 정상 (normal), compare the entire value. In a [test with two labels](https://github.com/Munsik/engineering-notes/tree/d673d29a720619e2f18c82f976c717a6f15f03cb/labs/editorial-103/identity-check), the default Nori analyzer reduced both 정상 and 비정상 (abnormal) to 정상. A `match` query for 정상 returned both documents. A `term` query for the same value on a `keyword` subfield returned only 정상. Both runs on self-managed Elasticsearch 9.6.0 Basic gave the same results. Whole-value matching would miss the word inside a longer sentence.

### Do not copy the default list from the documentation

To change `stoptags`, you copy the default list and remove a few entries. But the default list in the official documentation (`IC`, `MAG`, `MAJ`, `MM`, `SP`, `SSC`, `SSO`, `SC`, `SE`, `XPN`, `XSA`, `XSN`, `XSV`, `UNA`, `NA`, `VSV`) leaves out endings (`EP`, `EF`, `EC`, `ETN`, `ETM`) and particles (`JKS`, `JKC`, `JKG`, `JKO`, `JKB`, `JKV`, `JKQ`, `JX`, `JC`).
[Experiment B](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/run.py#L53-L73) compared a list based on Lucene’s `KoreanPartOfSpeechStopFilter.DEFAULT_STOP_TAGS` with the list in the documentation, removing `XPN` from each. The Lucene list used in the test includes endings and particles.

| stoptags | "비정상 종료와 재시작" |
| --- | --- |
| Not set (Lucene default) | 정상, 종료, 시작 |
| Documentation list without `XPN` | 비, 정상, 종료, **와**, 재, 시작 |
| Lucene list without `XPN` | 비, 정상, 종료, 재, 시작 |

With the documentation list, the particle "와" (and) remained as a token. When you write `stoptags` yourself, start from the Lucene list.

```json
"stoptags": ["EP", "EF", "EC", "ETN", "ETM", "IC", "JKS", "JKC", "JKG", "JKO", "JKB", "JKV", "JKQ", "JX", "JC",
             "MAG", "MAJ", "MM", "SP", "SSC", "SSO", "SC", "SE", "XSA", "XSN", "XSV", "UNA", "NA", "VSV"]
```

This is the Lucene default with only `XPN` removed.

### Numbers and Hanja

- `nori_number` turns both "삼천이백" (three thousand two hundred, in Korean words) and "３.２천" into `3200`. As the official documentation says, use it with `discard_punctuation: false` to keep the decimal point ([nori_number](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-number)).
- [`nori_readingform`](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-readingform) converts Hanja (Chinese characters) to their Hangul reading. "鄕歌" became `향가`.

## User dictionary

New words, brands, product names and internal terms that are not in mecab-ko-dic go into a user dictionary. Write one noun per line, and for a compound noun add the parts it should split into ([nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)).

```text
오픈서치
세종시 세종 시
```

| Method | Setting | Advantage | Watch out |
| --- | --- | --- | --- |
| File | `user_dictionary: "userdict_ko.txt"` (relative to the config directory) | Index settings stay light even with a large dictionary | Every node needs the same file. On ECH it is uploaded as a bundle |
| Inline | `user_dictionary_rules: ["오픈서치", "세종시 세종 시"]` | Versioned together with the index template. No file to distribute | Stored in index settings and the cluster state |

Before adding words to the dictionary, pass inline rules and the part-of-speech filter to `_analyze` to preview the result. Existing indices and cluster settings do not change.

```console
POST _analyze
{
  "tokenizer": { "type": "nori_tokenizer", "decompound_mode": "discard", "user_dictionary_rules": ["오픈서치", "비정상"] },
  "filter": ["nori_part_of_speech", "lowercase"],
  "text": "오픈서치에서 비정상 종료와 재시작"
}
```

We did not keep the response to this request. In separate records, the dictionary words 오픈서치 (experiment D below) and 비정상 (experiment H) each stayed a single token, and the default part-of-speech filter removed "재", which is not in the dictionary. Run the request and check for `오픈서치`, `비정상`, `종료` and `시작`.

Duplicate dictionary entries cause an error by default. Set `lenient: true` to ignore duplicates. If you need a dictionary file, check the [restrictions for your deployment](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files).

- On self-managed clusters, put the same file in the config directory of every node. When the file changes, every node has to be updated.
- On ECH, upload dictionary files as a bundle extension. The official documentation warns that if a bundle referenced by a mapping is removed during an upgrade, new nodes cannot recover the cluster state, even when the referencing index is empty and unused ([Upload custom plugins and bundles](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles)).
- On Elastic Cloud Enterprise (ECE), upload a bundle. On Elastic Cloud on Kubernetes (ECK), mount a ConfigMap or Secret.
- Serverless includes Nori as a [core analysis plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-plugins). You cannot upload custom plugins, bundles, or dictionary files. Specify words inline using `user_dictionary_rules` on the `nori_tokenizer` in the [create index API](https://www.elastic.co/docs/api/elasticsearch-serverless/operation/operation-indices-create). Check the tokens and phrase results in a separate index. We did not test Serverless.

We installed Nori on self-managed 9.6.0 Basic for the three-title test. On Hosted, enable Nori from the plugin list if it appears for your version. The [Gold, Platinum, or Enterprise requirement](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/add-plugins-extensions) applies to custom plugin uploads. All tiers, including Standard, support dictionary bundles. The upload guide above limits archives to 8 GB on Platinum and Enterprise and 20 MB on other tiers. Even within those limits, uploads over 200 MB require the API.

## What happens when the user dictionary changes

The analyzer reads the dictionary when the index opens and does not read it again. After a dictionary change, the tokens of documents already indexed stay as they were ([Dictionary update behavior for CJK analyzers](https://www.elastic.co/blog/dictionary-update-behavior-for-elasticsearch-cjk-language-analyzers)).

[Experiment D](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/korean-analysis/results/exp_d.json) indexed one document, 오픈서치에서 이관한 사례. The token probe used 오픈서치에서, including the particle. The phrase query used 오픈서치. This example comes from a single 9.5.7 run. For a cutover, check document IDs as well, as in the 도시교통 test below.

| Step | Tokens for 오픈서치에서 | `match_phrase` hits |
| --- | --- | --- |
| 1. No dictionary | 오픈, 서치, 에서 | 1 |
| 2. Try changing the dictionary on an open index | | 400 error (setting cannot change on an open index) |
| 3. Close, add "오픈서치" to the dictionary, open | 오픈서치, 에서 | **0** |
| 4. After `_update_by_query` | Not measured | 1 |

After the index reopened, the tokens changed and the same phrase no longer found the document. Experiment D recorded analysis output and hit counts. It did not capture tokens after the document update or the IDs returned by the searches.

Running [`_analyze`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-analyze) today applies the current settings. Check whether the field [stored term vectors](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/term-vector) at index time. Without stored vectors, [`_termvectors`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-termvectors) may compute them on demand. In that case, reconstruct the analysis from the original text, dictionary and settings. If those are missing too, leave the cause unresolved.

In the [도시교통 (urban transportation) test](https://github.com/Munsik/engineering-notes/tree/b03f8da93f5791b30bde6c10e269db77bb8d0471/labs/editorial-103/stored-terms), we indexed one synthetic title with ID `a` on each fresh node running self-managed Elasticsearch 9.6.0 Basic. The [test plan](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/plan.ko.md) specified the expected IDs for two queries on each index in advance. In [run 1](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/run1.json) and [run 2](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/editorial-103/stored-terms/run2.json), reindexing returned 1 for `created`, 0 for `version_conflicts` and an empty `failures` array.

On both indices, analyzing 도시교통 with `splitko` produced 도시 at position 0 and 교통 at position 1. With `wholeko`, only 도시교통 appeared at position 0. The table shows the results of separate phrase searches on each index.

| [`match_phrase` analyzer](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-match-query-phrase) for 도시교통 | Original index `before` stored 도시 and 교통 | New index `after` stored 도시교통 |
| --- | --- | --- |
| `splitko` searched for 도시 and 교통 | `a` | No hits |
| `wholeko` searched for 도시교통 | No hits | `a` |

Both runs gave the same results. We ran the phrase searches separately because `term_vector: yes` stored terms without positions. If you pool the IDs from both indices, you see `a` for either analyzer. If the application still specifies `splitko`, it will miss the document on the new index. [Hold off on switching the alias](#key-takeaway) in that case. This test copied one document to a new index. It did not replace the dictionary in place or change the source document during the copy.

### Rolling out a change

If the service needs to keep accepting searches, budget space for both indices. [Closing the current index](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-close) stops searches and indexing until it reopens. Even on a small index, an in-place change can leave a mix of documents analyzed with different dictionaries until you rewrite all the old documents.

```mermaid
flowchart TD
  A["Reindex with the new dictionary"] --> B{"Did the copy include all changes?"}
  B -->|"Yes"| C{"Did each required phrase return<br/>the expected IDs on the new index?"}
  B -->|"No or unknown"| D["Keep the current alias"]
  C -->|"No or unknown"| D
  C -->|"Yes"| E["Switch the alias"]
  E --> F["Verify the alias target and IDs for each phrase"]
```

For a data stream, [update the index template and roll over](https://www.elastic.co/docs/manage-data/data-store/text-analysis/specify-an-analyzer). The new backing index uses the new dictionary. Reindex older documents if they need the same change. If the analyzer also processes [synonym rules](../05-synonyms/#a-safe-change-procedure), test the rules again.

#### Testing the switch with four products

Run the [Dev Tools file](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/search/console/04-korean-analysis.console) through `PUT lab-catalog-v2` and stop there. These requests load four products into `v1`, point the `lab-catalog` alias at it and create an empty `v2` with 누리폰 (a fictional phone brand) in its dictionary. [Reindexing](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) requires `_source` on the source documents. Set up the destination settings and mappings first.

Skip the file’s remaining `match` query and alias switch. Run the requests below one step at a time. For this exercise, the phrase 누리폰 should return only ID `4`, 누리폰 전용 투명 케이스 (a clear case for this brand). Exclude IDs `1`, `2` and `3`. The actual search results are unverified.

```console
GET _alias/lab-catalog

POST _reindex?wait_for_completion=true&refresh=true
{ "source": { "index": "lab-catalog-v1" }, "dest": { "index": "lab-catalog-v2" } }
```

First check that the alias points only to `v1` and has no other options. With no concurrent writes in this example, expect `created` to be 4, `version_conflicts` to be 0, `timed_out` to be `false` and `failures` to be empty. In production, pause writes from the start of the copy through the switch or apply all inserts, updates and deletes to the new index. Keep the current alias if any changes are unaccounted for, such as a deleted product that still appears in the new index.

```console
GET lab-catalog-v1/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }

GET lab-catalog-v2/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }
```

What if all four IDs match? Suppose an editor removed 누리폰 from the title of product 4 during the copy. A stale title in the new index could still match the phrase. Compare the titles in both indices just before switching. If the catalog changed, update the expected results too.

For each [search response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-search), check that `timed_out` is `false` and `_shards.failed` is 0. Record `_index` and `_id` together. Use `v1` as a baseline. Only `4` should match on `v2`. Repeat the check for every phrase the application must still support. If the hits span [multiple pages](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/paginate-search-results), check the IDs on the remaining pages too.

Switch only when all checks pass. The file omits [`must_exist`](https://www.elastic.co/docs/manage-data/data-store/aliases) on `remove`. Setting it as shown makes the whole request fail if the alias is missing from `v1`.

```console
POST _aliases
{
  "actions": [
    { "remove": { "must_exist": true, "index": "lab-catalog-v1", "alias": "lab-catalog" } },
    { "add":    { "index": "lab-catalog-v2", "alias": "lab-catalog" } }
  ]
}

GET _alias/lab-catalog

GET lab-catalog/_search?allow_partial_search_results=false
{ "size": 4, "query": { "match_phrase": { "title": "누리폰" } } }
```

Suppose another job adds the alias to `v3` after your initial check. The alias still exists on `v1`, so the removal condition holds. If the request succeeds, the alias now points to both `v2` and `v3`. In [two separate tests on Elasticsearch 9.6.0 Trial](https://github.com/Munsik/engineering-notes/tree/9b143d4fa6f758202bb335376adcbd8c023dbebe/labs/editorial-103/alias-and-version), we sent the requests in that order and saw both targets each time. Run only one change to the same alias at a time.

Even with HTTP 200, check `action_results` for failed actions if the [alias response](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-update-aliases) has `errors` set to `true`. Verify that the alias points only to `v2` and that phrase searches through the alias return the same IDs. If either check fails, keep the old index and review writes since the switch before deciding whether to roll back.

#### Updating a small index in place

Start a separate exercise with the original `lab-catalog-v1`. To apply 누리폰 to both `title` and `title.whole`, update the dictionary for each tokenizer.

```console
POST lab-catalog-v1/_close

PUT lab-catalog-v1/_settings
{
  "analysis": {
    "tokenizer": {
      "ko_tok": { "type": "nori_tokenizer", "decompound_mode": "discard", "discard_punctuation": true,
                  "user_dictionary_rules": ["오픈서치", "비급여", "비정상", "누리폰"] },
      "ko_tok_whole": { "type": "nori_tokenizer", "decompound_mode": "none", "discard_punctuation": true,
                        "user_dictionary_rules": ["오픈서치", "비급여", "비정상", "누리폰"] }
    }
  }
}

POST lab-catalog-v1/_open

# Compare the IDs from this query before and after the update
GET lab-catalog-v1/_search
{ "query": { "match_phrase": { "title": "누리폰" } } }

POST lab-catalog-v1/_update_by_query?conflicts=proceed&wait_for_completion=false

# Check progress with the task id from the response
GET _tasks/<task_id>
```

With [`conflicts=proceed`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-update-by-query), the task counts version conflicts and continues. Task completion alone cannot tell you whether each conflicting document was updated. Check `version_conflicts` and `failures`, refresh the index, and rerun the phrase query against the old documents. The Dev Tools comment predicts zero hits for 누리폰. Experiment D tested 오픈서치, so that prediction remains unverified.

Whether a word goes into the dictionary or becomes a synonym is covered in [05](../05-synonyms/#dictionary-versus-synonyms). Wrongly split morphemes are fixed with the dictionary, and the same word written differently is handled with synonyms.

## Nori fields in ES|QL

ES|QL uses the field's analyzer only with search functions ([03](../03-esql/#how-text-fields-behave)). I checked on the `discard` catalog on 9.5.7 and did not rerun it on 9.6.0. According to the [search functions](https://www.elastic.co/docs/reference/query-languages/esql/functions-operators/search-functions) reference, `MATCH` and `MATCH_PHRASE` are GA in Stack since 9.1 and in Serverless.

| Condition | Result |
| --- | --- |
| `title == "로봇청소기"` | 0 |
| `MATCH(title, "로봇청소기")` | 7,015 |
| `MATCH_PHRASE(title, "로봇청소기")` | 7,015 |
| `title : "청소기"` | 7,015 |

## Recommended setup

Try this configuration on your own Korean product titles and documents. [Article 05](../05-synonyms/) adds synonyms to the search analyzer only.

```console
PUT catalog-v1
{
  "settings": {
    "analysis": {
      "tokenizer": {
        "ko_tok": {
          "type": "nori_tokenizer",
          "decompound_mode": "discard",
          "discard_punctuation": true,
          "user_dictionary_rules": ["오픈서치", "비급여", "비정상"]
        }
      },
      "filter": {
        "ko_pos": { "type": "nori_part_of_speech" }
      },
      "analyzer": {
        "ko_index":  { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] },
        "ko_search": { "tokenizer": "ko_tok", "filter": ["ko_pos", "nori_readingform", "lowercase"] }
      }
    }
  },
  "mappings": {
    "properties": {
      "title": { "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search" },
      "brand": { "type": "keyword" },
      "category": { "type": "keyword" }
    }
  }
}
```

- Use the same `discard` on both the index and search side. Test synonym rules and phrase queries together.
- When `discard` matches too broadly on compound nouns, narrow it in the query with `operator: "and"` or `minimum_should_match`. To rank exact compound-noun matches higher, add a subfield analyzed with `none` and add its score through `should`. Evaluate any ranking improvement separately. Add one tokenizer and one analyzer to the `catalog-v1` settings above and give `title` a subfield. Only the added parts are shown below.

  ```json
  "tokenizer": {
    "ko_tok_whole": { "type": "nori_tokenizer", "decompound_mode": "none", "discard_punctuation": true,
                      "user_dictionary_rules": ["오픈서치", "비급여", "비정상"] }
  },
  "analyzer": {
    "ko_whole": { "tokenizer": "ko_tok_whole", "filter": ["ko_pos", "nori_readingform", "lowercase"] }
  },
  "title": {
    "type": "text", "analyzer": "ko_index", "search_analyzer": "ko_search",
    "fields": { "whole": { "type": "text", "analyzer": "ko_whole" } }
  }
  ```

  ```console
  GET catalog-v1/_search
  {
    "query": {
      "bool": {
        "must":   [ { "match": { "title": { "query": "휴대폰", "operator": "and" } } } ],
        "should": [ { "match": { "title.whole": "휴대폰" } } ]
      }
    }
  }
  ```

  Compare the default `match` with the query above on the four products in the Dev Tools example. The goal is to find 투명 휴대폰케이스 (clear phone case) and 휴대폰 거치대 (phone stand) while excluding 5G 스마트폰 128GB (smartphone) and 누리폰 전용 투명 케이스 (a case for a fictional brand). Run the query again without `should` to see which products still satisfy `must` but score differently.
- `ko_index` and `ko_search` are identical for now, but split them from the start. Adding synonyms only to the search analyzer later then needs no mapping change.
- Put a version in the index name and search through an alias (`catalog` → `catalog-v1`). It makes moving to a new index easy when the dictionary changes.

## Matching counts with different index sizes

We indexed 100,000 products twice from seed 42 on 9.6.0 with analysis-nori. Token examples, the tokens for the user dictionary rules (비급여, 비정상) and match counts agreed across runs. Experiments D to G were not part of this replay. A match for `이어폰` returned 7,204 documents in all three Nori modes and zero with standard. In a separate 100-document fixture `휴대폰` matched 100 using OR and 50 using AND. This comparison had no recorded acceptance criteria in advance. The sizes below describe this sample. Check your own catalog before sizing production storage.

[`_disk_usage`](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-disk-usage) reported 961,063 / 960,742 bytes for `discard`, 1,080,039 / 1,079,628 for `mixed` and 816,149 / 816,648 for `none`. The API has been experimental since 7.15. Those figures cover only the inverted index for `title`. The API may skip parts of a small index, making the figures less accurate. If space is tight, compare product IDs to see whether `mixed` finds more of the expected products for queries that need both whole compounds and their parts.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay) · [Shared lab guide](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [nori1.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/nori1.json) · [nori2.json](https://github.com/Munsik/engineering-notes/blob/c72b7f9803163bc287b6af320b95e1d55fcae6bf/labs/replay/results/nori2.json)

## Decision guide

For 가곡역, the Nori tokenizer alone emitted 가곡역 in `none` mode, 가곡 and 역 in `discard` mode, and all three tokens in `mixed` mode. A part-of-speech filter can change what reaches the query. [Two local runs on 9.6.0](https://github.com/Munsik/engineering-notes/tree/13c63002f80f364fa4bc7b86290696b5eff3948b/labs/editorial-103)

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Keep the current alias until the new index alone returns the expected IDs for each required phrase.**

In the 도시교통 test, reindexing succeeded, but a query that split the word still found ID `a` only on the old index. Run the same compound through the index analyzer and the search analyzer your application uses. Compare the terms and positions, then check the terms stored for existing documents. If you can neither verify nor reconstruct the original terms, leave the cause open. If only the search settings changed, test the previous analyzer first. To change the terms stored for existing documents, reindex them. Record `_index` and `_id` for each phrase. Reconcile writes during the copy, then switch and repeat the checks through the alias.

</aside>

| Situation | Recommendation |
| --- | --- |
| Korean `text` fields | Compare misses with Nori and standard. Check prefix handling |
| `decompound_mode` | Start testing with `discard` for both indexing and search. Compare misses and false positives for partial terms and required phrases across modes |
| Considering `mixed` | Consider this mode when the search analyzer has no synonyms, since compound rules can drop out. Check matches for whole compounds and their parts alongside inverted index size |
| Different modes for index and search | Test required phrases with both modes before switching |
| Words whose meaning depends on a prefix | Add each as a single word to `user_dictionary_rules` and retest for unwanted phrase matches |
| Writing `stoptags` yourself | Start from the Lucene default list. The documentation list leaves out particles and endings |
| Dictionary rollout | Version inline rules with settings. For files, check size and consistency across nodes |
| Dictionary files on ECH | Do not remove the bundle during an upgrade |
| Dictionary changes | Reindex to change stored terms. Check phrase hits and concurrent writes before switching the alias |
| Analyzed terms or phrases in ES\|QL | Use `MATCH` or `MATCH_PHRASE`. Reserve `==` for whole values. |

## References

- [Korean (nori) analysis plugin](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori)
- [nori_tokenizer](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-tokenizer)
- [nori_part_of_speech](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-speech)
- [nori_number](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori-number)
- [Anatomy of an analyzer](https://www.elastic.co/docs/manage-data/data-store/text-analysis/anatomy-of-an-analyzer)
- [Index and search analysis](https://www.elastic.co/docs/manage-data/data-store/text-analysis/index-search-analysis)
- [Dictionary update behavior for CJK language analyzers](https://www.elastic.co/blog/dictionary-update-behavior-for-elasticsearch-cjk-language-analyzers)
- [Upload custom plugins and bundles (ECH)](https://www.elastic.co/docs/deploy-manage/plugins-and-custom-configuration-files/elastic-cloud/upload-custom-plugins-bundles)
