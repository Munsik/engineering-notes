"""Synthetic bucket responses. No ML job, live feed or service traffic."""
from datetime import datetime, timedelta, timezone
import json

start = datetime(2026, 1, 1, 10, tzinfo=timezone.utc)
timestamps = [int((start + timedelta(minutes=15*i)).timestamp()*1000) for i in range(6)]
expected = ["a", "b", "c", "d"]

def compare(case, ids, interim, wanted):
    observations = [{"timestamp": ts, "event_count": 4, "is_interim": False} for ts in timestamps[1:]]
    if ids is not None:
        observations.insert(0, {"timestamp": timestamps[0], "event_count": len(ids), "is_interim": interim})
    latest = sorted([b for b in observations if not b["is_interim"]],
                    key=lambda b: b["timestamp"], reverse=True)[:5]
    selected = [b for b in observations if b["timestamp"] == timestamps[0]]
    match = bool(selected and not selected[0]["is_interim"] and selected[0]["event_count"] == len(expected))
    # IDs come from a separate synthetic ledger, not from bucket results.
    complete = ids is not None and sorted(ids) == sorted(expected)
    assert (match, complete) == wanted
    assert len(latest) == 5 and all(b["timestamp"] > timestamps[0] for b in latest)
    print(json.dumps(dict(case=case, expected=expected, ids=ids, observations=observations,
                          latest=[b["timestamp"] for b in latest], selected=selected,
                          final_count_matches=match, ledger_matches=complete), sort_keys=True))

compare("normal", expected, False, (True, True))
compare("absent", None, False, (False, False))
compare("interim", expected, True, (False, True))
compare("short", expected[:-1], False, (False, False))
compare("duplicate", ["a", "b", "c", "c"], False, (True, False))
compare("late_final", expected, False, (True, True))
