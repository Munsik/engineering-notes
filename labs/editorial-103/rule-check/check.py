import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    call('GET', '_nodes/plugins?filter_path=nodes.*.plugins.name,nodes.*.plugins.version')
    route = '_synonyms/syn-validate'
    call('PUT', route, {'synonyms_set': [{'id': 'laptop', 'synonyms': '노트북, 랩탑'}]})
    call('PUT', 'syn-validator', json.loads((HERE / 'index.json').read_text()))
    call('GET', '_cluster/health/syn-validator?wait_for_status=green&timeout=30s')
    call('PUT', 'syn-validator/_doc/test-1?refresh=true', {'title': '무선이어폰'})

    def search():
        call('GET', 'syn-validator/_search?request_cache=false',
             {'query': {'match': {'title': {'query': '블루투스이어폰', 'operator': 'and'}}}})

    for key, terms in [('cand-1', '그리고, 그러나'), ('cand-2', '무선이어폰, 블루투스이어폰')]:
        call('PUT', route + '/' + key, {'synonyms': terms})
        call('GET', route)
        if key == 'cand-2':
            search()
        call('DELETE', route + '/' + key)
        call('GET', route)
        search()


def check(doc):
    rows = iter(doc['calls'])
    failures, rules, matches = [], [], []

    def inspect(method, route, body=None):
        m, r, b, _, status, result = next(rows)
        assert (m, r, b) == (method, route, body) and status in (200, 201)
        if not route:
            assert result['version']['number'] == '9.6.0'
        if '_license' in route:
            assert result['license'] == {'type': 'basic', 'status': 'active'}
        if '_cluster/health' in route:
            assert result['status'] == 'green' and not result['timed_out']
        if '/cand-' in route:
            reload = result['reload_analyzers_details']
            failures.append(reload['_shards']['failed'])
            if not failures[-1]:
                assert any(x['index'] == 'syn-validator' and 'ko_search' in x['reloaded_analyzers']
                           and x['reloaded_node_ids'] for x in reload['reload_details'])
        if route == '_synonyms/syn-validate' and method == 'GET':
            rules.append(sorted(x['id'] for x in result['synonyms_set']))
        if '_search?' in route:
            assert not result['timed_out'] and not result['_shards']['failed']
            matches.append([x['_id'] for x in result['hits']['hits']])

    sequence(inspect)
    print(doc['run'], failures, rules, matches)
    assert next(rows, None) is None
    assert failures == [1, 0, 0, 0]
    assert rules == [['cand-1', 'laptop'], ['laptop'], ['cand-2', 'laptop'], ['laptop']]
    assert matches == [[], ['test-1'], []]
    return failures, rules, matches


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    trial.sequence = sequence
    trials = []
    for run in (1, 2):
        path = HERE / f'run{run}.json'
        if sys.argv[1:] == ['--capture']:
            with path.open('x') as f:
                json.dump(trial.capture(run), f, ensure_ascii=False, indent=2)
                f.write('\n')
            print(run, 'saved', flush=True)
        trials.append(json.loads(path.read_text()))
    assert trials[0]['calls'][0][-1]['cluster_uuid'] != trials[1]['calls'][0][-1]['cluster_uuid']
    assert check(trials[0]) == check(trials[1])
