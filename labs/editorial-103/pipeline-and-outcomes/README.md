# Counting pipelines and known outcomes

[한국어](README.ko.md) · [1](run1.json) · [2](run2.json) · [계획 / Plan](plan.ko.md) · [Python](compare.py)

Verify saved requests and responses from this directory with Python 3.

```sh
python3 -B compare.py
```

For a fresh capture, copy labs/editorial-103 into a separate directory without the two result files. Run `python3 -B compare.py --capture` here with Docker and the local Elasticsearch 9.6.0 image specified in [trial.py](../field-visibility/trial.py). Verify again. Two sequential Trial nodes each used one CPU, 3400 MiB of memory, a 768 MiB heap and no external network. Each file records the image ID, architecture, Python version and ordered HTTP calls.

- Only line-a has a description. Both runs returned line-a and line-b, then only line-a with response filtering, then both again. This does not recover past totals or test an upgrade.
- The same two synthetic documents on line 2 yielded (success, failure, displayed percentage) of (2,0,0), (0,0,0), (1,1,50) and (2,0,0). With two unknown outcomes the percentage is undefined despite the script returning zero. We tested the A2 calculation on one terms bucket. We did not run an APM datafeed, ML job or controller.

The two runs agreed on every listed ID, count and percentage. No timing claims.
