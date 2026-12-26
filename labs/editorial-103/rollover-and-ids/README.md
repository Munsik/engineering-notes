# Rollover thresholds and transaction IDs

[한국어](README.ko.md) · [Plan and initial failure](plan.ko.md)

Run `python3 -B check.py` here to check saved calls. To run a fresh pair, copy check.py and ../forecast-and-limits/trial.py with their relative paths intact into a clean directory. Preload the self-managed Elasticsearch 9.6.0 image and run `python3 -B check.py --capture` there. The helper starts one isolated Trial node at a time with networking disabled, one CPU and a 768 MiB heap. Each file includes the synthetic inputs, environment, requests and responses.

The initial run (pilot.json) read store sizes immediately after flush and missed the intended boundary. Do not pool it with the two runs that waited 12 seconds. Both later runs reported primary sizes of 227 and 4,437 bytes. With max_docs met, a 1kb minimum passed and a 1gb minimum did not. This tests dry-run conditions only. Reindexing east then west with the same ID left only west. Prefixing IDs kept both transactions. A single request reading multiple sources need not follow that order.

Run `python3 -B calendar_check.py` and `python3 -B rollover.py` twice each to compare stdout with calendar-1/2.jsonl and rollover1/2.jsonl. These synthetic calculations use complete October responses and six size/age cases across four policies. They do not measure ILM timing or production throughput.
