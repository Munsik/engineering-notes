# Conflicts and exclusions

[한국어](README.ko.md) · [Predictions before capture](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 23, 2026, we used [check.py](check.py) with the [isolated Docker runner](../forecast-and-limits/trial.py) on two successive fresh self-managed Elasticsearch 9.6.0 Trial nodes. Both synthetic indexes had one primary and no replicas. Run `python3 -B check.py` here to verify saved calls. For a new capture use a clean copy of the script without the run files, keep the sibling runner and its Docker image available, then run `python3 -B check.py --capture`.

- In each run, three single-item bulk create requests for b with quantities 1, 1 and 2 returned HTTP 200 and item statuses 201, 409 and 409. Each GET returned version 1 and quantity 1. One of two conflicts disagreed with the submitted quantity. Keep the source until reconciled.
- For five parent requests the inner exclusion returned a,b,c,e and the outer exclusion c,d,e. Requiring an indexed status and excluding parents with a missing status or a 503 left c. Restoring the first query restored a,b,c,e. Treat d and e as unknown.

Item statuses, stored quantities and hit sets never differed across runs. These tests do not establish automatic collector retries, business outcomes, latency or historical causes.
