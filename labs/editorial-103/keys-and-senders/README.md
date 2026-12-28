# Array order and sender counts

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here to verify the saved responses. For a fresh capture, copy this directory without the JSON files and the [isolated runner](../ids-and-source/trial.py) to a separate location, preserving relative paths. With the Elasticsearch 9.6.0 image cached in Docker, run `python3 -B check.py --capture`. Each trial node runs alone with one CPU, 2100m of memory, no external network and no published ports. The runner removes each node. Each file records the image ID, Python version, synthetic inputs and HTTP requests and responses. No production data or live sender was involved.

1. We read the first route and the literal top-level key service.name from GET responses on standard indices. Stored source yielded b and shop. Synthetic source yielded a and no such key. Keeping arrays restored b but left shop inside a nested object. A consumer reading the literal key still misses it.
2. IDs restart each minute. The minute field identifies the sending interval and observed marks the first interval when a record is visible. Python subtracts stored IDs from sent IDs per scenario and sending minute using the rows returned by ES|QL at each cutoff. Both receive and storage counts fell from four to two. The second interval had zero or two outstanding IDs depending on sender volume. After IDs 3 and 4 arrived late, both scenarios had zero outstanding IDs.

Decisions and ID sets matched across both runs. These tests do not measure storage savings, latency, root cause or scaling benefits.
