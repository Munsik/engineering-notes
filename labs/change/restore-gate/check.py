"""Check response semantics for the two isolated restore runs."""
import json
from pathlib import Path
import sys

if not __debug__:
    raise SystemExit('Run without -O')
root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('raw')
requests = []
for n in (1, 2):
    rows = [json.loads(line) for line in (root / f'run{n}.jsonl').read_text().splitlines()]
    by_step = {r['step']: r for r in rows}
    assert len(rows) == len(by_step) == 21
    requests.append([(r['method'], r['route'], r['body']) for r in rows])
    for r in rows:
        expected = {'source-doc': 201, 'new-doc': 201, 'without-template': 400}
        assert r['status'] == expected.get(r['step'], 200), r['step']

    def result(step):
        return by_step[step]['result']

    assert result('version')['version']['number'] == '9.6.0'
    assert result('license')['license']['type'] == 'basic'
    assert result('snapshot')['snapshot']['state'] == 'SUCCESS'
    assert result('restore')['snapshot']['shards'] == dict(total=1, successful=1, failed=0)
    for op in ('snapshot', 'restore'):
        assert by_step[op]['body']['include_global_state'] is False
    assert 'no matching index template' in result('without-template')['error']['reason']
    assert result('trial-template')['acknowledged']
    roll = result('with-template')
    assert roll['rolled_over'] and roll['shards_acknowledged']
    assert roll['old_index'] != roll['new_index'] == result('new-doc')['_index']
    assert by_step['new-doc']['body'] == by_step['source-doc']['body']
    for stage, count in [('restored', 1), ('blocked', 1), ('after', 2)]:
        stream, = result(stage + '-stream')['data_streams']
        assert stream['name'] == 'trial-events' and stream['generation'] == count
        assert [i['index_name'] for i in stream['indices']] == [roll['old_index'], roll['new_index']][:count]
        health = result(stage + '-health')
        assert health['status'] == 'green' and not health['timed_out']
        search = result(stage + '-docs')
        assert search['_shards']['failed'] == 0 and not search['timed_out']
        assert search['hits']['total'] == {'value': count, 'relation': 'eq'}
        hits = search['hits']['hits']
        assert sorted(h['_id'] for h in hits) == ['order-1', 'order-2'][:count]
        assert all(h['_source'] == by_step['source-doc']['body'] for h in hits)
        print(n, stage, stream['generation'], health['status'], len(hits))
    for name in (roll['old_index'], roll['new_index']):
        assert result('mapping')[name]['mappings']['properties']['amount']['type'] == 'keyword'
assert requests[0] == requests[1]
