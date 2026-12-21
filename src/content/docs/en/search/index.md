---
title: Search
description: How to choose a query language, keep Query DSL and ES|QL queries light, set up the Korean analyzer (Nori) and user dictionaries, run the Synonyms API, build the retrieval layer for semantic search and RAG, assemble LLM context, run Agent Builder and Workflows, trace agents and evaluate retrieval, context and answers.
translatedFrom: b8dd6fe9d40a4f99c9402625802de25cadc0a5f8
sidebar:
  label: Overview
  order: 0
---

When someone reports that search is slow or the results look wrong, the cause is usually in one of three places.
How the query is written, how the fields are mapped, or how the text is split into tokens.
Notes 01–05 cover query performance and text analysis. Notes 06–12 explain how to run semantic search, RAG and agents in production, measure quality and investigate failures.

Korean search is the default scenario. The same principles apply to searching logs and security events, so the examples mix a product catalog with synthetic logs.

Does the faster query still find the documents you need? Start with one question and list the documents you expect, especially those you cannot afford to miss. [Compare the ES|QL results](03-esql/). If order matters, [check the top results and the evidence for the answer](12-context-metrics/). Finish by recording which errors and costs you can accept and when to roll back.

:::note[Scope]
- The examples use Elasticsearch and Kibana 9.5.x and 9.6.0. Check each note for the version and test environment.
- Deployment types covered are self-managed and Elastic Cloud Hosted (ECH).
- Facts checked against the official documentation link to their source. Judgments and recommendations without a source come from my own field experience, and anything not yet verified is marked "(unverified)". Facts checked against source code or my own runs say so next to them.
- Test code and results are in [`labs/search/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search) in the repository. For each article, the Dev Tools requests in the text are collected as `.console` files in [`labs/search/console/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/console). Paste one into Dev Tools and run it from the top.
:::

## Contents

| # | Topic | What it covers |
| --- | --- | --- |
| 01 | [Choosing a query language](01-query-languages/) | Where each of the seven languages runs and what it is good at, how to choose, which language each Kibana and Elastic feature accepts, what changes when you move a condition between languages |
| 02 | [Query DSL](02-query-dsl/) | Query context and filter context, when to use `must`, `should`, `filter` and `must_not`, the `minimum_should_match` trap, the query cache and the request cache, how default dynamic mapping and explicit mapping change search, work to do at index time |
| 03 | [ES\|QL](03-esql/) | Checking document IDs before comparing filter placement, plans, aggregates and timing |
| 04 | [Korean analyzer](04-korean-analysis/) | How an analyzer is built, Nori's `decompound_mode` and part-of-speech filter, the default stoptags trap, why a user dictionary change needs a reindex and how to roll it out, a recommended setup |
| 05 | [Synonyms API](05-synonyms/) | Splitting work between the dictionary and synonyms, search-time `synonym_graph`, when rules silently drop out or an index goes RED with Nori, a change procedure that goes through a validation index |
| 06 | [RAG retrieval layer](06-retrieval-layer/) | Document prep, chunk boundaries and size, Jina models on EIS and dimensions, combining lexical and semantic with rrf and linear, rerankers, measurements on Korean documents and the order to proceed |
| 07 | [LLM context assembly](07-context-assembly/) | How much to pass and in what unit, sources and dates, enforcing permissions at search time with DLS, permissions and retries of agent tools, logs that tell you which step failed |
| 08 | [Model dependency](08-model-dependency/) | Default endpoints that differ by version, search that breaks quietly when you switch to a different model with the same dimensions, dot_product normalization, switching with a new index and an alias |
| 09 | [Agents and Workflows in production](09-agents-in-production/) | Whose privileges runs use, scheduled workflows that stop silently, limiting concurrency, backing up and restoring definitions, switching the connected LLM |
| 10 | [Evaluating RAG and agents](10-rag-evaluation/) | Question sets, deterministic checks, validating an LLM judge against hand labels and other judge models, judging with the cited sources, cost, score drop alerts and false alarms |
| 11 | [Agent traces and alerts](11-agent-traces/) | What default traces record, token cost, how failures made on purpose show up, failures the official alert examples miss, how rules repeat, gaps in the prebuilt dashboard |
| 12 | [Retrieval and context metrics](12-context-metrics/) | Calculate Precision, Recall, MRR, MAP and nDCG on the same ranking and trace a missing fact to the stage that lost it |

## FAQ

