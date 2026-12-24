"""Check filter counts and RRF ranks in two independent runs."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'forecast-and-limits'))
import trial

DATA = dict(left=['A', 'B'] + [f'L{i}' for i in range(3, 12)],
            right=[f'R{i}' for i in range(1, 10)] + ['B', 'A'],
            weights=[[1, 9], [9, 1], [1, 9]])


def sequence(request, run):
    assert request('GET', '?filter_path=version.number')['version']['number'] == '9.6.0'
    assert request('GET', '_license?filter_path=license.type,license.status')['license'] == dict(type='trial', status='active')

    def bulk(index, docs):
        payload = ''.join(json.dumps(dict(index=dict(_id=i))) + '\n' + json.dumps(d) + '\n'
                          for i, d in docs.items())
        assert not request('POST', index + '/_bulk?refresh=true&filter_path=errors', payload)['errors']

    def search(index, body):
        out = request('POST', index + '/_search', body)
        assert not out['timed_out'] and not out['_shards']['failed']
        return out

    request('PUT', 'outcomes', {'mappings': {'properties': {'event.outcome': {'type': 'keyword'}}}})
    aggs = {key: {'filter': {'term': {'event.outcome': value}}}
            for key, value in [('error_count', 'failure'), ('success_count', 'success')]}
    aggs['error_count']['aggs'] = {'actual_error_count': {'value_count': {'field': 'event.outcome'}}}
    aggs['failed_transaction_rate'] = {'bucket_script': {
        'buckets_path': {'failure_count': 'error_count>_count', 'success_count': 'success_count>_count'},
        'script': 'if ((params.failure_count + params.success_count)==0){return 0;}else{return 100 * (params.failure_count/(params.failure_count + params.success_count));}'}}
    for weights, expected in zip(DATA['weights'], [10, 90, 10]):
        bulk('outcomes', {k: {'event.outcome': k, '_doc_count': v}
                          for k, v in zip(['failure', 'success'], weights)})
        result = search('outcomes', {'size': 0, 'aggs': {'all': {
            'filters': {'filters': [{'match_all': {}}]}, 'aggs': aggs}}})
        row = result['aggregations']['all']['buckets'][0]
        pair = [row[k]['doc_count'] for k in ('error_count', 'success_count')]
        raw = row['error_count']['actual_error_count']['value']
        rate = row['failed_transaction_rate']['value']
        print(run, pair, raw, rate, flush=True)
        assert pair == weights and raw == 1 and rate == expected

    request('PUT', 'ranks', {'settings': {'number_of_shards': 1}})
    docs = {}
    children = []
    for side in ['left', 'right']:
        for i, key in enumerate(DATA[side]):
            docs.setdefault(key, {})[side] = 11 - i
        query = {'script_score': {'query': {'exists': {'field': side}},
                                  'script': {'source': "doc['" + side + "'].value"}}}
        children.append({'standard': {'query': query}})
    bulk('ranks', docs)
    for side, child in zip(['left','right'], children):
        rows = search('ranks', dict(size=11, **child['standard']))['hits']['hits']
        assert [x['_id'] for x in rows] == DATA[side]
    for window in [None, 10, 11, 10]:
        rrf = dict(retrievers=children, rank_constant=60)
        if window is not None:
            rrf['rank_window_size'] = window
        out = search('ranks', dict(size=2, retriever=dict(rrf=rrf)))
        ids = [r['_id'] for r in out['hits']['hits']]
        print(run, window, ids, flush=True)
        if window is not None:
            assert ids[0] == ('A' if window == 11 else 'B')


def main():
    trial.sequence = sequence
    trial.DATA = DATA
    for run in (1, 2):
        path = Path(__file__).with_name(f'es{run}.json')
        if sys.argv[1:] == ['--capture']:
            with path.open('x') as out:
                json.dump(trial.capture(run), out, indent=2)
                out.write('\n')
        elif len(sys.argv) == 1:
            raw = json.loads(path.read_text())
            assert raw['run'] == run and raw['input'] == DATA
            calls = iter(raw['calls'])

            def replay(method, route, body=None):
                call = next(calls)
                assert call[:5] == [method, route, body, None, 200]
                return call[5]

            sequence(replay, run)
            assert next(calls, None) is None
        else:
            raise SystemExit('use --capture or no arguments')


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Assertions required')
    main()
