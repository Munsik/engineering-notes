"""Compare a default search page with explicit size and restored default."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'forecast-and-limits'))
import trial

DATA = [dict(doc_id='policy', section=i, exception=(i == 11)) for i in range(1, 12)]


def sequence(request, run):
    assert request('GET', '')['version']['number'] == '9.6.0'
    assert request('GET', '_license')['license']['type'] == 'trial'
    fields = dict(doc_id=dict(type='keyword'), section=dict(type='integer'),
                  exception=dict(type='boolean'))
    request('PUT', 'sections', {'mappings': {'properties': fields}})
    bulk = ''.join(json.dumps({'index': {'_id': str(r['section'])}}) + '\n'
                   + json.dumps(r) + '\n' for r in DATA)
    assert not request('POST', 'sections/_bulk?refresh=true', bulk)['errors']
    for size in (None, 11, None):
        q = {'query': {'term': {'doc_id': 'policy'}}, 'sort': ['section']}
        if size is not None:
            q['size'] = size
        result = request('POST', 'sections/_search', q)
        assert not result['timed_out'] and not result['_shards']['failed']
        hits = result['hits']
        assert hits['total'] == {'value': 11, 'relation': 'eq'}
        rows = [r['_source'] for r in hits['hits']]
        assert rows == DATA[:size or 10]
        print(run, size, len(rows), [r['section'] for r in rows if r['exception']])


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
