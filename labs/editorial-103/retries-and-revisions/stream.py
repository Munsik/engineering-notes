"""Replay one immutable record across a regular data stream rollover."""
from check import HERE, trial, sys, json

trial.DATA = {'@timestamp': '2026-10-01T00:00:00Z', 'order': 'A'}


def sequence(request, run):
    request('GET', '')
    request('PUT', '_index_template/audit-orders', {
        'index_patterns': ['audit-orders-*'], 'data_stream': {},
        'template': {'settings': {'number_of_replicas': 0}}})
    request('PUT', '_data_stream/audit-orders-test')
    request('PUT', 'source/_doc/A?refresh=true', trial.DATA)
    for tag in ('initial', 'before', 'after'):
        if tag == 'after':
            request('POST', 'audit-orders-test/_rollover', {})
        request('POST', '_reindex?refresh=true', {
            'source': {'index': 'source'}, 'conflicts': 'proceed',
            'dest': {'index': 'audit-orders-test', 'op_type': 'create'}}, tag)
        request('GET', 'audit-orders-test/_search', None, tag)


def verify(data, run):
    expected = []
    sequence(lambda *a: expected.append(list(a)), run)
    assert data['run'] == run and data['input'] == trial.DATA
    assert data['calls'][0][-1]['version']['number'] == '9.6.0'
    for call, want in zip(data['calls'], expected, strict=True):
        method, route, body, tag, status, response = call
        assert call[:4] == want+[None]*(4-len(want)) and status in (200, 201)
        assert not response.get('_shards', {}).get('failed') and not response.get('timed_out')
        if route.endswith('_rollover'):
            assert response['rolled_over']
            indices = {response['old_index'], response['new_index']}
        if tag and method == 'POST':
            assert not response['failures']
            pair = (response['created'], response['version_conflicts'])
            assert pair == ((0, 1) if tag == 'before' else (1, 0))
        elif tag:
            hits = response['hits']
            n = 2 if tag == 'after' else 1
            assert hits['total'] == {'relation': 'eq', 'value': n}
            assert len(hits['hits']) == n
            assert all(h['_id'] == 'A' and h['_source'] == trial.DATA for h in hits['hits'])
            if n == 2:
                assert {h['_index'] for h in hits['hits']} == indices and len(indices) == 2
            print(run, tag, pair, n)


if __name__ == '__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--capture']):
        raise SystemExit(__doc__)
    trial.sequence = sequence
    for run in (1,2):
        path = HERE / f'stream{run}.json'
        if sys.argv[1:]:
            with path.open('x') as out:
                json.dump(trial.capture(run),out,ensure_ascii=False,indent=2)
                out.write('\n')
        verify(json.loads(path.read_text()),run)
