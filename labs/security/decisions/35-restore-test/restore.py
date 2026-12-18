"""Run isolated backup/restore trials, then compare observations to the frozen plan."""
import csv
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

EXPECTED = [(1, 100), (2, -20)]


def copy_database(source, target):
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def prepare(root, case):
    source = root / f'{case}.db'
    with closing(sqlite3.connect(source)) as db, db:
        db.execute('CREATE TABLE ledger(id INTEGER PRIMARY KEY, amount INTEGER)')
        db.execute('CREATE TABLE account(balance INTEGER)')
        db.execute('INSERT INTO ledger VALUES(1,100)')
        db.execute('INSERT INTO account VALUES(100)')
        db.commit()
        if case != 'B':
            db.execute('INSERT INTO ledger VALUES(2,-20)')
            db.execute('UPDATE account SET balance=?', (81 if case == 'C' else 80,))
        db.commit()
        copy_database(source, root / f'{case}.backup')
        if case == 'B':
            db.execute('INSERT INTO ledger VALUES(2,-20)')
            db.execute('UPDATE account SET balance=80')


def trial(root, case):
    if case != 'F':
        prepare(root, case)
    archive = root / ('E.backup' if case == 'F' else f'{case}.backup')
    staged = root / f'{case}.working'
    staged.write_bytes(archive.read_bytes())
    if case == 'E':
        staged.write_bytes(b'invalid local copy')
    restored = root / f'{case}.restored'
    try:
        copy_database(staged, restored)
        with closing(sqlite3.connect(restored)) as db:
            rows = db.execute('SELECT * FROM ledger ORDER BY id').fetchall()
            before = db.execute('SELECT balance FROM account').fetchone()[0]
    except sqlite3.DatabaseError as error:
        if case != 'E' or error.sqlite_errorcode != sqlite3.SQLITE_NOTADB:
            raise
        return [1, 0, None, None, None], None, None, error.sqlite_errorname
    failure = ''
    try:
        with closing(sqlite3.connect(restored)) as db, db:
            if case == 'D':
                db.execute('PRAGMA query_only=ON')
            db.execute('INSERT INTO ledger VALUES(3,-5)')
            db.execute('UPDATE account SET balance=balance-5')
    except sqlite3.DatabaseError as error:
        if case != 'D' or error.sqlite_errorcode != sqlite3.SQLITE_READONLY:
            raise
        failure = error.sqlite_errorname
    with closing(sqlite3.connect(restored)) as db:
        after = db.execute('SELECT balance FROM account').fetchone()[0]
        posted = db.execute('SELECT amount FROM ledger WHERE id=3').fetchone()
    saved = posted == (-5,) and after == before - 5
    return [1, 1, int(rows == EXPECTED), int(before == 80), int(saved)], before, after, failure


def main():
    with TemporaryDirectory() as tmp:
        results = {c: trial(Path(tmp), c) for c in 'ABCDEF'}
    plan = json.loads(Path(__file__).with_name('plan.json').read_text(encoding='utf-8'))
    if {c: result[0] for c, result in results.items()} != plan['inputs']:
        raise ValueError(results)
    writer = csv.writer(sys.stdout, lineterminator='\n')
    writer.writerow(['case', *plan['fields'], 'before', 'after', 'error'])
    for case, (checks, before, after, failure) in results.items():
        writer.writerow(['?' if v is None else v for v in [case, *checks, before, after, failure]])


if __name__ == '__main__':
    main()
