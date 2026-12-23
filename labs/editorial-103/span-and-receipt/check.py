"""Test grouping on two fresh isolated nodes. No agent calls or notifications."""
from pathlib import Path
import json
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'forecast-and-limits'))
import trial

trial.DATA = {
    'chat-errors': ['A'] * 6,
    'active-receipts': ['R1', 'R2']
}


def sequence(send, run):
    send('GET', '')
    send('GET', '_license?filter_path=license.type,license.status')
    for name, original in trial.DATA.items():
        changed = list('ABCDEF') if name == 'chat-errors' else ['R1', 'R1']
        send('PUT', name, {'settings': {'number_of_replicas': 0, 'number_of_shards': 1},
                           'mappings': {'properties': {'event_key': {'type': 'keyword'}}}})
        for tag, keys in [('initial', original), ('change', changed), ('restore', original),
                          ('unknown', original[:-1] + [None])]:
            for i, key in enumerate(keys, 1):
                send('PUT', f'{name}/_doc/{i}', {'event_key': key} if key else {}, tag)
            send('POST', name + '/_refresh')
            query = f'FROM {name} | STATS n = COUNT(*) BY event_key'
            send('POST', '_query', {'query': query}, tag)


def verify(data, run):
    assert data['input'] == trial.DATA and data['run'] == run
    calls = iter(data['calls'])
    expected = iter([{'A': 6}, dict.fromkeys('ABCDEF', 1), {'A': 6}, {'A': 5, None: 1},
                     {'R1': 1, 'R2': 1}, {'R1': 2}, {'R1': 1, 'R2': 1}, {'R1': 1, None: 1}])

    def replay(method, route, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, route, body, tag] and row[4] in (200, 201)
        v = row[-1]
        if not route:
            assert v['version']['number'] == '9.6.0'
        elif route.startswith('_license'):
            assert v['license'] == {'type': 'trial', 'status': 'active'}
        elif route == '_query':
            assert not v['is_partial'] and [c['name'] for c in v['columns']] == ['n', 'event_key']
            counts = {key: n for n, key in v['values']}
            print(run, tag, counts, v['took'])
            assert len(counts) == len(v['values']) and counts == next(expected)
    sequence(replay, run)
    assert next(calls, None) is None and next(expected, None) is None


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B check.py [--capture]')
    trial.sequence = sequence
    for run in (1, 2):
        p = here / f'run{run}.json'
        if sys.argv[1:]:
            with p.open('x') as f:
                json.dump(trial.capture(run), f, indent=2)
                f.write('\n')
        verify(json.loads(p.read_text()), run)
