"""Local synthetic checks. Run from any directory on a trusted checkout with Python 3.12."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def query(spec):
    fields = spec['fields']
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('PRAGMA trusted_schema=OFF')
        db.execute('CREATE TABLE facts (' + ','.join(k + ' INTEGER' for k in fields) + ') STRICT')
        db.executemany('INSERT INTO facts VALUES (' + ','.join('?' for _ in fields) + ')',
                       spec['cases'].values())
        db.execute('PRAGMA query_only=ON')
        result = db.execute('SELECT (' + spec['baseline'] + '), (' + spec['challenge'] +
                            ') FROM facts ORDER BY rowid').fetchall()
        return {key: dict(before=a, after=b) for key, (a, b) in zip(spec['cases'], result, strict=True)}


def execute(folder):
    spec = json.loads((folder / 'plan.json').read_text())
    engine = folder / 'trial.py'
    if engine.exists():
        rows = runpy.run_path(str(engine))['trial'](folder, spec['cases'])
    else:
        rows = query(spec)
    # Reference decisions never reach SQL, the event parser, the worker or the database.
    gold = json.loads((folder / 'expected.json').read_text())
    if list(spec['cases']) != list(gold) or list(rows) != list(gold):
        raise ValueError('Case ID mismatch')
    for row in rows.values():
        if any(row[k] not in (0, 1, None) for k in ('before', 'after')):
            raise ValueError(row)
    files = [p for p in sorted(folder.iterdir()) if p.is_file() and not p.name.startswith('run')]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    return dict(inputs=hashes, rows=rows)


def evaluate(folder, result):
    target = json.loads((folder / 'expected.json').read_text())
    print(folder.name, 'target', ''.join(target.values()), end=' ')
    for mode in ['before', 'after']:
        seq = ''.join('?' if r[mode] is None else str(r[mode]) for r in result['rows'].values())
        print(mode, seq, end=' ')
        if mode == 'after' and folder.name not in ('21', '28') and seq != ''.join(target.values()):
            raise ValueError((folder, seq))
    print()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--record', action='store_true', help='create missing runs without overwriting')
    parser.add_argument('--child', type=Path)
    args = parser.parse_args()
    folders = sorted(ROOT.glob('[0-9][0-9]'))
    if args.child:
        for folder in folders:
            (args.child / (folder.name + '.json')).write_text(
                json.dumps(execute(folder), ensure_ascii=False, indent=2) + '\n')
        return
    with TemporaryDirectory() as work:
        for i in (1, 2):
            out = Path(work) / str(i)
            out.mkdir()
            subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--child', str(out)], check=True)
        for folder in folders:
            name = folder.name + '.json'
            data = (Path(work) / '1' / name).read_bytes()
            if data != (Path(work) / '2' / name).read_bytes():
                raise ValueError('Runs diverged at ' + name)
            evaluate(folder, json.loads(data))
            for i in (1, 2):
                path = folder / f'run{i}.json'
                if args.record and not path.exists():
                    with path.open('xb') as f:
                        f.write(data)
                if data != path.read_bytes():
                    raise ValueError('Review drift in ' + str(path))


if __name__ == '__main__':
    main()
