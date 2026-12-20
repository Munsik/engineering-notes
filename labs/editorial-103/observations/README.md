# What a saved total cannot tell you

[한국어](README.ko.md) · [First run](run1.jsonl) · [Second run](run2.jsonl) · [Generator and requests](run.py) · [Checks](check.py)

On December 20, 2026 (KST), we started two clean [Elasticsearch 9.6.0](https://www.docker.elastic.co/r/elasticsearch/elasticsearch:9.6.0) Basic nodes in succession on Rancher Desktop. Each node had two CPUs, 2,160 MiB RAM and a 768 MiB heap. Each processed 83 requests after startup. The script uses no external network or host port and removes only its own container. To repeat, supply an unused output directory, the local container image and the [Nori plugin](https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip). The script checks the ZIP against the [published SHA-512](https://artifacts.elastic.co/downloads/elasticsearch-plugins/analysis-nori/analysis-nori-9.6.0.zip.sha512).

```sh
python3 -B check.py
# Optional fresh runs on two disposable nodes
python3 -B run.py /tmp/observations-new /path/to/analysis-nori-9.6.0.zip
python3 -B check.py /tmp/observations-new
```

## A gain at rank one can hide two losses

Use the [same 65 sections and 36 labeled questions](../../search/retrieval-layer/corpus.json) as Search 06. Increase only the heading weight from 1 to 2 in [multi_match](https://www.elastic.co/docs/reference/query-languages/query-dsl/query-dsl-multi-match-query). Alternate the order by question and reverse it on the second node. The passage includes the title and heading in both variants. Both use Nori on one primary with no replicas. We used neither inference nor reranking.

| Heading weight | First correct section at rank 1 | MRR@10 | Server median in ms, runs 1 / 2 | Client median in ms, runs 1 / 2 |
| --- | --- | --- | --- | --- |
| 1 | 30/36 | 0.8912 | 3 / 3 | 53.405 / 51.704 |
| 2 | 31/36 | 0.9014 | 3 / 3 | 54.547 / 51.458 |

Mean reciprocal rank averages 1 divided by the first relevant rank, or zero if absent from the first ten. Higher is better. Ranks matched across runs. Question 19 moved from 2 to 1, but 20 fell from 4 to 5 and 23 from 3 to 4. Review those queries before applying a boost. Each median averages the 18th and 19th sorted times. [Server time](https://www.elastic.co/docs/api/doc/elasticsearch/operation/operation-search) is `took`. Client time includes Docker exec and curl. Its direction flipped between runs. This setup cannot estimate production latency or recover the missing times in the [older EIS summary](../../search/retrieval-layer/results/ech-9.5.5.json).

## Count the unit you mean to measure

- **Notifications.** Use the [archived minute bins](../../detection/silencing/results/ech-9.6.0.json) to construct two possible event streams. Move the seven extra rows by one minute. Elasticsearch counted 97 documents in 90 distinct service-minute bins for each stream, yet minute 54 had eight documents in one and four in the other. Both runs agreed. The [aggregate](../notifications.py) cannot identify the true stream. No message was sent or received.
- **Conversation duration.** Generate 100 conversations with durations from 100 to 10,000 ms. Repeat the longest duration on 20 rows instead of one. Take the value at sorted position ceil(0.95 × count), starting at one. Counting a duration once per conversation yielded 9,500 ms in both runs. Counting all 119 rows yielded 10,000 ms both times. Here a higher p95 means a longer upper tail. Check unique conversation IDs and repeated spans before changing a threshold. Elasticsearch returned the buckets. Python calculated the exact nearest rank. This example cannot recover the durations in the [Hosted dashboard summary](../../search/agent-traces/results/ech-9.6.0.json) or identify the dashboard algorithm.
