# Can the reader apply the decision to a different case?

[한국어](README.ko.md) · [Original open questions](../README.md)

These tests look for confusing wording in a single takeaway. No people took part. Neither the model’s choice nor the presence of a particular word approves an article.

The original reconstruction reads the [first committed response set](https://github.com/Munsik/engineering-notes/tree/4c48bfe47498a5c2ad25afca83e56d52322d1689/labs/editorial-103/reader/transfer). Four inputs changed in Operations 09 and 10. The new responses agreed with one of four labels in the single-letter test and all four with explanations. The aggregate counts stayed the same.

Run `python3 -B evaluate.py` for the current per-language totals and disagreements. The three summaries cover 103 constrained answers, 103 answers with explanations and 21 follow-up cases, in that order. The table below records December 20 results. Later edits can change agreement.

## Results on December 20, 2026

| Prompt and evidence | Korean | English |
| --- | ---: | ---: |
| One letter, constrained output, initial revision | 52/103 | 54/103 |
| Explanation first, initial revision | 101/103 | 98/103 |
| Explanation first, the same questions after revision | 103/103 | 103/103 |
| New questions on the seven revised notes, first use | 20/21 | 21/21 |
| Same new questions after clarifying search responses | 21/21 | 21/21 |

The numerator counts exact agreement with the editorial answer. [One scenario per note](scenarios.tsv) used 50 yes and 53 no answers per language. The smaller model chose N on 98 of the first 103 English prompts. We kept [its responses](responses.jsonl). A second, larger model in the same family gave [a reason before choosing](explain.jsonl). Both the model and prompt changed. The difference cannot be attributed to either change alone.

The seven discrepancies concerned salary visibility, audit grants, shard distribution, rule and calendar effects, a disk write block, an exception missing from an answer, and a quarter-end screenshot. In two Korean cases the reason recognized insufficient evidence but the final letter was U instead of N. We kept that distinction in the score.

The [second set](holdout.tsv) has one yes, one no and one insufficient-information case per revised note and language. It was written after inspecting the earlier failures. On first use, the Korean response missed the extra evidence supplied by an ID in the matching search response. We clarified what a returned hit establishes and why it cannot prove that a person read the contents. [That retest](https://github.com/Munsik/engineering-notes/blob/4c48bfe47498a5c2ad25afca83e56d52322d1689/labs/editorial-103/reader/transfer/holdout.jsonl) reused 36 unchanged inputs and included six retests. [Current responses](holdout.jsonl) include subsequent revisions. The first use is the only new-question result. The revised scores describe regression checks. They do not estimate comprehension by readers or accuracy on unseen notes.

## Reproduction

The model sees the passage, the question and the answer format. It gets no key, other language or prior answer. The script sends stateless requests to local Ollama with temperature 0, seed 93 and a 2,048-token context. The short answer uses `gemma4:latest` and the explanation uses `gemma4:31b`, with model digests stored alongside responses. Tags can move. A new runtime may give different results.

With the full repository history, run `python3 -B evaluate.py` and `python3 -B previous.py` here. To reconstruct the first observations, the latter substitutes [earlier short answers](responses-earlier.jsonl) and [explanations](explain-earlier.jsonl) for 14 changed passages at `7add809`, and [six earlier answers](holdout-earlier.jsonl) at `96b24c0`. It checks the prompt digests. For a fresh run, use `python3 -B evaluate.py explain /tmp/new-explanations.jsonl` with a new path. Substitute `short` or `holdout` and a different path for the other tests. Resume only against the same inputs and model digest.
