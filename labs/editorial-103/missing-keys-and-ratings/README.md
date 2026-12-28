# Missing sequence numbers and unrated hits

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B labs/editorial-103/missing-keys-and-ratings/check.py` from the repository root to verify the saved requests and responses. To capture new data, use a separate copy without the two result files and append `--capture`. Docker and the local image named by the [runner](../ids-and-source/trial.py) are required. Each run used a fresh Elasticsearch 9.6.0 Trial node with networking disabled and no published ports. The files include image IDs, runtime details, synthetic inputs and responses.

Both runs yielded a gap of zero for IDs 1 and 3 plus a document without an ID. Excluding that document before grouping gave a gap of one. This cannot establish transport loss. In a separate fixed ranking, grades 3 and 2 counted as relevant, 1 and 0 as irrelevant. Excluding the fifth, unrated hit changed precision from 2/5 to 2/4. Rankings and counts matched across runs. This test did not reproduce product or manual searches or measure throughput or production impact.
