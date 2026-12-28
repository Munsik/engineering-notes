# What a bucket can hide

[한국어](README.ko.md) · [Plan](plan.ko.md) · [Run 1](run1.json) · [Run 2](run2.json)

On December 23, 2026, we used [check.py](check.py) and the [Docker runner](../forecast-and-limits/trial.py) with synthetic inputs on successive fresh self-managed Elasticsearch 9.6.0 Trial nodes. Each source index had one primary and no replicas. Run `python3 -B check.py` here to verify both recordings. To capture again, copy the lab without run files, keep the sibling runner and its Docker image available and run `python3 -B check.py --capture`.

The first attempt stopped at [HTTP 400](rejected.json). To reproduce that request on the summary, replace the five separate metric aggregations under hosts with `"values":{"stats":{"field":"level"}}`. We excluded this incomplete run and started over twice.

- In both runs a peaked at midnight UTC and b a minute later. The 5-minute summary preserved a maximum of 90 and a mean of 50 for each. A 1-minute histogram of that summary placed both maxima at midnight. Reading the source again recovered the order. We used the API directly and retained the source. We did not test ILM deletion.
- Three requests straddled the minute boundary. Half-open ranges returned x and then y,z. Including the first end returned x,y and counted y twice across the two ranges. Restoring the exclusive end returned x. These were range searches. We did not run a datafeed or score alerts.

The five metrics, populated minute buckets and request ID sets matched across runs. No timing comparison.
