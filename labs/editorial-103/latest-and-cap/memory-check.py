"""Synthetic host counts and observation times. No Elasticsearch calls."""
import json


def report(case, inputs, actual, expected):
    print(json.dumps(dict(case=case, inputs=inputs, actual=actual,
                          expected=expected, match=actual == expected), sort_keys=True))
    if actual != expected:
        raise ValueError(case)


for case, second, total in [('same', 'ab', 2), ('partial', 'ac', 3),
                            ('all', 'cd', 4), ('restored', 'ab', 2)]:
    rows = {'00:00': ['a', 'b'], '00:15': list(second)}
    groups = [set(names) for names in rows.values()]
    actual = dict(records=sum(map(len, rows.values())), overall=len(set.union(*groups)),
                  maximum=max(map(len, groups)))
    report(case, rows, actual, dict(records=4, overall=total, maximum=2))

for case, include, expected in [('absent', False, None), ('observed', True, [40, 21]),
                                ('removed', False, None)]:
    samples = [('before', 10, None), ('closed', 40, 32)]
    if include:
        samples.insert(1, ('first', 40, 21))
    value = next(([limit, peak] for stage, limit, peak in samples if stage == 'first'), None)
    report(case, samples, value, expected)
