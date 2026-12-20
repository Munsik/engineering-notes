"""Check inputs, settings, complete results and the ordering counterexample offline."""
from trial import COUNT, DEFAULT, MAXIMUM, documents, sequence


def verify(record, run):
    expected = []
    sequence(lambda m, u, b=None: expected.append((m, u, b)), run)
    assert record['run'] == run
    assert len(expected) == len(record['calls']) == 17
    assert len(documents().splitlines()) == 2 * COUNT
    results = []
    for given, (m, u, body, tag, status, response) in zip(expected, record['calls']):
        assert given == (m, u, body) and status == 200 and tag is None
        results.append(response)
    assert results[0]['version']['number'] == '9.6.0'
    assert results[1]['shards_acknowledged'] and not results[2]['errors']
    assert results[3]['count'] == COUNT == 10003 and not results[3]['_shards']['failed']
    initial = results[4]['defaults']
    assert [int(initial[k]) for k in (DEFAULT, MAXIMUM)] == [1000, 10000]
    assert not results[4].get('persistent')
    assert all(results[i]['acknowledged'] for i in (9, 13))
    assert results[10]['persistent'] == {MAXIMUM:'10003'}
    assert results[14]['persistent'] == {MAXIMUM:'10003', DEFAULT:'17'}
    for i, n in [(5,1000), (6,10000), (11,10003), (12,1000), (15,17), (16,20)]:
        row = results[i]
        assert row['is_partial'] is False
        assert row['columns'] == [{'name':'n','type':'integer'}]
        assert 'values' not in row and row['values_range'] == [0,n,1]
    for i, count in [(7,COUNT), (8,5)]:
        assert results[i]['is_partial'] is False
        assert results[i]['columns'] == [{'name':'total','type':'long'}]
        assert results[i]['values'] == [[count]]
    print('run',run,'input',results[3]['count'],'rows',
          [results[i]['values_range'][1] for i in (5,6,11,12,15,16)],
          'counts', [results[i]['values'][0][0] for i in (7,8)])
