"""Show how much information the observed bits lose, independently of the SQL.

Labels are supplied, synthetic adjudications. Predicting them from the same
columns would be circular. Test the lower bound on errors under that restriction
and an explicit alternative adjudication. Neither is production ground truth.
"""
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path

plans = Path(__file__).resolve().parents[1] / "security/decisions"


def confusion(truth, prediction):
    pairs = Counter(zip(map(int, truth), map(int, prediction)))
    return tuple(pairs[i, j] for i, j in ((1, 1), (0, 1), (1, 0), (0, 0)))


def review(n, expected_groups, expected_matrix, change, alternative):
    directory, = plans.glob(f"{n}-*")
    p = json.loads((directory / "plan.json").read_text())
    keys = sorted(p["inputs"])
    y = [p["answers"][k] for k in keys]
    features = defaultdict(list)
    for k in keys:
        features[tuple(p["inputs"][k])].append(k)
    conflicts = {"".join(g): Counter(p["answers"][k] for k in g)
                 for g in features.values() if len(set(p["answers"][k] for k in g)) > 1}
    assert sorted(conflicts) == expected_groups
    lower = sum(min(counts.values()) for counts in conflicts.values())
    assert lower == len(expected_groups)
    y2 = ["1" if k == change else p["answers"][k] for k in keys]
    assert y != y2
    for run in (1, 2):
        with (directory / f"run{run}/observations.csv").open() as f:
            rows = list(csv.DictReader(f))
        obs = {(r["case"], r["rule"]): r["decision"] for r in rows}
        assert len(obs) == len(rows) == len(keys) * len(p["rules"])
        predictions = [[obs[k, rule] for k in keys] for rule in p["rules"]]
        assert [confusion(y, a) for a in predictions] == expected_matrix
        assert [confusion(y2, a) for a in predictions] == alternative
    print(n, "conflicts", expected_groups, "minimum errors", lower, "/", len(keys),
          "TP/FP/FN/TN", expected_matrix, "if", change, "were a violation", alternative)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep assertions enabled")
    review(10, [], [(4, 4, 1, 1), (2, 2, 3, 3), (4, 2, 1, 3)], "A",
           [(5, 3, 1, 1), (2, 2, 4, 2), (4, 2, 2, 2)])
    review(28, ["CG", "DH"], [(3, 1, 3, 1), (4, 2, 2, 0), (2, 0, 4, 2)], "G",
           [(4, 0, 3, 1), (5, 1, 2, 0), (2, 0, 5, 1)])
