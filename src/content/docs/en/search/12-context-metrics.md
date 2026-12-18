---
title: "Using Recall, MRR and nDCG to evaluate RAG retrieval and context"
description: "The right manual ranked first, but the answer missed the four-hour access limit. Score the same results with six metrics and trace the missing fact to the model input."
translatedFrom: 34987ac4a9ee78793ef6a90be41569f546ff6e70
sidebar:
  label: 12. Retrieval and context metrics
  order: 12
---

“I need to look up some data in the production database.”

In the [experiment in note 07](../07-context-assembly/), all three top results for this question came from the production database access manual. The answer even cited the manual. It left out the default approval period of four hours.

The sections sent to the model explain the omission.

| Rank | Manual section | What it says |
| --- | --- | --- |
| 1 | #3 Access denied | DBG-110 means the approval expired |
| 2 | #1 How to connect | Connect through DBGate |
| 3 | #4 Exporting results | File downloads require a separate request |
| Outside the top three | #2 Requesting access | Four hours by default, eight at most |

At the document level, the first result is right. [Note 06](../06-retrieval-layer/) marked two sections as relevant, #1 and #2. We found one. If the question were just about the default duration, none of the three hits would answer it.

[Note 10](../10-rag-evaluation/) evaluated answers after generation. When an answer leaves out a fact, I first check **whether that fact appeared in the final request sent to the model**. Here the context layer covers retrieval from sources the user can read, ranking, passage selection and assembly of the model input.

:::note[Scope and exercise]
- I checked the Elasticsearch 9.x [ranking evaluation guide](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/search-rank-eval) on December 18, 2026. The calculations use ranked IDs and grades from either self-managed Elasticsearch or Elastic Cloud Hosted.
- The recorded order and answer checks come from [note 07 on Elastic Cloud Hosted 9.5.5](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json). I ran fresh retrieval and reranking twice on 9.6.0 and separately recounted the earlier answer checks from note 07.
- [Reorder the results in your browser](../../../labs/context-metrics/?lang=en) · [Scoring code and input files](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics)
:::

## Three decisions before scoring

