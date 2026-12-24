# Bucket coverage and returned text

Use the reader and transfer model settings in the parent directories. From an empty working directory, set R to the absolute path of this retest97 directory and run these commands in order.

```sh
python3 -B "$R/retest.py" revision
python3 -B "$R/supplement.py"
```

The first script tests the two revised takeaways. The second refreshes the additional search prompts. Both passes are retained in revision. The reader aggregates include the first pass for each corresponding test. The unconstrained plain answers are a separate comparison. See the [review](../../../../planning/reviews/evidence-103/batch97-review.md) for disagreements. No human readers took part.
