"""Recompute the published ES|QL timings from archived responses, offline."""
from pathlib import Path
from statistics import median
import json

capture = Path(__file__).resolve().parents[1] / 'repeat-96/ech-runtime.json'
distribution, *rows = json.loads(capture.read_text())
assert sorted(distribution['values']) == [[25000, s] for s in
        ('auth', 'cart', 'checkout', 'inventory', 'payment', 'search', 'shipping', 'user')]
assert not distribution['is_partial']
order = '1234567' '7654321' '3456712' '2176543'
groups = [[] for _ in range(7)]
counts = [25000, 0, 25000, 25000, 25000, 50000, 25000]
for digit, response in zip(order, rows, strict=True):
    i = int(digit) - 1
    assert not response['is_partial']
    assert response['values'] == [[counts[i]]]
    groups[i].append(response['took'])
assert [median(g) for g in groups] == [9, 496.5, 397, 735, 531.5, 1822, 153]
print('row count took_ms median_ms min_ms max_ms')
for i, times in enumerate(groups):
    assert len(times) == 4
    print(i + 1, counts[i], times, median(times), min(times), max(times))
