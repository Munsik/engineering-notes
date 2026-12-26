# Which events and conversations did the query count?

[한국어](README.ko.md) · [Plan recorded before capture](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

Run from this directory with Python 3.10 or later. The first command checks both archives offline. The second needs Docker and the local Elasticsearch 9.6.0 image specified in [trial.py](trial.py). It captures two new runs separately from the archives. Each uses a fresh, network-isolated single-node trial, one CPU, a 768 MiB heap and a 2,100 MiB memory limit. Each record includes the image ID, requests and responses. Generated IDs and durations may vary.

```sh
python3 -B trial.py
python3 -B trial.py --capture > fresh.jsonl
```

- Events. We indexed 60 synthetic documents at once. Two integer fields represent event time and assumed visibility 50 seconds later. We ran [range queries](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-range-query) at logical times 0, 60, 120 and 180 seconds. A visible event must be at least 50 seconds old and younger than the window. The 55-second window returned IDs 6 through 10. At 111 seconds, 61 matches covered all 60 IDs. ID 10 matched twice. Neither a repeated notification nor a real scheduling delay was measured.
- Turns. Three rows have independent conversation labels for each scenario. The [terms aggregation](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-terms-aggregation) can fit all three values here. A follow-up produced two groups, separate conversations produced three, and one missing ID left two groups plus one [unclassified row](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-missing-aggregation). Without the missing ID we cannot establish the total number of conversations. We did not exercise Agent Builder or infer HTTP status.
- Both runs matched the expected sets and counts with zero difference. The verifier rejects failed shards, timeouts, unexpected IDs and incorrect counts. The runs support these query examples only.
