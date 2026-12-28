"""Synthetic first-correct-section ranks, in fixed question order. No model calls."""
import json

questions = ["patch", "network", "storage", "mail"]
for case, ranks, expected in [
    ("normal", [1, 2, 1, 2], True),
    ("boundary", [3, 2, 1, 4], True),
    ("swapped", [4, 2, 1, 3], False),
    ("unknown", [None, 2, 1, 3], False),
    ("retry", [3, 2, 1, 3], True),
]:
    observed = dict(zip(questions, ranks, strict=True))
    hits = [q for q, rank in observed.items() if rank is not None and 1 <= rank <= 3]
    unknown = [q for q, rank in observed.items() if rank is None]
    aggregate = len(hits) >= 3
    accept = aggregate and "patch" in hits
    if accept != expected:
        raise ValueError(case)
    print(json.dumps(dict(case=case, rank=observed, hits=hits, unknown=unknown,
                          aggregate=aggregate, accept=accept, expected=expected)))
