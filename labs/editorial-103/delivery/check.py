"""Recompute the original sequence multiplicities before checking the new paired trials."""
import base64
from collections import Counter
import json
from pathlib import Path
import zlib

from ledgers import verify_archive

if not __debug__:
    raise SystemExit('Enable assertions')

here = Path(__file__).resolve().parent
old = here.parents[1] / 'replay/results'
for run in (1, 2):
    for mode in ('pair', 'stop', 'direct'):
        for rate in (500, 8000):
            name = f'udp-{run}-{mode}-{rate}'
            raw = json.loads((old / (name+'.json')).read_text())
            assert raw['tag'] == name and raw['sent']['errors'] == []
            n = raw['sent']['n']
            assert n == 8 * rate
            seq = Counter(json.loads(zlib.decompress(base64.b64decode(raw['ids']))))
            assert set(seq) <= set(range(n))
            assert raw['stored'] == sum(seq.values()) == raw['samples'][-1][1]
            assert raw['distinct'] == len(seq)
            assert max(seq.values()) <= 2
            duplicates = sorted(k for k, v in seq.items() if v == 2)
            if rate == 500:
                assert len(seq) == 4000
                assert duplicates == (list(range(1950, 2080)) if name == 'udp-2-stop-500' else [])
                if mode == 'stop':
                    stats = raw['samples'][-1][2]
                    assert stats['in']['received_events_total'] == stats['out']['acked'] == n
                    assert stats['out']['failed'] == 130 * run
                    assert stats['out']['total'] == 4000 + 130 * run
            else:
                assert len(duplicates) == (1600 if mode == 'stop' else 0)
            print(name, 'missing', n - len(seq), 'seen twice', len(duplicates))
    for mode in ('pair', 'stop'):
        tag = f'{mode}-{run}'
        new = json.loads((here / (tag+'.json')).read_text())
        assert new['index'] == 'delivery-' + tag
        assert new['sent'] == new['count'] == new['unique_doc_ids'] == new['unique_messages'] == 4000
        assert new['missing'] == [] and new['repeated'] == {}
        assert set(new['paths']) == {'u1', 'u2'} and sum(new['paths'].values()) == 4000
        if mode == 'stop':
            assert new['exit_code'] == 0 and new['stop_duration'] < 25
        else:
            assert 'stop_duration' not in new
        failed = 130 if mode == 'stop' else 0
        assert len(new['samples']) >= 14
        assert all(x[1:] == [4000,4000,4000,0,failed,4000+failed] for x in new['samples'][-5:])
        print(tag, 'output total', new['samples'][-1][-1], 'stored', new['count'])

for folder, expected in [('recorded',4),('stops',6),('ack',6)]:
    report = json.loads((here / folder / 'ledgers.json').read_text())
    assert len(report) == expected
    for name, counts in sorted(report.items()):
        trial = json.loads((here / folder / (name+'.json')).read_text())
        assert trial['index'] == 'delivery-'+name
        assert trial['sent'] == counts['input_rows'] == trial['unique_messages'] == counts['distinct_messages'] == 4000
        assert trial['count'] == counts['stored_rows'] == trial['unique_doc_ids']
        assert trial['missing'] == []
        assert sum(trial['paths'].values()) == trial['count']
        retry = name.split('-')[0] in ('delay','stable','stop')
        assert trial['samples'][-1][1:] == [trial['count'],4000,4000,0,130 if retry else 0,4130 if retry else 4000]
        extra = 130 if name.startswith('delay-') else 0
        assert trial['count'] == 4000 + extra
        assert counts['both_paths'] == counts['same_timestamp'] == counts['repeated_keys'] == extra
        assert set(trial['repeated']) == set(map(str, range(extra)))
        doc_ids = set()
        for events in trial['repeated'].values():
            assert len(events)==2 and {e[2] for e in events} == {'u1','u2'}
            assert len({e[3] for e in events}) == 1 and len({e[1] for e in events}) == 2
            doc_ids.update(e[0] for e in events)
        assert len(doc_ids) == 2*extra
        if folder=='ack':
            assert trial['reply'][0][0] == '324100000082'
            assert trial['connections'] == (['u1','u2'] if retry else ['u1'])
            for node,num in zip(('u1','u2'),(130,4000) if retry else (4000,0)):
                assert [x-y for x,y in zip(trial['after_'+node],trial['before_'+node])] == [num,num]
        if name.startswith('stop-'):
            assert trial['exit_code']==0
        if folder=='stops':
            assert trial['stop_after_seconds'] in (2,2.08,2.16)
        print(folder, name, trial['count'], 'documents', extra, 'repeats')

verify_archive()
