"""Run the fixed synthetic comparisons locally. Standard library only."""
import argparse
import csv
import hashlib
import json
import pathlib
import sqlite3

ROOT = pathlib.Path(__file__).resolve().parent
KEYS = ['case', 'rule', 'decision']


def replay(folder):
    raw = (folder / 'plan.json').read_bytes()
    spec = json.loads(raw)
    fields = spec['fields']
    assert len(fields) == len(set(fields))
    # Only the fixture values reach SQLite. The independent answer key stays outside.
    with sqlite3.connect(':memory:') as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('CREATE TABLE facts (id TEXT PRIMARY KEY, ' +
                   ', '.join(f'{f} INTEGER' for f in fields) + ') STRICT')
        db.executemany('INSERT INTO facts VALUES (' + ','.join('?' for _ in range(len(fields)+1)) + ')',
                       [[key, *values] for key, values in spec['inputs'].items()])
        db.execute('PRAGMA query_only=ON')
        rows = []
        for name, predicate in spec['rules'].items():
            sql = f'SELECT id, ({predicate}) FROM facts ORDER BY id'
            for key, result in db.execute(sql):
                if result not in (0, 1, None):
                    raise ValueError((key, result))
                rows.append([key, name, '?' if result is None else str(result)])
    return rows, hashlib.sha256(raw).hexdigest()


def write(folder, output):
    rows, digest = replay(folder)
    output.mkdir(parents=True, exist_ok=False)
    with (output / 'observations.csv').open('w', newline='') as handle:
        writer = csv.writer(handle, lineterminator='\n')
        writer.writerow(KEYS)
        writer.writerows(rows)
    (output / 'input.sha256').write_text(digest + '\n')


def score(folder, output):
    spec = json.loads((folder / 'plan.json').read_text())
    if (output / 'input.sha256').read_text().strip() != hashlib.sha256((folder / 'plan.json').read_bytes()).hexdigest():
        raise ValueError('Input changed')
    with (output / 'observations.csv').open() as f:
        rows = list(csv.DictReader(f))
    results = {key: {} for key in spec['rules']}
    for row in rows:
        key, name, value = (row[k] for k in KEYS)
        assert key not in results[name] and value in {'1','0','?'}
        results[name][key] = value
    for name, data in results.items():
        assert data.keys() == spec['answers'].keys() == spec['inputs'].keys()
        errors = [key for key in data if data[key] != spec['answers'][key]]
        print(folder.name, name, ''.join(data.values()), 'different:', ','.join(errors) or '-')
    return results


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('Run without -O')
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=pathlib.Path)
    parser.add_argument('outputs', type=pathlib.Path, nargs=2)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if not args.verify:
        for path in args.outputs:
            write(args.folder, path)
    first, second = args.outputs
    for file in ['observations.csv', 'input.sha256']:
        assert (first/file).read_bytes() == (second/file).read_bytes()
    score(args.folder, first)

