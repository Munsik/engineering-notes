# Can a synonym update leave an old count in the cache?

[한국어](README.ko.md) · [Search 05](../../../src/content/docs/en/search/05-synonyms.md) · [Two runs](runs.ndjson) · [Driver](trial.py)

On December 20, 2026 (KST), two new Elasticsearch 9.6.0 containers on Rancher Desktop (arm64) each indexed one document, `laptop`. The index had one primary, no replicas, the default request cache and no periodic refresh. We refreshed on insert. The search analyzer used the standard tokenizer, lowercase and an updatable synonym graph. We repeated the query for `notebook` before and after adding `laptop, notebook`. No other client wrote to the index.

Each row of the file is a separate run. Each probe stores the match count and cumulative primary cache hits and misses, in that order. `start` and `updated` hold only the two counters. The driver retains the relevant response fields and omits credentials and node IDs. Both trials gave the same values.

| Probe | Matches | Hits | Misses |
| --- | ---: | ---: | ---: |
| Repeat count and size zero before the edit, after both requests | 0 each | 2 | 2 |
| Same count after reload | 0 | 3 | 2 |
| Same size-zero search | 0 | 4 | 2 |
| Size zero with `request_cache=false` | 1 | 4 | 2 |
| Size ten | 1 | 4 | 2 |
| First count and size zero after clearing, after both requests | 1 each | 4 | 4 |
| Repeat both | 1 each | 6 | 4 |

The bypass returned the new match before clearing. This isolates the cache effect in this setup. We did not test Nori, the duration of stale results or throughput. [Earlier count](../../search/synonyms/results/exp_b.json) and [ECH comparison](../../search/synonyms/results/exp_h.json) used different runs. The latter did not record a size-ten search after clearing.

Run `python3 -B trial.py` here for offline checks. To capture two fresh nodes run `python3 -B trial.py --capture > fresh.ndjson` with Python 3.10+, Docker and the image named in the script already available. Each node uses one CPU, 2100 MiB of memory and a 768 MiB heap. It has no external network, published ports or host mounts. The script removes the container after each run. Compare the fields before replacing any observations.

[Cache eligibility](https://www.elastic.co/docs/deploy-manage/distributed-architecture/shard-request-cache) · [Clearing after a reload](https://www.elastic.co/docs/api/elasticsearch/operation/operation-indices-reload-search-analyzers)
