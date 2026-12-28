"""Compare synthetic investigation lists. No Elasticsearch calls."""
import json
from collections import Counter

# One cluster, fixed indices, default routing. All rows are errors.
source = {
    ("logs-23", "a"): "payment",
    ("logs-23", "b"): "orders",
    ("logs-24", "b"): "payment",
    ("logs-24", "c"): "orders",
}
expected = Counter([("logs-23", "a"), ("logs-24", "b")])
assert expected == Counter(k for k, service in source.items() if service == "payment")
a, old_b, b, c = source
cases = [
    ("reverse", [b, a], True, True),
    ("substitution", [a, c], True, False),
    ("wrong_index", [a, old_b], True, False),
    ("duplicate", [a, a], True, False),
    ("partial", [a, b], False, False),
    ("retry", [a, b], True, True),
]
for case, rows, complete, should_pass in cases:
    seen = Counter(rows)
    accepted = complete and seen == expected
    assert accepted == should_pass
    print(json.dumps(dict(case=case, rows=rows, complete=complete,
                          count_ok=len(rows) == expected.total(),
                          ids_ok=Counter(i for _, i in rows) == Counter(["a", "b"]),
                          pairs_ok=seen == expected,
                          missing=list((expected - seen).elements()),
                          excess=list((seen - expected).elements()),
                          accept=accepted), sort_keys=True))
