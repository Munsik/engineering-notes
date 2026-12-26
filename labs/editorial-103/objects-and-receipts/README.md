# Object pairs and receipt timestamps

Run from this directory with Python 3, Docker and the local Elasticsearch 9.6.0 image. Each invocation starts and removes its own single node with no external network, 3 GiB memory, 1 GiB heap, trial license and security disabled. Use only isolated synthetic data. See [comparison plan](plan.ko.md).

```sh
python3 -B compare.py fresh1 > fresh1.log
python3 -B compare.py fresh2 > fresh2.log
cmp fresh1.log fresh2.log
```

The two recorded summaries (run1.log and run2.log) matched byte for byte. Each responses.jsonl row records method, path, HTTP status, response and warnings. The script supplies request bodies. Timing, shard metadata and transient license readiness may vary. No claim about throughput, cost or recovery time follows.

For standard indices, check both pairs in order. Independently sorting names and durations would assign 10 ms to a instead of z. Only the stored and kept forms retained the input array here. For a single dataset with two documents per host, read each summary row as total, timestamp count, latest timestamp and host. Host B at 09:00 UTC has one visible time in the partial case, triggering a 16-minute gap despite a known arrival one minute ago. Both missing times remove B from the filtered result. Flag either incomplete case for investigation. The unfiltered count depends on having an independent window of expected documents. It cannot detect a wholly missing host without an inventory.
