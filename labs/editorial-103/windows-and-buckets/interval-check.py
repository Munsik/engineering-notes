"""Synthetic, equally weighted iowait percentages. No anomaly scores."""
import json
from fractions import Fraction

def compare(values):
    if len(values) != 6 or None in values:
        return {"status": "incomplete"}
    mean = Fraction(sum(values), len(values))
    return {"hour_pct": str(mean), "hour_matches": mean < 25,
            "ten_min_matches": [i for i, x in enumerate(values) if x < 25]}

stable = [16] * 6
spike = [25, 14, 14, 14, 14, 15]
gap = [None] + spike[1:]
for case, values, expected in [
    ("steady", stable, [0, 1, 2, 3, 4, 5]),
    ("boundary", spike, [1, 2, 3, 4, 5]),
    ("missing", gap, None),
    ("recovered", [25] + gap[1:], [1, 2, 3, 4, 5]),
]:
    observed = compare(values)
    print(json.dumps(dict(case=case, input_pct=values, **observed)))
    if expected is None:
        assert observed == {"status": "incomplete"}
    else:
        assert observed == {"hour_pct": "16", "hour_matches": True,
                            "ten_min_matches": expected}