1. **Choose the unit.** A document ID works for a screen that opens a manual. If the model reads three sections, keep IDs such as `db-access#2`. When scoring documents, count the same manual only once even if three sections match.
2. **Choose the cutoff.** K after the @ is the last rank you score. If you rerank 50 candidates, show five results and send three to the model, check the candidate pool at 50, the screen at five and the actual three passages in the prompt. The [reranker's rank_window_size](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever) sets the number of candidates considered for reranking.
3. **Write down what counts as a good answer.** The original request never mentioned duration. Note 07 required the four-hour default. Keep the user's words intact and write “explain how to connect and how long default approval lasts” in the rubric so reviewers agree.

Of the [36 questions in note 06](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/corpus.json), 28 had one relevant section and eight had two. Suppose every first result is relevant. Hit Rate@1 reaches 100%. Where two sections are labeled, a single result can recover only half of them. The highest possible mean Recall@1 is `(28 × 1 + 8 × 0.5) / 36 = 88.9%`.

Two relevant sections may offer alternative sources for the same fact. One would do. The connection method and the default duration, however, are both required. A list of relevant IDs alone cannot tell these situations apart.

## Reading the scores

**Relevance** describes how useful a passage is for this particular question. An error code section may be exactly right for troubleshooting and score zero for a question about the approval period. **Rank** is a position starting at one. A **grade** is assigned in advance. The list of IDs and grades for each query is often called relevance judgments or qrels.

These ranking metrics range from zero to one in this exercise. We take the arithmetic mean across questions. A question with one relevant passage gets the same weight as one with ten. Compare runs using the same judgments and cutoff.

| Metric and meaning | Near one | Near zero |
| --- | --- | --- |
| Hit Rate@K, fraction of queries with a hit | Most queries found at least one useful passage. A missing second fact costs nothing. | Inspect queries with no hits for missing index entries, synonyms and permission filters. |
| Precision@K, fraction of useful slots | Most top slots contain useful results. Check completeness separately. | Separate irrelevant hits from empty slots. Inspect matching terms for the former, filters and K for the latter. |
| Recall@K, fraction of known positives recovered | Most labeled positives made the cut, even if they all came last. | Check whether the item missed the first 50 candidates or dropped out between 50 and five. |
| MRR@K, mean reciprocal rank | The first useful hit is near the top. This matters when a user opens one document. | If Hit Rate is also low, investigate retrieval misses. With high Hit Rate, inspect the irrelevant results above the first hit. |
| MAP@K, mean average precision across queries | Multiple useful hits cluster near the top. Missing later hits costs points under this convention. | If MRR is high, check whether later positives ranked poorly or went missing altogether. |
| nDCG@K, normalized discounted cumulative gain | The highest grades appear early. Even a perfect score can miss a required fact absent from the judgments. | Locate the highest grades and inspect what outranked them. Check that the grades reflect the user's priorities. |

Precision and recall can diverge. With exactly two relevant sections, retrieving both in the first two positions caps Precision@5 at 0.4 while Recall@5 reaches 1. A target of 0.8 precision would be impossible on that question.

For an error code lookup, start with MRR and the number of misses. For evidence collection, start with Recall and MAP. For graded product search, start with nDCG. For RAG, join candidate Recall, post-rerank nDCG and coverage of the actual input by question ID.

## Repeating the search on Elasticsearch 9.6.0

The [run log](https://github.com/Munsik/engineering-notes/actions/runs/50284754270) and [ranked IDs and scoring code](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics) are public. I indexed the 65 sections of the 18 fictional IT manuals from note 06. Each indexed passage combined the title, section heading and body. All sections were visible, with no permission filters.

- A GitHub Ubuntu runner hosted a single Elasticsearch 9.6.0 node with one primary shard, no replicas and a 768 MB heap. I compared BM25 using [Nori](https://www.elastic.co/docs/reference/elasticsearch/plugins/analysis-nori) with 384-dimensional [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) embeddings. With only 65 sections, [script_score](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-script-score-query) could score cosine similarity exhaustively.
- [RRF](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/rrf-retriever) fused up to ten hits per branch with a rank constant of 60. A [multilingual cross-encoder](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1) reranked just the ten RRF candidates. Elasticsearch handled search and RRF. ONNX Runtime on the same runner handled embeddings and reranking.
- I rebuilt the index for each of two runs. All four methods returned the same ordered IDs across runs through rank ten for all 72 questions, 36 each from notes 06 and 10. Repeating the same questions does not double the sample size.

### The 36 retrieval questions

Sections labeled relevant in note 06 earned 1. All others earned 0, including sections no reviewer explicitly judged irrelevant. These are averages over 36 questions with three slots per question.

| Method | Hit Rate@3 | P@3 | Recall@3 | MRR@3 | MAP@3 | nDCG@3 |
| --- | --- | --- | --- | --- | --- | --- |
| BM25 | 0.944 | 0.343 | 0.889 | 0.870 | 0.833 | 0.858 |
| Dense | 0.944 | 0.352 | 0.903 | 0.866 | 0.836 | 0.861 |
| RRF | 1.000 | 0.370 | 0.944 | 0.954 | 0.917 | 0.934 |
| RRF + reranker | 1.000 | 0.361 | 0.931 | 0.968 | 0.910 | 0.929 |

RRF found at least one relevant section for all 36 questions. It found every labeled section for 32 questions, dropping to 31 after reranking. **MRR rose while nDCG fell.** Per-query nDCG@3 improved once, stayed flat 33 times and fell twice.

| Question | Relevant ranks under RRF | After reranking | What changed |
| --- | --- | --- | --- |
| s26 · My CorpPass codes keep failing | 2 | 1 | The first hit moved up, raising RR from 0.5 to 1. |
| s06 · orbit.yaml timeout_seconds | 1, 2 | 1, 3 | The first hit stayed put. The second fell, lowering nDCG. |
| s12 · PageRota shift change | 1, 3 | Only rank 1 remained | Recall@3 dropped from 1 to 0.5 despite the same first hit. |

These three queries account for the difference. They give little basis for ranking rerankers in general. A screen opening a single result benefits from s26. An answer that needs both passages makes s12 the regression to investigate.

### Why Precision@3 came out to both 0.343 and 0.440

BM25 returned fewer than three results on six queries. For example, `DBG-110` returned one hit and it was relevant. Scoring all three slots gives 1/3. Dividing by the actual number returned gives 1/1.

The Elasticsearch 9.6.0 `_rank_eval` call produced 0.439815 for precision. Recomputing per question with the returned count reproduced it. Using three fixed slots as in the table gave 0.342593. Recall, MRR and nDCG agreed across both calculations. Label whether you measure useful slots on a screen or the relevance of the results actually shown.

## Scoring the production DB question by hand

This RRF run returned #3, #4, #1 and #2 in that order. The configuration differs from note 07. The default duration in #2 came **fourth** here. It ranked fifth with BM25 and fourth with dense search and after reranking.

At K=3 the grades are 0, 0, 1. Two sections are relevant overall.

| Metric | Calculation | Score |
| --- | --- | --- |
| Hit@3 | At least one relevant section in the first three | 1 |
| Precision@3 | One relevant hit / three slots | 0.333 |
| Recall@3 | One found / two relevant | 0.500 |
| RR@3 | First relevant hit at rank 3, so 1/3 | 0.333 |
| AP@3 | Precision of 1/3 at rank 3 plus zero for the missing hit, divided by two | 0.167 |
| nDCG@3 | Actual gain 0.500 / ideal gain 1.631 | 0.307 |

### From RR to MRR and AP to MAP

With BM25 the first relevant hit for `SL-2040` came first. For “I connected from home but the wiki won't open” it came second. “Why are production releases blocked at month end?” missed the top three. Across these three queries Hit Rate@3 is 2/3 and MRR@3 is `(1 + 1/2 + 0) / 3 = 0.5`. Reading this as an average rank of two loses the miss.

For AP, record precision at each relevant rank. Under RRF, s12 earned 1/1 at rank 1 and 2/3 at rank 3. Adding them and dividing by the number of positives gives `(1 + 2/3) / 2 = 0.833`. Reranking pushed the second positive below the cutoff, giving `(1 + 0) / 2 = 0.5`. MAP averages individual AP values. Here AP@K divides by all known positives, including those outside K. See [Introduction to Information Retrieval, chapter 8](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=197).

### The three parts of nDCG

The engine uses `_score` to rank. Evaluation uses only position and the assigned grade.

- **Gain** gives each section a value. With `2^grade - 1`, grades 0, 1, 2 and 3 earn 0, 1, 3 and 7 points.
- **Discounted cumulative gain** divides each value by `log₂(rank + 1)` before adding them. First gets full credit, second about 63%, third half. Only rank 3 earns points, so DCG@3 is 0.5.
- **Normalized** means comparing this sum to the best possible score under the same judgments. Putting both relevant sections first, including the missing #2, gives an ideal DCG of 1.631. That yields `0.5 / 1.631 ≈ 0.307`. It tells us neither the number of relevant results nor the proportion of satisfied users.

In the [exercise](../../../labs/context-metrics/?lang=en), select “Measured · RRF” and set both K and sections sent to four. Recall reaches 1 while nDCG is 0.571 because the positives rank third and fourth. **Keep K at four and reduce sections sent to three.** nDCG stays the same, but the four-hour fact disappears. Practice mode lets you grade the duration 3 and access 2 or reorder the cards. The published means exclude practice settings.

## Checking inputs for the questions from note 10

Thirty of the 36 questions in note 10 have answers in the manuals. I kept them separate from the note 06 set. I checked whether every required pattern (`must`) from the [answer rubric](https://github.com/Munsik/engineering-notes/blob/main/labs/search/rag-eval/questions.json) occurred in the bodies of relevant sections selected at each cutoff. This measures evidence available if those sections are passed intact. I did not capture production prompts or generate fresh answers.

| Method | First section relevant | First section matched every pattern | Top three matched every pattern |
| --- | --- | --- | --- |
| BM25 | 25/30 | 24/30 | 30/30 |
| Dense | 28/30 | 26/30 | 30/30 |
| RRF | 29/30 | 28/30 | 30/30 |
| RRF + reranker | 30/30 | 28/30 | 30/30 |

The reranker put a relevant section first on all 30 questions. Two still lacked required phrases.

- **q20. How long do I have to restore a shared file, and how?** The top section gives the 30-day window. The second explains how to open Previous Versions.
- **q22. When a customer service goes down, how soon must I report it and to whom?** The top section defines SEV1. The second gives the 15-minute deadline and specifies the executives to notify.

All four methods returned hits for every one of the six unanswerable questions. Having search results alone is a poor reason to answer. Even a complete pattern match leaves conditions, exceptions and the generated answer to check.

## Checking evidence in the model input

List the required facts for each question, one per line. Identify a sentence that supports each fact. Here is the rubric for the exercise.

| Required fact | Supporting text | RRF top three | RRF top four |
| --- | --- | --- | --- |
| Access through DBGate | Connection instructions in #1 | Present | Present |
| Four hours by default | Default duration in #2 | Missing | Present |

Taking whole sections raises coverage from one of two facts to both. If retrieval returned four but only three made the prompt, trace the step that dropped #2. A section ID can survive even when the sentence at the end gets cut off.

I track two application-specific measures together.

- **Fraction of required facts covered** divides the number supported by the model input by the number required for that question. Count a repeated fact once. Accept either of two equivalent sources. When a rule and its exception are both necessary, require both.
- **Fraction of questions with all facts present** counts complete inputs among answerable questions. For the DB question alone, sending three sections covers 50% of the facts and completes 0/1 questions. With four sections these become 100% and 1/1.

Low average coverage points to recurring missing facts and their source passages. High coverage with few complete questions calls for a check of missing conditions or exceptions across questions. If both scores are high and answers are still wrong, inspect generation and citations first.

Fix the user's permissions and the effective date first. Showing #2 to someone who cannot read it is a permission violation. Count exposures separately and block release on any occurrence. For questions without an answer in the authorized corpus, track unsupported answers and appropriate abstentions. Also count abstentions on answerable questions separately.

Check **facts in the input**, **facts in the answer** and **facts supported by the cited sections** separately. An answer can correctly say four hours while citing only #1, which cannot substantiate the number. [Note 10](../10-rag-evaluation/) covers judging answers with the cited passages.

### Recounting seven archived answers per configuration

I set aside the cafeteria menu question, which had no answer in the manual. For the other seven questions in note 07, I counted the stored phrase-match flags and took the median context length.

| Input | Answers matching the required phrase | Median characters |
| --- | --- | --- |
| Top section | 5/7 | 160 |
| Top three | 6/7 | 477 |
| Top ten | 7/7 | 1,814 |
| Whole document containing the first hit | 7/7 | 546 |

These manuals were short enough that the whole document took fewer characters than ten passages. Character counts differ from token counts. Seven questions give little basis for ranking the configurations by accuracy.

One top-section answer used “부당직자” for the backup on-call engineer and missed the expected string “부 당직” because of spacing. It was correct. In the top-ten run, the SEV2 answer opened with “not found” and then gave the right deadline, passing the check. These answer string checks measure something different from tracing the two facts to the original DB passages.

## Getting started in Elasticsearch

The measured runs used manuals. These [Dev Tools requests](https://github.com/Munsik/engineering-notes/blob/main/labs/search/console/12-context-metrics.console) apply the same idea to an existing `products` index with the listed IDs. The original catalog was unavailable in the 9.6.0 lab, so the table excludes product scores. The same product may deserve a different grade for another query. The [evaluation API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-rank-eval) uses `ratings` for scoring and searches the full index.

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

Read nDCG@5 from `details.commute.metric_score`. The actual and ideal scores appear in `metric_details.dcg`. Replace the value of `metric` with one of the following objects at a time.

| Goal | Value of metric |
| --- | --- |
| Fraction of relevant products in the top five | `{"precision":{"k":5,"relevant_rating_threshold":2,"ignore_unlabeled":false}}` |
| Coverage of relevant products among 20 candidates | `{"recall":{"k":20,"relevant_rating_threshold":2}}` |
| Position of the first relevant product | `{"mean_reciprocal_rank":{"k":5,"relevant_rating_threshold":2}}` |

- Check that `failures` is empty, then inspect `unrated_docs`. A `rating` of `null` means unjudged. Zero means a reviewer judged it irrelevant. Labeling only the old method's hits can penalize useful new results. Pool candidates across methods and hide their rank and origin for review.
- Run each method separately with the same questions. Mixing methods in one request blends them into a single overall mean. Evaluating 20 candidates needs deeper judgments than evaluating five.
- For RRF and reranking, save the ordered IDs from each [search request](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers). Replace `order` and `grades` in the [lab's sample.json](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics). When chunk boundaries change, map both versions to source spans or required facts.

## Checks before release

| Observation | First check |
| --- | --- |
| Candidate Recall@K fell | Indexing, permissions, effective dates and which branch missed the section |
| Same candidates, lower nDCG@5 | Compare a demoted relevant hit with a promoted irrelevant one and inspect the reranker input |
| Same ranking, fewer facts sent | Compare sentences before and after deduplication, neighboring section expansion and token limits |
| All facts present, wrong answer or citation | Generation model, instructions, citation links and grading rubric |
| Higher scores, longer waits | p95 latency at equal load, inference cost per question and timeout count |

Start with query ID, intent, permission scope, corpus version, candidate and final ranks, source spans sent, missing facts and answer and citation grades. Compare sensitive text in a restricted evaluation environment and keep it out of general logs.

Change one setting at a time on the same questions. Beside the mean, count improved, unchanged and regressed questions. Split error codes, paraphrases and questions needing multiple facts so the average cannot hide those failures. Keep tuning questions separate from the final test.

For the DB case, locate #2 first. If the reranker never saw it, inspect retrieval. If it was a candidate but missed the top three, inspect ranking. If it made the top three but the four-hour sentence vanished, go back to [context assembly](../07-context-assembly/).
