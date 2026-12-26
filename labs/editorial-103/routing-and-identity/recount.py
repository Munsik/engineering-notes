"""Re-read historical measurements. Do not generate any new traffic."""
import hashlib
import json
from pathlib import Path

labs = Path(__file__).resolve().parents[2]


def read(name):
    data = (labs / name).read_bytes()
    print(name, hashlib.sha256(data).hexdigest())
    return json.loads(data)


counts = [s['index_total'] for s in read('data/shards-and-bulk/results/C_skew.json')['shards']]
print(counts, sum(counts), max(counts) / sum(counts))
for response in read('repeat-96/ech-migration.json'):
    if 'values' in response:
        print('count, sum', response['values'], 'partial', response.get('is_partial'))
    if 'version_conflicts' in response:
        print('created, updated, conflicts, failures',
              *(response[k] for k in ('created', 'updated', 'version_conflicts', 'failures')))
