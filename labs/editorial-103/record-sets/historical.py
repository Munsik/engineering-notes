"""Recalculate archived observations separately from the new API trials."""
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('Enable assertions')
labs = Path(__file__).resolve().parents[2]
for route in ('balanced', 'memory', 'persisted', 'kafka'):
    for hold in (0, 10):
        seconds = []
        for n in (1, 2):
            path = labs / 'field-validation/samples' / f'{route}-{n}-{hold}.json'
            d = json.loads(path.read_text())
            assert (d['kind'], d['round'], d['hold']) == (route, n, hold)
            assert d['total'] == d['unique'] == d['n'] == 16000
            assert not d['missing'] and not d['extra']
            a, b = d['samples'][-2:]
            assert a[1] < d['n'] == b[1]
            if hold:
                assert 10.24 < d['resume'] < 10.53
            seconds.append(b[0] - (d['resume'] if hold else 0))
        print(route, hold, [round(t, 4) for t in seconds], round(abs(seconds[0] - seconds[1]), 4))

for n in (1, 2):
    data = json.loads((labs / f'controlled/results/context{n}.json').read_text())
    for mode in ('one', 'ten', 'absent'):
        rows = [r for r in data['rows'] if r['condition'] == mode]
        assert len(rows) == 8
        scored = [(r['gold'], json.loads(r['response'])) for r in rows if r['gold']]
        assert len(scored) == 7
        if mode == 'absent':
            assert all(r['gold'] not in r['ids'] and
                       json.loads(r['response'])['answer'] == '근거 없음' for r in rows)
        else:
            assert all(r['ids'][0] == r['gold'] for r in rows if r['gold'])
            literal = sum(a['id'] == gold for gold, a in scored)
            assert literal == (5 if mode == 'one' else 6)
            assert all(a['id'].strip('[]') == gold for gold, a in scored)
            print(n, mode, literal, 'of 7 literal IDs, 7 normalized')
