---
title: "Elasticsearch RAG retrieval with chunking, hybrid search and reranking"
description: "Check whether retrieval returns the supporting passage. Use the same questions to compare chunk boundaries, lexical and vector retrieval, and ranks before and after reranking."
translatedFrom: 41aed7f6f9ba9b9be45da5a42ad5b439e2ba7fdb
sidebar:
  label: 06. RAG retrieval layer
  order: 6
tags: [search, rag]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-28'
---

Search puts the right manual first, yet the answer omits the section you need. Before switching rerankers, check the chunk boundaries and trace where the section dropped out.

:::note[Correction · December 19, 2026]
The earlier wording assigned a fixed 0.028 change to any metric. That is the change in Hit@3 when one miss becomes a hit among 36 queries. Rank-weighted scores can move by a different amount.
:::

:::note[Scope]
- This guide covers Elasticsearch 9.x. We rechecked fusion and reranking windows and EIS access requirements on December 23, 2026.
- The cloud tests used Jina models on Elastic Inference Service (EIS) for Korean documents. They excluded ELSER and models deployed on dedicated ML nodes.
- Measured on Elastic Cloud Hosted 9.5.5 (AWS Seoul region) through the Kibana console proxy. The EIS endpoint metadata showed `ap-northeast-1` (Tokyo) as the processing region.
- The test data is a fictional internal IT operations manual I wrote: 18 documents (65 sections) and 36 queries. Changing a single Hit@3 miss into a hit raises the mean by 1/36 (about 0.028). A rank-weighted metric can move by a different amount. Use the comparison to guide further tests, not to rank models.
- Test code, documents and results are in [`labs/search/retrieval-layer/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/retrieval-layer).

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
- Follow-up on Elasticsearch 9.6.0 (local) covered ranking and RRF with two local embedding models.

Check the RRF entry for [self-managed](https://www.elastic.co/subscriptions) or [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud) before using Elasticsearch’s RRF retriever. Both tables list it under Enterprise. The final Hit@3 comparison combined ranks in the client. The fusion window test used RRF on the server. On self-managed clusters, EIS through [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect) requires Elasticsearch 9.3 or later and an Enterprise license or a free trial. Hosted Enterprise enables EIS automatically. Check usage charges separately.
:::

[Key takeaway](#key-takeaway)

## Parts of the retrieval layer

To retrieve passages for a RAG answer, clean the source, split it into searchable chunks and embed them. Changing the boundaries of existing chunks requires reindexing. You can try different ways to combine and rerank results by changing the search request against the same index.

```mermaid
flowchart LR
  subgraph IDX["Indexing side: change means reindex"]
    A["Source documents"] --> B["Cleanup<br/>structure, duplicates, permissions, metadata"]
    B --> C["Chunking<br/>boundaries, size, titles"]
    C --> D["Embedding<br/>model, dimensions"]
    D --> E[("Index<br/>text fields + vectors")]
  end
  subgraph QRY["Query side: change the request"]
    Q["Query"] --> F["Lexical search"]
    Q --> G["Semantic search"]
    F --> H["Combine<br/>rrf or linear"]
    G --> H
    H --> I["Rerank<br/>top N"]
  end
  E --> F
  E --> G
  I --> J["Context assembly<br/>(07)"]
```

Context assembly (what to pass to the LLM, how much, and in what shape) is covered separately in [07](../07-context-assembly/).

## Document prep

### What to decide

Check the source for these issues before splitting it into chunks.

| Item | Decide | If you miss it |
| --- | --- | --- |
| Structure | Keep the heading hierarchy (document title, section titles), tables and lists when converting to text | Without section boundaries, chunks cross sections |
| Duplicates and versions | Remove duplicate copies and label older versions | Outdated procedures can outrank current ones |
| Permissions | A field per document saying who may see it | Documents the user may not see end up in the LLM context ([07](../07-context-assembly/)) |
| Metadata | Source URL, last update, owning team and document type | Readers may lose the source link and search may lack a team filter |

For PDFs and scans, compare a few extracted samples from each format with the originals. If tables collapse into a single line or headers interrupt the body text, fix extraction first.

### In Elastic

- Text extraction can be done with the `attachment` processor in an ingest pipeline. If structure matters, converting to Markdown outside the pipeline is easier to work with. Jina Reader on EIS (`document_extraction`), which turns PDFs, images and web pages into Markdown, is preview on Stack from 9.6 (also preview on Serverless). The measurements in this article were made on 9.5.5, so I did not use it here. For scanned documents it runs OCR with the `jina-ocr-v1` model ([Document extraction with Jina Reader on EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#document-extraction-on-eis)).
- Put metadata in separate `keyword` and `date` fields. They are used later for filters and permissions.
- Put the body into both a `semantic_text` field and a `text` field that uses Nori, so lexical and semantic results can be combined in one index ([hybrid](#hybrid-how-to-combine-lexical-and-semantic)).

## Chunking

### What to decide

Here each retrieved chunk is a candidate for the context you send to the language model. Splitting the source involves three decisions.

- Boundaries: cut at a fixed length, or follow the document structure (headings, paragraphs)
- Size and overlap: a size that holds one topic per chunk. Overlap carries context across boundaries but increases storage and duplicate results
- Added context: whether to prepend the document and section titles when a chunk on its own does not say what it is about

**How many tokens do headings cost?** I used the public [Jina v5 small tokenizer](https://huggingface.co/jinaai/jina-embeddings-v5-text-small/tree/dd76d535f5447ca3897a9c893fb1e612ead98192) on the same 65 Korean sections twice, loading it afresh each time. Body text alone contained 1,692 whitespace-separated units and 4,704 tokens (median 71, range 40–141). Adding the document title and section heading raised the total to 6,057 (median 92, range 58–163), **28.8% more**. Both runs agreed on every section.

Count the IDs returned for the actual passage, excluding special tokens and task prompts here. Longer passages leave less room for context. If the longest passage exceeds your budget, trim repeated headings and rerun retrieval evaluation. In the test below, adding titles had opposite effects on first-place and top-three hit rates. These are local counts, with no EIS inference or billing measurement. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-tokens.json)

### In Elastic

`semantic_text` splits text into chunks at index time and creates an embedding per chunk. `chunking_settings` controls how ([Configuring chunking](https://www.elastic.co/docs/explore-analyze/elastic-inference/inference-api#infer-chunking-config)).

| strategy | Behavior | Status |
| --- | --- | --- |
| `sentence` (default) | Splits at sentence boundaries. Defaults are `max_chunk_size` 250 words and `sentence_overlap` 1 | GA |
| `word` | Splits by word count with `overlap` words | GA |
| `recursive` | Applies a list of separators in order. Pick `markdown` or `plaintext` with `separator_group`, or pass your own regex list | Stack GA 9.1 |
| `none` | No splitting. For text you have already split | Stack GA 9.1 |

`chunking_settings` can be set on the inference endpoint or on the `semantic_text` field. The field setting wins. A changed setting only applies to documents indexed afterwards, so existing documents must be reindexed.

```json
PUT lab-rl-a4b
{
  "mappings": {
    "properties": {
      "content": {
        "type": "semantic_text",
        "inference_id": ".jina-embeddings-v5-text-small",
        "chunking_settings": {
          "strategy": "recursive",
          "separator_group": "markdown",
          "max_chunk_size": 40
        }
      }
    }
  }
}
```

### Measured: the same documents split six ways

I compared six setups on 18 Markdown documents and 36 queries with `jina-embeddings-v5-text-small`. For a whole document, I assigned the first semantic highlight to the section with the most matching whitespace-separated words. Ties went to the earliest section, even with zero overlap. For pre-split sections I also added titles and scored section IDs directly. Both changes could contribute to the last row.

[The original script](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L136-L140) saved only the upper middle observation for even counts. The chunk table uses that convention. Each timing column below gives the 19th of 36 observations, sorted separately from fastest to slowest. We cannot recover the midpoint without the 18th value. [The regression test](https://github.com/Munsik/engineering-notes/blob/7db0b6f1829deac822c34a46e5447f11bb010c4b/labs/search/retrieval-layer/check-summary.mjs) checks that the revised code reports 17.5 ms for 0 through 35 ms. The [follow-up using the same 36 questions](https://github.com/Munsik/engineering-notes/blob/0746ab75ba92f75aa474564830df88f046c0ea04/labs/editorial-103/observations/README.md) retained both middle times. It ran lexical search locally, so it cannot recover the missing EIS timings.

In both follow-up runs on the same 65 sections analyzed with Nori, raising only the section title weight from 1 to 2 put the correct section first for 31 of 36 queries, up from 30. Query 19 improved from second to first, but query 20 slipped from fourth to fifth and query 23 from third to fourth. Passing only the top three sections would exclude the correct section for query 23.

| Setup | Chunks | Chunk length (words, upper middle) | Chunks crossing sections | Correct section first | Correct document first |
| --- | --- | --- | --- | --- | --- |
| Whole document, `sentence` default | 18 | 118 | 18 | 0.444 | 0.972 |
| Whole document, `sentence` 60/1 | 52 | 48 | 37 | 0.667 | 0.917 |
| Whole document, `word` 60/20 | 54 | 56 | 52 | 0.583 | 0.917 |
| Whole document, `recursive` markdown 120 | 27 | 85 | 20 | 0.500 | 0.944 |
| Whole document, `recursive` markdown 40 | 83 | 28 | 0 | 0.889 | 0.917 |
| Pre-split by section, titles prepended, `none` | 65 | Unrecorded | 0 | 0.861 | 0.917 |

Scoring the document and the section separately shows where chunk boundaries matter.

- With the defaults, each of the 18 documents fit in a single chunk. The correct document ranked first for 35 of 36 queries (0.972), but the section selected from the highlight was correct for only 16 (0.444).
- Smaller `sentence` and `word` chunks improved section accuracy, but more than 70% of chunks crossed a section boundary. With `sentence` 60, the number in "## 2. 처음 접속하기" stayed in the previous chunk and the next chunk started at "처음 접속하기", because a heading is not treated as a sentence boundary.
- `recursive` markdown splits at headings first. But if `max_chunk_size` is large enough to hold several sections, it merges them (20 crossing chunks at 120). With a value slightly larger than one section (40), no chunk crossed a section.
- Pre-splitting by section with `none` and `recursive` 40 gave similar results. The difference shows up when a section is long: `recursive` splits it again, and the second chunk has no section title.

To choose a chunking strategy for your documents, start with the source structure.

1. If the source has heading structure, split along it: the `recursive` `markdown` group for Markdown, otherwise split by section outside the pipeline.
2. Start with a size that fits most sections whole. Look at the section length distribution per document type first.
3. When a long section spans several chunks, test whether to include both titles on each chunk. The last two rows also differ in scoring. For a closer comparison, look at runs A5 and A6, which scored the same 65 sections by ID. With titles, first-place hits fell from 32 to 31 out of 36 queries, while top-three hits rose from 34 to 36. Evaluate titles at the cutoff you actually use for passing sections along.

## Embedding model and dimensions

### What to decide

| Item | Look at |
| --- | --- |
| Language | Whether the model was evaluated on Korean queries and documents. Multilingual models still differ by language |
| Max input length | Comfortably longer than the chunk size. Beyond it, input is truncated or rejected |
| Dimensions | Vector storage and memory needed for search |
| Quantization | Reduces storage at the same dimensions. Whether rerank makes up the accuracy loss |
| Cost of switching | Changing models means re-embedding every document ([08](../08-model-dependency/)) |
| Processing location | Which region and whose infrastructure documents and queries go to. A security review item |

### In Elastic: Jina models on EIS

EIS serves embedding, rerank and LLM models on GPUs that Elastic operates. You use them by inference endpoint name without your own ML nodes. For Korean documents the candidates are the Jina models ([Jina models](https://www.elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina)).

| Model | Endpoint | Dimensions | Max input |
| --- | --- | --- | --- |
| jina-embeddings-v5-text-small | `.jina-embeddings-v5-text-small` | 1024 | 32K tokens |
| jina-embeddings-v5-text-nano | `.jina-embeddings-v5-text-nano` | 768 | 8K tokens |
| jina-embeddings-v3 | `.jina-embeddings-v3` | 1024 | Previous generation. Not in the Jina model table of the docs as of November 2026, but listed in [EIS supported models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models), and the lab had the endpoint |

- When you add a `semantic_text` field on ECH 9.4 or later, check **the Elasticsearch version used to create the index**. If you omit `inference_id` and leave the index default unchanged, the [default endpoint](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints) is `.elser-2-elastic` for indices created before 9.4 and `.jina-embeddings-v5-text-small` for indices created on 9.4 or later. In production, [set `inference_id` explicitly on indices and index templates](../08-model-dependency/).
- The EIS model table lists v5 text small as generally available and shows 9.3 in the Stack Version column. The endpoint on ECH 9.5.5 reported `ga` in this experiment. Check availability on your deployment before adopting it.
- `jina-embeddings-v5-omni-small` and `jina-embeddings-v5-omni-nano` put text, images and PDFs in one vector space. They are GA in Stack 9.3. `semantic_text` accepts text only from 9.4, and the `semantic` field accepts every format from 9.5 ([Jina v5 omni embedding models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#jina-embeddings-v5-omni)). I did not use them because this article covers text documents only.
- To try shorter vectors, set a smaller `dimensions` value on a separate endpoint and compare ranks on the same queries.

```json
PUT _inference/text_embedding/lab-jina-v5-small-d256
{
  "service": "elastic",
  "service_settings": {
    "model_id": "jina-embeddings-v5-text-small",
    "dimensions": 256
  }
}
```

In this experiment the `semantic_text` mapping with `include_defaults` showed `index_options.dense_vector.element_type` set to `bfloat16`. Check the mapping on your own index.

### Measured: models and dimensions

Same section-level layout with titles, only the model changed. Vector size was measured with `_disk_usage` after a force merge.

| Model | Storage per vector (bytes) | Correct section first | Paraphrased queries first | Search took (19th) |
| --- | --- | --- | --- | --- |
| v5 text small 1024 | about 2,190 | 0.861 | 0.917 | 60 ms |
| v5 text small 256 | about 784 | 0.833 | 0.833 | 60 ms |
| v5 text nano 768 | about 1,646 | 0.944 | 1.000 | 58 ms |
| v3 1024 | about 2,190 | 0.889 | 0.750 | 137 ms |

- Storage per v5 text small vector averaged about 2,190 bytes at 1024 dimensions and 784 bytes at 256. The measured totals do not break out the original and quantized vectors separately.
- Nano ranked the correct section first for 34 of 36 queries. Small at 1024 dimensions did so for 31. That three-query lead may disappear on a different corpus.
- After sorting times separately for each search path, the 19th value was 1 ms for lexical search and 60 ms for v5 text small at 1024 dimensions. We did not time query embedding or the Seoul–Tokyo EIS round trip separately, so we cannot attribute the 59 ms gap to either step.

How I pick:

1. If you start with v5 text small, count the title and the body together against the 32K token limit.
2. If vector storage and memory become a problem with many documents, compare nano or a reduced `dimensions` endpoint on the same query set. Also check how much of the lost accuracy rerank wins back ([rerank](#rerank)).
3. Switching models means reindexing, so put the model in the index name from the start and serve through an alias ([08](../08-model-dependency/)).

### What else to settle with EIS

| Item | Details |
| --- | --- |
| Processing region | ECH sends requests to the nearest EIS region. The Seoul deployment went to Tokyo (`ap-northeast-1`). Self-managed clusters use us-east-1 through Cloud Connect. Region preference is Stack GA 9.5 ([Region and hosting](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting)) |
| Data retention | The Jina models are marked zero-day retention and not used for training |
| Rate limits | Per organization, per model. v5 small and nano allow 60,000 requests and 6,000,000 tokens per minute for search, and 30,000 requests and 30,000,000 tokens per minute for ingest. Rerankers allow 600 requests per minute. Above that you get 429 ([Rate limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits)) |
| Billing | Per token. Estimate tokens for the initial load and for reindexing in advance |

**Dividing 600 by 60 does not guarantee ten searches per second.** [Jina Reranker v3](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits) allows 600 requests and six million tokens per minute per organization. The first limit reached applies. With one call per search and no competing traffic, the request budget allows 600 searches per minute. At 20,000 tokens per call, the token budget allows 6,000,000 ÷ 20,000 = 300 searches per minute, or five per second on average. Bursts can still exhaust a sliding window and return HTTP 429. Budget for retries and other services. Review [processing location and retention](../../access/05-security-review/) as well.

## Hybrid: how to combine lexical and semantic

### What to decide

Lexical (morphological analysis + BM25) and semantic (vector) search are good at different queries.

| Query | Better side | Why |
| --- | --- | --- |
| Error codes, product names, setting keys, short keywords | Lexical | The exact string matters. Vectors put similar codes close together |
| Situations described in words, wording different from the document | Semantic | Same meaning in different words still lands close |
| Proper noun + description | Both | The proper noun narrows the document, the description picks the section |

There are two ways to combine them.

- In this test, [reciprocal rank fusion (RRF)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever) adds 1 / (60 + rank) for each list in which a section appears. A section in both lists earns two contributions. Either list can supply more than half the final results.
- The weighted sum in this test uses `minmax` to scale each list’s scores to the range from 0 to 1, then adds the weighted scores. Compare results by query type when choosing weights.

Restrict both searches to documents the user can read. Apply date and document type filters to both searches before fusion. Filtering only after fusion can eliminate every top candidate.

### In Elastic

For both `rrf` and `linear`, `rank_window_size` limits how many candidates each search contributes to fusion. When returning the fused results directly, set the window at least as high as the requested `size`. The RRF retriever reference above lists a default of 10. The [RRF calculation guide](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) lists `size` as the default. Both give 10 for the `size` we requested in the baseline test. Set the fusion window explicitly when comparing different response sizes.

[We ran two tests on self-managed Elasticsearch 9.6.0 with a Trial license](https://github.com/Munsik/engineering-notes/blob/0e49559d8b4fa19b767e2fe071e894e707234794/labs/editorial-103/windows-and-buckets/check.py). The two searches ranked five synthetic documents in the orders 1, 2, 3, 4, 5 and 3, 2, 4, 1, 5. We requested two results. **Document 2 won with a window of 2, and document 3 won when we omitted the window.** A window of 10 also put document 3 first, but we cannot infer the exact default because any window of 5 or more includes all five documents.

[We tested the boundary with 11 candidates per list on the same version](https://github.com/Munsik/engineering-notes/blob/7bc4d8445d27ec9348af8d4511ab7f31762d1642/labs/editorial-103/weights-and-windows/compare.py). A ranked first and eleventh. B ranked second and tenth. All other documents appeared on just one list. We fixed the rank constant at 60 and requested two results. A window of 10 excluded A’s eleventh-place contribution, so B won. A won at 11 and B won again at 10. In both runs, omitting the window gave the same order as setting it to 10. We did not run a reranker.

Suppose section A ranks 1st in one list and 11th in the other. B ranks 2nd in both, C ranks 6th in both, and no other section appears in both lists. With equal weights and a rank constant of 60, a window of 10 puts B and C in the top two. At 11, A earns a second contribution and the top two become B and A. If the second search supplies only 10 candidates, widening the window still leaves A behind C. This example uses simulated rankings. Check which section IDs and ranks each search actually supplied before changing the window.

The `minmax` and `l2_norm` normalizers of `linear` and the top-level `normalizer` are described by version in [Linear retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/linear-retriever).

```json
POST lab-rl-c1/_search
{
  "retriever": {
    "linear": {
      "retrievers": [
        {
          "retriever": { "standard": { "query": { "multi_match": { "query": "SL-5010 오류", "fields": ["title", "heading^2", "passage"] } } } },
          "weight": 0.3,
          "normalizer": "minmax"
        },
        {
          "retriever": { "standard": { "query": { "semantic": { "field": "content", "query": "SL-5010 오류" } } } },
          "weight": 0.7,
          "normalizer": "minmax"
        }
      ]
    }
  }
}
```

The example above follows the [Hosted 9.5.5 experiment](https://github.com/Munsik/engineering-notes/blob/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/labs/search/retrieval-layer/run_in_kibana.js#L147-L153). It uses the `semantic` query without filters. Elastic [recommends `match` for new projects](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-semantic-query). How you write the query determines when filters take effect.

- Starting in Stack 9.3, when you use `match` on a dense `semantic_text` field, Elasticsearch [automatically applies](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference) a simple `term` condition in the parent `bool.filter` during vector candidate selection. A `nested` query in that position runs afterward. So do some ES|QL filters, such as `WHERE TO_LOWER(my_field) == 'a'`.
- A direct `knn` query on the same field skips automatic pre-filtering. Put the date range in [`knn.filter`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-knn-query) to restrict candidates during the search. If a required section is missing, run vector search alone and check its candidates before widening the fusion window.

In ES|QL, use [`FORK`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fork) to run lexical and vector searches in separate branches, then merge their results with [`FUSE`](https://www.elastic.co/docs/reference/query-languages/esql/commands/fuse). In Elastic Stack, `FORK` became generally available in 9.4 and `FUSE` in 9.5. The table below reports results from retrievers.

### Measured: lexical, semantic, rrf, linear

| Method | Correct section first | Keyword queries | Paraphrased queries | Mixed queries |
| --- | --- | --- | --- | --- |
| Lexical (Nori) | 0.833 | 1.000 | 0.583 | 0.917 |
| Semantic | 0.861 | 0.917 | 0.917 | 0.750 |
| rrf (defaults) | 0.833 | 0.917 | 0.833 | 0.750 |
| linear 0.3 / 0.7 | 0.944 | 1.000 | 0.917 | 0.917 |
| linear 0.5 / 0.5 | 0.917 | 1.000 | 0.833 | 0.917 |
| linear 0.7 / 0.3 | 0.861 | 1.000 | 0.667 | 0.917 |

The lexical weight comes first. We compared the rankings for three queries without testing which words caused the differences.

- "SL-5010 오류" (SL-5010 error): lexical put the correct macOS section first. Semantic put the Windows section, full of other SL- codes, first. rrf followed the semantic order.
- "집에서 회사망 붙었는데 위키가 안 열려요" (I connected to the company network from home but the wiki won’t open). Lexical search put the wiki writing guide first. Its title contains "위키" (wiki). Semantic search found the DNS section of the VPN document.
- "월말에 운영 반영이 막혀 있는 이유" (why production releases are blocked at month end). Lexical search missed the correct section in its top three. Semantic search ranked `deploy-freeze#1`, which explains the deployment freeze, first.

RRF ranked the correct section first for 30 of 36 queries. Semantic search did so for 31 and linear fusion at 0.3 / 0.7 for 34. We chose the weights on this set. Check whether they still work on a separate set of queries.

The order I use:

1. Start with RRF. Record the response size, fusion window, candidate count from each search and rank constant.
2. Once you have a query set, switch to linear and compare a few weights. Look at the share of keyword and paraphrased queries in real user logs first.
3. Keep the queries fixed as you change the weights. Track both gains and losses by section.

## Rerank

### What to decide

A reranker scores candidates against a query. Some models evaluate one candidate at a time. Others read several together. Count the queries where the correct section moved down as well as those where it moved up.

Suppose the required section ranks 15th among 30 fused candidates. Request the first 10 results with no additional filters and widen only the reranking window from 10 to 30. The reranker now evaluates that section. A new rank of 9 would put it in the response. A rank of 11 would leave it out. Both outcomes are hypothetical.

To isolate the window size, we [ran two tests on a single shard with 30 synthetic documents in Elasticsearch 9.6.0](https://github.com/Munsik/engineering-notes/blob/6f41005d0a15d2e99f619fd0abd860d9c5f7af22/labs/editorial-103/rank-and-calendar/compare.py). We used a `rescore` query that added 50 points only to the document initially ranked 15th. In both runs it missed the top 10 with a window of 10 and ranked first with a window of 30. With the window still at 30, cutting the bonus to one point pushed it out again. This test cannot predict how a model will rank a passage.

- Which correct sections enter the final response when you widen the window, and at what extra cost?
- Should the reranker see just the body of each chunk or its titles as well?
- Does search still meet its latency target after reranking?

### In Elastic

The [`text_similarity_reranker`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever) uses `rank_window_size` to select the top candidates to rescore. It defaults to 10. The [EIS model table](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models) lists all three rerankers below as generally available and shows 9.3 in the Stack Version column.

| Model | Endpoint | Method | Input |
| --- | --- | --- | --- |
| jina-reranker-v2-base-multilingual | `.jina-reranker-v2-base-multilingual` | Cross-encoder, one document at a time | 1K tokens per model input |
| jina-reranker-v3 | `.jina-reranker-v3` | Listwise, evaluates candidates together | Check the [model specifications](https://jina.ai/news/jina-reranker-v3-0-6b-listwise-reranker-for-sota-multilingual-retrieval/) and EIS request limits separately |
| jina-reranker-v3.5 | `.jina-reranker-v3.5` | Listwise | 131K tokens |

The [length probe](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/search/retrieval-layer/run_in_kibana.js#L245-L265) for 9.5.5 varied the number of English words before a sentence. It did not count tokens. The archived summary omits the responses for this probe, so we cannot establish a truncation point or a document limit per request. For long sections, move the same sentence from the beginning to the end and compare scores and ranks.

```json
POST lab-rl-c1/_search
{
  "retriever": {
    "text_similarity_reranker": {
      "retriever": {
        "rrf": {
          "retrievers": [
            { "standard": { "query": { "multi_match": { "query": "운영 DB에서 데이터 좀 조회해야 합니다", "fields": ["title", "heading^2", "passage"] } } } },
            { "standard": { "query": { "semantic": { "field": "content", "query": "운영 DB에서 데이터 좀 조회해야 합니다" } } } }
          ]
        }
      },
      "field": "passage",
      "inference_id": ".jina-reranker-v3",
      "inference_text": "운영 DB에서 데이터 좀 조회해야 합니다"
    }
  }
}
```

On 9.5.5, setting the reranking window to 30 while leaving the underlying RRF window at 10 produced this error.

```text
[text_similarity_reranker] requires [rank_window_size: 30] to be smaller than or equal to its sub retriever's rrf [rank_window_size: 10]
```

### Measured: three rerankers and window size

| Setup | Correct section first | MRR | took (19th) | Round trip (19th) |
| --- | --- | --- | --- | --- |
| rrf only | 0.833 | 0.917 | 61 ms | 111 ms |
| rrf + reranker v2 | 0.944 | 0.968 | 177 ms | 254 ms |
| rrf + reranker v3 | 0.972 | 0.986 | 151 ms | 208 ms |
| rrf + reranker v3.5 | 1.000 | 1.000 | 153 ms | 236 ms |
| rrf (window 30) + reranker v3 (window 30) | 0.972 | 0.986 | 225 ms | 288 ms |
| linear 0.3 / 0.7 + reranker v3 | 0.972 | 0.986 | 149 ms | 216 ms |

- RRF alone put the answer first for 30 of 36 queries. With v3 the count rose to 35. The archive lacks per-query rankings, so we cannot identify which queries improved. For queries with multiple correct sections, we cannot tell whether all those sections ranked in the top three before reranking.
- Widening **both** the RRF and v3 windows from 10 to 30 left Hit@1 and MRR unchanged. The 19th observations rose by 74 ms for `took` and 80 ms for round-trip time. For a follow-up, keep the final response `size` at 10 and test the RRF and reranking windows in this order, 10/10 → 30/10 → 30/30. We did not measure the middle configuration.
- With v3, RRF and linear fusion had the same two quality scores at the one weight combination tested.
- Adding v3 to RRF increased the reported `took` by 90 ms and round-trip time by 97 ms. These differences compare separately sorted 19th observations. They cannot tell us the overhead on any one request. [When to change the window](#key-takeaway)

## How to proceed

This is the order I use. Change one thing at a time and compare on the same query set.

```mermaid
flowchart TD
  A["Build a query set<br/>30 to 50 queries, type, correct section"] --> B["Lexical baseline<br/>Nori + BM25"]
  B --> C["Decide chunking<br/>structure-based, fits most sections"]
  C --> D["Add semantic<br/>v5 text small default"]
  D --> E["Combine<br/>start with rrf"]
  E --> F["Add rerank<br/>default window 10"]
  F --> G{"Target reached?"}
  G -->|"No"| H["Read failed queries by type<br/>change one of chunking, weights, model"]
  H --> D
  G -->|"Yes"| I["Keep growing the set from production query logs"]
```

1. Identify the required section and query type (keyword, paraphrased or mixed) before testing. This comparison covers 36 synthetic queries.
2. Measure the hit rate and latency of lexical search on these queries as your baseline.
3. Choose chunk boundaries and an embedding model first. Then test fusion and reranking settings one at a time on the same index.
4. For each miss, read the documents that outranked the answer. Check whether a similar product code or a word in the title explains the ranking.

See the Elasticsearch [`_rank_eval`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) API documentation for ranking metrics. For this experiment a script sent queries directly so we could compare both rankings and latency across retriever configurations.

<span id="does-fusion-always-find-more-answers"></span>

## Hit rate before and after fusion

We built two fresh local 9.6.0 indices per model from 65 sections in 18 documents and measured hit rates on the same 36 questions with labeled answers. The eight questions without a gold section fall outside this metric. Hit@3 is the fraction with at least one gold section in the first three. In both runs standard-analyzer BM25 hit 30/36, BGE-M3 exact kNN using cosine similarity across all 65 sections hit 36/36 and RRF over up to ten results per list with constant 60 dropped to **35/36**.

With EmbeddingGemma-2 270M, fusion raised Hit@3 from 32/36 to 34/36. We checked both saved runs against the [questions in corpus order](https://github.com/Munsik/engineering-notes/blob/021c1037f4dfe6a2b4c16b9cadb2840efb2c1665/labs/search/retrieval-layer/corpus.json), starting at 1. In each run, questions 17–20 gained a hit and questions 13 and 34 lost one. For question 34, about moving files without a USB drive, the correct section, `laptop-replace#3`, fell from first in vector search to ninth after fusion.

Question 20 asks whom to notify and when during a complete customer service outage. After fusion, the severity definition in `incident-sev#1` ranked first. The reporting instructions in `incident-sev#2` ranked 10th. Hit@3 counts a success even though sending only the top three sections leaves out the reporting instructions. The fused top three contained **all** labeled sections for 31/36 questions. For questions that need several sections, record the missing IDs before [assembling the context](../07-context-assembly/). These synthetic Korean questions and client-side fusion do not measure ANN or EIS rankings.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Widening the reranking window from 10 to 30 lets the reranker score the section ranked 15th among 30 fused candidates, but you still need to check whether the response includes it in the top 10.**

For each query, the search engineer should record the required section ID and its rank after lexical search, vector search, fusion and reranking. If the section is missing from the fused list, leave the reranking window alone. Check filters and chunk boundaries if both searches missed it. If one found it but fusion dropped it, inspect the fusion window and any weights you applied.

Keep fusion fixed when testing a wider reranking window. Keep the change only if the response contains the required section ID and both latency and cost stay within budget.

</aside>

| Decision | Start with | Change when |
| --- | --- | --- |
| Chunk boundaries | Document structure (headings) | No structure: `sentence` |
| Chunk size | A size that fits most sections whole | Top chunk mixes topics: smaller. Needed context gets cut: larger or prepend titles |
| Size for Korean | Do not keep the word-count default as is | Decide from the real chunk length distribution |
| Model | `jina-embeddings-v5-text-small` with explicit `inference_id` | Storage or memory pressure: compare nano or reduced `dimensions` on the same set |
| Combining | `rrf` | You have a query set: compare weights with `linear` |
| Rerank | Jina reranker, default window 10 | Test a wider window if the fused rank falls outside it. Select queries for reranking as you approach the request or token limit. |
| Filters | Before combining, on both searches | |
