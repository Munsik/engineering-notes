"""Check the policy as described separately from the SQL used in the exercise.
The reviewed labels in 10 and 28 are external inputs to the rules, not derivable
from those rules. Check their transcription, not the truth of those labels.
"""
import csv
import html
import json
from pathlib import Path
import re

if not __debug__:
    raise ValueError("Keep assertions enabled")
root = Path(__file__).resolve().parents[2]
docs = root / "src/content/docs"
plans = root / "labs/security/decisions"


def decision(i, v):
    # Evaluate these fixtures only. Missing inputs never default to false.
    a, b, c, d, e = (v + [None] * 5)[:5]
    if i == 3:
        return c and d
    if i == 4:
        return d or c
    if i == 5:
        return b and (a == 1 or (e and (c if a == 2 else d)))
    if i == 6:
        return None if None in v else a and b == c == d
    if i in (7, 19, 29, 34, 35):
        return all(v) if 0 in v or None not in v else None
    if i == 8:
        return a or (b and 0 <= c <= 10)
    if i == 9:
        return b and d and (None if c is None else not c)
    if i == 11:
        return None if c is None else c >= 100 and not d
    if i == 12:
        return a and (None if b is None else b == 1 and c <= 5)
    if i == 13:
        return b if a else (True if c and d else None)
    if i == 14:
        return b and c and d > 0
    if i == 15:
        return b and (d or c)
    if i == 16:
        return c and d if b else None
    if i == 17:
        return b and (None if d is None else d == a)
    if i == 18:
        return b and c and d
    if i == 20:
        return b and c
    if i == 21:
        return not c and (a or b)
    if i == 22:
        return a and b and (not c or d)
    if i == 23:
        return b and c and d
    if i in (24, 31):
        return b and c and d and e
    if i == 25:
        return None if c is None else c > 0 and d and e
    if i == 26:
        return b and c
    if i == 27:
        return None if b is None else not (b and c)
    if i == 30:
        return c and (None if d is None else d == 1)
    if i == 32:
        return a > 0 and b and c and (not d or e)
    if i == 33:
        return a and (None if b is None else (not b or c) and d)
    if i == 36:
        return b and c and d
    raise ValueError(i)


def extract(text, name):
    return json.loads(html.unescape(re.search('data-' + name + '="([^"]+)"', text)[1]))


def check_table(text, plan, lang, observations):
    """Check visible counts and disagreement IDs, separately from the widget."""
    for rule, names in plan["methods"].items():
        prefix = f"| {names[lang]} | "
        line, = [line for line in text.splitlines() if line.startswith(prefix)]
        _, _, counts, differences, _ = line.split("|")
        actual = {key: observations[key, rule] for key in plan["inputs"]}
        totals = [list(actual.values()).count(value) for value in ("1", "0", "?")]
        assert [int(v) for v in re.findall(r"\d+", counts)] == totals, line
        ids = [key for key, value in actual.items() if plan["answers"][key] != value]
        assert re.findall(r"\b[A-Z]\b", differences) == ids, line
        if not ids:
            assert differences.strip() in ("없음", "None"), line
    return len(plan["methods"])


def check_followup(text, folder, run):
    """The second exercise restarts the case IDs and has its own answer file."""
    targets = json.loads((folder / "expected.json").read_text())
    rows = json.loads((folder / f"run{run}.json").read_text())["rows"]
    displayed = extract(text, "recheck")["rows"]
    assert displayed.keys() == rows.keys() == targets.keys()
    for key, row in rows.items():
        assert displayed[key]["target"] == targets[key], (folder, key)
        for column in ("before", "after"):
            value = "?" if row[column] is None else str(int(row[column]))
            assert displayed[key][column] == value, (folder, key, column)
    return len(rows)


tables = followups = groups = 0
checked = fixed = comparisons = 0
for i in range(3, 37):
    folder, = plans.glob(f"{i:02}-*")
    plan = json.loads((folder / "plan.json").read_text())
    article, = [p for p in docs.glob("security*/**/*.md") if f'id="decision-{i:02}"' in p.read_text()]
    extra = plans.parent / "rechecks" / plan["sequence"]
    groups += extra.is_dir()
    expected = {}
    for k, v in plan["inputs"].items():
        if i in (10, 28):
            expected[k] = plan["answers"][k]
            fixed += 1
        else:
            result = decision(i, v)
            expected[k] = "?" if result is None else str(int(result))
            checked += 1
    assert expected == plan["answers"], (i, expected, plan["answers"])
    for n in (1, 2):
        with (folder / f"run{n}/observations.csv").open() as stream:
            obs = {(r["case"], r["rule"]): r["decision"] for r in csv.DictReader(stream)}
        for lang, path in enumerate([article, docs / "en" / article.relative_to(docs)]):
            s = path.read_text()
            assert all(control in s for control in plan["controls"])
            actual = extract(s, "decisions")
            methods = extract(s, "methods")
            assert methods == [m[lang] for m in plan["methods"].values()], (i, methods)
            assert actual == {k: [answer] + [obs[k, r] for r in plan["rules"]]
                              for k, answer in expected.items()}, (i, lang)
            comparisons += len(obs)
            tables += check_table(s, plan, lang, obs)
            assert (f'id="recheck-{i:02}"' in s) == extra.is_dir()
            if extra.is_dir():
                followups += check_followup(s, extra, n)
assert groups == 13
print(tables, "localized table rows,", followups, "localized follow-up cases over two runs")
print(checked, "policy cases,", fixed, "supplied labels,", comparisons, "localized rule checks")
