# Fleet rollout and ML memory decisions

In a fresh directory run `python3 -B /path/to/retest96/retest.py revision` with the same local model and the reader scripts from this tree. The two selected slugs use the revised Korean and English takeaways. The script keeps the other 202 answers as temporary inputs, then writes only the four new records per file. It does not grade articles.

The two passes matched within each mode. The expected transfer answer was N for both scenarios. In Korean and English order, Fleet returned Y/U under constrained decoding, N/N with explanations and N/U without constrained decoding. ML returned N/N, N/N and N/U. The open-ended English ML answer omitted peak usage. See [review and limitations](../../../../planning/reviews/evidence-103/batch96-review.md). These are model responses. No human reader participated.
