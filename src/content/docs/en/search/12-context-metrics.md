---
title: "Using Recall, MRR and nDCG to evaluate RAG retrieval and context"
description: "The right manual ranked first, but the answer missed the four-hour access limit. Score the same results with six metrics and trace the missing fact to the model input."
translatedFrom: 5103bf41d64c27f92448174728d37720e1217f10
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
- The recorded order and answer checks come from [note 07 on Elastic Cloud Hosted 9.5.5](https://github.com/Munsik/engineering-notes/blob/main/labs/search/context-assembly/results/ech-9.5.5.json). I did not rerun retrieval or generation. The graded labels and alternative orders are teaching examples.
- [Reorder the results in your browser](../../../labs/context-metrics/?lang=en) · [Scoring code and input files](https://github.com/Munsik/engineering-notes/tree/main/labs/search/context-metrics)
:::

## Three decisions before scoring

1. **Choose the unit.** A document ID works for a screen that opens a manual. If the model reads three sections, keep IDs such as `db-access#2`. When scoring documents, count the same manual only once even if three sections match.
2. **Choose the cutoff.** K after the @ is the last rank you score. If you rerank 50 candidates, show five results and send three to the model, check the candidate pool at 50, the screen at five and the actual three passages in the prompt. The [reranker's rank_window_size](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/retrievers/text-similarity-reranker-retriever) sets the number of candidates considered for reranking.
3. **Write down what counts as a good answer.** The original request never mentioned duration. Note 07 required the four-hour default. Keep the user's words intact and write “explain how to connect and how long default approval lasts” in the rubric so reviewers agree.

Of the [36 questions in note 06](https://github.com/Munsik/engineering-notes/blob/main/labs/search/retrieval-layer/corpus.json), 28 had one relevant section and eight had two. Suppose every first result is relevant. Hit Rate@1 reaches 100%. Where two sections are labeled, a single result can recover only half of them. The highest possible mean Recall@1 is `(28 × 1 + 8 × 0.5) / 36 = 88.9%`.

Two relevant sections may offer alternative sources for the same fact. One would do. The connection method and the default duration, however, are both required. A list of relevant IDs alone cannot tell these situations apart.

## Six ways to score one question

For this exercise, give the application instructions (#2) a grade of 3, the connection method (#1) a 2, and the error codes (#3) and export instructions (#4) a 0. Reserve 1 for background material. Count grades of 2 or higher as relevant for binary metrics. Use every grade for nDCG.

The first three grades are **0, 2, 0**. Two sections in the collection qualify.

| Metric | What it measures | Calculation |
| --- | --- | --- |
| Hit@3 | Did we find anything relevant? | One at rank 2, so 1 |
| Precision@3 | How many of the three slots were useful? | 1/3 = 0.333 |
| Recall@3 | How many of the two relevant sections did we find? | 1/2 = 0.500 |
| RR@3 | How far down was the first relevant hit? | Rank 2 gives 1/2 = 0.500 |
| AP@3 | How precise was the list each time we found a relevant hit? | (1/2 + 0) / 2 = 0.250 |
| nDCG@3 | Did the most useful section come first? | 1.893 / 8.893 = 0.213 |

### Finding one fix and finding many records

For an error code lookup, the first useful hit may be enough. First hits at ranks 1, 2 and 5 earn reciprocal ranks (RR) of 1, 0.5 and 0.2. A miss within K earns zero. Another ten relevant results below the first do nothing to RR.

For three questions with first hits at rank 2, rank 1 and outside the top three, Hit Rate@3 is `2/3` and MRR@3 is `(0.5 + 1 + 0) / 3 = 0.5`. The missed question stays in the denominator. Reading an MRR of 0.5 as an average position of two would hide that miss.

An audit may require many relevant records. Average precision (AP) sums precision at each relevant rank and divides by the number of relevant records. With the two relevant records at ranks 1 and 3, AP is `(1/1 + 2/3) / 2 = 0.833`. Mean average precision (MAP) averages AP over questions. See [Introduction to Information Retrieval, chapter 8](https://nlp.stanford.edu/IR-book/pdf/irbookonlinereading.pdf#page=197).

Here AP@K divides by all known positives, including those beyond K. Some implementations cap that denominator at K. This exercise uses K slots for Precision@K, so two good results in a list of only two earn 2/5 at K=5. Before comparing tools, check a query that returns fewer than K hits.

### Working out nDCG by hand

The search engine uses `_score` to rank results. Evaluation uses the positions and the grades assigned in advance (`rating`). This exercise converts grades to 0, 1, 3 and 7 points, then discounts hits lower down.

- Each section contributes `(2^rating - 1) / log₂(rank + 1)`. Rank 1 gets full credit, rank 2 about 63% and rank 3 half.
- DCG sums the actual contributions. Only rank 2 scores here, giving `3 × 0.631 ≈ 1.893`.
- IDCG puts the K highest grades from the entire judgment set first. It includes the missing section #2, giving `7 + 3 × 0.631 ≈ 8.893`.
- Dividing DCG by IDCG gives nDCG. This ranking earned 21.3% of the ideal score. That figure tells us neither the number of relevant results nor the proportion of satisfied users.

Some evaluators use the grade itself as the gain. Record both the gain function and K. The ideal ranking is recalculated at each cutoff, so moving from @5 to @10 can also lower the score.

## Moving a hit up and recovering missing evidence

Try A through D in the [interactive exercise](../../../labs/context-metrics/?lang=en). Only the first three positions of A come from the log. We do not know the original rank of #2.

| Case | Top three sections | RR@3 | Recall@3 | AP@3 | nDCG@3 |
| --- | --- | --- | --- | --- | --- |
| A. Recorded order | #3, #1, #4 | 0.5 | 0.5 | 0.25 | 0.213 |
| B. Move access up | #1, #3, #4 | 1 | 0.5 | 0.50 | 0.337 |
| C. Include the duration | #1, #2, #3 | 1 | 1 | 1 | 0.834 |
| D. Put duration first | #2, #1, #3 | 1 | 1 | 1 | 1.000 |

B moves the first relevant hit to the top but still cannot support the duration. C supplies both facts without changing RR. The difference between C and D reflects the importance we assigned to each section. If both are equally useful and always read together, give them equal grades.

Choose C, leave K at 3 and **reduce the number of sections sent to one**. nDCG@3 stays at 0.834. The duration disappears again.

## Checking evidence in the model input

List the required facts for each question, one per line. Identify a sentence that supports each fact. Here is the rubric for the exercise.

| Required fact | Supporting text | A with three passages | C with only the first passage |
| --- | --- | --- | --- |
| Access through DBGate | Connection instructions in #1 | Present | Present |
| Four hours by default | Default duration in #2 | Missing | Missing |

The model gets one of two facts in both cases. For A, inspect the search results. For C, trace the step that dropped #2. A section ID can survive even when the sentence at the end gets cut off.

I track two application-specific measures together.

- **Fraction of required facts covered** divides the number supported by the model input by the number required for that question. Count a repeated fact once. Accept either of two equivalent sources. When a rule and its exception are both necessary, require both.
- **Fraction of questions with all facts present** counts complete inputs among answerable questions. If each of ten questions lacks one of ten facts, the first measure is 90% and this one is zero.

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

This example assumes the listed IDs exist in `products`. The same product may deserve a different grade for another query. The [evaluation API](https://www.elastic.co/docs/api/elasticsearch/operation/operation-rank-eval) uses `ratings` for scoring and searches the full index.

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
| Candidate Recall@50 fell | Indexing, permissions, effective dates and which branch missed the section |
| Same candidates, lower nDCG@5 | Compare a demoted relevant hit with a promoted irrelevant one and inspect the reranker input |
| Same ranking, fewer facts sent | Compare sentences before and after deduplication, neighboring section expansion and token limits |
| All facts present, wrong answer or citation | Generation model, instructions, citation links and grading rubric |
| Higher scores, longer waits | p95 latency at equal load, inference cost per question and timeout count |

Start with query ID, intent, permission scope, corpus version, candidate and final ranks, source spans sent, missing facts and answer and citation grades. Compare sensitive text in a restricted evaluation environment and keep it out of general logs.

Change one setting at a time on the same questions. Beside the mean, count improved, unchanged and regressed questions. Split error codes, paraphrases and questions needing multiple facts so the average cannot hide those failures. Keep tuning questions separate from the final test.

For the DB case, locate #2 first. If the reranker never saw it, inspect retrieval. If it was a candidate but missed the top three, inspect ranking. If it made the top three but the four-hour sentence vanished, go back to [context assembly](../07-context-assembly/).
