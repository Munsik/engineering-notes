# Reading node departure and rejoin events

[한국어](README.ko.md) · [Run 1](raw/run1.jsonl) · [Run 2](raw/run2.jsonl)

Run from this directory with Python 3, Docker and a local copy of `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`. Use a new output directory each time. The script creates two disposable clusters in succession. Each uses an internal Docker network without published ports or host mounts. Each container has a 512 MiB heap, 1800 MiB memory limit and two CPUs. Security and ML are disabled. The runner checks Basic before starting the measurements. An early pilot queried the license during startup and got HTTP 404. Its results are excluded from both trials.

```sh
python3 -B check.py
python3 -B run.py fresh
python3 -B check.py fresh
```

Only lead is master-eligible. Both nodes have data and ingest roles. Each test index has one primary on lead and no replica. With seq already mapped and a field limit of one, write the same document containing extra to both indices. Only the option to ignore dynamic fields beyond the limit differs. Compare status, source, ignored names and hits for extra.

Pause peer, wait for the node count to fall to one, resume and wait for two nodes and green. Then kill and start the same disposable peer, with the same checks. Only this run’s container IDs are targeted. The last rows contain selected raw log lines from lead. Inspect the departure reason and subsequent join together. Fixed ordering and changing background work preclude a performance comparison.

Seconds run from completion of each Docker action until the health request returns, including client and Docker overhead. They do not measure the interval between a fault and the log timestamp. Report the maximum minus the minimum across runs. The [archived three-node trial](../../ops-checks/results/partition.json) sampled health before each pair of reads. Count HTTP 200 responses over all attempts during disconnection, including client timeouts in the denominator. Its network change and our process changes are separate experiments.
