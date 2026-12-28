"""Reconcile synthetic destination records. No network or Kibana execution."""
from collections import Counter
import json

due = "2026-12-24T09:02:00Z"
jobs = [("A", "report", due), ("B", "report", due)]
for case, spaces, visible, expected in [
    ("normal", "AB", "AB", ([], [], [])),
    ("duplicate", "AA", "AB", (["B"], ["A"], [])),
    ("unavailable", "AA", "A", ([], ["A"], ["B"])),
    ("late", "AAB", "AB", ([], ["A"], [])),
]:
    receipts = [(space, "report", due, f"run-{i}") for i, space in enumerate(spaces)]
    observed = [r for r in receipts if r[0] in visible]
    counts = Counter(r[:3] for r in observed)
    missing = [j[0] for j in jobs if j[0] in visible and counts[j] == 0]
    extra = [j[0] for j in jobs if counts[j] > 1]
    unknown = [j[0] for j in jobs if j[0] not in visible]
    coarse_match = Counter(r[1:3] for r in observed) == Counter(j[1:] for j in jobs)
    assert (missing, extra, unknown) == expected
    assert coarse_match == (case != "late")
    print(json.dumps(dict(case=case, jobs=jobs, visible=visible, observed=observed,
                          coarse_match=coarse_match, missing=missing, extra=extra,
                          unknown=unknown)))
