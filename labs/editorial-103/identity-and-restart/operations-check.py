"""Deterministic arithmetic only. Times in ms since midnight UTC."""
import json
from statistics import mean


def emit(**row):
    print(json.dumps(row, sort_keys=True))


span = 5 * 60_000
last = 20 * 60_000
start = 15 * 60_000
assert start < last
resume = last + 1
for delta, expected in [(-1, False), (0, False), (1, True)]:
    timestamp = last + delta
    eligible = timestamp >= resume
    assert eligible == expected
    emit(case="earlier_start", start=start, last=last, resume=resume,
         timestamp=timestamp, offset_ms=delta, meets_lower_bound=eligible)

# Alternative inputs to the same five-minute bucket, one record per request.
fixed = (last + 10_000, "A", 100)
for request, latency, expected in [("B", 900, 500), ("C", 100, 100)]:
    rows = [fixed, (last, request, latency)]
    selected = [r for r in rows if last <= r[0] < last + span]
    avg = mean(row[2] for row in selected)
    assert len(selected) == 2 and avg == expected
    emit(case="equal_counts", bucket_start=last, span_ms=span,
         input_ms_id_latency=rows, count=len(selected), mean_ms=avg)
