"""Check the empty aggregate and alert predicate independently."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'field-visibility'))
import trial


def sequence(call):
    call('GET', '')
    call('GET', '_license?filter_path=license.type,license.status')
    settings = dict(number_of_shards=1, number_of_replicas=0)
    call('PUT', 'judgments', {'settings': settings, 'mappings': {'properties': {
        'judge_run_id': {'type': 'keyword'}, 'verdict': {'type': 'keyword'}}}})
    for i in range(5):
        call('PUT', f'judgments/_doc/{i}', {'judge_run_id': 'current',
                                          'verdict': 'correct' if i < 4 else 'incorrect'})
    call('POST', 'judgments/_refresh')
    for key in ('stale', 'current'):
        call('POST', '_query', {'query': f'FROM judgments | WHERE judge_run_id == "{key}" '
             '| STATS m = COUNT(*), ok = SUM(CASE(verdict == "correct", 1, 0)) '
             '| EVAL attribution = CASE(m == 0, null, ROUND(TO_DOUBLE(ok) / m, 3)) '
             '| KEEP m, attribution'})
    call('PUT', 'scores', {'settings': settings, 'mappings': {'properties': {
        'correctness': {'type': 'double'}, 'attribution': {'type': 'double'}}}})
    for score in (None, 0.8):
        call('PUT', 'scores/_doc/1?refresh=true', {'correctness': 0.9, 'attribution': score})
        for extra in ('', ' OR attribution IS NULL'):
            call('POST', '_query', {'query': 'FROM scores | WHERE correctness < 0.9 OR attribution < 0.8'
                                    + extra + ' | KEEP correctness, attribution'})


def verify(doc):
    rows = iter(doc['calls'])
    results = []

    def inspect(method, path, body=None):
        m, p, b, _, code, obj = next(rows)
        assert (method, path, body) == (m, p, b) and code in (200, 201)
        if not p:
            assert obj['version']['number'] == '9.6.0'
        if p.startswith('_license'):
            assert obj['license'] == {'type': 'basic', 'status': 'active'}
        if path == '_query':
            assert not obj.get('is_partial', False)
            results.append(obj['values'])

    sequence(inspect)
    assert next(rows, None) is None
    print(doc['run'], results)
    assert results == [[[0, None]], [[5, 0.8]], [], [[0.9, None]], [], []]
    return results


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    trial.sequence = sequence
    docs = []
    for n in (1, 2):
        path = HERE / f'grade{n}.json'
        if sys.argv[1:] == ['--capture']:
            if path.exists():
                raise FileExistsError(path)
            data = trial.capture(n)
            with path.open('x') as out:
                json.dump(data, out, indent=2)
                out.write('\n')
            print(n, 'saved', flush=True)
        docs.append(json.loads(path.read_text()))
    a, b = docs
    assert a['calls'][0][-1]['cluster_uuid'] != b['calls'][0][-1]['cluster_uuid']
    assert verify(a) == verify(b)
