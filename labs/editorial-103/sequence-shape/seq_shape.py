"""Synthetic cutoff decisions. No network, indexing, or ES|QL execution."""
from collections import Counter
import json

sent = [1, 2]
# Each inner list represents the sequence values on one stored document.
for case, docs, expected in [
    ("normal", [[1], [2]], True),
    ("multiple", [[1, 2]], False),
    ("missing_field", [[1], []], False),
    ("both", [[1, 2], []], False),
    ("retry", [[1], [1], [2]], False),
    ("before_late", [[1]], False),
    ("after_late", [[1], [2]], True),
]:
    # Baseline groups non-null IDs only. One document can join both groups.
    groups = Counter(seq for values in docs for seq in set(values))
    baseline = len(docs) == len(sent) and groups == Counter(sent)
    unresolved = [i for i, values in enumerate(docs, 1) if len(values) != 1]
    close = baseline and not unresolved
    print(json.dumps(dict(case=case, sent=sent, docs=docs, groups=groups,
                          baseline=baseline, review_documents=unresolved,
                          close=close, expected=expected), sort_keys=True))
    if close != expected or baseline != (expected or case == "both"):
        raise SystemExit(case)
