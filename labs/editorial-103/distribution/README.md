# Which nodes served the writes and searches?

[한국어](README.ko.md) · [Data 04](../../../src/content/docs/en/data/04-shards-and-bulk.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here. To capture fresh results, cache the two images listed in the JSON files and run `python3 -B capture.py NEW_DIRECTORY` with Python 3.10+ and Docker. Each run creates two Elasticsearch 9.6.0 Basic containers and a synthetic client on a dedicated internal network. No host mount or port. Security and mmap are off only for these disposable nodes. The host kernel settings stay unchanged.

Rancher Desktop, arm64, December 20, 2026. Both nodes share a two-vCPU VM and storage. Each has a one-CPU limit, 1,700 MiB of memory and a 640 MiB heap. After a 3,000-document warm-up, four workers send 40 batches of 500 synthetic documents, with automatic IDs and no replicas. This replayable load disables periodic refresh and refreshes explicitly before reads. Each index allows one copy per node. The primary count order reverses on the second cluster.

| Primaries | Indexed on A / B in run 1 | Run 2 | Documents/s, runs 1 / 2 |
| ---: | ---: | ---: | ---: |
| 1 | 0 / 20,000 | 0 / 20,000 | 31,268 / 42,180 |
| 2 | 9,921 / 10,079 | 10,029 / 9,971 | 35,765 / 29,682 |

Rows record shard, node, primary flag, documents, index operations and query count. Rate divides 20,000 by client elapsed seconds for the concurrent batches, excluding final refresh. Each interval was under a second. Placement replicated. Timings cannot predict steady state or the benefit of independent hardware.

With one primary, 32 range requests alternate coordinators at concurrency four, first with zero replicas and then with one after green health. Only the request cache is disabled. The expected hit count for request i (1–32) is i × 200. Subtract counters by copy before comparing. B served all 32 before replication. Afterwards A served 19 then 13 and B served 13 then 19. This measures selection, without estimating latency or maximum QPS. [Indexing](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/indexing-speed) · [Search](https://www.elastic.co/docs/deploy-manage/production-guidance/optimize-performance/search-speed)
