# Flood-stage write recovery

[한국어](README.ko.md) · [Run 1](raw/run1.jsonl) · [Run 2](raw/run2.jsonl)

Run from this directory with Python 3, Docker and a local copy of `docker.elastic.co/elasticsearch/elasticsearch:9.6.0`. Each trial uses a fresh Basic node with no network, ports or host mounts, two CPUs, 2160 MiB memory and 768 MiB heap. The node is removed on exit. Never put a test file in a live data path.

```sh
python3 -B check.py
python3 -B run.py new-output
python3 -B check.py new-output
```

Use a new output directory each time. One primary, no replicas, 256 MiB tmpfs, 247 MiB fixture, default watermarks and a 10 s refresh interval. All writes use the same ID and body. Times run from the return of the file operation (release timing starts after the immediate retry) to the first observed setting change, including Docker and HTTP overhead and 0.5 s sleeps between polls. Used percent is 100 × (1 − available / total) after observing the block. Ranges are maximum minus minimum.

On December 20, 2026 both document deletes and both immediate retries failed with HTTP 429. Updates succeeded after release (200). The verifier tests these observations. A different outcome on a rerun warrants inspecting the trace. The [earlier trial](../../ops-checks/results/water.json) reused one index on three nodes and did not test the immediate retry. Compare the sequences separately. Neither measures physical disk speed or relocation. A preliminary probe with a filtered flat settings response returned empty objects and timed out. Both published runs read the full index settings.