| Question | Short answer | Details |
| --- | --- | --- |
| I moved a KQL condition to ES\|QL and the count went down | ES\|QL `==` and `LIKE` treat a `text` field like `keyword`. For a word search, compare the IDs returned by `MATCH`. For multiple tags, also compare IDs before and after expansion. | [01](01-query-languages/#measured-the-same-condition-in-each-language), [03](03-esql/#how-text-fields-behave) |
| I used `filter` and `should` together and `should` is ignored | With `must` or `filter` present, `minimum_should_match` defaults to 0. Set it to 1 to make `should` a condition. | [02](02-query-dsl/#should-and-minimum_should_match) |
| Where do conditions that need no score go? | Put them in `filter` to skip scoring. Caching depends on the query type, usage history and segment size. | [02](02-query-dsl/#query-context-and-filter-context) |
| What goes wrong if I index without a mapping? | Default dynamic mapping can create `text` and `.keyword` for strings that do not match a detected type such as a date. Check the mapping and indexed value before an exact lookup. | [02](02-query-dsl/#where-the-mapping-changes-search) |
| Can I use `LIKE "*word*"` in ES\|QL? | A substring can match only part of a word. Compare IDs with `MATCH` for words or `MATCH_PHRASE` for phrases. | [03](03-esql/#finding-text-like-versus-search-functions) |
| Does the default analyzer work for Korean? | The standard analyzer follows Unicode word boundaries. It splits 도시,교통 at the comma but keeps the particle attached in 도시를. | [04](04-korean-analysis/#one-sentence-five-ways) |
| A search for "정상 종료" (normal shutdown) returns "비정상 종료" (abnormal shutdown) | Nori's default part-of-speech filter removes the prefix "비" (non-). Add the word to the user dictionary or adjust stoptags. | [04](04-korean-analysis/#the-part-of-speech-filter-and-default-stoptags) |
| Does a new user dictionary word apply right away? | The index has to be closed and reopened, and existing documents have to be reindexed. Until then, searches can find less than before. | [04](04-korean-analysis/#what-happens-when-the-user-dictionary-changes) |
| Do I have to reindex every time synonyms change? | Changing search-time rules alone requires no reindexing. Check analyzer reloads and the request cache, then test both old and new terms against the same document. | [05](05-synonyms/#changes-without-reindexing) |
| I added a synonym and it does not apply | With Nori `mixed` and `lenient: true`, a compound can cause a synonym rule to be skipped. Check the generated tokens. | [05](05-synonyms/#when-rules-drop-out-with-nori) |
| The index is RED after adding a rule and reopening the index | With `lenient: false`, check for invalid rules in the stored set and inspect allocation failures. Filter rules through a validation index before they go into the production set. | [05](05-synonyms/#the-time-bomb-in-lenient-false) |
| What happens to chunks when I put Korean documents in semantic_text? | With the default (250 words), a short document becomes a single chunk. If there is heading structure, use `recursive` markdown or pre-split by section. | [06](06-retrieval-layer/#chunking) |
| rrf or linear for hybrid? | rrf without a query set, linear to compare weights once you have one. With a reranker, the difference between them almost disappeared. | [06](06-retrieval-layer/#hybrid-how-to-combine-lexical-and-semantic) |
| Raising the reranker window gives an error | The reranker's `rank_window_size` cannot exceed the sub-retriever's. Raise both. | [06](06-retrieval-layer/#rerank) |
| Is passing only the top result to the LLM enough? | If the top result is another section of the same document, there is no answer. Pass the top few and the neighboring sections of the same document. | [07](07-context-assembly/#the-unit-to-pass) |
| What if I change semantic_text's inference_id to another model? | With the same dimensions it changes without error, and search accuracy dropped to near zero. Switch with a new index and an alias. | [08](08-model-dependency/#a-different-model-with-the-same-dimensions-breaks-quietly) |
| Will I notice if a scheduled workflow stops? | When its run key becomes invalid it fails, but the list still shows it as enabled. Watch the time of its last output with a rule. | [09](09-agents-in-production/#when-a-scheduled-workflow-silently-stops) |
| Can I trust LLM judge scores as they are? | The same answers scored anywhere from 33 to 20 correct out of 36 depending on the judge model. Validate against hand labels first. Passing the cited sources to the judge narrowed the gap between judges. | [10](10-rag-evaluation/#agreement-with-human-judgments) |
| The evaluation score alert fired when nothing changed | Regenerating answers changes the verdict on a few questions. Measure that noise first and decide on consecutive runs or an average. | [10](10-rag-evaluation/#storing-scores-and-alerting-on-drops) |
| Is the official tool failure alert enough? | Two tool errors fell below the example threshold of more than five. The two argument errors had no tool spans and appeared on chat spans. | [11](11-agent-traces/#running-the-official-example-alerts-on-these-traces) |
| Why did the answer omit a number when the right manual ranked first? | Check whether the right section was retrieved, then whether the sentence survived in the final model input. | [12](12-context-metrics/) |

## Reading order

Start with 01. 02 and 03 cover only Query DSL and only ES|QL, so it helps to decide first which language goes where.
Read 04 and 05 together. The synonym behavior in 05 assumes the analyzer setup from 04.
06 to 11 follow the order in which you put RAG and agents into production. 07's context assembly sits on top of 06's retrieval layer, and 08 and 09 cover what changes while you run it. 10 and 11 cover how to watch the answer quality and failures of a running setup with numbers. Read the permission design alongside [Security and access control](../access/).
To follow a case from retrieval to the answer, read [06](06-retrieval-layer/), [07](07-context-assembly/), [12](12-context-metrics/) and [10](10-rag-evaluation/) in that order.
Expensive query types and protection settings are in [Operations 06](../operations/06-expensive-queries/), and the cost of field count is in [Data design 06](../data/06-mappings-and-fields/).
