"""Synthetic equal-weight RRF. No Elasticsearch calls or model scores."""
from collections import defaultdict
from fractions import Fraction
import json

left = ["A", "B", "l3", "l4", "l5", "C", "l7", "l8", "l9", "l10", "l11"]
right = ["r1", "B", "r3", "r4", "r5", "C", "r7", "r8", "r9", "r10", "A"]
for candidate_count in [11, 10]:
    for window in [10, 11]:
        lists = [left, right[:candidate_count]]
        score = defaultdict(Fraction)
        for ranking in lists:
            for position, item in enumerate(ranking[:window], start=1):
                score[item] += Fraction(1, 60 + position)
        a = score["A"]
        bounds = [1 + sum(v > a for v in score.values()), sum(v >= a for v in score.values())]
        assert score["B"] == Fraction(1, 31) and score["C"] == Fraction(1, 33)
        if candidate_count == window == 11:
            assert a == Fraction(132, 4331) and bounds == [2, 2]
        else:
            assert a == Fraction(1, 61) and bounds == [3, 4]
        print(json.dumps(dict(lists=lists, window=window, scores={k: str(v) for k,v in score.items()},
                              rank_bounds_A=bounds, first=max(score, key=score.get),
                              A_in_top_two=bounds[-1] <= 2)))
