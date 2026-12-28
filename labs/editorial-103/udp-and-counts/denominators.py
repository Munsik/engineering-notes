"""Synthetic requests within one bucket, independent of any ML scoring."""
import json
from statistics import mean

cases = []
for delay in (200, None):
    rows = [(100, 0), (delay, 1)]
    measured = [ms for ms, _ in rows if ms is not None]
    counts = [len(measured), len(rows)]
    cases.append(dict(rows=rows, counts=counts, latency=mean(measured),
                      error_fraction=mean(flag for _, flag in rows),
                      shared=counts[0] == counts[1]))
print(json.dumps(cases))
assert [x["latency"] for x in cases] == [150, 100]
assert all(x["error_fraction"] == 0.5 for x in cases)
assert [x["shared"] for x in cases] == [True, False]
