# Repeated writes and analyzer checks

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

On December 21, 2026, we ran [trial.py](trial.py) twice on identical synthetic inputs. Each run used a clean Elasticsearch 9.6.0 trial container, one CPU, 2100 MiB of memory, a 768 MiB heap and no external network. Each calls entry records method, path, request body, tag, HTTP status and raw JSON response. The script removes the container and its volumes after each run.

In both runs, two POSTs with generated IDs stored two documents for one sequence. With a fixed ID in the same ordinary index the second write updated the first document. Both patterns produced the expected tokens in standalone analysis and through a new index. Both indices reached green. Counts and token lists matched across runs. This test cannot establish why a historical delivery was duplicated, how an older index would reopen, or how long recovery would take.

Run from this directory with Python 3.10 or later. The first two commands verify saved files, including the earlier [replay results](../../replay/results). The last command requires a local Docker image and writes two new JSON lines to a temporary file.

```sh
python3 -B archive.py
python3 -B trial.py
out=$(mktemp)
python3 -B trial.py --capture > "$out"
```
