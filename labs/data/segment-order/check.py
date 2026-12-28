"""Recompute the order experiment and read historical samples separately."""
import csv
import json
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Assertions must be enabled")
here = Path(__file__).resolve().parent
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "raw"
previous = None
for run in (1, 2):
    rows = list(map(json.loads, (folder / f"run{run}.jsonl").read_text().splitlines()))
    requests = [(x['step'], x['method'], x['route'], x['body']) for x in rows]
    assert previous is None or previous == requests
    previous = requests
    assert all(x['status'] in (200, 201) and not x['result'].get('_shards', {}).get('failed') for x in rows)
    data = {r['step']: r['result'] for r in rows}
    assert len(data) == len(rows) == 50
    assert data['version']['version']['number'] == '9.6.0'
    assert data['license']['license']['type'] == 'basic'
    for name in ['refresh-first', 'flush-first']:
        config = data[name + '-settings'][name]
        assert config['settings']['index']['refresh_interval'] == '-1'
        trans = config['defaults']['index']['translog']
        assert [trans[k] for k in ('durability', 'sync_interval', 'flush_threshold_age', 'flush_threshold_size')] == ['REQUEST', '5s', '1m', '10gb']
        first, second = ('refresh', 'flush') if name == 'refresh-first' else ('flush', 'refresh')
        order = [x[2] for x in requests if x[2] in [name+'/_refresh', name+'/_flush']]
        assert order == [name+'/_'+first, name+'/_'+second]
        expected = {'initial': (0, 0, 0, 2), first: (2, 1, 0, 2) if first == 'refresh' else (0, 0, 1, 0),
                    second: (2, 1, 1, 0), 'replaced': (2, 2, 1, 1)}
        for stage, target in expected.items():
            key = name + '-' + stage + '-'
            assert data[key+'get']['_source']['n'] == (3 if stage == 'replaced' else 1)
            search = data[key+'search']
            assert not search['timed_out'] and search['hits']['total']['relation'] == 'eq'
            shard, = data[key+'segments']['indices'][name]['shards']['0']
            stats = data[key+'stats']['_all']['primaries']
            got = (search['hits']['total']['value'], shard['num_search_segments'],
                   shard['num_committed_segments'], stats['translog']['uncommitted_operations'])
            assert got == target, (key, got)
            if stage == 'replaced':
                assert (stats['docs']['count'], stats['docs']['deleted']) == (2, 1)
        assert data[name+'-disk'][name]['store_size_in_bytes'] > 0
        print(run, name, expected)

archive = here.parent / 'segments-and-merge' / 'results'
one, two = [json.loads((archive / f'{x}.json').read_text()) for x in ('raw', 'raw_run2')]
def table(name):
    with (archive / (name + '.csv')).open() as stream:
        return list(csv.DictReader(stream))

for run, variants in enumerate((one['A'], two['A_r2']), 1):
    for name, item in variants.items():
        sample = item['after_load']
        line, = [r for r in table('A_refresh') if r['run'] == str(run) and r['variant'] == name]
        for col, key in [('external_refreshes','refresh_external'), ('merges','merges_total'),
                         ('listed_segments_after_load','cat_segments'), ('searchable_after_load','searchable'),
                         ('committed_after_load','committed')]:
            assert int(line[col]) == sample[key]
        assert float(line['store_mb_after_load']) == round(sample['store']/1e6, 1)
        assert item['timeline'][-1][0] == 1000000
        print(run, name, sample['store'], item['load_ms'], sample['searchable'], sample['committed'])
    print('1s vs 30s %', 100*(variants['1s']['after_load']['store']/variants['30s']['after_load']['store']-1))
print('first run only, later sample', one['A_flush_1s']['after']['store'])
disk = one['disk_usage']
sizes = [disk[k] for k in ('stored_fields','inverted_index','doc_values','points','norms')]
assert sum(sizes) == disk['total_in_bytes']
print('MiB and %', [(round(v/2**20,1),round(100*v/sum(sizes),1)) for v in sizes])
for sample, filename in [(one['B'],'B_update'),(two['B_replica1'],'B_update_replica1')]:
    phases = sample['rounds'] + [sample['expunge_default'], sample['expunge_allowed0']]
    for record, row in zip(phases, table(filename), strict=True):
        assert record['docs'] == int(row['docs']) == 200000
        assert record['deleted'] == int(row['docs_deleted'])
        assert round(record['store']/1e6, 1) == float(row.get('store_mb') or row['primary_store_mb'])
    print(filename, phases[1]['store']/phases[0]['store'], [(x['store'],x['deleted']) for x in phases])
