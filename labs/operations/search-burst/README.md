# Can an empty queue hide a burst?

[한국어](README.ko.md)

```sh
cd labs/operations/search-burst
python3 -B check.py
python3 -B run.py trial
python3 -B settings.py config
python3 -B check.py trial config
python3 -B ../../editorial-103/contracts/verify.py
```

Run from the repository root with Python 3 and Docker. The first check reads saved observations offline. For the other runs cache the official Elasticsearch 9.6.0 image and use two unused directory names. Each script starts two fresh Basic containers in sequence with two CPUs, 2,160 MiB memory, a fixed 768 MiB heap and no external network, host ports or shared volumes. Security is disabled only inside the disposable nodes. The scripts remove only their own containers.

[run.py](run.py) generates integers 0 through 29,999 in one primary with no replicas. A single search worker has four queue slots. After five warm-ups, ten curl calls run sequentially, then ten launch in parallel, then ten run sequentially again. The query is the same uncached sum as in [the earlier generator](../../ops-checks/load.py). Each batch starts and ends with a pool snapshot. Parallel request numbers identify launch slots, not completion order. The last profiled search and warm-ups are excluded. The 54 rows per file include eight [inspection calls](../slow-cluster.console). The bulk setup is checked for errors and followed by a count. Its body is generated in code.

[First](raw/run1.jsonl) and [second](raw/run2.jsonl) runs both had 0, 6 and 0 HTTP 429s per ten calls. Queue depth was zero at all boundaries. Each burst lost five requests in query and one in fetch. Each successful sum was 14,994,865,866 by an independent Python calculation. The longest successful burst calls took 116.972 and 100.074 ms in curl, a 16.898 ms range. Timing and rejection counts can change with scheduling. This is a fixed-order example, not a throughput estimate.

[settings.py](settings.py) uses two other nodes for 19 calls each. [First](settings/run1.jsonl) and [second](settings/run2.jsonl) both returned a query log threshold of -1, then 2s, then -1. The slow query warning threshold went from -1 to 5s and back. The watchdog was off, on and off. The same term search found one document at each stage. We verified settings, not log delivery. Do not enable logging on a shared cluster using these fixtures.

[check.py](check.py) also recomputes the separate [archived three-node results](../../ops-checks/results/load.json). It uses HTTP 200 client times for nearest-rank p95, all attempts for rejection rates and the saved observation duration for process CPU. The original per-request error bodies were not retained. The earlier trial-license pool defaults are checked separately by the last command.
