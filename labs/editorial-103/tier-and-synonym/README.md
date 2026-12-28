# What a successful search can miss

[한국어](README.ko.md) · [Plan recorded before capture](plan.ko.md)

Run `python3 -B check.py` here for offline replay. To capture new data, copy this directory with its sibling forecast-and-limits into an isolated workspace, omit run1.json and run2.json from the copy and run `python3 -B check.py --capture`. The helper requires Docker and a local Elasticsearch 9.6.0 image. Each run uses a fresh offline single-node Trial container, one CPU, 768 MiB heap and a 3400 MiB memory limit. The two JSON files include the input, ordered requests, status codes and responses.

Both runs returned a for the unfiltered ledger throughout. With the same shard node ID within each run, the hot filter returned a, nothing, then a as hot moved from first to second preference and back. This tests a regular index, with no snapshot or detection rule.

For blue case the default match returned both IDs before, during and after the blue to navy mapping. AND returned no IDs, a, then no IDs. The unchanged grey rule keeps the set populated. These lowercase English titles use standard tokenization. This does not test Nori, request cache invalidation or ranking quality. No difference in ID sets between runs. No latency conclusions.
