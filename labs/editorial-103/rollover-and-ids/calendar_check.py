"""Synthetic October 2026 dates in Seoul. No Elasticsearch calls."""
from collections import Counter
import json


def buckets(days):
    counts = Counter(days)
    return {d: counts[d] for d in range(min(days), max(days) + 1)} if days else {}


source = buckets([1, 31])
for days, expected in [([1, 31], []), ([30, 31], [1, 30]), ([31], [1]), ([], [1, 31])]:
    target = buckets(days)
    shared = sorted(source.keys() & target.keys())
    partial = [d for d in shared if source[d] != target[d]]
    # Only for complete, successful responses with no bucket filtering.
    full = [d for d in range(1, 32) if source.get(d, 0) != target.get(d, 0)]
    print(json.dumps(dict(source=[1, 31], target=days, common=len(shared),
                          differences_on_common_dates=partial, differences_on_calendar=full)))
    assert full == expected
    if days == [31]:
        assert not partial and full == [1]
