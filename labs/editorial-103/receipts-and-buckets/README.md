# Distinguish receipts and locate a finalized bucket

[한국어](README.ko.md) · [Plan](plan.md) · [Initial 1](run1.json) · [Initial 2](run2.json) · [Extended 1](extended1.json) · [Extended 2](extended2.json)

Run `python3 -B check.py` to verify stored requests and responses. In a separate copy without the four JSON files, add `--capture` to use the [Docker runner](../forecast-and-limits/trial.py). Each run starts a fresh network-isolated Elasticsearch 9.6.0 Trial node with one CPU and 768 MiB of heap. The two inputs each ran twice. The grouped rows and bucket responses matched across repeats.

For a single day, two independent reports share a name and due time. ES|QL returns the same total for AB and AA. Adding space to the grouping distinguishes the cases. No workflow or external delivery ran.

The first count job processed 13 synthetic events in six intervals. Only five finalized buckets appeared. Adding an event at 11:30 UTC and moving the end to 11:45 yielded six finalized buckets. These changes were paired, so the cause is unresolved. The most recent five no longer included 10:00, but a direct lookup returned four events in both designs. Neither a real-time restart nor event identity was tested.

Run `python3 -B receipt-check.py` and `python3 -B bucket-check.py` for separate simulations of incomplete receipts and equal counts with different IDs. Compare stdout to each matching pair of JSONL files.
