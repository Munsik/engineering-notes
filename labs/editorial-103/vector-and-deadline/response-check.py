"""Synthetic deadline comparisons. No product calls or time measurements."""
import json

cutoff_ms = 1000
cases = [
    ("early", 850, 870, "on_time", "on_time"),
    ("boundary", 1000, 1000, "on_time", "on_time"),
    ("late", 1001, 1001, "late", "on_time"),
    ("retry", 1000, 2100, "on_time", "late"),
    ("unknown", None, 1200, "unknown", "on_time"),
]


def verdict(value):
    if value is None:
        return "unknown"
    return "on_time" if value <= cutoff_ms else "late"


for name, approved, write, expected, proxy in cases:
    displayed = write // 1000 * 1000
    assert verdict(approved) == expected
    assert verdict(displayed) == proxy
    print(json.dumps(dict(case=name, approved_ms=approved, write_step_ms=write,
                          displayed_ms=displayed, deadline_ms=cutoff_ms,
                          actual=verdict(approved), from_display=verdict(displayed))))
