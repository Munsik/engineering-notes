---
title: "Elasticsearch RAG retrieval with chunking, hybrid search and reranking"
description: "Check whether retrieval returns the supporting passage. Use the same questions to compare chunk boundaries, lexical and vector retrieval, and ranks before and after reranking."
translatedFrom: 8ce0ed15c97490b7eac939d6b0a57317711e87f1
sidebar:
  label: 06. RAG retrieval layer
  order: 6
---

Search returns the right manual but leaves the relevant section out of the candidate list. Before switching rerankers, check the section boundaries and the first retrieval stage at which the passage disappeared.

:::note[Correction · December 19, 2026]
The earlier wording assigned a fixed 0.028 change to any metric. That is the change in Hit@3 when one miss becomes a hit among 36 queries. Rank-weighted scores can move by a different amount.
:::

:::note[Scope]
- Elasticsearch 9.x. Official documentation rechecked in November 2026. GA versions differ by feature, so they are noted in the text.
- The documents are Korean, so embeddings and rerankers are limited to the Jina models on the Elastic Inference Service (EIS). ELSER is recommended for English data in the official documentation and is not covered. Deploying models on your own ML nodes is out of scope.
- Measured on Elastic Cloud Hosted 9.5.5 (AWS Seoul region) through the Kibana console proxy. The EIS endpoint metadata showed `ap-northeast-1` (Tokyo) as the processing region.
- The test data is a fictional internal IT operations manual I wrote: 18 documents (65 sections) and 36 queries. Changing a single Hit@3 miss into a hit raises the mean by 1/36 (about 0.028). A rank-weighted metric can move by a different amount. Use the comparison to guide further tests, not to rank models.
- Test code, documents and results are in [`labs/search/retrieval-layer/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/retrieval-layer).

December 18, 2026 measurements · [Environment, inputs and replay](https://github.com/Munsik/engineering-notes/tree/main/labs/repeat-96)
- Follow-up on Elasticsearch 9.6.0 (local) covered ranking and RRF with two local embedding models.

Both matrices list RRF and Elastic Inference Service under Enterprise. Budget separately for model requests when planning the comparison. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Parts of the retrieval layer

The retrieval layer in RAG breaks into the steps below. Decisions on the indexing side (cleanup, chunking, embedding) require reindexing to change; decisions on the query side (combining, rerank) only change the request. So settle the indexing side first, and carefully.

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

Clean up the source before chunking. What you miss here cannot be recovered later.

| Item | Decide | If you miss it |
| --- | --- | --- |
| Structure | Keep the heading hierarchy (document title, section titles), tables and lists when converting to text | Without section boundaries, chunks cross sections |
| Duplicates and versions | One record for old versions and copies of the same document | Old procedures rank above current ones |
| Permissions | A field per document saying who may see it | Documents the user may not see end up in the LLM context ([07](../07-context-assembly/)) |
| Metadata | Source URL, last updated date, owning team, document type | You cannot cite sources or filter |

For PDFs and scanned documents, text extraction quality is the biggest variable. Pull a few samples of each source format and have a person read the extracted text first. If tables collapse into one line or page headers land in the middle of the body, no amount of chunking tuning will help.

### In Elastic

- Text extraction can be done with the `attachment` processor in an ingest pipeline. If structure matters, converting to Markdown outside the pipeline is easier to work with. Jina Reader on EIS (`document_extraction`), which turns PDFs, images and web pages into Markdown, is preview on Stack from 9.6 (also preview on Serverless). The measurements in this article were made on 9.5.5, so I did not use it here. For scanned documents it runs OCR with the `jina-ocr-v1` model ([Document extraction with Jina Reader on EIS](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#document-extraction-on-eis)).
- Put metadata in separate `keyword` and `date` fields. They are used later for filters and permissions.
- Put the body into both a `semantic_text` field and a `text` field that uses Nori, so lexical and semantic results can be combined in one index ([hybrid](#hybrid-how-to-combine-lexical-and-semantic)).

## Chunking

### What to decide

A chunk is both the unit of a search result and the unit passed to the LLM. Decide three things.

- Boundaries: cut at a fixed length, or follow the document structure (headings, paragraphs)
- Size and overlap: a size that holds one topic per chunk. Overlap carries context across boundaries but increases storage and duplicate results
- Added context: whether to prepend the document and section titles when a chunk on its own does not say what it is about

**How many tokens do headings cost?** I used the public [Jina v5 small tokenizer](https://huggingface.co/jinaai/jina-embeddings-v5-text-small/tree/dd76d535f5447ca3897a9c893fb1e612ead98192) on the same 65 Korean sections twice, loading it afresh each time. Body text alone contained 1,692 whitespace-separated units and 4,704 tokens (median 71, range 40–141). Adding the document title and section heading raised the total to 6,057 (median 92, range 58–163), **28.8% more**. Both runs agreed on every section.

Count the IDs returned for the actual passage, excluding special tokens and task prompts here. Longer passages leave less room for context. If the longest exceed your budget, trim repeated headings and rerun retrieval evaluation. The earlier 36-query test gained no accuracy from adding headings. These are local counts, with no EIS inference or billing measurement. [Raw results](https://github.com/Munsik/engineering-notes/blob/main/labs/repeat-96/local-tokens.json)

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

| Setup | Chunks | Chunk length (words, upper middle) | Chunks crossing sections | Correct section first | Correct document first |
| --- | --- | --- | --- | --- | --- |
| Whole document, `sentence` default | 18 | 118 | 18 | 0.444 | 0.972 |
| Whole document, `sentence` 60/1 | 52 | 48 | 37 | 0.667 | 0.917 |
| Whole document, `word` 60/20 | 54 | 56 | 52 | 0.583 | 0.917 |
| Whole document, `recursive` markdown 120 | 27 | 85 | 20 | 0.500 | 0.944 |
| Whole document, `recursive` markdown 40 | 83 | 28 | 0 | 0.889 | 0.917 |
| Pre-split by section, titles prepended, `none` | 65 | Unrecorded | 0 | 0.861 | 0.917 |

What I read from it:

- With the defaults, each document became one chunk. All four sections together are about 120 words, well under 250. The right document came first almost every time (0.972), but the right section less than half the time. In RAG the whole document would go to the LLM.
- Smaller `sentence` and `word` chunks improved section accuracy, but more than 70% of chunks crossed a section boundary. With `sentence` 60, the number in "## 2. 처음 접속하기" stayed in the previous chunk and the next chunk started at "처음 접속하기", because a heading is not treated as a sentence boundary.
- `recursive` markdown splits at headings first. But if `max_chunk_size` is large enough to hold several sections, it merges them (20 crossing chunks at 120). With a value slightly larger than one section (40), no chunk crossed a section.
- Pre-splitting by section with `none` and `recursive` 40 gave similar results. The difference shows up when a section is long: `recursive` splits it again, and the second chunk has no section title.

The order I use:

1. If the source has heading structure, split along it: the `recursive` `markdown` group for Markdown, otherwise split by section outside the pipeline.
2. Start with a size that fits most sections whole. Look at the section length distribution per document type first.
3. If many documents have long sections that get split again, switch to pre-splitting and prepend "document title > section title" to each chunk. Here, prepending titles (0.861) and not prepending (0.889) differed by one query. Titles help most when the section body alone does not tell you the topic, so decide with your query set.

## Embedding model and dimensions

### What to decide

| Item | Look at |
| --- | --- |
| Language | Whether the model was evaluated on Korean queries and documents. Multilingual models still differ by language |
| Max input length | Comfortably longer than the chunk size. Beyond it, input is truncated or rejected |
| Dimensions | Storage and memory. HNSW is faster when vectors fit in memory |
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

- On ECH 9.4 and later, a `semantic_text` field created without `inference_id` uses `.jina-embeddings-v5-text-small`. The default endpoint differs by version and deployment type, so always set `inference_id` on production indices ([08](../08-model-dependency/)).
- The status of v5 text small differs between pages. The EIS page lists it as Stack preview 9.4, the model list as GA 9.3, and the endpoint metadata in the lab (ECH 9.5.5) said `ga`. Recheck against the docs for your version when you adopt it.
- `jina-embeddings-v5-omni-small` and `jina-embeddings-v5-omni-nano` put text, images and PDFs in one vector space. They are GA in Stack 9.3. `semantic_text` accepts text only from 9.4, and the `semantic` field accepts every format from 9.5 ([Jina v5 omni embedding models](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis#jina-embeddings-v5-omni)). I did not use them because this article covers text documents only.
- A separate endpoint with `dimensions` returns shorter vectors. Jina v5 is trained to put most information in the leading dimensions, so truncation costs less accuracy.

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

Storage is decided by Elasticsearch. From 9.1, new `semantic_text` dense fields with 64 or more dimensions are quantized with `bbq_hnsw`, and from 9.4 the original vectors are stored as `bfloat16` instead of float. In the lab, the mapping with `include_defaults` showed `index_options.dense_vector.element_type: bfloat16`.

### Measured: models and dimensions

Same section-level layout with titles, only the model changed. Vector size was measured with `_disk_usage` after a force merge.

| Model | Storage per vector (bytes) | Correct section first | Paraphrased queries first | Search took (19th) |
| --- | --- | --- | --- | --- |
| v5 text small 1024 | about 2,190 | 0.861 | 0.917 | 60 ms |
| v5 text small 256 | about 784 | 0.833 | 0.833 | 60 ms |
| v5 text nano 768 | about 1,646 | 0.944 | 1.000 | 58 ms |
| v3 1024 | about 2,190 | 0.889 | 0.750 | 137 ms |

- A 1024-dimension vector took about 2,190 bytes: the `bfloat16` original (1024 × 2 bytes) plus the BBQ quantized copy. At 256 dimensions it drops to about a third.
- On this small set nano beat small. That is 3 queries out of 36, which is not evidence that nano is the better model. What I take from it is that nano is good enough for documents like these.
- Lexical search took 1 ms and this setup took 60 ms. The retrieval paths also differ. We did not time query embedding or the Seoul–Tokyo EIS round trip separately, so we cannot apportion the 59 ms gap.

How I pick:

1. Start with the default, v5 text small. Its 32K input limit means chunk size changes will not hit the limit.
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

- Rank-based (RRF): uses only the ranks of the two result lists. Score scales do not need to match and there is almost nothing to tune. But it mixes half and half even when one side is clearly right and the other wrong.
- Score-based (weighted sum): normalizes scores to between 0 and 1, multiplies by weights and adds. You can tune it to your query mix, but you need a query set to choose the weights.

Apply conditions such as permissions, date range and document type as filters to both searches before combining. Filtering after combining can remove the whole top N and leave nothing.

### In Elastic

Use the `rrf` and `linear` retrievers. Both take the top `rank_window_size` results (default 10) from each sub-retriever and combine them. The `minmax` and `l2_norm` normalizers of `linear` and the top-level `normalizer` are described by version in [Linear retriever](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/linear-retriever).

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

- From 9.3, a filter on a dense `semantic_text` query is applied before the kNN search (pre-filter). That avoids empty results from filtering after combining.
- The same combination is available in ES|QL. `FORK` is Stack GA 9.4 and `FUSE` is GA 9.5. Here I use retrievers.

### Measured: lexical, semantic, rrf, linear

| Method | Correct section first | Keyword queries | Paraphrased queries | Mixed queries |
| --- | --- | --- | --- | --- |
| Lexical (Nori) | 0.833 | 1.000 | 0.583 | 0.917 |
| Semantic | 0.861 | 0.917 | 0.917 | 0.750 |
| rrf (defaults) | 0.833 | 0.917 | 0.833 | 0.750 |
| linear 0.3 / 0.7 | 0.944 | 1.000 | 0.917 | 0.917 |
| linear 0.5 / 0.5 | 0.917 | 1.000 | 0.833 | 0.917 |
| linear 0.7 / 0.3 | 0.861 | 1.000 | 0.667 | 0.917 |

Weights are lexical / semantic. The queries where the two disagreed show why.

- "SL-5010 오류" (SL-5010 error): lexical put the correct macOS section first. Semantic put the Windows section, full of other SL- codes, first. rrf followed the semantic order.
- "집에서 회사망 붙었는데 위키가 안 열려요" (connected to the company network from home but the wiki won't open): lexical put the wiki writing guide first because "위키" is in its title. Semantic found the DNS section of the VPN document.
- "월말에 운영 반영이 막혀 있는 이유" (why production releases are blocked at month end): the correct document (deployment freeze) was not in lexical's top 3, because the document says "운영 배포" and "동결", not these words.

On this set rrf did no better than semantic alone. Because it mixes half and half when the two disagree, the correct section dropped to second on queries only one side got right. linear leans toward its weights, so once I found weights that fit the query mix, it beat both.

The order I use:

1. Start with rrf. With nothing to tune, it is the safest choice when you have no query set.
2. Once you have a query set, switch to linear and compare a few weights. Look at the share of keyword and paraphrased queries in real user logs first.
3. Change weights in steps of 0.1. On a small set, 0.05 is one or two queries.

## Rerank

### What to decide

A reranker reads the query and the document together and scores relevance again. It is more accurate than the earlier steps but runs the model per document, so it only runs on the top results from the earlier step.

- How many: more candidates raise the chance the answer is in the window, but add latency and cost
- What text: the chunk body alone or with titles
- Latency budget: whether it fits the search response time target

### In Elastic

Wrap another retriever with the `text_similarity_reranker` retriever and use a Jina reranker on EIS by endpoint name.

| Model | Endpoint | Method | Input |
| --- | --- | --- | --- |
| jina-reranker-v2-base-multilingual | `.jina-reranker-v2-base-multilingual` | Cross-encoder, one document at a time | 1K tokens. Longer input is split automatically |
| jina-reranker-v3 | `.jina-reranker-v3` | Listwise, reads candidates together | 131K tokens, up to 64 documents at once (per the [Jina release post](https://jina.ai/news/jina-reranker-v3-0-6b-listwise-reranker-for-sota-multilingual-retrieval/)). On EIS in ECH 9.5.5, one request accepted up to 1,000 documents (more returned a 400 error), and text past roughly the first 2,000 tokens of each document did not affect the score (cut off without an error, measured) |
| jina-reranker-v3.5 | `.jina-reranker-v3.5` | Listwise | 131K tokens |

This is how I measured the v3 limits on EIS. I compared a document with a relevant sentence appended after filler text against one with an unrelated sentence after the same filler. With 2,040 filler words the relevant document scored high (0.54); from 2,100 words on, the two documents got the same scores. There was no error or warning. When reranking long chunks with v3, split them so that what matters for the decision falls within the first 2,000 tokens. Up to 1,000 documents worked; 2,000 returned the error `must contain at most 1000 documents`.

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

The reranker's `rank_window_size` cannot be larger than the sub-retriever's `rank_window_size`. Raising only the reranker window to 30 gives the error below. Raise both.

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

- RRF alone put the answer first for 30 of 36 queries. With v3 the count rose to 35. The archive lacks per-query rankings, so we cannot identify which queries improved or verify that every answer started in the top three.
- Widening **both** the RRF and v3 windows from 10 to 30 left Hit@1 and MRR unchanged. `took` rose by 74 ms and round-trip time by 80 ms. Log candidate ranks for each query. If answers occur at ranks 11–30, vary one window at a time.
- With v3, RRF and linear fusion had the same two quality scores at the one weight combination tested.
- Adding v3 to RRF increased the reported `took` by 90 ms and round-trip time by 97 ms. These differences compare separately sorted 19th observations. They cannot tell us the overhead on any one request.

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

1. Build the query set first. Take queries from real users and note the correct section and the type (keyword, paraphrased, mixed) for each. Even 36, as here, show the direction.
2. Measure a lexical baseline. To say semantic search made things better, you need the baseline.
3. Finish the indexing-side decisions (chunking, model) first, because each change means reindexing. Then compare query-side changes (combining, rerank) by changing only the request.
4. Read the failed queries one by one. Numbers alone do not tell you what to change. Reasons like "another document with similar codes came first" or "lexical pulled toward a title word" tell you what to change next.

I compared with a script. Elasticsearch's [`_rank_eval`](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) API can do it too, but to change retriever setups and track latency at the same time, a script that sends the queries directly was easier.

<span id="does-fusion-always-find-more-answers"></span>

## Hit rate before and after fusion

We built two fresh local 9.6.0 indices per model from 65 sections in 18 documents and evaluated the same 36 questions. Hit@3 is the fraction with at least one gold section in the first three. In both runs standard-analyzer BM25 hit 30/36, exact BGE-M3 cosine search hit 36/36 and RRF over each top ten with constant 60 dropped to **35/36**.

With EmbeddingGemma-2 270M the direction reversed, from 32/36 vector hits to 34/36 fused. If coverage drops, inspect questions where fusion pushed a gold section out of the top three before adjusting candidate depth or weights. These synthetic Korean questions and client-side fusion do not measure ANN or EIS rankings.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not widen the reranking window when retrieval missed the answer entirely.**

Suppose the answer is absent from all 100 candidates. Reranking 10 or 30 of them cannot recover it. Check chunk boundaries and filters if both lexical and vector retrieval missed it. If the answer was retrieved at rank 15, a window of 30 instead of 10 would include it.

</aside>

| Decision | Start with | Change when |
| --- | --- | --- |
| Chunk boundaries | Document structure (headings) | No structure: `sentence` |
| Chunk size | A size that fits most sections whole | Top chunk mixes topics: smaller. Needed context gets cut: larger or prepend titles |
| Size for Korean | Do not keep the word-count default as is | Decide from the real chunk length distribution |
| Model | `jina-embeddings-v5-text-small` with explicit `inference_id` | Storage or memory pressure: compare nano or reduced `dimensions` on the same set |
| Combining | `rrf` | You have a query set: compare weights with `linear` |
| Rerank | Jina reranker, default window 10 | Answer outside the window: raise the window together with the sub-retriever. Searches exceed 600 per minute: choose which queries to rerank |
| Filters | Before combining, on both searches | |
