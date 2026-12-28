"""Capture or verify two independent runs. Use python3 -B check.py [--capture]."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ids-and-source'))
import trial

original = trial.sequence


def sequence(request, run):
    original(request, run)
    fields = {k: {'type': 'keyword', 'synthetic_source_keep': 'all'} for k in trial.DATA}
    request('PUT', 'both', {'settings': {'number_of_replicas': 0, 'index.mapping.source.mode': 'synthetic'},
                            'mappings': {'properties': fields}})
    request('PUT', 'both/_doc/1?refresh=true', trial.DATA)
    request('GET', 'both/_doc/1')
    for index, ids in [('normal', range(1, 11)), ('gap', [2,3,4,4,4,5,6,7,8,9])]:
        request('PUT', index, {'settings': {'number_of_replicas': 0},
                               'mappings': {'properties': {'seq': {'type': 'long'}}}})
        query = {'query': f'FROM {index} | STATS copies = COUNT(*) BY seq | SORT seq'}
        for i, seq in enumerate(ids):
            request('PUT', f'{index}/_doc/d{i}', {'seq': seq})
        request('POST', index+'/_refresh')
        request('POST', '_query', query, index)
    for phase in ['fill','retry']:
        for seq in (1,10):
            request('PUT', f'gap/_doc/r{seq}', {'seq': seq})
        request('POST', 'gap/_refresh')
        request('POST', '_query', query, phase)
    for doc in ['d3','d4']:
        request('DELETE', 'gap/_doc/'+doc)
    request('POST', 'gap/_refresh')
    request('POST', '_query', query, 'clean')


def verify(data, run):
    expected = []
    sequence(lambda *a: expected.append(list(a)), run)
    assert data['run'] == run and data['input'] == trial.DATA
    assert data['calls'][0][-1]['version']['number'] == '9.6.0'
    clean = {n:1 for n in range(1,11)}
    counts = {'normal':clean, 'gap':{n:3 if n==4 else 1 for n in range(2,10)},
              'fill':dict(clean), 'retry':dict(clean), 'clean':clean}
    counts['fill'][4] = counts['retry'][4] = 3
    first = {'stored':'bb', 'plain':'aa', 'selective':'ba', 'both':'bb'}
    for call, want in zip(data['calls'], expected, strict=True):
        method, route, body, tag, status, response = call
        assert call[:4] == want+[None]*(4-len(want)) and status in (200,201)
        assert not response.get('_shards',{}).get('failed')
        if method=='GET' and route:
            source = response['_source']
            assert all(set(source[k])=={'a','b'} for k in ('route','tags'))
            result = ''.join(source[k][0] for k in ('route','tags'))
            assert first.pop(response['_index']) == result
            print(run, route, result)
        if tag:
            assert not response.get('is_partial')
            assert [c['name'] for c in response['columns']] == ['copies','seq']
            assert response['values'] == [[v,k] for k,v in counts.pop(tag).items()]
            print(run,tag,len(response['values']),sum(v for v,k in response['values']))
    assert not counts and not first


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
