"""Recheck raw responses and replay the two storage decisions offline."""
from pathlib import Path
import re
import json
import trial

here = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError('Enable assertions')

for n, cpu in enumerate(((38.7, 33.9), (29.3, 32.0)), 1):
    trial.verify(json.loads((here / f'run{n}.json').read_text()), n)
    udp = json.loads((here / f'udp{n}.json').read_text())
    for case, fail, missing in zip(udp['cases'], [None, 2, 4], [[], [4], [2]], strict=True):
        sent = [i for i in range(1, 6) if i != fail]
        summary = case['summary']
        assert case['fail'] == fail and case['success'] == sent
        assert [summary[k] for k in ('first_seq', 'last_seq', 'sent', 'send_errors')] == [
            1, 5, len(sent), 5-len(sent)]
        assert [[i, e] for i, size, e in case['errors']] == ([[fail, 90]] if fail else [])
        assert all(size > 65507 for _, size, _ in case['errors'])
        assert [int(re.search(r' seq=(\d+) ', p)[1]) for p in case['packets']] == sent
        m = case['model']
        assert m['stored'] == ([1, 3, 5, 5] if fail else sent)
        assert sorted(set(sent)-set(m['stored'])) == m['missing'] == missing
        assert m['retried'] == m['stored'] + missing and len(m['retried']) == 5
        assert sorted(set(m['retried'])) == m['unique'] == sent
        print(n, 'failed', fail, 'missing', missing, 'extra', len(m['retried'])-len(sent))
    path = here.parents[1] / 'data/storage-footprint/results/9.6.0' / f'raw_run{n}.jsonl'
    rows = [r for r in map(json.loads, path.read_text().splitlines())
            if r['dataset'] == 'hicard' and r['config'] in ('std', 'logsdb')]
    a, b = sorted(rows, key=lambda r: r['config'], reverse=True)
    assert a['docs'] == b['docs'] == 300000 and a['run'] == b['run'] == n
    assert (a['es_cpu_ms_per_1k_docs'], b['es_cpu_ms_per_1k_docs']) == cpu
    assert a['store_after_fm'] > b['store_after_fm']
    print(n, 'archived CPU ms/1k', cpu, 'storage reduction %',
          100 * (1 - b['store_after_fm']/a['store_after_fm']))
