"""Check ML 11 against the 9.5.5 summary and archived 9.6.0 job statistics. Offline only."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
source = json.loads((here / 'results/ech-9.5.5.json').read_text())
docs = root / 'src/content/docs'
articles = [(docs / lang / 'ml/anomaly-detection/11-many-jobs.md').read_text() for lang in ('', 'en')]


def check_row(*cells):
    for article in articles:
        assert sum(all(str(x) in row for x in cells)
                   for row in article.splitlines() if row.startswith('|')) == 1, cells


steps = source['alloc_first_open']['steps']
assert steps[0]['all_assigned_sec'] == 16 and steps[1]['all_assigned_by_sec'] == 65
t, n = steps[2]['trace_sec_assigned'][-1]
assigned = n - source['_env']['preexisting_open_jobs']
waiting = 600 - assigned
assert n == 512 and assigned == 499 and steps[3]['assigned'] == 0
assert waiting == steps[3]['waiting'] == 101 and 'ad_memory_gb_after' not in steps[3]
assert steps[2]['ad_memory_gb_after'] == 22.35
check_row('| 3 |', t, assigned, f"{steps[2]['ad_memory_gb_after']:.2f} GB")
check_row('| 4 |', waiting)
assert source['alloc_reopen']['trace_sec_assigned'][-1] == [132, 480]
assert source['alloc_reopen']['open_api_sec'] == 49.7
small, first, second = source['upgrade_mode']
check_row(small['open_jobs'], small['enable_sec'], small['reassign_all_sec'])
assert first['enable_sec'] == 'over 45 (tool timeout)'
assert first['open_jobs'] == second['open_jobs'] == 494
check_row(494, '45', 480, first['reassign_480_sec'])
check_row(494, second['enable_sec'], 480, second['reassign_480_sec'])
assert second['reassign_480_sec'] - first['reassign_480_sec'] == 28
old = source['split_vs_partition']
check_row(f"{old['split_model_bytes_sum_mb']:,.1f} MB", f"{old['split_model_bytes_one']/2**20:.1f} MiB")
check_row('partition_field_name', f"{old['partition_model_bytes']/2**20:.1f} MiB")
assert source['saved_objects']['sync_created_anomaly_detector_objects'] == 602
for page in articles:
    assert all(k in page for k in ('49.7', '132', '602', '/api/ml/saved_objects/sync?simulate=true'))
assert all('simulate=true' in (docs / lang / 'ml/anomaly-detection/index.md').read_text()
           for lang in ('', 'en'))

archive = root / 'labs/repeat-96'
ech = json.loads((archive / 'ech-split.json').read_text())
local = json.loads((archive / 'local-ml.json').read_text())['runs']
assert len(ech) == len(local) == 2
ratios = [[], []]
for cloud, mac in zip(ech, local):
    groups = [(cloud[:-1], cloud[-1]),
              ([j for key, j in mac.items() if key.startswith('h') and key[1:].isdigit()], mac['partition'])]
    for index, (group, partition) in enumerate(groups):
        assert len(group) == 50
        assert all(j['data_counts']['processed_record_count'] == 4032 for j in group)
        assert partition['data_counts']['processed_record_count'] == 201600
        total = sum(j['model_size_stats']['model_bytes'] for j in group)
        single = partition['model_size_stats']['model_bytes']
        ratios[index].append(total / single)
        check_row(f'{total/2**20:,.2f}', f'{single/2**20:,.2f}', f'{total/single:.2f}')
assert [round(abs(a-b), 2) for a, b in ratios] == [0.13, 0]
print('ML 11: checked assignments, 3 upgrade records, sync preview and 4 split comparisons in KO and EN')
