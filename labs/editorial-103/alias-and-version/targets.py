"""Synthetic alias membership after a preflight check. No HTTP requests."""
import json

for case, before, expected_success, expected_targets in [
    ("stable", ["v1"], True, ["v2"]),
    ("extra", ["v1", "v3"], True, ["v2", "v3"]),
    ("missing", ["v3"], False, ["v3"]),
    ("recovered", ["v1"], True, ["v2"]),
    ("repeated", ["v2"], False, ["v2"]),
]:
    active = set(before)
    if case == "recovered":
        active.add("v3")
        active.remove("v3")
    success = "v1" in active
    if success:
        active.remove("v1")
        active.add("v2")
    assert success == expected_success and sorted(active) == expected_targets
    print(json.dumps(dict(case=case, before=before, success=success,
                          targets=sorted(active), target_matches=active == {"v2"})))
