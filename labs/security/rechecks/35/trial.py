"""Compare against a closing statement outside the database being restored."""
from contextlib import closing
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory


def trial(folder, cases):
    results = {}
    for key, (credit, debit) in cases.items():
        with TemporaryDirectory() as work:
            source, archive, dest = [Path(work) / n for n in ('source', 'archive', 'restore')]
            with closing(sqlite3.connect(source)) as db, closing(sqlite3.connect(archive)) as backup:
                db.executescript('CREATE TABLE entry(id INTEGER PRIMARY KEY, amount INTEGER);'
                                 'CREATE TABLE account(balance INTEGER);')
                db.executemany('INSERT INTO entry VALUES(?,?)', [(1, credit), (2, debit)])
                db.execute('INSERT INTO account SELECT sum(amount) FROM entry')
                db.commit()
                db.backup(backup)
            with closing(sqlite3.connect(archive)) as backup, closing(sqlite3.connect(dest)) as db:
                backup.backup(db)
                entries = db.execute('SELECT * FROM entry ORDER BY id').fetchall()
                close = db.execute('SELECT balance FROM account').fetchone()[0]
                db.execute('INSERT INTO entry VALUES(3,-5)')
                db.execute('UPDATE account SET balance=balance-5')
                db.commit()
            with closing(sqlite3.connect(dest)) as db:
                posted = db.execute('SELECT amount FROM entry WHERE id=3').fetchone()
                balance = db.execute('SELECT balance FROM account').fetchone()[0]
            coarse = len(entries) == 2 and close == 80 and balance == 75 and posted == (-5,)
            results[key] = dict(entries=entries, close=close, reopened=balance, posted=posted,
                                before=int(coarse), after=int(coarse and entries == [(1, 100), (2, -20)]))
    return results
