"""Offline replay by default. Capture only on fresh, network-isolated containers."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / 'forecast-and-limits'))
import trial

docker = trial.docker
trial.DATA = {'changes': [{'revision': 2, 'state': 'paid'}, {'revision': 3, 'state': 'canceled'}],
              'slots': [None, 'b', 'c']}


def with_repo(*args, **kw):
    if args[0] == 'run':
        args = (*args[:-1], '-e', 'path.repo=/usr/share/elasticsearch/data/backups', args[-1])
    return docker(*args, **kw)


def sequence(send, run):
    send('GET', '')
    send('GET', '_license?filter_path=license.type,license.status')
    send('PUT', '_snapshot/local', {'type': 'fs', 'settings': {'location': 'test'}})
    settings = {'number_of_shards': 1, 'number_of_replicas': 0}
    send('PUT', 'orders', {'settings': settings})
    send('PUT', 'orders/_doc/A?refresh=true', {'revision': 1, 'state': 'open'})
    snap = '_snapshot/local/start'
    send('PUT', snap+'?wait_for_completion=true', {'indices': 'orders', 'include_global_state': False})
    for index, order in [('ordered', [0, 1]), ('late', [1, 0])]:
        send('POST', snap+'/_restore?wait_for_completion=true',
             {'indices': 'orders', 'include_global_state': False,
              'rename_pattern': 'orders', 'rename_replacement': index})
        path = index+'/_doc/A'
        send('GET', path, None, index+'-start')
        for i in order:
            send('PUT', path, trial.DATA['changes'][i])
        send('GET', path, None, index)
        if index == 'late':
            send('PUT', path, trial.DATA['changes'][1])
            send('GET', path, None, 'repair')
    for index in ('stored', 'synthetic', 'kept'):
        field = {'type': 'keyword'}
        opts = dict(settings)
        if index != 'stored':
            opts['index.mapping.source.mode'] = 'synthetic'
        if index == 'kept':
            field['synthetic_source_keep'] = 'all'
        send('PUT', index, {'settings': opts, 'mappings': {'properties': {'slots': field}}})
        send('PUT', index+'/_doc/A?refresh=true', {'slots': trial.DATA['slots']})
        send('GET', index+'/_doc/A', None, index)


def verify(data, run):
    assert data['input'] == trial.DATA and data['run'] == run
    calls = iter(data['calls'])
    result = {}

    def replay(method, path, body=None, tag=None):
        row = next(calls)
        assert row[:4] == [method, path, body, tag] and row[4] in (200, 201), path
        v = row[5]
        assert not v.get('_shards', {}).get('failed')
        if not path:
            assert v['version']['number'] == '9.6.0'
        if path.startswith('_license'):
            assert v['license'] == {'type': 'trial', 'status': 'active'}
        if 'snapshot' in v:
            assert v['snapshot']['shards']['failed'] == 0
            if method == 'PUT':
                assert v['snapshot']['state'] == 'SUCCESS'
        if tag:
            assert v['found'] and v['_id'] == 'A'
            result[tag] = v['_source']

    sequence(replay, run)
    assert next(calls, None) is None
    print(run, result, flush=True)
    assert result['ordered-start'] == result['late-start'] == dict(revision=1, state='open')
    assert result['ordered'] == result['repair'] == dict(revision=3, state='canceled')
    assert result['late'] == dict(revision=2, state='paid')
    assert result['stored'] == result['kept'] == {'slots': [None, 'b', 'c']}
    assert result['synthetic'] == {'slots': ['b', 'c']}
    return result


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([], ['--capture']):
        raise SystemExit('python3 -B check.py [--capture]')
    trial.docker = with_repo
    trial.sequence = sequence
    observed = []
    for run in (1, 2):
        p = root / f'run{run}.json'
        if sys.argv[1:]:
            raw = trial.capture(run)
            with p.open('x') as f:
                print(json.dumps(raw, indent=2), file=f)
        observed.append(verify(json.loads(p.read_text()), run))
    assert observed[0] == observed[1]
