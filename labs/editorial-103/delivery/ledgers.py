"""Validate both raw ledgers produced by capture.py; emit one small per-run manifest."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(run):
    result = json.loads(run.read_text())
    folder = run.parent / result['index']
    sent = gzip.decompress((folder/'send.tsv.gz').read_bytes())
    stored = gzip.decompress((folder/'store.tsv.gz').read_bytes())
    ids, operations, items, source = set(), set(), collections.defaultdict(list), {}
    previous = 0
    for line in sent.decode().splitlines():
        key, clock, signature = line.split('\t')
        assert int(key) == len(source) and int(clock) >= previous
        assert signature == digest((key.zfill(8)+'x'*248).encode())
        previous = int(clock)
        source[int(key)] = signature
    for line in stored.decode().splitlines():
        key, doc, seq, path, timestamp, signature = line.split('\t')
        k = int(key)
        assert signature == source[k] and doc not in ids and seq not in operations
        if 'stable' in run.name:
            assert doc == key.zfill(8)+'x'*248
        ids.add(doc)
        operations.add(seq)
        items[k].append([doc,int(seq),path,timestamp])
    assert len(source) == result['sent'] == 4000
    assert result['count'] == len(ids) == len(operations)
    assert result['unique_messages'] == len(items)
    assert result['missing'] == sorted(set(source)-set(items))
    assert result['paths'] == collections.Counter(row[2] for rows in items.values() for row in rows)
    repeated = {str(k): v for k,v in items.items() if len(v)>1}
    assert {k:sorted(v) for k,v in result['repeated'].items()} == repeated
    assert digest(json.dumps(sorted(items.items())).encode()) == result['rows_sha256']
    return {'input_rows':len(source),'stored_rows':len(ids),'send_sha256':digest(sent),
            'store_sha256':digest(stored),'distinct_messages':len(items),'repeated_keys':len(repeated),
            'same_timestamp':sum(len(set(x[3] for x in v))==1 for v in repeated.values()),
            'both_paths':sum(set(x[2] for x in v)=={'u1','u2'} for v in repeated.values())}


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('python3 -B ledgers.py DIRECTORY_FROM_CAPTURE')
    root = Path(sys.argv[1])
    cases = sorted(root.glob('*-*.json'))
    assert cases
    print(json.dumps({p.stem:validate(p) for p in cases},sort_keys=True))
