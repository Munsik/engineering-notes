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


checked = fixed = comparisons = 0
for i in range(3, 37):
    folder, = plans.glob(f"{i:02}-*")
    plan = json.loads((folder / "plan.json").read_text())
    article, = [p for p in docs.glob("security*/**/*.md") if f'id="decision-{i:02}"' in p.read_text()]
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
print(checked, "policy cases,", fixed, "supplied labels,", comparisons, "localized rule checks")
