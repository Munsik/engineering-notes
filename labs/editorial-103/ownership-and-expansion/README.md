# Per-request values and directional expansion

[Plan](plan.md) for two synthetic checks on 2026-12-25 KST. From this folder use Python 3 and a local Docker image for Elasticsearch 9.6.0. Keep each node isolated as scripted (Basic, security off, no external network, 3 GiB memory, 1 GiB heap). The script removes its own container and anonymous volumes. Use new output paths.

```sh
python3 -B compare.py fresh1 > fresh1.txt
python3 -B compare.py fresh2 > fresh2.txt
diff -u fresh1.txt fresh2.txt
python3 -B recount.py
```

The two run logs identify the image. The JSON lines retain method, target, status, response and warnings. See compare.py for request bodies. Both runs produced identical sorted IDs, counts and averages across corresponding steps, with no search timeout or failed shard. Request duration and generated metadata can differ.

- Anomaly detection 02. The two IDs, two values and 50 ms mean stayed constant. Only the middle step had two values for a and none for b. Returning 90 ms to b restored one value per request. The two keys fit in the aggregation. This tests input integrity, without running a datafeed or scoring a job.
- Search 05. With the request cache bypassed, replacing sofa with couch lost a. Explicitly keeping both terms restored a while couch continued to return only b. Reverting reproduced the loss. This checks membership with a standard tokenizer and a search-time synonym graph. It does not measure ranking quality or reload latency.
- The two recount files are independent calculations on archived summaries at 265b67d. Columns for ML are run, minutes, final records, first actual value, highest initial and highest retrieved score in the UTC hour starting 2026-12-16 18:00. The rule rows show validity and membership in the saved set for four proposed changes. These calculations do not repeat the original experiments.
