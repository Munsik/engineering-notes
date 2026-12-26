# Matching a single attempt and checking the denominator of an average

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Code and synthetic inputs](compare.py) · [Run 1](run1.json) · [Run 2](run2.json)

From the repository root, run `python3 -B labs/editorial-103/pairs-and-values/compare.py` to verify the saved requests and responses. To collect new results, append `--capture` in a separate copy without the two result files. Use Python 3.10 or later, Docker and the official Elasticsearch 9.6.0 image already on disk. The script runs two isolated single-node trials in sequence, with no external network or published ports. Each node gets one CPU, 3400m of memory and a 768m heap. Cleanup removes the container and its anonymous volumes.

- Only request a had a 503 on a payment attempt. Two nested clauses returned a and b. One combined clause returned a. Restoring the two clauses returned a and b again.
- Requests a and b took 10 and 90 ms in a 15-minute window. Removing and restoring b’s measurement kept both documents in the results. The value count went from 2 to 1 and back to 2. The mean went from 50 to 10 and back to 50 ms. Request c fell on the exclusive end boundary.

Both runs returned the same IDs, value counts and means. We did not measure search performance or ML scores.
