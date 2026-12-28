"""Illustrate configured ILM conditions for small nonempty synthetic indices."""
import json

# Expected outcomes in order: size, size+minimum, size+age, size+age+minimum.
cases = [
    (6, [9, 2], "0000"),
    (6, [10, 1], "0000"),
    (6, [50, 1], "1111"),
    (7, [9, 2], "0010"),
    (7, [10, 1], "0011"),
    (7, [50, 1], "1111"),
]
for days, sizes, expected in cases:
    outcomes = []
    for with_age in (False, True):
        for with_min in (False, True):
            largest = max(sizes)
            ready = (largest >= 50 or (with_age and days >= 7))
            outcomes.append(int(ready and (not with_min or largest >= 10)))
    print(json.dumps(dict(days=days, primary_gb=sizes, eligible=outcomes)))
    assert outcomes == [int(x) for x in expected]
