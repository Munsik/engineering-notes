# Can the reader decide from the takeaway?

[한국어](README.ko.md)

This is a diagnostic test of a short passage. The model sees one language, one takeaway and one question. It receives no target answer, other language, previous output or chat history. The questions follow the [reader decisions](../../../planning/reviews/reader-decisions-103.md). They were chosen by editors and are not a blind test set.

## Evidence

- [Before](before.jsonl) has 206 completions for [the starting revision](https://github.com/Munsik/engineering-notes/tree/96f74870e018d9a5658c70aa3fb4a738cc7e42ce/src/content/docs). [After](after.jsonl) has the 206 current responses. Run `python3 -B verify.py` and see `New prompts` for the number of changed inputs and affected pairs relative to the starting revision. This count measures neither readers nor correct decisions. We retested both languages of Operations 03. [Intermediate responses](node-exit-first.jsonl) for cec307b contain one Korean and English pair each for open, single-letter and explanation prompts, in that order.
- [Challenge](challenge.jsonl) contains 30 additional responses from different weights in the same model family. The 15 notes were selected after reviewing the first pass. The answers do not estimate accuracy across the site. See [the review](../../../planning/reviews/evidence-103/README.md).
- Run `python3 -B verify.py` with full Git history to reconstruct all 442 stored prompt hashes and check the corresponding model digests. A response ending normally can still give the wrong action or ignore a length instruction.
- To reproduce locally, install Ollama and use the matching model digests in the response files. Run `python3 -B probe.py /tmp/read-new.jsonl` with gemma4:latest and `python3 -B probe.py /tmp/read-challenge.jsonl --challenge` with gemma4:31b. Use new output paths. The script resumes by prompt hash. It uses the local API with temperature 0, seed 37, context 2048 and up to 110 generated tokens. A tag can change. Even with identical weights the runtime can change a response.

## First-time readers

Run `python3 -B pack.py /tmp/first-read.html`. Open it locally. No network, tracking, answer key or automated grading is used. Assign a set and language before the participant sees the text. Sets 1–34 each contain three passages, set 35 contains one. Use a different reader for the other language of the same passage to avoid recall. The export contains the passage identifier, stimulus hash, elapsed times and three free-text responses. Refreshing clears unsaved work. Do not publish raw participant files.

Separately code the action, first record and condition that reverses the decision against the linked editorial sheet and article. Keep a wrong action distinct from missing evidence, a correct hold due to missing input and an ambiguous question. Flag any unsafe authorization even if the reader named the right log. Revise and use a fresh reader for the changed passage. This tests recall of the takeaway. It cannot establish whether someone can navigate or understand an entire article.

[Application questions, additional cases and raw responses](transfer/README.md)
