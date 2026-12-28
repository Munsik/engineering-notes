---
title: "Checking search quality when switching embedding models in Elasticsearch"
description: "A new query model can change rankings even when dimensions match. Re-embed the documents and defer cutover if key results drop on the same queries."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 08. Model dependency
  order: 8
tags: [rag, search]
measuredVersions: ["9.5.5", "9.6.0"]
lastReviewed: '2026-12-25'
---

An employee needs approval to ship an emergency patch during the year-end release freeze. Your search page shows three results. You’ve reindexed every document with the new embedding model, and searches succeed. Before switching, how do you check that the approval procedure still appears in those three results?

[Key takeaway](#key-takeaway)

:::note[Scope]
- On December 25, 2026, we rechecked the Elasticsearch 9.x documentation on mappings, reindexing and EIS requirements. The Elastic Cloud Hosted (ECH) 9.5.5 test used Jina models on Elastic Inference Service (EIS). Two other models ran locally on 9.6.0. Both tests used 65 synthetic manual sections and 36 evaluation questions from [06](../06-retrieval-layer/).
- The [test code](https://github.com/Munsik/engineering-notes/tree/main/labs/search/model-dependency) and [ECH results](https://github.com/Munsik/engineering-notes/blob/main/labs/search/model-dependency/results/ech-9.5.5.json) are existing records. The Kibana console proxy returned HTTP 200 even for errors, so the test checked response bodies. We have no repeat measurements of ECH variability.
- ECH Enterprise enables EIS automatically. To use EIS through [Cloud Connect](https://www.elastic.co/docs/deploy-manage/cloud-connect), self-managed clusters need Elasticsearch 9.3 or later and an Enterprise or active trial license. Your [Elastic Cloud account](https://www.elastic.co/docs/explore-analyze/elastic-inference/connect-self-managed-cluster-to-eis) must also have an active trial or billing information on file. Model access may be limited, and EIS charges depend on usage. [Self-managed subscriptions](https://www.elastic.co/subscriptions) · [ECH subscriptions](https://www.elastic.co/subscriptions/cloud)
:::

## Where search depends on the model

Search compares vectors representing documents and queries. Even when their dimensions and magnitudes match, the nearest results can change if the coordinates mean different things.

For [`semantic_text`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-reference), `inference_id` selects the endpoint for documents. Queries use `search_inference_id` when set and `inference_id` otherwise. Separate endpoints can serve indexing and search if they use the same model with compatible settings.

## The default endpoint differs by version

[ECH defaults](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints) apply when you map a `semantic_text` field. An existing field keeps its endpoint when you upgrade the cluster. The table assumes you omit `inference_id` and leave the index default unchanged.

| When you map the field | Default endpoint |
| --- | --- |
| ECH 9.0–9.2 | `.elser-2-elasticsearch` (ML node) |
| ECH 9.3 | `.elser-2-elastic` |
| ECH 9.4 or later, index created before 9.4 | `.elser-2-elastic` |
| ECH 9.4 or later, index created on 9.4 or later | `.jina-embeddings-v5-text-small` |

Serverless defaults to `.jina-embeddings-v5-text-small`. On self-managed clusters, the default depends on whether the cluster is connected to EIS through Cloud Connect when you map the field.

A new index on ECH 9.5.5 defaulted to Jina v5 small with 1,024 dimensions and `cosine`. Adding a new index to an existing alias after an upgrade can mix ELSER and Jina scores. Specify the endpoint on production indices and index templates.

```json
PUT _index_template/it-manual
{
  "index_patterns": ["it-manual-*"],
  "template": {
    "mappings": {
      "properties": {
        "content": {
          "type": "semantic_text",
          "inference_id": ".jina-embeddings-v5-text-small"
        }
      }
    }
  }
}
```

<span id="a-different-model-with-the-same-dimensions-breaks-quietly"></span>

## Ranking changes at the same dimensions

On 9.3 and later, a replacement endpoint must be compatible with existing embeddings. That restriction does not apply to a field with no indexed values. On 9.0–9.2, you can’t update `inference_id`. The test kept 65 sections embedded with Jina v3 and changed `inference_id` to v5 small. [Experiment C in 06](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/results/ech-9.5.5.json) recorded 1,024 dimensions for both models. With no separate `search_inference_id`, queries use the new model. So would any newly indexed documents. The test added none. This request modifies an existing lab index. Keep it out of production.

```json
PUT lab-rl-c4/_mapping
{
  "properties": {
    "content": {
      "type": "semantic_text",
      "inference_id": ".jina-embeddings-v5-text-small",
      "chunking_settings": { "strategy": "none" }
    }
  }
}
```

For each of 36 questions, the test checked whether the first result matched a labeled section ID. It also scored a match on the document ID alone. For example, `vpn-win#3` belongs to `vpn-win`. Use the section metric when readers need the exact passage.

| Document / query model | Correct section first | Correct document first |
| --- | --- | --- |
| v3 / v3 | 0.889 | 0.944 |
| v3 / v5 small | 0.000 | 0.056 |
| v5 small / v5 small on a new index | 0.861 | 0.917 |

With 36 questions, the rounded rates correspond to 32, 0 and 31 correct sections in first place. Even in the second row, two questions scored a hit by document ID alone.

The mapping update succeeded, yet `SL-2040` returned sections on resource quotas, alert rules and on-call duty. The update from 768-dimensional nano to 1,024-dimensional small failed. The third row comes from a separate reindex. The candidate returned the same rates directly and through the alias after cutover. Those aggregates cannot identify which questions missed their targets.

A [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/f54bac790a988fcc17c0334b377f6047e3cd8370/labs/editorial-103/scope-and-ranking) used a as the correct document. We assigned (1, 0) to a and (0, 1) to b and queried with (1, 0). Moving the read alias to an index with the vectors swapped put b first. Changing the query to (0, 1) restored a to first place. Both runs also returned a first after rolling back the index and query together. We chose the coordinates by hand, so this test tells us nothing about the quality of a particular model.

### The same candidates can change places

Suppose only the first section goes into the answer prompt. In a [two-section test](https://github.com/Munsik/engineering-notes/tree/2a406dcb2b5a21a7234d29dc59284c7180a54fdc/labs/editorial-103/verdict-and-rank), we assigned (1, 0) to required section a and (0, 1) to section b. Ranking by cosine similarity put a first for query vector (1, 0). Switching to (0, 1) put b first. Restoring the original vector put a back on top. Passing both sections would keep a in the prompt either way. Both runs on self-managed Elasticsearch 9.6.0 Basic returned the same order at each step. We set the coordinates by hand without calling a model.

## Similarity and normalization

For external float vectors in [`dense_vector`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/dense-vector), check which similarity the model recommends. With `cosine`, Elasticsearch normalizes vectors at index time and rejects zero vectors. With `dot_product`, both document and query vectors must have unit length.

In a [separate test](https://github.com/Munsik/engineering-notes/tree/5ed47408e4e1d74cf407abd0744e7ad09005becb/labs/editorial-103/vector-and-deadline) on self-managed Elasticsearch 9.6.0 with a trial license, we indexed a vector with four coordinates of 0.5 each. After we doubled each value, `cosine` accepted the vector and `dot_product` rejected it. Both rejected the zero vector and accepted the original vector again. We saw the same behavior in two runs. Successful indexing alone tells you little about model compatibility.

Scaling `[0.5, 0.5, 0.5, 0.5]` on ECH, the `dot_product` test accepted magnitudes of 1 and 1.0001 and rejected 1.001, 1.01 and 1.05. These observations establish no guaranteed tolerance. Inspect the failed items’ vector magnitudes and the model’s normalization settings.

## Switching models

This example assumes the alias points only to the old index and you can pause writes. If writes continue, first plan how to apply and verify inserts, updates and deletions on both indices.

1. The [reindex API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-reindex) requires `_source` on the original documents and does not copy source settings. Create the destination with the analysis settings and mappings first. Configure `content` with v5 small as above and `chunking_settings.strategy: none` because the lab already split the sections.
2. Re-embed the source text with the request below. On 9.2 and later, [`_source.exclude_vectors: false`](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-search-retrieval) lets you reuse embeddings only when the `inference_id` stays the same. If you include existing embeddings and the destination uses a different `inference_id`, reindexing fails for those documents.

```json
POST _reindex?wait_for_completion=true&refresh=true
{
  "source": { "index": "lab-md-v3-2026-11" },
  "dest": { "index": "lab-md-v5s-2026-11" }
}
```

The ECH reindex summary recorded 65 documents, zero failures and 540 ms. One observation cannot tell you how long to reserve for cutover. Check the failures list and reconcile IDs. Run the same questions against the old alias and the candidate index directly. Keep the existing alias if any required section falls outside its agreed rank.

Suppose at least three of four questions must return the correct section in the top three, and the emergency patch question must be one of them. If three questions pass and the patch procedure ranks third, you can proceed. If another question passes instead and the patch procedure ranks fourth, hold off. If that query returns no response, record the rank as unknown and rerun it before switching.

If the candidate passes, switch in one [aliases API](https://www.elastic.co/docs/manage-data/data-store/aliases) request. This operational example adds `must_exist` to the lab request so a missing alias on removal prevents the add from succeeding alone.

```json
POST _aliases
{
  "actions": [
    { "remove": { "index": "lab-md-v3-2026-11", "alias": "lab-md-search", "must_exist": true } },
    { "add": { "index": "lab-md-v5s-2026-11", "alias": "lab-md-search", "is_write_index": true } }
  ]
}
```

Check `acknowledged` and `errors`, then verify the alias target and rankings again. When the test searched both indices together, `vpn-win#3` took both first and second place for `SL-2040` with scores of 0.706 and 0.699. This is a single ECH record, and the request code that produced it is not in the repository.

How much space can two copies of a section take up? In a [synthetic 9.6.0 Trial test](https://github.com/Munsik/engineering-notes/tree/b597961440bf76c03b82abb9248b81ac1a9d956e/labs/editorial-103/ties-and-copies), each index contained sections 1, 2 and 3. We sorted by section number, then version. With the read alias pointing to the old index, the first three results were 1, 2 and 3. With both indices, we got 1, 1 and 2 in both runs. Required section 3 returned when we switched to the new index alone. This test used no relevance scores. At cutover, check both the alias targets and the distinct section IDs on screen.

## What to prepare for with EIS

- The [EIS model catalog](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-supported-models) lists Jina Embeddings v3, v5 Text Small and v5 Text Nano as generally available (GA) with Stack version 9.3. ECH changed its default later, in 9.4. All three end-of-life dates were blank when we checked. Check again before cutover.
- Open both the new model and the rollback model in the [model list](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis). Make sure you can use each in a [region your organization allows](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-region-and-hosting). A policy that excludes every region supporting the old model can prevent rollback even if you keep the original index.
- The [per-organization model limits](https://www.elastic.co/docs/explore-analyze/elastic-inference/eis-rate-limits) for Jina v5 small ingest are 30,000 requests and 30,000,000 tokens per minute. Whichever limit you reach first applies. On a 429, reduce concurrency and estimate remaining time from measured throughput. Search has separate limits.

See [09](../09-agents-in-production/) for switching the LLM connected to Agent Builder.

## What to watch

Record the target index and both endpoint settings after upgrades or mapping changes, and before and after cutover. Rerun [the questions from 06](../06-retrieval-layer/#how-to-proceed) and record the rank of each expected section.

```json
GET _alias/lab-md-search
GET lab-md-search/_mapping/field/content
```

## Timing a model switch and rollback

Each local model on 9.6.0 embedded 65 sections and 44 questions. The [test script](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/retrieval.py) appended eight questions from 07 to the 36 from 06. It assigned no section IDs to the extra eight, so only the first 36 counted. Hit@3 measures the share of questions with at least one correct section among the first three vector results. The test used exact kNN, computing `cosineSimilarity` over every section. It did not clear model caches between runs. Neither model received task prefixes on the questions or sections. The [EmbeddingGemma 2 model card](https://ai.google.dev/gemma/docs/embeddinggemma/model_card_2) says omitting them still works but reduces precision, so these results don't compare the two models' quality.

| Measurement | Run 1 | Run 2 |
| --- | --- | --- |
| Prepare BGE-M3, 1,024 dimensions | 3.51 s | 2.05 s |
| Prepare EmbeddingGemma-2 270M, 768 dimensions | 4.47 s | 1.56 s |
| Read alias switch acknowledgment | 35.09 ms | 25.76 ms |
| Rollback acknowledgment | 30.12 ms | 27.09 ms |

Preparation included embedding the sections and questions, creating the index, loading the data and refreshing the index. The switch and rollback timers covered only the alias change request and response. They excluded subsequent count and ranking checks.

Both runs still counted 65 documents after the cutover from BGE-M3 to EmbeddingGemma-2 270M, yet Hit@3 fell from 36/36 to 32/36. For the Korean query “급한 보안 패치를 연말에 내보내야 해요” (“I need to ship an emergency security patch at year-end”), `deploy-freeze#2` dropped from first to fifth in both runs. Showing five results would cover that question. But for the question about missing an overnight page, the wrong section of the right manual, `oncall#3`, came first. The required section, `oncall#2`, ranked sixth both times.

If the emergency patch section must stay in the top three, defer cutover. If you have already switched, confirm that the old index is current, restore both the alias and the external query model, then rerun the question. The lab checked only the count after rollback. The emergency patch section’s rank after rollback is unknown. The test did not measure availability under concurrent traffic.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

[Key takeaway](#key-takeaway)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Defer cutover if a required section falls outside the visible results or you can’t verify its rank.**

Before deployment, have the search team record the expected section ID and acceptable rank for each critical question. Switching only the query model can change the results even when dimensions match. With Jina v3 documents and v5 small queries, no correct section ranked first across 36 questions.

In a separate local test, the emergency patch section dropped from first to fifth in both runs even after we re-embedded the documents. Anyone who sees only three results would miss it.

Reconcile document IDs and reindex failures, then run the same questions against the candidate index directly. Move the alias once every required section meets its cutoff and you’ve confirmed you can return to the old model. If a required section falls out of range after cutover, confirm that the old index is current, restore both the alias and the query model, and rerun the questions to verify recovery.

</aside>
