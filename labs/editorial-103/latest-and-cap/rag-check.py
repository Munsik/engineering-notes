"""Compare two toy sets of judge inputs. No model, network or stored data."""
from collections import Counter
from dataclasses import asdict, dataclass, replace
import json

@dataclass(frozen=True)
class Item:
    qid: str
    answer: str
    sid: str
    passage: str
    accepted: bool
    instruction: str = "Check every claim."
    source_run: str = "sample"

a = Item("A", "One approval.", "rule-1", "Two approvals required.", False)
b = Item("B", "Use form B.", "rule-2", "Use form B.", True)
baseline = [a, b]
swapped = [replace(a, accepted=True), replace(b, accepted=False)]
revised = replace(a, passage="One approval required.")

def compare(rows):
    ids = Counter(r.qid for r in rows)
    issues = []
    for saved in baseline:
        key = saved.qid
        if ids[key] != 1:
            issues.append(key + (":missing" if not ids[key] else ":duplicate"))
            continue
        current = next(r for r in rows if r.qid == key)
        for field, value in asdict(saved).items():
            if field != "accepted" and getattr(current, field) != value:
                issues.append(key + ":" + field)
    issues.extend(sorted(key + ":unexpected" for key in ids.keys() - {"A","B"}))
    changes = None if issues else sorted(r.qid for r in rows
        if r.accepted != next(s.accepted for s in baseline if s.qid == r.qid))
    return issues, changes

for case, rows, expected, changed in [
    ("same", [a,b], [], []),
    ("reverse", [b,a], [], []),
    ("offset", swapped, [], ["A","B"]),
    ("edit_answer", [replace(a,answer="Two approvals."),b], ["A:answer"], None),
    ("same_sid", [revised,b], ["A:passage"], None),
    ("edit_instruction", [replace(a,instruction="Check format."),b], ["A:instruction"], None),
    ("duplicate", [a,a], ["A:duplicate","B:missing"], None),
    ("restore", [replace(revised, passage=a.passage),b], [], []),
]:
    issues, changes = compare(rows)
    assert (issues,changes) == (expected,changed), case
    print(json.dumps(dict(case=case, rows=len(rows), passed=sum(r.accepted for r in rows),
                          comparable=not issues, issues=issues, changed=changes)))
