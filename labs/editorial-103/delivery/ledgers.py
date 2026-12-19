"""Validate both raw ledgers produced by capture.py; emit one small per-run manifest."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import sys
import tarfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate(run):
    result = json.loads(run.read_text())
    folder = run.parent / result['index']
    sent = gzip.decompress((folder/'send.tsv.gz').read_bytes())
    stored = gzip.decompress((folder/'store.tsv.gz').read_bytes())
    return compare(run, result, sent, stored)


def compare(run, result, sent, stored):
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


def verify_archive():
    """Check each TSV in memory, without extracting files to disk."""
    base = Path(__file__).resolve().parent
    rows = [0, 0]
    names = set()
    with tarfile.open(base / 'trials.tar.xz', mode='r:xz') as archive:
        for directory, trials in [('recorded',4), ('stops',6), ('ack',6)]:
            folder = base / directory
            expected = json.loads((folder / 'ledgers.json').read_text())
            assert len(expected) == trials
            for tag, summary in expected.items():
                run = folder / (tag + '.json')
                result = json.loads(run.read_text())
                assert result['index'] == 'delivery-' + tag
                data = []
                for kind in ('send', 'store'):
                    name = f"{directory}/{result['index']}/{kind}.tsv"
                    member = archive.getmember(name)
                    assert member.isfile() and 0 < member.size < 2_500_000
                    names.add(name)
                    data.append(archive.extractfile(member).read())
                actual = compare(run, result, *data)
                assert expected[tag] == actual, tag
                rows[0] += actual['input_rows']
                rows[1] += actual['stored_rows']
        assert len(names) == len(archive.getnames()) == 32
        assert names == set(archive.getnames())
    assert rows == [64000, 64260]
    print('Verified 16 trials from TSVs:', rows[0], 'sent and', rows[1], 'stored')


if __name__ == '__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('python3 -B ledgers.py --archive | DIRECTORY_FROM_CAPTURE')
    if sys.argv[1] == '--archive':
        verify_archive()
        raise SystemExit(0)
    root = Path(sys.argv[1])
    cases = sorted(root.glob('*-*.json'))
    assert cases
    print(json.dumps({p.stem:validate(p) for p in cases},sort_keys=True))
