"""Recompute the original sequence multiplicities before checking the new paired trials."""
import base64
from collections import Counter
import json
from pathlib import Path
import zlib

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
