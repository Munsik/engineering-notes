# First values and document counts

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here to verify the saved requests and responses. For a new capture, copy check.py into an empty sibling directory of [ids-and-source](../ids-and-source/) and run it there with `--capture`. Use Python 3.10+ and the local Elasticsearch 9.6.0 Docker image specified in [trial.py](../ids-and-source/trial.py). Each run uses a fresh offline trial node, one CPU, 2100 MiB RAM and a 768 MiB heap. Each call records method, path, body, phase, HTTP status and response.

In both runs the first route and tag values were bb, aa, ba and bb for stored source, synthetic source, preserving route alone and preserving both fields. The distinct and total counts were 10/10, 8/10, 10/12, 10/12 and 10/10. No differences in those outputs across runs. This tests synthetic inputs and a first-value rule, not a production application, performance or network loss.
