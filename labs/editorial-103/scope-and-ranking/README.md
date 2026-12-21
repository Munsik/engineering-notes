# Host counts and vector ranks

[한국어](README.ko.md) · [Plan](plan.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 22, 2026 we ran two synthetic comparisons twice, each round on a fresh self-managed Elasticsearch 9.6.0 Basic node. The [runner](../field-visibility/trial.py) isolates Docker networking, uses one CPU, a 3400m memory limit and a 768m heap, then removes its own container. The raw files record the image, platform, Python version and requests. [check.py](check.py) generates the inputs and checks the responses.

| Fixed input | Change and observed result in both runs |
| --- | --- |
| Four records across two 15-minute buckets starting at the Unix epoch | Replace a,b in the second bucket with c,d and restore a,b. The largest bucket still has two hosts. Counting distinct keys across both buckets gives 2, 4, 2. This checks inputs to sizing. We did not train an ML job. |
| Two documents with orthogonal unit vectors, a is relevant | Swap coordinates in another index and move the read alias. The first hit changes from a to b. Match the query to the new coordinates and a returns. Rolling back both also returns a. We did not call an embedding service or measure concurrent traffic. |

Status codes, host sets and ranked IDs agreed across runs. Timing and generated identifiers are outside the comparison. Run these offline checks from the repository root. The second command recounts archived data only. For local Hit@3 it checks for any relevant section in the first three vector hits for each of the first 36 questions. The Hosted summary lacks per-question rankings.

```sh
python3 -B labs/editorial-103/scope-and-ranking/check.py
python3 -B labs/editorial-103/scope-and-ranking/historical.py
```

For a new capture use a disposable copy containing no run JSON in this directory. Preload the image and put the Elasticsearch 9.6.0 analysis-nori ZIP named in the runner in the current working directory. The shared runner checks its SHA-512. Neither test uses the analyzer. Append `--capture` to the first command. The script refuses to overwrite either run.
