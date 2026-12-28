"""Recount the retained Hosted summaries. Makes no API calls."""
import json
from pathlib import Path

LABS = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((LABS / path).read_text())


def manufacturing():
    jobs, before1, event1, before2, event2 = read('field-validation/mes.json')
    assert [j['data_counts']['processed_record_count'] for j in jobs['jobs']] == [1352, 1352]
    assert before1 == before2 == {'count': 0}
    assert event1 == event2 and event1['count'] == 4
    rows = sorted(event1['records'], key=lambda x: x['detector_index'])
    assert [r['actual'][0] for r in rows] == [600000, 10, 35, 150]
    assert [round(r['record_score'], 2) for r in rows] == [94.89] * 4
    print('typical (us, rate/min, %, count)', [r['typical'][0] for r in rows])
    steps = read('field-validation/steps.json')
    observed = []
    times = []
    for run in steps:
        assert all(s['status'] == 'completed' for s in run)
        outputs = {s['stepId']: s['output'] for s in run}
        times.append(next(s['executionTimeMs'] for s in run if s['stepId'] == 'triage'))
        decision = outputs.get('gate', {}).get('response', {}).get('approved')
        observed.append((decision, outputs.get('marker', {}).get('simulated')))
    print('approval and simulated marker, absent fields shown as None', observed)
    assert observed == [(True, True)] * 2 + [(False, None)] * 2 + [(None, None)] * 2
    print('AI step ms and absolute pair differences', times,
          [abs(a - b) for a, b in zip(times[::2], times[1::2])])


def grading():
    raw = read('search/rag-eval/results/ech-9.6.0.json')
    labels = raw['hand_labels']['attribution']['base-1']['unsupported']
    universe = {f'q{i:02}' for i in range(1, 31)} | {f'u{i:02}' for i in range(1, 7)}
    questions = read('search/rag-eval/questions.json')
    assert len(questions) == 36 and {q['qid'] for q in questions} == universe
    assert len(labels) == len(set(labels)) == 6 and set(labels) <= universe
    results = []
    for name, flags in raw['grounded_incorrect_sets'].items():
        if name.startswith('base-1 '):
            assert len(flags) == len(set(flags)) and set(flags) <= universe
            misses = set(labels) - set(flags)
            extra = set(flags) - set(labels)
            results.append((36 - len(flags), 36 - len(misses) - len(extra)))
            print(name, 'pass, agree', results[-1], 'missed', sorted(misses), 'extra', sorted(extra))
    assert results == [(31, 35), (30, 34), (29, 35)]
    print('q17 reference flags', [k for k, v in raw['rejudge_incorrect_sets'].items()
                                  if isinstance(v, list) and 'q17' in v])
    assert raw['rejudge_reference_rubric_correct_of_36']['base-1']['sonnet5'] == [33, 34, 33, 32]


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    manufacturing()
    grading()
