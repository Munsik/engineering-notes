---
title: "Switching embedding models in Elasticsearch without losing relevance"
description: "Vectors of equal length from different models can silently change rankings. Test compatible query and document embeddings in a new index before switching the alias."
translatedFrom: cc3bac14c662cede84e016dff009013701ef5796
sidebar:
  label: 08. Model dependency
  order: 8
---

An embedding model changes. Vector dimensions match and no error appears, yet the top documents shift. How can you tell whether the new query vectors are compatible with the stored document vectors?

:::note[Scope]
- Elasticsearch 9.x. Official documentation rechecked in November 2026.
- As in [06](../06-retrieval-layer/), the models are the Jina models on EIS. The same principles apply to other embedding providers.
- Measured on Elastic Cloud Hosted 9.5.5 through the Kibana console proxy, with the documents and 36 queries from 06.
- Test code and results are in [`labs/search/model-dependency/`](https://github.com/Munsik/engineering-notes/tree/main/labs/search/model-dependency).
- Follow-up on Elasticsearch 9.6.0 (local) covered model switching, rollback and search quality.

Both matrices list Elastic Inference Service under Enterprise. Confirm model and region availability on the deployment itself. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 19, 2026)
:::

[Key takeaway](#key-takeaway)

## Where search depends on the model

```mermaid
flowchart LR
  subgraph Indexing
    D["Document"] --> M1["Embed with model A"] --> V[("Stored vectors")]
  end
  subgraph Search
    Q["Query"] --> M2["Embed with model ?"] --> S["Find nearest vectors"]
  end
  V --> S
  M2 -.->|"if not A<br/>no error, ranking breaks"| S
```

There are four ways the two drift apart.

| Case | When it happens | Error? |
| --- | --- | --- |
| The default endpoint changes | An index created without `inference_id` is created again after an upgrade | No |
| `inference_id` updated to a different model with the same dimensions | Trying to switch models by editing the mapping | No |
| Switching to a model with different dimensions | Moving to nano (768) or a reduced `dimensions` endpoint | Yes |
| Searching several indices at once | An alias or wildcard covers indices built with different models | No |

## The default endpoint differs by version

A `semantic_text` field without `inference_id` uses the default endpoint, which depends on deployment type and version ([Default endpoints](https://www.elastic.co/docs/reference/elasticsearch/mapping-reference/semantic-text-setup-configuration#default-endpoints)).

| ECH version | Default `inference_id` | Model |
| --- | --- | --- |
| 9.0 to 9.2 | `.elser-2-elasticsearch` | ELSER on ML nodes |
| 9.3 | `.elser-2-elastic` | ELSER on EIS |
| 9.4 and later | `.jina-embeddings-v5-text-small` | Jina v5 text small on EIS |

In the lab (ECH 9.5.5), a field created without `inference_id` had `.jina-embeddings-v5-text-small`, 1024 dimensions and `cosine` in its mapping.

The trouble is setups that create a new index per date or version. An index created on 9.3 is embedded with ELSER, and one created after upgrading to 9.4 with Jina. Searching both through one alias mixes sparse and dense scores. The official documentation warns about this case too.
Always set `inference_id` on production indices, including in index templates.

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

## A different model with the same dimensions breaks quietly

From Stack 9.3 you can change the `inference_id` of `semantic_text` with the update mapping API. The documentation says you can do so when the new endpoint is compatible, and that it must be compatible with the embeddings already indexed, which usually means the same model.
What Elasticsearch checks for compatibility is the model settings, such as dimensions and similarity. It does not check that the model is the same.

I took an index of 65 sections embedded with `jina-embeddings-v3` and changed its `inference_id` to `jina-embeddings-v5-text-small`. Both are 1024 dimensions and `cosine`.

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

The request succeeded. Search results afterwards:

| | Correct section first | Correct document first |
| --- | --- | --- |
| Before (indexed with v3, searched with v3) | 0.889 | 0.944 |
| After (indexed with v3, searched with v5 small) | 0.000 | 0.056 |

The top 3 for "SL-2040" were documents on Kubernetes resource quotas, alert rules and on-call. No error, no warning. Same dimensions, different model, different vector space.

Changing to a model with different dimensions (an index on nano at 768 dimensions to v5 small at 1024) is rejected.

```text
Cannot update [semantic_text] field [content] because inference endpoint [.jina-embeddings-v5-text-nano] with model settings [service=elastic, task_type=text_embedding, dimensions=768, similarity=cosine, element_type=float, ...
```

Use an `inference_id` change only to point at a different endpoint for the same model, for example separate endpoints for indexing and search with `search_inference_id`. To change models, follow the new-index procedure below.

## Similarity and normalization

`semantic_text` takes similarity from the model settings, so you do not set it. When you put vectors from an external model into `dense_vector` yourself, you do.

| similarity | Requirement | Use when |
| --- | --- | --- |
| `cosine` (default) | None. Vectors are normalized to unit length at index time | You do not know whether the model output is normalized |
| `dot_product` | Float vectors must be unit length, for both documents and queries | The model output is guaranteed to be normalized |

The tolerance for `dot_product` is not in the documentation, so I tried it. I made a 4-dimension vector slightly longer step by step.

| Vector length | Result |
| --- | --- |
| 1.0 | Indexed |
| 1.0001 | Indexed |
| 1.001 | Rejected: `The [dot_product] similarity can only be used with unit-length vectors.` |
| 1.01, 1.05 | Rejected |

If an external model drops normalization in a new version, or switches to a different float precision and the length drifts slightly from 1, indexing starts failing that day. This case does raise an error, but the whole ingest pipeline stops. If I cannot control the output normalization of the model, I use `cosine`.

## Switching: new index, validate, move the alias

To change models, create a new index, validate it, and move the alias in one step.

```mermaid
flowchart TD
  A["Services search only through the alias<br/>it-manual → it-manual-v3-2026-11"] --> B["Create a new index<br/>it-manual-v5s-2026-11 with explicit inference_id"]
  B --> C["Reindex<br/>embeddings recreated with the new model"]
  C --> D["Validate the new index directly with the same query set"]
  D --> E{"Meets the bar?"}
  E -->|"Yes"| F["One _aliases request<br/>remove + add"]
  E -->|"No"| G["Delete the new index, keep the alias"]
  F --> H["Delete the old index after a retention period<br/>to roll back, move the alias back"]
```

```json
POST _reindex?wait_for_completion=true
{
  "source": { "index": "lab-md-v3-2026-11" },
  "dest": { "index": "lab-md-v5s-2026-11" }
}

POST _aliases
{
  "actions": [
    { "remove": { "index": "lab-md-v3-2026-11", "alias": "lab-md-search" } },
    { "add": { "index": "lab-md-v5s-2026-11", "alias": "lab-md-search", "is_write_index": true } }
  ]
}
```

Reindexing the 65 sections in the lab took 0.5 seconds with no failures. The target index had a different `inference_id`, so the embeddings were recreated. With the same `inference_id`, `_source.exclude_vectors: false` copies the embeddings as they are without running inference again (Stack 9.2+). At production scale, estimate the time first from the document count and the EIS ingest rate limit (v5 small: 30,000 requests and 30,000,000 tokens per minute).

An easy mistake during the switch is an alias pointing at both indices. Searching both returned results without error. The `semantic` query embeds the query with each index's own model, so each index produces scores. But the same section appeared twice, and scores from different models were mixed into one ranking.

| Rank | Index | Section | Score |
| --- | --- | --- | --- |
| 1 | v5 small | vpn-win#3 | 0.706 |
| 2 | v3 | vpn-win#3 | 0.699 |
| 3 | v3 | vpn-mac#3 | 0.680 |
| 4 | v5 small | vpn-mac#3 | 0.651 |

Put remove and add in one `_aliases` request so the switch is atomic. Splitting them into two requests creates the state above in between.

## What to prepare for with EIS

| Change | Impact | Preparation |
| --- | --- | --- |
| Model EOL | The endpoint stops working after a set date | Put the EOL dates from the EIS model list on your operations calendar and switch with the procedure above before then |
| Region preference change | If the allowed region does not offer the model, requests fail and are not sent elsewhere | Check that the models you use exist in that region before changing it |
| Rate limits | 429 above the limit. Reindexing and bulk loads hit it first | Tune bulk size and concurrency, and estimate full reindex time in advance |
| Latency | Every search includes a round trip for the query embedding. About 60 ms from ECH Seoul to EIS Tokyo (measured in 06) | Include it in the search response time target |

Changes of external LLM provider (switching the LLM connected to Agent Builder) are covered in [09](../09-agents-in-production/).

## What to watch

Model drift does not raise errors, so watch result quality.

- Run the query set on a schedule. Record the share of correct-section-first results every day with the query set from [06](../06-retrieval-layer/#how-to-proceed), and alert on a big drop. Always run it right after an upgrade, a mapping change or an alias change.
- Check the mappings. Use the request below to see whether the `semantic_text` fields of every index behind an alias use the same `inference_id`. If more than one `inference_id` appears, different models are mixed behind one alias. To run it on a schedule, make it an Elasticsearch request step in a Workflow.

```json
GET lab-md-search/_mapping/field/content
```

## Timing a model switch and rollback

On Elasticsearch 9.6.0 we built separate indices for 1,024-dimensional BGE-M3 and 768-dimensional EmbeddingGemma-2 270M. Embedding 65 sections and 44 questions plus creating, loading and refreshing the index took 3.51 / 2.05 s and 4.47 / 1.56 s respectively. Model caches were left warm when present.

One remove-and-add request for the read alias took 35.09 / 25.76 ms to acknowledge forward and 30.12 / 27.09 ms back. Counts stayed at 65, yet vector Hit@3 fell from 36 to 32 of 36 evaluated questions. Gate on relevance alongside counts and roll back both the query model and the alias if quality slips. We did not probe availability under concurrent traffic or a remote outage.

[Setup and reproduction](https://github.com/Munsik/engineering-notes/tree/main/labs/replay) · [rank1.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank1.json) · [rank2.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/rank2.json) · [models.json](https://github.com/Munsik/engineering-notes/blob/main/labs/replay/results/models.json)

## Decision guide

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Do not swap just the query model on the strength of matching vector dimensions.**

Mixing embeddings can change rankings without an error. Re-embed documents in a separate index with the new model and compare a fixed query set. Defer the alias switch if essential results fall.

</aside>

| Decision | Guide |
| --- | --- |
| `inference_id` | Always explicit on production indices and templates |
| Changing models | New index, reindex, validate with the query set, switch with one `_aliases` request |
| Updating `inference_id` | Only to point at another endpoint for the same model |
| similarity | `cosine` if you cannot control output normalization |
| Searching several indices | Only indices built with the same model behind one alias |
| Watching | Run the query set on a schedule, check `inference_id` in the mappings |
