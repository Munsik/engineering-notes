"""Compare business records after replay on two fresh nodes."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'ids-and-source'))
import trial

trial.DATA = {'orders': {'A': 'paid', 'B': 'paid'}, 'events': ['a', 'b', 'b']}


def sequence(request, run):
    request('GET', '')
    for index in ('past', 'overwrite', 'preserve', 'single', 'scoped'):
        request('PUT', index, {'settings': {'number_of_replicas': 0}})
    for key, value in trial.DATA['orders'].items():
        request('PUT', 'past/_doc/' + key, {'state': value})
    request('POST', 'past/_refresh')
    for index in ('overwrite', 'preserve'):
        request('PUT', index + '/_doc/A?refresh=true', {'state': 'canceled'})
        dest = {'index': index}
        if index == 'preserve':
            dest['op_type'] = 'create'
        request('POST', '_reindex?refresh=true', {
            'source': {'index': 'past'}, 'dest': dest, 'conflicts': 'proceed'}, index)
    for index in ('single', 'scoped'):
        for batch in trial.DATA['events']:
            key = '42' if index == 'single' else batch + '-42'
            request('PUT', index + '/_doc/' + key, {'batch': batch, 'seq': 42})
        request('POST', index + '/_refresh')
    for index in ('overwrite', 'preserve', 'single', 'scoped'):
        request('GET', index + '/_search?track_total_hits=true', None, index)


def verify(data, run):
    expected = []
    sequence(lambda *a: expected.append(list(a)), run)
    assert data['run'] == run and data['input'] == trial.DATA
    assert data['calls'][0][-1]['version']['number'] == '9.6.0'
    orders = {'A': {'state': 'canceled'}, 'B': {'state': 'paid'}}
    events = {x+'-42': {'batch': x, 'seq': 42} for x in ('a', 'b')}
    for call, want in zip(data['calls'], expected, strict=True):
        method, route, body, tag, status, response = call
        assert call[:4] == want+[None]*(4-len(want)) and status in (200, 201)
        assert not response.get('_shards', {}).get('failed') and not response.get('timed_out')
        if tag and method == 'POST':
            assert not response['failures']
            values = [response[k] for k in ('created', 'updated', 'version_conflicts')]
            assert values == ([1, 1, 0] if tag == 'overwrite' else [1, 0, 1])
            print(run, tag, values)
        elif tag:
            hits = response['hits']
            rows = {h['_id']: h['_source'] for h in hits['hits']}
            assert hits['total'] == {'relation': 'eq', 'value': len(rows)}
            assert rows == {'overwrite': dict(orders, A={'state': 'paid'}), 'preserve': orders,
                            'single': {'42': events['b-42']}, 'scoped': events}[tag]
            print(run, tag, sorted(rows.items()))


trial.sequence = sequence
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
