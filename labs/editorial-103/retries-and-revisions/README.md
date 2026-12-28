# What survives a retry?

[한국어](README.ko.md) · [Plan](plan.ko.md) · 2026-12-22

Run `python3 -B check.py`, `python3 -B stream.py` and `python3 -B recount.py` here for offline checks. To capture new synthetic data, copy the lab tree without this directory’s four output JSON files and run the first two commands in sequence with `--capture`. Each command starts two fresh, network-isolated single-node Elasticsearch 9.6.0 Trial containers in succession via [trial.py](../ids-and-source/trial.py). Preload the named Docker image. No host ports or shared data volumes. Each JSON records the image, architecture, Python version, calls, HTTP status and replies. Compare business fields after refresh. Generated names and timings may vary.

- [Run 1](run1.json) and [run 2](run2.json). The ledger expects canceled A and paid B. A stale copy with default writes restored paid A. With create and conflicts set to proceed, A stayed canceled. Both produced two records. For two distinct events numbered 42, a retry of the second left only b under a sequence-only ID. Including the stable run ID retained a and b in the same ordinary index.
- [Stream 1](stream1.json) and [stream 2](stream2.json). The first retry of A conflicted. After rollover the next retry created another A. A stream-wide search returned both backing indices. This was a separate local reindex test on a regular data stream.
- Differences between repetitions were zero for counts and business values. No throughput, collector recovery, remote migration or production outcome was measured. The recount reads earlier migration results and four Filebeat samples separately.
