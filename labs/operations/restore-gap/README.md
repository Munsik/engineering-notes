# Can two orders hide a missing order?

[한국어](README.ko.md)

```sh
cd labs/operations/restore-gap
python3 -B check.py
python3 -B run.py trial
python3 -B check.py trial
```

Use Python 3 and Docker with the official Elasticsearch 9.6.0 image already present. Choose a new directory for each run. The first check reads the committed [first](raw/run1.jsonl) and [second](raw/run2.jsonl) trials offline. The script starts a new Basic container for each trial with no external network or published ports, 2 CPUs, 2160 MiB of memory and a fixed 768 MiB heap. Security is disabled only on its isolated loopback interface. The temporary file repository and data disappear with the container. Do not use this layout for backups.

[run.py](run.py) generates three synthetic orders, one primary and zero replicas. It explicitly runs an SLM policy scheduled far in the future. Wait for SUCCESS with A and B, add C, delete A, then restore under a new name without global state. The same amount-sorted search returned B and C live and A and B after restore in both trials. Both totals were two with zero failed shards. Only B overlapped. The difference between trials was zero orders at each stage. [check.py](check.py) checks IDs and amounts, not just counts. Polls and snapshot identifiers can vary. The trial does not measure scheduled execution, retention, cross-zone availability or time to resume service.

The checker separately reads [earlier restart observations](../../repeat-96/local-restart.json) from two rounds on one machine. It checks the protected index at four stages against the [original procedure](../../repeat-96/restart.py). Neither trial series supplies the missing per-request Hosted 9.5.5 responses.
