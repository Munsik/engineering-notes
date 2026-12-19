"""Check the request sequence and compare raw observations to independent expectations."""
from collections import Counter

from trial import SCOPE, sequence


def verify(record, run):
    assert __debug__ and run in (1, 2) and record['run'] == run
    expected = []
    sequence(lambda method, route, body=None, tag=None:
             expected.append([method, route, body, tag]), run)
    calls, events = record['calls'], record['events']
    assert [c[:4] for c in calls] == expected and len(calls) == 23
    assert calls[0][-1]['version']['number'] == '9.6.0'
    assert calls[1][-1]['license']['type'] == 'trial'
    assert len(events) == 10
    ids = set()
    rows = []
    for method, route, body, tag, status, result in calls:
        assert status == (201 if '/_doc/' in route else 200)
        if route == '_cluster/settings':
            assert result['acknowledged']
            key, value = next(iter(body['persistent'].items()))
            observed = result['persistent']
            for part in key.split('.'):
                observed = observed[part]
            assert observed == str(value).lower()
        elif route == SCOPE:
            assert result['shards_acknowledged']
        elif '/_doc/' in route:
            assert result['result'] == 'created' and result['_id'] == str(len(rows))
            rows.append((int(body['@timestamp'][14:16]), body['stream'], body['call_id']))
        elif route.endswith('/_refresh'):
            assert result['_shards']['successful'] == 1 and not result['_shards']['failed']
        elif route == '_query':
            assert result['is_partial'] is False
            end = 3 if '00:03:00Z' in body['query'] else 4
            counts = Counter((s, k) for minute, s, k in rows if 0 <= minute < end)
            by_id = [[counts['a', k], counts['b', k], k] for k in 'xyz']
            assert by_id == [[1, 2, 'x'], [1, int(end == 4), 'y'], [1, 1, 'z']]
            columns = [x['name'] for x in result['columns']]
            if 'BY call_id' in body['query']:
                assert columns == ['a', 'b', 'call_id'] and result['values'] == by_id
            else:
                assert columns == ['n', 'stream'] and result['values'] == [[3, 'a'], [end, 'b']]
        elif tag:
            grants = [e for e in events if e.get('opaque_id') == tag]
            key, = {e['request.id'] for e in grants}
            assert key and key not in ids
            ids.add(key)
            assert all(e['event.action'] == 'access_granted' and e['user.name'] == 'elastic'
                       for e in grants)
            if tag.startswith('search-'):
                assert len(grants) == 2 and all(e['indices'] == [SCOPE] for e in grants)
                assert sorted(e['action'] for e in grants) == [
                    'indices:data/read/search', 'indices:data/read/search[phase/query]']
                hits = result['hits']
                assert not result['timed_out'] and not result['_shards']['failed']
                target = ['0'] if tag == 'search-0' else []
                assert hits['total'] == {'value': len(target), 'relation': 'eq'}
                assert [x['_id'] for x in hits['hits']] == target
            else:
                assert result['role']['created'] and len(grants) == 1
                event, = [e for e in events if e['request.id'] == key and e['event.action'] == 'put_role']
                assert event['put']['role']['name'] == tag
                assert event['event.type'] == 'security_config_change'
                if tag == 'audit-case-true':
                    assert event['user.name'] == 'elastic'
                else:
                    assert 'user.name' not in event
    assert len(ids) == 5 and len(rows) == 7
    print(f'run {run}: 23 responses, 10 audit events, 5 request IDs, 2 time windows verified')
    return ids
