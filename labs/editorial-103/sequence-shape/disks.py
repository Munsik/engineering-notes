"""Synthetic ledger reconciliation at a fixed host x and timestamp t. No writes."""
import json

# Producer event ID, disk, value. B is sent twice.
events = [('A', 'a', 10), ('B', 'b', 25), ('B', 'b', 25)]
cases = [
    ('a_only', {'a': 10}, ['b'], []),
    ('b_only', {'b': 25}, ['a'], []),
    ('value_differs', {'a': 11, 'b': 25}, [], ['a']),
    ('both', {'a': 10, 'b': 25}, [], []),
    ('no_ledger', {'a': 10}, None, None),
]
for case, stored, expected_missing, expected_review in cases:
    ledger = events if case != 'no_ledger' else None
    if ledger is None:
        missing = review = None
    else:
        readings = {event: (disk, value) for event, disk, value in ledger}
        missing = [disk for disk, value in readings.values() if disk not in stored]
        review = [disk for disk, value in readings.values()
                  if disk in stored and stored[disk] != value]
    assert (missing, review) == (expected_missing, expected_review)
    print(json.dumps(dict(case=case, stored=stored, ledger=ledger,
                          missing=missing, verify_correction=review)))
