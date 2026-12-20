# Why can a search return 429 with zero thread pool rejections?

[한국어](README.ko.md)

```sh
cd labs/operations/breaker-check
python3 -B check.py
python3 -B run.py trial
python3 -B check.py trial
python3 -B ../../editorial-103/readiness/check.py
```

Use Docker with the official Elasticsearch 9.6.0 image already cached and Python 3. [check.py](check.py) reads [run 1](raw/run1.jsonl) and [run 2](raw/run2.jsonl) offline. Choose an unused path for fresh output. [run.py](run.py) creates two successive Basic containers with two CPUs, 2,160 MiB of memory, 768 MiB fixed heap, no external network, no published ports and no mounts. Security is disabled only inside these throwaway nodes. Each container is removed on exit. Never apply the one-byte limit on a shared node.

Each run records 31 calls after startup. All 12 GETs in [the checklist](../daily-checks.console) returned 200. A separate comma-joined health indicator name returned 404. There was no ILM policy or scheduled backup to validate. We did not test TLS, Cloud Connect or Hosted credentials.

One primary, no replicas, four generated keyword values A, B, A, B. We ran the same terms aggregation with the request cache and partial results disabled. Only the request breaker setting changed. At 60% and after clearing the override, A and B each had two hits. At 1 byte, the request breaker estimated 6,144 bytes and returned 429. The trip counter went 0 → 0 → 1 → 1 from baseline through reset. The search pool rejected zero tasks throughout. All these values matched across runs. Search took 26 and 27 ms before the change, 5 and 4 ms after reset. The range was 1 ms in each pair. Fixed order and warm-up prevent a speed comparison.

At inspect6, total heap use was 54% and 50% (4 percentage points apart). Old pool usage was 45,339,544 and 65,219,392 bytes out of 805,306,368, or 5.63% and 8.10% (2.47 points apart). These snapshots cannot establish sustained pressure. The last command checks the separate [historical shard experiment](../../editorial-103/readiness/). Neither experiment reconstructs missing Hosted 9.5.5 responses.
