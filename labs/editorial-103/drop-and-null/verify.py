"""Check saved measurements only."""
import json
from pathlib import Path

for path in ('run1', 'run2'):
    rows = [json.loads(line) for line in (Path(__file__).parent / path / 'responses.jsonl').read_text().splitlines()]
    assert rows[0][3]['version']['number'] == '9.6.0'
    assert rows[2][3]['license'] == {'status': 'active', 'type': 'basic'}
    for n, expected in [(6, [('a', 201, 'created'), ('b', 200, 'noop')]), (8, [('b', 201, 'created')])]:
        item = rows[n-1]
        assert item[2] == '200' and item[3]['errors'] is False
        assert [(d['_id'], d['status'], d['result']) for d in (i['create'] for i in item[3]['items'])] == expected
    for n, expected in [(7, ['a']), (9, ['a', 'b']), (16, ['a', 'c', 'd'])]:
        result = rows[n-1][3]
        assert not result['timed_out'] and result['_shards']['failed'] == 0
        assert sorted(t['_id'] for t in result['hits']['hits']) == expected
    for n, expected in [(17, [['a']]), (18, [['a'], ['c'], ['d']])]:
        result = rows[n-1][3]
        assert result['values'] == expected and not result.get('is_partial', False)
    print(path, 'matched')
