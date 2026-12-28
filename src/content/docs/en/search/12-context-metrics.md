---
title: "Evaluating RAG retrieval and model inputs with Recall, MRR and nDCG"
description: "The top manual may contain an access limit that the prompt omits. Score Elasticsearch rankings with six metrics and check which facts reach the model."
translatedFrom: 6286af5e9ec9e7db0d23897a2d01de11c1b746b7
sidebar:
  label: 12. Retrieval and context metrics
  order: 12
tags: [search, rag]
measuredVersions: ["9.6.0"]
lastReviewed: '2026-12-24'
---

“I need to look up some data in the production database.” Would you judge this search by the manual’s rank or by the facts that actually reach the model?

In [note 07](../07-context-assembly/), the top three results all came from the production database access manual. The archived checks show that the answer included the manual ID but lacked the exact phrase **“4시간” (four hours)**.

A reader could open the first result and read the whole manual. In the top-three test, the model received sections on errors, connection instructions and file exports. The default duration was in a fourth section, on requesting access.

[Note 10](../10-rag-evaluation/) looked at how to grade an answer. When an answer omits a number, I open the request that produced it and **check the text sent to the model for the number and the conditions that apply to it**.

In retrieval-augmented generation (RAG), a model draws on retrieved material to answer a question. The **context layer** finds sources the user can access, ranks the results and selects the passages to include in the model input.

:::note[Scope and exercise]
- I checked the Elasticsearch [ranking evaluation guide](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) on December 21, 2026. You can calculate these metrics offline from ranked IDs and grades.
- The [scoring records from note 07](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json) came from an earlier experiment on Elastic Cloud Hosted 9.5.5. For this note I ran two trials on fictional IT manuals, retrieving sections with self-managed Elasticsearch 9.6.0 and reranking them with an external model. I generated no new answers.
- [Reorder the results in your browser](../../../labs/context-metrics/?lang=en) · [Scoring code and input files](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics)

