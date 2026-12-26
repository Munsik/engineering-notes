# How the search scope changes the result

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Code](trial.py) · [First run](run1.json) · [Second run](run2.json)

On December 21, 2026, each fresh Elasticsearch 9.6.0 trial container indexed four synthetic documents. Each isolated node had one CPU, 2100 MiB of memory, a 768 MiB heap and no external network. DATA defines the input. The same administrator ran match_all against the index (two A, two B) and filtered alias (two A). We did not test roles or document-level security.

We fixed the index and UTC clock in panel P7 from Ingest 06 and varied the lookback. At 14 minutes, recent missed the 15-minute cutoff. The one-day window returned edge and day. The two-day window also returned older. A second separated day and older, yet both showed 1440 whole minutes. The fifth registered host, never, had no input and appeared in neither result. Membership and counts matched across runs. We ignored ties, random IDs and timings. This test cannot establish throughput.

Use Python 3.10 or later and a local Docker image. From this directory, verify the saved responses and keep fresh captures separate. Each calls entry contains the method, path, input, tag, status and response. The script removes its container and volumes after each run.

```sh
python3 -B trial.py
out=$(mktemp)
python3 -B trial.py --capture > "$out"
```
