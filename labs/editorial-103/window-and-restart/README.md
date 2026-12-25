# Retaining record and session identity

See [the comparison plan](plan.ko.md). Use Python 3 and a local Docker image of Elasticsearch 9.6.0. Each pass creates a fresh single node with a trial license, a 1 GiB heap, a 3 GiB memory limit and security disabled. The container has no external network. Run from this directory with unused output names.

```sh
python3 -B compare.py fresh1 > fresh1.log
python3 -B compare.py fresh2 > fresh2.log
cmp fresh1.log fresh2.log
```

The script supplies input and queries. Each responses.jsonl row holds method, path, status, body and warnings. The recorded summaries match byte for byte. Timing, node identifiers and license readiness may differ.

- A score row lists maximum, count at or above 90, and start in UTC. Only 18:05 changes. A ten-minute peak cannot identify the second qualifying record. The synthetic index has one job's worth of examples. No ML job, reserved view or alert rule ran.
- A receipt row gives stored count, groups by number, groups by session and number, missing keys and extra copies. Read the copy count first in each group. The first four documents give two copies per number, yet one of four expected keys is absent. Adding the late copy leaves one extra document. A session here identifies one sender run, independent of receiver. No UDP packets were sent.
