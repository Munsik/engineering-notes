"""Offline recalculation of archived inputs, without any cluster calls."""
import base64
import hashlib
import json
import zlib
from pathlib import Path

labs = Path(__file__).resolve().parents[2]


def read(path):
    data = (labs / path).read_bytes()
    print(path, hashlib.sha256(data).hexdigest())
    return json.loads(data)


for i in (1, 2):
    r = read(f'controlled/results/path-{i}-stop-256.json')
    ids = json.loads(zlib.decompress(base64.b64decode(r['ids'])))
    expected = set(range(r['sent']['n']))
    assert not r['sent']['errors'] and not set(ids) - expected
    print('sent, stored, unique, gaps, excess', len(expected), len(ids), len(set(ids)),
          len(expected - set(ids)), len(ids) - len(set(ids)))

folder = 'data/mappings-and-fields/results/'
for row in read(folder + 'exp_a_field_count.json'):
    print('fields, delta KiB, difference', row['fields'], row['estimated_overhead_delta_bytes'] / 1024,
          row['estimated_overhead_delta_bytes'] / 1024 - row['fields'])
for k, v in read(folder + 'exp_d_subobjects.json').items():
    print(k, v['object_mappers'] + v['leaf_and_multi_fields'], v['counted_toward_limit'])
