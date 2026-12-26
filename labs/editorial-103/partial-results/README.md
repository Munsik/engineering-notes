# Item failures and time boundaries

[한국어](README.ko.md) · [Plan](plan.ko.md) · [First run](run1.json) · [Second run](run2.json)

Run `python3 -B compare.py` to check recorded calls, status codes, stored IDs and values, and counts. To record fresh data, copy this directory without the run files and the adjacent forecast-and-limits directory under one new parent and run `python3 -B compare.py --capture` here. Use Python 3.10+ and the local Docker image pinned in the adjacent trial.py. Each run uses a fresh offline Elasticsearch 9.6.0 Trial node with one CPU, 3400 MiB of memory and a 768 MiB heap. Calls contain method, path, body, tag, HTTP status and response.

Both runs produced item statuses 201, 400, 201, 201 in a regular index. Retrying only ID 1 with an integer restored the INFO row. Error rows over total rows with and without the exclusive end were 1/1 and 3/3 before recovery, 1/2 and 3/4 after recovery. The two runs agreed on IDs and counts. These are synthetic log rows with fixed timestamps. This does not test a failure store, service grouping, throughput or request failures.
