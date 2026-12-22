# Future receipts and partial array matches

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here to verify saved responses. To capture new responses, copy the script and sibling forecast-and-limits directory with their relative paths intact, without the two captures. With Docker and the local Elasticsearch 9.6.0 image, run `python3 -B check.py --capture`. The runner uses a fresh isolated Trial node per run, one primary per index and no replicas. Each capture includes synthetic data, requests, responses and image ID.

At 01:00 UTC a single receipt at 00:45 qualified. Adding 01:00:01 hid the row. An inclusive upper bound restored it. NOW() was replaced with a constant for the comparison. The live clock request checks syntax only. In a separate standard index with four documents, exists matched both and short, while _ignored matched both and long. Neither run found abcd. All compared sets agreed. We did not test ingestion, dashboard filters, columnar modes or performance.
