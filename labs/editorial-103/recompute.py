"""Recalculate Data 03/04 table cells from unrounded byte totals and matched runs."""
import csv
import json
from pathlib import Path

if not __debug__:
    raise RuntimeError('Run with assertions enabled')
root = Path(__file__).resolve().parents[2]
data = root / 'labs/data'
old, new = '9.5.5', '9.6.0'
datasets = ('base','hicard','fields200','longmsg')
configs = ('std','std-bc','std-syn','logsdb','columnar')


def records(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


stores = {}
for version in (old, new):
    for run in (1,2):
        rows = records(data / f'storage-footprint/results/{version}/raw_run{run}.jsonl')
        assert len(rows) == 20
        for row in rows:
            key = version, run, row['dataset'], row['config']
            assert row['run'] == run and key not in stores
            stores[key] = row


def size(version, dataset, config, run=2):
    row = stores[version,run,dataset,config]
    return row['store_after_fm'] / row['docs']


def cell(v,d,c):
    s = size(v,d,c)
    if c == 'std':
        return f'{s:,.2f}'
    return f"{s:,.2f} ({1-s/size(v,d,'std'):.1%})"


def sizes(d):
    return ' | '.join(cell(new,d,c) for c in configs)


def versions(d):
    return ' | '.join(cell(v,d,'columnar') for v in (old,new))


def reduction(d):
    return f"{1-size(new,d,'columnar')/size(old,d,'columnar'):.2%}"


bulk = data / 'shards-and-bulk/results'
raw = records(bulk / 'A_bulk_shards.jsonl')
by_key = {(r['run'], r['primary_shards'], r['bulk_docs']):r for r in raw}
with (bulk / 'A_bulk_shards.csv').open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == len(raw) == len(by_key) == 35
for row in rows:
    r = by_key[tuple(int(row[k]) for k in ('run','primary_shards','bulk_docs'))]
    assert set(r) == set(row) and all(float(row[k]) == r[k] for k in r)
    assert r['write_rejected'] == 0
    assert r['client_requests'] * r['bulk_docs'] == r['docs']
    assert round(r['shard_bulk_ops']/r['client_requests'],2) == r['shard_ops_per_request']


def pair(shards,batch,key):
    return [by_key[n,shards,batch][key] for n in (1,2)]


def bulk_cells(batch,cpu=False):
    cells = []
    for p in (1,5,20):
        if cpu:
            cells.append(' / '.join(f'{ms:,.1f} ({ops:.2f})' for ms,ops in zip(
                pair(p,batch,'es_cpu_ms_per_1k_docs'),pair(p,batch,'shard_ops_per_request'))))
        else:
            cells.append(' / '.join(f'{x:,}' for x in pair(p,batch,'docs_per_sec')))
    if not cpu:
        cells.insert(0,' / '.join(f'{x:,.1f}' for x in pair(1,batch,'bulk_kb')))
    return ' | '.join(cells)


if __name__ == '__main__':
    for lang in ('','en'):
        folder = root / 'src/content/docs' / lang / 'data'
        storage = (folder / '03-storage-footprint.md').read_text()
        shards = (folder / '04-shards-and-bulk.md').read_text()
        for d in datasets:
            for c in configs:
                assert abs(size(new,d,c)/size(new,d,c,1)-1) < .01
                if c != 'columnar':
                    assert abs(size(new,d,c)-size(old,d,c)) < 1
            assert sizes(d) in storage
            assert versions(d)+' | '+reduction(d) in storage
        for b in (1,10,100,1000,5000):
            assert bulk_cells(b) in shards and bulk_cells(b,True) in shards
            assert f"{by_key[3,1,b]['docs_per_sec']:,}" in shards
        for small,large in zip(pair(1,5000,'docs_per_sec'),pair(20,5000,'docs_per_sec')):
            assert f'{abs(large/small-1):.1%}' in shards
        for v in (old,new):
            stats = stores[v,2,'base','columnar']['disk_usage']
            for value in (stats['by_structure']['doc_values'],dict(stats['top_fields'])['trace.id']):
                assert f'{value/1e6:.2f}' in storage
    print('80 storage records, 35 bulk records, 2 language tables')
