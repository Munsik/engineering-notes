"""Recount existing records from the repository. No new workload."""
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]


def read(path):
    return json.loads((labs / path).read_text())


ml = read('anomaly-detection/many-jobs/results/ech-9.5.5.json')
slots = 512 - ml['_env']['preexisting_open_jobs']
waiting = ml['alloc_first_open']['steps'][-1]['waiting']
assert waiting == 600 - slots
print('slots, waiting', slots, waiting)
print('reopen', ml['alloc_reopen'])
print('reassigned 480', [r['reassign_480_sec'] for r in ml['upgrade_mode'] if r['open_jobs'] == 494])
print('saved objects', ml['saved_objects']['sync_created_anomaly_detector_objects'])
g = read('search/korean-analysis/results/exp_g.json')
for key in ['폰', '휴대폰케이스']:
    print(key, [g[key]['index_mixed_search_' + mode] for mode in ['discard', 'none']])
h = read('search/korean-analysis/results/exp_h.json')
print(h['docs'], [h[k] for k in ['match_or', 'match_and', 'msm100', 'phrase']])
for run in (1, 2):
    c = read(f'replay/results/nori{run}.json')['exp_c.json']
    print(run, [c['size'][mode]['title'] for mode in ['discard','mixed','none']])
