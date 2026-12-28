# Which targets and scores count?

[한국어](README.ko.md) · [Plan in Korean](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 21, 2026 we indexed 13 synthetic documents on each of two fresh Elasticsearch 9.6.0 trial nodes. Each Docker container ran alone with networking disabled, one CPU, 2100 MiB of memory and a 768 MiB heap. The captures include the input, image ID, version, requests and responses. The bulk payload comes from `documents()` in [trial.py](trial.py). A preliminary query returned HTTP 400 (Unknown column [group]). We corrected SORT to use cohort before both complete runs. No change to the expected results.

- For one evaluation, expect A and B. Two receipts can cover both (A, B), just one (A, A) or leave one unassigned (A, missing). A late B brings the retry example to three rows covering both targets. These are independent snapshots. The test does not measure delivery, reading or Kibana timing.
- Of four example records, exclude one interim result and hold one with no current score. At a cutoff of 90 inclusive, both remaining records qualify on initial scores. Only 90 qualifies on the current values 89.996 and 90. Rounding first to two decimals admits both. We did not train a model or run a rule.

Both runs returned the same keys and counts. No timing claim. Run `python3 -B trial.py` here to check the saved responses. For new nodes, use `python3 -B trial.py --capture` with the local Docker image in the script and save stdout separately. Each line is one new capture.
