# Which rows does ES|QL count?

[한국어](README.ko.md) · [Query languages](../../../src/content/docs/en/search/01-query-languages.md) · [ES|QL](../../../src/content/docs/en/search/03-esql.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 20, 2026 KST, each run used a fresh Elasticsearch 9.6.0 single-node container on Rancher Desktop arm64, with one CPU, 2,100 MiB of memory and a 768 MiB heap. One primary, no replicas. A bulk request indexed 10,003 generated integers, from 0 to 10,002. Both runs checked the item error flag and document count before querying.

| Operation on the same index | Run 1 | Run 2 |
|---|---:|---:|
| Sort by n, omit LIMIT, count returned rows | 1,000 | 1,000 |
| Ask for 10,003 rows | 10,000 | 10,000 |
| STATS total = COUNT(*) then LIMIT 5, read total | 10,003 | 10,003 |
| LIMIT 5 then STATS total = COUNT(*), read total | 5 | 5 |
| Raise the maximum to 10,003 and request 10,003 rows | 10,003 | 10,003 |
| Keep that maximum and omit LIMIT | 1,000 | 1,000 |
| Set the implicit limit to 17 and omit LIMIT | 17 | 17 |
| Keep both settings and request 20 rows | 20 | 20 |

The two counts are each a single output row. The order of commands changes the number of documents entering the aggregation. Increasing the maximum alone left the implicit limit unchanged. Both runs agreed on every count. The test covers FROM queries through the Elasticsearch API. It does not measure time-series queries, Discover display or export limits, or throughput.

Run `python3 -B trial.py` for an offline check with Python 3.10 or later. With Docker and the 9.6.0 image already present, `python3 -B trial.py --capture` prints one JSON object per run. It changes settings only inside disposable containers with no external network, host mounts or published ports. It removes each container on exit. Use a separate output file to preserve the records.

The generator expands `generated-ndjson` into the exact bulk request. Each list of ordered results is checked in full before being stored as `values_range`. Reconstruct the original one-column array as `[[n] for n in range(*values_range)]`. The capture fails if a number is missing, repeated or out of order. The aggregate rows are stored directly. See [LIMIT](https://www.elastic.co/docs/reference/query-languages/esql/commands/limit) and [Discover results](https://www.elastic.co/docs/explore-analyze/discover/esql-results).