[Reciprocal rank fusion (RRF) became generally available in Elastic Stack 8.16](https://www.elastic.co/blog/whats-new-elastic-8-16-0). This test used a trial license. Both matrices list RRF under Enterprise. Recomputing ranking metrics from saved judgments needs no cluster. ([Self-managed](https://www.elastic.co/subscriptions) · [Elastic Cloud Hosted](https://www.elastic.co/subscriptions/cloud), December 21, 2026)
:::

[Key takeaway](#key-takeaway)

## How a useful result can leave out a fact

I ran the same Korean query on Elasticsearch 9.6.0. [Reciprocal rank fusion (RRF)](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever) combined the rankings from keyword and vector search. The connection instructions ranked second in note 07 and third here. The calculations and exercise use the new order.

Each heading starts a section of the manual. The user never asked about duration. For this question (s23), we decided a first-time user should learn both **how to connect and how long access lasts by default**. Following the [judgments from note 06](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/corpus.json), we give each of those two sections one point and the others zero.

| Rank | What the section says | Grade |
| --- | --- | --- |
| 1 | #3 · DBG-110 means approval expired | 0 |
| 2 | #4 · Downloading a file requires a separate request | 0 |
| 3 | #1 · **Connect through DBGate** | 1 |
| 4 | #2 · **Four hours by default**, up to eight on request | 1 |

`#2` means the second section of the manual. It ranked fourth. The first result mentions approval, but it gives no duration.

**K, the number after @, is the last rank you score.** At @3, read only the first three rows. Likewise, nDCG@5 scores the first five results and nDCG@10 the first ten. You decide separately how many to send to the model.

### Three ways to score one relevant result

Cover the fourth row. The DBGate section is the only relevant result left.

| What to ask | Metric | Calculation |
| --- | --- | --- |
| Did we get any relevant result? | Hit@3 | Yes, so **1** |
| How many of the three slots were useful? | Precision@3 | One hit ÷ three slots = **0.333** |
| How many of the two required sections did we find? | Recall@3 | One hit ÷ two relevant sections = **0.500** |

In this exercise, precision divides by **all available slots**, including empty ones. Recall divides by **all the sections we needed**. Uncover the fourth row and precision becomes 2/4 while recall reaches 2/2. We found both sections, yet half the results still contribute nothing to this answer.

### How position changes the score

You have to read down to the third result to find DBGate. **Reciprocal rank (RR)** is one divided by the rank of the first relevant result. First place earns 1, second earns 1/2 and third earns 1/3. If no relevant result appears within the cutoff, RR is zero.

| Metric | What it rewards | Score on this question |
| --- | --- | --- |
| RR@3 | Finding the first relevant section early | 1/3 = **0.333** |
| AP@3, average precision | High precision each time a relevant result appears | (1/3 + 0 for the missing hit) ÷ 2 = **0.167** |
| nDCG@3 | Placing highly rated sections near the top | 0.500 ÷ 1.631 ≈ **0.307** |

For AP, add up precision at each relevant rank. We divide by the total number of relevant sections, including any outside the cutoff.

At rank four we find the second hit. RR stays the same because the first hit still ranks third. Add precision at rank three (1/3) to precision at rank four (2/4) and divide by two. AP@4 rises to **0.417**.

### How nDCG comes out to 0.307

To calculate nDCG, divide the points earned in the actual order by the most points possible. You need only the ranks and the grades. The search engine’s `_score` does not enter the calculation.

- **Gain** gives each section a value. With `2^grade - 1`, grades 0, 1, 2 and 3 earn 0, 1, 3 and 7 points.
- **Discounted cumulative gain** divides each value by `log₂(rank + 1)` before adding them. First gets full credit, second about 63%, third half. Only rank 3 earns points, so DCG@3 is 0.5.
- **Normalized** means relative to the best possible score. Place the two relevant sections first and second to earn 1 and about 0.631 points. Their sum is the ideal DCG (IDCG). Dividing gives `0.500 / 1.631 ≈ 0.307`. That is 30.7% of the ideal score. We found one of two relevant sections, so recall is 50%.

Each arrow in the bars reads “rank → points earned at that rank.” The top bar shows the measured order. The lower bar represents the best possible order under the same judgments.

![The third result contributes 0.500 points. The ideal first and second results together contribute 1.631.](../../../../assets/search/context-dcg.svg)

### Change the cutoff and the model input separately

Select **Measured · RRF** in the [exercise](../../../labs/context-metrics/?lang=en). Predict how many required facts will reach the model and select that count. Compare your prediction with the simulated input, then follow the rows in order. The exercise lets you send up to K sections. Reset exercise restores the initial ranking. The exercise takes whole sections from the recorded ranking and simulates sending them. It runs no live search or model call.

| Change | Recall | nDCG | Evidence in the input |
| --- | --- | --- | --- |
| Start at K=3, send 3 | 0.500 | 0.307 | DBGate only |
| Set K=4, still send 3 | 1.000 | 0.571 | Still just DBGate |
| Keep K=4, send 4 | 1.000 | 0.571 | DBGate and the four-hour default |

In the second row, recall and nDCG rise while the simulated input stays the same. Only the third row adds the duration. **When an answer omits a fact, compare the search results with the text sent to the model.**

Return to Measured · RRF with K and the input limit both set to 3. If you move the fourth section up one place, which instruction drops out? Both sections have a grade of 1, so Recall@3 stays at 0.500 and nDCG@3 at 0.307. The simulated input now includes the four-hour default but omits DBGate. If the user needs both facts, record which sentence is missing alongside the scores.

Practice mode assigns grade 3 to the duration and grade 2 to the access method. Put them first and second, then swap them. Recall stays the same. nDCG is higher with the grade 3 section first. The published averages exclude practice scores.

## Reading MRR and MAP across questions

Average the Hit values to get Hit Rate, the RR values to get MRR, and the AP values to get MAP. The M in MRR and MAP stands for mean.

Consider three queries from the keyword search (BM25) run.

| Query | First relevant result | Hit@3 | RR@3 |
| --- | --- | --- | --- |
| `SL-2040` | Rank 1 | 1 | 1 |
| I connected from home but the wiki won’t open | Rank 2 | 1 | 1/2 |
| Why are production releases blocked at month end? | Rank 5, outside the cutoff | 0 | 0 |

Two of the three queries had a hit in the top three, so Hit Rate@3 is 2/3. MRR@3 is `(1 + 1/2 + 0) / 3 = 0.5`. Reading that as “the first useful result ranked second on average” would hide the miss on the third query.

For AP, record precision at each relevant rank. Under RRF, “PageRota shift change” (s12) earned 1/1 at rank 1 and 2/3 at rank 3. Adding them and dividing by the number of positives gives `(1 + 2/3) / 2 = 0.833`. Reranking pushed the second positive below the cutoff, giving `(1 + 0) / 2 = 0.5`. MAP averages individual AP values. Here AP@K divides by all known positives, including those outside K. See [NIST trec_eval’s map_cut implementation](https://github.com/usnistgov/trec_eval/blob/5a3423cf19024371c2ca8c666ac70d83b4a36b71/m_map_cut.c#L57-L78).

## Choosing a metric and investigating low scores

**Relevance** describes how useful a passage is for this particular question. An error code section may be exactly right for troubleshooting and score zero for a question about the approval period. **Rank** is a position starting at one. A **grade** is assigned in advance. The pairs of IDs and grades for each query are called relevance judgments, or qrels.

These ranking metrics range from zero to one in this exercise. We take the arithmetic mean across questions. A question with one relevant passage gets the same weight as one with two. Compare runs using the same judgments and cutoff.

| Metric and meaning | Near one | Near zero |
| --- | --- | --- |
| Hit Rate@K, fraction of queries with a hit | Most queries returned at least one relevant section. A missing second section carries no penalty. | Inspect queries with no hits for missing index entries, synonyms and permission filters. |
| Precision@K, fraction of useful slots | Most of the top K results are useful. Check completeness separately. | Separate irrelevant hits from empty slots. Inspect matching terms for the former, filters and K for the latter. |
| Recall@K, fraction of known positives recovered | Most of the relevant sections appear within K, even if they rank near the bottom. | Check whether the item missed the first 50 candidates or dropped out between 50 and five. |
| MRR@K, mean reciprocal rank | The first useful hit is near the top. This matters when a user opens one document. | If Hit Rate is also low, investigate retrieval misses. With high Hit Rate, inspect the irrelevant results above the first hit. |
| MAP@K, mean average precision across queries | Relevant sections appear early. Under this scoring rule, each missing section lowers AP. | If MRR is high, check whether later positives ranked poorly or went missing altogether. |
| nDCG@K, normalized discounted cumulative gain | The highest grades appear early. Even a perfect score can miss a required fact absent from the judgments. | Locate the highest grades and inspect what outranked them. Check that the grades reflect the user's priorities. |

Precision and recall can diverge. With exactly two relevant sections, retrieving both in the first two positions caps Precision@5 at 0.4 while Recall@5 reaches 1. A target of 0.8 precision would be impossible on that question.

For error code lookups, start with MRR and the number of misses. For evidence collection, start with Recall and MAP. For product search with graded judgments, start with nDCG. In a RAG system, use the query ID to compare recall in the candidate pool, nDCG after reranking and the facts present in the model input.

## Three decisions for your own rubric

1. **Choose the unit.** A document ID works for a screen that opens a manual. If the model reads three sections, keep IDs such as `db-access#2`. When scoring documents, count the same manual only once even if three sections match.
2. **Choose the cutoff.** K after the @ is the last rank you score. If you rerank 50 candidates, show five results and send three to the model, check the candidate pool at 50, the screen at five and the actual three passages in the prompt. In the Elasticsearch [text_similarity_reranker](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever), `rank_window_size` sets the number of top documents to rerank. This experiment sent the top ten RRF results to an external model.
3. **Write down what counts as a good answer.** The original request never mentioned duration. If first-time users need both the connection method and the default duration, list both in the rubric. Someone asking only which gateway to use can get a complete answer naming DBGate without mentioning four hours. Keep the original question intact.

Of the [36 questions in note 06](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/corpus.json), 28 had one relevant section and eight had two. Suppose every first result is relevant. Hit Rate@1 reaches 100%. Where two sections are labeled, a single result can recover only half of them. The highest possible mean Recall@1 is `(28 × 1 + 8 × 0.5) / 36 = 88.9%`.

Two relevant sections may offer alternative sources for the same fact. One would do. The connection method and the default duration, however, are both required. A list of relevant IDs alone cannot tell these situations apart.

## First and later hits across 36 retrieval questions

BM25 matches query terms. Vector search looks for similar meaning. RRF combines both rankings. A reranker scores each candidate from RRF by pairing it with the question.

Sections labeled relevant in note 06 earned 1. All others earned 0, including sections no reviewer explicitly judged irrelevant. These are averages over 36 questions with three slots per question. P@3 is short for Precision@3.

| Method | Hit Rate@3 | P@3 | Recall@3 | MRR@3 | MAP@3 | nDCG@3 |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 0.944 | 0.343 | 0.889 | 0.870 | 0.833 | 0.858 |
| Dense | 0.944 | 0.352 | 0.903 | 0.866 | 0.836 | 0.861 |
| RRF | 1.000 | 0.370 | 0.944 | 0.954 | 0.917 | 0.934 |
| RRF + reranker | 1.000 | 0.361 | 0.931 | 0.968 | 0.910 | 0.929 |

RRF found at least one relevant section for all 36 questions. It found every labeled section for 32 questions, dropping to 31 after reranking. **MRR rose while nDCG fell.** Per-query nDCG@3 improved once, stayed flat 33 times and fell twice.

These are the three questions where scores changed. Each group runs from rank one to three, left to right. Numbers mark relevant sections. Compare the first hit on each side, then follow the second.

![After reranking, the first hit for s26 moves from second to first. The second hit for s06 slips from second to third. The second hit for s12 drops out of the top three.](../../../../assets/search/context-ranks.svg)

- **s26 · My CorpPass codes keep failing.** The first hit went from second to first. RR rose from 0.5 to 1.
- **s06 · orbit.yaml timeout_seconds.** The first hit stayed at rank one. The second slipped from second to third. Recall stayed at 1 because both were present, but nDCG fell.
- **s12 · PageRota shift change.** The first hit stayed at rank one. The other fell from third to tenth. RR stayed at 1, but Recall@3 dropped from 1 to 0.5.

For s12, the first result says the shift changes at 10 a.m. on Mondays. The section that fell to tenth lists the open incidents and ongoing changes to hand over. Someone checking the time has what they need. Someone preparing for handover could read all three results and still miss the instructions.

Only s26 changed the rank of the first hit, so its improvement raised MRR@3. For nDCG@3, the losses on s06 and s12 (−0.080 and −0.307) outweighed the gain on s26 (+0.226). With just three changes across 36 queries, we have little evidence about how this reranker would perform on other tasks.

### Comparing nDCG@5 and nDCG@10

On the same 36 questions, RRF averaged **0.941** for nDCG@5 and **0.946** for nDCG@10. The number of questions with all relevant sections rose from 33 to 34. We changed only the cutoff on the stored rankings.

The entire difference came from s26. The CorpPass manual ranked second and the VPN manual eighth. Both tell the reader to check the phone’s clock settings. At @10 the second source earns credit too. People who see only the first five results see exactly the same advice.

For the production DB question, the section with the default duration ranked fifth with BM25 and fourth with each of the other three methods. All four methods found it in the top five and missed it in the top three.

### Why Precision@3 came out to both 0.343 and 0.440

BM25 returned fewer than three results on six queries. For example, `DBG-110` returned one hit and it was relevant. Scoring all three slots gives 1/3. Dividing by the actual number returned gives 1/1.

Elasticsearch 9.6.0 returned 0.439815 for the `precision` metric in `_rank_eval`. Dividing by the number of results returned for each query and then averaging all 36 queries reproduced that value. Using three slots for every query gave 0.342593. Recall, MRR and nDCG matched the API results. When reporting precision, say whether empty slots count against it.

## Why two questions needed more than the top result

Thirty of the 36 questions in note 10 have answers in the manuals. I kept them separate from the note 06 set. I checked whether every required pattern (`must`) from the [answer rubric](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/questions.json) occurred in the bodies of relevant sections selected at each cutoff. This measures evidence available if those sections are passed intact. I did not capture production prompts or generate fresh answers.

| Method | First section relevant | First section matched every pattern | Top three matched every pattern |
| --- | --- | --- | --- |
| BM25 | 25/30 | 24/30 | 30/30 |
| Dense | 28/30 | 26/30 | 30/30 |
| RRF | 29/30 | 28/30 | 30/30 |
| RRF + reranker | 30/30 | 28/30 | 30/30 |

After reranking, all 30 questions had a relevant section in first place. For two of them, we had to read the second section to find the remaining phrases.

- **q20. How long do I have to restore a shared file, and how?** The top section gives the 30-day window. The second explains how to open Previous Versions.
- **q22. If a customer-facing service goes down completely, who needs to know and how soon?** The first section defines SEV1. The second says to notify executives within 15 minutes of discovering the outage.

All four methods returned hits for every one of the six unanswerable questions. Having search results alone is a poor reason to answer. Even a complete pattern match leaves conditions, exceptions and the generated answer to check.

## Checking evidence in the model input

List the required facts for each question, one per line. Identify a sentence that supports each fact. Here is the rubric for the exercise.

| Required fact | Supporting text | RRF top three | RRF top four |
| --- | --- | --- | --- |
| Access through DBGate | Connection instructions in #1 | Present | Present |
| Four hours by default | Default duration in #2 | Missing | Present |

Sending four whole sections instead of three raises coverage from one of two facts to both. If retrieval returned four but only three made the prompt, trace the step that dropped #2. For example, the first sentence of #2 lists the fields on the application form. If a length limit cuts the text there, the section ID survives but the second sentence giving the default duration is lost.

For a live system, I suggest tracking two measures together. The 28/30 above counts questions whose required phrases appeared in the source text. Both measures below require checking how well the text actually sent to the model supports each fact.

- **Fraction of required facts covered** divides the number supported by the model input by the number required for that question. Count a repeated fact once. Accept either of two equivalent sources. When a rule and its exception are both necessary, require both.
- **Fraction of questions with all facts present** counts complete inputs among answerable questions. With three sections, the DB example covers 50% of the facts, but the one question still lacks a fact (0/1 complete). With four sections, coverage reaches 100% and the question has both facts (1/1 complete).

Low average coverage points to recurring missing facts and their source passages. High coverage with few complete questions calls for a check of missing conditions or exceptions across questions. Even when both averages are high, check the input for each wrong answer. Investigate generation and citations once you confirm that all the necessary evidence reached the model for that request.

Use the same permissions and effective date for every run. Showing #2 to someone who cannot read it is a permission violation. Count exposures separately and block release on any occurrence. For questions without an answer in the authorized corpus, track unsupported answers and appropriate abstentions. Also count abstentions on answerable questions separately.

Check **facts in the input**, **facts in the answer** and **facts supported by the cited sections** separately. An answer can correctly say four hours while citing only #1, which cannot substantiate the number. [Note 10](../10-rag-evaluation/) covers judging answers with the cited passages.

### Recounting seven archived answers per configuration

I set aside the cafeteria menu question, which had no answer in the manual. For the other seven questions in note 07, I counted the stored phrase matches and took the median context length. The archive lacks the full answers, so I could not reassess their meaning.

| Input | Answers matching the required phrase | Median characters |
| --- | --- | --- |
| Top section | 5/7 | 160 |
| Top three | 6/7 | 477 |
| Top ten | 7/7 | 1,814 |
| Whole document containing the first hit | 7/7 | 546 |

Across these seven questions, the median character count was lower for the full document than for the top ten sections. Character counts differ from token counts. Seven questions provide too little evidence to say which setup is more accurate.

The notes from that run describe a failed check. When given one section, the model wrote “부당직자” for the backup on-call engineer. The check looked for “부 당직” with a space. With ten sections, the SEV2 answer started with “not found” yet passed because it later included “5영업일” (five business days). The table counts phrase matches only.

[What to check when evidence is missing](#key-takeaway)

## Reproducing the measurements

The [run log](https://github.com/Munsik/engineering-notes/actions/runs/50284754270) and [ranked IDs and scoring code](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics) are public. I indexed the 65 sections of the 18 fictional IT manuals from note 06. Each indexed passage combined the title, section heading and body. All sections were visible, with no permission filters.

- The [workflow](https://github.com/Munsik/engineering-notes/blob/d134db557220272dd6d457c3d67316b68e21cac7/.github/workflows/measure-context.yml) used a [trial license](https://www.elastic.co/docs/reference/elasticsearch/configuration-reference/license-settings) (`xpack.license.self_generated.type=trial`). I did not test this RRF configuration on a Basic license.
- A GitHub Ubuntu runner hosted a single Elasticsearch 9.6.0 node with one primary shard, no replicas and a 768 MB heap. I compared BM25 using [Nori](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori) with 384-dimensional [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) embeddings. For exact kNN over 65 sections, [script_score](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-script-score-query) computed cosine similarity for every section.
- [RRF](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever) fused up to ten hits per branch with a rank constant of 60. A [multilingual cross-encoder](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1) reranked just the ten RRF candidates. Elasticsearch handled search and RRF. ONNX Runtime on the same runner handled embeddings and reranking.
- I rebuilt the index for each of two runs. All four methods returned the same ordered IDs across runs through rank ten for all 72 questions, 36 each from notes 06 and 10. Repeating the same questions does not double the sample size.

## Getting started in Elasticsearch

The measured runs used manuals. These [Dev Tools requests](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/12-context-metrics.console) apply the same idea to an existing `products` index with the listed IDs. You need the `read` privilege on the index. The original catalog was unavailable in the 9.6.0 lab, so the table excludes product scores. The same product may deserve a different grade for another query. The [evaluation API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-rank-eval) uses `ratings` for scoring and searches the full index.

```json
GET products/_rank_eval
{
  "requests": [{
    "id": "commute",
    "request": {
      "query": {
        "multi_match": {
          "query": "출근할 때 신을 편한 운동화",
          "fields": ["name^3", "description"]
        }
      }
    },
    "ratings": [
      {"_index": "products", "_id": "P-1544", "rating": 3},
      {"_index": "products", "_id": "P-2210", "rating": 2},
      {"_index": "products", "_id": "P-0950", "rating": 2},
      {"_index": "products", "_id": "P-0733", "rating": 1},
      {"_index": "products", "_id": "P-0871", "rating": 0},
      {"_index": "products", "_id": "P-3302", "rating": 0}
    ]
  }],
  "metric": {"dcg": {"k": 5, "normalize": true}}
}
```

The 3 in [`name^3`](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-multi-match-query) boosts matches in the product name. A `rating` of 3 records a reviewer’s judgment for this query. You set those numbers independently.

In the exercise, changing the cutoff only rescored a saved list. In this request, the metric’s `k` also replaces the search `size` and limits how many documents Elasticsearch retrieves per query. In the exercise, you choose separately how many of the first K sections to send.

Read nDCG@5 from `details.commute.metric_score`. The fields in `metric_details` vary by metric. The three metrics below use `relevant_rating_threshold: 2`, so only grades 2 and 3 count as relevant. With nDCG, a grade 1 product also earns some credit. Replace the value of `metric` with one of the following objects at a time.

| Goal | Value of metric |
| --- | --- |
| Fraction of returned products that are relevant, up to five hits | `{"precision":{"k":5,"relevant_rating_threshold":2,"ignore_unlabeled":false}}` |
| Coverage of relevant products among 20 candidates | `{"recall":{"k":20,"relevant_rating_threshold":2}}` |
| Position of the first relevant product | `{"mean_reciprocal_rank":{"k":5,"relevant_rating_threshold":2}}` |

In a [separate synthetic test](https://github.com/Munsik/engineering-notes/tree/530cff0decb4badb746a2f68e50df0e0f8773959/labs/editorial-103/missing-keys-and-ratings), we fixed the order of five hits and rated only the first four, giving them 3, 2, 1 and 0 points in that order. Both runs on Elasticsearch 9.6.0 Trial gave the same results. With `ignore_unlabeled` set to `false` as in the table, the fifth hit stays in the denominator. Precision@5 is **2/5 = 0.40**. Setting it to `true` removes the unrated hit from the denominator. Precision@5 rises to **2/4 = 0.50** with no change in rank. Whether the fifth hit actually answers the query is still unknown. A reviewer needs to read and rate it.

- Check `failures` for errors first. In the product example, `details.commute.unrated_docs` lists the `_index` and `_id` of each unrated product. In the response, `rating: null` means unjudged. A zero means a reviewer judged the product irrelevant, so it counts in the denominator under either setting.
- Rating only the old method’s hits can penalize useful products the new method finds. Pool both sets of candidates and hide their rank and origin while reviewers grade the unrated products. Compare both methods again with the same ratings and the same `ignore_unlabeled` setting.
- Run each method separately with the same questions. Mixing methods in one request blends them into a single overall mean. Evaluating 20 candidates needs deeper judgments than evaluating five.
- For RRF and reranking, save the ordered IDs from each [search request](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers). Copy the [lab’s sample.json](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics). Give each query a unique `id`. List distinct result IDs by rank in `order` and include missed relevant IDs in `grades`. For binary grades of 0 and 1, as in note 06, set the top-level `threshold` to 1. If you leave it at 2, the scorer stops with `No positive labels`. Set aside questions with no eligible answer and evaluate abstention separately. When chunk boundaries change, map both versions to source spans or required facts.

[We ran the scorer twice on the saved s23 ranking](https://github.com/Munsik/engineering-notes/tree/f9c62329b732990173fb51b71840e2089eb98558/labs/editorial-103/labels-and-events). The relevant sections ranked third and fourth with RRF, so only one made the top three. Both runs stopped with `No positive labels` at a threshold of 2 on the binary grades. Changing only the threshold to 1 gave Recall@3 of 0.5 and nDCG@3 of 0.306574 both times. The ranking stayed fixed throughout.

## Checks before release

<aside id="key-takeaway" aria-labelledby="takeaway-label" tabindex="-1">
<p id="takeaway-label">Key takeaway</p>

**Inspect the actual model input before changing the reranker, even when the manual ranks first.** A retrieved passage can still be cut from the input.

In the exercise, the instructions for connecting to the production database through DBGate ranked third and the default access duration ranked fourth. Recall@4 was 1, but sending only the top three sections would omit the four-hour default.

If the answer omits the duration, check that request’s final input for both the duration and the conditions that apply to it. If only section IDs remain, you can’t tell which sentences reached the model. Leave the cause open. If the text omits the evidence, compare the candidate list, final ranking and passages before and after truncation for that request. If the evidence is complete, check generation and citations.

</aside>

If you cannot verify the text sent at the time, leave the cause open. Replaying the request in a restricted environment with the same permissions and corpus version shows only what the replay sent.

Use this diagram to trace the missing duration when the system sends just the top three sections in order.

```mermaid
flowchart TD
  A{"Is #2 a candidate?"} -->|"No"| B["Check index and filters"]
  A -->|"Yes"| C{"In the final top three?"}
  C -->|"No"| D["Compare ranks before and after"]
  C -->|"Yes"| E{"Four hours in the input?"}
  E -->|"No"| F["Check deduplication and length limits"]
  E -->|"Yes"| G["Check answer and citations"]
```

This RRF run stops at the second question. Section #2 ranked fourth. Sending the first three sections leaves out the default duration. Test promoting #2 and [including adjacent sections from the same manual](../07-context-assembly/) in separate runs.

| Observation | First check |
| --- | --- |
| Candidate Recall@K fell | Indexing, permissions, effective dates and which branch missed the section |
| Same candidates, lower nDCG@5 | Compare a demoted relevant hit with a promoted irrelevant one and inspect the reranker input |
| Same ranking, fewer facts sent | Compare sentences before and after deduplication, neighboring section expansion and token limits |
| All facts present, wrong answer or citation | Generation model, instructions, citation links and grading rubric |
| Higher scores, longer waits | p95 latency at equal load, inference cost per question and timeout count |

Start with query ID, intent, permission scope, corpus version, candidate and final ranks, source spans sent, missing facts and answer and citation grades. Compare sensitive text in a restricted evaluation environment and keep it out of general logs.

Change one setting at a time on the same questions. Alongside the mean, report how many queries improved, stayed the same or got worse. Report error codes, paraphrases and questions requiring several facts separately so the average doesn’t hide failures in one group. Keep tuning questions separate from the final test.
