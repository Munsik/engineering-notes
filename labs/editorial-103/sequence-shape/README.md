# Verify the records behind a count

[한국어](README.ko.md) · [Node test plan](plan.md) · [Sequence cases](seq_shape-plan.ko.md) · [Disk cases](disks-plan.ko.md)

Run `python3 -B check.py` to verify the two captures. For fresh captures, copy check.py and ../forecast-and-limits/trial.py into an empty directory preserving their relative paths. With the self-managed Elasticsearch 9.6.0 image already available, run `python3 -B check.py --capture` there. Each run starts a separate Trial node with no external network, one CPU and a 768 MiB heap. The JSON includes the synthetic input and requests. In batch 1, omitting the null group makes the counts look like batch 0. Checking the number of indexed values flags both documents. Batch 2 still requires a duplicate check. This does not establish delivery or test the order of values.

Run `python3 -IB seq_shape.py` and `python3 -IB disks.py` twice each with Python 3.12 and compare stdout with the respective 1 and 2 JSONL files. The simulations cover seven cutoff decisions and five recovery cases. Event B repeats unchanged. An unknown ledger leaves the replay decision open. [Earlier TSDS responses](../series-and-filters/) are separate from these calculations.
