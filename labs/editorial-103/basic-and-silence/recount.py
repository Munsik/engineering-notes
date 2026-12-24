"""Re-read preserved runs without starting a cluster or sending packets."""
import base64
import json
import zlib
from pathlib import Path

labs = Path(__file__).resolve().parents[2]
for version in ['9.5.5', '9.6.0']:
    for run in (1, 2):
        path = labs / 'data/storage-footprint/results' / version / f'raw_run{run}.jsonl'
        rows = list(map(json.loads, path.open()))
        assert len(rows) == len({(r['dataset'], r['config']) for r in rows}) == 20
        for ds in ['base', 'hicard', 'fields200', 'longmsg']:
            records = {r['config']: r for r in rows if r['dataset'] == ds}
            assert len(records) == 5 and len({r['docs'] for r in records.values()}) == 1
            for key, r in records.items():
                size = r['store_after_fm']
                saved = [100 * (1 - size / records[b]['store_after_fm']) for b in ('std', 'std-bc')]
                print(version, run, ds, key, r['docs'], round(size/r['docs'], 2),
                      *[round(v, 3) for v in saved], r['es_cpu_ms_per_1k_docs'])

for path in sorted((labs / 'replay/results').glob('udp-*.json')):
    row = json.loads(path.read_text())
    ids = json.loads(zlib.decompress(base64.b64decode(row['ids'])))
    sent = row['sent']['n']
    assert not row['sent']['errors'] and set(ids) <= set(range(sent))
    last = row['samples'][-1][-1]
    n = len(set(ids))
    print(path.stem, sent, last['in']['received_events_total'], last['out']['acked'],
          last['out'].get('failed'), len(ids), n, len(ids)-n, sent-n, 100*n/sent)
