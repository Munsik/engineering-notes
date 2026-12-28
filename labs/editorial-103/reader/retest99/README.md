# Change 11 and search 09

From an empty working directory, set R to the absolute path of this directory in the checkout. Use the same local Ollama model digest as the recorded answers. The scripts read the articles, questions and existing response collections in the checkout.

```sh
python3 -B "$R/retest.py" revision
python3 -B "$R/reversal.py"
mkdir extended
(cd extended && python3 -B "$R/extended.py")
```

The first pass of after, responses and explain updates the corresponding collections. Plain keeps the transfer question without constrained decoding. Each pair of files contains identical responses. The supplementary change 11 question followed the first tests. Both initial answers hit the output limit. The longer runs change only that limit. See [review](../../../../planning/reviews/evidence-103/batch99-review.md) for interpretation. Repeated model outputs provide no human reader sample.
