# Which record or filter changed?

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Requests](check.py) · [Run 1](run1.json) · [Run 2](run2.json)

Run `python3 -B check.py` here to verify saved results. For fresh runs copy check.py into a new directory alongside forecast-and-limits, prepare the Elasticsearch 9.6.0 Docker image and run `python3 -B check.py --capture` there. The [runner](../forecast-and-limits/trial.py) creates two single-node Trial clusters in succession with networking disabled, one CPU, 768 MiB heap and a 3400 MiB memory limit. Each JSON records inputs, image ID, platform, Python version and 28 calls in order (method, path, body, stage, status and response).

Both runs returned ID 42 from logs-a, logs-b, then logs-a. ES|QL took values were 518/27/11 and 459/28/8 ms. Two documents, fixed order and different predicates cannot establish a speedup. Across five snapshots only the shared edit added orders to the control job’s filter. Both filters returned to batch alone. No jobs were opened. Propagation time, records and notifications remain untested.
