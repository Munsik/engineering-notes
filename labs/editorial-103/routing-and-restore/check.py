"""Verify recorded calls offline, or capture two new trials with --capture."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ids-and-source'))
import trial

docker = trial.docker
trial.DATA = {'event': {'seq': 42}, 'orders': ['A', 'B'], 'delete': 'A', 'add': 'C'}


def with_repo(*args, **kw):
    if args[0] == 'run':
        args = (*args[:-1], '-e', 'path.repo=/usr/share/elasticsearch/data/backups', args[-1])
    return docker(*args, **kw)


def sequence(request, run):
    def view(name, tag):
        request('POST', name+'/_refresh')
        request('GET', name+'/_search?track_total_hits=true', None, tag)

    request('GET', '')
    for name in ('optional', 'required'):
        request('PUT', name, {'settings': {'number_of_shards': 4, 'number_of_replicas': 0},
                             'mappings': {'_routing': {'required': name == 'required'}}})
        for value in ('tenant-000', '42'):
            request('GET', name+'/_search_shards?routing='+value)
        path = name+'/_doc/42'
        routed = path+'?routing=tenant-000'
        request('PUT', routed, trial.DATA['event'])
        request('PUT', path, trial.DATA['event'])
        view(name, name)
        request('PUT', routed, trial.DATA['event'])
        view(name, name+'-retry')
    request('PUT', '_snapshot/local', {'type': 'fs', 'settings': {'location': 'test'}})
    request('PUT', 'orders', {'settings': {'number_of_replicas': 0}})
    for key in trial.DATA['orders']:
        request('PUT', 'orders/_doc/'+key, {'order': key})
    view('orders', 'before')
    snap = '_snapshot/local/start'
    request('PUT', snap+'?wait_for_completion=true', {'indices': 'orders', 'include_global_state': False})
    for name in ('orders', 'full', 'incomplete'):
        if name != 'orders':
            request('POST', snap+'/_restore?wait_for_completion=true', {
                'indices': 'orders', 'include_global_state': False,
                'rename_pattern': 'orders', 'rename_replacement': name})
            view(name, name+'-restored')
        if name != 'incomplete':
            request('DELETE', name+'/_doc/'+trial.DATA['delete'])
        key = trial.DATA['add']
        request('PUT', name+'/_doc/'+key, {'order': key})
        view(name, name)
    request('DELETE', 'incomplete/_doc/'+trial.DATA['delete'])
    view('incomplete', 'repaired')


def verify(data, run):
    expected = []
    sequence(lambda *a: expected.append(list(a)), run)
    assert data['run'] == run and data['input'] == trial.DATA
    assert data['calls'][0][-1]['version']['number'] == '9.6.0'
    shards = []
    for call, want in zip(data['calls'], expected, strict=True):
        method, route, body, tag, status, result = call
        assert call[:4] == want+[None]*(4-len(want))
        if method == 'PUT' and route == 'required/_doc/42':
            assert status == 400 and result['error']['type'] == 'routing_missing_exception'
            continue
        assert status in (200, 201), (route, status, result)
        assert not result.get('_shards', {}).get('failed') and not result.get('timed_out')
        if '_search_shards' in route:
            shards.append(result['shards'][0][0]['shard'])
        if 'snapshot' in result:
            assert result['snapshot']['shards']['failed'] == 0
            if method == 'PUT':
                assert result['snapshot']['state'] == 'SUCCESS'
        if tag:
            hits = result['hits']
            ids = sorted(h['_id'] for h in hits['hits'])
            assert hits['total'] == {'relation': 'eq', 'value': len(ids)}
            if tag.startswith(('optional', 'required')):
                count = 2 if tag.startswith('optional') and shards[-1] != shards[-2] else 1
                assert ids == ['42']*count
                assert all(h['_source'] == {'seq': 42} for h in hits['hits'])
                print(run, tag, shards[-2:], ids)
            else:
                target = 'AB' if tag.endswith('-restored') or tag == 'before' else (
                    'ABC' if tag == 'incomplete' else 'BC')
                assert ids == list(target)
                assert all(h['_source'] == {'order': h['_id']} for h in hits['hits'])
                print(run, tag, ids)


trial.docker = with_repo
if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--capture']):
        raise SystemExit(__doc__)
    trial.sequence = sequence
    for run in (1,2):
        path = HERE / f'run{run}.json'
        if sys.argv[1:]:
            with path.open('x') as out:
                json.dump(trial.capture(run),out,ensure_ascii=False,indent=2)
                out.write('\n')
        verify(json.loads(path.read_text()),run)
