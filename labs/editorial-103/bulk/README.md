# How does one bulk request split across primary shards?

Data 04. On 20 December 2026 (KST), two fresh Elasticsearch 9.6.0 Basic nodes ran sequentially on Rancher Desktop, macOS arm64. Each container used one CPU, 1,800 MiB of memory, a 640 MiB heap, no external network, no published port and no host mount. See [run 1](run1.json) and [run 2](run2.json) for the exact image ID and input digest.

**Expected behavior.** With no replicas, 20,000 documents and a batch size of 1,000 or 5,000, expect 20 or 4 requests. On a single primary, expect one shard operation per request. With uniform auto-generated IDs and 20 primaries, the prediction for these large batches is that every request reaches all 20 shards. Check primary bulk counters and the refreshed document count. Smaller batches or custom routing need a different expectation. A throughput ranking is exploratory.

Run from the repository root with Python 3. The default is offline. To collect new data on a trusted local Docker context, review the script, make the same local image available and append `--run`. This prints fresh captures without overwriting the archive. The script removes its own containers and anonymous volumes.

```sh
python3 -B labs/editorial-103/bulk/replay.py
python3 -B labs/editorial-103/recompute.py
```

The first case in each file is a separate 3,000-document warm-up. The next four use fresh indices and identical synthetic content in reverse order between nodes. Each case stores the primary count, batch size, request records and final primary stats. Each request records payload bytes, curl time_total in microseconds, Elasticsearch took in milliseconds and the bulk errors flag. Every request required HTTP 200. The score is 20,000 divided by the sum of curl times in seconds. It excludes Docker startup per call, pauses between calls, document generation and the final refresh. The score is sensitive to startup, scheduling and request order. Do not compare it directly with the older 9.5.5 Python client timer.

| Primaries | Batch | Shard operations, both runs | Documents per second, run 1 | Run 2 |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1,000 | 20 | 29,174 | 45,389 |
| 20 | 1,000 | 400 | 18,958 | 20,442 |
| 1 | 5,000 | 4 | 55,197 | 23,007 |
| 20 | 5,000 | 80 | 38,551 | 24,059 |

The 5,000-document ranking reverses. All eight observed counts agree with the predictions. Reversing order did not isolate the cause of the speed difference. Each order ran once. These are short observations on one data node at a time.
