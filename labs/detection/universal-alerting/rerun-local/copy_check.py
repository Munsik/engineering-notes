"""Recompute the copy-substitution check in detection/02 from labs/controlled/results/events.json.

    python3 -B copy_check.py ../../../controlled/results/events.json

Records are taken in the order stored in the file. The fifth record is replaced with a copy of the
second. The script prints counts by group and status, and by transition (rule, group, alert, status),
before and after. It reads only the given file and writes nothing.
"""

import collections
import hashlib
import json
import sys

path = sys.argv[1]
raw = open(path, "rb").read()
records = [r["data"]["payload"]["alerts"][0] for r in json.loads(raw)["notes-96-ua-notify"]]
second, fifth = records[1], records[4]
assert second["group_hash"] == fifth["group_hash"] and second["rule_id"] != fifth["rule_id"]
assert second["alert_status"] == fifth["alert_status"] == "active"
copied = list(records)
copied[4] = dict(second)


def by_group(rs):
    return sorted(collections.Counter((r["group_hash"][:8], r["alert_status"]) for r in rs).items())


def by_transition(rs):
    return collections.Counter((r["rule_id"], r["group_hash"][:8], r["alert_id"][:8], r["alert_status"]) for r in rs)


before, after = by_transition(records), by_transition(copied)
print(json.dumps({
    "input_sha256": hashlib.sha256(raw).hexdigest(),
    "records": len(records),
    "replaced": {"position": 5, "with_copy_of": 2},
    "group_status_unchanged": by_group(records) == by_group(copied),
    "group_status_counts": by_group(copied),
    "transitions_before": len(before),
    "missing_after": [list(k) for k in before if k not in after],
    "twice_after": [list(k) for k, v in after.items() if v > 1],
}, ensure_ascii=False, indent=1))
