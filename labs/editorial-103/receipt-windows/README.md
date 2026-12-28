# Compare canary hosts and window boundaries

[한국어](README.ko.md)

[Plan](plan.ko.md) · [1](run1.json) · [2](run2.json) · [Runner](../field-visibility/trial.py) · [Offset](https://www.elastic.co/docs/reference/aggregations/search-aggregations-bucket-datehistogram-aggregation)

Run `python3 -B check.py` here to verify both captures. For new runs use a separate copy without run files, with Docker, the local 9.6.0 image and analysis-nori-9.6.0.zip in your working directory. Run `python3 -B check.py --capture` with Python 3.10+. The runner verifies the plugin digest. These tests do not use Nori. Each offline node uses Basic, one CPU, 3400 MiB of memory and a 768 MiB heap. Run `python3 -B historical.py` separately to recompute archived policy, replacement and ML results.

Both new runs returned the same status codes and values. The second of three synthetic two-record sets lacks host b. Shifting a 15-minute date histogram by ten minutes raises the largest mean from 70 to 100 ms, then restoring the boundary restores 70 ms. Neither test runs Fleet or an ML job.
